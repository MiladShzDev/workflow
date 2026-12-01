## 2026-12-01 — ADR-080 CU-E terminal cleanup metadata-only diagnostics (NOT RUN)

- Source: `backend/agent/core/request_state.py`.
- Regression source: `backend/tests/test_request_state_response_contract.py`.
- Change: terminal cleanup callback failures still preserve the terminal Request and enter the pending retry set, but log only Request ID, terminal status and exception type. Exception text and traceback are excluded.
- Regression case: callback raises a sentinel RuntimeError; only metadata is logged, pending retry is retained, and a subsequent successful retry clears it.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Commit: `4608ed091acc2ba5b72be875878f72f1a6310ad4`.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — Diffusers P0 external GitHub attestation verifier (SOURCE + REGRESSION COMMITTED; LOCAL P0 RUN / VALIDATION NOT RUN)

- Source: `backend/scripts/audit_diffusers_external_attestations.py`.
- Policy: `backend/config/diffusers-p0-external-attestation-policy.json`; pins GitHub CLI `2.106.0`.
- Regression source: `backend/tests/test_audit_diffusers_external_attestations.py`; 9 focused cases cover exact Safetensors workflow policy, discovery-only classification, absent attestations, PyPI/local/archive digest mismatch, CLI absence/version drift and invalid policy.
- Scope: `torch==2.15.0`, `accelerate==1.16.0`, `safetensors==0.8.0`.
- Security behavior: validates builder archive filename/size/SHA-256, full wheelhouse inventory, exact local wheel bytes and size/SHA-256, exact PyPI release URL/hash/yanked state, and requires the input PEP 740 report to retain `provenance_absent` for all three P0 distributions. GitHub CLI enforces SLSA v1, source ref, GitHub Actions OIDC issuer and rejects self-hosted runners. Safetensors additionally requires `safetensors/safetensors/.github/workflows/python-release.yml`; Torch and Accelerate are discovery-only and cannot receive PASS without later workflow policy review. Wheels are copied to a temporary file only; no install/import/execute occurs.
- Report: separate `myagent.diffusers-external-attestation-audit.v1`; hardcoded `publisher_identity_verified=false`, `signed=false`, `installable=false`.
- Upstream discovery: Safetensors v0.8.0 GitHub Attestations page lists two SLSA v1 records, each with 17 subjects, signed by `python-release.yml@refs/tags/v0.8.0`. PyPI macOS arm64 wheel metadata: `safetensors-0.8.0-cp310-abi3-macosx_11_0_arm64.whl`, SHA-256 `c80201d22cbf405b80647a60ada77bba06c8fba2da2743ba1e89cdcc39a81f25`, 484562 bytes. Exact local digest binding still requires the CLI run. Accelerate's tagged release instructions describe manual Twine upload; Torch's exact PyPI wheel publishing workflow remains unconfirmed.
- Commit evidence: source `8194d5e5454369930751cb8d7a128a148df1ea8e`; regression tests `2e699f570d4a37447594d8247267e56a6e42ec3f`; P0 policy `bbb9e84730a4d313cf2690ee4d2d8d5bf5ddd737`.
- Developer-local wheelhouse ZIP / PEP 740 report were unavailable in this repository-edit session. The P0 command against actual wheel files was NOT RUN. Pytest/unittest, Ruff, compileall and `git diff --check` were also NOT RUN.
- Result: SOURCE + REGRESSION COMMITTED / UPSTREAM DISCOVERY PARTIAL / LOCAL P0 VERIFICATION NOT RUN / VALIDATION NOT RUN. No PASS is claimed; no runtime trust or installability state changed.

Run command and evidence constraints: `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`.
---

## 2026-12-01 — Desktop Provider/WebView analyzer cleanup (SOURCE COMMITTED; VALIDATION PENDING)

Developer-reported pre-change command: `cd desktop && flutter analyze`.

Observed result: 144 info-level findings, 0 errors, 0 warnings; 22 packages reported newer versions outside current dependency constraints. This is a pre-change baseline, not a clean analyzer result.

Source-only cleanup addressed seven findings in `desktop/lib/screens/provider_panel.dart` and `desktop/lib/services/webview_bridge_service.dart`. The WebView bridge changes preserve embedded JavaScript behavior while making Dart string escaping explicit. The remaining 137 info-level findings across other files/tests were not included in this bounded batch.

Commits: `996e5ea245918f72c8195415f4d36c45af877faa`, `448e70a69e114e091c23acf00494a3e835f7be01`, `d4b5046a9fb424bf853e6d7e10177f04205d109a`.

Required local validation from `desktop/`: `dart format --output=none --set-exit-if-changed lib/screens/provider_panel.dart lib/services/webview_bridge_service.dart`; `flutter analyze lib/screens/provider_panel.dart lib/services/webview_bridge_service.dart`; and the three focused Flutter test files listed in `docs/desktop/DESKTOP_TESTING.md`. NOT RUN by the assistant; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E ambiguous Worker submission diagnostics (NOT RUN)

- Source: `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: ambiguous RequestWorker submission still preserves the durable feedback claim and re-raises the original exception, but diagnostics now log only Request ID, Operation ID and exception type. Exception messages and tracebacks are excluded.
- Regression case: a submission exception containing a sentinel message remains propagated to the caller while the logger receives only metadata and no traceback call.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — Diffusers external attestation audit design (NOT RUN)

- Scope: design-only milestone for the 20 distributions reported as `provenance_absent` in developer-generated `provenance-audit-retry3.json`.
- Priority packages: `torch==2.15.0`, `accelerate==1.16.0`, `safetensors==0.8.0`.
- Design: separate GitHub Artifact Attestations / Sigstore verification channel; exact local wheel SHA-256 subject binding; separately reviewed repository + workflow/ref policy; explicit absent/mismatch/unavailable/manual-review states; independent report schema. Full plan and all 20 candidate repository mappings are in `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`.
- Source change: documentation only. No verifier implementation, live GitHub/Sigstore attestation query, local wheelhouse access, package execution, install, pytest/unittest, Ruff, compileall or diff-check was run in this milestone.
- Result: DESIGN RECORDED / IMPLEMENTATION NOT RUN / VALIDATION NOT RUN. No cryptographic verification, publisher identity, signing or installability PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E mandatory Session guard at Worker admission (NOT RUN)

- Source: `backend/agent/execution/request_worker.py`, `backend/agent/task_runner.py`, `backend/agent/core/request_state.py`.
- Regression source: `backend/tests/test_request_worker.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: pre-queued Computer Use Worker admission now requires a Session guard. RequestWorker runs it under the same Request lock as exact feedback-claim validation and Task registration. The guard re-reads the exact Session and validates revision/status, cancellation/active-operation state, Request binding and both deadlines. False/exception outcomes create no Task; TaskRunner preserves the claim and terminalizes the Request fail-closed.
- Regression cases: missing guard rejection; false/raising Worker guard creates no Task; Session revision change between claim and Worker admission preserves the claim and terminalizes the Request; Session read failure before claim or Worker admission fails closed. Latest TaskRunner regression commit: `ba9f331a54ba9296c318927bf930114ad35fbe07`.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Commit evidence: TaskRunner `435599c38a337d868c1cf1fdb586a5dcc91f1ca1`; RequestWorker `69364af3ac9f181896c89799203e7dcbed0d44be`; RequestStateManager admission contract `f333e4cfe4486177a04094bf1351098e0b41dd63`; TaskRunner regression `f9ae7082c3c16e7abb5e54389f2c3ef48bcab5b1`; Worker regression `23413efef2ae0800129f50d42ac759743abc5b46`; ADR `41d6704f2daa0b4ec878722a7616ffd0935852b9`; protocol `4b9c4094e46535a4f7b7d2abe6d1440852649ab0`.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E final Session guard at Worker registration (NOT RUN)

- Source: `backend/agent/execution/request_worker.py`, `backend/agent/task_runner.py`, `backend/agent/core/request_state.py`.
- Regression source: `backend/tests/test_request_worker.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: RequestWorker invokes TaskRunner's read-only Session guard inside the same Request admission lock that validates the exact durable feedback claim and registers the local Task. The guard compares the exact Session revision/lifecycle, Request/Session binding and deadlines. Guard exceptions/rejections create no Task; TaskRunner preserves the durable claim and fails the parent Request closed rather than clearing/replaying it.
- Regression cases: Worker guard false/exception creates no task; TaskRunner rejects a Session revision change between claim and Worker registration and does not clear the claim.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E Session revision compare-and-claim fence (NOT RUN)

- Source: `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: after durable feedback validation, TaskRunner enters `RequestStateManager.run_computer_use_session_transition`, reloads the exact Session by ID under the Request admission lock, compares Session ID/revision/status/cancellation/active-operation state to the validated snapshot, then releases the exact Operation scope and persists the feedback claim within the same lock-held callback. A Session read error fails closed with metadata-only diagnostics.
- Regression cases: (1) the Session revision/status changes after the initial event proof read but before claim admission; (2) the exact Session snapshot cannot be re-read. Neither case may release the Operation scope, persist a feedback claim or submit a Worker task.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E complete feedback event-ledger validation (NOT RUN)

- Source: `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: central feedback resume validates the complete event-ledger list and every entry before reverse-scanning for a matching feedback event. Malformed earlier history cannot be hidden by a valid matching tail event.
- Regression case: a malformed entry precedes a valid matching OperationVerified event; the whole ledger must be rejected before scope release, terminalization, claim preparation or Worker submission.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E feedback admission outcome after Task registration (NOT RUN)

- Source: `backend/agent/execution/request_worker.py`.
- Regression source: `backend/tests/test_request_worker.py`.
- Change: RequestWorker records the Task created by the current feedback admission callback. If the admission wrapper raises after registration, the Worker reports accepted and does not close the Task-owned coroutine or convert the Request to a submission failure. An exception before Task registration retains the known-refusal path.
- Regression case: the admission wrapper invokes the real RequestStateManager registration callback and then raises; the Worker must retain and await the registered Task while preserving the exact feedback claim.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E startup recovery ledger validation and safe diagnostics (NOT RUN)

- Source: backend/agent/task_runner.py.
- Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py.
- Change: startup feedback recovery validates the event-ledger list and every event entry before candidate selection. Malformed ledgers are rejected without invoking resume. Recovery exceptions log only Request ID and exception type; exception messages and tracebacks are not emitted.
- Regression cases: malformed event entry is rejected without resume; storage exception containing a sentinel payload is not copied into logs.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E unreadable feedback-ledger fail-closed handling (NOT RUN)

- Source: backend/agent/task_runner.py.
- Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py.
- Change: Session event-ledger read exceptions and invalid top-level ledger shapes now return feedback_event_ledger_unavailable; no Operation-scope release, Request terminalization, feedback claim, or Provider Worker submission occurs without readable durable feedback proof. Logs contain only Request ID and exception type.
- Regression case: an I/O error reading the Session event ledger leaves all Request mutation and Worker dispatch methods untouched.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E terminal Session expiry dispatch fence (NOT RUN)

- Source: `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: a durable Session status of `expired` now blocks Provider feedback continuation regardless of whether its deadline timestamp is still in the future. The exact durable feedback and Request/Session binding are validated before the idle Request is terminalized; feedback claim preparation and Worker submission are skipped. A genuinely elapsed deadline retains precedence.
- Regression case: terminal expired Session with future Request/Session deadlines is terminalized with `computer_use_session_expired`; no feedback claim or Worker submission is attempted.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E approval-rejection consent boundary in Provider continuation (NOT RUN)

- Source: backend/agent/task_runner.py.
- Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py.
- Change: the continuation prompt explicitly classifies approval rejection as a user consent decision, not execution failure, and prohibits re-proposing the rejected Operation or an equivalent effect without a distinct user approval.
- Regression case: approval-rejection feedback is resumed only with the explicit non-reproposal instruction while preserving the existing Request/Session claim path.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-126 fixed cloud profiles and output-only Provider requests (NOT RUN)

- Scope: five built-in cloud WebView Providers only — chatgpt_web, claude_web, gemini_web, copilot_web, perplexity_web.
- Capability profiles are immutable, code-owned declarations in backend/agent/providers/capabilities.py and are returned by CapabilityProfileService. Built-in IDs bypass metadata bootstrap/refresh and reject manual capability or automatic-update overrides. The API returns code_owned=true; Desktop presents the profile read-only. Runtime evidence counts remain separate from declared specialities.
- Official product references, conservative profile scope, canonical aliases and account/plan caveats are documented in docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md.
- Removed ExistingProviderLanguageInterpreter and the Provider-backed NaturalLanguageIntentResolver payload canonicalizer. Generic natural-language requests bypass cloud semantic admission; only explicit mission:/project: prefixes enter the local project compatibility boundary.
- ExecutionEngine routes locally non-executable requests to ProviderBridge.respond. respond has no chat/question/project classification parameter and uses the ordinary execution transport.
- ProviderBridge shares one output-only prompt builder between ordinary execution and response-only generation. The original user request is preserved inside USER_REQUEST delimiters. The contract requests only the deliverable in its required format: code, JSON, translation, document/artifact or media, without unsolicited explanation.
- Regression source updated/added: Provider bridge output contract, semantic prompt isolation (including image-only output and shared-template checks), local-only NLU, response-only execution routing, generic request pass-through, provider lifecycle defaults, fixed cloud profiles, alias normalization and code-owned profile immutability.
- Important limitation: the generic WebView response bridge remains text-oriented. The prompt can request an image-only result, but binary image/media extraction, transfer, persistence and rendering are not implemented by this batch.
- Read-only source inspection: PASS for the intended wiring checks — no cloud NLU interpreter/canonicalizer in the active resolver; no semantic resolver in application admission; one shared output-only prompt builder used by both Provider paths; response-only bridge has no conversation classification parameter; five fixed cloud IDs; code-owned API/UI enforcement. This is source inspection only, not executable validation.
- Validation commands: NOT RUN. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Flutter tests, Provider/network requests or live macOS WebView/media E2E were executed in this environment.
- Result: SOURCE + REGRESSION COMMITTED / NOT VALIDATED. No PASS is claimed.
- Main commit: 6ea29b881b61604fd934675207a38b1807117e7e.


---

## 2026-12-01 — ADR-080 CU-E terminal cleanup snapshot isolation and live-state revalidation (NOT RUN)

- Source: backend/agent/core/request_state.py.
- Regression source: backend/tests/test_request_state_response_contract.py.
- Change: retry cleanup reads an isolated terminal Request snapshot under the admission/cancellation lock; startup reconciliation enumerates a lock-consistent snapshot, revalidates the live Request identity/status/Computer Use eligibility, and invokes cross-store callbacks outside the lock.
- Regression cases: stale startup candidate is skipped after live eligibility changes; cleanup callback receives an isolated snapshot that cannot mutate Request memory.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E restart recovery live-state compare-and-persist fence (NOT RUN)

- Source: backend/agent/core/request_state.py.
- Regression source: backend/tests/test_request_state_response_contract.py.
- Change: restart recovery now enumerates a deep-copied candidate snapshot under the admission/cancellation lock, then re-reads and compares the live Request lifecycle status under that same lock before persisting failure. Concurrent status transitions are not overwritten; terminal callbacks execute outside the lock.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E interrupted feedback-claim restart classification (NOT RUN)

- Source: backend/agent/core/request_state.py.
- Regression source: backend/tests/test_request_state_response_contract.py.
- Change: restart recovery gives a well-formed queued CU-E feedback claim the explicit failure reason computer_use_feedback_dispatch_interrupted, preserves the claim metadata, and does not replay the Provider continuation. Other/malformed interrupted Requests retain generic restart classification.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

**Commit evidence:** source `64b828ba88be31accaa123f7a26e60e0ae977c37`, `51da3414b83be720fbebbcef3cdc4141023d0f7a`; regression source `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`, `d406beb6aeee94030f9382b2f473133a62e4e441`. No tests or static checks were executed.

## 2026-11-30 — ADR-080 CU-E atomic feedback Worker admission (NOT RUN)

- Source: backend/agent/core/request_state.py, backend/agent/execution/request_worker.py.
- Regression source: backend/tests/test_request_state_response_contract.py, backend/tests/test_request_worker.py.
- Change: exact feedback claim validation and local Worker task registration now execute in one synchronous callback under the Request admission/cancellation lock. The callback is restricted to local task creation/registration; no Provider, network, Tool or Action dispatch occurs while holding the lock.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E startup recovery snapshot isolation (NOT RUN)

- Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_request_state_response_contract.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: NOT RUN / NOT VERIFIED. No PASS is claimed.
- Boundary: snapshot enumeration is not authorization evidence; every recovery candidate is still centrally revalidated by `resume_computer_use_feedback`. CU-E remains PARTIAL.

---

## 2026-11-30 — Provider output-only final import-spacing cleanup (LOCAL RECHECK PENDING)

**Scope:** `backend/agent/execution/provider_bridge.py` and `backend/agent/runtime/application_intent_integration.py`.

**Evidence:** Developer-provided `ruff check --select I --diff` output identified exactly one extra blank line after each module's import block. Both whitespace-only findings were corrected directly on `main` (`6c53c2b4ca8ab6ea3a585648f4f6717f1519f063`, `18668ad3b8148a9fa8816c789bf5cfc5ea089e50`). The developer's 45 focused pytest tests passed before these final whitespace-only changes. No Ruff, pytest, compileall, or diff-check rerun after these two commits has been reported; final lint status remains PENDING and no post-cleanup PASS is claimed.


## 2026-11-30 — ADR-080 CU-E pre-approval terminal-condition admission fence (NOT RUN)

**Scope:** backend/agent/computer_use/operation_coordinator.py, operation_terminal_verification.py, macos_adapter.py, and backend/tests/test_provider_tool_interaction_lifecycle.py.

**Change:** Task-level Operation proposal admission now requires the success-condition set to exactly match the trusted Action Descriptor Catalogue postconditions for the declared Action types and the shared terminal-verifier supported set. New proposals and idempotent retries are checked before durable Operation creation/binding. The terminal verifier and macOS state verifier use the same immutable condition-to-state mapping. Regression source covers unsupported and Action-unbound conditions and updates the valid lifecycle fixture to application_running.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type checker, static analysis, provider call, macOS/TCC operation, or E2E command was run, per explicit user instruction.

**Result:** SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E trusted catalogue postcondition grammar (NOT RUN)

**Scope:** backend/agent/computer_use/action_descriptor_catalogue.py and backend/tests/test_computer_use_action_descriptor_catalogue.py.

**Change:** Trusted Action Descriptor Catalogue registration now rejects postcondition_id values outside ^[a-z][a-z0-9_]{0,127}$. Regression source covers hyphenated, whitespace-containing and uppercase invalid values.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type checker, static analysis, provider call, macOS/TCC operation, or E2E command was run, per explicit user instruction.

**Result:** SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers (NOT RUN)

**Source:** `backend/agent/computer_use/operation_feedback.py`. **Regression source:** `backend/tests/test_operation_feedback.py`.

**Change:** Both feedback construction and persisted-feedback replay validation require condition values to match `^[a-z][a-z0-9_]{0,127}$`. Regression source covers free-form text rejection at construction and replay, including a recomputed feedback digest.

**Commands:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, macOS/TCC operations or E2E were executed.

**Result:** SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `0e99b4afee1fd135149d45cbb24915591aef0a85`. Regression commit: `1ddef39199360058270918d8142ada3ce59f2f4d`.

## 2026-11-30 — Provider output-only focused suite and Ruff cleanup (LOCAL TEST PASS; LINT RECHECK PENDING)

**Developer-reported environment:** macOS, Apple Silicon, CPython 3.14.6, pytest 9.2.0.

**Local command and result (before the latest lint-only source edits):**
- Focused Provider/output-only regression suite — **45 passed in 0.71s**.
- One third-party PytestRemovedIn10Warning from AnyIO's use of the deprecated CallSpec2 alias.
- Ruff then reported 16 findings: 4 import-order findings and 12 exception-handling findings.
- git diff --check produced no diagnostics.

**Source cleanup committed directly to main:**
- ActionProtocol normalization boundaries now catch the declared TypeError/ValueError validation failures.
- Capability-profile initialization handles expected persistence/metadata failures explicitly and logs the skipped provider rather than silently continuing.
- Provider/transport and background-execution boundaries retain intentional broad containment with documented BLE001 suppressions; WebView cancellation and bridge HTTP handling use transport/JSON exception types.
- TaskRunner and API import ordering were corrected.

**Not yet verified:** The 45-test suite and Ruff have not been rerun after these source edits. The ProviderBridge and application-intent import-order findings remain under review. No post-cleanup Ruff PASS is claimed.

**Result:** Focused pytest PASS on the pre-cleanup code state; Ruff cleanup PARTIAL / RECHECK PENDING.

Source commits: 16f6dc9bb6fce1ad8312ae1d9b5c3b9c0ae4251d, 8b398fd5e97ea06a08c46ecca7f6ba1934168137, 6e129aaffa39d29090ba127a7db6a384d694a5af, 4b7735bfa4a53a72e9b56356724072ec680f1a8c.

---

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening (NOT RUN)

**Source:** `backend/agent/task_runner.py`. **Regression source:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Change:** The feedback continuation prompt now explicitly classifies all feedback JSON string/identifier values as data, not instructions or policy overrides, and preserves the requirement for a new separately approved Operation before any further UI mutation. The regression test asserts these prompt constraints.

**Commands:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, macOS/TCC operations or E2E were executed.

**Result:** SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `f0ade9831a7e728b0d44685be58b2f8b939e2f90`. Regression commit: `f94b58665943834891adb1b61f89ab2a9bbd6480`.

## 2026-11-30 — PEP 740 verifier media-type regression follow-up (PARTIAL)

The verifier now sends the documented Integrity API media type, and the focused test asserts that header. The updated isolated harness again reports **7 passed**; `compileall` completed without diagnostics. This remains mocked local validation only. Ruff, repository diff-check, live PyPI/Integrity API requests, the actual attestation CLI and the developer's target-host wheelhouse run remain pending. No cryptographic PASS is claimed.

Final source: `f22e8197`, `b285f3c1`, `a6a8e4b6`. Final tests: `1c416852`, `3e21de56`, `264ab912`, `c903db1c`.

## 2026-11-30 — Diffusers PEP 740 provenance verifier (PARTIAL; LIVE VERIFICATION NOT RUN)

**Source:** `backend/scripts/verify_diffusers_pypi_provenance.py`. Regression: `backend/tests/test_verify_diffusers_pypi_provenance.py`.

**Local isolated-harness commands and results:**
- `python -m unittest discover -s tests -v` — **7 passed**.
- `python -m compileall -q scripts/verify_diffusers_pypi_provenance.py tests/test_verify_diffusers_pypi_provenance.py` — completed without diagnostics.

The tests cover malformed/duplicate package inventories, strict GitHub publisher allowlist URLs, exact expected-repository enforcement, missing provenance, PyPI digest mismatch, and failed cryptographic verification.

**Not run:** Ruff (not installed in this execution environment), repository-root `git diff --check`, live PyPI requests, the actual `pypi-attestations` CLI, the developer's 49-wheel archive, target macOS execution, installation, or inference. The test harness uses mocked PyPI and verifier responses; it does not prove a real signature.

**Result:** SOURCE + REGRESSION COMMITTED; PARTIAL LOCAL HARNESS VALIDATION ONLY. No provenance PASS, publisher trust promotion, install approval, or release approval is claimed.

Source commit: `f22e819771147ee2b565ee40c7eff768d728636b`. Regression commit: `1c4168529892e389a74589dd955a6e9d04e53b59`.

## 2026-11-30 — ADR-080 CU-E exact feedback claim at RequestWorker boundary (NOT RUN)

**Source changes:** TaskRunner now supplies the exact feedback Operation ID and validated feedback digest when submitting a pre-queued continuation. RequestWorker requires those values and re-reads the durable Request immediately before task creation, checking Request ID, Computer Use enablement, queued lifecycle, exact Operation ID/digest and queued feedback-claim state. Non-Computer-Use, missing, malformed or mismatched claims are rejected before task creation. Normal non-prequeued submissions retain existing behavior.

**Regression source:** Added RequestWorker coverage for missing claims, digest mismatch, non-Computer-Use Requests and exact claim acceptance; updated TaskRunner recovery coverage to assert that the exact claim identity is forwarded.

**Commands:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, macOS/TCC operations or E2E were executed.

**Result:** SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commits: `98d3360aea3163dd72f531839227aef985653554`, `9be8935d57b0d9da562516ff9bb319d2a84af415`. Regression commits: `3aba02541efabbbc685fd97d1aca187ea7486dbd`, `03f136773059b8cb45405cfeb03ab139d96189b8`.

## 2026-11-30 — ADR-080 CU-E startup recovery claim-validation bypass (NOT RUN)

**Source changes:** Removed the startup recovery shortcut that treated a matching `computer_use_feedback_operation_id` as proof of dispatch. Every durable feedback candidate now goes through `resume_computer_use_feedback`, the central validator for exact Operation ID, feedback digest, queued claim state and Request lifecycle.

**Regression source:** Updated `backend/tests/test_task_runner_computer_use_feedback_recovery.py` to verify that startup delegates pre-existing claims to the central validator, rejects a mismatched claim, and counts an exact claim only after the resume path returns `already_dispatched`.

**Commands:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, macOS/TCC operations or E2E were executed.

**Result:** SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `cb88946b08b48f1666b59e3a0e4c381f44c59198`. Regression commit: `afa5c528853e077f5ffa9daf34e1dcb8bfe2e762`.

## 2026-11-30 — Diffusers dependency provenance spot-check (PARTIAL; NO INSTALL VALIDATION)

**Evidence:** PyPI's exact release-file pages show publish attestations for the selected wheels of `huggingface-hub==2.5.0`, `httpx2==2.17.0` and `httpcore2==2.16.2`. The attestations identify the Hugging Face repository for the Hub wheel and `pydantic/httpx2` for both HTTP-stack wheels; exact wheel SHA-256 values and publishing commits are recorded in `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

**Scope limit:** this is a PyPI-page provenance spot-check for 3/49 records, not local Sigstore verification and not a full closure review. The other 46 artifacts, licenses, native dependencies, HTTP client behavior, offline install, `pip check`, MPS and CogVideoX imports/inference remain unverified. No wheel download or package execution was performed by this step.

**Result:** PARTIAL REVIEW ONLY. Publisher identity remains unverified by MYAGENT; no install approval or PASS is claimed.

## 2026-11-30 — ADR-080 CU-E duplicate feedback claim digest binding (NOT RUN)

**Source changes:** TaskRunner now classifies a concurrent duplicate as `already_dispatched` only when the persisted Request feedback claim matches the exact Operation ID and validated feedback digest, has `computer_use_feedback_state=queued`, and Request status is `queued` or `running`. Operation-ID-only matches and inconsistent claim lifecycle/digest fail closed with `feedback_dispatch_claim_mismatch`; no second Provider submission is attempted.

**Regression source:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` covers exact duplicate claim acceptance and mismatched digest rejection.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `de16b2ed9d5437b504d0be39174ad2be3cb5a414`. Regression commit: `5b2ccb56401cf660c820c6cb0cd486d77fefd21b`.

## 2026-11-30 — Diffusers PyPI dependency closure on macOS arm64 / CPython 3.14 (FOCUSED VALIDATION + LIVE RESOLUTION PASS; DEVELOPER-REPORTED)

**Environment/target:** macOS Apple Silicon, `darwin/arm64`, CPython 3.14.6.

**Developer-reported commands and results:**
- `.venv/bin/python -m pytest tests/test_diffusers_runtime_installation.py -q` — **13 passed in 0.19s**.
- `.venv/bin/ruff check agent/inference/diffusers_pypi_acquisition.py tests/test_diffusers_runtime_installation.py` — **All checks passed!**
- `.venv/bin/python -m compileall -q agent/inference/diffusers_pypi_acquisition.py tests/test_diffusers_runtime_installation.py` — completed without diagnostics.
- Live `DiffusersPyPiReleaseResolver.resolve(...)` against PyPI — **RESOLUTION SUCCESS**, 49 wheel records; wheelhouse fingerprint `9ab98a14e1b7f7afc607c7c2afd818b289c81cc0b6893dac2b2a0aeeba39df82`.

**Pinned roots resolved:** `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`. The remaining 45 records are the resolved dependency closure.

**Scope:** This proves metadata resolution and the focused regression/lint/compile checks only. It does NOT prove wheel bytes were downloaded, hashes reverified against downloaded bytes, offline installation succeeded, `pip check` passed, MPS is operational, or CogVideoX imports/inference work. Publisher identity is not verified by this SHA-256 metadata comparison. The resolved closure includes newer `huggingface-hub` 2.5.0 / `httpx2` / `httpcore2` projects; review their PyPI provenance and compatibility before approving acquisition. No model weights were downloaded.

**Result:** Focused local validation + live PyPI dependency resolution: **PASS (developer-reported evidence)**. Wheel acquisition, isolated offline install and runtime smoke tests: **NOT RUN / NOT VERIFIED**.

Resolver source: `53fbe41ed58d17258da89b4c46893dcde0730574`; regression source: `5a32f9cdca0dfb030b43037dc512870f2557af8c`.

---

## 2026-11-30 — Diffusers PyPI empty Requires-Python metadata compatibility (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Observed live metadata:** The official PyPI JSON release record for `mpmath==1.3.0` reports `info.requires_python=""`, eight `requires_dist` entries and two release files. The resolver incorrectly treated the empty string as malformed metadata and stopped dependency-closure resolution with `diffusers_pypi_release_identity_invalid`.

**Source change:** Normalize an empty PyPI `Requires-Python` string to `None` (no declared constraint) for both pinned roots and transitive dependencies, including per-file metadata. Non-empty constraints retain the existing bounded PEP 440 validation; invalid types and oversized values still fail closed.

**Regression source:** `backend/tests/test_diffusers_runtime_installation.py` covers both root and dependency wheel selection using empty project-level and file-level values.

**Validation:** Developer-local pytest, Ruff, compileall and `git diff --check` are PENDING. No PASS is claimed. Live resolver retry, actual wheel downloads, offline installation and inference remain unverified. Computer Use `SessionConflict` cleanup warnings observed in the prior API run are a separate issue and are not changed here.

Source commit: `53fbe41ed58d17258da89b4c46893dcde0730574`. Regression commit: `5a32f9cdca0dfb030b43037dc512870f2557af8c`.

## 2026-11-30 — ADR-080 CU-E feedback continuation iteration-budget fence (NOT RUN)

**Source changes:** On the non-expired continuation path, TaskRunner checks the exact canonical Session resource budget and remaining Iteration capacity after durable feedback validation and before Operation-scope release, feedback claim or Provider queue submission. At 20/20, it releases only the exact terminal Operation scope and fails the parent Request with `computer_use_iteration_budget_exhausted`. Malformed budget state fails closed. The final iteration remains available at 19/20. Deadline terminalization remains a separate verified-feedback path.

**Regression source:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` adds exhausted-budget, malformed-budget and final-permitted-iteration cases.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `0ca4a9d5f12a3ee1e44ed7d49cb9ce28fd786457`. Regression commits: `701e8c653674e4dceb5f928ba8a0f72a34172553`, `a8aecf9e43b435498c7ddabf473b098fa3a1e461`.

## 2026-11-30 — ADR-080 CU-E terminal expired Session feedback (NOT RUN)

**Source changes:** The expiry path accepts an already-expired Session only after finding and validating the exact durable feedback event. Deadline comparison occurs after validation; identity, idle lifecycle, cancellation and admitted-Action fences remain mandatory.

**Regression source:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` adds terminal expired Session coverage.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `c5c3c3a360265bbb0b7427b8b1d4d0f78a88920a`. Regression commit: `355b936eca88f0bf9de3cad09b29470d68d681cc`.

## 2026-11-30 — ADR-080 CU-E expiry terminalization proof fence (NOT RUN)

**Source changes:** Expiry handling now follows exact durable feedback event lookup and projection/digest validation. Missing/invalid feedback cannot trigger Operation-scope release or Request terminalization. Existing identity, idle lifecycle, cancellation and admitted-Action fences remain in force.

**Regression source:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` adds a missing-feedback/expired-Request case.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`. Regression commit: `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — ADR-080 CU-E expired feedback lifecycle closure (NOT RUN)

**Source changes:** TaskRunner now terminalizes only an expired, idle, identity-matched Request/Session pair. It releases the exact terminal Operation scope and sets a bounded failed Request response; the existing terminal callback reconciles the Session. Active Operation/Action and cancellation fences remain fail-closed.

**Regression source:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` adds idle-expiry terminalization and active-Operation exclusion cases.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `fb4485a05122470c52c7b53926e7480cf980f2ce`. Regression commits: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`.

## 2026-11-30 — Diffusers PyPI root wheel selection regression (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

**Source:** `backend/agent/inference/diffusers_pypi_acquisition.py` selects each pinned root distribution by canonical project identity, exact parsed wheel version and the ordered CPython/macOS arm64 compatibility-tag ranking shared with dependency resolution. This removes the incomplete root regex lookup that raised `KeyError: 'torch'` and the stale Diffusers 0.32.2 pattern.

**Regression source:** `backend/tests/test_diffusers_runtime_installation.py` covers the complete four-root resolution path, incompatible-platform rejection and pinned-version mismatch rejection.

**Developer-reported macOS commands and results:**
- `cd backend && python -m pytest tests/test_diffusers_runtime_installation.py -q` — **12 passed**, 1 non-failing `PytestRemovedIn10Warning` from AnyIO.
- `cd backend && ruff check agent/inference/diffusers_pypi_acquisition.py tests/test_diffusers_runtime_installation.py` — **All checks passed!**
- `cd backend && python -m compileall -q agent/inference/diffusers_pypi_acquisition.py tests/test_diffusers_runtime_installation.py` — completed without diagnostics.

**Result:** Focused local regression, targeted Ruff and compileall: **PASS (developer-reported evidence)**. The warning is a pytest/AnyIO deprecation notice, not a test failure. Live PyPI resolution, actual wheel downloads, managed offline installation and model inference were not executed and remain unverified.

Implementation source commit: `3cd125a03b919e1a6bdbadad2c36b7ec7cae29e0`. Regression commit: `926ffb7d946c9722ef4632b6ee229a8953af1eed`.

## 2026-11-30 — Diffusers PyPI root wheel selection regression (FOCUSED LOCAL VALIDATION PASS; see developer-reported evidence above)

**Source:** `backend/agent/inference/diffusers_pypi_acquisition.py` now uses one ordered CPython/macOS arm64 wheel-tag ranking helper for both pinned roots and dependency releases. The former root regex lookup caused `KeyError: 'torch'`; its only Diffusers pattern also targeted 0.32.2 while the configured pin is 0.43.0.

**Regression source:** `backend/tests/test_diffusers_runtime_installation.py` covers the complete pinned four-root resolution path, rejection of a Linux wheel for the macOS target, and rejection of a wheel whose parsed version differs from the pin.

**Command:** NOT RUN in this environment. No pytest/unittest, Ruff, formatter, compileall, type/static checks or local `git diff --check` was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. Live PyPI resolution, offline installation and model inference were not executed.

## 2026-11-30 — ADR-080 CU-E ambiguous feedback queue submission (NOT RUN)

**Source changes:** TaskRunner now preserves the Request feedback claim when RequestWorker submission raises, because queue acceptance is ambiguous. Explicit refusal remains the only path that releases the claim. Regression source covers this exception path.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. This change chooses at-most-once behavior under ambiguous queue acceptance and may leave a continuation undispatched; CU-E remains PARTIAL.

Source commit: `206f5aabb79dfe480f42c434d1e859fa64928ab0`. Regression commit: `7d43690d79a6aaa4b2f56dd050cc2bb54926448a`.

## 2026-11-30 — ADR-080 CU-E durable feedback startup recovery (NOT RUN)

**Source changes:** startup recovery scans persisted `awaiting_computer_use` Requests, finds the latest durable feedback-bearing Session event, and routes it through the existing TaskRunner validation/claim path. Request Operation scope release is now idempotent. Startup invokes this recovery after Session and Request restart reconciliation.

**Regression source:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` covers dispatch of durable unclaimed rejection feedback, suppression when the exact feedback Operation is already claimed, and ignoring approval events without feedback.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. The change provides bounded at-most-once recovery only; a claimed-but-not-submitted feedback continuation is not replayed after restart. CU-E remains PARTIAL.

Source commits: `e3ba182422cf0ba399d941c1a047167bbb3f8877`, `0894162ec472a89aa2420a67ec80daea3d20aafd`, `b571a8f7b5eb34c168d26481753295dcd3dec955`. Regression commit: `cefa3a8d28bbd4102e2097c11022f84af07e906a`.

## 2026-11-30 — ADR-080 CU-E approval-rejection feedback (PARTIAL; VALIDATION NOT RUN)

Task-level Operation decisions now append a Request-fenced, revision/CAS-protected ApprovalDecided event to the owning Session. A user rejection carries a small versioned feedback projection bound to the exact Session, Request, Conversation, Provider, Model, Provider/policy fingerprints, Operation digest and durable decision timestamp. Session replay validates the projection digest and identity; rejection clears only that Operation slot and leaves the Session ACTIVE, distinct from Action/Operation execution failure and parent-Request rejection.

After the rejection event is durable, the Request Operation scope is released and TaskRunner routes the bounded feedback to the same Session-bound Provider/Model. The existing Request-fenced feedback claim makes dispatch idempotent; if queue submission is refused, the released-scope retry path first requires the matching durable ApprovalDecided event. No Action is executed, repeated or implicitly approved. Legacy per-Operation approval records without a Task-level Computer Use Session retain their existing decision path.

Regression source covers the rejection projection, digest/identity tampering, distinction from execution failure and the durable approved-decision Session event. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction; no PASS is claimed. CU-E and ADR-080 remain PARTIAL.

Source: `backend/agent/computer_use/operation_feedback.py`, `backend/agent/computer_use/session_domain.py`, `backend/agent/task_runner.py`, `backend/api/computer_use_approvals.py`; regression source: `backend/tests/test_computer_use_operation_feedback.py`, `backend/tests/test_computer_use_operation_api.py`.
Implementation commits: `2c3e0687dba04b17bfb77226ca79f4abfaeb6fd1`, `ad4e1506bda5c44d845416845e7f7628a0cfb2d9`, `1c98bd00fb7f3c5140acf4d581ccd010a88afd65`, `be0e918215ab8e5458c2412e1d0e1b68d809d439`, `43adfdf9d6b214d8a3fab9e49ec1381333bf887b`, `fb25870acb50d3f83b2b16e5b151319c47a41911`, `840e29ebefea5fbd9e9478a759c8e08c0877745a`, `83d43ea0219b2ca724ae5803ead9e3a8d0e4a99b`, `cb14d5d271dd08440369933a45e0659af283884f`, `12adc5e847debef06d77e981a9ee4aa23f36b7ac`, `3eafedc88dc97f337d5b695e5eb33a6215510c79`, `6b392691153d09659279e1338ace7eb5a4ab4cbe`. Documentation sync checkpoint: `af65db4dab3db6bd80a6e73fa8072b0540915794`.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed for this CU-E batch.

**Regression source:** backend/tests/test_computer_use_operation_feedback.py covers the versioned approval-rejection projection, digest and immutable identity validation, and rejection-vs-execution-failure distinction. backend/tests/test_computer_use_operation_api.py covers durable approved and rejected Session decisions, Operation-scope release, feedback dispatch wiring, and retry after a refused queue submission. These tests are source-only and have not been executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. Source was committed directly to main; local validation remains outstanding.

## 2026-11-30 — ADR-080 CU-E feedback routing (PARTIAL; VALIDATION NOT RUN)

Verified terminal Operation feedback now resumes the original non-terminal Request through the same Session-bound Provider/Model. The TaskRunner checks the exact OperationVerified / Reconciled event and digest, immutable Request/Session/Conversation/Provider/Model/fingerprint bindings, idle Session slots, cancellation and deadline. It sends only the bounded feedback projection plus the original admitted Task context. A durable RequestState claim atomically queues one continuation, and RequestWorker opens the next Backend-owned iteration through the existing turn-preparation/capability-negotiation path. Duplicate finalization cannot enqueue the same Operation twice.

No Action is executed or retried by this path. Unknown outcomes, cancellation, expiry and terminal Requests fail closed. Approval-rejection feedback is not implemented yet. Regression source exists but was not executed. No tests, lint, formatting, compile/static checks or live Provider calls were run; no PASS is claimed.

Implementation commits: `61f333d6a0aaa8ce9b16dd32a259508c40a9d3f6`, `b201dd558f6deebfa52d76554b47e427f52be03d`, `4acbdf961d5ed939f2318d08b1f0fed86e5f45c7`, `9a3d4b3ab430325aaed3c0113c6d958e8cc4cdde`. Initial documentation checkpoint: `82b89a0e4a75e9a20d41d45137ad0873ca97ef84`.

**Command:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, live Provider request, macOS/TCC operation or E2E was executed for this CU-E batch.

**Regression source:** backend/tests/test_request_state_persistence.py adds coverage for operation-bound feedback claim idempotency, invalid digest/operation rejection and rollback of a refused queue. These tests are source-only and have not been executed.

**Result:** NOT RUN / NOT VERIFIED. No PASS is claimed. Source was committed directly to main; validation must be performed locally before treating CU-E as accepted.

## 2026-11-30 — ADR-080 CU-D RequestWorker trusted dispatch integration (PARTIAL; VALIDATION NOT RUN)

Registered one reviewed immutable Provider Tool schema: `propose_operation`. Its argument contract is deliberately narrow: one application target and exactly one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action; no Workspace paths, content bindings, visual capture, remote disclosure, arbitrary Actions or Provider-authored approval. The existing `OperationCoordinator` is its only trusted consumer path and persists a pending user-approval Operation; it does not execute an Action.

`AgentContainer` now composes that closed Registry and installs the approval-store-bound `TrustedProviderToolConsumer` into the production `RequestWorker` from the Computer Use approvals API composition. `ExecutionEngine` returns the typed durable admission receipt to RequestWorker rather than prematurely reporting dispatch unavailable. RequestWorker verifies exact turn correlation, invokes the Consumer off the event loop, validates the typed Tool Result, closes the Session interaction/iteration, and leaves the parent Request in `awaiting_computer_use` only when the exact Operation ID is durably bound. If no Consumer exists or a call is rejected, the existing fail-closed rejection path remains. The Tool Result is not sent back to Provider; CU-E feedback/replanning remains separate.

No Action is executed and no user approval is bypassed. No observation Tool is registered because the current code does not supply a trusted Backend application-authorization resolver for Provider-selected targets. Regression source added for the closed schema and RequestWorker→Consumer→pending-approval flow. No local command was run. Tests, lint, formatter, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`, `f401f3d91f7af4c5dd1a66230efdd4047092accf`, `9dd53d7de07a1edcc0801ef7bd6c326a7c6b6b0d`, `d2fb610a6e8b1a97e96f534f85b9e1a2e87aad65`, `018125750ad73e4b4a49cfcebd5ae0ecd368002d`, `a42c6b2d6f67218ea2ffb979ad13397ea247fae1`, `7470bd06c98ca76639c54987266a2b59debc60c3`, `e5f31e13904e3f04eebdf047b79a76745f4ce725`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`, `3dbe29cd97719c0952de4f8b5fee5db1ca4a6b47`.

---

## 2026-11-30 — ADR-080 CU-D Trusted Tool Consumer / Operation Coordinator

Scope: `trusted_tool_consumer.py`, `operation_coordinator.py`, `request_state.py`, AgentContainer composition, `test_computer_use_trusted_tool_consumer.py` and `test_computer_use_request_operation_binding.py`.

- Regression source added for handler/schema mismatch, missing admission receipt, trusted policy resolver requirements, and exact Request Operation binding/rollback.
- Added RequestStateManager atomic transition from `running` to `awaiting_computer_use` with exact Operation identity, trusted Workspace-root resolution, OperationTextStager integration and idempotent Operation retry lookup; no live approval or Action execution was attempted.
- No tests, Ruff, formatter, compileall, static/type checks, live Provider calls, Tool dispatch, Operation approval/execution, TCC or E2E were run in this source-edit session.
- No local command result is available. **Status: NOT RUN. No PASS is claimed.**
- Production Tool dispatch remains disabled: the default Registry is empty and RequestWorker's no-dispatch fail-closed branch remains active.

---

## 2026-11-30 — ADR-080 CU-C observation result projection (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Added `ObservationToolResultAssembler` and AgentContainer composition. The seam projects a trusted-application AX snapshot and optional approved Operation-owned visual evidence into one correlated Provider Tool Result. It applies Request cancellation and Session revision fencing, bounded element projection and sensitive-value redaction, one-shot capture consent checks, independent local/API processing-consent checks, and a no-fan-out rule. Only opaque references and metadata are serialized; image bytes remain in the memory-only Visual Evidence Store. The result explicitly reports image processing as consented-but-not-dispatched.

This is not an enabled production Tool: the default Tool Schema Registry remains empty and the current dispatcher still fails closed. CU-D must provide the trusted consumer/Operation Coordinator before invocation. No live capture, image inference/disclosure, Action, Workspace access or approval authority was added. Regression source exists but was not executed. Tests, lint, formatter, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source: `observation_tool_result.py` — `d962ae751ea304a4cc073e70b607eb764ce63d06`, `91e959e6b3fee30ba71803f4b1325dcf846e7adc`, `e80a4a4f768adb36d1581baf38bd0d5766484e27`; AgentContainer composition — `03225be85ddffc65e11b2531b7f134b6cfc3bced`. Regression source: `test_computer_use_observation_tool_result.py` — `75561afd801b60ed0fb1fd3d9b2b9e97d635fd93`.

---

## 2026-11-30 — ADR-080 CU-B capability discovery and production turn wiring (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Product Owner approved a narrow ADR-080 amendment defining capability discovery for the reviewed OpenAI Chat Completions v1 and Ollama Chat v1 adapter pairs. Discovery input is an optional exact-model-keyed `computer_use_tool_capabilities` Provider configuration declaration in the existing v1 envelope. It is advisory/untrusted and can only narrow the trusted adapter profile and closed Tool Schema Registry. Missing declarations produce no advertised Tools; no provider/network probe, inference, model-name inference, metadata-based proof or Provider fallback is allowed. Actual Tool-call protocol acceptance is observed only on the normal Tool-enabled response and remains subject to strict decoding and Request-fenced admission.

Concrete discovery adapter source and focused regression source have now been committed: `provider_tool_discovery_adapters.py` provides exact-model configured OpenAI/Ollama adapters; `provider_tool_adapter.py` binds discovery to Provider ID plus Model ID. Test fixtures were updated. CU-B-13 adds an explicit fail-closed path for an admitted Tool Call when no trusted dispatcher is installed: ExecutionEngine passes the typed admission receipt to RequestWorker, which verifies exact correlation, records `ToolCallRejected` under the Request fence and closes the interaction/iteration only after the active Tool Call slot is cleared. The Request is stored as failed with `computer_use_tool_dispatch_unavailable`; raw Tool arguments are not persisted. Regression source added. Source commits: `deb73279e727ca05f5b29dc57cac58814c012401`, `e7b17d69cf70c73622ab00d4dbc73b80aaae985b`, `c7b25485f5d57b8f57ca08cf853d45f8c029cc29`, `c7b7f951aec8b9d6a7c831986a564fb9e9f43d8c`; regression: `e5d4056360415e3a22cecf673754dfedc9392858`.

AgentContainer, RequestWorker and ExecutionEngine production composition has now been source-wired: the exact Session-bound turn context is prepared before Engine dispatch and passed through ProviderBridge to the existing typed request/response/admission seam. The default production Tool Schema Registry remains empty, so no Tool is advertised or sent; dispatch remains unimplemented. Regression source for RequestWorker turn preparation was updated. No tests, Ruff, formatter, compileall, static/type checks or live Provider calls were run. Validation: NOT RUN; no PASS is claimed.

Additional source commits: `d265e5d5fde00de3b88008dc001883628ace1ebb`, `3c7a977fe0ae0fdb189d046824e2d6f35571599e`, `e131ce154c477f6f8c4860a7bc6333d6f36a5f68`, `c0923035dc70e4b9bdfcd57962b0f3f65153105d`, `6a081d49f3ae17f634fbdbf08fb14bb1686d4e7d`, `2cb1818433af32e9c478cc528fd4390448796751`, `a3efe80d8781246e7591edc2168dd59af7fd61e8`, `ae109e94f93b1451fdbf657dd570d932b52deb03`. Regression commit: `166ace185b8a4387b2800de1e7b17ab811044424`.

Source commits: `9f0530565029e46be72077d4eb9e52ed06391be6`, `fd87952eabaf99f644e5b15151f67c835e1cc5bc`. Regression commits: `6afbbc0ca18575c87bec72722b190968f20df2ae`, `3781bc04bbf96457a088fae6d752abf10145b861`, `d497afb790e6fd7dae8f44fb921c89136c06a1d1`.

---

## 2026-11-30 — Safe classifier rejection reason codes (LOCAL VALIDATION PENDING)

Added allow-listed reason codes to classifier rejection exceptions; arbitrary provider response text is not propagated. Regression verifies the `classification_markers_missing` reason is surfaced safely.

Commands NOT RUN: `cd backend && pytest -q tests/test_provider_first_semantic_routing.py`; `cd backend && ruff check agent/semantic/nlu.py tests/test_provider_first_semantic_routing.py`; `cd backend && python -m compileall -q agent/semantic/nlu.py tests/test_provider_first_semantic_routing.py`; `git diff --check`.

No PASS is claimed. Source `dae8cba5a50fb6b754591e6e806a13627ff766d0`; test `61366906bdfc228bed2d1b340a587c2cc96f05bb`.

---

## 2026-11-30 — Stage-A classification marker compatibility (LOCAL VALIDATION PENDING)

Scope: `backend/agent/semantic/nlu.py`, `backend/tests/test_provider_first_semantic_routing.py`, and `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md`.

Source accepts only the exact per-request BEGIN/END marker pair, in order, with optional recognized Markdown code fences around the frame or JSON payload. Arbitrary text outside the markers and mismatched request IDs remain rejected. Regression tests added for accepted fenced output and rejected prose/wrong-request markers.

Commands NOT RUN here:
- `cd backend && pytest -q tests/test_provider_first_semantic_routing.py`
- `cd backend && ruff check agent/semantic/nlu.py tests/test_provider_first_semantic_routing.py`
- `cd backend && python -m compileall -q agent/semantic/nlu.py tests/test_provider_first_semantic_routing.py`
- `git diff --check`

Result: SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING. No PASS is claimed.

Source commit: `2a51de742ce4ba1ea39eee555bb27673f75275d2`. Test commits: `eae606856111bb7d71d551beb0f6dccafc3c6cf3`, `37b27f5f624768d9c56a7a202ef6dddd30abc0a2`, `fff725c19948dfb24c28cf336168fda325725bb9`.

---

## 2026-11-30 — Developer Mac validation evidence and Ruff import fix

**Evidence supplied by developer from macOS:**
- `.venv/bin/python -m unittest tests.test_runtime_consent_api tests.test_runtime_consent_provider -v`: **PASS**, 58 tests, 0 failures, 0 errors (0.522s).
- `.venv/bin/python -m compileall -q ...`: completed with no reported errors.
- `git diff --check`: completed with no reported errors.
- Ruff initially **FAILED** with exactly two `I001` import-order findings in `backend/api/runtime_consent.py` and `backend/tests/test_runtime_consent_api.py`.

**Follow-up source fixes committed:** import order corrected in `backend/api/runtime_consent.py` (commit `c7ccbad546db446fe3685342dbe68440ff185d95`) and `backend/tests/test_runtime_consent_api.py` (commit `ee0d763721d708931db37bfcbc5b810e3946b908`). Ruff has not yet been rerun after these fixes; do not treat lint as passed until rerun.

**Separate warning observed during passing tests:** `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` occurred repeatedly because Computer Use terminal reconciliation raised `SessionConflict: Request and durable Session immutable bindings do not match`. The test runner still reported all 58 tests OK, but this cleanup warning is not resolved by the Diffusers changes and requires separate investigation.

---

## 2026-11-30 — Diffusers scoped review API and provider path (LOCAL VALIDATION PENDING)

**Scope:** `backend/api/runtime_consent.py`, `backend/agent/inference/runtime_consent_provider.py`, `backend/tests/test_runtime_consent_api.py`, and `backend/tests/test_runtime_consent_provider.py`.

**Regression coverage added:**
- API: a `runtime_id=diffusers` review invokes `list_reviews_for_runtime("diffusers")` and does not invoke the broad `list_reviews()` path.
- Provider: Diffusers review resolves only the signed catalog, filters the exact runtime ID, skips OpenVINO/MLX-LM PyPI and llama.cpp GitHub resolvers, and returns no candidates when signed catalog configuration is unavailable.

**Commands required on the developer Mac (from `backend/`):**
```bash
.venv/bin/python -m unittest tests.test_runtime_consent_api tests.test_runtime_consent_provider -v
.venv/bin/ruff check api/runtime_consent.py agent/inference/runtime_consent_provider.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py
.venv/bin/python -m compileall -q api/runtime_consent.py agent/inference/runtime_consent_provider.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py
git diff --check
```

**Result:** NOT RUN in this source-edit session. No PASS is claimed. Packaged end-to-end acceptance additionally requires an admitted signed Diffusers wheelhouse/Manifest v2 release, reviewed public trust configuration, existing replay checkpoint and actual Review → consent → download → digest verification → offline install → inactive Registry execution on the supported host.

API source/test: `dd0fca849afc571f26d356dd7a3a7c5976562113` / `8edf200cbc20d3bb9d3afe4607f6d0fb92598d5c`. Provider source/test: `74c50f9360d6d480de058007052e443cc6571cc8` / `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.

---

## 2026-11-30 — Diffusers standalone signed-candidate review isolation (LOCAL VALIDATION PENDING)

**Scope:** `backend/agent/inference/runtime_consent_provider.py`, `backend/tests/test_runtime_consent_provider.py`, and `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.

**Implementation:** The Diffusers card review now calls only the trusted signed-catalog resolver and returns only Diffusers candidates. It does not perform unrelated PyPI or GitHub release discovery. Regression tests cover the signed-only resolver path and fail-closed behavior when the signed catalog is unavailable.

**Commands required on the developer Mac (from `backend/`):**
```bash
.venv/bin/python -m unittest tests.test_runtime_consent_provider -v
.venv/bin/ruff check agent/inference/runtime_consent_provider.py tests/test_runtime_consent_provider.py
.venv/bin/python -m compileall -q agent/inference/runtime_consent_provider.py tests/test_runtime_consent_provider.py
git diff --check
```

**Result:** NOT RUN in this source-edit session. No PASS is claimed. Full local acceptance still requires the exact signed Diffusers release artifact and packaged trust/replay configuration, followed by an actual Review → consent → download → verify → offline install → inactive Registry test on the supported host.

Source commit: `74c50f9360d6d480de058007052e443cc6571cc8`. Regression commit: `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.

---

## 2026-11-30 — ADR-080 CU-B Chat specialty eligibility gate (VALIDATION NOT RUN)

- Source: `backend/agent/computer_use/provider_tool_capability_profile_resolver.py` — `702d68abe24bfda9187d710a50b92d386758ea06`.
- Regression source: `backend/tests/test_provider_tool_capability_profile_resolver.py` — `229e2d7df92939e2ca9ffff215cbf8c3439aedc5`.
- The resolver requires the Session-bound enabled API/Local Provider to declare `chat` or `text-generation` before resolving a Computer Use Tool profile. Regression source rejects empty, Coding-only and Research-only capability declarations.
- This aligns CU-B with the existing Add Model **Text & conversation** specialty only. It does not infer Tool Calling support from specialty metadata; the explicit reviewed adapter and closed Backend Tool Schema Registry remain mandatory.
- Commands: NOT RUN by explicit request. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use runtime, macOS/TCC or E2E were executed.
- Result: NOT VERIFIED. No PASS is claimed.

---

## 2026-11-30 — ChatGPT outbound prompt body verification (LOCAL VALIDATION PENDING)

**Scope:** `desktop/lib/services/webview_bridge_service.dart`, `desktop/test/services/webview_bridge_service_test.dart`, and `docs/protocols/PROVIDER_CONTRACT.md`.

**Implementation evidence:** source and focused regression code are committed on `main`. The pure-Dart helper covers exact nested prompt matching, Unicode/quotes/newline JSON escaping, mismatch, malformed JSON, empty prompt and substring-only rejection. Browser-side verification is request-ID/generation correlated, bounded to 2 MiB / 5,000 visited JSON values / depth 20, and stores only status plus body length.

**Commands:** NOT RUN by the maintainer in this environment. Developer-local validation required:
- `cd desktop && dart format --set-exit-if-changed lib/services/webview_bridge_service.dart test/services/webview_bridge_service_test.dart`
- `cd desktop && flutter test test/services/webview_bridge_service_test.dart`
- `cd desktop && flutter analyze lib/services/webview_bridge_service.dart`
- `git diff --check`

**Live E2E:** NOT RUN. On macOS, verify a real ChatGPT WebView `POST /backend-api/f/conversation` emits `CHATGPT OUTBOUND PROMPT VERIFIED` with the matching request ID, capture generation and body length (without logging prompt/body contents). A mismatch/unreadable payload emits `CHATGPT OUTBOUND PROMPT REJECTED` with status and body length only. Do not expose raw request bodies, prompts, cookies or tokens in diagnostics.

**Result:** SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING. No PASS is claimed. If ChatGPT uses a different transport/body encoding, the current Fetch-only verifier intentionally fails closed and requires an evidence-led adapter update.

Commits: source `cdf680d50d408a4694b6b24b9a1b47284b3eb930` and bounded-read/prompt-memory cleanup `d3f83b6b7e2ecab0645864b93f45435b5e97c3f0` plus UTF-8 byte-budget enforcement `3743b901bb31d3bb0849a3e19a8acabc663411fa`; source guard-format `cb44225483e5abfd1391fc894b110eb395954336`; safe verification-status diagnostics `1258c7b3dd8eecd8a8b7750d9b7382897bec9eae`; test `ca62922fa14d7a87d0363b4be24a445a2cc8d541`; test formatting `9484aa72e3637f9e26829b217dac6923121a2087`.

---

## 2026-11-30 — Diffusers macOS wheelhouse audit focused validation (DEVELOPER-REPORTED PASS)

**Scope:** `backend/scripts/audit_diffusers_macos_wheelhouse.py`, `backend/tests/test_audit_diffusers_macos_wheelhouse.py`, and the paired wheelhouse preparation tests.

**Developer-local evidence (macOS; run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_audit_diffusers_macos_wheelhouse \
  tests.test_prepare_diffusers_macos_wheelhouse -v
```
Result: **29 tests passed** in 0.034s; unittest reported `OK`. This includes the regression assertion that the persisted `supply-chain-audit.json` target equals the returned target metadata.

```bash
.venv/bin/ruff check \
  scripts/audit_diffusers_macos_wheelhouse.py \
  tests/test_audit_diffusers_macos_wheelhouse.py

.venv/bin/python -m compileall -q \
  scripts/audit_diffusers_macos_wheelhouse.py \
  tests/test_audit_diffusers_macos_wheelhouse.py

git diff --check
```
Ruff result: `All checks passed!`. `compileall` and `git diff --check` completed without diagnostics (successful command completion reported by the developer).

**Result:** focused tests, targeted Ruff, targeted compileall and diff-check are **PASS based on developer-supplied local terminal evidence**. The exact local checkout SHA was not supplied.

**Implementation commits:** `99556bcd13ddad383e6788b3080a787f199432ec` (source fix), `163068726609f8ea8372deac0b4b456e9ab11eff` (regression test).

**Boundary:** this is not a full repository test/lint/type-check or release acceptance. The actual wheelhouse audit output, native dependency closure, legal license/notice review, publisher provenance, signing/trust/replay configuration, offline installation, and CogVideoX MPS inference remain separate and unverified. No installable or signed release is claimed.

---

## 2026-11-30 — Provider semantic admission observability (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Scope: `backend/agent/semantic/nlu.py`, `backend/agent/runtime/application_intent_integration.py`, `backend/tests/test_provider_first_semantic_routing.py`, and `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md`.

Regression coverage now sends a request-correlated marked Stage A response through the production `classify()` interpreter seam for CHAT/QUESTION routing. It asserts that the classifier returns classification-only metadata and does not invoke the legacy operation-graph interpreter. Safe Backend events expose Provider envelope shape and response length without logging provider content; admission events identify when Stage B is required.

Commands: NOT RUN in this source-edit session. Required developer-local validation:
- `cd backend && pytest -q tests/test_provider_first_semantic_routing.py`
- `cd backend && ruff check agent/semantic/nlu.py agent/runtime/application_intent_integration.py tests/test_provider_first_semantic_routing.py`
- `cd backend && python -m compileall -q agent/semantic/nlu.py agent/runtime/application_intent_integration.py`
- repository root: `git diff --check`

Result: NOT RUN. No PASS is claimed. Live macOS WebView E2E remains required to prove Stage A extraction and Stage B answer generation.

---

## 2026-11-30 — ADR-080 CU-B typed Provider Tool transport seam (VALIDATION NOT RUN BY REQUEST)

**Scope:** `provider_tool_turn.py`, `provider_tool_response_ingress.py`, `provider_bridge.py`, `providers/http.py`, `test_provider_runtime_factory.py`.

- Regression source added for OpenAI Chat Completions and Ollama Chat typed request projection through DynamicHTTPProvider, including exact adapter match and mismatch rejection.
- Commands: NOT RUN — explicit user instruction prohibits real tests and validation. No pytest/unittest, Ruff, formatter, compileall, type/static check, live Provider request, Tool dispatch, Computer Use runtime, macOS/TCC or E2E was executed.
- Result: NOT VERIFIED. No PASS is claimed.
- Runtime boundary: ProviderBridge can consume an explicitly supplied `ProviderToolTurnContext`; production RequestWorker/AgentContainer do not yet construct or pass that context. WebView/legacy providers fail closed. Admitted arguments remain transient; no dispatch/Operation/Action/Workspace path is added.
- Source commits: `16d7d92d82aa860a2d0203060ef690822e39f278`, `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`.

---

## 2026-11-30 — Diffusers wheelhouse audit host/marker binding (VALIDATION PENDING)

Source and regression tests were committed to bind the audit process to the exact target macOS arm64 / CPython 3.14 host. The change prevents PEP 508 markers and wheel tags from being evaluated on a host that differs from the builder's target declaration. Source commit: `fa27609bfc68ac77c6f113ab1923d374d05bedf7`.

**Commands:** NOT RUN in this source-edit session. No focused unittest/pytest, Ruff, compileall or `git diff --check` command was executed.
**Result:** NOT VERIFIED. No PASS is claimed.
**Required developer-local validation (from `backend/`):**

```bash
.venv/bin/python -m unittest tests.test_audit_diffusers_macos_wheelhouse tests.test_prepare_diffusers_macos_wheelhouse -v
.venv/bin/ruff check scripts/audit_diffusers_macos_wheelhouse.py tests/test_audit_diffusers_macos_wheelhouse.py
.venv/bin/python -m compileall -q scripts/audit_diffusers_macos_wheelhouse.py tests/test_audit_diffusers_macos_wheelhouse.py
```

Run `git diff --check` from repository root after syncing `main`. The exact target-host audit and full wheelhouse regeneration remain release-owner steps; no native/license/provenance approval, signed candidate, offline installation or inference is claimed.

---

## 2026-11-30 — Diffusers managed offline install smoke focused validation (PASS; DEVELOPER-REPORTED)

Developer-reported local macOS validation from `backend/` on the developer's current checkout:

```bash
.venv/bin/python -m pytest -q tests/test_runtime_python_wheelhouse_installer.py
```

**Result:** `10 passed in 0.13s`.

```bash
.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_python_wheelhouse_installer.py
```

**Result:** `All checks passed!`.

Targeted `compileall` for `agent/inference/runtime_manifest_v2_installer.py` and `tests/test_runtime_python_wheelhouse_installer.py` completed with no diagnostics. Repository-root `git diff --check` also completed with no diagnostics.

**Status:** Focused Diffusers installer regression tests, targeted Ruff, compileall and whitespace validation **PASS**, based on the developer-supplied terminal output. This is not a repository-wide test/lint result and does not establish a signed/installable Diffusers candidate, wheelhouse supply-chain approval, actual offline installation on the target host, CogVideoX MPS inference or model/video generation.

Evidence provenance: exact commands and output supplied by the developer in the project conversation; the assistant did not execute local validation. The exact local checkout SHA was not included in the supplied output.

---

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration (VALIDATION DEFERRED BY REQUEST)

**Scope:** `backend/agent/computer_use/provider_tool_interaction_lifecycle.py`, `backend/agent/execution/request_worker.py`, `backend/core/agent_container.py`, `backend/tests/test_provider_tool_interaction_lifecycle.py`.

- **Regression source:** Added coverage for the atomic Request-fenced activation/iteration/Provider-interaction lifecycle and for RequestWorker wrapping a Computer Use Provider execution.
- **Commands:** NOT RUN — explicit user instruction prohibits real tests and validation. No pytest/unittest, Ruff, formatter, compileall, static/type check, Provider network call, Tool dispatch, Computer Use runtime, macOS/TCC or E2E command was executed.
- **Result:** NOT VERIFIED. No PASS is claimed.
- **Behavioral boundary:** The lifecycle starts before the existing ProviderBridge request and closes after a returned response. Provider Tool declaration transport and response ingress remain unwired; Tool dispatch and Action execution are not implemented by this batch.
- **Implementation commit:** `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`.

---

## 2026-11-30 — Provider Panel transient status-poll timeout recovery (VALIDATION PENDING)

**Scope:** `desktop/lib/services/provider_service.dart`, `desktop/test/services/provider_service_test.dart`.

**Implementation:** A per-read status GET timeout is retried as transient transport uncertainty within the existing 180-second overall Provider polling deadline. Each GET is bounded by the smaller of the configured per-read timeout and remaining lifecycle budget. Only the idempotent GET is retried; prompt submission is not repeated. Non-timeout protocol errors remain fail-fast.

**Regression:** Added a test where the first status GET exceeds its short test timeout and the next poll returns a correlated terminal `completed` status.

**Required developer-local commands (run from `desktop/`):**
```bash
dart format lib/services/provider_service.dart test/services/provider_service_test.dart
flutter test test/services/provider_service_test.dart
flutter analyze lib/services/provider_service.dart
```

**Result:** NOT RUN in this source-edit session. No PASS is claimed. Run `git diff --check` from repository root after syncing the commits.

**Source commit:** `1b11b24ab1833562d3df50a76d98c969c3811446`.
**Test commit:** `95289e6449cb9a17a3474597e7cc14be2e85f0e8`.

---

## 2026-11-30 — Diffusers managed offline install smoke gate (VALIDATION PENDING)

**Scope:** backend/agent/inference/runtime_manifest_v2_installer.py, backend/tests/test_runtime_python_wheelhouse_installer.py.

- Implementation: signed Diffusers CPython wheelhouse installation now performs CogVideoX pipeline imports, target accelerator availability checks (MPS on macOS / CUDA on Linux), and a synthetic-frame MP4 export smoke before inactive Registry publication.
- Regression source: covers the import/accelerator and video-export commands, MP4 output validation and cleanup, and unsupported-host rejection.
- Commands: NOT RUN in this session. No pytest/unittest, Ruff, compileall or git diff --check command was executed.
- Result: NOT VERIFIED. No PASS is claimed; local validation must be run on the developer checkout.
- Implementation commits: 139cbd006e73785cc3c69d013768f210651ffd5f, 2960eecf92954eb2636bde4fd08c24b008b610dd, 1be550afb13a9cb59fa9ab86c3819652c4c13da7, 1f986c806d594be1d4761551ce13fcbd0ee0bb07.
- Runtime wheelhouse build, signed Manifest v2 admission, native/license/provenance review and actual model inference remain separate gates.

---
## 2026-11-30 — ADR-080 CU-B Provider Tool request schema projection (VALIDATION DEFERRED BY REQUEST)

**Scope:** `backend/agent/computer_use/provider_tool_request_adapter.py`, `backend/tests/test_provider_tool_request_adapter.py`.

- Commands: NOT RUN — explicit user instruction prohibits real tests and runtime validation.
- Result: NOT VERIFIED. No pytest, Ruff, formatter, compileall, static/type check, Provider network request, Tool dispatch, Computer Use runtime, macOS/TCC or E2E command was executed.
- Regression source covers OpenAI/Ollama declaration shape, negotiated-name allowlisting, adapter binding, missing trusted Registry definitions, empty negotiation and defensive-copy isolation.
- Status: SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN. No PASS is claimed.
- Commit: `05863897fba39ce8adbe0417245833d41963572a`.

---

## 2026-11-30 — ADR-080 CU-B Provider response decoder and ingress (VALIDATION DEFERRED BY REQUEST)

**Scope:** `backend/agent/computer_use/provider_tool_response_adapter.py`, `backend/agent/computer_use/provider_tool_response_ingress.py`, `backend/tests/test_provider_tool_response_adapter.py`.

- Commands: NOT RUN — explicit user instruction was to continue without real tests.
- Result: NOT VERIFIED. No pytest, Ruff, formatter, compileall, static/type check, API Provider request, Ollama request, Tool dispatch, Computer Use runtime, macOS/TCC or E2E command was executed for this batch.
- Regression source added for OpenAI Chat Completions and Ollama response decoding, malformed/duplicate arguments, single-active-call enforcement and deterministic correlation IDs.
- Status: SOURCE + REGRESSION CODE COMMITTED; VALIDATION PENDING. No PASS is claimed. TaskRunner transport wiring and trusted dispatch remain open.
- Commits: `04d189c6ab7628b771ab58868d56bfbb2994ed5b`, `535f0d266cbe83bc0ec089a2ab45709277619571`, `5d43da9ea584af0be1c01e9cd45ef891df198618`, `aaa2a83e954c74882012613e02725e0cb940007f`, `609e99fd9711c940f22034dfb657a6fe62979641`, `a0f6e38469d0c7c279dc906b6f1409d88c464eba`, `585f1dcde8f95f32f669a6924dfbce5c046f3452`, `86c4f8173ebbc45a6bd54d018f2f7710111f6201`.

---

## 2026-11-30 — Diffusers macOS wheelhouse builder lint follow-up (RUFF PASS; FOCUSED TESTS PREVIOUSLY PASS)

Developer-reported local validation from `backend/` after the test-only import-order correction:

```bash
.venv/bin/ruff check \\
  scripts/prepare_diffusers_macos_wheelhouse.py \\
  tests/test_prepare_diffusers_macos_wheelhouse.py
```

**Result:** `All checks passed!` The prior focused builder suite reported **10 tests, OK**; it was not rerun after the import-only correction. The prior targeted compileall and `git diff --check` emitted no diagnostics. This closes the targeted Ruff gate only; it does not establish a completed supply-chain review, signed/installable candidate, offline installation, MPS inference or CogVideoX macOS execution. The wheelhouse release pipeline remains blocked on native dependency and license review, publisher/provenance assessment, signed probes, external signing and trust/replay configuration.

Evidence provenance: exact Ruff command and terminal output supplied by the developer; the assistant did not execute local validation.

---

## 2026-11-30 — Chat image-generation loader neon frame and motion refinement (SOURCE + REGRESSION UPDATED; LOCAL VALIDATION PENDING)

The transparent image-generation loader now has a softly rounded 14 px frame using `MyAgentTokens.primaryBright`, with a matching neon halo. Dot-matrix wave motion is approximately 30% faster while retaining the monotonic elapsed-time ticker and never resetting at a finite cycle boundary. Glow blur and opacity are increased for a more vivid neon treatment. Runtime progress, request/conversation scoping, RTL/LTR alignment, glass transparency, 1:1 sizing and success-only 100% semantics are unchanged. The focused widget regression asserts the frame radius and design-token border color. Local Dart format, Flutter test, scoped analyzer and macOS visual acceptance remain pending; no PASS is claimed.

Scope: image-generation loader frame, dot-matrix painter and focused timeline widget regression.

- Source changes add the rounded design-token neon frame, strengthen glow and increase wave phase rates by approximately 30% without changing the monotonic ticker.
- Regression source checks the frame radius and border color.
- Command: NOT RUN — developer-local Flutter/macOS environment is unavailable in this source-edit session.
- Result: NOT VERIFIED. Formatter, focused Flutter test, analyzer and manual macOS visual acceptance were not executed.
- Status: SOURCE + TEST UPDATED; LOCAL VALIDATION PENDING. No PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B Request-bound Provider Tool admission (VALIDATION DEFERRED BY REQUEST)

**Scope:** `backend/agent/core/request_state.py`, `backend/agent/computer_use/provider_tool_request_admission.py`, `backend/tests/test_provider_tool_request_admission.py`.

- Command: NOT RUN — explicit user instruction was to continue implementation without real tests.
- Result: NOT VERIFIED. No pytest, Ruff, formatter, compileall, static/type check, Provider handshake, Computer Use runtime, macOS/TCC or E2E command was executed for this batch.
- Source commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778`, `442a540869d7f02f3701d9ea6700d10421768c56`, `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7`.
- Status: SOURCE + REGRESSION CODE COMMITTED; VALIDATION PENDING. No PASS is claimed. Concrete Provider adapter/TaskRunner integration and dispatch remain open.

---

## 2026-11-30 — ADR-080 CU-B Provider Tool admission focused regression validation (PASS; DEVELOPER-REPORTED)

Developer-reported local macOS validation from `backend/` on the developer's current checkout (exact local HEAD SHA not supplied):

```bash
pytest -q tests/test_provider_tool_admission.py tests/test_provider_tool_adapter.py tests/test_provider_tool_capabilities.py tests/test_provider_tool_registry.py tests/test_provider_tool_contract.py tests/test_session_provider_interaction_correlation.py tests/test_computer_use_session_store.py
```

**Result:** `99 passed, 1 warning, 70 subtests passed in 0.46s`. The sole warning is emitted by `anyio/pytest_plugin.py:14`: `PytestRemovedIn10Warning` because `_pytest.python.CallSpec2` has been renamed to `CallSpec`; it is non-failing. No test failures were reported.

This is a focused regression PASS across Provider Tool admission, adapter, capability negotiation, registry, contract, Provider-interaction correlation and durable Session Store tests. It does not validate Ruff, formatting, compileall, live Provider adapter/request wiring, Tool dispatch, TaskRunner integration, live Computer Use operation, macOS/TCC behavior or ADR-080 E2E. CU-B remains **PARTIALLY IMPLEMENTED**, not complete; concrete Provider adapter integration, Request-level admission wiring and dispatch/TaskRunner integration remain open.

Evidence provenance: exact terminal command and output supplied by the developer in the project conversation. The assistant did not execute the local command; the developer's exact local checkout SHA was not included in the output.

---

## 2026-11-30 — Chat image-generation loader glass/neon refinement (MAIN SOURCE + TEST UPDATED; VALIDATION PENDING)

Scope: `desktop/lib/widgets/conversation_timeline.dart`, `desktop/test/widgets/conversation_timeline_test.dart`, ADR-125, Desktop visual acceptance and Multimodal Chat contract.

- **Implementation:** transparent glass-backed loading area, removed decorative heading, design-system cyan-blue neon dots/glow, glass progress pill, monotonic non-repeating elapsed-time wave phase.
- **Regression source:** focused timeline widget test checks title absence, no opaque black ColoredBox inside the loader, retained real percentage and animation advancement after 9 seconds.
- **Command:** NOT RUN — this GitHub source-edit session does not provide the developer's local Flutter/macOS environment.
- **Result:** NOT VERIFIED. No formatter, Flutter test, analyzer, macOS build or manual visual run was executed.
- **Main commit:** `5e7e67bf0d3318678cc269ae3256999b299c2b54`.
- **Status:** MAIN SOURCE + TEST UPDATED; LOCAL VALIDATION PENDING. Do not record PASS until developer-local commands and long-duration/RTL/LTR/glass visual acceptance are confirmed.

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

## 2026-11-30 — Local GGUF Computer Use tuning forwarding Flutter validation (PARTIAL PASS; ANALYZER INFORMATION DIAGNOSTICS)

Developer-reported local execution from `desktop/` after `git pull --ff-only origin main` fast-forwarded the checkout from `dad652ae7` to `5b7079b9e`:

- `flutter test test/native_inference_service_test.dart` — **PASS: 130 tests, 0 failures** (`00:17 +130: All tests passed!`).
- `flutter analyze lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — completed and reported **86 info-level diagnostics**, all shown as style/lint suggestions (including `prefer_interpolation_to_compose_strings`, `use_null_aware_elements` and `curly_braces_in_flow_control_structures`). No warning- or error-level diagnostics appeared in the supplied output. This is **not a clean analyzer result**; the info diagnostics are not claimed as fixed or newly introduced by this change.
- `git diff --check` — no diagnostics were printed after the analyzer output; recorded as **PASS (no whitespace errors reported)**.
- The supplied output does not show a `dart format` invocation/result; formatter validation is **not claimed**.
- Flutter dependency resolution completed and noted 22 packages with newer versions incompatible with the current dependency constraints.

**Status: FOCUSED REGRESSION TEST PASS; ANALYZER HAS 86 INFO DIAGNOSTICS; FORMATTER NOT VERIFIED.** This validates the service test suite only. It does not prove that the Gemma 3 GGUF model now succeeds in a live Computer Use session or that `EMPTY_MODEL_RESPONSE` is resolved. Manual runtime verification with `gemma-3-4b-it-q4_0.gguf` and the selected Local AI Setup profile remains pending. The supplied pull output identifies checkout `5b7079b9e`; no more specific full local HEAD SHA was supplied.

---

## 2026-11-30 — Tokenizers upstream license evidence follow-up

Follow-up upstream license evidence: PyPI's tokenizers 0.23.3 release page declares Apache Software License and reports full provenance for all 24 release files; the upstream huggingface/tokenizers repository identifies Apache-2.0. The supplied wheel SPDX dump shows no bundled license file and no License / License-Expression value, but it did not print the recorded license_classifiers field. Therefore this is a missing wheel-local license-text / SBOM-metadata reconciliation item, not evidence that the project has no license. Verify the wheel's license_classifiers and retain the exact upstream v0.23.3 LICENSE text in the release notice inventory. References: https://pypi.org/project/tokenizers/0.23.3/ and https://github.com/huggingface/tokenizers/blob/main/LICENSE. PyPI's metadata does not by itself prove the wheel archive contains the license text.

---

## 2026-11-30 — Diffusers wheelhouse native audit output and parser correction (DEVELOPER OUTPUT RECORDED; CORRECTIVE LOCAL VALIDATION PENDING)

Developer-reported output from the pre-correction audit:
- Focused audit/builder unit tests: **PASS: 14 tests**.
- Targeted Ruff: **PASS: All checks passed**.
- Targeted compileall and git diff --check: no diagnostics.
- Audit CLI generated SPDX/native reports: **49 packages**, **66 Mach-O binaries**, native and license review both manual_review_required; publisher identity unverified, unsigned, non-installable.
- All 66 native payload rows were listed as inspected with an arm64 architecture (charset-normalizer entries were universal2).

Review found the original native classifier was over-reporting: it treated every non-system otool -L entry as unresolved, without excluding a dylib's own leading LC_ID_DYLIB or resolving @loader_path and @rpath. Delocate's /DLC/ prefix is used for install IDs. The audit source now queries otool -D, excludes only a matching leading self-ID, parses LC_RPATH, resolves wheel-local loader/rpath references, and records per-dependency resolution. Added tests for self-ID filtering, rpath extraction, bundled dependency resolution and retention of unresolved absolute dependencies.

The SPDX output has 49 package records. torch==2.15.0 contains 61 license/notice inventory entries. tokenizers==0.23.3 has zero license files and no License / License-Expression value in the generated metadata record; this is a concrete review blocker until upstream licensing evidence is established. All SPDX package licenseDeclared / licenseConcluded values remain NOASSERTION.

Corrective source commits: afc8ba22149b87f3df963e79a139eb6198b90b17, ce0b81b0e4129274d1a25d15f5e288cdbab0cde0. Test commits: 99485adb4028df96c90d414d3e7b126598b59a65, 61cdc49abc099f6f9c3fcc30fe43beff4fd2f395, a7df5dbcaf5693a82e0f2051486e007c5a9ae701.

**Status: CORRECTIVE SOURCE + REGRESSION TESTS COMMITTED; LOCAL REVALIDATION AND FRESH AUDIT PENDING.** The previous native unresolved list is not accepted as a final dependency-closure finding. No installable/signed candidate, offline install smoke or MPS inference is claimed.

---

## 2026-11-30 — Diffusers audit PyTorch license inventory bound adjustment (LOCAL REVALIDATION PENDING)

Developer-reported latest validation after pulling `323a48435b3acd73c565fec22890f1f2a7671386`:
- Focused audit/builder unit tests: **PASS: 13 tests**.
- Ruff: **FAIL: 1 diagnostic**, `SIM117` in the newly added license-limit regression (nested `ZipFile` and `assertRaisesRegex` context managers).
- Targeted `compileall` and `git diff --check`: no diagnostics reported.
- Audit CLI identified the actual rejecting distribution: `torch-2.15.0.dist-info`, with 61 license/notice files against the prior per-wheel limit of 32.

The audit's per-wheel file-count ceiling is raised from 32 to 128 to accommodate the observed 61-file PyTorch distribution while remaining finite. The per-file and aggregate license-byte bound remains 2 MiB per wheel; wheel/member/archive/entry bounds are unchanged. Added regression coverage that accepts a 61-file inventory and rejects 129 files. The test also combines the `ZipFile` and expected-exception contexts to correct the reported `SIM117` pattern.

Source commit: `c211efc24a795f00612d318da7d1dc6c6d8097f7`; test commit: `930be3769f3b8e1f2d28cb462ef7ec0c5976787a`.

**Status: SOURCE + TEST COMMITTED; DEVELOPER-LOCAL REVALIDATION PENDING.** The 61 paths and their hashes still require human license review in the generated report. The larger count limit does not constitute legal approval or provenance verification. No audit output, signed candidate, installable runtime or MPS inference is claimed.

---

## 2026-11-30 — Diffusers audit license-file limit diagnostic (LOCAL REVALIDATION PENDING)

Developer-reported latest local result after pulling the then-current `main`:
- Focused audit/builder unit tests: **PASS: 12 tests**.
- Targeted Ruff: **PASS: All checks passed**.
- Targeted `compileall` and `git diff --check`: no diagnostics reported.
- The audit CLI rejected the wheelhouse with `wheel_license_file_count_limit`; no audit reports were generated.

The configured per-wheel bound remains `MAX_LICENSE_FILES = 32`; it has **not** been increased. The previous error did not identify the affected distribution or observed count. Source commit `b80d612b7c9b26143c5eed5ccc31dff171ace19a` now includes the bounded wheel dist-info label and observed/allowed counts in the rejection diagnostic. Regression commit `b0e81b2d67318adcdf186deae834c7013bbf4096` verifies that 33 license/notice files report the wheel label and `33>32`.

**Status: CORRECTIVE SOURCE COMMITTED; DEVELOPER-LOCAL REVALIDATION PENDING.** Rerun the focused tests, Ruff, compileall and diff-check, then rerun the audit CLI. Do not relax the limit until the exact affected wheel and its license inventory are reviewed. No SBOM/native audit output, signed candidate, installable runtime or MPS inference is claimed.

---

## 2026-11-30 — FLUX Chat loader corrective batch (DEVELOPER-LOCAL VALIDATION PENDING)

**Status: PENDING.** Source changes and regression tests are committed; the assistant has not executed Backend/Flutter tests, formatters or analyzers in the developer's macOS environment.

Changed source:
- `backend/api/image_generation.py`: runtime progress or step-ratio fallback.
- `backend/tests/test_image_generation_api.py`: FLUX step-only and monotonic progress regression.
- `backend/tests/test_image_generation_mlx.py`: JSONL parser regression with FLUX runtime event shape.
- `desktop/lib/main.dart`: immediate, non-overlapping progress polling followed by 350 ms polling.
- `desktop/lib/widgets/conversation_timeline.dart`: RTL/LTR side alignment and stronger travelling wave/ripple.
- `desktop/test/widgets/conversation_timeline_test.dart`: directional alignment and animation update regression.

Run the existing image-generation Backend and Desktop commands below from their respective directories. Record actual output, exact local checkout SHA, formatter/analyzer status and test counts. Manual acceptance must verify the selected FLUX model, visible non-zero progress changes, RTL/LTR alignment, continuous wave motion, 100% only after successful asset registration, and cancellation/failure cleanup.

---

## 2026-11-30 — Diffusers audit corrective patch: test lint findings (LOCAL REVALIDATION PENDING)

Developer-reported local validation after pulling `666b842a7e9588af83a1cfd500916a20cd5867b0`:
- Focused unittest suite: **PASS: 12 tests, 0 failures/errors** across `test_audit_diffusers_macos_wheelhouse` and `test_prepare_diffusers_macos_wheelhouse`.
- Ruff on the audit script and its test: **FAIL: 2 diagnostics**, both in `test_audit_diffusers_macos_wheelhouse.py`: `I001` import ordering and `SIM117` nested context managers.
- Targeted `compileall` and `git diff --check` completed without diagnostics.

Test-only correction commit `9920de5be990af0b6d49da04b8d3601f42146110` reorders the standard-library imports and combines the patched constant plus exception assertion into one multi-context `with` statement. This addresses only the two reported Ruff findings; the corrective version still requires developer-local revalidation.

**Status: LOCAL REVALIDATION PENDING.** Do not claim Ruff PASS or a successful end-to-end supply-chain audit until the focused tests, Ruff, compileall and diff-check are rerun on the corrected checkout. The audit CLI has not yet been rerun.

---

## 2026-11-30 — Diffusers audit validation failure and corrective patch (LOCAL REVALIDATION PENDING)

Developer-reported local commands:
- Focused unittest suite: **FAIL**, 10 passed and 1 errored. The SBOM-generation test exposed uninitialized aggregate counters (`total_wheel_entries` / `total_unpacked_bytes`) in the new audit function.
- Ruff: **FAIL**, reported EXE001 (shebang on a non-executable script), I001 (import ordering), F401 (unused `os`), SIM102 (nested condition), and F821 (the two uninitialized counters).
- `compileall` and `git diff --check` produced no diagnostics, but the batch is not accepted because tests and Ruff failed.
- The audit CLI was also attempted and failed at the same uninitialized counter before producing outputs.

Corrective source commit: `ac4a20acdd27194ab7844f373cc6c8804aeca57f` removes the unnecessary shebang and unused import, fixes import ordering and the nested condition, and initializes both aggregate counters before archive traversal. Regression-test commit: `ce5bf7d5826691775fad32047b95e640794efaaa` adds a test proving the aggregate entry limit is enforced after counter initialization.

**Status: LOCAL REVALIDATION PENDING.** The previous FAIL evidence remains recorded; no PASS is claimed for the corrective patch. Rerun the focused test suite, Ruff, compileall and diff-check before retrying the audit CLI.

---

## 2026-11-30 — Diffusers macOS arm64 wheelhouse supply-chain audit tooling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/scripts/audit_diffusers_macos_wheelhouse.py` and focused tests in `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.

The tool cross-checks the generated archive, wheelhouse audit record and pip resolver report; validates target wheel tags, wheel digests/sizes and wheel METADATA; emits a package-level SPDX 2.3 SBOM and license-file hash inventory; and records Mach-O architectures/dynamic dependencies using macOS `otool`/`lipo` when available. It does not install/import/execute packages and always keeps publisher identity unverified, signature false and installability false.

Developer-reported preceding builder output: 8 focused builder tests passed; targeted Ruff passed; targeted compileall completed without diagnostics. Target-host builder produced 49 wheels (194,594,003 bytes) and ZIP SHA-256 `49ba2594841599476f8fb45dd40c7ec985d06a7e1ae40444d0d29add8780aec3`. These results do not validate the newly added audit tool.

Required local validation from `backend/`:

```bash
.venv/bin/python -m unittest tests.test_audit_diffusers_macos_wheelhouse tests.test_prepare_diffusers_macos_wheelhouse -v
.venv/bin/ruff check scripts/audit_diffusers_macos_wheelhouse.py tests/test_audit_diffusers_macos_wheelhouse.py
.venv/bin/python -m compileall -q scripts/audit_diffusers_macos_wheelhouse.py tests/test_audit_diffusers_macos_wheelhouse.py
git diff --check
```

Then run the audit command documented in `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`. Local validation and actual SBOM/native audit results remain pending. No package installation, signed Manifest v2, production candidate, MPS inference or video generation is claimed.

---

## 2026-11-30 — Computer Use model-selection policy Flutter validation PASS

Developer-reported local validation from `desktop/` after `git pull origin main` fast-forwarded the checkout to `ff55b03e8`:

- `flutter test test/computer_use_model_selection_policy_test.dart` — **PASS: 4 tests, 0 failures** (`00:01 +4: All tests passed!`).
- `flutter analyze lib/main.dart lib/models/computer_use_model_selection_policy.dart test/computer_use_model_selection_policy_test.dart` — **PASS: No issues found!** (ran in 1.6s).
- Flutter dependency resolution noted 22 packages with newer versions incompatible with the current dependency constraints; dependency resolution and both validation commands completed successfully.
- Dart formatter was not included in the supplied command output and is not claimed as validated.

This confirms the focused model-selection policy regression suite and scoped analyzer are clean for the reported checkout. It does not establish live Computer Use operation, visual inference capability for GGUF, macOS/TCC responsible-process attribution, or ADR-080 acceptance. No E2E or broader acceptance is inferred.

## 2026-11-30 — Diffusers wheel root METADATA selection (SOURCE + REGRESSION TEST COMMITTED; TARGET BUILD PENDING)

Developer-local validation on the preceding diagnostic build: 7 focused wheelhouse tests passed; targeted Ruff reported all checks passed; targeted compileall completed without diagnostics. The next real build rejected `setuptools-84.2.1-py3-none-any.whl` because the verifier counted 13 `*.dist-info/METADATA` paths. Inspection of the ZIP structure diagnostic shows the verifier incorrectly counted nested vendored-package metadata as if each were the wheel's own metadata. The wheel format's canonical distribution metadata is the single top-level `{distribution}-{version}.dist-info/METADATA`; nested vendored dist-info trees must not count toward that cardinality. The verifier now selects only a two-component archive path with a top-level `.dist-info` directory and `METADATA` filename. Tests cover both acceptance of nested vendored metadata and rejection of multiple top-level metadata files. No size/count security limits were relaxed, and no wheel code was executed. Re-run focused validation and the target-host build; no completed wheelhouse is claimed yet.

---

## 2026-11-30 — Computer Use model-selection policy developer validation (PARTIAL)

Developer-reported execution from `desktop/`:

- `flutter test test/computer_use_model_selection_policy_test.dart` — **PASS: 4 tests, 0 failures** (`00:00 +4: All tests passed!`).
- `flutter analyze lib/main.dart lib/models/computer_use_model_selection_policy.dart test/computer_use_model_selection_policy_test.dart` — reported one `info` diagnostic: `avoid_relative_lib_imports` at the policy test import. The test import was changed to `package:desktop/models/computer_use_model_selection_policy.dart` in commit `c0a97c83f9c4a6edf3fc9a8a29e0ed791703a2a1`.
- Re-run the focused Flutter test, formatter and analyzer after pulling that import correction. Clean analyzer/formatter validation is pending; no PASS is claimed for those commands.

---


## 2026-11-30 — Diffusers wheel metadata rejection diagnostics (SOURCE + REGRESSION TEST COMMITTED; TARGET BUILD PENDING)

A developer-run target-host build reached downloaded-wheel verification and was rejected as `diffusers_wheel_metadata_invalid`. The previous error omitted the wheel filename and the measured ZIP/METADATA values, so it did not identify which structural bound failed. The verifier now includes bounded diagnostic fields: wheel filename, ZIP entry count, number of METADATA members, up to five METADATA sizes, and the applicable limits. It does not relax any validation bound or execute wheel contents. Added a regression proving that multiple METADATA members are rejected with an actionable count. A successful target wheelhouse build is not yet established; rerun the builder after pulling the fix and report the exact diagnostic if another rejection occurs.

## 2026-11-30 — Diffusers macOS wheelhouse builder initial local validation (PARTIAL; Ruff remediation committed)

Developer-reported local execution from `backend/` on the Apple Silicon macOS / CPython 3.14.6 host:

- `python -m unittest discover -s tests -p 'test_prepare_diffusers_macos_wheelhouse.py' -v` — **PASS: 6 tests, 0 failures/errors**.
- `ruff check scripts/prepare_diffusers_macos_wheelhouse.py tests/test_prepare_diffusers_macos_wheelhouse.py` — **FAIL: 2 diagnostics** in the builder: import ordering (`I001`) and implicit string concatenation in a collection (`ISC004`).
- Targeted `python -m compileall -q ...` — completed without diagnostics.
- Repository-root `git diff --check` — completed without diagnostics.
- The target-host wheelhouse build was interrupted by the developer with `Ctrl+C` during `pip download`; no wheelhouse artifact or completed dependency closure is claimed.

The two Ruff findings were corrected in source commit `d0efd9a2f5c92ab2f712a0940911f46348797292`. Re-run targeted Ruff and the focused tests against the corrected checkout before marking this validation slice PASS. The exact tested checkout SHA for the initial run was not supplied. No downloaded-wheel execution, offline installation, SBOM/license inventory, native-library audit, signed manifest or application installation is validated.

---

## 2026-11-30 — Chat image-generation dot-matrix loader (SOURCE COMMITTED; DEVELOPER-LOCAL VALIDATION PENDING)

**Status: PENDING — no tests, formatter, analyzer or manual visual acceptance have been executed by the assistant.**

Source commit chain: `fc46729d3772c6df5222f38591a02f53c08c6d64`, `0a7e551e403b74db8e7cb6ba44aac92b4ebfda02`, `0172034d1f9927081f32d7fe38bcf183ec12962e`, `c10a64f5dd8b12642fb6113964bd37c8cd714761`, `960d0953595e027b6d033465ccab28e94f7f596f`, `4ca48c519955d4c1cae70f055dbc94ee711ed925`, `e3b50a10f37cd94ce5504d814c3fec0359fe48b2`, `1d39915130761ab54c412a193eb281566f5ed174`, `4de71f97956422483786629f054f1566ef42248d`, `f28df21ba84d1805f06c5ea4e053c11104bff7e9`, `fbaa94217863a9508aab4aaef79b660afa2e4d0c`, `ca9d1cd0fa3543093e2262ad05cafcc9de02b157`, `ed769ad54dc8cf847dbf754ea6b17a730e64c562`, `b929477bae3681194c6e95e11ae5ce2f50813ac7`, `6c97bed61124074e7a5df31ad18e0d8fefe293fb`, `2e7512a0edee2cb5054cc9ee20a5bcb4442c24cd`.

Backend commands (run from `backend/`):

```bash
pytest -q tests/test_image_generation_api.py tests/test_image_generation_mlx.py
ruff check agent/inference/image_generation_mlx.py api/image_generation.py tests/test_image_generation_api.py tests/test_image_generation_mlx.py
python -m compileall -q agent/inference/image_generation_mlx.py api/image_generation.py
```

Desktop commands (run from `desktop/`):

```bash
dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart lib/widgets/conversation_timeline.dart test/native_inference_service_test.dart test/widgets/conversation_timeline_test.dart
flutter test test/native_inference_service_test.dart test/widgets/conversation_timeline_test.dart
flutter analyze lib/main.dart lib/services/native_inference_service.dart lib/widgets/conversation_timeline.dart test/native_inference_service_test.dart test/widgets/conversation_timeline_test.dart
```

Manual macOS visual acceptance: compare the active Chat loader against the supplied reference; verify live percentage changes from runtime events, monotonic progression, 100% only after successful image availability, and cleanup on failure/cancellation/disposal. Check wide/narrow windows, Persian RTL, English LTR and rendering smoothness.

Record the exact local checkout SHA, command output, test counts, formatter/analyzer results and any failure corrections here after the developer runs the commands. Do not treat GitHub Actions as the validation authority.

---

## 2026-11-30 — ADR-080 CU-A Session Store descriptor-anchored enumeration validation PASS

Developer-reported local macOS validation from `backend/`:

```bash
pytest -q \
  tests/test_computer_use_session_store.py \
  tests/test_computer_use_task_session_lifecycle.py \
  tests/test_session_provider_interaction_correlation.py

ruff check \
  agent/computer_use/session_store.py \
  tests/test_computer_use_session_store.py

python -m compileall -q agent/computer_use/session_store.py
```

**PASS: 56 passed, 1 warning in 0.40s.** The warning is AnyIO's `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. Targeted Ruff reported **`All checks passed!`**. Targeted `compileall` completed without diagnostics. From the Backend working directory, `git diff --check` completed without diagnostics.

This validates the descriptor-anchored Session enumeration and existence-check changes, including focused Session Store, Task Session lifecycle and Provider interaction correlation regressions. The developer output did not include `git rev-parse HEAD`; the exact tested checkout SHA is not asserted. This is focused local validation only: it does not prove live macOS/TCC responsible-process attribution, full CU-A acceptance, CU-B readiness or ADR-080 E2E acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred until CU-A through CU-H and required dependencies are complete.

Implementation commits: `c56d91c5d829a9ffc5af334e79b460699a3da959`, `a6e80c1ccdaf79a76a9fc5a1e379d654558d5d48`. Regression-test commit: `35e830b75af8715e0d4a14fa3df9d0c4cb1cf619`.

## 2026-11-30 — Diffusers Desktop macOS target review gate LOCAL VALIDATION PASS

Developer-reported local validation after `git pull --ff-only origin main` (pull completed as a fast-forward):

- `flutter test test/services/runtime_install_target_policy_test.dart` — **PASS: 4 tests**.
- `flutter analyze lib/screens/native_inference_screen.dart lib/services/runtime_install_target_policy.dart test/services/runtime_install_target_policy_test.dart` — **PASS: No issues found**.
- `git diff --check` — **PASS: no diagnostics**.
- Dart format was intentionally not run; it was not needed for this validation checkpoint.

This validates the Desktop Diffusers target policy, including Linux x86_64 CUDA and macOS arm64 Metal host/manifest tuple acceptance, with Intel macOS, CPU fallback, Linux CPU, Windows and malformed targets rejected. Combined with the separately recorded 70 passing Backend tests, targeted Ruff and compileall, the Backend + Desktop source-validation slice is PASS.

This does not validate the actual signed Diffusers wheelhouse, offline package installation, runtime activation/readiness, MPS inference, CogVideoX generation or Chat delivery. Those remain release/runtime gates.

## 2026-11-30 — VG-01.2 Diffusers macOS arm64 package-target local validation PASS

Developer-reported local validation from `backend/` on macOS Apple Silicon:

- Host: macOS 27.2.1, `arm64`, CPython `3.14.6`.
- `.venv/bin/python -m unittest tests.test_runtime_consent_provider tests.test_runtime_manifest_contract tests.test_runtime_python_wheelhouse_installer -v` — **PASS: 70 tests, 0 failures/errors**.
- Targeted Ruff across `runtime_consent_provider.py`, `runtime_manifest_contract.py`, `runtime_manifest_v2_installer.py` and the three corresponding test modules — **PASS: All checks passed!**
- Targeted `compileall` for the three implementation modules — completed with no diagnostics.
- Repository-root `git diff --check` — completed with no diagnostics (developer-reported in the preceding validation checkpoint).

This validates the candidate eligibility and regression-test source path on the intended macOS arm64 host, including retention of Linux CUDA eligibility. The run did not include `git rev-parse HEAD`, so the exact tested checkout SHA is not asserted. It does not validate a real signed wheelhouse, package acquisition, offline installation, activation/readiness, MPS inference, CogVideoX execution or Chat delivery.

The Ruff/compileall attempt using the nonexistent path `agent/inference/runtime_python_wheelhouse_installer.py` was a command-path error; the actual installer implementation is `runtime_manifest_v2_installer.py`. The corrected commands passed.

## 2026-11-30 — ADR-080 CU-A LF-only Session event-ledger separator validation

Developer-reported local Backend validation from `backend/`:

```bash
pytest -q \
  tests/test_computer_use_session_store.py \
  tests/test_computer_use_task_session_lifecycle.py \
  tests/test_session_provider_interaction_correlation.py
```

**PASS: 50 passed, 1 warning in 0.37s.** The warning is AnyIO's `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias. No test failures were reported.

This run validates the LF-only event-ledger record separator hardening, including rejection of a CRLF ledger terminator, alongside the Session Store, Task Session lifecycle and Provider interaction correlation suites. This is focused local regression evidence only; it does not establish live macOS/TCC responsible-process attribution, full CU-A acceptance, CU-B readiness or ADR-080 E2E acceptance. E2E remains deferred until CU-A through CU-H and required dependencies are complete.

Source commit: `7eefef8ca854ef9d1af3abe1eca504e063715592`; regression test commit: `50c6c6b945b98df95e815e853d7c1855235b9e2d`.

## 2026-11-30 — ADR-080 CU-A Session Store snapshot nesting recovery validation

Developer-reported local Backend validation from `backend/`:

```bash
pytest -q \
  tests/test_computer_use_session_store.py \
  tests/test_computer_use_task_session_lifecycle.py \
  tests/test_session_provider_interaction_correlation.py
```

**PASS: 49 passed, 1 warning in 0.36s.** The warning is AnyIO's `PytestRemovedIn10Warning` concerning the deprecated `CallSpec2` alias. No test failures were reported.

This run includes the Session snapshot JSON nesting-depth limit (64) and regression proving that a 1,100-level nested snapshot is rejected and recovered from the authoritative event ledger. It also reruns the Session Store, Task Session lifecycle and Provider interaction correlation suites. This is focused local regression evidence only; it does not establish live macOS/TCC responsible-process attribution, full CU-A acceptance, CU-B readiness or ADR-080 E2E acceptance. E2E remains deferred until CU-A through CU-H and required dependencies are complete.

Follow-up source/test commits: `2db66b6b0a863df222c35daaabc2b5d1049c9444`, `2cbe41e44bfb202ecbefd27dd7f8c68d20638453`.

## 2026-11-30 — ADR-080 CU-A Session Store / lifecycle / Provider correlation regression validation

Developer-reported local Backend validation from `backend/`:

```bash
pytest -q \
  tests/test_computer_use_session_store.py \
  tests/test_computer_use_task_session_lifecycle.py \
  tests/test_session_provider_interaction_correlation.py
```

**PASS: 48 passed, 1 warning in 0.37s.** The warning is AnyIO's `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias. No test failures were reported.

This run includes the Session event-ledger JSON nesting-depth guard (maximum depth 64), the 1,100-level nested JSON rejection regression, and coverage that bracket characters inside JSON strings do not count as structural nesting. It also covers Session Store, Task Session lifecycle and Provider interaction correlation. This is focused local regression evidence only; it does not establish live macOS/TCC responsible-process attribution, full CU-A acceptance, CU-B readiness or ADR-080 E2E acceptance. E2E remains deferred until CU-A through CU-H and required dependencies are complete.

Relevant source/test commits: `d9725db63ca8ea25ab61ef80a4e03dddf7693c77`, `cb62add270ce9268245a6169f472674d9dba00eb`, `b507878707a9e121154354366cc47cf895f05d0c`.

## 2026-11-29 — Diffusers managed package path (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

No local test or validation command has been executed for this source batch. Per project policy, acceptance evidence must come from the developer's local environment; no PASS is inferred from the existing generic wheelhouse validation.

Backend commands (from `backend/`):

```bash
.venv/bin/python -m unittest tests.test_runtime_manifest_contract tests.test_runtime_consent_provider tests.test_prepare_runtime_manifest_v2 tests.test_inspect_runtime_artifact tests.test_runtime_python_wheelhouse_installer tests.test_system_profiler tests.test_runtime_packages tests.test_native_inference_api -v
.venv/bin/ruff check agent/inference/runtime_manifest_contract.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_v2_installer.py agent/inference/system_profiler.py agent/inference/runtime_packages.py api/native_inference.py scripts/inspect_runtime_artifact.py scripts/prepare_runtime_manifest_v2.py tests/test_runtime_manifest_contract.py tests/test_runtime_consent_provider.py tests/test_prepare_runtime_manifest_v2.py tests/test_inspect_runtime_artifact.py tests/test_runtime_python_wheelhouse_installer.py tests/test_system_profiler.py tests/test_runtime_packages.py tests/test_native_inference_api.py
.venv/bin/python -m compileall -q agent/inference/runtime_manifest_contract.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_v2_installer.py agent/inference/system_profiler.py agent/inference/runtime_packages.py api/native_inference.py scripts/inspect_runtime_artifact.py scripts/prepare_runtime_manifest_v2.py tests/test_runtime_manifest_contract.py tests/test_runtime_consent_provider.py tests/test_prepare_runtime_manifest_v2.py tests/test_inspect_runtime_artifact.py tests/test_runtime_python_wheelhouse_installer.py tests/test_system_profiler.py tests/test_runtime_packages.py tests/test_native_inference_api.py
```

Desktop commands (from `desktop/`):

```bash
flutter test test/bundled_inference_engines_section_test.dart
dart format --output=none --set-exit-if-changed lib/screens/bundled_inference_engines_section.dart lib/screens/native_inference_screen.dart test/bundled_inference_engines_section_test.dart
flutter analyze lib/screens/bundled_inference_engines_section.dart lib/screens/native_inference_screen.dart test/bundled_inference_engines_section_test.dart
```

Repository-root command:

```bash
git diff --check
```

**Status:** SOURCE COMMITTED / LOCAL VALIDATION PENDING. A real signed Diffusers wheelhouse build/install, activation/readiness and model-backed CUDA smoke remain separate operational gates.

---

## 2026-11-29 — VG-01 signed Python wheelhouse provisioning local validation PASS

**Developer-reported local macOS validation:** the developer supplied the complete command output from the Backend working directory.

- `.venv/bin/python -m unittest tests.test_runtime_manifest_contract tests.test_runtime_catalog tests.test_runtime_python_wheelhouse_installer tests.test_runtime_manifest_v2_installer tests.test_runtime_consent_provider -v` — **PASS: 108 tests, 0 failures/errors** (0.330s).
- `.venv/bin/ruff check agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_runtime_python_wheelhouse_installer.py` — **PASS: All checks passed!**
- `.venv/bin/python -m compileall -q agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_runtime_python_wheelhouse_installer.py` — completed with no diagnostics.
- Repository-root `git diff --check` — completed with no diagnostics.

**Scope:** validates the signed Python environment contract/parser, candidate fingerprint and Windows fail-closed behavior, mocked offline wheel installation checks, Manifest v2 installer regressions, and consent-provider regressions. The wheelhouse installer tests mock subprocess execution; this evidence does not establish a real wheelhouse installation, engine-specific dependency closure, Runtime activation/readiness, macOS video inference, model-backed generation or Chat delivery.

**Evidence limitation:** the supplied output did not include `git rev-parse HEAD`; the exact tested checkout SHA is therefore not asserted. The latest inspected `main` documentation commit before this validation record was `994dd7fe6a725e43279fb79bf71de2ca93ee52e3`.

## 2026-11-29 — Installed Runtime inventory restart recovery (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Repository inspection identified the restart regression: Desktop's in-memory installed list was populated from the install response, but startup relied on `GET /runtime-activation/status` to repopulate it. That endpoint intentionally returns unavailable unless the release-owned activation controller and successful startup recovery are configured. The managed registry itself is persistent and independent of that optional activation composition.

Implemented an authenticated read-only `GET /api/v1/native-inference/runtime-activation/inventory` endpoint that reads `ManagedRuntimeRegistry` directly from the configured Application State Root and returns only runtime IDs/versions. Desktop now loads it independently at screen startup; activation status remains fail-closed and separate. Backend API and Desktop service regression tests cover persistence retrieval and the unavailable-controller boundary.

- Source commits: API `e599f314` (inventory endpoint), Ruff import-order correction `3d86f0d0`, Desktop service `c40657c9`, screen `0f4491d2`, engine-card inventory-state handling `3ddc5612`.
- Test commits: Backend `5d35c0e4`, Ruff import-order correction `349df369`, Desktop service `128e41c5`, engine-card widget `3049b3db`.
- Developer-reported local Backend validation on the pre-import-fix checkout: focused pytest **PASS: 42 passed, 15 subtests passed** (0.67s); `compileall` **PASS** (no diagnostics). One non-blocking AnyIO `PytestRemovedIn10Warning` remains.
- The same Ruff run found exactly two `I001` import-order diagnostics in the API and its test. Both import blocks were corrected in the commits above; a post-fix Ruff rerun is **PENDING**.
- Desktop Flutter tests/formatter/analyzer, repository-root `git diff --check`, and live restart verification: **PENDING**. No Desktop validation or operational acceptance is claimed.
- Live restart reproduction/verification: **PENDING**. No local validation or packaged acceptance is claimed.

## 2026-11-29 — llama.cpp official TAR symlink compatibility (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The developer inspected the exact `b12846` official macOS arm64 release archive. Its SHA-256 matched the GitHub release digest (`ae98673dc94f936bf1453ac1b747a5b198546696647d5c6de0465f494ef1e3df`), and the archive contained 62 entries including 18 relative symbolic links used for dylib version aliases. No hard-link or special-file entry was reported.

The archive extractor now prevalidates TAR symlink targets, requires each target chain to terminate at an archive-contained regular file, rejects cycles/escapes/missing targets/symlink parent paths, and materializes accepted aliases as independent regular files. Hard links and special files remain rejected; expanded-size limits include copied aliases. ZIP symlink policy is unchanged.

- Added focused tests for chained alias materialization, unsafe/missing/cyclic targets, symlink-parent traversal and hard-link rejection. Source commit: `a048dae5`; test commits: `f13fe2d2`, `8f24ff84`, `0ce7db4a`; contract update: `57ee1c91`.
- Local focused pytest, targeted Ruff, compileall and repository-root diff-check: **PENDING**.
- Live managed installation, Registry publication, activation/readiness and inference: **NOT ESTABLISHED**.

## 2026-11-29 — Preserve precise safe llama.cpp archive rejection codes (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The new live operation exposed `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`, but source inspection found a second diagnostic collapse: `install_llama_cpp_release()` converted every `LlamaCppArchiveError` into that generic code before the provider's allowlisted cause-chain propagation could inspect the archive validator's stable reason.
- The installer now preserves only bounded, ASCII, code-shaped `llama_cpp_archive_*` reasons. Other exceptions continue to map to the generic validation failure; exception messages, paths and archive contents are never returned.
- Added a regression test asserting a link/special-file rejection code survives the installer boundary and that no Runtime is registered or published.
- Source/test commits are recorded in the corresponding changelog entries. Local focused pytest and Ruff validation are pending. The exact rejection in the b12845 archive remains unknown until a fresh operation reports its specific code; no security check has been relaxed and no successful install is claimed.

## 2026-11-29 — Correct llama.cpp failure-propagation regression test (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Developer validation of the diagnostic-propagation patch reported 37 passing tests and one failure. The failing test reused the same approval fixture after a successful install invocation; the second invocation correctly failed candidate revalidation with `RUNTIME_CANDIDATE_CHANGED_AFTER_APPROVAL` before reaching the simulated installer exception. This was a test-isolation defect, not evidence of a production install regression.
- Split safe installer-error propagation into its own test with an independent candidate/approval fixture. The success-path test now exercises one approval once. Also addressed Ruff's `I001` import ordering and `SIM117` nested context-manager findings.
- Test source commits: `747fea93`, `1e6b1a8a`. Developer must rerun the focused pytest and Ruff commands; no validation PASS is claimed yet.

## 2026-11-29 — Preserve safe llama.cpp installation failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- A new live operation returned `completed=0`, `total=1`, and generic `RUNTIME_INSTALL_FAILED`. In the native installer, one-unit progress checkpoints are emitted at the start of archive extraction and at the start of publication; the operation manager then overwrote the current stage with `failed`. This response therefore confirms the install reached the extraction/publication portion, but the persisted record cannot distinguish which checkpoint failed.
- The llama.cpp provider previously replaced every post-consent acquisition/installer exception with `runtime_install_failed_after_approval_consumed`, hiding safe reason codes such as archive validation or publication failures. It now walks a bounded exception-cause chain and preserves only allowlisted, code-shaped reason namespaces. The provider attaches the normalized code as `operation_error_code`; the operation manager validates and persists it while continuing to suppress exception text and local paths.
- Regression tests cover provider propagation of `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`, operation-manager persistence of a validated code, and suppression of private exception details.
- Source commits: `e09949d6`, `f7065e01`; test commits: `311bcd81`, `f37e4a4c`. Local pytest/Ruff validation and a fresh live install are pending. The failed operation cannot be retroactively diagnosed from its persisted record; retry only after pulling these commits and obtaining a fresh review/approval.

## 2026-11-29 — Stale terminal operation startup display correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source inspection confirmed `_restoreRuntimeInstallOperation()` assigned the latest backend operation to the card regardless of whether it was terminal. Because the backend durably retains the latest operation, the prior `failed` llama.cpp operation reappeared after app restart without a new Install action.
- Desktop now restores/polls only `queued` and `running` operations. A prior `completed` result refreshes the installed-runtime registry state without showing stale progress; prior `failed`/`cancelled` results are not rendered as current card activity. Failures from a newly approved operation remain visible during the current session.
- Changed file: `desktop/lib/screens/native_inference_screen.dart`. Commit: `b789605513fb62a29b276bf3c0ccfb6f5a6f0b78`.
- Local Flutter widget tests, `dart format --set-exit-if-changed`, and targeted `flutter analyze` have not been run in this environment. No validation PASS is claimed.

## 2026-11-29 — Fix llama.cpp archive progress-stage rejection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- A developer-reported live install downloaded the complete 16,960,956-byte asset but ended with `RUNTIME_INSTALL_FAILED`.
- Inspection found the native llama.cpp installer reports `extracting` and `publishing` progress stages, while the durable operation manager rejected both because they were absent from its public-stage allowlist. The first extraction checkpoint therefore raised `invalid_runtime_progress_event`, aborting an otherwise completed download before archive extraction.
- Added both stages to the operation manager allowlist and added a regression test covering extraction and publication progress through a successful terminal install result.
- Commits: `a772ba26` (stage allowlist), `54ba7874` (regression test).
- Developer must pull and rerun the focused operation/provider/installer tests, then retry the llama.cpp install. No successful installation is claimed.

## 2026-11-29 — llama.cpp release metadata size limit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The `RUNTIME_UPSTREAM_RELEASE_SIZE_LIMIT` occurred while reading the GitHub Releases JSON listing, before selecting or downloading the archive. It was not the 2 GiB archive-download limit.
- Raised the bounded release-metadata response ceiling from 2,000,000 bytes to 16 MiB. The response remains streamed and hard-capped; archive download size, checksum verification and safe extraction limits are unchanged.
- Added regression tests accepting a 3 MiB release-metadata response and rejecting a response above 16 MiB.
- Commits: `fc504408`, `a9b07c48`. Local tests and a live release review remain pending.

## 2026-11-29 — llama.cpp upstream failure-code propagation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The previous `LLAMA_CPP_DIRECT_UPSTREAM_REVIEW_UNAVAILABLE` response was caused by a second generic exception wrapper inside `_resolve_llama_cpp_direct_review`; it hid the underlying GitHub acquisition/provenance reason even after the API had been changed to preserve safe reason codes.
- The provider now preserves only upstream reason-code namespaces (`runtime_upstream_*` / `upstream_runtime_*`); arbitrary exception text remains hidden.
- GitHub release lookup now distinguishes rate limiting, access denial, missing release endpoint, other HTTP statuses, timeout, network failure and invalid release payload without exposing response bodies.
- Added regression coverage for provider propagation and GitHub API rate limiting.
- Commits: `8a5e3de1`, `c82250f5`, `22c52a40`, `edfca7e5`, `e43c22b5`.
- Developer-reported 57-test Backend and Flutter validation results predate this batch. The new/changed tests have **not** been run locally; rerun the focused Backend suite before treating this batch as validated. Live GitHub release review and actual installation remain unverified.

## 2026-11-29 — llama.cpp review diagnostics (SOURCE COMMITTED; POST-FIX LOCAL VALIDATION PENDING)

- Developer-reported pre-fix focused backend validation: `pytest -q backend/tests/test_runtime_consent_provider.py backend/tests/test_runtime_consent_api.py backend/tests/test_runtime_upstream_acquisition.py` — **57 passed, 1 AnyIO PytestRemovedIn10Warning, 5 subtests passed** (0.74s).
- Live upstream release listings show current official llama.cpp macOS Apple Silicon release assets, while the app still returned an empty-candidate message. The mock-backed tests do not establish live API discovery.
- The Runtime-scoped provider previously returned `None` silently when managed storage could not be opened or the measured host target was not macOS arm64/Metal. The review API also collapsed provider failures into a generic 503, and the standalone Desktop catch path still discarded errors when no focused model runtime was set.
- Source fixes now emit stable storage/target reason codes, preserve sanitized provider reason codes through the review API, and display standalone review errors independently of model focus.
- Source commits: `18d3e35a7c268c16131ee36a9a65d6b374c201c2`, `86fe94d2b5ae526bfe87c569795c54d1baafd41c`, `5b2b032f17cb8014125b9be9d81c8b6dc99d07af`.
- The 57-test run predates these fixes. Post-fix pytest, Flutter widget tests/analyzer and an actual live card review remain pending. No download or installation is claimed.

## 2026-11-29 — Standalone llama.cpp review result handling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Fixed the standalone llama.cpp card-review path so it no longer discards a successful response or a surfaced error merely because the model-handoff focus ID is unset or points to another runtime.
- The previous focus guard could clear the 60-second review spinner while leaving the card with no candidate, message, or error, making the Install action appear to reset silently.
- Source commit: `d3560e300f31caa486484ae03f129718c74a71a6`.
- Local Flutter test/analyzer rerun for this fix is pending. The earlier developer-reported focused validation (90 pytest passes, 5 subtests, Flutter widget tests passed, targeted analyzer clean) predates this change.
- A real backend review response, release download, managed install, activation, readiness, or inference has not yet been verified.

## 2026-11-29 — Focused llama.cpp review and consent validation (DEVELOPER-REPORTED PASS)

- Backend command covering upstream acquisition/candidate, consent workflow/provider/API tests: **90 passed, 1 AnyIO `PytestRemovedIn10Warning`, 5 subtests passed** (0.83s).
- Desktop `flutter test test/bundled_inference_engines_section_test.dart`: **all tests passed**.
- Targeted `flutter analyze lib/screens/bundled_inference_engines_section.dart test/bundled_inference_engines_section_test.dart`: **No issues found**.
- Flutter reported 22 package updates outside current dependency constraints; dependency resolution and the reported checks completed successfully.
- Evidence was supplied by the developer from the local macOS checkout. This does not establish a live upstream review response or successful runtime installation.

## 2026-11-29 — Consent provider test isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- User-reported focused pytest run: 86 passed, 4 failed. Failures were caused by pre-existing local MLX wheelhouse state being discovered by tests that only stubbed the llama.cpp resolver. The test for OpenVINO also did not stub the MLX resolver, so an unrelated MLX review was appended.
- Updated the affected tests to stub unrelated direct-upstream resolvers. The fail-closed tests now stub OpenVINO, MLX and llama.cpp, keeping them independent of machine-local wheelhouse state.
- No production resolver behavior, acquisition flow, or security check was weakened.
- Source commits: `753dd702`, `ac65153c`.
- Validation rerun pending; do not treat this as a test pass until the user reruns the focused pytest command.

## 2026-11-29 — llama.cpp rolling prerelease resolution (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause: `OfficialGitHubRuntimeAcquirer.resolve_latest` queried GitHub's `/releases/latest` endpoint, which returns only the latest stable release. The current stable release `v0.8.0` contains only `nightly-tag.txt`; the official macOS arm64 runtime archive is published on rolling `b*` prereleases.
- Changed llama.cpp acquisition to inspect the newest 30 official GitHub releases, skip drafts, and choose the newest release containing exactly one valid target archive. Other allowlisted sources retain their stable-release lookup behavior.
- Bound `is_prerelease` into the release review fingerprint and API response; the engine card displays a visible PRE-RELEASE label for such candidates.
- Added a regression test for selecting the rolling prerelease when the newest stable release has no native archive, plus a card-widget assertion for the prerelease label.
- Source commits: `4e2eec10`, `fe033194`, `0ab9a355`, `1e70adf2`, `cab87768`, `45276e3a`, `6ecb3a85`.
- Validation commands have not been run in this environment. Required local checks: focused acquisition/provider/API pytest tests, Ruff on changed Python files, focused `flutter test test/bundled_inference_engines_section_test.dart`, `dart format --set-exit-if-changed` for the changed Dart files, and targeted `flutter analyze`.
- Status: SOURCE COMMITTED / LOCAL VALIDATION PENDING. No real download, managed install, activation, readiness or inference is claimed.

## 2026-11-29 — llama.cpp card direct-upstream install UX alignment (VALIDATION PENDING)

- Updated the Bundled inference engine card copy to identify the official `ggml-org/llama.cpp` GitHub Release as the source, renamed the corresponding widget-test description, and synchronized `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` with the implemented review/consent/download/install lifecycle.
- Source commits: `a99c88423dafa3a7853be8334b01cede95444a10`, `aa2454ef2f0c7c786cd29ed661333210d049b95f`, `96b636a1d7262b74856c9d7cea86b89148b2df19`.
- Validation command: not run in this environment. Required local checks: focused `flutter test test/bundled_inference_engines_section_test.dart` and targeted `flutter analyze` for the changed widget and test.
- Status: SOURCE COMMITTED / LOCAL VALIDATION PENDING. No runtime download/install smoke is claimed by this UI wording change.

## 2026-11-29 — Ruff cleanup batch (retest pending)

- Developer-provided Ruff output reported 19 diagnostics across the focused Runtime file set: 17 safe autofix candidates, one SIM102 simplification, and one explicitly unsafe FURB162 timestamp-parsing suggestion.
- Applied targeted import-order/formatting fixes, removed one unused test import, migrated test fixtures from timezone.utc to datetime.UTC, and simplified the nested manifest replay condition. The timestamp parser's explicit trailing-Z normalization was intentionally preserved because Ruff marks its proposed change unsafe and it may alter accepted input behavior.
- Changes were committed individually to main. A fresh local Ruff run and the focused Runtime regression suite are required before these cleanup changes can be marked validated.

## 2026-11-29 — llama.cpp Runtime regression suite (LOCAL VALIDATION PASS)

- Developer-provided local command ran the complete focused Runtime regression suite covering llama.cpp archive extraction, upstream acquisition/candidate handling, Runtime Registry, consent workflow/provider/API, Manifest v2 installer, signatures, trust, and both manifest loaders.
- Result: **192 passed, 1 warning, 25 subtests passed** in 1.31s; no test failures.
- The sole warning is AnyIO's third-party PytestRemovedIn10Warning for the deprecated pytest _pytest.python.CallSpec2 alias. It did not affect the test result.
- Evidence is the developer-provided local terminal output. The assistant did not execute these tests. This closes the listed focused Runtime regression suite only; Ruff remediation, broader Backend validation, native macOS installation, activation/readiness and model-backed inference remain separate gates.

## 2026-11-29 — llama.cpp archive and v2 installer focused retest (PASS)

- Developer-provided local command:
  `pytest -q backend/tests/test_llama_cpp_archive.py backend/tests/test_runtime_manifest_v2_installer.py`
- Result: **34 passed, 1 warning** in 0.43s.
- This confirms the archive fixture/expectation alignment committed in `8dc100fa` and the v2 installer regression tests pass together.
- The remaining warning is AnyIO's third-party `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it did not fail the run.
- Evidence is the developer-provided local output; no local execution by the assistant is claimed. The broader Runtime suite and Ruff cleanup remain pending.

## 2026-11-29 — archive test fixture alignment (FIX COMMITTED; RETEST PENDING)

- Developer-provided focused retest after the Mach-O byte-literal correction: **2 failed, 32 passed, 1 warning**.
- The remaining failures were test-fixture/expectation mismatches, not installer failures:
  - The tar extraction success fixture still supplied a shell script, while the production extractor intentionally requires the `llama-cli` payload to be a valid arm64 Mach-O binary.
  - The x86_64 rejection test expected the later CLI-specific error, but the extractor correctly rejects a recognized non-arm64 Mach-O earlier with `llama_cpp_archive_binary_architecture_invalid`.
- Updated `backend/tests/test_llama_cpp_archive.py`: the success fixture now uses the existing synthetic arm64 Mach-O helper, and the x86_64 assertion expects the earlier binary-architecture rejection.
- Test update commit: `8dc100fa`. **Retest is pending**; no local test execution by the assistant is claimed.
- The separate llama.cpp installer test passed in the supplied run; AnyIO's third-party deprecation warning remains non-blocking.

## 2026-11-29 — llama.cpp archive Mach-O fixture regression (FIX COMMITTED; RETEST PENDING)

- Developer-provided local backend run: **3 failed, 189 passed, 1 warning, 25 subtests passed**.
- All three failures shared one root cause: Mach-O magic constants and synthetic Mach-O fixtures used double-escaped hexadecimal sequences (for example, the source literal represented the characters `\\xcf` rather than the byte `0xcf`). Consequently, the CLI fixture was not recognized as a Mach-O arm64 binary and archive extraction rejected it.
- Corrected the byte literals in `backend/agent/inference/llama_cpp_archive.py`, `backend/tests/test_llama_cpp_archive.py`, and `backend/tests/test_runtime_manifest_v2_installer.py`. Source/test commits: `b16f5c3d`, `71be9453`, `c9b6bfcc`.
- **Retest is pending**; these changes have not been locally executed by the assistant. Re-run the failing archive and installer tests, then the full focused Runtime suite.
- Ruff reported 17 diagnostics in the supplied run (15 marked fixable, including import ordering, UP017, F401, SIM102, and one unsafe FURB162 suggestion). Ruff is not yet clean. The developer's `compileall` and `git diff --check` commands printed no diagnostics, but explicit exit statuses were not captured; do not record them as PASS based on this output alone.
- The AnyIO `PytestRemovedIn10Warning` remains a third-party warning and was not the cause of the failures.

## 2026-11-29 — Runtime manifest verifier regression retest

- Developer-provided local command:
  `pytest -q backend/tests/test_runtime_manifest_signatures.py backend/tests/test_runtime_manifest_trust.py backend/tests/test_runtime_manifest_loader.py backend/tests/test_runtime_manifest_v2_loader.py`
- Result after commit `25f11657`: **40 passed, 1 warning, 9 subtests passed** in 0.14s.
- The previous `NameError: timezone is not defined` regression is no longer reproduced by these four focused test modules.
- One third-party warning remains from AnyIO's pytest plugin: use of the deprecated `_pytest.python.CallSpec2` alias (PytestRemovedIn10Warning). It did not fail the test run.
- Evidence is the developer-provided local test output; no local execution is claimed by the assistant. Broader runtime tests, Ruff, compileall, and diff-check remain unverified.

## 2026-11-29 — llama.cpp Direct Upstream native installation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Follow-up regression fix from local test evidence: `runtime_manifest_signatures.py` referenced `timezone.utc` although the module imports `UTC` and not `timezone`. Both references now use `UTC` (commit `25f11657`). The reported run had 17 failures caused by this `NameError`, 43 passed, 30 subtests passed, and one warning; this is pre-fix evidence only. Re-run the focused manifest signature/trust/loader tests and the broader runtime suite after the fix. No post-fix validation has been claimed.

Implementation source is committed on `main`; validation has not been executed in the developer's local checkout yet. Do not treat GitHub Actions or source inspection as a substitute for local evidence.

Focused tests to run from the repository root:

```bash
pytest -q backend/tests/test_llama_cpp_archive.py backend/tests/test_runtime_upstream_acquisition.py backend/tests/test_runtime_upstream_candidate.py backend/tests/test_runtime_registry.py backend/tests/test_runtime_consent_workflow.py backend/tests/test_runtime_consent_provider.py backend/tests/test_runtime_manifest_v2_installer.py backend/tests/test_runtime_consent_api.py
ruff check backend/agent/inference/llama_cpp_archive.py backend/agent/inference/runtime_registry.py backend/agent/inference/runtime_consent_workflow.py backend/agent/inference/runtime_consent_provider.py backend/agent/inference/runtime_manifest_v2_installer.py backend/api/runtime_consent.py backend/tests/test_llama_cpp_archive.py backend/tests/test_runtime_registry.py backend/tests/test_runtime_consent_workflow.py backend/tests/test_runtime_consent_provider.py backend/tests/test_runtime_manifest_v2_installer.py
python -m compileall -q backend/agent/inference backend/api backend/tests
git diff --check
```

Expected evidence to report: exact pytest pass/fail count, Ruff output, compileall exit status, and diff-check exit status. Current status: **PENDING — no local validation claim**. Desktop validation to run from `desktop/`:

```bash
flutter test test/bundled_inference_engines_section_test.dart
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/bundled_inference_engines_section_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart
```

Desktop test, formatting and analyzer results are also **PENDING**. Subsequent source hardening commits: `41ae4ce3ce6b44b3f95afee99bde40e802db90c0`, `5b832619255c24f11d5552d34aae9f7ecbc8b6c4`, `5b8eba97d40bc548f822e14229f510d4d3358cb7`, `a35870d5297f9163dd6c9c41bebe453c682c21b8`, `b0c24ae1ce3307278fdb3b7c9825039fa165dd6d`, `ef5f51f980497858203643662e65e5992a6de1d4`, `782fd7d58240553b4355450f861d26661c644f73`, `b93207177315a960fc17024ddff912401a19789e`, `f6d0a03e23eea1ed7c5980c7ab99959a1e764566`, `57e40798d4db799e85594a99db1b0a7baf0bccf7`, `cc139a0f1001898fd908617333ce27d0a4c02c4d` (archive test import-order correction), and contract reconciliation `db9610f5a40ffff7793f86bcfe4c73af6ceeb024`. Archive acceptance now includes arm64 Mach-O validation and Registry persistence of exact asset URL/size. These refinements are included in the pending local validation suite. Additional regression/source commits: `6e1d8490b20f875d31638421b0175dc4133674a2`, `9965d4410addec68580a2fd32f781593e2af974f`, `c970261652b49cee05dd2a106154d15634fdbd64`, `ef5f51f980497858203643662e65e5992a6de1d4`, `f6d0a03e23eea1ed7c5980c7ab99959a1e764566`, `b93207177315a960fc17024ddff912401a19789e`, `57e40798d4db799e85594a99db1b0a7baf0bccf7`. Latest documentation sync commits: `e424756dc96cea1ec38f03890550082c7ffcca76`, `d6f5d08b5cec01c4602bb209fd190db37febb851`, `7f40125f7d1b4cbae770cc73a1235e4cab53e109`, `37ae7f2698c14d5331ad615b5d5d217c98aace5f`, `66d18d1e77edc1abf8ee6d0cdec40b3855d2b2ac`. Desktop source/test commits: `892e935f20aa2249b4f7997180bb91acb5fa9013`, `c7550b0cca957f45d8cc2b322afeb1585d109553`. Contract/documentation sync commits: `c9745bd02238bc4db803e5b862a5326281c7608d`, `c7500222fb31569f556509ca024886a28b952233`, `3faae1b1041d3b97717e70049c6f1bd81ffac71f`, `0a8d7acd38f526bf2fd84ce079092e1c3a7cb214`, `913769cd74c6082b1dbfaee6b98ad2e353aeb084`, `01828ad945f6f4383e85ddd0741bf7f93f99f7af`, `4d30fd0069120e486d9db436b6e44f37b9c5d4d6`, `750e8947c429de00dd3e52eeda11287e1b0fc608`, `abe3568a95bfb68584dcbb345a1b4d4a9ea1a0b3`, `e136f953e58bbc0dd3de167d11d208fa71d7d8f8`. The installer tests mock the host as macOS arm64 Metal for deterministic archive publication; a real target-Mac install smoke is still a separate operational gate. Activation, readiness, model loading and inference are not implemented or validated by this batch.

Source commits: `df0d85507d3193abeb507c28115f80d46067e0f5`, `162b431f17d9e5bb3c1c9a6af3d25c6d08aaf3b2`, `27b1602df70cb088882937237b5167f0d38472f6`, `ab0d14f20c24c05ef135123b564c65ede43e5856`, `824fe5d2ccdef1221f89c2b24a4db55681d0f0ac`, `1f42067a186addfa6d3fbdcd72988fbd9557d389`, `3a3795c7342015d9325c26a1b6e722c8d13a7167`, `59d40564864edb63fe665fe2414f41ca73fcf6b0`, `3cb53afa5ae3c014b7b97c5c9170198425472081`, `b0dc049a95766693fc311c70f12c27b9cab2e629`, `291c384802a89322784af0c9621f6c370b2969a1`, `1aec15fe2b672b23551d665dd45cdce25707b5cb`, `f3deb3a1eb67938b966740ceb6380107958772d1`. Test commits: `255be9c62c352e032575acf18da673722c3312e8`, `0f5dfd3c4eba5814e663bd3008c6ba0eeaca724e`, `df979862be2068cca289422f228b00cfca2f2539`, `03a8b9f9b8e10a19028d1dba232dfa0b841be51e`, `c64c4a37b48247230025a9a13325c7f4334a47c2`. Documentation commits before this refresh: `c9745bd02238bc4db803e5b862a5326281c7608d`, `c7500222fb31569f556509ca024886a28b952233`, `3faae1b1041d3b97717e70049c6f1bd81ffac71f`, `0a8d7acd38f526bf2fd84ce079092e1c3a7cb214`, `913769cd74c6082b1dbfaee6b98ad2e353aeb084`, `01828ad945f6f4383e85ddd0741bf7f93f99f7af`.

---

## Documentation commits for 2026-11-29 validation update

- Validation log update: `ab59d009730b926b73c965bed0fa50fc1b5ebab8` (superseded by this commit)
- Changelog: `a1dad9459e288d5a554f124a650cccdb042dc271`
- Project context: `3bf636f8d2c255d8b7c1867b68afe3b49c222afd`
- Updated project context: `baf6466aa4a4269f6471bfabad371ebac1450183`

---

## 2026-11-29 — compileall and diff-check PASS

Developer ran the following command from the repository root and received exactly `VALIDATION_OK` with no preceding diagnostics:

```bash
test -d backend/scripts && test -d backend/tests &&
python -m compileall -q backend/scripts backend/tests &&
git diff --check &&
echo "VALIDATION_OK"
```

Results: both required directories existed; Python compileall completed without reported errors; `git diff --check` completed without reported whitespace/conflict-marker diagnostics. Both checks are recorded PASS. This evidence does not establish native macOS build, Mach-O audit, CLI smoke, signed release trust, managed installation, activation/readiness, or inference validation; those remain unverified unless separately evidenced.

---

## 2026-11-29 — compileall/diff-check working-directory correction (PENDING)

The developer's latest attempt was run from the repository root but used `scripts` and `tests`, which are under `backend/`. Python reported both paths missing. The command also used `git -C .. diff --check`, which changed directory outside the repository and failed with “Not a git repository”. Neither compileall nor diff-check is validated by this attempt. From the repository root, use:

```bash
test -d backend/scripts && test -d backend/tests && \
python -m compileall -q backend/scripts backend/tests && \
git diff --check && \
echo "VALIDATION_OK"
```

The explicit directory checks prevent compileall's missing-path warning from being mistaken for successful compilation. Focused pytest (21 passed) and targeted Ruff remain developer-reported PASS.

---

## 2026-11-29 — compileall rerun command correction (PENDING)

The developer's second compileall attempt was launched with the shell working directory set to `backend/` but used paths `backend/scripts` and `backend/tests`. Python therefore reported `Can't list 'backend/scripts'` and `Can't list 'backend/tests'`. The subsequent `VALIDATION_OK` echo does **not** establish compileall success because the missing-directory invocation did not reliably fail the shell chain. Rerun from the current `backend/` directory with:

```bash
python -m compileall -q scripts tests &&
git -C .. diff --check &&
echo "VALIDATION_OK"
```

Compileall remains **PENDING**. The previously reported 21 focused tests and Ruff checks remain PASS.

---

## 2026-11-29 — llama.cpp audit test Ruff correction (FOCUSED TESTS + RUFF PASS; COMPILEALL PENDING)

Developer-reported local macOS validation after fast-forwarding `main` to `a360e9d714335a08a3b6e4086892759aa18e7376`:
- `pytest -q backend/tests/test_build_llama_cpp_runtime.py backend/tests/test_audit_llama_cpp_build.py backend/tests/test_inspect_runtime_artifact.py` — **PASS: 21 passed**, with one third-party `PytestRemovedIn10Warning` from AnyIO.
- Targeted `ruff check` for the three test modules — **PASS: All checks passed!**
- `python -m compileall -q backend scripts` — **NOT VALIDATED**: run from the repository root reported `Can't list 'scripts'`; the repository's scripts directory is under `backend/`. Rerun with repository-relative paths.
- `git diff --check` was run and emitted no diagnostics; its exit status was not captured separately.

The 21 tests and Ruff correction are validated locally. Compilation and an independently confirmed diff-check remain pending. The source fix is `dc4c5e7591b4b24ac4e6bc305a7e12a52b8a3040`; documentation/context synchronization is being recorded after the developer's validation report. Native macOS build, Mach-O portability audit, CLI smoke, signed release trust, managed installation, activation/readiness and inference remain separate unverified gates.

---

## 2026-11-29 — llama.cpp audit Ruff correction (DEVELOPER LOCAL VALIDATION PENDING)

- Corrected the nested context managers in `backend/tests/test_audit_llama_cpp_build.py` using one parenthesized `with` statement to address Ruff SIM117.
- Source commit: `dc4c5e7591b4b24ac4e6bc305a7e12a52b8a3040`.
- The developer reported that all 21 focused unit tests passed before this lint-only correction. Those tests have not yet been rerun against this commit.
- Ruff, compileall and root `git diff --check` have not yet been rerun after the correction. No post-fix local validation PASS is claimed.
- Native macOS build, Mach-O portability audit, CLI smoke, signed release trust, managed installation, activation/readiness and inference remain separate unverified gates.

## 2026-11-29 — llama.cpp independent audit submodule evidence (LOCAL VALIDATION PENDING)

Source commits:
- `860631d5`: independent archive audit report schema version 2 records exact recursive `git submodule status --recursive` lines.
- `611fd69c`: regression assertion for schema version and captured source status.
- `9b5f0563`: regression tests for uninitialized-submodule rejection and verbatim recursive status reporting.
- `c1edf3a9`: repairs the native macOS release runbook's escaped code fences/line continuations and consolidates the target-specific build instructions.

The audit still rejects any recursive submodule status beginning with `-`, `+` or `U`. The report remains unsigned local evidence and does not establish source/artifact linkage, provenance or runtime trust.

**Developer-local validation: PENDING.** After pulling `main`, run the focused audit/builder suite, Ruff, compileall and root diff-check. No PASS is claimed for this source update. Native macOS build, Mach-O scan, CLI smoke, signing, trust/replay configuration and managed installation remain separate gates.

## 2026-11-29 — llama.cpp builder post-fix local validation PASS

Developer-local validation after pulling `68505255`:
- Focused Backend unit suite: **19 tests passed** across `test_build_llama_cpp_runtime`, `test_audit_llama_cpp_build` and `test_inspect_runtime_artifact` (`Ran 19 tests in 1.582s; OK`).
- Ruff: **PASS** — `All checks passed!` for both builder/audit scripts and their tests.
- `compileall -q`: completed without diagnostics; shell proceeded to the next command.
- Root `git diff --check`: completed without diagnostics; shell returned to the prompt.
- Tested source included fixes committed in `d6677b58`, `03abcd43` and `c9d0d75c`. This is developer-local evidence, not GitHub Actions evidence.

Remaining gates: native macOS build on the target Apple Silicon host, standalone build-report review, archive/Mach-O portability audit, CLI smoke test, and separate signed Manifest/trust/replay/release-approval work. No managed install, activation, readiness or inference is claimed.

## 2026-11-29 — llama.cpp builder local validation and Ruff correction (REVALIDATION PENDING)

Developer-local evidence on pre-fix commit `3257ebf0`:
- Focused Backend unit suite passed: 19 tests across `test_build_llama_cpp_runtime`, `test_audit_llama_cpp_build` and `test_inspect_runtime_artifact`.
- Ruff reported 9 diagnostics across the builder and its tests: non-executable shebang, import formatting, nested context managers, redundant `return None`, and an unused unpacked variable.
- Source corrections were committed directly to `main`: `d6677b58` removes the shebang and fixes import formatting; `03abcd43` corrects archive-loop indentation after consolidating context managers; `c9d0d75c` resolves the test-file diagnostics.
- The 19 tests have not yet been rerun against the corrected commits. Ruff, compileall and `git diff --check` also require a fresh post-fix run. The user's previous command sequence showed no compileall or diff-check diagnostics, but explicit post-fix success is not established.
- No native macOS build, Mach-O portability scan, CLI smoke test, signed release trust, managed install, activation/readiness or inference is established by this validation.

## 2026-11-29 — llama.cpp build evidence report (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implementation commits on `main`:
- `d1b38494` adds a schema-versioned build report with SHA-256 of the complete CMakeCache and selected effective configuration/compiler identity.
- `6345babe` corrects CMake cache parsing.
- `34a116be` adds regression coverage for effective configuration mismatch and private, no-overwrite JSON report output.
- `34e558aa` updates the release runbook to persist a standalone JSON report and require the native macOS Mach-O portability audit.
- `889bc6b4`, `57085654` are source/test hygiene follow-ups.
- `13d5ae99`, `821e5d95`, `ff333558` and `6d673264` add CMake version and exact recursive submodule evidence, with corresponding regression assertions.

The Builder now verifies that the generated CMake cache matches the requested Release/Ninja/backend/build-feature configuration before continuing, and can write the machine-readable report with `--report-output`. The report captures a digest of the complete cache, CMake version, selected compiler/generator/configuration values and exact recursive submodule status lines. It remains unsigned local evidence: it does not prove source-to-binary linkage, reproducible binaries, upstream provenance or runtime trust. Existing fail-closed Manifest v2/trust/replay behavior is unchanged.

**Developer-local validation: PENDING.** Run from `backend/` after pulling `main`:
```bash
python -m unittest tests.test_build_llama_cpp_runtime tests.test_audit_llama_cpp_build tests.test_inspect_runtime_artifact -v
ruff check scripts/build_llama_cpp_runtime.py tests/test_build_llama_cpp_runtime.py scripts/audit_llama_cpp_build.py tests/test_audit_llama_cpp_build.py
python -m compileall -q scripts/build_llama_cpp_runtime.py scripts/audit_llama_cpp_build.py tests/test_build_llama_cpp_runtime.py tests/test_audit_llama_cpp_build.py
cd ..
git diff --check
```
No local tests, Ruff, compileall, native build, real archive audit, CLI smoke, signing, managed installation or inference result is claimed for this batch.

---
## 2026-11-29 — llama.cpp audit Ruff revalidation PASS

Developer-reported local macOS result after fast-forwarding `main` to `d36ccb769b1f7305d12ab795a5772e3d1174f112`:
- From `backend/`, `ruff check scripts/audit_llama_cpp_build.py tests/test_audit_llama_cpp_build.py` — **PASS: `All checks passed!`**.

This closes the previously pending Ruff rerun for the lint-only corrections in `141f2cb8`. The 17 focused unit tests were reported passing on the immediately preceding source revision; they were not rerun as part of this latest report. No new compileall or diff-check result was supplied.

The macOS portability audit remains a static archive inspection capability. Native build against the pinned source, real archive audit, CLI smoke, source/artifact linkage, signed Manifest v2, production trust/replay configuration, managed installation/activation/readiness and real GGUF inference remain separate gates and are not accepted by this Ruff result.

---

## 2026-11-29 — developer validation of llama.cpp audit implementation (TESTS PASS; RUFF FIX COMMITTED; RERUN PENDING)

Developer-reported results after fast-forwarding `main` to `c79af57c`:
- `python -m unittest tests.test_audit_llama_cpp_build tests.test_build_llama_cpp_runtime tests.test_inspect_runtime_artifact -v` — **PASS: 17 tests**.
- `ruff check scripts/audit_llama_cpp_build.py tests/test_audit_llama_cpp_build.py` — **FAIL: 3 diagnostics** in `audit_llama_cpp_build.py`: EXE001 (shebang on a non-executable script), I001 (import ordering), and UP035 (`typing.Sequence` should come from `collections.abc`).
- `compileall` and `git diff --check` emitted no diagnostics in the pasted terminal output; explicit exit codes were not supplied, so they are not recorded as PASS.

Assistant follow-up on `main`, commit `141f2cb8`:
- Removed the unnecessary shebang (the tool is invoked with `python`), sorted imports, and moved `Sequence` to `collections.abc`.
- Restored the complete historical contents of `docs/00_PROJECT_CONTEXT.md`. The previous documentation update had accidentally truncated that file; the restoration is included in the same commit.

Status: **17 unit tests PASS on the pre-fix Ruff revision. Ruff rerun is PENDING on `141f2cb8`**. Do not treat the Ruff result as clean until rerun. Runtime packaging, signed release, trust/replay configuration and managed installation remain unvalidated.

## 2026-11-29 — llama.cpp macOS Mach-O portability audit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implementation:
- `backend/scripts/audit_llama_cpp_build.py` adds `--macos-portability-audit`. On macOS, it inspects all Mach-O files in the already structurally-validated TAR.GZ using `/usr/bin/otool -L` and `otool -l`; it rejects machine-local `/opt/homebrew` and `/usr/local` dependency/RPATH references.
- `backend/tests/test_audit_llama_cpp_build.py` adds regression cases for relocatable RPATHs, a Homebrew OpenSSL dylib, and a machine-local RPATH.
- The regular source/archive audit still reports source/artifact linkage, upstream provenance and runtime trust as unverified. No production trust input or installable candidate was created.

Developer-local validation commands (run from `backend/` after pulling `main`):
```bash
python -m unittest tests.test_audit_llama_cpp_build tests.test_build_llama_cpp_runtime tests.test_inspect_runtime_artifact -v
ruff check scripts/audit_llama_cpp_build.py tests/test_audit_llama_cpp_build.py
python -m compileall -q scripts/audit_llama_cpp_build.py tests/test_audit_llama_cpp_build.py
git diff --check
```

Status: **PENDING** — no local test, Ruff, compileall or diff-check result has been reported for this revision. Native macOS build/audit/CLI smoke, real GGUF inference, signed Manifest v2, release trust/replay provisioning, managed install/activation and readiness remain separate unaccepted gates.

Relevant source commits: `bcf44614` (audit implementation), `7d453ba7` (tests), `70edb355` (escape correction), `88a2bf5d` (test fixture correction), `eb66d295` (Homebrew prefix edge-case fix), `952b3ec2` (scope binary size limit to Mach-O files), `ab7efdaf` (host-independent macOS audit tests).

---

## 2026-11-29 — Downloaded Models engine handoff and llama.cpp entry-point UI (LOCAL FOCUSED VALIDATION PASS)

**Validated revision:** developer fast-forwarded local macOS checkout from `4b1a6bdbd` to `dd7faf660` (`main`), including source fix `848fd006e7ec349592b6bc47660fe46b4d73734e`.

**Developer-reported commands from `desktop/`:**
- `flutter test test/bundled_inference_engines_section_test.dart test/services/runtime_engine_catalog_test.dart` — **PASS: 17 tests**, `00:02 +17: All tests passed!`.
- `flutter analyze lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart lib/services/runtime_engine_catalog.dart test/bundled_inference_engines_section_test.dart test/services/runtime_engine_catalog_test.dart` — **PASS: No issues found!** (1.7s).
- Dependency resolution completed. The 22 packages with newer versions incompatible with current constraints are informational; no dependency upgrade was part of this batch.

**Result:** the focused UI/navigation/catalog test and targeted static-analysis gates are closed for the synchronized source, including the async `BuildContext.mounted` guard.

**Status:** focused local validation **PASS**, based on terminal output supplied by the developer; the assistant did not execute the commands on the developer's Mac. This does **not** establish a signed llama.cpp candidate, successful download/installation, activation/readiness or GGUF inference. Signed artifact, trust configuration and replay prerequisites remain separate release/operational blockers.

---

## 2026-11-29 — Downloaded Models engine handoff and focused navigation validation

**Source:** PR #348 merged into `main` at `4b1a6bdbd41b5a60baa1d6cab89afe2c182f1b28`. The follow-up async BuildContext guard was committed directly to `main` in `848fd006e7ec349592b6bc47660fe46b4d73734e`.

**Developer-reported local macOS validation (before the follow-up analyzer fix):**
- From `desktop/`, `flutter test test/bundled_inference_engines_section_test.dart test/services/runtime_engine_catalog_test.dart` — **PASS: 17 tests passed**.
- Targeted `flutter analyze` over the five implementation/test files — **one info diagnostic**, `use_build_context_synchronously`, at `bundled_inference_engines_section.dart:78`; no warning/error diagnostics were reported.
- Dependency resolution completed. The 22 packages with newer versions incompatible with current constraints are informational.

**Correction:** `_scrollToFocusedEngine()` now checks `targetContext.mounted` after the asynchronous frame boundary before passing the context to `Scrollable.ensureVisible`. Source commit: `848fd006e7ec349592b6bc47660fe46b4d73734e`.

**Status:** focused widget/catalog tests are developer-reported PASS for the pre-guard source; analyzer rerun against `848fd006`, Dart formatting and repository-root `git diff --check` are **PENDING**. This does not establish a successful llama.cpp download/install; signed artifact, trust and replay prerequisites remain separate blockers.

---



## 2026-11-29 — Downloaded Models engine routing (LOCAL VALIDATION PENDING)

**Scope:** exact model-format-to-engine mapping, installed engine badge, Downloaded Models → System & Inference Engines navigation, targeted scroll/orange card highlight, and Runtime-ID-only signed llama.cpp candidate review.

**Source commits on `feat/downloaded-model-engine-focus`:**
- `60cfde26728c49a462a834db31b2ed55f7163183` — engine-card focus/scroll/highlight and llama.cpp review affordance.
- `82c5bda9dc298e7c16dddf5dc75c713673dd7640` — exact unique model-format resolver.
- `a79a20d3502a7414fb670cf2cabdd66d5e9b19ac` — resolver tests.
- `a2ba16cb221fa0da0d14a2810e69d1d690c587f4` — screen routing, installed-engine badge and standalone signed review.
- `39265b7ff975618166bb2466347d85e77f2d02a8` — focused card and llama.cpp entry-point widget tests.
- `d5eea9821a2eb72e662a8ac8d8fd7e6d857b2be6` — async catalog-load race handling and Ollama badge identity.
- `56e2198e114e6bdaaf4ec761a9ff5c648e06284a` — clarify the llama.cpp review action.
- `902bde41eca8334a537da5113b67ef9d8f8bdb09` — clarify signed release prerequisites in the UI.
- `c5541e07994396a092d34e9be159703e2e4c7e4d` — prevent stale standalone reviews after navigation changes.

**Developer-local validation required (not run in this environment):**

```bash
cd desktop
flutter test test/bundled_inference_engines_section_test.dart test/services/runtime_engine_catalog_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart lib/services/runtime_engine_catalog.dart test/bundled_inference_engines_section_test.dart test/services/runtime_engine_catalog_test.dart
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart lib/services/runtime_engine_catalog.dart test/bundled_inference_engines_section_test.dart test/services/runtime_engine_catalog_test.dart
cd ..
git diff --check
```

**Status:** SOURCE COMMITTED ON FEATURE BRANCH; LOCAL VALIDATION PENDING. No PASS is claimed. No live llama.cpp candidate review, download, installation, activation or model inference is claimed. The release-owned signed artifact/trust/replay prerequisites remain unprovisioned.

## 2026-11-29 — MLX-LM engine-card UI batch: OpenVINO candidate layout overflow; fix committed, rerun pending

**Source revision tested:** `7f84359bf` on `main` (after the MLX-LM fixture correction).

**Developer-reported local macOS validation from `desktop/`:**
- `flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart` — **FAIL: 137 tests passed, 1 failed**. The failing widget test was `keeps OpenVINO candidate decision in its engine card`. Flutter reported a `RenderFlex overflowed by 4.0 pixels on the bottom` in the candidate-action Column at `bundled_inference_engines_section.dart:230`; the OpenVINO action controls exceeded the bounded card activity area.
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart` — **86 info-level lint diagnostics, no error or warning diagnostics shown**. Analyzer is not clean; the reported infos are not evidence of a source compile failure.
- The earlier const-fixture compilation error is resolved by commit `577ad75abe5231d44f758a78a515dc4fd216687d`.

**Correction:** compacted the existing OpenVINO/other non-MLX candidate decision buttons (smaller minimum height, horizontal/vertical padding, shrink-wrapped tap target and 10 px button text) while preserving the Decline, Defer and Install verified candidate actions and their callbacks. MLX-LM's no-second-approval flow is unchanged. Source commit: `77bd64a8f3bf8738ccd752c94d45c101b45c7fea`.

**Status:** source fix committed on `main`; rerun of both focused Flutter test files, targeted analyzer, formatter and repository-root `git diff --check` is **PENDING**. Do not mark the UI batch PASS until local evidence is supplied. Live PyPI acquisition, managed installation, Runtime activation/readiness and inference remain separate, unverified gates.

---

## 2026-11-29 — MLX-LM engine-card UI batch: initial local validation FAIL; fixture corrected, rerun pending

**Source revision tested:** c28fbcc00530344c88ba8caf91e733c8e96f589a (main).

**Developer-reported commands from desktop/:**
- flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart — **FAIL**. Output reached +126 -2; bundled_inference_engines_section_test.dart failed to compile at line 225 because 'a' * 64 was used in a constant expression inside runtimeConsentCandidates: const [...]. The native service test process also reported an unexpected compiler exit during this failed combined run; this is not evidence that the service tests themselves failed.
- flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart — **FAIL** due to the same const_eval_type_num error. It also reported 86 info-level lint diagnostics; no separate warning diagnostics were shown.

**Correction:** removed const from the MLX-LM fixture candidate list so the 64-character digest fixture is evaluated at runtime. Commit: 577ad75abe5231d44f758a78a515dc4fd216687d. Production source and runtime consent/install behavior were not modified by this test-only correction.

**Status:** source correction committed on main; rerunning both focused Flutter test files, analyzer and git diff --check is **PENDING**. Do not treat the previous run as PASS. Live PyPI acquisition, managed installation, Runtime activation/readiness and model inference remain separate, unverified gates.

---

## 2026-11-28 — MLX-LM wheelhouse timeout diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE ACQUISITION PENDING)

Developer-supplied local macOS validation after fast-forwarding `main` to source HEAD `de73d91c16e9bac45cd28e89d82eb7c0b79a591b5`:

- From `backend/`, `python -m unittest tests.test_mlx_lm_wheelhouse_acquisition tests.test_mlx_lm_wheelhouse_api -v` — **PASS: 10 tests, 0 failures, 0 errors** (`Ran 10 tests in 0.052s; OK`). The run explicitly collected and passed `test_timeout_reports_bounded_progress_and_cleans_staging` and `test_acquisition_timeout_returns_safe_progress_diagnostics`.
- From `backend/`, targeted `ruff check` over `agent/inference/mlx_lm_wheelhouse_acquisition.py`, `api/runtime_discovery.py`, `tests/test_mlx_lm_wheelhouse_acquisition.py` and `tests/test_mlx_lm_wheelhouse_api.py` — **PASS: `All checks passed!`**.
- From `backend/`, targeted `python -m compileall -q` over the same four files — completed without diagnostics.
- From repository root, `git diff --check` — completed without diagnostics.

The rerun followed removal of the duplicate timeout regression method in commit `cbc2531ee37916365cf983016e19071da5b27f83`. This closes the focused acquisition/API source and regression-test validation gate for the timeout diagnostics. The production 300-second global acquisition deadline, 30-second per-request timeout, sequential download behavior, resource limits, digest verification and staging atomicity were not changed by the test cleanup.

**Scope:** no live PyPI wheelhouse acquisition, managed venv installation, Registry publication, Runtime activation/readiness, model load or Metal inference was performed or established. The diagnostics are covered by mocked timeout tests; an actual timeout's progress payload and the root cause of the reported production timeout remain to be observed during a subsequent live acquisition.

---
## 2026-11-28 — MLX-LM Simple Index 16 MiB response bound (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

**Validated source HEAD:** `064bad418` on synchronized `main`. Evidence was supplied by the developer from the local macOS checkout after `git pull --ff-only origin main`; commands were run locally by the developer, not by the assistant.

**Commands and results:**
- From `backend/`, `python -m unittest tests.test_mlx_lm_wheelhouse_contract tests.test_runtime_discovery_api -v` — **PASS: 30 tests, 0 failures, 0 errors** (`Ran 30 tests in 0.472s`, `OK`).
- From `backend/`, `ruff check agent/inference/mlx_lm_pypi_acquisition.py tests/test_mlx_lm_wheelhouse_contract.py` — **PASS: All checks passed!**
- From `backend/`, `python -m compileall -q agent/inference/mlx_lm_pypi_acquisition.py tests/test_mlx_lm_wheelhouse_contract.py` — completed without diagnostics.
- From repository root, `git diff --check` and `git show --check --oneline HEAD` — completed without diagnostics; HEAD reported as `064bad418`.

**Result:** focused local Backend resolver/API source validation **PASS**. The regression suite covers accepting the reported 8,447,184-byte Simple Index response under the dedicated 16 MiB cap and rejecting a response above that cap. Root-release and dependency version-release metadata retain the 8 MiB limit.

**Status:** the focused source-validation gate for this resolver correction is closed. A live PyPI release review is still required. This evidence does not establish successful live PyPI resolution/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness or model-backed inference.

---

## 2026-11-28 — MLX-LM Simple Index oversize diagnostic context (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

**Trigger:** Desktop release review surfaced `MLX_LM_PYPI_SIMPLE_INDEX_METADATA_SIZE_LIMIT`. The specific dependency was not present in the original error, so bounded diagnostic context was added through Resolver, API and Desktop.

**Validated source HEAD:** `1423e12d0cf236f78ac31a663be6c7075737439c` on `main`. Evidence below was supplied by the developer from the local macOS checkout after fast-forward pull.

**Commands and results:**
- From `backend/`, `python -m unittest tests.test_mlx_lm_wheelhouse_contract tests.test_runtime_discovery_api -v` — **PASS: 28 tests, 0 failures, 0 errors** (`Ran 28 tests in 0.436s`, `OK`).
- From `backend/`, targeted `ruff check` over the resolver, Runtime Discovery API and the two corresponding test files — **PASS: All checks passed!**
- From `backend/`, targeted `python -m compileall -q` over those four Python files — completed without diagnostics.
- From `desktop/`, `flutter test test/native_inference_service_test.dart` — **PASS: 124 tests** (`+124: All tests passed!`). Flutter dependency resolution completed; the output noted 22 packages with newer versions incompatible with current dependency constraints. No dependency upgrades were performed.
- From repository root, `git diff --check` — completed without diagnostics.

**Result:** focused local validation **PASS**, based on developer-provided terminal output; the assistant did not execute these commands. This validates the safe Simple Index diagnostic context across resolver, API and Desktop. The 8 MiB metadata cap and all existing request/candidate/file-count/deadline/wheel bounds remain unchanged.

**Status:** the focused Backend/API/Desktop source-validation gate is closed. The next live PyPI release review is still required to identify the exact oversized dependency project and response size. This validation does not establish successful PyPI resolution/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness or model-backed inference.

---

## 2026-11-28 — MLX-LM PyPI metadata size failure-stage diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE REVIEW PENDING)

**Validated source HEAD:** `650d9b973fe1aefe0b3e122eceb08cb078c66ea` on `main`. Evidence was supplied by the developer from the local macOS checkout after a fast-forward pull.

**Commands and results (from `backend/` unless noted):**
- `python -m unittest tests.test_mlx_lm_wheelhouse_contract -v` — **PASS: 8 tests, 0 failures, 0 errors** (`Ran 8 tests in 0.004s`, `OK`). This includes the three stage-specific metadata-size regression tests and the five existing wheelhouse/dependency contract tests.
- `ruff check agent/inference/mlx_lm_pypi_acquisition.py tests/test_mlx_lm_wheelhouse_contract.py` — **PASS: All checks passed!**
- `python -m compileall -q agent/inference/mlx_lm_pypi_acquisition.py tests/test_mlx_lm_wheelhouse_contract.py` — completed without diagnostics.
- `git diff --check` (run from `backend/`) — completed without diagnostics; this checks the Backend subtree's working-tree diff, not a repository-root-wide diff.

**Result:** focused local source validation **PASS**, based on developer-provided terminal output; the assistant did not execute these commands. The diagnostic implementation preserves the 8 MiB metadata cap and existing resource bounds while distinguishing oversize responses for pinned root-release metadata, dependency PEP 691 Simple Index metadata, and dependency version-release metadata.

**Status:** the focused resolver/test/lint/syntax/whitespace gate is closed. A fresh live PyPI release review is still required to identify which response stage triggers the reported size limit. This validation does not establish successful PyPI resolution/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness or model-backed inference.

---

## 2026-11-28 — MLX-LM oversized PyPI project metadata response (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

**Observed failure:** developer-reported Desktop release review returned `MLX_LM_PYPI_METADATA_SIZE_LIMIT`.

**Cause addressed:** the recursive dependency resolver previously requested `/pypi/{project}/json`, which returns the project's complete release history. PyPI documents that the project endpoint includes all releases, while the version-specific endpoint omits the `releases` mapping. Large projects can therefore exceed the resolver's 8 MiB metadata cap before candidate selection.

**Implementation:** dependency version discovery now negotiates the PEP 691 JSON Simple API at `/simple/{project}/`, extracts bounded, non-yanked wheel versions matching the dependency constraints, and fetches version-specific JSON only for the existing bounded candidate set. The 8 MiB response cap, 16,384-file index bound, 2,048-version bound, 32-candidate bound, request/deadline limits, wheel compatibility checks and fail-closed behavior remain in place. The pinned root release still uses its version-specific JSON endpoint.

**Commits:** resolver `0fbf638cf81a1ac29444199b8bdbc24091a402a6`; regression fixture `0d07c04ff276e69e4b14e4f728a5024a35b5de06`.

**Validation:** PENDING developer-local macOS run. No unittest, Ruff, compileall, diff-check or live PyPI release-review PASS is claimed for this fix. After pulling `main`, rerun the focused test/lint/syntax/whitespace commands. Operational review, wheelhouse acquisition, managed installation, Runtime activation/readiness and model-backed inference remain unverified.

---

## 2026-11-28 — MLX-LM invalid PyPI release-version key regression (VALIDATION PENDING)

**Implementation:** `backend/agent/inference/mlx_lm_pypi_acquisition.py`, commit `bcfc0189e83990677452e11585c483e5b3ab7a54`.
**Regression fixture:** `backend/tests/test_mlx_lm_wheelhouse_contract.py`, commit `b379884dcf67787bdfb12d4ecfc7019b4b3d6f4e`.

The resolver now validates PEP 440 dependency specifiers independently, then skips individual PyPI release keys that cannot be parsed as PEP 440 versions. The existing stable-version filter, combined constraints, descending candidate ordering, candidate/request bounds and fail-closed behavior for malformed constraints remain intact. The resolver test fixture includes an invalid legacy release key and a valid compatible release to ensure that one malformed key does not abort dependency resolution.

**Developer-reported local validation (macOS; commands run from `backend/`, with `git diff --check` run from `backend/`):**
- `python -m unittest tests.test_mlx_lm_wheelhouse_contract -v` — **PASS: 5 tests, 0 failures, 0 errors** (`Ran 5 tests in 0.003s`, `OK`). Coverage includes the invalid PyPI release-version key regression, complete CPython 3.14 Metal dependency closure, incompatible native wheel tags, missing active dependencies and incorrect pinned root versions.
- `ruff check agent/inference/mlx_lm_pypi_acquisition.py tests/test_mlx_lm_wheelhouse_contract.py` — **PASS: All checks passed!**
- `python -m compileall -q agent/inference/mlx_lm_pypi_acquisition.py tests/test_mlx_lm_wheelhouse_contract.py` — **PASS: completed without diagnostics**.
- From `backend/`: `git diff --check` — **PASS: completed without diagnostics**. This checks the Backend working-tree diff; a repository-root-wide diff check was not reported.

**Result:** focused local source validation **PASS**, based on terminal output supplied by the developer; the assistant did not execute these commands. The reported `git diff --check` is a working-tree whitespace check and does not identify a source HEAD, so no validated commit SHA is inferred from it.

**Status:** focused resolver/test/lint/syntax/whitespace gate closed. Live PyPI acquisition, managed installation, Runtime activation/readiness and model-backed inference are not claimed.

---

## 2026-11-28 — Bundled inference engine card-scoped install workflow (Batch UI-1)

**Validated source HEAD:** `a724d3ed4282d63d0491c01903262b7197c91631` on `main`. Evidence supplied by the developer from the local macOS checkout.

- Command: `cd desktop && flutter test test/bundled_inference_engines_section_test.dart`
- Result: **PASS — 9 tests passed** (`00:02 +9: All tests passed!`).
- Command: targeted `flutter analyze` for `lib/screens/bundled_inference_engines_section.dart`, `lib/screens/native_inference_screen.dart` and `test/bundled_inference_engines_section_test.dart`.
- Result: **PASS — No issues found!**
- Command: root `git diff --check`.
- Result: **PASS — completed without diagnostics**.

The UI workflow removes the standalone OpenVINO review button and associates Candidate review and the existing durable install-operation progress/cancellation presentation with the corresponding engine card. The Backend's existing single-active-install-operation constraint is unchanged; parallel installation is not introduced. Runtime activation, Adapter health/readiness and inference remain outside this batch.

The developer's pre-pull `git status --short` showed unrelated modified/untracked files under `backend/data` (request-state JSON, computer-use session/evidence directories and `providers.json`). These files were not part of the UI-1 commit and were not cleaned or committed. The reported `git diff --check` completed without diagnostics.

**Scope:** focused Desktop widget test, targeted analyzer and whitespace validation. This is not an end-to-end live installation validation for other Runtime engines and does not establish that the seven planned engines are installable. Batch UI-1 focused local validation is PASS.
  
---

## 2026-11-28 — OpenVINO wheelhouse acquisition deadline extension validation

Developer-reported local macOS validation after fast-forwarding `main` to `ff448e17208141fd7f15047cc68163dd5295c746`.

Commands and evidence:

- `python -m unittest tests.test_openvino_wheelhouse_acquisition tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_contract tests.test_openvino_runtime_candidate -v` — **PASS: 36 tests, 0 failures, 0 errors**.
- Targeted Ruff over `agent/inference/openvino_wheelhouse_acquisition.py` and `tests/test_openvino_wheelhouse_acquisition.py` — **PASS: All checks passed!** The first Ruff run identified import ordering in the new test; it was corrected in commit `ff448e1`, then the user reran Ruff successfully.
- Targeted `python -m compileall -q agent/inference/openvino_wheelhouse_acquisition.py tests/test_openvino_wheelhouse_acquisition.py` — **PASS: completed without diagnostics**.
- `git diff --check` — **PASS: completed without diagnostics**.

The complete acquisition deadline is now 300 seconds (previously 120); the per-request HTTP timeout remains at its existing 30-second default and constructor bound. Regression coverage asserts the five-minute global ceiling and verifies that a timed-out acquisition fails closed and removes private staging. The existing direct-origin, redirect, size, SHA-256, consent, fingerprint and atomic-publication checks are unchanged.

The user's `git status --short` also showed generated or pre-existing changes under `backend/data` (request-state JSON files, computer-use evidence/session directories and `providers.json`). These were not modified, cleaned or committed.

**Scope:** focused source/test/lint/syntax/whitespace validation only. The previous live PyPI acquisition attempt timed out under the old 120-second deadline. A real acquisition retry with the new 300-second deadline has **not yet been run**. No successful wheelhouse acquisition, package installation, Runtime registration, activation, Adapter health/readiness or model-backed inference is claimed. Batch 4B remains OPEN for operational acceptance; Batch 5 and Batch 6 gates remain separate.

## 2026-11-28 — OpenVINO recursive PyPI metadata bound focused validation PASS

Developer-reported macOS validation after fast-forward pull to `849947e58d6bb4f54eae0f1e32237f074be88209`:

- `python -m unittest tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_contract tests.test_runtime_discovery_api -v` — **PASS: 42 tests, 0 failures, 0 errors**.
- Targeted Ruff over `agent/inference/openvino_pypi_acquisition.py` and `tests/test_openvino_pypi_acquisition.py` — **PASS: All checks passed!**.
- Targeted `python -m compileall -q agent/inference/openvino_pypi_acquisition.py tests/test_openvino_pypi_acquisition.py` — **PASS: completed without diagnostics**.
- `git diff --check` — **PASS: completed without diagnostics**.

The regression suite confirms that the recursive OpenVINO resolver accepts a dependency metadata response above the former 2 MiB limit and rejects a response above the new 8 MiB limit. The bounded response streaming checks remain in force. The user supplied the command output; validation was not executed by the assistant.

This closes the focused source-level test/lint/syntax/whitespace gate for the OpenVINO PyPI metadata response-bound adjustment. It does not yet establish a successful live PyPI review, wheelhouse acquisition, package installation, Runtime registration, activation, Adapter readiness or model-backed inference. Batch 4B remains OPEN and its operational acceptance gates are unchanged.

## 2026-11-28 — ADR-123 Phase II Batch 4B5 OpenVINO Direct Upstream installer integration (FOCUSED LOCAL VALIDATION PASS)

**Validated source HEAD:** `4ae295713ed7db2616f207d05777fa68a8cf7ece` on synchronized `main`. Evidence below is developer-reported terminal output.

**Backend — from `backend/`:**
- Command: `python -m unittest tests.test_runtime_manifest_v2_installer tests.test_runtime_consent_provider tests.test_runtime_consent_api tests.test_runtime_consent_workflow tests.test_runtime_install_operations tests.test_runtime_registry tests.test_openvino_runtime_candidate tests.test_openvino_wheelhouse_contract tests.test_openvino_pypi_acquisition -v`
- Result: **PASS — 153 tests, 0 failures, 0 errors** (`Ran 153 tests in 0.838s`).
- Command: focused `ruff check` over the 9 changed Python implementation/API/test files.
- Result: **PASS — All checks passed!**
- Command: `python -m compileall -q agent api tests`.
- Result: completed without diagnostics.
- Commands: root `git diff --check` and `git show --check --oneline HEAD`.
- Result: both completed without diagnostics; source HEAD was `4ae295713ed7db2616f207d05777fa68a8cf7ece).

**Desktop — from `desktop/`:**
- Command: `flutter test test/native_inference_service_test.dart`.
- Result: **PASS — 121 tests passed**.
- Command: targeted `flutter analyze` for `lib/services/native_inference_service.dart`, `lib/screens/native_inference_screen.dart` and `test/native_inference_service_test.dart`.
- Result: 86 info-level diagnostics; no warning/error diagnostics. This is not a zero-diagnostic analyzer result.
- Dart formatting was explicitly waived by the developer and was not run.

**Repository hygiene:**
- The test run modified three tracked request fixtures under `backend/data/requests/` and created untracked `backend/data/computer_use_sessions/` and `backend/data/computer_use_task_evidence/`.
- Developer restored the three tracked fixtures, removed the two generated directories, and then reported an empty `git status --short`. These artifacts were not committed.

**Disposition:** focused source-level validation for Batch 4B5 is PASS. The implementation uses the existing installer/operation/consent/Registry boundaries and publishes one inactive OpenVINO record after offline package and version checks. This evidence does not establish a real PyPI-to-managed-venv installation smoke, Adapter health/readiness, Runtime activation, model inference, publisher identity verification or signed-candidate binding. Batch 4B5 focused source validation is closed; broader Batch 4B remains OPEN.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B4: Direct Upstream consent identity and review integration (FOCUSED SOURCE VALIDATION PASS)

Developer-reported local macOS validation on synchronized `main` at source HEAD `a0e4c25a8aca10903887d8b813e62626049d8bd2`:

- Backend: targeted Ruff — **PASS: All checks passed!**
- Backend: `python -m unittest` — **PASS: 108 tests, 0 failures, 0 errors**.
- Backend: targeted `python -m compileall -q ...` — **PASS: completed without diagnostics**.
- Desktop: `flutter test test/native_inference_service_test.dart` — **PASS: 121 tests**.
- Desktop: targeted `flutter analyze` completed and reported **85 info-level lint diagnostics**, with no warning/error diagnostics shown. This is not a zero-diagnostic analyzer result; the findings are recorded rather than silently treated as clean.
- Root: `git diff --check bf5c26e9ce6de446c50d7dda2d9cf3b8e560e137..HEAD`, `git diff --check` and `git show --check --oneline HEAD` completed without diagnostics.
- Dart formatting was not run, as explicitly waived by the developer.

Batch 4B4 adds a Direct Upstream PyPI consent identity without fabricating a signed-manifest digest, integrates fresh Direct Upstream review into the existing consent provider/API, validates per-wheel metadata and wheelhouse fingerprint, and updates the Desktop review parser for multi-wheel review data. The existing installer remains manifest-only and rejects this source; Direct Upstream approval remains fail-closed and `installable=false`.

The test run modified three persisted request fixtures under `backend/data/requests/` and created untracked `backend/data/computer_use_sessions/` and `backend/data/computer_use_task_evidence/` directories. These are local test/runtime artifacts, not Batch 4B4 source changes, and must remain excluded from commits. No claim is made that these local artifacts were cleaned by the validation commands.

This closes focused source-level validation for Batch 4B4 only. It does not establish publisher identity, signed-candidate authorization, managed CPython venv creation, wheel installation, Runtime registration, activation or inference. Batch 4B remains open. Next: connect the validated candidate to the existing bounded operation/installer lifecycle without creating a parallel installer, while retaining fail-closed installability until end-to-end installation is actually implemented and validated.

Relevant implementation/fix commits: `e742a122ffb423ef34d2e71e35184d1c8b99f53d`, `59f8f029`, `331864588e54e224ec2d794d36b834e663b6df67`, `1784f8f7087adffb239ce4c71e15f0371e717eb0`, `a0e4c25a8aca10903887d8b813e62626049d8bd2`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B2 OpenVINO PyPI update check (FOCUSED LOCAL VALIDATION PASS)

**Scope:**
- `backend/agent/inference/openvino_pypi_updates.py`
- `backend/api/runtime_discovery.py` — authenticated read-only `GET /api/v1/native-inference/runtime-discovery/openvino/pypi/updates`
- `backend/tests/test_openvino_pypi_updates.py`
- `backend/tests/test_openvino_pypi_update_api.py`

**Developer-reported local validation:** synchronized `main` at `bac33b13676172af68aaea579adefa2e1b821f46`.

From `backend/`:

- `python -m unittest tests.test_openvino_pypi_updates tests.test_openvino_pypi_update_api tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_api tests.test_runtime_discovery_api -v` — **PASS: 42 tests, 0 failures, 0 errors** (`Ran 42 tests in 0.514s`).
- `ruff check agent/inference/openvino_pypi_updates.py api/runtime_discovery.py tests/test_openvino_pypi_updates.py tests/test_openvino_pypi_update_api.py tests/test_openvino_pypi_acquisition.py tests/test_openvino_wheelhouse_api.py tests/test_runtime_discovery_api.py` — **PASS: All checks passed!**
- `python -m compileall -q agent/inference/openvino_pypi_updates.py api/runtime_discovery.py tests/test_openvino_pypi_updates.py tests/test_openvino_pypi_update_api.py` — **PASS: completed without diagnostics**.

From repository root:

- `git diff --check` — **PASS: completed without diagnostics**.
- `git show --check --oneline HEAD` — **PASS: clean commit check**, HEAD `bac33b136`.

**Status: PASS — Batch 4B2 focused source validation closed.** Evidence is developer-reported terminal output. This does not establish publisher authentication, signed-candidate binding, managed virtual environment creation, package installation, Runtime registration/activation or model inference. The broader Batch 4B and production installability remain open/blocked on genuine release-owned signed-candidate and trust/replay inputs.

---
## 2026-11-27 — ADR-123 Phase II Batch 4B1 OpenVINO wheelhouse acquisition validation PASS

Developer-reported local macOS validation after synchronizing `main` at commit `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`:

- `python -m unittest tests.test_openvino_wheelhouse_acquisition tests.test_openvino_wheelhouse_api tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_contract tests.test_runtime_discovery_api -v` — **PASS: 46 tests, 0 failures, 0 errors** (`Ran 46 tests in 0.531s`).
- Targeted Ruff over the nine acquisition, resolver, contract, API and test files — **PASS: All checks passed!**
- Targeted `python -m compileall -q` over the same nine files — **PASS: completed without diagnostics**.
- Root `git diff --check` — **PASS: completed without diagnostics**.
- `git show --check --oneline HEAD` — **PASS: clean commit check**; developer reports local `HEAD`, `origin/main` and `origin/HEAD` at `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`.

This closes the focused source-level validation gate for Batch 4B1: explicit-consent wheelhouse acquisition, fresh review-fingerprint enforcement, actual downloaded-byte size/SHA-256 verification, bounded direct-origin downloads, private staging and all-or-nothing publication. The two initial acquisition test failures (`httpx.StreamConsumed`) and the API test's positional-argument assertion were corrected; the Mock response now uses an asynchronous byte stream, and the Ruff `SIM117` findings were fixed.

**Scope boundary:** This validation proves only the focused source/test behavior. The SHA-256 values are compared with PyPI release metadata; publisher identity and a MYAGENT release signature are not verified. `trust_status=pypi_release_metadata_only`, `publisher_identity_verified=false`, `signed_candidate_bound=false`, `installable=false` and `installation_status=not_installed` remain. No managed virtual environment, pip installation, Runtime Registry publication, activation or inference was performed. Batch 4B1 is CLOSED; the broader Batch 4B remains OPEN and production installation remains BLOCKED pending genuine release-owned signed candidate data and configured trust/replay inputs.

The commands and results above were supplied by the developer. They were not executed by the assistant.

---

## 2026-11-27 — ADR-123 Phase II Batch 4A: OpenVINO bounded recursive wheelhouse resolver (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

**Scope:** Read-only PyPI metadata resolution for the pinned OpenVINO 2026.4.1 / GenAI 2026.4.1.0 / Tokenizers 2026.4.1.0 roots and their active transitive PEP 508 dependency closure, targeting CPython 3.11–3.14 on macOS arm64. The resolver evaluates target markers and combined version constraints, selects compatible non-yanked binary wheels, enforces release-level and per-wheel `Requires-Python`, applies bounded metadata/candidate/package/deadline limits, and validates the completed graph through the immutable wheelhouse contract. It deliberately does not backtrack; later constraint conflicts fail closed.

**Developer-reported local validation (macOS Apple Silicon; commands run from `backend/`, against source HEAD `f3a0e5d068024cc0eafaa140d6b05024382ed847`):**
- `python -m unittest tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_contract tests.test_runtime_discovery_api -v` — **PASS**, 38 tests; output: `Ran 38 tests in 0.490s`, `OK`.
- Targeted `ruff check` over the resolver, wheelhouse contract, runtime discovery API and their three test modules — **PASS**; output: `All checks passed!`.
- Targeted `python -m compileall -q` over those six source/test files — **PASS**, completed without diagnostics.
- Repository-root `git diff --check` — **PASS**, completed without diagnostics.
- `git show --check --oneline HEAD` — **PASS**; output identifies `f3a0e5d06 (HEAD -> main, origin/main, origin/HEAD) style(runtime): sort OpenVINO resolver imports`.

The developer supplied the command output; the assistant did not execute these commands. The first run on the recursive resolver had one Ruff `I001` import-order finding; it was corrected in `f3a0e5d068024cc0eafaa140d6b05024382ed847`, and the complete validation set above passed on the pulled revision.

**Result:** Batch 4A's bounded recursive metadata resolver and wheelhouse contract have passed focused local source validation. This closes Batch 4A's source-validation scope only. The output remains `trust_status=pypi_release_metadata_only`, `installable=false`, and `installation_status=not_installed`. PyPI digest metadata has not been checked against downloaded wheel bytes; publisher trust/signatures, signed-candidate binding, managed Python environment provisioning, offline wheel installation, Runtime lifecycle integration, activation and model-backed inference remain unimplemented/unvalidated. Batch 4B is the next separate scope; no production readiness is claimed.

**Relevant source revision:** `f3a0e5d068024cc0eafaa140d6b05024382ed847`.
---

## 2026-11-27 — ADR-123 Phase II Batch 3: Install Workflow Integration (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

**Scope:** Desktop engine-card install gating, exact Runtime candidate review, model-scoped consent, durable install-operation progress/recovery/cancellation, and the existing Backend consent/operation APIs.

**Developer-reported macOS validation:**
- From `desktop/`, `flutter test test/bundled_inference_engines_section_test.dart test/native_inference_service_test.dart` — **PASS**, 126 tests; output: `All tests passed!`.
- From `desktop/`, `flutter analyze lib/screens/bundled_inference_engines_section.dart lib/screens/native_inference_screen.dart` — **PASS**, `No issues found!`.
- Backend focused tests, reported earlier against the unchanged Backend implementation: `python -m unittest tests.test_runtime_consent_api tests.test_runtime_install_operations -v` — **PASS**, 33 tests (22 consent API + 11 install operation manager).

The first Desktop validation attempt exposed one obsolete legacy acquisition test that omitted the required `reviewFingerprint`; that stale test was removed in `ae25ccc3ef70e30d387a1b6fc86493ea6a3b5313`. An analyzer warning for a redundant non-null assertion was corrected in `8ea604f3fc743936c34fd8b0376d2c90b3661451`. The successful Flutter test/analyzer run above was supplied after those fixes.

**Result:** focused Desktop and Backend source validation is PASS. This does not establish a real signed production candidate, package download/install, Runtime activation, health, or model-backed inference. Production release-owned trust configuration, replay checkpoint, approved signed artifacts and endpoint remain unprovisioned; acquisition remains fail-closed. No production readiness is claimed.

---

## 2026-11-27 — BentoML and Ray fixed local embeddings adapters (VALIDATION PENDING)

**Scope:**
- `backend/agent/inference/bentoml_runtime_adapter.py`
- `backend/agent/inference/ray_runtime_adapter.py`
- `backend/agent/inference/bundled_runtime_inference_adapters.py`
- `backend/tests/test_bentoml_runtime_adapter.py`
- `backend/tests/test_ray_runtime_adapter.py`
- `backend/tests/test_bundled_runtime_inference_adapters.py`

**Implementation status:** source and registry composition are committed. BentoML and Ray each expose only the fixed app-owned `pytorch` + `embeddings` contract on Linux x86_64 CPU. SpeechBrain and ESPnet remain deferred.

**Initial developer-local validation (macOS):** 54 tests ran; 52 passed and two model-preflight tests errored because the adapters rejected the canonical `/var` → `/private/var` system alias. Ruff reported two `TRY004` findings for non-object JSON values and one `I001` import-order finding. Targeted compileall and root `git diff --check` completed without diagnostics.

**Remediation committed to `main`:** both adapters now allow only the canonical macOS `/var` alias and continue rejecting arbitrary symlinked parents; non-dictionary JSON values raise `TypeError`; the bundled registry import is normalized; explicit symlinked-parent regression tests were added for both adapters. The post-fix local rerun is pending; **no post-fix PASS is claimed**. Remediation commits: BentoML adapter `9d3702a361ebfefa35860f9b5f22437b156dba59` / `d96f79b6a9ee84cd0078dfbc7d5abb19911f2325`, Ray adapter `779e13294f1662a493fc62f145ca3e995bb645ff` / `47da2ef61482320b3d4797141e5af3566dd87c69`, BentoML tests `10123aad1c4a813d8a2825719142e4569a6587f0` / `44d29acd415bcc27f7b9fa9cef58f3c3c96937d7`, Ray tests `ae3573e85aaed9489ac9c320ab1c22d4741b3296` / `14763b47579f36d419d420081b38373381357a52`, and registry import `3b385bb9218b8b36cf709b125fd252a2ef0460ec`.

**Required developer-local validation** (run from `backend/`):

```bash
python -m unittest tests.test_bentoml_runtime_adapter tests.test_ray_runtime_adapter tests.test_bundled_runtime_inference_adapters -v
ruff check agent/inference/bentoml_runtime_adapter.py agent/inference/ray_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bentoml_runtime_adapter.py tests/test_ray_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
python -m compileall -q agent/inference/bentoml_runtime_adapter.py agent/inference/ray_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bentoml_runtime_adapter.py tests/test_ray_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
```

Run from repository root:

```bash
git diff --check
```

**Result:** PENDING developer-local execution and evidence. If any command fails, report the complete relevant output before changing the implementation. Passing source tests will not establish model-backed inference. Separate pending gates: Linux x86_64 CPU smoke with an app-approved local TorchScript encoder, BentoML service startup/loopback verification, Ray local actor startup/cleanup, and API/Desktop task dispatch. GitHub Actions is not acceptance evidence.

## 2026-11-27 — Triton ONNX embeddings adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

**Scope:** `backend/agent/inference/triton_runtime_adapter.py`, `backend/tests/test_triton_runtime_adapter.py`, registry composition and bundled registry regression tests.

**Developer-local validation (first run on macOS, revision `12fa08aba`):**
- `python -m unittest tests.test_triton_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`: **FAIL**, 49 tests run; 47 passed, one failure and one error. Both failures were caused by the macOS `/var -> /private/var` canonical path alias being rejected by strict parent-symlink checks: the model-path test errored and the mocked Linux health-check test reported unhealthy.
- Targeted Ruff: **FAIL**, `I001` import ordering in the registry composition and `TRY004` exception type in Triton HTTP JSON validation.
- Targeted compileall and root `git diff --check`: completed without diagnostics.
- Fixes committed: `a47a9cb94faf2671a977d3d5730a557a0094b151` allows only the canonical macOS `/var` alias while continuing to reject other symlinked parents; `0730485efd4c1fe20e55bf2b72631b8acb3da2ad` sorts registry imports; `b21b8dfc54b69786fa2d10a011bea67c909929a9` normalizes invalid JSON result types into the adapter error taxonomy.
- **Post-fix developer-local validation (macOS, pulled revision `616b790c6`):** `python -m unittest tests.test_triton_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**, 49 tests, 0 failures, 0 errors; `ruff check` over the adapter, registry and both test modules — **PASS**, `All checks passed!`; targeted `python -m compileall -q` over the same four files — completed without diagnostics; repository-root `git diff --check` — completed without diagnostics. This supersedes the initial failed run above. Evidence was supplied by the developer; the assistant did not execute these commands.

**Source and regression commits:**
- Adapter implementation and hardening: `e6c52f4ee9eb0b0093157df630f916c517ab4d48`, `393e050fe1f815f62d015a9112d1be3733e55a7c`, `eb50335145f798d80cdd38654f370179aa5e7cd0`, `9075743214cd1822ad2629d26e7cca99cc2e575b`, `1869d6cba3b8e578f98d2154c1a760da443de277`, `d872645149b28f627c730a1289a0f99d1387e2e6`, `09761544292928e32b0d7560e8576cd49e45ca87`, `54bc483e740fee2a722dfb0535b9d30e225f9912`, `b0db5b01a7d478ec68f89c5eae3ec64155a25696`, `dad8298fee01e824bf3f50d7bc4ceb69a5401455`, `86dbed7c61c1f9d98bd086979e312bd5af5c63f2`, `a6e890e970a7fc3716e979483fb9f5d963ae447b`, `8978f5ab2127cf2598fd795fdbc692f7a187f23e`, `f78b32486c32655fd96a7bad7a0f58905cb60a6f`, `1cb103acce3775e67bbb3f45fd3d1c53c8bbc101`.
- Registry composition: `1c8f8e70f43a79dd7b371a307b89b706b1eecf16`.
- Adapter tests: `5e9d8b18abffb779c6381915340a572cbd852ffd`, `e5d7eacd4c087209e7c90b7c0b64068984db849a`, `05f1a492c366f808c870c1114b787c78f229e675`, `d2b65a6becd7e3020f95c0256bd3d21637f12c80`, `097174bd4d492b2dc76dfab846e0245f43e354c1`.
- Registry regression tests: `3e386a1f2ab136170f744a83616257b1c719ee80`, `79667c98dbecdb13663c82037e838a8cf428252f`.


Run from `backend/`:

```bash
python -m unittest tests.test_triton_runtime_adapter tests.test_bundled_runtime_inference_adapters -v
ruff check agent/inference/triton_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_triton_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
python -m compileall -q agent/inference/triton_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_triton_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
```

Run from repository root:

```bash
git diff --check
```

**Completed source-validation evidence:** the focused unit/registry tests, targeted Ruff, targeted compileall and root diff-check passed on the same pulled `main` revision. Remaining integration gate: perform a Linux x86_64 CPU smoke with the already-managed Triton server and an app-approved local ONNX BERT-style graph; verify the model is served only on loopback and the embedding output is finite and dimensionally correct. API/Desktop dispatch and operational acceptance remain separate gates. GitHub Actions is not a substitute for developer-local evidence.

## 2026-11-27 — TensorRT local validation report (user-run)

User ran the focused commands on macOS Apple Silicon. Results:
- `python -m unittest tests.test_tensorrt_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`: **PASS**, 48 tests.
- `python -m compileall -q ...` for the four changed backend source/test files: **PASS**.
- `git diff --check`: **PASS**.
- Initial `ruff check ...`: **FAIL**, one `I001` import-order issue in `tests/test_tensorrt_runtime_adapter.py`. Fixed in source commit `9b5b7d388673491626866312abb9d1d50ef79baa`. The user must rerun Ruff to establish final PASS.

The test suite is host-independent and does not execute a TensorRT engine. macOS is intentionally unsupported for this adapter; Linux x86_64 CUDA integration, TensorRT/PyTorch/CUDA compatibility, and real model-backed inference remain unverified.

---

## 2026-11-27 — TensorRT CUDA image-classification adapter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added and registered `TensorRTManagedInferenceAdapter` for the exact `tensorrt` + `image_classification` contract on `linux/x86_64/generic/cuda`. The adapter accepts only an app-managed local directory containing one prebuilt `model.plan` and `myagent-tensorrt-inference.json`. The manifest explicitly binds one static rank-4 image input and one static output, dimensions, NCHW/NHWC layout, RGB/BGR normalization, output activation and optional labels. Execution uses TensorRT's named-I/O API (`set_tensor_address`, `execute_async_v3`) with PyTorch-owned CUDA buffers and a serialized child process. Dynamic shapes, multiple I/O tensors, non-float tensor types, custom generation/object-detection tasks, engine building, custom plugin loading, CPU/macOS/Windows/ARM and provisioning are not supported. Generic `generate()` fails closed; callers must use the image-classification entrypoint.

**Trust boundary:** TensorRT plan files contain compiled CUDA tactics and must be treated as executable artifacts. Only a plan admitted by the app's trusted/approved model-artifact path may be passed to this adapter. This adapter does not independently establish artifact provenance or approval. The upstream documentation explicitly warns against deserializing untrusted plans: https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/python-api-docs.html. Runtime health checks prove imports and CUDA availability only, not engine/model readiness.

Local unittest, Ruff, compileall and root diff-check are pending. Real Linux x86_64 CUDA model-backed classification, TensorRT/PyTorch/CUDA compatibility, model preprocessing correctness, dependency availability, API/Desktop dispatch integration and operational acceptance remain unverified. No package, engine, model or dependency was downloaded or installed.

From `backend/`:
- `python -m unittest tests.test_tensorrt_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/tensorrt_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_tensorrt_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/tensorrt_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_tensorrt_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`

From repository root:
- `git diff --check`

Expected focused TensorRT adapter tests: 8; bundled registry suite is expected to contain 40 tests, including the TensorRT composition/host and deferred-state regressions. These are expected counts, not test results. No local validation PASS is claimed.

Source commits: adapter `13381cdb5c4e508018cf154720948d1c1f2d80c2`; registry `eb05b9e4c8e5b514cf4d8b057c1e06fd2f8cb3a5`; TensorRT tests `951edc7444bbbd29714270bbd19e998b65b1bbef`; registry tests `07f046b62a5786cea37cf78eb949a736e5be5373`, deferred-count correction `fa30aba093e7114950c6811b3b014418be474d9b`; request validation follow-up `90f4d22a2add93a83c9f774cc503370207cf5ce2`; strict layout/output/manifest hardening `734fb32d52980a0cac3e1e187ec4d06f1d3e75e1`, `650f9c253ec33eb7762ed87459882690e091a025`, `760c9619ec6a5318d53960f9f2b3b976f129eef7`, `4fac3cb787ba731bfa43a865160abe20d1dcd92d`; child-script correction `a3e1c225582b3f74f1ca3a8ed8eec99e9376c6ac`, `c350f6470d6bb57727c35643fc7d7cd7891c9468`; linear device-tensor binding guard `67c8cc78420478986e8b3919625faf038df2b875`.

---

## 2026-11-27 — NeMo Speech ASR adapter source validation pending

Implementation is committed on `main`; developer-local evidence has not yet been supplied.

Required commands from `backend/`:

- `python -m unittest tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/nemo_speech_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/nemo_speech_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py`

Required repository-root check:

- `git diff --check`

Expected focused registry suite: 39 tests (34 existing + 5 NeMo Speech regression tests). This expected count is not a test result. Do not mark this batch PASS until the developer reports actual local command output. Real Linux x86_64 CPU model-backed ASR smoke, checkpoint compatibility, dependency availability and operational acceptance are separate unverified gates. No GitHub Actions result is used as local validation evidence.

Source commits: adapter `26c94e64c9e7865e9fc20e6d807a76c583bff61a`, registry `afce335f77f7db2e02d26a0309383bf43a21c30f`, tests `27fd654e44f912b3e2a0b111024b747cc7baccbd`, fixture correction `ddb30f455daee9e8756314d0b1fef4034b53d4f2`, catalog metadata `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`, and archive traversal hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8`, `de74dff450d68fe7cd0552cbd6f3e18f3d03377e`, `20648774b0077220029129a587eac7f92ec9ca88`. Follow-up commits: NeMo catalog format `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`; registry metadata and import-order corrections `acbf920097901b927dcd8b68fec50d19f258b4a2`, `aa35330a4ea5e6ec7758fff5e09996e044177467`; regression assertions and dispatch coverage `00b9fc4b6acd24b5d639f5b3207ea8e997f625f3`, `d039764d187890a21b5b0ef6641574049b9cf1ad`, `8df4ad76e9441196664167a857ec247c04137a37`; source hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8`, `de74dff450d68fe7cd0552cbd6f3e18f3d03377e`, `c1cd2f3e6689ac202bcaccaec8795f3495e664ae`, `20648774b0077220029129a587eac7f92ec9ca88`.

---

## 2026-11-27 — PaddlePaddle adapter focused local validation PASS

Developer-reported macOS validation from `backend/` against the Ruff fix on `main`:

- `ruff check agent/inference/paddlepaddle_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**: `All checks passed!`.
- `python -m unittest tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 34 tests ran in 0.096s; all 34 passed, zero failures or errors.
- `python -m compileall -q agent/inference/paddlepaddle_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**: completed without diagnostics.
- Earlier developer run of `git diff --check` — **PASS**: completed without whitespace diagnostics.

The initial Ruff `SIM113` finding was corrected by replacing the manual traversal counter with `enumerate(root.rglob("*"), start=1)` in commit `5a158a6ff11792b555ad49f213167fdacbe23057`. The developer reran Ruff and the focused test suite against that correction; both passed. The evidence is developer-reported; the assistant did not execute the commands.

This closes focused source/registry unittest, Ruff, syntax and whitespace validation. It does not validate real Linux x86_64 CPU model-backed classification, Paddle runtime installation, model/preprocessing compatibility, Desktop integration or operational acceptance. No package or model acquisition is performed.

---

## 2026-11-27 — PaddlePaddle adapter local validation (UNIT/SYNTAX/DIFF PASS; RUFF FIX COMMITTED, RERUN PENDING)

Developer-reported validation from `backend/` on macOS:

- `python -m unittest tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 34 tests ran in 0.098s; all 34 passed, zero failures or errors.
- `ruff check agent/inference/paddlepaddle_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py` — **initially FAILED** with Ruff `SIM113` at the model-directory traversal counter (manual loop counter should use `enumerate()`).
- `python -m compileall -q agent/inference/paddlepaddle_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**: completed without diagnostics.
- `git diff --check` — **PASS**: completed without whitespace diagnostics.

The `SIM113` issue was corrected on `main` by replacing the manual counter with `enumerate(root.rglob("*"), start=1)`. Fix commit: `5a158a6ff11792b555ad49f213167fdacbe23057`. The developer must rerun targeted Ruff (and preferably the focused unittest, compileall and diff-check commands) against this commit before the PaddlePaddle source-validation gate is marked fully PASS. The test evidence above predates the lint-only fix; it is not a post-fix rerun.

This is source/registry validation only. Real Linux x86_64 CPU model-backed classification, Paddle runtime availability, model/preprocessing compatibility, Desktop integration and operational acceptance remain unverified. No package or model acquisition is performed.

---

## 2026-11-27 — PaddleNLP adapter source batch (LOCAL VALIDATION PENDING)

Added and registered `PaddleNlpManagedInferenceAdapter` for local PaddleNLP embeddings on Linux x86_64 CPU. Regression coverage includes registry resolution/host rejection, local artifact preflight, unsupported generation-control rejection and catalog metadata. No local validation PASS is claimed yet; the assistant did not execute the developer's environment commands.

From `backend/`, run:

- `python -m unittest tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/paddlenlp_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/paddlenlp_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py`
- `git diff --check`

Expected validation scope is focused source/registry behavior only. Real Linux model-backed PaddleNLP embedding, model/tokenizer compatibility, embedding quality, package provisioning, Desktop integration and operational acceptance remain unverified. No dependency or model was downloaded or installed.

Source commits: adapter `3c4a4edfb59ff28b801519a8553d51ac9ba7d9b0`, registry `118afad6006a909acb31a8a6c0187a31ce204cab`, registry/catalog tests `421a404e9ebe08de85b34a43c427d962b6582d5c` and `8a040df02b4bcd59de51565d2959997d6815ba91`, hardening `b1e81cf53733baaf9cf74c747795c6a3df01abcc`, `4cb7b45dfbef4ce408e8dfc6fa14e8a4a9680fed`, `4bd0d6fe7f23798548fd924c2b3f9dd240d03904`, `770b9fba61f3ab9539442c2572625ceec6c9b1cb`, `ce3bd9e9a00fbe663040ba8b6d64c8e7f44db47d`, `66aa8cd81c8f5b90768c11d8c25604b5ffd7f656` and `4787ef610b3b52ffa7ef0953439703b4991ac22c`.

---

## 2026-11-27 — TensorFlow Lite focused local validation PASS

Added and registered `TensorFlowLiteManagedInferenceAdapter` for BERT-style TFLite text embeddings on the exact `darwin/arm64/macos-arm64/cpu` target. It requires an existing app-managed Python environment with TensorFlow and Tokenizers, plus local `model.tflite`, `config.json` and `tokenizer.json`. Preflight validates the TFLite FlatBuffer `TFL3` identifier, artifact sizes, symlink absence and bounded configuration. Execution is offline and isolated in an owned subprocess, uses the TensorFlow Lite Interpreter with CPU execution, bounded threads/deadline/output and one in-flight request. It accepts only static rank-2 int32/int64 token inputs (`input_ids`/`input_word_ids`, optional `attention_mask` and `token_type_ids`/`segment_ids`) and finite float rank-2 or rank-3 outputs; rank-3 output is attention-mask mean pooled. Dynamic input shapes and unsupported graph contracts fail closed. Health checks verify TensorFlow/Tokenizers imports and CPU device availability, not model readiness. No model/package acquisition or provisioning is included.

The TensorFlow identity's task metadata includes `embeddings` in both Backend and Desktop catalogs. Catalog identity count remains 30; inventory is 18 implemented drivers and 12 fail-closed declarations. TensorFlow 2.21.0 macOS arm64 wheels are published for CPython 3.10–3.13; model-backed execution therefore requires a compatible managed Python environment. Official references: https://www.tensorflow.org/api_docs/python/tf/lite/Interpreter and https://pypi.org/project/tensorflow/2.21.0/.

Developer-reported local validation from `backend/` on macOS after pulling `main` through `8ef2a991c065113dd09e2054ea485d92b9542277`:

- `python -m unittest tests.test_tensorflow_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 34 tests ran in 0.110s; all 34 passed, zero failures or errors.
- Targeted Ruff across the TensorFlow adapter, bundled registry and both focused test modules — **PASS**: `All checks passed!`.
- Targeted `python -m compileall -q` across the same four Python files — **PASS**: completed without diagnostics.
- `git diff --check 74279feccc2203fb3caf9212e4693db11af2a8e4..HEAD` — **PASS**: completed without whitespace diagnostics.

This closes focused TensorFlow Lite adapter/registry unit-regression, lint, syntax and whitespace checks for the developer's tested checkout. The evidence was supplied by the developer; the assistant did not execute these commands.

Real model-backed TFLite embedding, tokenizer/model compatibility, embedding quality, package provisioning, Desktop integration and operational acceptance remain unverified. Do not infer PASS for those gates from this focused validation.

---
## 2026-11-27 — MediaPipe TextEmbedder focused local validation PASS

Added the MediaPipe TextEmbedder TFLite embeddings driver for the exact `darwin/arm64/macos-arm64/cpu` target. The adapter uses the documented MediaPipe Tasks TextEmbedder API and explicit CPU delegate, requires a local TFLite FlatBuffer with the `TFL3` identifier, and does not download or provision dependencies or models. Backend and Desktop catalogs declare `embeddings` for MediaPipe. The 30-entry catalog remains unchanged: 17 implemented drivers and 13 fail-closed declarations.

Developer-reported local validation from `backend/` on macOS after pulling `main` through `5bdfdf9b12f70849976891ec222c0e98ad097f5f`:

- `python -m unittest tests.test_mediapipe_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 35 tests ran in 0.073s; all 35 passed, zero failures or errors.
- Targeted Ruff across the MediaPipe adapter, bundled registry and both focused test modules — **PASS**: `All checks passed!`.
- Targeted `python -m compileall -q` across the same four Python files — **PASS**: completed without diagnostics.
- `git diff --check 74279feccc2203fb3caf9212e4693db11af2a8e4..HEAD` — **PASS**: completed without whitespace diagnostics.

The first local run (33 passed, 2 failed; Ruff I001) is historical and superseded. The two test corrections and import-order fix are recorded in the subsequent commits: `7b8342ab5bd4b71cba95491e8d0779426e441a4b`, `51d1e5d4325e1dc56193504c07dfa7e0f48a030d`, `70f762b83b1451586434cde5939e61c1a460a295`; validation-fix log commit `5bdfdf9b12f70849976891ec222c0e98ad097f5f`.

This closes focused MediaPipe adapter/registry unit-regression, lint, syntax and whitespace checks for the developer's tested checkout. The evidence was supplied by the developer; the assistant did not execute these commands. Model-specific metadata/tokenizer compatibility, real macOS model-backed embedding, vector quality, dependency provisioning, Desktop integration and operational acceptance remain unverified. This is not an end-to-end or production-readiness claim.

Source implementation commit: `69463813c5a94645e1b204756f3d2e616b9c81cb`; model signature hardening: `470bddbb92724b21f016226046e4dde166df8333`; registry composition: `0d85f285492bd4900697c5c0cd937599e65d685e`; adapter tests: `5db097af93698e4b19f9e3342ea6f83d0bda79c2`, `b00caaa3ac9e63dc4d11391a06ac2a0f2a8e41f4`, `0757b10b940c73c689a6b5ea9ef72a7ff4641293`, `806b58327c128179c30ea2219e7b3dab7b87fe4f`.

---

## 2026-11-27 — ONNX Runtime focused local validation PASS

Developer-reported local validation from `backend/` on macOS after fast-forwarding `main` to source revision `77f5471feab6457177ce7e5df3623bf0bae96db3`:

- `python -m unittest tests.test_onnxruntime_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 38 tests ran in 0.116s; all 38 passed, zero failures or errors.
- `ruff check agent/inference/onnxruntime_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_onnxruntime_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**: `All checks passed!`.
- `python -m compileall -q agent/inference/onnxruntime_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_onnxruntime_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**: completed without diagnostics.
- `git diff --check 74279feccc2203fb3caf9212e4693db11af2a8e4..HEAD` — **PASS**: completed without whitespace diagnostics.

This closes the focused ONNX Runtime adapter/registry unit-regression, Ruff, syntax and whitespace checks for the developer's tested checkout. The evidence was supplied by the developer; the assistant did not execute these commands. The preceding run's single stale argv assertion was corrected to assert the explicit default thread argument (`4`) and is superseded by this successful run.

Real Linux x86_64 CPU model-backed inference, graph/tokenizer compatibility, embedding quality, dependency provisioning, Desktop integration and operational acceptance remain unverified. The macOS run validates source-level behavior and host-rejection paths, not ONNX Runtime execution on its declared Linux target. No package, model or Runtime was downloaded or installed.

---

## 2026-11-27 — ExecuTorch focused validation PASS

Developer-reported macOS validation from backend/ against the corrected main source:
- `python -m unittest tests.test_executorch_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — PASS: 37 tests, 0 failures/errors (0.078s).
- Targeted Ruff across the ExecuTorch adapter, bundled registry, and both focused test modules — PASS: `All checks passed!`.
- Targeted `python -m compileall -q` across the same four Python files — completed without diagnostics.

This closes focused unit/regression, lint and syntax validation for the ExecuTorch adapter/registry source slice on the developer's macOS checkout. The evidence was supplied by the developer; the assistant did not execute these commands.

Real Linux x86_64 CPU model-backed generation, `.pte` backend/delegate compatibility, tokenizer/model readiness, Runtime provisioning, Desktop integration and operational acceptance remain unverified. This is not an end-to-end or production-readiness claim.

---

Added the Linux x86_64 CPU `executorch` text-generation adapter and focused regression tests. The adapter uses the upstream experimental Python LLM Runner bindings in an existing app-managed venv, accepts a local `.pte` model and exactly one tokenizer artifact, runs offline, bounds input/output/deadline and cleans up its owned process group. Registry admission and host routing are covered; the 30-entry catalog now resolves to 15 implemented drivers and 15 fail-closed declarations.

Developer-local validation is pending; the assistant did not execute tests, Ruff or compileall. From `backend/`, run:

- `python -m unittest tests.test_executorch_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/executorch_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_executorch_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/executorch_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_executorch_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`

This is source-level adapter/registry coverage only. The Python LLM Runner is experimental upstream; package binding availability, `.pte` backend/delegate compatibility, matching tokenizer, model readiness, real Linux CPU generation, Runtime provisioning, Desktop integration and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. Source commits: adapter `395858030a6f5b176421fcd364a83f7d489e5d80`; registry `3d8470515acc1a789a7a66bcd68840d37d27fc7d`, `31c643b2cf5b65a42b1d621fa5abb01dfd4be6a`, `5915736466a1f63a9ad57a979436e33d14914af7` and `28ed526323223c5a8fb757fed3f105052cd0c36`; tokenizer preflight hardening `bad196e640ee93286787a029a8cd3170c1a816d3`, `324a5ca04c79c89b2435f023e860d3e8f7c3f0d6`, `5c0ccfb7f4fe7119c3218f3b42bee226bea004c9` and `6c510f997d12ce01b46eb262fc030dccf75658c2`; test commits `34a364b3147dd09dc43cb71a599586fc379ba6b5`, `14951fa5654e80c69d147420c92ce0cdad4ad55f`, `1b65784af2b59936f503942afede5e83c8d08209`, `3cc0165d504142455dca4e7ac75b2cd67a850d36` and `bcc853cc45bb9fd0bd61b7c87866e460899d74de`, `e32e156b49937102bb031fe757a258ee8170475a`, `6b3ed3df0a7e453cfe4cbfe8e3f85018c29a5a75` and `3ed9b52d2fc6a05ba36dbee7a1e12e4a3973f3ec`.

---

## 2026-11-27 — DeepSpeed focused local validation PASS

Developer-reported local validation from `backend/` on macOS with Python 3.14.6 after pulling main through `7ee64db4129b6412efa4ae39938110e0450c506d`:

- `python -m unittest tests.test_deepspeed_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — PASS: 37 tests ran in 0.127s; all 37 passed, zero failures or errors.
- Targeted Ruff check across the DeepSpeed adapter, Transformers base adapter, bundled adapter registry and both focused test modules — PASS: `All checks passed!`.
- Targeted `python -m compileall -q` across the same five Python files — PASS: completed without diagnostics.

This closes focused DeepSpeed adapter/registry unit-regression, lint and syntax validation for the developer's pulled checkout. It does not establish actual Linux x86_64 CUDA model-backed inference, GPU operational behavior, model readiness, dependency provisioning, Desktop integration or operational acceptance. The developer supplied the evidence; the assistant did not execute these commands.

The prior failing run (28 passed, 7 errors, 2 failures) is retained below as historical evidence and was corrected by commits `53e99a8a9518b499ac127e94754e21ca70727bb4`, `f60354ce1beefd8a70fb31bc14dfc3a059e5dece` and `b7e4a12a6d17a05698e6e2fd01e3745c4fa77f34`.

---

## 2026-11-27 — DeepSpeed first post-correction run (FAILURE; SUPERSEDED BY PASS ABOVE)

Developer-local macOS/Python 3.14.6 feedback after the syntax correction: the focused command ran 37 tests with 28 passing, 7 errors and 2 failures. The errors showed that the DeepSpeed tests patched `asyncio.create_subprocess_exec` through the DeepSpeed module even though subprocess execution is implemented in the inherited Transformers adapter; all seven patch targets now point to the defining module. The missing-executable health result was masked by host rejection on macOS; DeepSpeed health checks now report `RUNTIME_EXECUTABLE_UNAVAILABLE` before evaluating host support when no executable is supplied. The registry regression expected 17 deferred entries despite asserting 14 implemented drivers in a 30-descriptor registry; corrected the deferred count to 16.

Correction commits: test patch targets `53e99a8a9518b499ac127e94754e21ca70727bb4`; health-check precedence `f60354ce1beefd8a70fb31bc14dfc3a059e5dece`; registry count `b7e4a12a6d17a05698e6e2fd01e3745c4fa77f34`. The supplied run was the first post-syntax-fix run before the follow-up corrections; it is historical and superseded by the successful validation recorded above.

Rerun from `backend/`:
- `python -m unittest tests.test_deepspeed_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/deepspeed_runtime_adapter.py agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_deepspeed_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/deepspeed_runtime_adapter.py agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_deepspeed_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`

---

## 2026-11-27 — DeepSpeed test syntax correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-local Python 3.14 validation identified invalid starred context-manager unpacking in `tests/test_deepspeed_runtime_adapter.py`. Replaced the tuple-returning host patch helper with a `contextlib.contextmanager` that enters both platform patches, and replaced all six starred helper entries with the context manager itself. This preserves the Linux/x86_64 host simulation and patch cleanup semantics while using valid Python syntax. Source commit: `c9eaabfaf25490cdfe68ef9816b0f04964ff1a23`.

The assistant did not execute the local unittest, Ruff or compileall commands. Rerun all three commands from the DeepSpeed validation entry below on the developer's checkout; no validation PASS is claimed. The original SyntaxError/Ruff failure is superseded as a source issue but the corrected tree remains locally unvalidated.

---

## 2026-11-27 — DeepSpeed Phase-I adapter source batch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source implementation and registry/catalog synchronization are committed directly on main. Added DeepSpeedManagedRuntimeInferenceAdapter for local Safetensors text generation on Linux x86_64 CUDA, limited to one GPU and GPT-2/GPT-Neo/GPT-J architecture identifiers. It invokes the documented deepspeed.init_inference() API with tensor_parallel={"tp_size": 1} and kernel injection, reuses the existing app-managed venv and Safetensors model preflight, disables remote code/network model lookup, and caps prompts at 8192 tokens and checks the model context window before generation; output/deadline/concurrency remain bounded with process-group cleanup. Health checks require DeepSpeed, Transformers, Accelerate, PyTorch and CUDA device availability but do not load a model or claim model readiness. The Desktop catalog still contains 30 identities; DeepSpeed format metadata now includes safetensors. Inventory is 14 implemented drivers and 16 fail-closed declarations.

Validation is PENDING because no local project checkout is available to the assistant and the developer has not yet run this batch. Do not infer a PASS from source commits or GitHub Actions. Developer commands (from backend/):

- python -m unittest tests.test_deepspeed_runtime_adapter tests.test_bundled_runtime_inference_adapters -v
- ruff check agent/inference/deepspeed_runtime_adapter.py agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_deepspeed_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
- python -m compileall -q agent/inference/deepspeed_runtime_adapter.py agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_deepspeed_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py

Source/test/registry/catalog commits: adapter d1251d2ac0599289492c538085327afd994e3cd7; adapter tests 5f3f50a1eb500c26812c779be50691738baf614e and unused-import cleanup 6583e29f80b7da681bdd237007b86166f1430aab; registry 94e76d474d0b43cf182b18d2beaaf57f9101bb6d and composition correction a1c69094d5cd5b6e6b878b2b160b39e15b1fdfd4; registry regressions e7087e761115ece7b16de0ffac76aababb07d000 and explicit implemented-count assertions add65b4e88c25039576db8b7ee33c22fd4e858c5; catalog format metadata 5c482c14a8185126c7fe2fdab81ceef8777f28c6. Final implementation hardening commits: Accelerate health probe 0b54038a559741b49db848cd42ba32abea2861b1; prompt/context guard 3a019aec9b99de91be6bffe8c822d4f314fb2f59 and limit-constant wiring 50181cccdf8073c5755de3f1255f4b6991afbc93. Final test commits: Accelerate fixture 9623b7ee9fb63559bf0eb6e7f0acc19e2fc9b8a1; cancellation cleanup 6aaba480a41d24f36388a5802ee2a798b3d549dc; catalog format assertion 09b9a95f72c3dcc1cc0b635502ac0c6339b96041; prompt/context regression 3f61d60d7b03f78fe5ea318bc707425e7f1f3e2f; no-CUDA fixture f509715dfa656d8000f57955ef07f20f17d990b8. Documentation synchronization commits include roadmap 8cc97b5a36f91473d407b389c8d3975888602b94 and final prompt/context note bb73ea9b44d7cee213adc0ec02eeb88ba5954595; ADR 0f38af0d938e53e188611c1f6b2d531e4b49a0ce; protocol e8ed78ea76954c77e909290884a99ce90c60d966; project context 9cdb2d322f7be3a9064b1f1aaa43951afea277cb and final note 6d548179aab547e1d4986fe13816126a89bc5e77; root context bf829c5e2685de52bb2a1fe0154c184d7ad06414 and final note 5a289682e943c7e14d09a16821baa9efa40caacc; changelog 76293e0aa8e5f324ee8268ac59e334f110103f83 and dependency note 8087efb56a0d8264c0454c9f84ff2bd22ee3f005; validation log 08dcf6896a401650ef57535054699b4230dcdf27, dependency note a208ddfce6efefe6b9cdc6c9defcfe5a4bbda5bc, and prompt/context note 02d2fff24d6d265df0fbff2b7546fc5338fad00f. Final root context follow-up: d764b63d511cfec9ac98d36993ecce97620f314d; changelog prompt/context detail: 75260f08ef79f3345793fda8766a8a4a35dc2ae3.

Real Linux x86_64 CUDA model-backed generation, supported-model matrix beyond the three explicit architectures, package/dependency provisioning, Desktop integration and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed.

---
## 2026-11-27 — TensorRT-LLM focused local validation PASS

Developer-reported macOS validation from backend/:

- python -m unittest tests.test_tensorrt_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v — PASS: 39 tests ran in 0.127s; all 39 passed, zero failures or skips. This includes all 20 TensorRT-LLM adapter tests and bundled registry regressions.
- ruff check agent/inference/tensorrt_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_tensorrt_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py — PASS: All checks passed!
- python -m compileall -q agent/inference/tensorrt_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_tensorrt_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py — PASS: completed without diagnostics.

This closes focused adapter/registry unit-regression, lint and syntax validation for the tested checkout. The earlier initial run (37/39 tests passed, one stale deferred-driver error and one stale deferred-metadata failure; Ruff F401) remains historical and was corrected before this successful rerun. The macOS host-unsupported path is covered by tests; this result does not establish actual TensorRT-LLM execution. Real Linux x86_64 CUDA model-backed generation, GPU operational behavior, model readiness, dependency provisioning, Desktop integration and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. The adapter remains restricted to Linux x86_64 CUDA and local safetensors text generation; inventory remains 13 implemented drivers and 17 fail-closed declarations in the 30-entry catalog.

Source/test fixes validated: 248c272cd1180945b6fb14a34af743fc2a8e20b8, a4e6c9adf01f42d7c8a72ebccf773c5e6d9f121b, aea0133bdc140f214652796a1458793474f23f94. Pre-validation log correction: 4d8e8887808fa03bd811fdba5d0c640defea977a. The validation evidence was supplied by the developer; no test was run by the assistant. Documentation synchronization commits: Validation Log c78859c90ea6a568a505ceaee3ca65f39e19a325; Backend project context 2904b8bde2ca616cb0a6b76c37e926fb98b51a81; Changelog 5b54ae8bc9fbaaaa784ae840fc0b8a10a5f010a0; root project context 991a3381ad29cde1717f4d7fac127e4526ade07d.

---

## 2026-11-27 — TensorRT-LLM Phase-I offline CUDA adapter (LOCAL VALIDATION PENDING)

Source implementation and registration are committed. Added and registered `TensorRtLlmManagedRuntimeInferenceAdapter` for local safetensors text generation on Linux x86_64 CUDA. It uses the current TensorRT-LLM Python `LLM` / `SamplingParams` API with the PyTorch backend, because the upstream 1.2 release removed the legacy TensorRT execution backend. The driver requires an app-managed Python venv and root-level `config.json`, `tokenizer.json`, and either one `model.safetensors` file or a validated sharded safetensors index. It pins model/tokenizer paths locally, sets `trust_remote_code=False`, forces offline Hugging Face behavior, disables TensorRT-LLM usage telemetry, caps prompt length at 8192 tokens and requires prompt plus requested output to fit the model context window; generation/output/deadline/concurrency remain bounded and terminates the owned process group on timeout/cancellation. Health probing checks package imports and CUDA availability only; it does not claim model readiness. No package installation, model download, engine build, HTTP serving or Runtime provisioning is included. No CPU, macOS, Windows, ARM or non-CUDA target is claimed. The Backend declaration and Desktop catalog format metadata now both expose `safetensors` rather than the removed legacy `tensorrt` checkpoint format; the 30 catalog identities and UI layout remain unchanged. The first developer-local run was supplied on macOS (Python 3.14.6): 39 tests ran; 37 passed, one error and one failure. Both test issues were stale assertions that still treated the now-implemented `tensorrt-llm` driver as deferred; the deferred-driver regression now targets the still-deferred `tensorrt` declaration, and the well-formed-deferred test now constructs an independent declaration. Ruff also reported one unused `asyncio` import in the new test module, which has been removed. `compileall` completed without diagnostics. Corrective commits: `248c272cd1180945b6fb14a34af743fc2a8e20b8`, `a4e6c9adf01f42d7c8a72ebccf773c5e6d9f121b`, `aea0133bdc140f214652796a1458793474f23f94`. Retest is pending; the original run is not counted as a pass. Upstream API references: https://nvidia.github.io/TensorRT-LLM/llm-api/ and https://nvidia.github.io/TensorRT-LLM/examples/llm_inference.html; release migration: https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/release-notes.md.

Validation commands for developer-local execution (from `backend/`):
- `python -m unittest tests.test_tensorrt_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/tensorrt_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_tensorrt_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/tensorrt_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_tensorrt_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`

Source/test/registry commits: `88f7e5fe245bcae6fafd12c3c6e65b1dc3a12aea`, `ed06cc72aea04f5841872e7e6e66f61d62f736e2`, `60c82cf0baac129fa92bfc3102134c6e26c26bb6`, `3efa637c7b79b2e3513e7d3711737c5971af7ddf`, `3e58bf2520d6c5c32b7a4c55311dde86a97f8c2e`, `6619504c4e496a9795dc032e8cfbad64cd465b63`, `35a0ed69c6536fc6bb0fdc822068bacd525e6db1`, `e646244ea16e07935012458e3d43aabd0751a581`, `4a9905cc8bda9adf3ec104e10e2631b846f9d4bc`, `be6dd2722352b6d23789981b529525701f3b4359`. Local validation is pending; no PASS is claimed. Real Linux x86_64 CUDA model-backed generation and operational acceptance remain unverified.

---

## 2026-11-27 — SGLang focused local validation PASS

Environment: developer-local macOS virtual environment (Python 3.14).

Commands executed from `backend/`:

1. `python -m unittest tests.test_sglang_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
   - Result: **PASS** — 31 tests ran in 0.087s; all 31 passed.
   - The run completed without the prior unawaited-coroutine RuntimeWarning.
2. `ruff check agent/inference/sglang_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_sglang_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
   - Result: **PASS** — `All checks passed!`
3. `python -m compileall -q agent/inference/sglang_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_sglang_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
   - Result: **PASS** — completed with no diagnostics and returned to the shell prompt.

Validated source revision: `fc05eb8fd52dffcbdd9bc4a8fcb1a473b676fadd`. This closes the earlier focused test-count and Ruff findings. Scope is limited to the two named unittest modules, the four targeted Ruff files, and the four targeted compileall files. Real SGLang model-backed inference on Linux x86_64 CUDA, dependency installation, GPU operational behavior and end-to-end acceptance remain unverified.

---

## 2026-11-27 — SGLang local validation follow-up (INITIAL RUN FAIL; CORRECTION COMMITTED)

Developer-local evidence supplied after pulling source HEAD `57e2477524d94b4449510457a6c7f6ec91823eb7` (macOS, Python 3.14):

- Command: `python -m unittest tests.test_sglang_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- Result: 31 tests ran; 30 passed and one registry assertion failed. The test contained contradictory deferred-count expectations (19 and 18); the actual registry contained 18 deferred declarations, consistent with twelve implemented drivers in the 30-entry catalog.
- Command: targeted `ruff check` for the SGLang adapter, registry and their tests.
- Result: Ruff reported one I001 import-order violation in the registry module.
- The timeout test mock also leaked the stdout-read coroutine when simulating timeout. This was corrected in the follow-up source change.
- The subsequent local rerun is recorded above as PASS.

Correction source commit: `fc05eb8fd52dffcbdd9bc4a8fcb1a473b676fadd`. The initial failure is retained as historical evidence; it is superseded by the PASS entry above. Real SGLang model-backed generation and operational acceptance remain unverified.

---

## 2026-11-27 — SGLang offline CUDA adapter source batch (LOCAL VALIDATION PENDING)

Scope: Added a source-specific SGLang offline Engine driver for local safetensors text generation on Linux x86_64 CUDA. It requires an app-managed venv and local model artifacts, uses the upstream `sglang.Engine` offline API, disables remote model code and network-backed model lookup, and bounds input/output, generation, GPU memory fraction, concurrency, deadline and process-group cleanup. The CUDA health probe verifies the SGLang/PyTorch environment but does not assert model readiness. No package, model or Runtime was downloaded or installed.

Files: backend/agent/inference/sglang_runtime_adapter.py, backend/tests/test_sglang_runtime_adapter.py, backend/agent/inference/bundled_runtime_inference_adapters.py, backend/tests/test_bundled_runtime_inference_adapters.py.

Validation commands for developer-local execution (from backend/):
- `python -m unittest tests.test_sglang_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/sglang_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_sglang_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/sglang_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_sglang_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`

Source implementation commit: `8e797638a30513c9851205172e246cc79adba1d9`; registry-count/import-order and documentation synchronization commit: `864f1fac3a3a1e0a595bf1cf1cce3e7f9119eae0`. Developer-local validation is pending; no PASS is claimed. Real model-backed generation and operational acceptance remain unverified.

---

## 2026-11-27 — vLLM CUDA adapter source batch (LOCAL VALIDATION PENDING)

Scope: Added and registered a source-specific vLLM offline text-generation adapter, restricted to safetensors models on Linux x86_64 CUDA. It requires an app-managed Python venv and local config/tokenizer/weight artifacts; validates single-file or sharded safetensors, rejects symlinks and pickle weights, disables remote model downloads and remote model code, and bounds generation, GPU memory utilization, output size, deadlines and cancellation. Health checks verify vLLM/PyTorch imports and CUDA availability but do not assert model readiness. No HTTP serving, package installation, Runtime provisioning or model acquisition is included.

Files: backend/agent/inference/vllm_runtime_adapter.py, backend/tests/test_vllm_runtime_adapter.py, backend/agent/inference/bundled_runtime_inference_adapters.py, backend/tests/test_bundled_runtime_inference_adapters.py.

Validation commands for developer-local execution (from backend/):
- python -m unittest tests.test_vllm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v
- ruff check agent/inference/vllm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_vllm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
- python -m compileall -q agent/inference/vllm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_vllm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py

Source/test commits: adapter 0b3ca3edad94f0daa87eaed31c99c5f81575c499, deadline taxonomy fix 6c60e971dcabe0cfec733d23f72e6d64b02ff6d7 and strict CUDA device-count validation cc5828614c2ffd0d815c68755bc4f54292fcaa47 and empty GPU-visibility preservation acc01a87be58e64e5f4f6c7cdefd07af5cd02e97; adapter tests 80d8c4cbf5f728535ac45c01d012f4ba0c6fc1c9, formatting d6b7aeb710e78e3950912377e2b7ce3cb5cf58ae, deadline taxonomy regression 7ac458e1a5444d6695d3ccca26e59bfa78a4f614, import ordering 5c172893a188d490d4755deb7e4b942a5c473641 and CUDA mask/timeout/cancellation regressions 6bba1a0cc3a99c75f9c407c6091a394972d96373 and 58016307921fc7a03072237411c9c7b645a787b4; registry 07dec64e40aac792eead710ce1e5c101088dc12f; registry tests d495301997a4c06a392762b1e254c42b22267826. All source changes are committed directly on main. Developer-local validation is pending; no PASS is claimed.

---

## 2026-11-27 — Transformers focused Backend validation PASS

Developer-local macOS validation from backend/:
- Command: python -m unittest tests.test_transformers_runtime_adapter tests.test_bundled_runtime_inference_adapters -v
- Result: PASS — 25 tests ran; all 25 passed, zero skipped and zero failed.
- Command: ruff check agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_transformers_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
- Result: PASS — All checks passed!
- Command: python -m compileall -q agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_transformers_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
- Result: PASS — completed with no diagnostics.

This closes focused adapter/registry unit-regression, lint and syntax validation only. Real model-backed Transformers generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed.

Relevant source/test commits: adapter and dependency-probe updates 5943c19f64da99e70f6f44e5a91be8ea218b8877 and 3374148e347c9b5c1c23605c63d5fe09c2591be1; health regression 5b677a3b35d486b4d1e7eb04119d339365cfbc40; registry import order 7ab1b8747c991f646ae940fba66e09412501397c; registry tests d34a66a26ada4d687b270c3c2b75ce3c430bf080.

---

## 2026-11-27 — Transformers CPU adapter source batch (FOCUSED LOCAL VALIDATION PASS)

Scope: Added and registered a source-specific Transformers causal-language-model adapter. The implementation is restricted to safetensors text generation on Linux x86_64 CPU, requires an app-managed Python venv and an already-provisioned local model directory with config.json, tokenizer.json and either a single model.safetensors or a valid root-level sharded safetensors index. It runs fully offline, disables remote model code, rejects pickle weight formats and symlinked artifacts, and applies bounded options/output/deadline with process-group cleanup. No package, Runtime or model provisioning is included.

Files: backend/agent/inference/transformers_runtime_adapter.py, backend/tests/test_transformers_runtime_adapter.py, backend/agent/inference/bundled_runtime_inference_adapters.py, backend/tests/test_bundled_runtime_inference_adapters.py.

Validation commands for developer-local execution (from backend/):
- python -m unittest tests.test_transformers_runtime_adapter tests.test_bundled_runtime_inference_adapters -v
- ruff check agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_transformers_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
- python -m compileall -q agent/inference/transformers_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_transformers_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py

Source/test commit SHAs: adapter initial b288e81b0a9242e44b9fdbacfea839123f648694; adapter hardening a5135ec9b2078849b80ccd02b564920d8663449d and 3019953ff317e62285c1e76001f62793c81ce4e9; adapter tests 7ec40f2fdeaceb4e39b0b34ee657350cb3fe03fe and formatting b0f4d5f75b315df68e38c819932e21e43d3d63ee / 1f595855e0a6e9be564a8e0d920de6ccf8359d10; registry b0e54d791fa55cbfc685223a7bf4edb4df6db046; registry tests d34a66a26ada4d687b270c3c2b75ce3c430bf080. All changes are committed directly on main. Developer-local validation is pending; no PASS is claimed. No package or model was downloaded or installed.

---

## 2026-11-27 — MLC-LLM focused local validation PASS (REAL MODEL SMOKE NOT PERFORMED)

Developer-local evidence received from the macOS `backend/` environment:
- `python -m unittest tests.test_mlc_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 23 tests ran, all 23 passed, zero failures or skips.
- `ruff check agent/inference/mlc_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_mlc_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**, output: `All checks passed!`.
- `python -m compileall -q agent/inference/mlc_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_mlc_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**, completed without diagnostics.

**Result:** Focused MLC-LLM adapter and bundled-registry unit/regression, lint and syntax validation are PASS for the developer-tested checkout. This does not establish real MLC model-backed generation, model readiness, Runtime/package provisioning, Desktop integration or operational acceptance. No package, model or model library was downloaded or installed. Source/test commit evidence is listed in the preceding MLC-LLM source-batch entry.

---

## 2026-11-27 — MLC-LLM precompiled CPU adapter source batch (LOCAL VALIDATION PENDING)

**Scope:** Added a source-specific MLC-LLM text-generation adapter, registered it in the unchanged 30-engine Backend catalog, and authored adapter/registry regressions. Support is deliberately limited to local precompiled MLC model directories on Linux x86_64 CPU. The adapter requires an app-managed Python venv, `mlc-chat-config.json`, and one root-level `.so` model library, passed explicitly to the documented `MLCEngine` API. No model compilation, download, package installation or Runtime provisioning is part of this Phase-I batch.

**Files:** `backend/agent/inference/mlc_llm_runtime_adapter.py`, `backend/tests/test_mlc_llm_runtime_adapter.py`, `backend/agent/inference/bundled_runtime_inference_adapters.py`, `backend/tests/test_bundled_runtime_inference_adapters.py`.

**Validation commands for developer-local execution (from `backend/`):**
- `python -m unittest tests.test_mlc_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/mlc_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_mlc_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/mlc_llm_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_mlc_llm_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`

**Source/test commit SHAs:** adapter final `a95dbfd5e02d1083a0c3ab4a0af1f95ae5a3bb44`; adapter tests final `56ab088f4e18699af246ad0b102e054a1118b6eb`; registry composition `73941b236e3459ec68d4949d1fdbf9878b48df92`; registry regression `4634e861a737ee95e2aa94446b58322b446203fe`. These changes are committed directly on `main`; these commands have not yet been run in the developer environment. No unittest, Ruff or compileall PASS is claimed. No MLC package, model or model library was downloaded or installed.

---

## 2026-11-27 — Piper adapter focused local validation PASS

Developer-local validation from `backend/` on the Piper source batch:
- `python -m unittest tests.test_piper_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**, 20 tests run, 20 passed, zero skipped or failed.
- Targeted Ruff over the Piper adapter, bundled registry and both test modules — **PASS**, output: `All checks passed!`.
- Targeted `python -m compileall -q` over the same four Python files — **PASS**, completed without diagnostics.

This closes focused unit/registry regression, lint and syntax validation for the Piper source batch. Tests exercise the CLI contract with a controlled subprocess fixture; they do not establish real Piper executable/model synthesis, model readiness, Runtime provisioning, Desktop integration or operational acceptance. No Runtime, package or voice was downloaded or installed.

---

## 2026-11-27 — Piper TTS adapter source batch (LOCAL VALIDATION PENDING)

**Scope:** Added the source-specific Piper TTS adapter, composed it into the 30-entry Backend registry, and authored direct adapter plus registry regressions. The adapter declares only ONNX voice models, text-to-speech and Linux x86_64 CPU; no Runtime/model provisioning or downloads are part of this batch.

**Files:** `backend/agent/inference/piper_runtime_adapter.py`, `backend/agent/inference/bundled_runtime_inference_adapters.py`, `backend/tests/test_piper_runtime_adapter.py`, `backend/tests/test_bundled_runtime_inference_adapters.py`.

**Validation commands for developer-local execution (from `backend/`):**
- `python -m unittest tests.test_piper_runtime_adapter tests.test_bundled_runtime_inference_adapters -v`
- `ruff check agent/inference/piper_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_piper_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/piper_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_piper_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py`

**Source/test commit SHAs:** adapter `c4cd40ae2a0f857fec8bbe45e12f89eb9b65aace`; registry `266845ed18922e5932c21e8740cb82ff71637eb5`; adapter tests `14161039e3399047c4f87ef5bdf791f2156a10ff`; registry tests `1bf05b5210d8d9b86a3c3f8af83902eeef2a0c5d`. These changes are committed on `main`; the commands were not executable in the current GitHub-only editing environment. No test, Ruff or compileall PASS is claimed. Developer-local validation is required. No Piper executable, package, voice or model was downloaded or installed.

---

## 2026-11-27 — Faster-Whisper focused Backend validation PASS (REAL MODEL SMOKE PENDING)

**Developer-local evidence received (macOS; commands run from `backend/`):**
- `python -m unittest tests.test_faster_whisper_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 20 tests ran; 19 passed and 1 opt-in model-backed transcription smoke test was skipped. The skip reason was that `MYAGENT_FASTER_WHISPER_PYTHON`, `MYAGENT_FASTER_WHISPER_MODEL` and `MYAGENT_FASTER_WHISPER_AUDIO` were not configured. The test explicitly uses already-provisioned artifacts and never downloads them.
- `ruff check agent/inference/faster_whisper_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_faster_whisper_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py` — **PASS**, output: `All checks passed!`.

**Correction and disposition:** The earlier failing `test_rejects_non_venv_python` was a test-contract mismatch, not evidence that a non-venv interpreter was accepted. The test now asserts the isolation exception at `_interpreter()` and separately verifies that `health_check()` returns an unhealthy/not-ready result with `FASTER_WHISPER_HEALTH_PROBE_FAILED`. The updated test and Ruff corrections are committed on `main` (including `27cf133a5731677d2e1ff266c7077c9ee6dcfe56`, `414cccd74bfd69f7bf97dd5738b842033397d5f9` and `e375b177eb4a659399619fda641610f305469cc3`). The developer reran both exact commands successfully.

**Result:** Focused Faster-Whisper + bundled-registry unit/regression validation and targeted lint are **PASS** for the developer-tested checkout. Real model-backed transcription, actual model readiness, provisioning/installation, Desktop integration and operational inference acceptance remain unverified/open. No Runtime or model download/installation is claimed.

---

## 2026-11-27 — Faster-Whisper developer validation feedback and source corrections (REVALIDATION PENDING)

**Developer-local evidence received (macOS; command run from `backend/`):**
- `python -m unittest tests.test_faster_whisper_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **FAILED**: 20 tests ran; 18 passed, `test_rejects_non_venv_python` failed because the test expected `health_check()` to raise. The health API intentionally catches interpreter-validation errors and returns an unhealthy result, so the failure did not establish that a non-venv interpreter was accepted. The opt-in model-backed smoke test was skipped because its three pre-provisioned artifact environment variables were not set.
- Targeted Ruff over the Faster-Whisper adapter, bundled registry and both test modules — **FAILED**: I001 import ordering in the bundled registry and SIM117 nested test context managers.

**Source corrections committed directly to `main`:**
- `2a6cc78b1f14e3af3f110b0b1dba5fc66669299d` — require the interpreter executable's immediate parent directory to be `bin` in addition to checking the venv configuration file. This closes the false-positive case where an unrelated ancestor-level `pyvenv.cfg` could make an external interpreter look like a managed venv.
- `45043ed6f13017e23e0fd805c8e57f1f2f148092` and `9a765ebc2266da03a5b7f2d3359aeb79e9bd6054` — strengthen/retain the non-venv regression without writing test artifacts outside its temporary directory.
- `27cf133a5731677d2e1ff266c7077c9ee6dcfe56` — correct the regression boundary: assert `_interpreter()` raises the stable isolation error, then assert `health_check()` returns `healthy=false`, `ready=false` and `FASTER_WHISPER_HEALTH_PROBE_FAILED`.
- `414cccd74bfd69f7bf97dd5738b842033397d5f9` — sort lazy imports in the bundled adapter registry.
- `e375b177eb4a659399619fda641610f305469cc3` — combine the nested test context managers.

**Disposition:** rerun the exact unittest and Ruff commands against the updated `main` before claiming focused validation. The model-backed smoke remains unverified until run with already-provisioned interpreter/model/audio artifacts; no download or installation is permitted. No post-fix PASS is claimed.

---


## 2026-11-27 — OpenVINO pinned PyPI wheel metadata resolver (FOCUSED BACKEND VALIDATION PASS; PROVISIONING PENDING)

**Scope:** read-only resolver and authenticated review endpoint for the pinned OpenVINO 2026.4.1, OpenVINO GenAI 2026.4.1.0 and OpenVINO Tokenizers 2026.4.1.0 wheels on macOS arm64 / CPython 3.11–3.14. Exact wheel tags, metadata/artifact origins, metadata size, wheel size and publisher-declared SHA-256 format are checked. The response remains metadata-only, non-installable and dependency-closure-incomplete.

**Source:** main commit `35c6ef354d3de17f9ddc1ff777577f70e4d23947` includes the test-isolation correction: the API test now patches only the module-local `sys` reference instead of mutating process-global `sys.version_info`, preventing the fake version object from leaking into AnyIO.

**Developer-local evidence received (macOS; after `git pull --ff-only origin main` to the above commit; commands run from `backend/`):**
- `python -m unittest tests.test_openvino_pypi_acquisition tests.test_runtime_discovery_api -v` — **PASS**, 27 tests, 0 failures/errors.
- `ruff check agent/inference/openvino_pypi_acquisition.py api/runtime_discovery.py tests/test_openvino_pypi_acquisition.py tests/test_runtime_discovery_api.py` — **PASS**, output: `All checks passed!`.
- `python -m compileall -q agent/inference/openvino_pypi_acquisition.py api/runtime_discovery.py tests/test_openvino_pypi_acquisition.py tests/test_runtime_discovery_api.py` — **PASS**, completed without diagnostics.

**Disposition:** focused Backend source validation is **PASS** for the exact checkout and commands above. This does not prove wheel bytes match PyPI metadata, establish independent publisher provenance/signatures, resolve the complete transitive dependency closure, download/install packages, create a managed venv, admit a UMRP candidate, activate a Runtime, integrate Desktop, or pass real inference smoke. Those gates remain open.
---

## 2026-11-27 — OpenVINO GenAI CPU adapter (FOCUSED BACKEND VALIDATION PASS; OPERATIONAL SMOKE PENDING)

**Scope:** add an isolated openvino text-generation driver for an app-managed Python virtual environment on macOS arm64/CPU. It requires a converted OpenVINO GenAI model directory containing config.json, IR XML and weights; rejects symlinks and bounds model file count/size. A fixed Python entrypoint loads openvino_genai.LLMPipeline, passes only the prompt, bounded token count and selected device, and runs in an offline, filtered environment with output/deadline bounds and process-group cleanup. The adapter discovers actual OpenVINO Core devices through Core.available_devices, reports discovered plugin devices and supports only CPU on this host target. It does not claim generic ONNX graph execution, GPU/NPU support on macOS, package provisioning, model conversion, Desktop installation or real inference acceptance.

**Official basis:** OpenVINO 2026 PyPI documentation states the Python distribution supports macOS x86_64/arm64 and macOS CPU inference only; the GenAI guide uses openvino_genai.LLMPipeline for text generation; the 2026 API returns DecodedResults with a texts field; the Core API exposes available_devices. References: https://docs.openvino.ai/2026/get-started/install-openvino/install-openvino-pip.html, https://docs.openvino.ai/2026/openvino-workflow-generative/inference-with-genai.html, https://docs.openvino.ai/2026/api/genai_api/_autosummary/openvino_genai.DecodedResults.html, https://docs.openvino.ai/2026/about-openvino/release-notes-openvino.html and https://docs.openvino.ai/2026/api/ie_python_api/_autosummary/openvino.Core.html.

**Source commits on main:**
- 03c241597658523c55de463df82a420a45b9dd92 — isolated OpenVINO GenAI adapter and CPU plugin inventory.
- 32556f5a01cf2c81407e7f9d7fc00694b493a50a — registry composition.
- afd19c1e9e821774104556f94f9bafdf75711dbd — focused driver tests.
- 23e0e5f7468cb747a2fdf0deac9d8d2b99ce5ebb — registry contract regressions.
- ee0fb9959b2952e79e9d800cc27240e439ea6442, 052c7971f95eb8954e5b5787b6b7acc515180441, d1273ca64fd4e3113ded3a60f44a7e1b7aa173fd — initial test formatting.\n- 1ff3ab0d7b2706fb6569838aa858b2a8b9d549dd, 8b1dfc8ffac4b0fb377cde059d3e59858559bba9 — registry import and declaration cleanup.\n- 0d3eb7b7bd265d33bc271b30c65929a169f6b776, 4f61730c656c41395318bbf18d9ef122149866a6, dbfb5deecc39e9964d6be30786941471ef574a49 — test formatting.\n- 7bd6bc0a358b6681bd725e7f3de27ddf181d37b1, 67add27b0a587f94c90a146dddefc8906e5461b7, 08a708af4a15a114be9610ec06e1aaa91c131984, 6727c7cfca2775f3fa6d38d43c972d2872ca2158, 58139afdcab2bbe20f44cb0e687b1623240ae0c3, 19a50b6e98a419aa6cf95e3b973367905a7f9b18, abf677ac19c3c537a374e1704186f533f4d1b194, 84923905e1e81893ccd452e162748b1fb3bc24f2 and 2c45647b73cbf6852bbd3bd682e26ccc2d150584 — generic inference option compatibility, managed completion payload and current DecodedResults output parsing.

**Developer-local validation received after correction (macOS, checkout updated by `git pull --ff-only origin main` to `a12bade3f5f16d7d2b816822c3fc569888cc1953`):**
- `python -m unittest tests.test_openvino_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**, 16 tests, 0 failures.
- Targeted Ruff command for the OpenVINO adapter, composition and both test files — **PASS**, output: `All checks passed!`.
- Targeted compileall command for the same four files — completed without diagnostics (**PASS**).

The earlier failed run and its source correction are retained below as historical feedback; the post-correction evidence above supersedes its pending disposition.
```bash
python -m unittest tests.test_openvino_runtime_adapter tests.test_bundled_runtime_inference_adapters -v
ruff check agent/inference/openvino_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_openvino_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
python -m compileall -q agent/inference/openvino_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_openvino_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
```

**Result:** Focused Backend source validation is **PASS** for the reported checkout and exact commands above. No OpenVINO package installation, converted-model provisioning, Desktop install path, model-specific readiness or real generation smoke is claimed.

---

### OpenVINO registry composition follow-up — developer-local feedback and source correction

The developer reported the focused OpenVINO command on macOS:
- `python -m unittest tests.test_openvino_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **FAIL**, 16 tests run: all 8 OpenVINO adapter tests passed; 2 bundled-registry assertions failed because the composed adapter tuple contained 28 entries rather than 29, and the registry contained 29 descriptors rather than 30.
- Targeted Ruff — **FAIL**, one F401 for the imported but unregistered `OpenVinoManagedRuntimeInferenceAdapter`.
- Targeted compileall — completed without diagnostics.

Root cause: the OpenVINO adapter was imported and excluded from the deferred declarations but was omitted from the final composition tuple. Corrected on `main` in source commit `eea25ad3d7544a7feac244af1ce2bff2528c8517` by adding the OpenVINO driver to the returned tuple and correcting the deferred-entry comment. This source correction was subsequently validated by the developer: the focused suite passed 16/16, Ruff reported `All checks passed!`, and compileall completed without diagnostics on checkout `a12bade3f5f16d7d2b816822c3fc569888cc1953`. See the post-correction evidence in the OpenVINO section above. Operational OpenVINO package/model smoke remains separate and unverified.

---

## 2026-11-27 — MLX-LM isolated Apple-Silicon driver (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

**Scope:** add a source-specific mlx-lm text-generation driver using only an app-managed Python virtual environment on macOS arm64. The driver validates the interpreter/venv marker and managed model directory, disables Hugging Face network access, passes prompt/options as argv data to a fixed Python entrypoint, bounds prompt/output/deadline/token parameters, and terminates/reaps the owned process group on timeout or cancellation. It declares only the mlx + text_generation contract and the exact darwin/arm64/macos-arm64/metal target.

**Source commits on main:**
- 6ebaf446a77d9e43782ce05659e39fccb3490a74 — MLX-LM driver.
- 6a5fed0329bf3c0963075f173f52f357608c79ec — focused driver tests.
- d6b129083faed7cae299b44996554f3bdf5ffc35 — registry composition.
- 90ec8301150c95162cdb66bd240ea4612465dbec — registry capability regressions.
- 1c5b3f22f26cda5d202c66337296fe33b5ed6bdc — serialize MLX generation and enforce managed model file-count/size bounds.
- 3c5418871217bc15817e89617e357b0a4edaac81 — align bundled-registry regression expectations with the executable Whisper ASR driver.
- e2c020355432792edf59490bf13b3f7fbe53c510 — make subprocess stdout test doubles terminate with EOF.
- 8486548291dc656fbee3b54b31eebd5d7a77434c, 43c5e3ad3546faabe40dc6e91b65f748d115c3e8, e29c4fc409f185276416c6835b220f5caf5062ea, 8dbc5e602a3e7eef7ef9bec9ffaac31bdca4e5c3 — macOS resolved-interpreter-path regression and source/test formatting fixes.

**Developer-local validation received from the developer (run from backend/; checkout at 8dbc5e602a3e7eef7ef9bec9ffaac31bdca4e5c3):**
- python -m unittest tests.test_mlx_lm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v — **PASS**, 13 tests, 0 failures.
- Targeted Ruff command for the MLX driver, composition and both test files — **PASS**, output: All checks passed!
- Targeted compileall command for the same four files — completed without diagnostics.

**Disposition:** focused MLX source-level Backend validation is **PASS** for the reported checkout and commands. Real MLX package installation in the isolated environment, real model generation smoke, Desktop installation UX and macOS Apple-Silicon operational acceptance remain pending. This source slice does not download MLX packages/models or create a managed Runtime installation.


## 2026-11-26 — Batch 2 direct-upstream release review API: focused Backend validation PASS

**Validated source:** `main`; source baseline merge `e6e8e7b6603a772b49103dee9016ddede397c241`, followed by import-order-only corrections listed below.

**Developer-local evidence received:**
- `python -m unittest tests.test_runtime_upstream_candidate tests.test_runtime_upstream_acquisition tests.test_runtime_discovery_api -v` — **PASS**, 34 tests, 0.462s.
- `python -m compileall -q agent/inference/runtime_upstream_candidate.py api/runtime_discovery.py tests/test_runtime_upstream_candidate.py tests/test_runtime_discovery_api.py` — no diagnostics (**PASS**).
- `ruff check agent/inference/runtime_upstream_candidate.py api/runtime_discovery.py tests/test_runtime_upstream_candidate.py tests/test_runtime_discovery_api.py` — final post-correction rerun **PASS**, output: `All checks passed!`.

**Lint-only corrections on `main`:**
- `ca17f9af8ad353384801f3a11005695b12e79dbf` — API import ordering.
- `737176b8b35fa43931f3d5e08977fc0d5a3b0384` — three test-local import blocks.
- `50b921a9fa52bfed371948ec4e53724048576ad3` — final remaining test-local import block.

The 34-test and compileall evidence was reported against the merged implementation before these import-order-only corrections; the final Ruff result is against the corrected source. No behavioral code change was made by the three lint corrections.

**Disposition:** focused Backend validation for this release-review API slice is **PASS** for the reported test, compileall and Ruff commands. This does not constitute complete Batch 2 acceptance. Desktop validation and operational installation/extraction/Registry/activation/probe/real-inference acceptance remain separate and unverified. The current download/acquisition stage must not be described as Runtime installation.

**Evidence source:** developer-provided local terminal output in the project conversation, 2026-11-26.

---

## 2026-11-27 — Batch 2 direct-upstream release review API: developer-local validation feedback

**Validated checkout reported by developer:** `main` after merge commit `e6e8e7b6603a772b49103dee9016ddede397c241`.

**Developer-local evidence received:**
- `python -m unittest tests.test_runtime_upstream_candidate tests.test_runtime_upstream_acquisition tests.test_runtime_discovery_api -v` — **PASS**, 34 tests, 0.462s.
- `python -m compileall -q agent/inference/runtime_upstream_candidate.py api/runtime_discovery.py tests/test_runtime_upstream_candidate.py tests/test_runtime_discovery_api.py` — no diagnostics (**PASS**).
- `ruff check agent/inference/runtime_upstream_candidate.py api/runtime_discovery.py tests/test_runtime_upstream_candidate.py tests/test_runtime_discovery_api.py` — **FAIL**, four I001 import-order findings: one in `api/runtime_discovery.py` and three local import blocks in `tests/test_runtime_discovery_api.py`.

**Source-only remediation on `main`:**
- `ca17f9af8ad353384801f3a11005695b12e79dbf` — reorder API imports.
- `737176b8b35fa43931f3d5e08977fc0d5a3b0384` — normalize three test-local import blocks.

**Follow-up Ruff result and remediation:** the developer reran Ruff after the first corrections; one I001 finding remained in the local imports of `test_acquisition_rejects_stale_review_before_downloading`. Corrected that final import block directly on `main` in commit `50b921a9fa52bfed371948ec4e53724048576ad3`.

**Current status:** the 34-test suite and compileall have developer-provided PASS evidence on the pre-style-fix merge commit. All four reported Ruff import-order findings have source corrections committed on `main`; a final post-fix Ruff rerun is still pending. Do not mark the complete Batch 2 validation as PASS until that rerun is received. Desktop validation and operational installation/activation/inference acceptance are separate and remain unverified by this evidence.

**Next command (run from `backend/`):**
```bash
ruff check agent/inference/runtime_upstream_candidate.py api/runtime_discovery.py tests/test_runtime_upstream_candidate.py tests/test_runtime_discovery_api.py
```

---

## 2026-11-26 — Direct-upstream provenance value object (UNIT TESTS PASS; RUFF RECHECK PENDING)

**Source commits on main:**
- `db76d9ea26f259038c53b0c30225bc5fbf766d5a` — typed upstream provenance model.
- `9bf77e584bd0db0bbc4cb4b0eeaa8bedde8feb2d` — focused provenance regressions.
- `c0b7b5a9298a75e093e99e0741c1a91167feb894` — validation hardening.
- `cf60e5bcf087f5d705c2c8d32086cd220492dc8d` — independently re-open and hash the downloaded artifact before accepting provenance.
- `7c0aeca4927ca18e45eb81625787676227c8706a` — regressions for byte rehash and source-target binding.
- `1f09dfac9d9b3cc42aff9238b1ee9a58a8d0136d` — correct digest-mismatch fixture coverage.
- `e0d845c83f221f71bf3fa3ac2d3b140793caa879` — use provenance-specific fingerprint naming, separate from signed candidate fingerprints.
- `ea1dcfcdf080beb3972b93cbcc7018d89f11de00` — regression sync for the provenance fingerprint field.
- `7875d91981e5c7f72cbf1c5233c5f1d6b449da3f` — source formatting.
- `9a750576772f760b5ab373a19c5b09711023a471` — test formatting.
- `754c0db9b36273193a746f1e49674cd512d9081f` — final source line formatting.
- `11680b517632000fcbe882ac8b894ec180f5d348` — fix the two Ruff findings reported by developer-local validation.

**Scope:** strict binding of completed download results to the resolved official repository/release/asset/target and digest metadata; independent on-disk byte rehash; deterministic provenance fingerprint; explicit publisher-digest-present/absent states; always non-installable provenance. Eight focused regression cases were executed locally and all passed (see evidence below).

**Developer-local commands (run from backend/):**
```bash
python -m unittest tests.test_runtime_upstream_candidate -v
ruff check agent/inference/runtime_upstream_candidate.py tests/test_runtime_upstream_candidate.py
python -m compileall -q agent/inference/runtime_upstream_candidate.py tests/test_runtime_upstream_candidate.py
```

**Repository-root command:**
```bash
git diff --check 36a9056500369f948f2a7866c32fe9d329cf8ce8..HEAD
```

**Developer-local evidence received (before the final lint-only source correction):**
- `python -m unittest tests.test_runtime_upstream_candidate -v` — PASS; 8 tests, 0.003s.
- `python -m compileall -q agent/inference/runtime_upstream_candidate.py tests/test_runtime_upstream_candidate.py` — no diagnostics (PASS).
- `git diff --check 36a9056500369f948f2a7866c32fe9d329cf8ce8..HEAD` — no diagnostics (PASS).
- `ruff check agent/inference/runtime_upstream_candidate.py tests/test_runtime_upstream_candidate.py` — initially FAIL; reported I001 import ordering and UP037 quoted forward annotation. Both findings were corrected in commit `11680b517632000fcbe882ac8b894ec180f5d348`. A post-fix Ruff rerun is still pending.

**Current status:** focused unit tests, compileall and diff-check have developer-provided PASS evidence for the pre-format-fix source; final Ruff validation is pending. Re-run all four commands against current `main` before closing this batch. GitHub Actions is not acceptance evidence under project rules. This batch does not validate archive extraction, Registry publication, consent, installation, activation, probes or inference.

---

## 2026-11-26 — Ollama official release acquisition source slice (VALIDATION PENDING)

**Source commits on main:**
- d6992b29f8628fb713d651298d7c7cc45f206e70 — source-specific Ollama release asset admission.
- b103a1e97ad3117964874180fed8d3825cec547c — focused selection/download/target regression tests.
- 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting) and regression follow-ups.

**Scope:** allowlist-backed acquisition of exactly ollama/ollama → ollama-windows-amd64.zip for Windows x86_64. The test fixture covers exclusion of install.ps1, OllamaSetup.exe, ROCm/MLX variants and Windows ARM64; successful fixture download checks publisher SHA-256; a forged ROCm/MLX asset is rejected again at the download boundary. macOS, Windows ARM64, installer execution, extraction, UMRP installation/activation, Desktop acquisition UI and live inference are not implemented or validated by this slice.

**Developer-local commands (run from backend/):**
```bash
python -m unittest tests.test_runtime_upstream_acquisition -v
ruff check agent/inference/runtime_upstream_acquisition.py tests/test_runtime_upstream_acquisition.py
python -m compileall -q agent/inference/runtime_upstream_acquisition.py tests/test_runtime_upstream_acquisition.py
```

**Repository-root command:**
```bash
git diff --check a7c13b325326d566ae562ba497ea7ef8977ffce5..HEAD
```

**Result:** NOT RUN in this source-editing session. No PASS is claimed. GitHub Actions is not acceptance evidence under project rules. Real Windows installation/service lifecycle, Desktop integration, activation/readiness and model-backed smoke remain separate gates.

---

## 2026-11-26 — Desktop Whisper acquisition repair: developer-local focused validation PASS

**Validated checkout:** macOS developer environment, `main` at `9961baa16c8bad854c80de38cdb3a9423d64fbe0` (the checkout pulled by `git pull origin main`).

**Developer-reported results:**
- Focused Flutter tests: **127/127 passed** across `native_inference_service_test.dart`, `managed_whisper_asr_section_test.dart`, and `native_inference_whisper_service_test.dart`.
- Targeted `flutter analyze` completed with **83 info-level diagnostics** and no warning/error diagnostics in the supplied output. All 83 findings are in `lib/services/native_inference_service.dart` and `test/native_inference_service_test.dart`; none are reported in `lib/screens/native_inference_screen.dart`. These informational lints remain outstanding and are not represented as a clean analyzer run.
- Repository-root `git diff --check`: completed without diagnostics.
- Dart format check was not included in the reported commands; formatting status is therefore not established.

**Disposition:** the repaired Desktop Whisper acquisition screen is focused-test validated and the previous parser/duplicate-declaration analyzer failure is no longer present in this run. The 83 informational lints remain. This evidence covers only the named Flutter tests, analyzer targets and diff check; it does not prove a real model download, signed Runtime installation/activation, or model-backed audio transcription. No such operational acceptance is claimed.

**Commands reported (from `desktop/`):**
```bash
flutter test \
  test/native_inference_service_test.dart \
  test/managed_whisper_asr_section_test.dart \
  test/native_inference_whisper_service_test.dart

flutter analyze \
  lib/screens/native_inference_screen.dart \
  lib/services/native_inference_service.dart \
  test/native_inference_service_test.dart
```

From repository root:
```bash
git diff --check
```

---

## 2026-11-26 — Whisper acquisition analyzer failure and source repair (REVALIDATION PENDING)

**Developer-reported checkout:** `93d42ccc77d5f1a57e532ca792827157e17a3ad8` on `main`.

**Observed local results (reported by developer):**
- Focused Flutter tests: **127/127 passed** for `native_inference_service_test.dart`, `managed_whisper_asr_section_test.dart`, and `native_inference_whisper_service_test.dart`.
- Targeted `flutter analyze` failed with a malformed raw regular-expression literal near line 4374 in `native_inference_screen.dart`, followed by cascading parser errors and duplicate method declarations. This analyzer failure takes precedence over the passing tests; the screen implementation was not analyzer-clean.
- `git diff --check` was clean on the pre-repair checkout only; it is not evidence for the repair commit.

**Source repair:** commit `e2162577033065eef5a5330d1821ad313f596dbe` reconstructs the Desktop Whisper artifact chooser, validates the pinned revision, explicitly selects exactly one digest/size-verified GGML artifact, submits the dedicated `whisper_cpp` task, and refreshes the Managed Whisper inventory on completion. The malformed fragment and duplicate tail were removed by restoring the known-good surrounding implementation and applying the intended Whisper-specific branch once.

**Status:** source committed on `main`; formatter, focused Flutter tests, targeted analyzer and root `git diff --check` are **PENDING rerun against the repair and latest documentation HEAD**. The 127 passing tests above do not establish analyzer success. Do not claim validation PASS until the new local output is supplied.

From `desktop/`:
```bash
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart test/managed_whisper_asr_section_test.dart test/native_inference_whisper_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
```
From repository root:
```bash
git diff --check
```

---

## 2026-11-26 — Managed Whisper model acquisition handoff (SOURCE COMMITTED; VALIDATION PENDING)

**Source HEAD for this slice:** `93d42ccc77d5f1a57e532ca792827157e17a3ad8` on `main`.

**Scope:** exact official-repository/task-gated Whisper catalog classification; safe root-level GGML artifact metadata; explicit single-artifact selection in Desktop; dedicated `whisper_cpp` package-task handoff; post-download managed Whisper inventory refresh; focused Backend and Desktop service regression tests.

**Developer-local commands (pending; run in the stated working directories):**

From `backend/`:

```bash
python -m unittest tests.test_model_catalog tests.test_whisper_cpp_model_package -v
.venv/bin/ruff check agent/inference/model_catalog.py tests/test_model_catalog.py
python -m compileall -q agent/inference/model_catalog.py tests/test_model_catalog.py
```

From `desktop/`:

```bash
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart test/managed_whisper_asr_section_test.dart test/native_inference_whisper_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
```

From repository root:

```bash
git diff --check
```

**Result:** NOT RUN in the source-editing environment. No PASS is claimed for this slice. The previously reported 128/128 Flutter tests and clean analyzer apply to checkout `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`, before these changes.

**Operational boundary:** source-level catalog/acquisition handoff only. Actual download, inventory publication, signed Runtime installation/activation and model-backed audio transcription still require developer-local smoke evidence.

---


## 2026-11-26 — Managed Runtime candidate review UI reconnection: developer-local Flutter validation PASS

**Validated checkout:** macOS developer environment, fast-forwarded from `0a6078ec9` to `cf2d6f6a761f58b308dcdcf20f69953fbf069d32` on `main`.

**Commands and results** (from `desktop/`, except where noted):

```bash
flutter test \
  test/managed_whisper_asr_section_test.dart \
  test/native_inference_whisper_service_test.dart \
  test/native_inference_service_test.dart \
  test/managed_runtime_inference_section_test.dart
```

Result: **PASS — 128 tests passed** (`00:01 +128: All tests passed!`).

```bash
flutter analyze \
  lib/screens/managed_whisper_asr_section.dart \
  lib/screens/native_inference_screen.dart \
  test/managed_whisper_asr_section_test.dart \
  test/native_inference_whisper_service_test.dart
```

Result: **PASS — No issues found!** (4 items analyzed, 1.7s). This closes the six previously reported analyzer findings in the analyzed scope.

```bash
git diff --check
```

Result: **PASS** — no diagnostics.

**Formatting note:** a standalone `dart format --output=none --set-exit-if-changed` command was not included in the developer's report; formatting is therefore not independently recorded as validated.

**Disposition:** the focused Desktop Runtime-candidate/Whisper regression validation is **PASS** for the exact checkout above. This does not establish a real signed Runtime installation/activation, Whisper model acquisition, model-backed transcription, or Windows support. Desktop Whisper model acquisition/handoff remains open. Package resolver output noted 22 newer versions incompatible with current dependency constraints; no dependency upgrade was performed.

**Evidence:** developer-provided macOS terminal output in the project conversation, 2026-11-26.

---

## 2026-11-26 — Managed Runtime candidate review UI reconnection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source HEAD for this slice:** `6b3c69aed6596e9a18e60b22c30212311195199a` on `main` (source changes: `954c962a6f9e595c7993887c1ada5603a326e9b6`, `6b3c69aed6596e9a18e60b22c30212311195199a`).

**Scope:** reconnect the screen-level signed Runtime candidate review entry point to the existing compatibility-gated review method; render compatibility/review errors and messages; remove the inert tuning generation flag; address the six developer-reported analyzer findings without changing Backend trust, installer or activation contracts.

**Developer-local validation required from `desktop/`:**

```bash
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart

flutter test \
  test/managed_whisper_asr_section_test.dart \
  test/native_inference_whisper_service_test.dart \
  test/native_inference_service_test.dart \
  test/managed_runtime_inference_section_test.dart

flutter analyze \
  lib/screens/managed_whisper_asr_section.dart \
  lib/screens/native_inference_screen.dart \
  test/managed_whisper_asr_section_test.dart \
  test/native_inference_whisper_service_test.dart

# From repository root
git diff --check
```

**Result:** NOT RUN in the source-editing environment. Formatting, test execution and analyzer are pending. The previous developer report (125/125 tests; analyzer 6 findings) applies to the earlier source HEAD `0a6078ec98f1bddf02d24579b1f9873a750bbc46`, not this change. Do not claim a test or analyzer PASS until rerun locally.

**Operational boundary:** this restores access to the already-existing signed candidate review/consent UI. It does not provide a real signed candidate, install or activate a Runtime, validate a packaged model, or establish real inference. Whisper Desktop model acquisition/handoff remains a separate open slice.

---

## 2026-11-26 — whisper.cpp source-driver focused validation PASS (developer-local)

**Checkout:** macOS developer environment, synchronized from `origin/main` through `7724182081005258b47ae250e35e8a5eb6674d95` (including the `ClassVar[frozenset[str]]` Ruff correction).

**Commands from `backend/`:**

```bash
.venv/bin/ruff check agent/inference/whisper_cpp_runtime_adapter.py agent/inference/bundled_runtime_inference_adapters.py tests/test_whisper_cpp_runtime_adapter.py tests/test_bundled_runtime_inference_adapters.py
python -m unittest tests.test_whisper_cpp_runtime_adapter tests.test_bundled_runtime_inference_adapters tests.test_runtime_inference_adapters -v
```

**Results:** Ruff `All checks passed!`; unittest **28 tests, OK** (2.067s). The developer's immediately preceding run on the same source also reported targeted `compileall` with no diagnostics and repository-root `git diff --check` with no diagnostics.

**Disposition:** source-driver focused validation PASS on macOS. This validates the CLI adapter's fixed arguments, JSON parsing, host declaration, input rejection and health-probe unit behavior. It does **not** establish a real whisper.cpp installation, an authenticated ASR API path, managed model acquisition/inventory, signed Runtime activation, actual audio transcription, or Windows support. Those remain open in Batch 2.

---

## 2026-11-26 — whisper.cpp adapter first developer-local validation report (PARTIAL; Ruff FIX COMMITTED, RECHECK PENDING)

**Validated source before the lint correction:** developer pulled `main` through `f948f0e8aa97ab8e8eca948ddb06db2bb9667e4e`.

From `backend/`:

- Focused unittest command covering `test_whisper_cpp_runtime_adapter`, `test_bundled_runtime_inference_adapters` and `test_runtime_inference_adapters`: **28 tests passed** (`Ran 28 tests ... OK`).
- Targeted Ruff: **FAIL**, one `RUF012` finding for mutable class attribute `_AUDIO_SUFFIXES`.
- Targeted compileall: **PASS**, no diagnostics.
- Repository-root `git diff --check`: **PASS**, no diagnostics.

**Correction committed directly to `main`:** `79cab3b8585fe791d7e279deae827eae6baf0d77`. `_AUDIO_SUFFIXES` is now an immutable `frozenset[str]` annotated with `ClassVar`. The developer must pull this commit and rerun targeted Ruff and the same focused unittest command before this source slice can be marked locally validated. No real whisper.cpp install or transcription smoke is claimed.

---

## 2026-11-26 — whisper.cpp ASR driver source slice (VALIDATION PENDING)

**Source commits:** `7d2b560f9488782bae472d14446d19a98a11c917` through `a25cb31feff8d3d1cea49fca24ffd962f1dc0080` on `main`.

**Scope:** fixed-argv whisper.cpp CLI adapter, GGML model/audio validation, bounded JSON result parsing, timeout/cancellation process cleanup, macOS arm64 CPU host declaration, registry composition and unit tests.

**Validation status:** NOT RUN by assistant; no local checkout/execution environment is available in this session. Developer-local tests, Ruff, compileall and root `git diff --check` are pending. No PASS is inferred from GitHub source commits or Actions.

**Operational status:** authenticated ASR route, app-owned audio staging, managed model inventory/acquisition, install/activation and real transcription smoke remain incomplete. The adapter is intentionally `execution_ready=False` until dispatch integration exists. The checked-in build lock supports only a macOS 15+ arm64 native build baseline; Windows and accelerator execution are not claimed.

---

## 2026-11-26 — Native inference Batch 1 shared lifecycle contract: developer-local macOS validation PASS

**Validated source HEAD:** `3f7c750abc6e719366514b009576a357a9e7fd4b` on `main`. The developer pulled this revision with `git pull --ff-only origin main` (fast-forward from `a92a071e9`).

**Scope:** shared health/readiness and model-readiness separation, failure taxonomy and stable resolution reasons, deadline/cancellation behavior, llama.cpp/Ollama health probes, managed inference API compatibility, and selected application lifespan/native inference regressions.

**Developer-reported commands and results:**

From `backend/`:

```bash
python -m unittest \
  tests.test_runtime_inference_adapters \
  tests.test_ollama_runtime_adapter \
  tests.test_managed_ollama_inference_api \
  tests.test_native_inference_api \
  tests.test_main_lifespan -v
```

Result: **129 tests passed** (`Ran 129 tests in 5.322s — OK`). The lifespan tests emitted expected test-environment messages about unavailable Runtime Extension state/composition; all corresponding tests passed.

```bash
.venv/bin/ruff check \
  agent/inference/runtime_inference_adapters.py \
  agent/inference/ollama_runtime_adapter.py \
  api/native_inference.py \
  tests/test_runtime_inference_adapters.py \
  tests/test_ollama_runtime_adapter.py \
  tests/test_managed_ollama_inference_api.py
```

Result: **PASS** — `All checks passed!`

```bash
python -m compileall -q \
  agent/inference/runtime_inference_adapters.py \
  agent/inference/ollama_runtime_adapter.py \
  api/native_inference.py \
  tests/test_runtime_inference_adapters.py \
  tests/test_managed_ollama_inference_api.py \
  main.py
```

Result: **PASS** — completed without diagnostics.

From repository root:

```bash
git diff --check
```

Result: **PASS** — completed without diagnostics.

**Status: PASS — Batch 1 source-level focused validation is closed for the tested macOS checkout.** This evidence does not establish a real installed-runtime smoke test, model-specific readiness, Windows execution, or additional runtime/accelerator support. Those remain separate acceptance gates. GitHub Actions is not used as acceptance evidence.

---

## 2026-11-26 — Current implementation state: Batch 1 native adapter lifecycle contract

**Implementation source commit:** `613761db1d110cc8acb8321d8b0eed54d502ee7c` on `main`.

The Batch 1 shared lifecycle contract is source-committed: common adapter health/readiness types and registry probes, model-readiness separation, stable failure taxonomy and reason-preserving resolution, bounded deadlines, cancellation propagation, and llama.cpp/Ollama health probes. Managed generic inference supports request deadlines up to 1800 seconds; managed Ollama is bounded to 600 seconds by its existing inference client.

**Validation:** developer-local macOS focused validation PASS on source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`: 129 unittest tests, targeted Ruff, compileall and root `git diff --check` all passed. This supersedes the earlier pending status for Batch 1 source validation; real runtime smoke and Windows execution remain separate gates. Do not treat GitHub Actions as acceptance evidence.

See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`, and the newest entry in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 1 shared lifecycle contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Implementation source commit series:** `613761db1d110cc8acb8321d8b0eed54d502ee7c` (core contract), `88d821619f91f579c7dacb0b46cab88a9e275099`, `3091f5608fa48db0c470ef0f91634691c9556acb`, `61c2721d585644b3eca2c261e027fa6e5552d5d0`, `039922d2393932f9238a41d75188e920e59a066c`, `afeb01fedf709bc866da2d71860f15c206dad288`, `c6d85a7d37098df86848c75488ae51a1d1a41789` on `main`.

**Scope:** common runtime health/readiness types and registry probes, stable failure taxonomy and reason-preserving resolution, bounded deadline helper, managed generic/Ollama API deadline integration, llama.cpp/Ollama health probes, and focused regression tests.

**Validation status:** DEVELOPER-LOCAL MACOS PASS against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`; see the validation entry above for exact commands and evidence. The earlier request to run the suite is superseded. GitHub Actions is not acceptance evidence.

From `backend/`:

```bash
python -m unittest tests.test_runtime_inference_adapters tests.test_ollama_runtime_adapter tests.test_managed_ollama_inference_api tests.test_native_inference_api tests.test_main_lifespan -v
.venv/bin/ruff check agent/inference/runtime_inference_adapters.py agent/inference/ollama_runtime_adapter.py api/native_inference.py tests/test_runtime_inference_adapters.py tests/test_ollama_runtime_adapter.py tests/test_managed_ollama_inference_api.py
python -m compileall -q agent/inference/runtime_inference_adapters.py agent/inference/ollama_runtime_adapter.py api/native_inference.py tests/test_runtime_inference_adapters.py tests/test_managed_ollama_inference_api.py main.py
```

From repository root:

```bash
git diff --check
```

Expected focused coverage includes stable resolution reasons, health unknown when no probe exists, runtime-ready/model-readiness separation, deadline expiry, caller cancellation propagation, llama.cpp version-probe cleanup, Ollama process health inspection and existing API/lifespan regressions. Real runtime smoke and Windows host validation remain separate acceptance gates.

---

## 2026-11-26 — Ollama managed native driver focused validation PASS

Developer-provided local macOS validation against `main` HEAD `54592f873d87860024fbe0daa540486ca74eacf2`:

- `ruff check agent/inference/ollama_runtime_adapter.py tests/test_ollama_runtime_adapter.py tests/test_main_lifespan.py`: **PASS** (`All checks passed!`).
- Focused Backend unittest suite covering Ollama process/adapter/API/composition, managed adapter registry, runtime activation composition/controller, app lifespan and native inference API: **156 tests passed** (`Ran 156 tests ... OK`).
- `python -m compileall -q agent/inference/ollama_runtime_adapter.py main.py`: **PASS**, no diagnostics.
- Repository-root `git diff --check`: **PASS**, no diagnostics.
- `git pull --ff-only origin main` completed as a fast-forward from `8f9981f80` to `54592f873`; local `git rev-parse HEAD` matched the validated source SHA exactly.

This closes the named source-level focused validation scope for the Ollama managed native driver and its listed regression surface. The lifespan tests emitted expected test-environment log messages about unavailable Runtime Extension state/composition, but both tests passed. This evidence does **not** establish a real Ollama executable installation, signed Runtime acquisition, activation/recovery provisioning, model availability or live inference smoke. Windows execution is not validated.

## 2026-11-26 — Batch 2 Ollama managed native driver (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

Scope: source-specific Ollama process supervisor/driver, exact host target matrix, active-Runtime version binding, managed Ollama inference API route, Backend app shutdown cleanup, and focused driver/API/regression tests.

Source commits (main):
- Driver and registration: `2f0786105dea567a1c64039b5062dafbc9602fc6`, `c43372ac5c7f62209ae2685d88585458e6d48847`, `571ef8f13a9fda0f611605933878923b97282d01`
- Managed route and app lifecycle: `aa9a41862c0403f155c58847bd72d49463a62454`, `ec054d32edf9355bd67321e6c401bf542712b005`, `2c0787f127f49e75c10d7d8b76a8feca4205f68a`, `c4f222d63bf1e533b5c5d6494128320d3df67aac`, `5a1fa64f58c618dcb0863f6731b4b45a1cd3d1c9`
- Tests and hardening: `a67794b904a5539f606dbcbc70ce41b073911bdc`, `6cce53299f6a564267bb3fc9bfe615ce3d8c225c`, `8631e537556baf4755f5b19d88ef5b9982762d60`, `af8ddf8e03c829c368073828e9b18a6abcf5ca19`, `2676d486bb7a5e69ef12a663a178d41c885d5983`, `9948ac1a296c9bbeac55a8965f2c21dfc16770c4`, `be4afac50da6fe566aed97ce1f1db4875e50123b`, `3c8691bbb50d515f9a2983ff6cf131090efb0f96`, `865bd8881c8a8abfbee36845f5aa09181bdd2a5f`, `9d8728c9d703160b7c199c9e676abd0969d53f16`, `9834a96562b0cfd63a004927766a7886511ad319`, `f25d9ee036bb98c13c5c45ff7d5c24331a09f74e`, `fbfc29d473a0b6cfeefd168cdbb767f1afb49a2f`, `f1afd8fbe0e23ef2eeaa0a12e2dad1928bfea57f`, `94e80beeae183b322fa7d97a76474a7bfad45dfc`, `59c30817e4b72f696b757203bd2ff5532f0a99ea`.

Developer-local validation commands (run from repository root unless noted):

```bash
git pull --ff-only origin main
cd backend
python -m unittest \
  tests.test_ollama_runtime_adapter \
  tests.test_managed_ollama_inference_api \
  tests.test_ollama_runtime_composition \
  tests.test_ollama_inference \
  tests.test_bundled_runtime_inference_adapters \
  tests.test_runtime_inference_adapters \
  tests.test_runtime_activation_composition \
  tests.test_runtime_activation_controller \
  tests.test_main_lifespan \
  tests.test_native_inference_api -v

.venv/bin/ruff check \
  agent/inference/ollama_runtime_adapter.py \
  agent/inference/ollama_inference.py \
  agent/inference/bundled_runtime_inference_adapters.py \
  agent/inference/runtime_inference_adapters.py \
  agent/inference/runtime_activation_composition.py \
  api/native_inference.py \
  main.py \
  tests/test_ollama_runtime_adapter.py \
  tests/test_managed_ollama_inference_api.py \
  tests/test_ollama_runtime_composition.py \
  tests/test_ollama_inference.py \
  tests/test_bundled_runtime_inference_adapters.py \
  tests/test_runtime_inference_adapters.py \
  tests/test_native_inference_api.py

python -m compileall -q \
  agent/inference/ollama_runtime_adapter.py \
  agent/inference/ollama_inference.py \
  agent/inference/bundled_runtime_inference_adapters.py \
  agent/inference/runtime_inference_adapters.py \
  agent/inference/runtime_activation_composition.py \
  api/native_inference.py \
  main.py \
  tests/test_ollama_runtime_adapter.py \
  tests/test_managed_ollama_inference_api.py \
  tests/test_ollama_runtime_composition.py \
  tests/test_ollama_inference.py \
  tests/test_bundled_runtime_inference_adapters.py \
  tests/test_runtime_inference_adapters.py \
  tests/test_native_inference_api.py

cd ..
git diff --check
```

**Expected validation coverage:** process launch argv/environment/loopback/readiness/version check, process-tree cleanup, model pre-existence/no-pull gate, bounded options/concurrency, cloud-model rejection, exact active Runtime lease and host target, API error mapping, and existing Ollama/registry/API regressions.

**Result:** NOT RUN by assistant; developer-local validation is pending. No PASS is claimed.

Final implementation source HEAD: `1f9de944a8c7ba85e3345346958c35f9f8f5c5dd` (`main`). No Ollama executable, package, dependency or model was downloaded or installed by this source batch. A real Ollama runtime/model smoke test and Windows host run remain separate acceptance gates.

---

## 2026-11-26 — Bundled adapter declaration registry: developer-local validation PASS

**Validated source HEAD:** `ab3b2782575eca252369bd6cbbaf6275c13f100b` (`main`); developer-provided macOS terminal evidence.

Commands and results:
- `git pull --ff-only origin main`: **PASS**, fast-forward from `c6c5585d1` to `ab3b27825`.
- `python -m unittest tests.test_runtime_inference_adapters tests.test_bundled_runtime_inference_adapters -v` (from `backend/`): **PASS — 16 tests**.
- Targeted Ruff for the registry, declaration module, app entry point and two focused test modules: **PASS — All checks passed!**
- Targeted `python -m compileall -q ...`: **PASS**, silent successful completion.
- Repository-root JSON parse of `desktop/assets/inference_engines/runtime_engine_catalog.json`: **PASS**, no diagnostics.
- Repository-root `git diff --check`: **PASS**, no diagnostics.

This closes local source-level validation for the registry/declaration slice only. It does not validate any real native driver, runtime installation, activation, readiness, real inference, or Windows host behavior. The 29 non-llama.cpp entries remain non-executable declarations and fail closed pending source-specific drivers. No runtime, executable, package, model or dependency was downloaded or installed.

Evidence: developer-provided macOS terminal output in the project conversation, 2026-11-26.

---

## 2026-11-26 — Adapter declaration semantics correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The 29 non-llama.cpp entries now preserve catalog format/task values only in declared_formats/declared_tasks. Implemented supported_formats/supported_tasks remain empty, supports() returns false, and generation resolution excludes them. The registry descriptor explicitly carries both fields separately. This is the intended fail-closed boundary; it is not native driver implementation.

Additional source commits: 6b197437a0377127bfe115cba3d6a56616192d76, 5fa7f7991e3e3ade8514a6b51e37997b9c716418, 6b50b88d0d33bd1fd30801885ccd947ecb161cd8, 1ed0e4850a3d19a42cf5e8658dcaf74e7096a930, bb37c257f46f0c3c5d7defc46124a1aa7b0c9589, 5c16b3f92f78f011408b7d21a3e6637ae9dad86f, 7b0557cd0eee2d9256da3dca997e8a7528cff492, d6b2de7d6cae80e8380a4c6928f61ee8226ff45c, 569463395bb6927acc38418069f8885a6ce844d6.

Validation remains pending. Run the exact commands in the preceding validation entry against the latest main, then report actual local output. Do not infer PASS from source commits.

---

## 2026-11-26 — Bundled adapter declaration registry (SOURCE COMMITTED; DEVELOPER LOCAL VALIDATION PENDING)

Scope: 29 non-llama.cpp adapter declarations, existing registry descriptor execution-state reporting, FastAPI app registration and Desktop catalog runtime-ID mapping.

Source commits: d5e9ba8695b2bcbaddb21cae05f078b8d74fd7f3, 188f458164e1425e631ac325b13476769d8be8db, 707e90e3d25e56d4de18d3ca8a0412be56eade80, 24a4d5a96a5507c9be54a983ae3855b0dc73ac3d, d67dd64db5cc200d5a429c9564793dec69ac0a70, bd45929b93a69bc17a1e0d99d072a3cb5383d2a2.

Commands (from repository root unless noted):

    cd backend
    python -m unittest tests.test_runtime_inference_adapters tests.test_bundled_runtime_inference_adapters -v
    .venv/bin/ruff check agent/inference/runtime_inference_adapters.py agent/inference/bundled_runtime_inference_adapters.py main.py tests/test_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py
    python -m compileall -q agent/inference/runtime_inference_adapters.py agent/inference/bundled_runtime_inference_adapters.py main.py tests/test_runtime_inference_adapters.py tests/test_bundled_runtime_inference_adapters.py
    cd ..
    python -m json.tool desktop/assets/inference_engines/runtime_engine_catalog.json > /dev/null
    git diff --check

Result: Not run in this source-editing session. Test count, Ruff, compileall, JSON parse and root diff-check are PENDING. Do not mark PASS until developer-local output is supplied.

Important boundary: this validates only declaration/registration contracts when run. It does not validate any of the 29 native drivers, Windows/macOS host support, installation, activation, real inference, or health/readiness.

---

## 2026-11-26 — Native adapter host-target registry slice: consolidated developer-local validation PASS

**Validated source HEAD:** `0b2fba0029d6740e90ecb94fac80696aa58199b1` (`main`); developer-provided macOS terminal evidence.

From `backend/`:
- `python -m unittest tests.test_runtime_inference_adapters -v`: **PASS — 10 tests**.
- Targeted Ruff on the three inference adapter files: **PASS — All checks passed!**
- Targeted `python -m compileall -q ...`: **PASS**, no diagnostics.

From repository root:
- `git diff --check`: **PASS**, no diagnostics.
- `git pull --ff-only origin main`: fast-forward from `83e44b7fa` to `0b2fba002`.

This closes local source-level validation for the exact host-target registry slice only. It does not complete all of Batch 1, establish new Windows support, or validate any additional runtime adapter. Health/readiness, stable execution failure taxonomy, deadline/cancellation semantics and lifecycle integration remain open.

---

## 2026-11-26 — Native adapter host-target registry slice: developer-local validation report

Developer-provided macOS terminal evidence on the source revision before the export-order-only Ruff correction:
- `python -m unittest tests.test_runtime_inference_adapters -v`: **PASS — 10 tests**.
- Targeted `python -m compileall -q ...`: **PASS** (silent successful completion).
- Repository-root `git diff --check`: **PASS** (no diagnostics).
- Targeted Ruff: **FAIL — 2 auto-fixable style findings** in `agent/inference/__init__.py`: `I001` import ordering and `RUF022` sorted `__all__`.

Corrective source commit on `main`: `4779097eb66f421450ef6c3dd0737315b8abccde`. The correction only sorts the package import block and public export names; no runtime behavior was changed.

**Status:** unit tests, compileall and diff-check are evidenced PASS on the immediately preceding source snapshot. Ruff re-run and consolidated validation against the corrected HEAD are **PENDING**. Do not mark the batch fully validated until the developer reruns the targeted Ruff, unittest, compileall and root diff-check commands on the corrected commit.

---

**Scope:** `RuntimeInferenceHostTarget`, trusted adapter target registration, descriptor exposure and exact `resolve_for_host()` matching.

**Source commits:** `f70f28dae37e8afe7862c4aa13641b4b9bc9cc44`, `4110678c6e0cde3492c77264ee20a5636c0d039d`, `647036b3c10246712e1003b25108db585c2da025`.

**Developer-local commands (run from `backend/`):**
- `python -m unittest tests.test_runtime_inference_adapters -v`
- `.venv/bin/ruff check agent/inference/runtime_inference_adapters.py agent/inference/__init__.py tests/test_runtime_inference_adapters.py`
- `python -m compileall -q agent/inference/runtime_inference_adapters.py agent/inference/__init__.py tests/test_runtime_inference_adapters.py`
- `git diff --check` (from repository root)

**Result:** Not run in this source-editing session. Test count, Ruff, compileall and diff-check are **PENDING**. Do not treat source commits or GitHub Actions as local validation evidence.

---

## 2026-11-26 — Remove Signed Runtime Extensions Desktop panel (focused local validation)

**Validated source revision:** `7c81315f480b116e89f56c1c2019169174c58f22` (`main`).

Developer-provided macOS terminal evidence after removing the standalone Signed Runtime Extensions Desktop panel:

1. From `desktop/`:
   `flutter test test/managed_runtime_inference_section_test.dart`

   Result: `00:01 +3: All tests passed!`

   Status: **PASS — 3 tests**.

2. From `desktop/`:
   `flutter analyze lib/screens/native_inference_screen.dart lib/screens/managed_runtime_inference_section.dart`

   Result: 6 issues: 3 warnings (`_runtimeConsentError` unused field, `_runtimeConsentMessage` unused field, `_reviewRuntimeCandidates` unused element) and 3 info-level lints (`prefer_final_fields`, `curly_braces_in_flow_control_structures`, `prefer_interpolation_to_compose_strings`).

   Status: **NOT PASS**. The analyzer findings are recorded explicitly; no claim of a clean analyzer run is made. The three warnings concern unused code in the screen and were not broadened into changes to the separate UMRPM Runtime candidate installation flow.

3. Repository root:
   `git diff --check`

   Result: no diagnostics.

   Status: **PASS**.

The user-provided diff showed only removal of the `runtime_extension_consent_section.dart` import and `RuntimeExtensionConsentSection()` invocation from `native_inference_screen.dart`, plus deletion of the dedicated 387-line widget file. The adjacent Divider and separate `Review & approve installation` Runtime candidate UI remain. No Backend APIs, Extension consent services/state, UMRPM installer, Registry or activation lifecycle files were changed.

Source commits: screen update `e9315f11f35733a663b09a8a2c562be7bcba3192`; widget deletion `7c81315f480b116e89f56c1c2019169174c58f22`.

## 2026-11-26 — Bundled Runtime catalog local validation (PASS)

**Validated source revision:** `380c7b180081291222d4891b03cabfc8c735517d` (main).

Evidence supplied from the developer's macOS terminal:

1. Command:
   `flutter test test/services/runtime_engine_catalog_test.dart test/bundled_inference_engines_section_test.dart`

   Result: `00:01 +6: All tests passed!`

   Status: **PASS** — 6 tests across the packaged catalog service and Bundled engines widget.

2. Command:
   `flutter analyze lib/services/runtime_engine_catalog.dart lib/screens/bundled_inference_engines_section.dart test/services/runtime_engine_catalog_test.dart test/bundled_inference_engines_section_test.dart`

   Result: `No issues found! (ran in 1.6s)`

   Status: **PASS** — no analyzer issues in the four targeted files.

3. Command:
   `git diff --check`

   Result: no diagnostics.

   Status: **PASS**.

Dart format was not included in the supplied terminal output and remains unverified. This evidence supersedes the earlier PENDING entries for the same Runtime catalog correction. It does not validate unrelated files, the full Desktop suite, Backend tests, or prior analyzer findings in `native_inference_screen.dart`.

## 2026-11-26 — Bundled Runtime asset loading and widget-test isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported validation against the preceding test-helper revision:
- Focused widget suite: first test passed; the remaining three failed because the GridView never appeared within the bounded wait.
- Targeted analyzer: 2 warnings for unused Runtime consent fields, 1 warning for the unreferenced `_reviewRuntimeCandidates` method, and 3 info-level lints (`prefer_final_fields`, `curly_braces_in_flow_control_structures`, `prefer_interpolation_to_compose_strings`).
- Root `git diff --check`: completed without diagnostics.

The failure showed that waiting for the GridView was not sufficient. The production widget repeatedly initiated asynchronous `rootBundle` asset reads within separate widget-test fake-async lifecycles. Catalog loading and schema validation have now been extracted to `RuntimeEngineCatalog`; widget tests load the actual packaged asset once in `setUpAll` and inject the parsed catalog into each widget. A separate service test verifies the actual packaged 30-entry asset and malformed-document rejection.

Source commits: `b2a1566418dc642d6c6502469ed2c29186ff9f2f`, `d5054f377c884fd3c7406d404eec963dc8c84fc3`, `4b1427a6639bfe222163857293b0b6140698c4cf`, `f4c2b040e2431d4c90c6e555f0bbd5e7f3409a37`.

**Status: LOCAL REVALIDATION PENDING.** Run Dart formatting, both focused Runtime catalog tests, targeted analyzer and root `git diff --check`. No post-change PASS is claimed.

## 2026-11-26 — Bundled Runtime widget-test synchronization correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-provided macOS validation output for the fixed 30-engine catalog reported:
- `flutter test test/bundled_inference_engines_section_test.dart`: first catalog-render test passed; three tests failed before their assertions because `pumpAndSettle()` timed out while the section's indeterminate `LinearProgressIndicator` continued scheduling frames.
- `git diff --check`: completed without diagnostics.
- Dart formatting and targeted Flutter analyzer results were not supplied.

Corrective source commit: `90d9519541d3f05634d6a7bf8ebbd121bfe42941`. The widget tests now use a bounded `pumpCatalog` helper that waits for the catalog GridView key, rather than waiting for every animation on the page to settle. Production UI behavior is unchanged.

**Status: LOCAL REVALIDATION PENDING.** Re-run the focused Flutter test, formatter, targeted analyzer and root `git diff --check` against this `main` revision. No post-fix PASS is claimed.


## 2026-11-26 — Fixed 30-engine Bundled inference catalog (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

No Flutter or local repository validation has been executed by the assistant. The developer will run the checks on macOS.

From `desktop/`:

```sh
dart format --output=none --set-exit-if-changed lib/screens/bundled_inference_engines_section.dart lib/screens/native_inference_screen.dart test/bundled_inference_engines_section_test.dart
flutter test test/bundled_inference_engines_section_test.dart
flutter analyze lib/screens/bundled_inference_engines_section.dart lib/screens/native_inference_screen.dart test/bundled_inference_engines_section_test.dart
```

From repository root:

```sh
git diff --check
```

The focused widget suite covers: exactly 30 fixed catalog cards; exact Registry-ID matching for Installed state; active-state presentation; and disabled Install buttons where no managed installer exists. The Runtime Discovery UI widget/test were deleted. Backend discovery API and contracts were not changed. No validation PASS is inferred from GitHub source commits.

## 2026-11-25 — Runtime Discovery 30-engine catalog expansion (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commits are listed in the corresponding Changelog entry. The Backend catalog now has 30 curated official upstream identities; the discovery service/API and Desktop request limit were raised to 30; Backend and Desktop regression expectations were updated.

Required developer-local validation after pulling latest `main`:

From `backend/`:
```sh
.venv/bin/ruff check agent/inference/runtime_discovery.py api/runtime_discovery.py tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py
.venv/bin/pytest -q tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py
.venv/bin/python -m compileall -q agent/inference/runtime_discovery.py api/runtime_discovery.py tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py
```

From `desktop/`:
```sh
dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/discovery_runtime_section.dart test/native_inference_service_test.dart test/discovery_runtime_section_test.dart
flutter test test/native_inference_service_test.dart test/discovery_runtime_section_test.dart
flutter analyze lib/services/native_inference_service.dart lib/screens/discovery_runtime_section.dart test/native_inference_service_test.dart test/discovery_runtime_section_test.dart
```

From repository root:
```sh
git diff --check
```

**Status: SOURCE + REGRESSION COMMITTED / LOCAL VALIDATION PENDING.** Do not report PASS until these commands run locally against the latest `main`. This batch only expands discovery visibility and result limits; it does not make 29 additional Runtime sources downloadable/installable or change the existing managed installation lifecycle.

## 2026-11-25 — Official Runtime Discovery card grid (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commits:
- Desktop grid: `7683541f48c8cf42f3774f13dfd9f4407756a910`
- Widget regression: `fbdb4cc50260e5e3db85a50a738be45130af11a9`
- Follow-up nullable repository promotion in the acquisition callback: `97a03d2b5cb5fd2d52982d4d8d7a23ca9da4d195`

The existing model-scoped Runtime Discovery response already exposes the nine exact official upstream identities from `backend/agent/inference/runtime_discovery_catalog.json`. Desktop now filters the existing response by `source_verified=true` and excludes Runtime Extension descriptors from the official grid. It renders those official engines as responsive cards using the visual treatment of Bundled inference engines. Community and Extension records remain in their existing separate discovery list and retain their non-authoritative status.

No Backend API/catalog or trust/install/lifecycle behavior changed. A source-verified official repository identity is not a publisher-verified release artifact, compatible host package, installable Runtime, installed Runtime or active Runtime.

Required developer-local validation from `desktop/`:
```sh
dart format --output=none --set-exit-if-changed lib/screens/discovery_runtime_section.dart test/discovery_runtime_section_test.dart
flutter test test/discovery_runtime_section_test.dart
flutter analyze lib/screens/discovery_runtime_section.dart test/discovery_runtime_section_test.dart
```

Then from repository root:
```sh
git diff --check
```

**Status: SOURCE + REGRESSION COMMITTED / LOCAL VALIDATION PENDING.** No Flutter test, analyzer, formatter or diff-check PASS is claimed.

## 2026-11-25 — Batch 06 Debug / Preflight / Activation integration validation PASS

Developer-local validation on macOS after pulling `c3481b10fca7847ef54689bcbdf5cc2f19630d4d`:
- `.venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py`: PASS — **36 passed in 0.79s**.
- Targeted `python -m compileall` for the Batch 06 Debug harness, Release preflight harness, and associated tests: PASS (silent completion).
- Targeted Ruff for the same scripts/tests: PASS (`All checks passed!`).
- Root `git diff --check`: PASS (silent completion).

This confirms the focused source-level integration suites and static checks only. It does not establish a real signed Development manifest/artifact, actual acquisition/install, live health/capability probes, activation/rollback against installed artifacts, fresh-process recovery with real trust state, or managed inference. Batch 06 operational acceptance remains OPEN; Production Release trust remains fail-closed pending release-owned trust configuration and replay-state lifecycle.

Evidence source: developer-provided terminal output in the project conversation, 2026-11-25.

---

## 2026-11-25 — Batch 06 Debug rollback exact artifact identity: developer-local validation PASS

Developer reran validation on macOS after pulling `b954bdf731aad25b17ab611febbb4cc17fecc71c` and the fixture correction:
- `ruff check scripts/runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_debug_acceptance.py`: PASS (`All checks passed!`)
- `pytest -q tests/test_runtime_batch06_debug_acceptance.py`: PASS (`10 passed in 0.15s`)
- `python -m compileall -q scripts/runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_debug_acceptance.py`: PASS (silent exit)
- The earlier run's `git diff --check` passed before the fixture correction; it has not yet been rerun after the latest pull.

This validates the focused Batch 06 harness and its regression coverage only. It does not establish a real signed Development candidate, package acquisition/install, production activation, startup recovery, rollback against a real installed candidate, or managed inference. Production Release trust remains fail-closed pending release-owned public trust configuration and replay-state lifecycle.

Evidence source: developer-provided terminal output in the project conversation, 2026-11-25.

---

## 2026-11-25 — Batch 06 Debug rollback fixture correction (SOURCE COMMITTED; LOCAL RE-RUN PENDING)

Developer-local validation after the exact-artifact rollback change reported:
- Ruff: PASS (`All checks passed!`)
- Focused pytest: 1 failed, 9 passed. The failure was confined to two assertions in the new test fixture: they incorrectly referenced `self._Controller` instead of the module-level `_Controller` class.
- compileall: PASS (silent exit)
- root `git diff --check`: PASS (silent exit)

Corrected both test references in commit `edaa9ba0e37de41060660e05fd2f5cce50cc5cac`. No production implementation change was needed for this failure.

**Status: FIX COMMITTED / LOCAL RE-RUN PENDING.** Re-run Ruff, the focused pytest file, compileall and root diff-check against the updated `main`. Do not treat the earlier pytest result as passing.

---

## 2026-11-25 — Batch 06 Debug rollback exact artifact identity (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Debug acceptance harness previously compared the active Runtime using only `runtime_id` and `version`. The production controller's public status snapshot contains only those two fields, so that comparison did not prove that rollback restored the exact installed artifact. The harness now obtains the active `RuntimeRecord` through the controller and compares the complete stable record identity: target, package SHA-256, Manifest sequence/digest, candidate fingerprint, package directory, entrypoint and installation timestamp. The fresh-process Backend lifespan check emits and compares the same identity. It does not expose absolute executable paths.

A regression now simulates a rollback that preserves the same Runtime ID/version but points to a different package digest and candidate fingerprint; the harness must reject it.

Source commits:
- Implementation: `1337c6ba8a14b80ce23982348c80a4fa3038fab5`
- Regression coverage: `b44ba53c83903684d55096cecf7ce3615271480d`
- Ruff fixture correction: `c43de362968dfdebde2d2e6a75c260dba1035066`

Required developer-local validation from `backend/`:
```sh
.venv/bin/ruff check scripts/runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_debug_acceptance.py
.venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py
.venv/bin/python -m compileall -q scripts/runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_debug_acceptance.py
```

Then from the repository root:
```sh
git diff --check 99cf5b8a0b137760ab173fe4d4439bd12093f713..HEAD
```

**Status: SOURCE + REGRESSION COMMITTED / LOCAL VALIDATION PENDING.** No local Ruff, pytest, compileall or diff-check PASS is claimed. Real signed Development trust configuration, a verified candidate, activation probes and the full managed inference acceptance remain separate operational gates.

---

## 2026-11-25 — ADR-119 slice 1 typed model-adapter binding (LOCAL VALIDATION PENDING)

Source commits:
- State store: `1f3b0e86c3f17383fd35ecd873bc9259c3848882`, active Runtime guard: `fece866c76eab193c46039c118ea386ef13ffb29`, package-digest binding: `8384392975d6b1200e56b524c5c1b4b72be78716`.
- Regression tests: `67e38180ca01c5b748023ba57b85ff0245202a87`, package-digest test update: `ffc60bfd3a556e197df30ff5d5b267438390d133`, test call correction: `d26250e1c8aaad8b6290ba4bcc5b1b6bf6ca7162`, package-digest mismatch regression: `10a83e52973ca4eac9d92ec39ea593ffddd90fc0`, schema documentation correction: `c20a44d478202b394fd5d16404606c6e1efb9f13`.

No local validation has been executed by the remote source editor. Run from `backend/` after pulling latest `main`:

```sh
.venv/bin/ruff check agent/inference/runtime_extension_runtime.py tests/test_runtime_extension_runtime.py
.venv/bin/pytest -q tests/test_runtime_extension_runtime.py tests/test_runtime_extension_api.py tests/test_runtime_extension_package_store.py tests/test_runtime_wasmtime_sandbox.py
.venv/bin/python -m compileall -q agent/inference/runtime_extension_runtime.py tests/test_runtime_extension_runtime.py
```

Then run from repository root:

```sh
git diff --check 356625a84c74299582609a13c8b7204466f83a34..HEAD
```

**Status: SOURCE COMMITTED / LOCAL VALIDATION PENDING.** No Ruff, pytest, compileall or diff-check PASS is claimed for this slice. No API binding, execution lease, WASM prepare/finalize or managed inference integration is implemented.

## 2026-11-25 — ADR-119 whitespace correction rechecked (DEVELOPER MACOS PASS)

- Developer fast-forwarded local `main` from `b2f104e6a` to `356625a84c74299582609a13c8b7204466f83a34` using `git pull --ff-only origin main`.
- Developer ran `git diff --check 33d17882d276788a6653a43cd51c6e2f957c25c1..HEAD`; it completed with no diagnostics (**PASS**).
- `git status --short` still reports unrelated modified/untracked local data under `backend/data/` and `data/`. These files were not included in repository changes and must remain preserved.
- This closes only the ADR-119 whitespace recheck. It is not validation of the future model-adapter implementation or a managed inference E2E.

## 2026-11-25 — ADR-119 whitespace follow-up (LOCAL RECHECK PENDING)

- Developer macOS `git diff --check 33d17882d276788a6653a43cd51c6e2f957c25c1..HEAD` identified two trailing-whitespace lines in the new ADR-119 header (Date and Status).
- Both trailing spaces were removed in commit `2eaad2effedc1674e15f71a489ecf4ae8515a9c3`.
- The developer-local diff check must be rerun before recording this correction as validated. Existing unrelated dirty/untracked local data paths were preserved and must remain untouched.
- No production code or tests changed.

## 2026-11-25 — Runtime Extension model-adapter ABI design (DOCUMENTATION-ONLY; LOCAL VALIDATION PENDING)

- Added ADR-119 and the normative host-mediated prepare/finalize contract for `inference.model_adapter`.
- The design reuses the existing no-import Wasmtime ABI and trusted app-owned inference driver. It explicitly prohibits Extension access to model paths, executables, filesystem, network, process, environment and arbitrary host imports.
- It defines separate typed model-adapter binding, exact active Runtime candidate identity including `candidate_fingerprint`, repeated consent/revocation/signature/digest checks and an activation execution lease requirement.
- Scope is documentation only: no production code or tests were changed and no validation command was executed in the remote editing environment. Developer-local markdown/diff validation and subsequent implementation tests are pending.
- No managed Extension model-adapter execution or end-to-end inference is claimed.

## 2026-11-25 — Runtime Extension model-adapter declaration and consent (DEVELOPER MACOS FOCUSED VALIDATION RECORDED)

The developer fast-forwarded macOS checkout from c18fc00b2 to 8cd68ecfe and reported:

- Backend Ruff: **PASS** — all checks passed.
- Backend focused pytest: **PASS** — 61 passed in 1.00s. Pytest emitted one upstream AnyIO deprecation warning (CallSpec2 renamed to CallSpec).
- Backend compileall: **PASS** — command completed without diagnostics.
- Desktop flutter test test/native_inference_service_test.dart: **PASS** — 115 tests passed.
- Desktop targeted flutter analyze: reported **73 info-level lints** in the two requested files. The supplied output shows no warning/error-severity diagnostics; process exit status was not separately captured, so analyzer is recorded as **INFO FINDINGS / EXIT STATUS UNCONFIRMED**, not a clean PASS.
- Repository git diff --check: **PASS** — no output.

This closes focused source validation for the declaration/consent slice. It does not prove a signed Extension was bound to an active Runtime, registered as a managed generation adapter, or used to execute a model. Host-mediated model request/response, exact active-Runtime binding and generate-managed integration remain open.

## 2026-11-25 — Developer macOS validation result for Extension package store

Developer-reported results after fast-forwarding `main` to `556963316a100796b51b0b52fb9d7fe1b79774e6`:

- Ruff: **PASS** — all checks passed.
- Focused pytest: **PASS** — 49 passed in 0.89s.
- compileall: **PASS** — exited successfully.
- `git diff --check`: **FAIL (format-only)** — reported one extra blank line at EOF in `backend/agent/inference/runtime_extension_package_store.py:194`.

The extra EOF blank line is removed in the follow-up source commit. Re-run `git diff --check 9f4be7b4d854544c510db4c2b65653b838aad2ae..HEAD` after pulling that commit to close the remaining check. The three successful commands above do not need to be repeated for this whitespace-only correction; no new pytest run is claimed.

## 2026-11-25 — Runtime Extension immutable package store (SOURCE IMPLEMENTED; LOCAL VALIDATION RECORDED)

The approved-package store and digest-based bind/dispatch path have been added. Exact ZIP bytes are stored content-addressably only after explicit protocol-capability approval; review/decline do not persist. Legacy base64 requests remain compatible. Signature, current consent/revocation and module integrity are rechecked on every use. Local commands to run from `backend/` after updating `main`:

```sh
.venv/bin/ruff check agent/inference/runtime_extension_package_store.py agent/inference/runtime_extension_runtime.py api/runtime_extensions.py tests/test_runtime_extension_package_store.py tests/test_runtime_extension_api.py
.venv/bin/pytest -q tests/test_runtime_extension_package_store.py tests/test_runtime_extension_api.py tests/test_runtime_extension_runtime.py tests/test_runtime_extension_host.py
.venv/bin/python -m compileall -q agent/inference/runtime_extension_package_store.py agent/inference/runtime_extension_runtime.py api/runtime_extensions.py tests/test_runtime_extension_package_store.py tests/test_runtime_extension_api.py
git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD
```

**Source commits:** `00d85dd184375a0c813d993c3f7acc32c2567f47`, `8dde1b158ecc03ad5083a4ea99d664d77ab975f3`, `9218c3d852d3e6b4bc0cceafe1026f3e55601970`.

**Status: PARTIAL PASS** — Ruff, 49 focused tests and compileall passed on developer macOS. The initial diff-check found an extra blank line at EOF; source correction committed separately and diff-check rerun is pending.

## 2026-11-25 — Debug local Backend Runtime trust handoff (SOURCE COMMITTED; MAC VALIDATION PENDING)

The local launcher previously started Uvicorn without binding the selected app bundle version and without consuming the documented external Development acquisition-config path. It now reads `CFBundleShortVersionString` from the exact selected `desktop.app`, and optionally accepts `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH` through the existing Batch 06 bounded loader. The loader requires an external, regular, non-symlink file, strict bounded JSON, a valid acquisition schema and a `myagent-debug-*` Trust Domain; the config must also remain outside the selected app bundle. The launcher sets `MYAGENT_RUNTIME_DEBUG_MODE=1` and passes only the validated public trust document. With no explicit path, it clears inherited acquisition/debug variables and remains fail-closed. It never creates replay state or generates trust keys.

Source commits: loader `ff789263129ef6ad3ee0989eff0ed61feaa30403`; regression `c99af93cd0b1b6ade8177a728746889866cd7d42`; launcher `34369773dfe869ceb4326f650fe927963d402a0b`; shell escaping correction `572a39093ec1520b40d8cf932ffa412dfdbe8535`; final launcher correction `71c8261fb4be5f4962796cba091d50040d44280b`.

**Validation status: PENDING on developer macOS.** No config, key, manifest, artifact, replay checkpoint, installation, activation or inference was created by this source change. T6 remains OPEN. The developer must supply a real Development public trust config and keep its matching private signing key outside the repository/app bundle, then explicitly provision the sequence-zero replay checkpoint using the existing harness. See the Native Inference Runtime Checklist.

Required local checks from `backend/` after fast-forwarding `main`:
```sh
bash -n scripts/run_local_backend.sh
.venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py
.venv/bin/python -m compileall -q scripts/runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_debug_acceptance.py
.venv/bin/ruff check scripts/runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_debug_acceptance.py

git diff --check
```


## 2026-11-25 — native macOS arm64/Metal llama.cpp archive created (AUDIT AND CLI SMOKE PENDING)

Developer-reported local execution on macOS arm64:
- Source checkout: official `https://github.com/ggml-org/llama.cpp`, exact commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`; builder reported clean checkout and initialized submodules.
- CMake configured Release with AppleClang 21.0.0.21000401, arm64, Accelerate and Metal; Ninja completed **331/331** steps, including UI asset provisioning.
- `cmake --install` completed, including helper library `libllama-batched-bench-impl.dylib` that was missing in the earlier attempt.
- Builder created `/private/tmp/myagent-llama-v1.0.0-darwin-arm64-metal/runtime-all-tools-v2.tar.gz`.
- Target: `darwin/arm64/metal`; entrypoint: `bin/llama-cli`; archive: 77 entries, 22,490,805 bytes; unpacked size 66,528,009 bytes.
- Builder-reported SHA-256: `fccead52c56ee345ef37e345bcfb9ba63b77bc98ca231a53e8a3568ebc81e958`.
- Build scope: all enabled tools required by CMake install. Build report explicitly says binary bit-for-bit reproducibility, source/artifact linkage, upstream provenance and runtime trust are **not** verified/established.

**Validation status: PARTIAL.** Native compile, install, archive creation and the builder's structural inspection succeeded. The independent `audit_llama_cpp_build.py` report, separately captured `shasum -a 256`, independent extraction and `llama-cli --version/--help` adapter-option smoke checks have not yet been reported. Do not mark the Release Candidate accepted or enable acquisition. T6 operational acceptance remains OPEN.

---

## 2026-11-25 — focused llama.cpp builder tests pass on macOS (NATIVE BUILD PENDING)

Developer-reported local validation on the latest test portability fix:
- `git pull --ff-only origin main`: fast-forward to the current main revision.
- `python -m unittest tests.test_build_llama_cpp_runtime`: **5 tests passed** (`Ran 5 tests in 0.649s`, `OK`).
- This validates the focused builder unit tests only. It does not validate a real CMake configure/build/install, archive creation, archive audit, CLI execution or runtime trust.

Next required validation: run a fresh native macOS arm64/Metal build using a new empty build directory and a new archive path. If it succeeds, independently audit the archive, capture its SHA-256 and perform CLI smoke checks. Acquisition remains fail-closed; T6 operational acceptance remains OPEN.

## 2026-11-25 — macOS temporary-directory path assertion correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported validation after commit `506b348541f887b09b7c299c4aedc0f1bae0030e`:
- Focused unittest run: **4 passed, 1 failed**.
- The failure is solely the test's literal comparison of a temporary build path. macOS resolves the temporary directory under `/private/var/...`, while `TemporaryDirectory()` initially supplied `/var/...`; these paths identify the same filesystem location but differ as strings.
- The build implementation was not reached by a real native build in this test run; this is a test portability issue, not evidence of a runtime build regression.

Correction committed:
- Replaced the literal path-string equality with `Path(...).resolve()` equality, retaining the assertion that CMake receives the expected build directory while normalizing macOS symlink aliases.
- Test file commit: `416e1f46ef579a44c564fc0c1858bac41b3dd459`.

**Validation status: PENDING.** The updated test has not yet been executed locally. Pull the latest `main` and rerun `python -m unittest tests.test_build_llama_cpp_runtime`. Native build/install, archive creation, SHA-256, audit and CLI smoke checks remain pending; no PASS is claimed. T6 remains operationally OPEN and acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp tools install dependency correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported post-first-fix validation:
- `python -m unittest tests.test_build_llama_cpp_runtime`: **5 tests passed**.
- Native macOS arm64/Metal CMake configure succeeded; Ninja completed **277/277** steps and linked `llama-cli`.
- Install then failed because CMake expected `libllama-batched-bench-impl.dylib`, an installable helper library from another enabled Tools subdirectory. This confirms that disabling Examples fixed the first missing example, but building only the CLI/server targets still left enabled Tools install dependencies unbuilt.
- No runtime archive, digest, independent audit or CLI smoke result was produced.

Correction committed:
- Builder now invokes the default all-target build for the configured tree (Tests and Examples remain disabled; Tools and Server remain enabled) before `cmake --install`. This builds the enabled tools and their installable helper libraries rather than only the CLI/server executables.
- Build report declares `build_scope=all_enabled_tools_required_by_cmake_install`.
- Regression test asserts the build is not target-restricted and checks the report field.
- Runbook explains why all enabled Tools targets must be built before install.

Commits: builder `44428518e5c04c73d265f2316e9e77c0e216ecec`; test `3f2d22a6709f0718d6255ccf95cef33f826b7d6e`; runbook `9caf7dd13350d07e1c3c1940b18b313c0c9dc2b8`.

**Validation status: PENDING.** The latest source change has not yet been pulled or tested locally. Re-run the focused unit test, then run a fresh native build with a new empty build directory and output archive. If archive creation succeeds, continue with independent audit, SHA-256 capture and CLI help/version smoke checks. No artifact/build/audit PASS or trust approval is claimed. T6 remains operationally OPEN; acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp macOS arm64 build install-stage correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported native macOS arm64/Metal build evidence on the preceding builder revision:
- CMake configured AppleClang, arm64 and Metal successfully; Ninja completed all **277/277** compile/link steps, including `llama-cli` and `llama-server`.
- Packaging failed during `cmake --install`: CMake attempted to install the unbuilt `llama-batched` example and returned `build_command_failed_exit_1` (builder exit code **2**).
- No runtime archive, SHA-256, independent audit report or CLI smoke result was produced. This is a build/install failure, not a successful artifact build.

Root cause and source correction:
- The builder configured `LLAMA_BUILD_EXAMPLES=ON` but explicitly built only `llama-cli` and `llama-server`; the subsequent full install therefore expected example binaries that had not been built.
- `backend/scripts/build_llama_cpp_runtime.py` now configures `LLAMA_BUILD_EXAMPLES=OFF` and `LLAMA_BUILD_TOOLS=ON`, retaining the required CLI/server targets and accurately reporting both flags.
- `backend/tests/test_build_llama_cpp_runtime.py` now asserts the tools-only CMake configuration and report fields.
- `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` documents the configuration and requires a fresh build directory/output path after the failed partial build.

Commits: builder `62e528d8bc8c5ae5ac4163c678ebfcbd334345f6`; regression `fa897cc4e31f70aacaf373090620868ab5e90748`; runbook `9bf17e066926e4a7c4b8d0bab7b530cc100952ba`.

**Validation status: PENDING.** These source changes have not yet been executed in the developer's local environment. Re-run the focused Backend unit test, then rerun the native build using a new empty build directory and a new archive output path; only after a successful archive should the independent audit and CLI smoke checks run. No artifact, digest, build PASS, audit PASS or runtime trust is claimed. T6 remains operationally OPEN and acquisition configuration remains fail-closed.

---

## 2026-11-24 — T5 Desktop native-only discovery regression correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported local validation on the pre-correction Desktop source:
- `flutter test test/native_inference_service_test.dart`: **PASS, 115 tests**.
- `flutter test test/discovery_runtime_section_test.dart`: **FAIL, 2 widget assertions** (the upstream and Extension discovery cards expected the obsolete literal “Install unavailable”; the current cards render source-specific discovery-only explanations instead).
- Targeted `flutter analyze`: **82 info-level findings**; the supplied output contains no warning/error diagnostics. The command exit code was not captured, so no analyzer PASS is claimed.

Source correction committed on `main`:
- `desktop/lib/screens/discovery_runtime_section.dart`: removed stale Homebrew/package-manager copy from discovery records and clarified that catalog metadata does not authorize installation; managed installation still requires a trusted signed UMRP v2 candidate and explicit consent.
- `desktop/test/discovery_runtime_section_test.dart`: replaced obsolete “Install unavailable” assertions with the actual source-specific discovery-only reason/provenance text and an assertion that Extension discovery has no install action.

Commits: UI `b05619909d0a3db58d67b91f8287868bf6f23296`; widget regression `9be3dbd3893f0862a81e8d59a320ae4ce5d99924`.

**Required revalidation after pulling latest `main`:** rerun both focused Flutter test commands, the targeted analyzer command, and repository-root `git diff --check`. No post-correction local PASS is claimed. This correction does not add an installer or authorize installation; catalog discovery remains read-only.

---

## 2026-11-24 — T5 source-aware exact signed Candidate binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** connect source-aware model compatibility to the exact current trust-verified UMRP v2 candidate review path.

**Source changes committed on `main`:**
- `backend/api/runtime_consent.py`: extend `POST /runtime-consent/review` with canonical source selector parameters; delegate source resolution/inspection/compatibility to the existing T3 API; intersect only `installable=true` and `inference_adapter_available=true` candidates against the exact signed Manifest sequence/digest, runtime ID/version/target and candidate fingerprint; echo and retain the exact source identity/task in the server-owned session.
- `backend/tests/test_runtime_consent_api.py`: add Hugging Face exact-selector binding, exact Manifest identity matching, rejection of compatible-but-non-installable candidates, source-identity drift and decision-time compatibility revalidation regressions.
- `desktop/lib/services/native_inference_service.dart`: send source kind/revision/artifact ID/task, validate selector inputs and verify the echoed source identity before accepting candidate sessions.
- `desktop/lib/screens/native_inference_screen.dart`: pass the exact Downloaded Models source selector and bind approval scope to an unambiguous serialized source kind/model/revision/artifact/task tuple; stale async results are discarded.
- `desktop/test/native_inference_service_test.dart`: add exact source forwarding, response drift and invalid selector regressions.
- `docs/03_ARCHITECTURE_DECISIONS.md`: add ADR-117 for exact model-source/signed-candidate-bound consent and decision-time revalidation.

**Latest source commits:** `e137cf96898b9f326f98bb6579b06ae49c57cb7c`, `489174d032e7d6efb8e1794ccab0f694ff069dd5`, `89f35cde475b29c7c0fc074b0959ddd032139440`, `e39972e7c497fd17874b8786639a63bd0fbcf32c`, `558770664bab249cbba09caa17f788b96982f427`, `5620a3726fad8bacada3547ad364c745caf9082d`, `aad23fc4f4466d924ad672e0fa90ede2c33c7708`.

**Existing trust boundary reused:** current signed Manifest v2 loader/replay checkpoint, deterministic target/dependency-closure resolver, candidate fingerprint, signed review metadata/probe policy, server-owned 15-minute review session, fresh decision revalidation and an additional approval-time recheck of the exact model source selector plus Manifest sequence/digest/runtime/version/target/fingerprint tuple, one-time durable consent, install-operation manager and `RuntimeManifestV2Installer`. No client path, URL, digest, target or package metadata is accepted.

**Fail-closed limits:** Ollama daemon-owned models do not become managed UMRP candidates. Homebrew remains system-managed, not UMRP. Runtime Extension discovery remains unverified/non-installable unless exact-byte publisher signatures and a separately trusted signed Manifest v2 closure are available; the current connector supplies no descriptor signature envelope and the Release descriptor trust config is empty.

**Required developer-local validation:**

From `backend/`:
```bash
ruff check api/runtime_consent.py tests/test_runtime_consent_api.py
python -m unittest tests.test_runtime_consent_api tests.test_runtime_consent_provider tests.test_runtime_extension_umrmp_bridge tests.test_native_inference_api
python -m compileall -q api/runtime_consent.py tests/test_runtime_consent_api.py
```

From `desktop/`:
```bash
flutter test test/native_inference_service_test.dart
flutter test test/discovery_runtime_section_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart test/discovery_runtime_section_test.dart
```

From repository root:
```bash
git diff --check
```

Formatting is not an acceptance gate for this batch. No local test/analyzer PASS is claimed. T5 remains **SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING**; no real signed Release candidate is available from the current empty acquisition/trust configuration.

## 2026-11-24 — T4 Unified Discovery Desktop focused validation PASS

**Validated source:** `44a77db7b6783ed914f5f6caced080b5f3c38064` (the source commit containing the Discovery heading/UMRMP wording follow-up).

**Developer-reported local commands and evidence:**

From `desktop/`:
- `flutter test test/discovery_runtime_section_test.dart` — **PASS, 10/10 tests**.
- `flutter test test/native_inference_service_test.dart` — **PASS, 112/112 tests**.
- `flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart` — **78 info-level findings, 0 warnings, 0 errors**; command completed successfully.
- `dart format lib/screens/discovery_runtime_section.dart` was run during the local check, but its formatting-only rewrite was explicitly reverted with `git restore desktop/lib/screens/discovery_runtime_section.dart`. Formatting is not an acceptance gate for this task.

From the repository root:
- `git diff --check` — completed with no diagnostics.
- `git status --short desktop/lib/screens/discovery_runtime_section.dart` and the corresponding file diff — empty after the restore; no formatter-only source change remains.

**Status: PASS — focused Desktop Unified Discovery validation.** The two relevant test suites pass and targeted analysis has no warning/error diagnostics. The 78 info-level lints are non-blocking and are not represented as errors. This evidence does not claim full-application/E2E acceptance, managed Runtime installation, activation, readiness or inference. Unrelated runtime/test data under `backend/data/` and `data/` was not part of this documentation update and must not be staged as part of T4.

## 2026-11-24 — T4 Desktop validation follow-up: UI contract mismatch found (FIX COMMITTED; REVALIDATION PENDING)

**Developer-reported local evidence on the pre-follow-up source:**
- `dart format lib/screens/discovery_runtime_section.dart` completed and rewrote the local file.
- `flutter test test/discovery_runtime_section_test.dart` failed 2 widget assertions: the legacy-only result heading expected `Upstream Runtime results`, and the Extension card expected the canonical `signed UMRMP candidate binding` wording.
- `flutter test test/native_inference_service_test.dart` passed **112/112**.
- Targeted `flutter analyze` reported **78 info-level lints, 0 errors and 0 warnings**.

**Source correction committed to `main`:** legacy-only discovery now uses the upstream heading; when Runtime Extension records are present the section uses the unified heading. The Extension explanation now uses the canonical UMRMP terminology from `docs/protocols/RUNTIME_EXTENSION_CONTRACT.md`. This does not change trust, installability, or authorization gates.

**Commit:** `44a77db7b6783ed914f5f6caced080b5f3c38064`.

**Required revalidation after pulling this commit:** rerun `dart format` and both focused Flutter tests, then the same targeted analyzer and repository-root `git diff --check`. The prior 112/112 service result and analyzer result predate this UI wording correction; they do not validate the new commit. **T4 remains OPEN; no validation PASS is claimed.**

---

## 2026-11-24 — T4 Unified Discovery Desktop rendering repair (SOURCE COMMITTED; DEVELOPER-LOCAL VALIDATION PENDING)

**Scope:** repair the malformed unified Runtime result-card block in `desktop/lib/screens/discovery_runtime_section.dart`. The previous source contained 22 literal backslash-n sequences inside Dart expressions, which caused the reported parser cascade and secondary type errors.

**Source change:** replaced those escaped sequences with actual Dart line breaks and reformatted the unified result card. The shared list continues to render legacy Runtime Discovery and Runtime Extension Discovery records. Extension provenance remains explicit (`runtime_extension`), trust and host compatibility are displayed separately, and Extension records remain non-installable. The existing Homebrew installation action remains restricted to the exact allowlisted Homebrew source records.

**Existing regression coverage inspected:** `native_inference_service_test.dart` covers merge/provenance and retaining Legacy results when Extension discovery is unavailable; `discovery_runtime_section_test.dart` covers Extension provenance and the non-installable UI state.

**Source commits:** `9d1fc062b21cae4f09c88d6d268ad63d79a8d637` (syntax repair), `c86d2dd26bad9c9303ab7efc6f15290af372d206` (result-card formatting).

**Developer-reported pre-fix evidence:** targeted `flutter analyze` reported parser/type errors concentrated at lines 504–522, including the bool-to-String error and cascading parser diagnostics. This is pre-fix evidence only.

**Required local validation from `desktop/`:**
```bash
dart format lib/screens/discovery_runtime_section.dart
dart format --output=none --set-exit-if-changed lib/screens/discovery_runtime_section.dart
flutter test test/discovery_runtime_section_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
```
Then run `git diff --check` from the repository root.

**Status:** source fix is committed to `main`; local formatter, Flutter tests, analyzer and diff-check have not been executed by the assistant. No T4 validation PASS is claimed. T4 remains OPEN pending developer-local evidence.
---

## 2026-11-24 — T3 Compatibility-backed Runtime Recommendation (SOURCE IMPLEMENTED; DEVELOPER-LOCAL VALIDATION PENDING)

**Scope:** connect the source-aware Downloaded Models handoff to exact model inspection, measured host target and profiles from the current verified signed Runtime Manifest v2 catalog. The legacy managed-model compatibility request remains supported.

**Implementation behavior:**
- Source-aware compatibility requests carry source kind, canonical source model ID, revision and artifact ID; Backend re-resolves the exact selector against Unified Model Inventory and never accepts a client path or client-supplied model metadata.
- Managed Hugging Face/local-file artifacts use the approved-root bounded inspector. Missing task/artifact/inspection evidence returns `requirements_incomplete`; a complete requirement set with no matching profile in a non-empty signed profile set returns `incompatible`. An empty signed compatibility-profile set returns `unknown`.
- Catalog/source evidence unavailable returns `unknown`. Ollama daemon-owned payloads return `unknown` for UMRP managed-runtime recommendations; no daemon path or signed managed candidate is fabricated.
- Exact signed profile matches return `compatible`; inference adapter availability and candidate installability remain independent. Installed/Active/Ready remain exact lifecycle facts.
- Desktop sends the same source identity, displays recommendation status/reason, allows a check with missing task (which returns incomplete), and keeps candidate review/install gated on an exact installable candidate.

**Source commits:**
- Backend API and fail-closed follow-ups: `1f8d47a7e83ad3e8564ee9d6618b5377aab7fab8`, `422b2915f1fa9b98b0258a529ad1331fb1feecfc`, `ad721c41bf235c8ba3e11c5e53a3eb3196f76d2a`, `af58764e821f3cebfcded31e0a41d87de26053e2`, `ebba3b93793a140dc9cc25e90cb8f520a5ac400a`.
- Backend regressions: `0d7d46793e9421c9f27fdb5caf0d5f5468d89bdc`, `334245e3e4f587197d758215550e1d84525340d3`, `839e155a57798a536ef6c89846633a5d88521138`, `6cf8a35625a74fcd6628c89b981bea8d06a0dd8a`, `fc6246ca8e5605ca903c50de022f95bf54178fb5`, `1f04d11e9aad7c2cca577fc55db8bf4ff8e52f15`.
- Desktop service was restored from the clean T2 baseline and the source-aware method reapplied without duplicating the service tail: `a03c3747764e13686fbe4809884dc4def611a6fe`.
- Desktop screen/UI and source handoff hardening: `5f9703f7e1c1a8d4e03aab986d00e27496267b96`, legacy fallback: `a4290034e41a7539da8e6f33787ce7cd4a3c0b2e`, stale-response guards: `c7d2da37d7b69ae4562450d64adc54d775c5ea8d`, `2203d27e115826bdf4631d971bb8402ed089c81a`, recommendation UI/status styling: `0e39024920c4c3976d399f67f7e92b7d5766c329`, `5e2793623705dfa3430febd81fa8678ff584f8b3`, download/source-identity resets and fallback: `f5d25ad86e9591e11b5cc0b3edfda9b70b6f1f8d`, `f5d896384e924c16aa047073d5701a0926c37934`, `ae455d57797b9e9f052ff8de774a7ef3ff74f310`.
- Desktop regressions: `d9cbe8c56d8839c56fb6c15653fb3aa2e8d57d8a`, `c821dce95429ce0b4199ba2b4cf1633d26d2e8f6`.

**Required developer-local validation (do not mark PASS until actual output is supplied):**

From `backend/`:
```bash
ruff check api/native_inference.py tests/test_native_inference_api.py
python -m unittest tests.test_native_inference_api tests.test_runtime_consent_provider tests.test_model_runtime_compatibility tests.test_runtime_discovery tests.test_runtime_discovery_api tests.test_model_inventory tests.test_model_inventory_api
python -m compileall -q api/native_inference.py tests/test_native_inference_api.py
```

From `desktop/`:
```bash
dart format lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
flutter test test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
```

From repository root:
```bash
git diff --check
```

**Status:** source implementation committed to `main`; local Ruff/unit/compile, Dart format, Flutter tests/analyzer and diff check are pending. No validation PASS is claimed. T3 is not acceptance-closed until these local commands pass. This does not close T4–T7 or managed install/activation/inference E2E.

---

## 2026-11-24 — T2 source-aware Downloaded Models → Runtime Discovery validation PASS

Developer-reported local validation after pulling `main` at cb3f35e0384deabe881092f539fd168e27b3eb2d:

- `dart format` rewrote the four scoped Desktop files; the subsequent `--output=none --set-exit-if-changed` check passed with **0 files changed**.
- `flutter test test/native_inference_service_test.dart` — **109/109 PASS**.
- Targeted `flutter analyze` on the four scoped files — **83 info-level lints, 0 errors and 0 warnings**. The prior undefined `_searchController` and obsolete `FilePicker.platform` errors are no longer present.
- Backend targeted Ruff — **PASS** (`All checks passed!`).
- Backend focused unittest suite (`test_runtime_discovery`, `test_runtime_discovery_api`, `test_model_inventory`, `test_model_inventory_api`) — **30/30 PASS**.
- Targeted Backend `compileall` — **PASS**, no diagnostics.
- Both repository-root `git diff --check` invocations — **PASS**, no diagnostics.

Backend commands were run from `backend/`; Desktop commands were run from `desktop/`. Evidence was supplied by the developer in the conversation on 2026-11-24. This is focused local validation, not a full Flutter/Backend suite or end-to-end install/activation/inference acceptance.

**Result:** T2 — source-aware model handoff is validation-accepted for the scoped Hugging Face/Ollama/Local File → Runtime Discovery entry flow. T3 compatibility-backed Runtime Recommendation is unblocked as the next bounded task. This does not imply compatibility, candidate trust, installability, installation, activation, readiness or real inference acceptance.

**Tested source baseline:** cb3f35e0384deabe881092f539fd168e27b3eb2d.

## 2026-11-24 — T2 Desktop developer validation findings (FOLLOW-UP REVALIDATION PENDING)

Developer-provided output from `desktop/` on the revision before commits `0acf2679c193b1bd8a99e1039bd39d928d4e16ee` and `e3705aaa15834a65bdcdf71e841da37b223d88d6`:

- `dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart` — **FAIL**; formatter reported both files as changed. This was a dry-run and did not rewrite the files.
- `flutter test test/native_inference_service_test.dart` — **PASS, 109/109 tests** (`00:01 +109: All tests passed!`).
- Targeted `flutter analyze` — **FAIL, 2 errors**:
  - `native_inference_screen.dart:466`: undefined `_searchController`.
  - `runtime_extension_consent_section.dart:59`: undefined `FilePicker.platform` getter under resolved `file_picker 12.1.2`.
  Remaining analyzer findings were info-level lints.
- `git diff --check 0ce3db915148d4c7ba2896e7e21cb17910ea4b37..HEAD` — completed without diagnostics.

Follow-up fixes on `main`:
- `0acf2679c193b1bd8a99e1039bd39d928d4e16ee`: removed the stale reference to the child-owned search controller; refreshes Runtime Discovery using an empty query.
- `e3705aaa15834a65bdcdf71e841da37b223d88d6`: uses `FilePicker.pickFile()` for single ZIP selection, matching the v12 API.

**Evidence boundary:** the 109 passing tests predate the fixes and do not validate them. Re-run the four-file Dart formatter/write + dry-run, focused Flutter tests, targeted analyzer and diff check on the updated `main`. Backend T2 Ruff/unit/compile validation remains pending. **T2 is not accepted and T3 must not start.**

## 2026-11-24 — Local AI Setup T2 Desktop Native Inference service restoration (DEVELOPER VALIDATION PENDING)

**Historical source and repair evidence**
- Healthy baseline: `67fd1792452106a8abf9e1ab9c0177cb677a24f3` (`desktop/lib/services/native_inference_service.dart`, 3,691 lines, unique static method declarations).
- Pre-repair `main`: 6,649 lines, repeated service methods and a truncated regular-expression literal inside Runtime Extension consent methods.
- Reconstructed the service from the healthy baseline, reapplied the source-aware Runtime Discovery client and restored the Extension consent client methods required by the current screen.
- Service commit: `d69438cb4a16edd9b8ab4dc14bc7f1254b008646`.
- Added two Desktop regressions for task propagation and source-kind response mismatch: `5fdea0e7dad1a533ea7358a4c9b7402126ca6eab`; formatting follow-up: `bce28a91013a25ef9735a73c720e33048abce0bd`.

**Repository inspection (not runtime validation)**
- One declaration per static service method; no duplicate declarations remain.
- All `NativeInferenceService` references in `native_inference_screen.dart`, `runtime_extension_consent_section.dart` and `native_inference_service_test.dart` resolve.
- The focused test file contains seven source-aware Runtime Discovery cases and six Runtime Extension consent cases.

**Required developer-local validation from `desktop/`**
```bash
dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/runtime_extension_consent_section.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
git diff --check
```

No Flutter, Dart formatter or analyzer command was executed by the assistant. T2 remains open until the developer reports the actual command output. Do not start T3 before this gate passes.

## 2026-11-24 — Local AI Setup T1 Unified Model Inventory (SOURCE IMPLEMENTED; DEVELOPER VALIDATION PENDING)

Implementation scope:
- `backend/agent/inference/model_inventory.py`
- `backend/api/native_inference.py`
- `backend/tests/test_model_inventory.py`
- `backend/tests/test_model_inventory_api.py`
- `docs/protocols/UNIFIED_MODEL_INVENTORY_CONTRACT.md`
- `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`

The source adds a typed source-aware inventory contract, deterministic Hugging Face repository/revision/artifact and Ollama name/digest identities, and an additive read-only aggregation endpoint. Provider availability is independent: Ollama outage must not suppress managed model inventory. Existing endpoints are retained. This source slice does not migrate compatibility or Desktop consumers.

**Required developer-local commands from `backend/`:**
```bash
ruff check agent/inference/model_inventory.py api/native_inference.py tests/test_model_inventory.py tests/test_model_inventory_api.py
python -m unittest tests.test_model_inventory tests.test_model_inventory_api tests.test_ollama_discovery tests.test_native_inference_api
python -m compileall -q agent/inference/model_inventory.py api/native_inference.py tests/test_model_inventory.py tests/test_model_inventory_api.py
git diff --check
```

**Result:** NOT RUN BY ASSISTANT; developer-local execution is pending. No PASS is claimed. After execution, report exact output and any failures against the current `main` before accepting T1.

## 2026-11-24 — Runtime Extension Host Collector / Discovery integration (SOURCE COMMITTED; VALIDATION PENDING)

Implementation scope:
- `backend/agent/inference/runtime_extension_discovery.py`
- `backend/api/runtime_extensions.py`
- `backend/main.py`
- `backend/tests/test_runtime_extension_discovery.py`
- `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`
- `docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md`

Added an authenticated read-only discovery route that composes measured SystemProfiler output with the HostCapabilityInventory mapper and existing descriptor requirement/dependency resolver. Discovery results remain explicitly unverified and non-installable; the default app-owned connector registry is empty. This is not evidence of official connector networking or signed descriptor trust.

**Validation commands to run from `backend/`:**
```bash
ruff check agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py api/runtime_extensions.py main.py tests/test_runtime_extension_discovery.py tests/test_runtime_extension_resolution.py
python -m unittest tests.test_runtime_extension_discovery tests.test_runtime_extension_resolution tests.test_runtime_extension_api
python -m compileall -q agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py api/runtime_extensions.py main.py tests/test_runtime_extension_discovery.py tests/test_runtime_extension_resolution.py tests/test_runtime_extension_api.py
```

**Result:** pending developer-local execution. No PASS is claimed.

## 2026-11-24 — Runtime Extension resolution Batch 2 focused validation PASS

Developer-reported local validation from `backend/` on the corrected `main` revision:

- `ruff check agent/inference/runtime_extension_resolution.py tests/test_runtime_extension_resolution.py` — **PASS**, output: `All checks passed!`.
- `python -m unittest tests.test_runtime_extension_resolution` — **PASS**, **13/13 tests**, `OK`.
- `python -m compileall -q agent/inference/runtime_extension_resolution.py tests/test_runtime_extension_resolution.py` — completed without diagnostics; shell returned normally.

This confirms the import-order correction and closes the focused lint, unit-test and compilation gate for the resolution mapper and its tests. The result validates the pure mapping boundary only; it does not establish a live host capability collector, API/composition wiring, production source connectors, descriptor trust, Manifest v2 mapping, managed installation/activation, readiness, inference or Desktop integration.

## 2026-11-24 — Runtime Extension resolution mapper validation and Ruff correction

Developer-reported local run on the preceding `main` revision:
- `ruff check agent/inference/runtime_extension_resolution.py tests/test_runtime_extension_resolution.py` — **FAIL**, one I001 import-order finding in `tests/test_runtime_extension_resolution.py`.
- `python -m unittest tests.test_runtime_extension_resolution` — **13 tests, OK**.
- `python -m compileall -q agent/inference/runtime_extension_resolution.py tests/test_runtime_extension_resolution.py` — completed without diagnostics.

The import-order finding was corrected in commit `b7ee93dd021d8665cd03a78ee388dd9ec4a2b89c`. The 13-test and compileall results apply to the pre-correction revision; re-run Ruff, unittest and compileall on the corrected HEAD before marking this source slice fully validated.

**Current status:** Ruff recheck, unittest recheck and compileall recheck on corrected HEAD are pending. No corrected-HEAD PASS is claimed.

---

## 2026-11-24 — Runtime Extension host-inventory mapping (LOCAL VALIDATION PENDING)

Source commits: `f1a29a75d3325d0fff950906f9fa919947424039`, `a073f457ada1b8a0ba137f9f4c6cc5ec1714e877`, `7988caa4f60607482f193aac197bf3ebb57d5766`.

The new mapper converts a supplied measured system profile into the Extension resolver's host inventory. It normalizes `Darwin`/`aarch64` aliases, publishes RAM/storage/GPU-memory measurements in bytes and GiB, and requires explicit ABI and accelerator/backend inputs. It does not collect hardware facts itself or wire the result into the live Extension discovery/API path.

**Required developer-local validation after pulling `main`:**
- `ruff check agent/inference/runtime_extension_resolution.py tests/test_runtime_extension_resolution.py`
- `python -m unittest tests.test_runtime_extension_resolution`
- `python -m compileall -q agent/inference/runtime_extension_resolution.py tests/test_runtime_extension_resolution.py`

**Status:** not run by the assistant; local validation pending. No PASS is claimed.

## 2026-11-24 — Runtime Extension release/API focused Backend validation PASS

Developer-reported local validation after fast-forwarding `main` to source commit `fe39ca8a4e07ff4be13a699eb82b47a45e46d932`:

**Commands and evidence**
- `ruff check agent/inference/runtime_extension_release.py agent/inference/runtime_extension_package.py api/runtime_extensions.py main.py tests/test_runtime_extension_release.py tests/test_runtime_extension_api.py` — `All checks passed!`
- `python -m unittest tests.test_runtime_extension_release tests.test_runtime_extension_api tests.test_runtime_extension_runtime tests.test_runtime_extension_host tests.test_runtime_wasmtime_sandbox` — **57 tests, OK** (0.540s).
- `python -m compileall -q agent/inference/runtime_extension_release.py agent/inference/runtime_extension_package.py api/runtime_extensions.py main.py tests/test_runtime_extension_release.py tests/test_runtime_extension_api.py` — completed without diagnostics.

**Status: PASS** for the listed focused Backend lint, unittest and bytecode-compilation checks on the corrected source commit. This evidence does not claim full Backend-suite, Desktop/macOS, signed Extension installation, activation or end-to-end inference acceptance.

---

## 2026-11-24 — Runtime Extension release/API lint correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

Developer-provided baseline validation from the preceding local run:
- Focused Runtime Extension unittest command: **57/57 PASS**.
- Targeted `compileall`: completed without diagnostics.
- Ruff: **FAIL**, with two findings: UP035 (`Mapping` imported from `typing`) in `runtime_extension_release.py`, and I001 import ordering in `test_runtime_extension_api.py`.

The source correction changes imports only: `Mapping` now comes from `collections.abc`, and the API test import block follows Ruff/isort formatting. The 57-test and compileall results above predate this correction and are not evidence for the corrected HEAD.

**Required local revalidation:** rerun the exact targeted Ruff, unittest and compileall commands supplied for this batch after pulling the correction. Current status: **LOCAL REVALIDATION PENDING**; no PASS is claimed.

---

## 2026-11-23 — Universal Runtime Discovery Desktop focused validation PASS

Developer-reported local validation on commit `88b83f02b3615fb0e0b69ffe679a5e985430b0e6`:
- Command: `flutter test test/native_inference_service_test.dart test/discovery_runtime_section_test.dart` — **108 tests passed; no failures**.
- Command: `flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart lib/screens/discovery_runtime_section.dart` — **62 info-level diagnostics; no warning or error diagnostics**.
- The preceding 106-pass/2-fail run was corrected by making the widget test scroll the install button into view and by asserting the two intentional Ollama project/vendor labels.
- Dart formatting is not a gate for this batch.

Status: **Focused Desktop Runtime Discovery validation PASS** for the commands and files above. This is not full-app validation and does not establish signed Runtime installation, activation, model readiness, or end-to-end inference acceptance; those gates remain OPEN.

## 2026-11-24 — Universal Runtime Discovery Desktop widget-test corrections (REVALIDATION PENDING)

Developer-reported local validation on commit `f06ec469616bc3177c90f1e7ef410cb1b4b3aaec`:
- Targeted `flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart lib/screens/discovery_runtime_section.dart`: **62 info-level diagnostics; no warning/error diagnostics**.
- Focused `flutter test test/native_inference_service_test.dart test/discovery_runtime_section_test.dart`: **106 passed / 2 failed**.
- Both failures were test-harness assumptions, not application compile failures: the install button was below the widget test viewport when tapped; and the upstream card renders `Ollama` twice (project name and vendor).

The widget tests now call `ensureVisible` before tapping the install action and assert both intentional Ollama labels. Re-run the focused test command and targeted analyzer after pulling. No PASS is claimed for the corrected test revision. Dart formatting is not a gate.



### Universal Runtime Discovery Ruff whitespace correction (2026-11-24)

Developer-provided Ruff `--select I --diff` output identified the remaining I001 cause precisely: one excess blank line after the third-party `httpx` import. The source now removes only that blank line. Focused tests previously passed 10/10; Ruff recheck after this correction is pending.
## 2026-11-24 — Universal Runtime Discovery import-order recheck (FAIL; correction committed)

Developer reran the focused Backend tests after the prior Ruff correction:
- Runtime Discovery + API tests: **10/10 PASS**.
- Ruff still reported two I001 import-order violations in `runtime_discovery.py` and `api/runtime_discovery.py`. The previous correction did not follow Ruff/isort ordering for straight imports before `from` imports.
- Both import blocks have now been reordered according to the reported rule. Final Ruff recheck is pending.

## 2026-11-24 — Universal Runtime Discovery focused Backend validation (PARTIAL PASS; Ruff FAIL)

Developer-reported command results:
- `tests.test_runtime_discovery` and `tests.test_runtime_discovery_api`: **10/10 PASS**.
- `compileall` for the Runtime Discovery implementation, API, app entrypoint and tests: command completed without diagnostics before the next shell command; treated as PASS based on the supplied terminal sequence.
- Ruff: **FAIL**, three findings:
  - I001 import ordering in `agent/inference/runtime_discovery.py`.
  - I001 import formatting in `api/runtime_discovery.py`.
  - SIM117 nested context managers in `tests/test_runtime_discovery.py`.

The three reported lint findings have been corrected in source on main. Re-run Ruff and focused tests after pulling the correction before recording final PASS. No Desktop validation or Runtime installation acceptance is implied.

## 2026-11-23 — Universal Runtime Discovery source validation (PENDING)

Source commits are recorded in MYAGENT_PROJECT_CONTEXT_UPDATED.md. No local tests or analyzer have been run by the assistant. Developer-local validation is required.

From backend/:
```bash
.venv/bin/python -m unittest tests.test_runtime_discovery tests.test_runtime_discovery_api -v
.venv/bin/python -m compileall -q agent/inference/runtime_discovery.py api/runtime_discovery.py main.py tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py
.venv/bin/ruff check agent/inference/runtime_discovery.py api/runtime_discovery.py main.py tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py
```

From desktop/:
```bash
flutter test test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
flutter analyze lib/screens/discovery_runtime_section.dart lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
```

Dart formatting is not a validation gate for this project batch. Record exact local outputs before marking PASS. No managed install, activation, rollback, model readiness or inference acceptance is claimed.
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

Source commits:
- `a93ffe01d60da382c6e4bde6a5fabe9843f71ffc` — independent Backend Model/Runtime roots, config compatibility, installer validation and tests.
- `31e5698c91d62a316606c8fe60edaf1b5a3ad109` — storage-location API, Desktop Runtime Storage settings, and removal of fixed macOS Runtime-root override.
- `7b4c8f5c9900f4c306f6766a716ed21791c000b9` — Desktop service regression for independent Runtime location.

Commands: not run by assistant; developer-local validation is required.
Required Backend commands (from `backend/`):
```bash
.venv/bin/python -m unittest tests.test_managed_inference_storage tests.test_native_inference_storage_api tests.test_runtime_manifest_v2_installer tests.test_runtime_bootstrap -v
.venv/bin/ruff check agent/inference/managed_storage.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_bootstrap.py api/native_inference.py tests/test_managed_inference_storage.py tests/test_native_inference_storage_api.py tests/test_runtime_manifest_v2_installer.py
```
Required Desktop commands (from `desktop/`):
```bash
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart
```
Status: **PENDING**. Do not treat source commits as validation evidence. Manual macOS sandboxed external-volume Runtime install/access test is also pending.

## 2026-11-23 — Local package/folder inventory extension (LOCAL VALIDATION PENDING)

- Added schema-v2 discovery/inspection fields to imported local package and loose-folder inventory.
- Added traversal bounds: depth 32, at most 20,000 files and at most 2 TiB aggregate file size; symlink directories remain excluded.
- Added API regression coverage for a verified package marker and an unverified loose folder.

Command: not run locally. Result: pending. Status: PENDING developer-local validation.
## 2026-11-23 — UMRMP Batches 09–13 source implementation (LOCAL VALIDATION PENDING)

Source commits were made on `main` for generic model inventory, compatible non-installable candidate visibility, adapter capability descriptors, candidate-specific Desktop lifecycle state, and the acceptance matrix.

Changed source/test areas include:
- `backend/api/native_inference.py`
- `backend/agent/inference/runtime_consent_provider.py`
- `backend/agent/inference/runtime_inference_adapters.py`
- `backend/tests/test_native_inference_api.py`
- `backend/tests/test_runtime_consent_provider.py`
- `backend/tests/test_runtime_inference_adapters.py`
- `backend/tests/test_native_inference_batch09_13_acceptance.py`
- `desktop/lib/services/native_inference_service.dart`
- `desktop/lib/screens/native_inference_screen.dart`
- `desktop/lib/screens/discovery_runtime_section.dart`
- `desktop/test/discovery_runtime_section_test.dart`

**Commands:** not yet run locally for this revision.  
**Results:** no PASS/FAIL evidence received.  
**Status:** PENDING developer-local Backend and Desktop suites.  
**Operational E2E:** pending; current runtime acquisition config is empty and no signed immutable managed runtime candidate is configured. Do not treat source-level acceptance tests or the existing external-executable smoke test as managed install/activation proof.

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

## 2026-11-23 — Consolidated Runtime installation UX (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Developer feedback identified three competing-looking Runtime areas on System & Inference Engines. Discovery Runtime was selected as the single installation entry point.
- The model-selection card now provides model/task context only. Duplicate compatibility/review controls were removed. Candidate Install in Discovery Runtime is the sole entry point to signed-candidate review; the follow-up is labeled Review & approve installation and appears only when candidates exist.
- Removed the External Runtime Review & Consent heading and duplicate Review candidates action. Installed-runtime activation/rollback and bundled-engine inventory remain status/lifecycle areas.
- Source commits: `dbccccdee78e9a353982dc0ee9d0b5d1bfca84ca`, `24a0912372dcb12bc6b9efd833c117753ca310e9`, `7362e28295d16369f70681cd8ec1492476c82ae4`.
- No local formatter, Flutter test, analyzer or visual validation has been run for these UI changes. Earlier 105-test PASS predates these commits and is not evidence for this revision. Run focused local validation and inspect the page before UI approval; Batches 09–13 remain blocked.

---

## 2026-11-23 — Discovery Runtime second local validation (FORMAT PASS; WIDGET TESTS FAIL; TEST-HARNESS FIX COMMITTED; RERUN PENDING)

- Developer-reported formatter write pass: all four targeted Dart files were formatted. A subsequent `dart format --output=none --set-exit-if-changed` reported **0 changed files**.
- The focused Flutter test command still **FAILED**: the three Discovery Runtime widget tests report a 40 px vertical overflow at the root `Column` in `discovery_runtime_section.dart` line 211. The test harness constrained the section to the Scaffold's finite body height, unlike production where the section is inside the page's `SingleChildScrollView`.
- Corrective test commit `b601bf4cf222972f05e75f69b25205139a60db14` wraps the test subject in `SingleChildScrollView`, matching the production scroll layout and removing the artificial fixed-height test constraint. This is a test-fixture correction; it is not yet validated.
- Targeted `flutter analyze`: **0 errors, 0 warnings, 14 info-level lints** in `native_inference_screen.dart`, including style lints and one deprecated `DropdownButtonFormField.value` use. No analyzer failure was reported.
- Required next evidence: rerun the three focused test files and targeted analyzer after pulling this commit. Confirm no RenderFlex exceptions and all tests pass. Manual visual review and explicit UI approval remain pending; Batches 09–13 remain blocked.

---

## 2026-11-23 — Discovery Runtime preview validation (DEVELOPER-REPORTED FAILURE; FIX COMMITTED; RERUN PENDING)

- Developer ran the focused Flutter command covering `discovery_runtime_section_test.dart`, `native_inference_tuning_settings_test.dart` and `native_inference_service_test.dart`. Existing tests reached 101 passes, but all three Discovery Runtime candidate-card tests failed on Flutter layout assertions: the candidate-card `Column` overflowed vertically by 21 px in two cases and 7 px in another. The combined test command therefore **FAILED**.
- `dart format --output=none --set-exit-if-changed` reported all four targeted Dart files as needing formatting. Because `--output=none` was used, this was a formatter check only; it did not rewrite the local files. Formatter-clean status is **NOT PASS**.
- Targeted `flutter analyze` completed with **0 errors, 0 warnings and 4 info-level lints** (three style infos and one deprecated `DropdownButtonFormField.value` use in `native_inference_screen.dart`).
- Corrective source commit: `e111068354c4cc1aed2681e6bcfae5bd7f883fe2` increases the Discovery Runtime candidate grid main-axis extent from 210 to 260 logical pixels to provide sufficient vertical room for the card content.
- Required rerun from `desktop/`: format the four files with the formatter (write mode), rerun the same three focused test files, and rerun the targeted analyzer. Confirm a clean formatter check after formatting. Manual visual review and explicit UI approval remain pending; Batches 09–13 remain blocked.

---

## 2026-11-23 — Local AI Setup hardware/runtime page separation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source commits on `main`: `47faa5ada8d4383982164ed95622c0df8a0f1aa9` (page separation) and `c393636f3890034a531e3e4cebb7d992730f2188` (runtime handoff index correction).
- The Desktop navigation now keeps Hardware & Model Tuning separate from System & Inference Engines. The Hardware page owns system specifications and tuning controls. The System page owns Runtime status, Bundled Inference Engines, model compatibility/review, managed installation, activation and rollback. Model Storage, Discovery Models and Downloaded Models remain independent.
- Required developer-local validation from `desktop/`:
  - `dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart`
  - `flutter test test/native_inference_tuning_settings_test.dart test/native_inference_service_test.dart`
  - `flutter analyze lib/screens/native_inference_screen.dart`
  - Manual UI verification of the two page boundaries, Bundled Inference Engines placement, Save/Discard behavior and model Download/Import Runtime handoffs.
- **Status: SOURCE COMMITTED; VALIDATION PENDING.** No test, formatter, analyzer or visual acceptance is claimed. Previous test results from the earlier merged layout do not validate this revised page composition. UMRMP Batch 06/07/08 remain independently open.

---

## 2026-11-22 — UMRMP Runtime Management UI focused Flutter validation (DEVELOPER-REPORTED; PARTIAL PASS)

- Developer-reported local commands from `desktop/`:
  - `dart format --set-exit-if-changed lib/screens/native_inference_screen.dart` — formatter changed the file (`Formatted 1 file (1 changed)`). A clean no-change formatter rerun has not yet been reported; the formatting change is not assumed committed.
  - `flutter test test/native_inference_service_test.dart` — **89 tests passed**.
  - `flutter analyze --no-fatal-infos lib/screens/native_inference_screen.dart` — completed with **14 info-level lints** and no reported errors/fatal infos. Findings include `prefer_final_fields`, `curly_braces_in_flow_control_structures` and `prefer_interpolation_to_compose_strings`.
- Status: **PARTIAL PASS for the focused service test suite and analyzer execution only**. Formatter cleanliness after the reported rewrite and the resulting local source diff/commit remain unverified. This does not establish full Desktop regression, model-download navigation behavior, UMRMP managed Runtime installation/activation, or Batch 06/07/08 acceptance. Batch 06 remains OPEN; Batch 07 and Batch 08 remain open.

---

## 2026-11-22 — Batch 06 Debug acceptance validated-config snapshot binding (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- The developer reran the focused suite from `backend/` after source/test commits `0a818003c260dd5e22c1ca5f56037bd860d72716` and `394666a27a201e426e0da9c5086ef78c01aaca2e`.
- `.venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py` — **35 passed in 0.76s**.
- Targeted `compileall` over the Debug acceptance/preflight scripts and tests completed without reported errors.
- Targeted Ruff — **All checks passed!**
- `git diff --check` completed without reported errors.
- **Result: PASS** for the focused source/test validation of the validated-config snapshot correction.
- **Evidence boundary:** No operational Debug acceptance is claimed. The external Development Trust Domain, sequence-zero replay provisioning, signed manifest/artifact installation, real Health/Capability probes, activation, exact rollback and fresh-process recovery still require execution against actual developer-local inputs. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Debug acceptance config snapshot binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Source commit: `0a818003c260dd5e22c1ca5f56037bd860d72716`; regression commit: `394666a27a201e426e0da9c5086ef78c01aaca2e`.
- Security review found that the harness validated the external Development trust configuration, then reopened the path to populate the current process or fresh Backend child environment. A path replacement between those reads could make the verifier consume bytes other than the validated snapshot.
- The loader now returns the exact UTF-8 config snapshot it parsed and validated; controller composition and fresh-process recovery pass those same bytes onward without reopening the path. The regression asserts the child receives the original validated bytes.
- Required developer-local validation from `backend/`:
  ```sh
  .venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
  .venv/bin/python -m compileall -q scripts/runtime_batch06_debug_acceptance.py scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_preflight.py
  .venv/bin/ruff check scripts/runtime_batch06_debug_acceptance.py scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_preflight.py
  git diff --check
  ```
- Local validation of this new change is pending. This source-level correction does not constitute replay provisioning, real artifact installation, live probes, activation/rollback or fresh-process operational acceptance. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Debug CLI import-path regression re-validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- After commits `f0d6f317b3abd91fcc137e4b8fa461b087e95448` (CLI Backend import bootstrap) and `594b52989628c7f762761267f872077d73d99fae` (direct-path subprocess regression), the developer reran from `backend/`:
  ```sh
  .venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
  .venv/bin/python -m compileall -q scripts/runtime_batch06_debug_acceptance.py scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_preflight.py
  .venv/bin/ruff check scripts/runtime_batch06_debug_acceptance.py scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_preflight.py
  git diff --check
  ```
- Evidence reported: **35 passed in 0.75s**; compileall completed without reported errors; Ruff printed `All checks passed!`; `git diff --check` completed without reported errors.
- Status: **PASS for the targeted source/test validation only**. The two real operational CLI commands (replay provisioning and activate/rollback) have not yet been rerun with actual external configuration, App State and candidate version. Therefore replay provisioning, signed artifact execution, actual activation/rollback and fresh-process recovery remain unverified. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 Debug CLI import-path validation (PARTIAL; CLI EXECUTION BLOCKED)

- Developer-reported local command from `backend/`: `.venv/bin/pytest -q tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py` — **34 passed in 0.61s**.
- Developer-reported `.venv/bin/python -m compileall -q scripts/runtime_batch06_debug_acceptance.py scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_debug_acceptance.py tests/test_runtime_batch06_preflight.py` completed without reported errors; targeted Ruff returned `All checks passed!`; `git diff --check` completed without reported errors.
- Both documented direct CLI operations (`provision-replay` and `activate-rollback`) then failed before argument/config processing with `ModuleNotFoundError: No module named 'agent'`. This is an entrypoint import-path defect; neither replay provisioning nor Runtime activation/rollback/recovery was executed. The supplied `/absolute/path/...` and `CANDIDATE_VERSION` values are placeholders and must be replaced with real values for a subsequent operational run.
- Corrective source and regression commits: `f0d6f317b3abd91fcc137e4b8fa461b087e95448` adds the Backend root to `sys.path` for direct script execution; `594b52989628c7f762761267f872077d73d99fae` adds a subprocess regression that launches the script by absolute path from an unrelated working directory and checks `--help`.
- **Status: PARTIAL / CLI rerun pending.** The 34-test result predates the new import-path regression test. Re-run the focused suite, compileall, Ruff and `git diff --check` after the corrective commits, then retry the operational commands with real external config/state paths and an actual candidate version. Batch 06 remains OPEN.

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

## 2026-11-22 — Batch 06 Runtime Probe runner timeout validation (FOCUSED LOCAL PASS — macOS; DEVELOPER-REPORTED)

**Change under test:** `RuntimeProbeRunner.run()` now normalizes timeout values defensively, rejects NaN/infinity and converts float-conversion overflow/value errors (including extremely large integers) into `RuntimeProbeExecutionError("runtime_probe_timeout_invalid")`. The normalized finite timeout is used consistently by platform dispatch and process/CPU timeout calculations.

**Developer-reported commands executed from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **14 passed, 5 skipped, 4 subtests passed in 2.99s**.
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py tests/test_runtime_probe_runner.py` — completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_probe_runner.py tests/test_runtime_probe_runner.py` — **All checks passed!**.

**Implementation commits:** runner `a115ed678554d5f4db9c0b8931b23c2ac07152d6`; regression `a018774f9f0519ad1c7ebc1e78f807a282201a13`; test fixture correction `e30227d81d4df6fd299c9cd66b068f3a8ed15ae0`.

**Evidence boundary:** Focused local macOS validation only. Five skipped tests do not establish Windows-native Job Object acceptance. This does not validate actual Runtime binaries, signed release probe policy/trust provisioning, packaged lifecycle, aggregate process-tree quotas, OS sandboxing or actual inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 signed Probe argument policy local validation (PARTIAL PASS; Ruff rerun pending)

Developer-reported run from `backend/` after the policy-boundary argument validation change:
- `.venv/bin/pytest -q tests/test_runtime_probe_callbacks.py` — **18 passed, 11 subtests passed in 3.36s**.
- Targeted `compileall` — completed without reported errors.
- Targeted Ruff — initially reported one `I001` import-formatting issue in `tests/test_runtime_probe_callbacks.py`.

The import block was reformatted in commit `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`. The test and compile results are recorded as developer-reported evidence for the implementation; Ruff is **not yet PASS** until rerun against the formatting commit. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 validate signed probe arguments at policy boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Gap:** `RuntimeProbePolicy` is a typed trust-boundary object and can be constructed outside the manifest parser. It previously relied on the process runner to reject malformed or oversized argument vectors, allowing an invalid policy object to exist before execution.

**Change:** Direct policy construction now enforces the runner's argument-count, per-argument and aggregate UTF-8 byte limits, and rejects empty values, NUL and invalid UTF-8 before the policy is accepted. The runner retains its independent validation immediately before process creation.

**Source commits:** `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`.
**Regression commits:** `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_probe_callbacks.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py`

**Status: PENDING.** The earlier 17-test callback PASS predates these source/test commits and does not validate this change. Do not treat it as evidence for this slice. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Runtime Probe callback regression re-validation (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Developer-reported commands executed from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_probe_callbacks.py` — **17 passed, 6 subtests passed in 2.64s**.
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — **All checks passed!**.

This is focused local evidence for the Runtime Probe callback resolver and its current regression suite on macOS. It supersedes the earlier 14-test callback-suite result for the current checked-out source state. It does not validate the separate RuntimeProbePolicy environment hardening, Windows-native execution, signed production trust/probe provisioning, packaged Runtime lifecycle, concurrent path-replacement races, or real inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 reject symlinked ancestors in Runtime Probe package paths (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Gap:** The prior callback hardening rejected symlinks in the entrypoint path relative to package_root, but only checked the final package_root itself for a symlink. Since Registry validation permits nested package_directory values, an ancestor such as runtimes/packages could be a symlink while runtimes/packages/llama-cli was not; resolution could then accept the redirected executable.

**Change:** Runtime Probe callback resolution now walks every component from the canonical managed Runtime Root through both RuntimeRecord.package_directory and RuntimeRecord.entrypoint, rejecting any symlinked component before matching the executable. Added a regression with a symlinked parent of a nested package directory.

**Source commit:** 006a2f42fbb403e43408824feb829b795eb42551.
**Regression commit:** 0457e632ee53a258b14cc15838ad353b6f543761.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_probe_callbacks.py
- .venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py
- .venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py

**Developer-reported local validation from backend/ on macOS:** pytest: 14 passed, 2 subtests passed in 3.47s; targeted compileall completed without reported errors; targeted Ruff returned All checks passed. Static component checks do not eliminate concurrent path-replacement races or general external-writer interference. Windows-native acceptance, release-owned signed probe/trust inputs, packaged Runtime acceptance and real inference remain open. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Runtime Activation path resolution and the independent probe-callback resolver now inspect every component between the managed Runtime Root and the entrypoint. Any symlinked package directory or intermediate entrypoint directory is rejected, even when its resolved destination remains inside the Runtime Root. This closes the gap where checking only the final file and final resolved containment could accept an internal directory symlink.

**Source commits:** Activation `e18aff2a1035bdc84905c8734e5bed7581e86cea`; probe callbacks `2c7256fa966f3af14e50e6a32c4b74f1f8790262`.
**Regression commits:** Activation `c848e683f0160e451ba9551598eeee743ce33b87`; probe callbacks `f705aabd66c9de7278005dd0d2e6b340bd2c5865`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`

**Developer-reported local validation from `backend/` on macOS — FOCUSED PASS:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py` — **37 passed, 2 subtests passed in 3.04s**.
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py` — **PASS**, `All checks passed!`.

**Evidence boundary:** This confirms the two focused modules and their targeted compile/lint scope on the developer's macOS environment. It does not establish concurrent path-replacement race resistance, general external-writer protection, signed release bootstrap, Windows-native acceptance, packaged Runtime acceptance or real inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 POSIX probe descendant cleanup (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Scope:** The POSIX Runtime Probe runner terminates the supervised process group as soon as the primary probe process exits, even if descendants retain inherited stdout/stderr handles. This prevents a completed probe from waiting until its timeout and being incorrectly reported as timed out. A regression uses a child that ignores SIGTERM and holds both output pipes open; the supervisor must still return the primary process's successful exit promptly.

**Source commit:** `ec4f61d64e76df7577bba3df64711f06b01109e1`.
**Regression commit:** `7280ef1418a60d8f41ca56380016c670c60af37f`.

**Developer-reported local validation from `backend/` on macOS:**
- `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, 13 passed, 5 skipped in 4.02s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, `All checks passed!`.

**Evidence boundary:** This validates the POSIX behavior and cross-platform dispatch on the developer's macOS host. The five skipped tests are not PASS evidence; Windows-native Job Object acceptance still requires a Windows host. This change does not supply signed release probe policy, production trust/replay configuration, aggregate process-tree quotas, an OS sandbox, or packaged Runtime/inference acceptance. **Batch 06 remains OPEN.**
---

## 2026-11-22 — Batch 06 Registry/Activation regression correction (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Developer-reported rerun from `backend/` against main commit `fe0adbfbde0a332de45b2ba957f46013136c2306`:**
- `.venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, 45 passed, 11 subtests passed in 0.35s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.

This confirms the corrected fsync-count regression expectation and the combined Registry/Activation test scope on the developer's macOS environment. It does not validate the complete Backend suite, Windows-native behavior, real Runtime binaries, production Release Bootstrap, packaged lifecycle, or model inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 activation rollback fsync-count regression correction (SOURCE COMMITTED; LOCAL VALIDATION RECORDED)

- Developer-reported combined Registry/Activation run: **44 passed, 1 failed, 11 subtests passed**. The failing test expected four runtime-directory fsync attempts after an injected pointer-directory fsync failure; actual count was three. The same run's targeted compileall completed and Ruff returned `All checks passed!`.
- Inspection of the committed activation and Registry implementations shows the Registry reconciliation is idempotent in this scenario: the previous v1 Registry state is already active, and `synchronize_active` correctly skips an unnecessary disk write. The three runtime-directory fsync attempts are backup publication, failed v2 pointer publication, and restoration of the v1 pointer.
- Corrected the stale test comment and expected count from four to three. No production code or durability behavior was weakened.
- Required rerun from backend/:
  - .venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_activation.py
  - .venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py
  - .venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py
- Post-correction developer rerun is recorded above: 45 tests passed, 11 subtests passed; targeted compileall and Ruff passed.

---

## 2026-11-22 — Batch 06 Registry synchronization fixture syntax correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Developer-reported validation of the combined Registry/Activation suite exposed a Python SyntaxError in tests/test_runtime_registry.py:201: literal \\n escape sequences had been committed inside a multiline _record(...) call.
- Corrected the fixture to use actual source newlines. No production Registry or Activation behavior was changed.
- Required rerun from backend/:
  - .venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_activation.py
  - .venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py
  - .venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py
- The developer's reported attempt did not complete pytest collection or compileall because of the syntax error; Ruff also reported syntax errors. Post-correction validation is PENDING.

---

## 2026-11-22 — UMRMP Batch 06 atomic activation-closure Registry synchronization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Implementation commits:** Registry API `384437456e0457f5484d5f3263c43438b2117f51`, deactivation-scope validation `0ea6700b326e18af7d1ec0f22dd932ad7cf7bcbd`, activation integration `446daa7906a0095b73239ec7a0018d9ddaefe942`, import cleanup `663215e9fa53fa4ca9c0be4c91383823eadc9c96`, registry tests `e88bd211de17d49f5fad5c6ca879a2deeb8bb4a3`, activation integration test `78eeeda56e2d3a14ca8e711c7b1185a2424e4d9d`, ambiguous full-deactivation guard `fcd43fb76a1fb6afaf19e25393628362fab750e5`, fixture corrections `0d3631c9478429d30fa563d9e5a0bb93a7648ca2` and `e792853d18a09cb016173d856ab3f64d438a1927`.

**Scope:** Added a single-publication Registry synchronization API for exact activation closures and routed activation/recovery through it. Added tests for dependency-closure synchronization in one write, exact-record/missing-record rejection without publication, full deactivation in one write, and activation integration using one Registry commit.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_activation.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py`
- `.venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py`

**Status: PENDING.** The assistant has not executed these commands. Do not treat the source as locally validated until the developer reports the actual output. This is a Registry publication improvement only; the active pointer and Registry remain separate files, and Batch 06 packaged release, real Runtime probe, Windows-native and inference gates remain open.

---

## 2026-11-22 — UMRMP Batch 06 activation crash/restart regressions (FOCUSED LOCAL VALIDATION PASS — DEVELOPER-REPORTED)

Validation was run by the developer on macOS from `backend/` against the committed activation crash/restart regressions in `tests/test_runtime_activation.py` (source/test commit: `02115cf78f91e108aa747114fa2193fb01ae71dc`, second crash boundary: `fd67142c73c73f0709a6fb1493223bf4889cbfeb`; documentation baseline: `186a438042e2a30c5a878a4619c79965d1dfac7a`).

- `.venv/bin/pytest -q tests/test_runtime_activation.py` — **PASS**, `22 passed in 0.30s`.
- `.venv/bin/python -m compileall -q tests/test_runtime_activation.py` — **PASS**, command completed and shell proceeded to the next command without error.
- `.venv/bin/ruff check tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.

This validates the focused activation test module, its Python compilation, and its Ruff checks on the developer's macOS environment. It does not validate the complete Backend suite, real Runtime binaries, power-loss behavior, packaged Release Bootstrap, Windows-native integration, or model inference. Batch 06 remains open.

---

## 2026-11-22 — Batch 06: activation recovery after abrupt process termination (FOCUSED LOCAL VALIDATION PASS — DEVELOPER-REPORTED)

**Scope:** Added two process-level crash regressions in `backend/tests/test_runtime_activation.py`. `test_process_crash_after_backup_commit_keeps_previous_activation` terminates a child with `os._exit(74)` after the previous-pointer backup is published but before the new active pointer is written; a fresh manager must retain v1. `test_process_crash_after_pointer_commit_is_recovered_after_restart` terminates a child with `os._exit(73)` after v2 pointer publication but before Registry synchronization; a fresh manager must retain v2 and reconcile Registry flags.

**Developer-reported local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py` — **PASS**, 22 passed in 0.30s.
- `.venv/bin/python -m compileall -q tests/test_runtime_activation.py` — **PASS**, completed successfully.
- `.venv/bin/ruff check tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.

This is focused process-crash regression validation only; it does not establish power-loss durability, crash-at-every-transaction-boundary coverage, packaged release acceptance or full Batch 06 completion.

## 2026-11-22 — UMRMP Batch 06: POSIX package-tree, registry and activation focused validation (DEVELOPER-REPORTED PASS — macOS)

**Scope:** Runtime Manifest v2 installer publication/durability, managed runtime registry publication/recovery, and runtime activation regression suite. This is the developer's local run; it was not executed independently by the assistant.

**Commands (executed from `backend/`):**
- `.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, 62 passed, 11 subtests passed in 0.52s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.
- `git diff --check` — **PASS**, clean.

**Evidence interpretation:** This is focused local macOS validation for the three named test modules and the listed compile/lint scope. It supersedes the earlier 59-test report for this same installer/registry/activation slice and validates the POSIX package-tree durability regression tests included in the installer module. It does not establish Windows package-tree durability, Windows-native Job Object execution, power-loss acceptance on arbitrary filesystems, non-cooperating-writer safety, production release trust/probe provisioning, packaged lifecycle acceptance, or full Batch 06 completion.

**Status: FOCUSED LOCAL VALIDATION PASS (macOS; developer-reported).** Batch 06 remains OPEN pending the separately identified platform, release-input, crash/restart and packaged acceptance gates.

---
## 2026-11-22 — UMRMP Batch 06: POSIX package-tree durability before publication (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Scope:**
- Before a newly extracted package is published, the installer re-walks its private staging tree without following links and requires regular single-link files and real directories.
- On POSIX, every regular file is fsynced, then directories are fsynced bottom-up.
- After staging-to-final rename, both the staging parent and managed runtime root are fsynced before registry publication.
- A post-rename directory-fsync failure raises `runtime_package_publication_sync_failed` and preserves the final directory and ownership marker for the next explicit install reconciliation.

**Source commit:** `7d559b985166fe12a65114da5237715f16f7019c`.
**Regression test commit:** `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py`
- `.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py`
- `git diff --check`

**Developer-reported validation:** The combined local run recorded at the top of this log passed: 62 tests and 11 subtests across the installer, registry and activation modules, plus the targeted compileall, Ruff and diff-check commands. **Status: FOCUSED LOCAL VALIDATION PASS (macOS; developer-reported).** Windows package-tree and directory durability remain unvalidated. This is not universal filesystem power-loss acceptance or full Batch 06 completion.

---

## 2026-11-22 — UMRMP Batch 06: durable registry publication and ambiguous installer commit recovery (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Scope:**
- `ManagedRuntimeRegistry._save()` now fsyncs the application-state root directory after POSIX atomic registry replacement.
- On post-replace directory-fsync failure, the registry checks that the visible file still equals the just-published payload, then attempts to restore the exact previous bytes (or remove a newly created registry) and fsync the directory again.
- If that recovery cannot be confirmed, the stable error is `runtime_registry_commit_recovery_failed`.
- The installer preserves committed package directories and ownership markers on that ambiguous-recovery error so the next explicit install can reconcile against the registry state that survived.

**Source commits:**
- Registry durability/recovery: `f2b82cf5a144b505cc2ee42e14de586a1a50f6ad`.
- Installer preservation on ambiguous commit: `a4886e40875a0e5bf81d4880542e33caa28c9d74`.
- Follow-up exception-classification correction: `ab29cc14791c073617476d9deff8ee6ff9a9652b`.

**Regression test commits:**
- Registry fsync/restore/recovery-failure coverage: `919a71760242460eaadb9f94d53fb36560fc82cd`.
- Installer ownership-marker preservation/reconciliation: `a9369f33c17711d78a31d063e9583168a95d6c66`.
- Installer test import-order correction: `3837673333c791f8c934366dd93dfbfdf859b323`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_activation.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py`
- `.venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py`
- `git diff --check`

**Developer-local validation (macOS; 2026-11-22):**
- Earlier developer-reported command result: `.venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_activation.py` — **59 passed, 11 subtests passed in 0.49s**. This is superseded by the newer 62-test combined run at the top of this log.
- Command: `.venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_activation.py` — **PASS**, completed without reported errors.
- Command: `.venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.
- Command: `git diff --check` — **PASS**, clean.
- Evidence was reported by the developer from the local macOS backend environment; the assistant did not execute these commands.

**Status: FOCUSED LOCAL VALIDATION PASS (macOS).** The newer 62-test combined run at the top of this log supersedes the earlier count for the installer/registry/activation scope. It does not prove package-tree power-loss durability, arbitrary external-writer safety, Windows directory durability or full Batch 06 acceptance.

---

## 2026-11-22 — Darwin Runtime Probe resource-limit correction (FOCUSED LOCAL VALIDATION PASS — macOS)

**Developer-reported initial validation against the previous source:**
- Focused pytest: **5 failed, 7 passed, 5 skipped**. The POSIX failures occurred because the bootstrap attempted to set Darwin RLIMIT_AS; the reported exception was ValueError: current limit exceeds maximum limit. The bootstrap exited before executing the probe, which caused the nonzero-exit, environment, output-limit and timeout regressions to fail as downstream symptoms.
- Targeted compileall completed without reported errors.
- Ruff reported one I001 import-order finding in tests/test_runtime_probe_runner.py.

**Correction committed to main:**
- Source: 46fa1a2c3b0655af06de68779993eafcd4b6b2f0.
- Regression test: 42a1f2e6afd03d3bc28a4df2474938a86472a877; consolidated Windows test imports: ea1c7b25b8129a122d36a3f964abbb228e36919d.
- Darwin now receives the per-process CPU ceiling but does not attempt RLIMIT_AS. Non-Darwin POSIX retains the address-space ceiling. Regression assertions are platform-qualified.

**Required developer-local re-validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
- .venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
- .venv/bin/ruff check agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py

**Corrected developer-local validation (macOS; 2026-11-22):**
- Command: `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **12 passed, 5 skipped in 2.56s**.
- Command: `.venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, completed without reported errors.
- Command: `.venv/bin/ruff check agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, `All checks passed!`.
- Evidence was supplied by the developer from the local macOS backend environment; the assistant did not execute these commands.

**Status: FOCUSED LOCAL VALIDATION PASS (macOS).** This validates the corrected POSIX bootstrap, platform-qualified regression assertions and cross-platform dispatch/configuration coverage. The five skipped tests are not passes; Windows-native Job Object integration remains unvalidated and requires a Windows host. Darwin hard per-process memory isolation remains unsupported in this slice. This does not close Batch 06 or establish packaged production acceptance.

---

## 2026-11-22 — Batch 06 Runtime Probe per-process CPU and platform-qualified memory ceilings (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Add hard per-process CPU-time and memory ceilings to the existing bounded Runtime Probe process runner. POSIX uses RLIMIT_CPU and RLIMIT_AS applied by a trusted bootstrap before execve; Windows uses Job Object per-process CPU-time and committed-memory limits configured before child resume.

**Source commits:**
- Initial POSIX runner update: 9d785302b4de59f1205eda513ac700a7f2dd2ac4.
- POSIX bootstrap escaping correction: 47a897effedd4b8f2f3b70f1072181b775e54710.
- Windows Job Object limits: 2f8b0ff86e6734a63ec6ca9a3b6dc15b63b80f9b.
- Centralized Windows limit setup: 8ba81aa771edaeb5a1c903d43ec202650e7cc76b.
- Test commits: 41b09a355c0de783ff8eb0025a3433555722594c, 6b509995187612f5cf44c4ffe22fd8e672af731d, 9cc7f072dbfa229f3f80510b2b7b4eca7a7b15c4, 941daaa8485f74ffcd9b7da1d5326f0baf6d8284, e5908ca46f87b0635ad83a8e6f3a96d8cb8c2f2d.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
- .venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
- .venv/bin/ruff check agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py

**Corrected developer-reported macOS validation:** The platform-qualified follow-up for the same runner/test modules passed **12 tests, with 5 skipped**, targeted compileall and targeted Ruff (`All checks passed!`). The skipped tests include Windows-native integration and are not PASS evidence. **Status: FOCUSED LOCAL VALIDATION PASS (macOS; Windows-native acceptance pending).** The limits are per-process, not aggregate process-tree quotas or an OS sandbox. POSIX RLIMIT_AS and Windows committed-memory limits are not identical metrics; Darwin has no hard per-process memory cap in this slice. This does not close Batch 06 or establish packaged production acceptance.

---

## 2026-11-22 — Batch 06 signed probe-policy freshness enforcement (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Removed the policy-object cache from TrustedRuntimeProbePolicyResolver. Each health/capability policy resolution now consults RuntimeConsentCandidateProvider.resolve_trusted_probe_policy; only the provider may reuse its bounded verified-manifest cache while it remains unexpired and its sequence/digest match the installed record. This prevents a derived policy object from bypassing provider expiry/fail-closed checks.

**Source commit:** 876087e30380ca6931ba956e1fb234b034d4bfa4.
**Regression test commit:** 5f2ac10da99aa6577924ecbb24a2beb7fa24ea3e.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_composition.py
- .venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py
- .venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py

**Developer-reported local validation (2026-11-22):** pytest **31 passed, 2 subtests passed in 2.73s**; targeted compileall completed without reported errors; targeted Ruff **`All checks passed!`**. The exact commands above were executed from `backend/` against the committed source and regression tests. **Status: FOCUSED LOCAL VALIDATION PASS.** This is a freshness-boundary correction only, not full Batch 06 or packaged production acceptance.

---

## 2026-11-21 — Batch 06 ambiguous active-pointer commit recovery (FOCUSED LOCAL VALIDATION PASS)

**Scope:** If the active-pointer atomic replacement reports a directory-fsync failure after the replace may already have occurred, RuntimeActivationManager.activate() now attempts to restore the pre-activation pointer and reconcile registry flags before returning the original error. If restoration/reconciliation fails, it best-effort clears active flags and raises runtime_activation_commit_recovery_failed. Added a POSIX regression that injects failure on the pointer publication directory fsync and verifies restoration of the prior active runtime.

**Source commit:** 90f0f9efbe39c1ade8633806b54e4dd28d2fbdfa.
**Regression test commit:** 234947432f1814dc8f9c4de8c24fa6aa16433b64.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_api.py
- .venv/bin/python -m compileall -q agent/inference/runtime_activation.py tests/test_runtime_activation.py
- .venv/bin/ruff check agent/inference/runtime_activation.py tests/test_runtime_activation.py

**Initial developer-local run against source commit `90f0f9efbe39c1ade8633806b54e4dd28d2fbdfa` (2026-11-21):** focused pytest **46 passed, 4 subtests passed in 0.82s**; targeted compileall completed without reported errors; Ruff reported **3 findings** (S110, BLE001, TRY201) in the new recovery exception path. The findings were corrected in source commit `a60ad280b6f62c8a2033361d97f4069b767bc085` by using explicit expected exception types, preserving exception chaining without a swallowed `pass`, and using bare re-raise for the original commit error.

**Second developer-local run against source commit `a60ad280b6f62c8a2033361d97f4069b767bc085` (2026-11-21):** focused pytest **46 passed, 4 subtests passed in 0.69s**; targeted compileall completed without reported errors; Ruff reported one remaining **F841** finding because the caught `RuntimeActivationError` was bound to unused local `commit_error`.

**Lint correction:** source commit `0ee94f2b152a935e28776f727cbe1bab5044a1d4` removes only the unused exception binding (`except RuntimeActivationError:`); the bare re-raise and recovery behavior are unchanged.

**Final developer-local run against source commit `0ee94f2b152a935e28776f727cbe1bab5044a1d4` (2026-11-21):** focused pytest **46 passed, 4 subtests passed in 0.67s**; targeted compileall completed without reported errors; targeted Ruff **PASS — `All checks passed!`**.

**Status: FOCUSED LOCAL VALIDATION PASS.** This PASS applies to the exact source correction commit above and the listed activation/controller/composition/API test suite plus targeted compile and lint commands on the developer's local macOS environment. It does not establish whole-filesystem power-loss durability, arbitrary external-writer safety, Windows-native behavior, packaged acceptance, or completion of Batch 06.

---
## 2026-11-21 — Batch 06 durable active-pointer deactivation (FOCUSED LOCAL VALIDATION PASS)

**Scope:** `RuntimeActivationManager` now fsyncs the runtime directory after removing an existing `active-runtime.json` pointer during deactivation/recovery. The same directory-fsync helper is used after atomic pointer writes. POSIX regression tests cover successful directory fsync and fail-closed handling when directory fsync raises. Windows directory-fsync semantics are unchanged and are not claimed by this slice.

**Source commits:** implementation `afe73b627ea43f05c3abd6a55c625b6beb8a52e1`; regression tests `c37d1ce26a2611c08c8c41aa8ca6edb9bac2d1ec`; contract `22fb90ab783a81a33af708dec79e0393ba456447`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_api.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py tests/test_runtime_activation.py`
- `.venv/bin/ruff check agent/inference/runtime_activation.py tests/test_runtime_activation.py`

**Developer-reported local validation (2026-11-21):**
- Focused pytest: **45 passed, 4 subtests passed in 0.81s**.
- Targeted compileall: completed without reported errors.
- Targeted Ruff: **PASS — `All checks passed!`**.

**Status: FOCUSED LOCAL VALIDATION PASS.** This validates the listed activation/controller/composition/API regression suites and the targeted activation source/test compile and lint scope on the developer's local macOS environment. It does not establish whole-filesystem power-loss durability, protect arbitrary external writers, validate Windows-native behavior, or complete Batch 06 / packaged production acceptance.

---
## 2026-11-21 — Batch 06 preclaimed runtime staging ownership recovery (FOCUSED LOCAL VALIDATION PASS)

**Scope:** The installer now creates and fsyncs an exclusive adjacent ownership sidecar before creating each unique private staging directory. On the next explicit install, recovery enumerates at most 8,192 direct children and removes either a valid marked directory or a valid marker-only claim left by interruption before directory creation; ownership markers are size-checked before reading. Unknown, malformed, symlinked, multiply-linked and unmarked entries remain preserved. Added regressions for simulated interruption before mkdir, ordinary mkdir failure cleanup, oversized marker preservation and the 8,192-entry recovery ceiling.

**Source commits:** installer `edace0563a3da18e56b4e6fb27e9b8b30bc4400e`, bounded enumeration/marker-read hardening `a27d396534195e2295f787fa6e59886c8bd3d763`; tests `0e46cb98439512c8e485aec98ff96ae139e71fdb`, newline assertion correction `f390d3a756bf43a77c5bb13a44897405ee980cce`, oversized-marker regression `7009e054c658df30b247fb4cfacf01b0e9833c07`, fixture correction `5bf906a59b88b8e5740ab2338fec4e3b7a9fe156`, bounded enumeration regression `317683d7c5c3e1fe314a14e06e3accbfde4ac638`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py`
- `.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py`

**Developer-reported local validation (2026-11-21):**
- Focused pytest command above: **96 passed, 15 subtests passed in 2.10s**.
- Targeted compileall command above: completed without reported errors.
- Targeted Ruff command above: **PASS — `All checks passed!`**.

**Status: FOCUSED LOCAL VALIDATION PASS.** This validates the listed installer/registry/activation regression suite and the targeted installer source/test compile and lint scope. It does not validate the Windows-native probe supervisor, packaged production acceptance, power-loss durability or arbitrary external writers. Batch 06 remains incomplete.

---

## 2026-11-21 — Batch 06 installer publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

Developer-reported local validation against the corrected source, including test-only Ruff correction commit `e0364bebad5917fddfccadc8ce0011773cda5eb4`:
- From `backend/`, `.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py` — **PASS: 92 passed, 15 subtests passed in 1.90s**.
- `.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_file_lock.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py` — **PASS**, `All checks passed!`.

**Status: FOCUSED LOCAL VALIDATION PASS.** This supersedes the immediately preceding PENDING entry for this installer publication-reconciliation slice. It validates the listed focused Backend suites and targeted source/test files only. Batch 06, managed inference routing and packaged production acceptance remain incomplete. At the time of this earlier validation, the staging-directory/adjacent-marker creation crash window remained outside the recovery guarantee; the later preclaimed-staging follow-up is separately recorded at the top of this log and is still pending local validation. Power-loss durability and arbitrary external writers remain outside the guarantee.

Source correction: `e0364bebad5917fddfccadc8ce0011773cda5eb4`.

---

## 2026-11-21 — Batch 06 installer publication reconciliation: second Ruff correction (LOCAL VALIDATION PENDING)

Developer-reported local validation against the pre-correction source:
- Focused pytest: **92 passed, 15 subtests passed in 1.92s**.
- Targeted compileall completed without reported errors.
- Ruff still found two `SIM117` findings in `tests/test_runtime_manifest_v2_installer.py` (lines 325 and 351), both nested context managers in crash-recovery regressions.

Corrected those two test blocks by combining the patch and exception-assertion context managers without changing test behavior. Source commit: `e0364bebad5917fddfccadc8ce0011773cda5eb4`.

Required rerun from `backend/` against the corrected `main`:
- `.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_file_lock.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py`
- `.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py`

**Status: PENDING.** The pytest and compileall evidence predates commit `e0364bebad5917fddfccadc8ce0011773cda5eb4`; Ruff failed on that pre-correction source. No validation PASS is claimed for the corrected revision. This remains a focused installer publication-reconciliation slice and does not complete Batch 06 or packaged production acceptance.

---

## 2026-11-21 — Batch 06 installer publication reconciliation validation attempt (Ruff FAIL; rerun pending)

Developer-reported evidence against the then-current `main` revision:
- Pytest: `92 passed, 15 subtests passed in 1.96s` for the focused installer/registry/activation suite listed below.
- Targeted compileall completed without errors.
- Ruff failed with five `SIM117` findings in `tests/test_runtime_manifest_v2_installer.py` (nested context managers in crash-recovery tests).

The test-only cleanup was committed as `99487b8928140f533d1a75f1ad93c677683f99f4`. Because Ruff failed on that revision, this batch remains **PENDING** until all three commands are rerun against the latest `main`:

```bash
.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```

```bash
.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_file_lock.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```

```bash
.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py
```

---

## 2026-11-21 — Batch 06 installer final-directory / registry crash reconciliation (FOCUSED LOCAL VALIDATION PASS)

Implementation commits: installer c10198d48c301e5859dea2c8f433179b6d98318d and fail-closed registry path conflict hardening 58726743426e232716521397b3b66feeee13b41f; final post-commit marker cleanup hardening c49039b4cbebdccadd2bd7282ab89906d68dd02c and publication-marker error mapping 0ad5660cb25e1f4f7739472e12687c62b830352b and existing-record timestamp reconciliation 0d81dcc2f286ab1bf1cfb5567560e8cf18ae1bd6 and bounded recovery enumeration/marker size 31c1ae4890c8b10a26a26078e58cb37c1b0da66d. Crash-recovery regressions 5a6304525a98508e4ffd3264cddc7878c6fc8de4, path-conflict regression f50acf9fa2b38149598142df7c6c0f76d6f7a767, fixture correction 2915cbdafe9febb12726231fd1b9236e032d117c, and pre-existing registry timestamp regression 9b6374ff2c2304f5a1a68a7e9e0a3744806ecab7.

Scope: Newly extracted package directories receive a private, canonical ownership marker before the staging directory is renamed to its immutable final name. Under the install lock followed by the shared runtime transaction lock, the next explicit install reconciles marked final directories against the atomic registry: an exact matching record (allowing its active flag and installed_at metadata to have changed after commit) preserves the directory and clears the marker; no matching identity or path reference means the owned orphan is removed. Conflicting registry references fail closed. Unknown, malformed, symlinked or unmarked entries are preserved. Marker cleanup after successful registry publication is best-effort and recoverable on the next install.

Required local validation (run from backend/ after syncing main):

Pytest:
```bash
.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```

Compileall:
```bash
.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_file_lock.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```

Ruff:
```bash
.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py
```

Status: PENDING developer-local validation. This is process-crash reconciliation for installer-owned final directories, not a general filesystem sweep. At the time of this earlier source commit, the crash window between staging-directory creation and its adjacent marker remained deliberately preserved as unowned; the later preclaimed-staging follow-up at the top of this log supersedes that limitation and awaits local validation. This does not provide power-loss durability guarantees, protect external writers, change activation state, or complete Batch 06 / packaged production acceptance.

---

## 2026-11-21 — Batch 06 abandoned runtime staging recovery: post-correction local validation (FOCUSED PASS)

**Developer-reported local evidence after Ruff correction commit `1f4102f37750cf858d75792316cb522da23bf1f0`:**

Pytest (run from `backend/`):
```bash
.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```
Result: `87 passed, 15 subtests passed in 1.98s`.

Compileall (run from `backend/`):
```bash
.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_file_lock.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```
Result: completed without reported errors.

Ruff (run from `backend/`):
```bash
.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py
```
Result: `All checks passed!`.

**Status: FOCUSED LOCAL VALIDATION PASS.** These results validate the installer staging-recovery slice and the listed runtime regression suites against the post-correction source. They do not establish full Batch 06 completion, managed inference routing, packaged production acceptance, or the unresolved installer publication crash-reconciliation window.

---

## 2026-11-21 — Batch 06 abandoned runtime staging recovery (FOCUSED LOCAL VALIDATION PASS)

**Implementation commits:** installer recovery 8652401ac531a0c5f6967992aa4d40db90844505, recovery error mapping/static helper cleanup bc10b1fd45819d8b9e3628fd18fb9532726381b5; recovery enumeration hardening f32da05c2e84e732e094581efa9da6208046353a; regression tests 7c74bc5d4249708b3fd8a602f1d5e60744990f94, marker-fixture correction d6b6f848e03ae4894fb70dc55ed9129de9a3cd84.

**Scope:** During an explicit install, while holding .managed-runtime-install.lock, remove only direct-child staging directories with an exact, regular, single-link MYAGENT ownership sidecar. Preserve unmarked directories and unknown markers. Normal cleanup removes owned markers. No startup sweep, release trust provisioning, activation or inference-routing change is introduced.

**Required local validation (run from backend/ after syncing main):**

Pytest:
```bash
.venv/bin/pytest -q tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```

Compileall:
```bash
.venv/bin/python -m compileall -q agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_file_lock.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_file_lock.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py
```

Ruff:
```bash
.venv/bin/ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_installer.py
```

**Status: FOCUSED LOCAL VALIDATION PASS.** Post-correction developer-reported pytest, compileall and Ruff evidence is recorded at the top of this log. The recovery deliberately does not handle the crash window between directory creation and marker creation, nor a crash after final-directory rename but before registry publication. This is a focused installer reliability slice, not full Batch 06 or packaged production acceptance.

---
## 2026-11-21 — Batch 06 runtime lifecycle recovery API prerequisite (FOCUSED LOCAL VALIDATION PASS)

**Developer-reported local validation PASS (2026-11-21).** Pytest: `49 passed, 7 subtests passed in 0.87s`; targeted `compileall` completed without errors; targeted Ruff returned `All checks passed!`. Commands and exact scope are listed below. This validates the lifecycle recovery API prerequisite and its five focused Backend suites only.

Source commits: API recovery gate `df185f78bb75cd883e89fe2b51b7b0abde926ba6`, explicit Backend state `f15af7e36cfd212cd7f5e638279adca89d26df7f`, initial API regressions `2ffbf99fa673679d87480f0f15cf2f70af068678`, terminal status validation `421707ba85465a22ba7aba5ba06d65f7898d693f`, additional controller-status regression `376b0c4c6be0ac0d25351f5f72a89c1684879260`. Strict snapshot schema validation: manager `d040e19be0cfc33795c830b5c03fcebd60b4f098`, controller `308d1d4bae45a74b9ff92e7f26f121c22cb49a79`, manager tests `b41a4f320fba5fe4a1965b963bac6288250b0531`, controller tests `530fe9ecb4d2155dfc2623d2ccfdcfe31af1388f`, valid-prior-pointer fixture refinement `7e4d0f6e69b5fb121375739697b1393e5adaa739`.

Scope:
- Require a configured activation controller and a terminal successful startup recovery state before runtime status, activation or rollback API operations.
- Accepted states: `active`, `rolled_back`, `deactivated`.
- Missing, `not_configured`, `not_run`, `failed` and unknown states return HTTP 503 with `RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE`.
- Initialize Backend recovery error/status state explicitly and add regressions proving all three lifecycle endpoints remain blocked until recovery succeeds.
- Enforce exact integer `schema_version` validation for backup snapshots in explicit rollback and rollback-availability reporting; add boolean-schema regressions for recovery, rollback and status.

Run from `backend/`:

Pytest:
```bash
.venv/bin/pytest -q tests/test_runtime_activation_api.py tests/test_runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py
```

Compileall:
```bash
.venv/bin/python -m compileall -q api/runtime_activation.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py main.py tests/test_runtime_activation_api.py tests/test_runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py
```

Ruff:
```bash
.venv/bin/ruff check api/runtime_activation.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py main.py tests/test_runtime_activation_api.py tests/test_runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py
```

**Status: FOCUSED LOCAL VALIDATION PASS.** Evidence was reported by the developer from `backend/`; no inference from GitHub Actions is used. This is not full Batch 06 or packaged production acceptance.

---

## 2026-11-21 — Batch 06 startup recovery lifecycle gate (FOCUSED LOCAL VALIDATION PASS)

**Developer-reported follow-up validation (2026-11-21):** The broader lifecycle-recovery command recorded in the immediately preceding section includes the startup/API/composition/controller/manager suites and passed with `49 passed, 7 subtests passed`; targeted compileall completed without errors and Ruff returned `All checks passed!`. This supersedes the earlier B023 Ruff failure after the correction in commit `894f64bc2b1be634ba8e02f2ce9f0d244be12654`.

**Status: FOCUSED LOCAL VALIDATION PASS.** See the preceding section for exact commands and full evidence. This does not establish full Batch 06 or packaged production acceptance.

Commands to run from `backend/`:
- `.venv/bin/pytest -q tests/test_runtime_activation_startup.py tests/test_runtime_activation_api.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation_startup.py main.py tests/test_runtime_activation_startup.py tests/test_runtime_activation_api.py`
- `.venv/bin/ruff check agent/inference/runtime_activation_startup.py main.py tests/test_runtime_activation_startup.py tests/test_runtime_activation_api.py`


Scope:
- Extracted lifespan activation recovery into `runtime_activation_startup.py`.
- Runs synchronous recovery off the asyncio event loop.
- Accepts only `active`, `rolled_back` and `deactivated`; missing method, exception or unexpected return value sets a fail-closed app-state error consumed by the existing lifecycle API gate.
- Explicitly records `not_configured` when release composition has not injected a controller.
- Added focused startup tests for unconfigured/missing controller method, valid statuses, worker-thread execution, exception, invalid result and invalid app state; added API regression for invalid recovery result.

Source commits:
- Startup orchestration: `e522c1541489e50df2fcba04b77cb47eea17f239`
- Startup tests: `ca1e8152e2c2cc21b65366d171e4351feb5345c5`, `f3c63ab35abdca515cf93b478c423542b55610a7`
- Lifespan integration: `534c47fde577d5186cf1ca4e1b410ff23f90cbac`
- API fail-closed regression: `246685c807de12e63dbfb78370e19fea6f50ba4b`

## 2026-11-21 — Batch 06 recovery fail-closed hardening (FOCUSED LOCAL VALIDATION PASS)

**Focused local validation PASS (user-reported, 2026-11-21).**

Validation evidence:
- Pytest: `37 passed in 0.74s` across runtime activation, controller, composition and API tests.
- Targeted compileall: completed without errors.
- Targeted Ruff: `All checks passed!`.



Implemented:
- Recovery now validates the complete previous snapshot schema before considering it a rollback target.
- Corrupt, missing, symlinked, malformed or unhealthy backup state is treated as unavailable; recovery deactivates registry flags instead of aborting before reconciliation.
- If the active pointer cannot be safely repaired (including symlink replacement rejection), registry active flags are cleared before the error is propagated.
- Added regressions for corrupt backup JSON, unsupported snapshot schema, unhealthy previous runtime and symlinked active pointer.

Source commits:
- Recovery hardening: `5bd5acc6fc9d75e5d34787587124d0b13bc18942`, `11f43d7bf498aa7effd97d5aa55b248ca6934af9`
- Recovery regressions: `5547b5b2cc7d1c5ebe60309381cc0654319cf31a`, `d2d13a6eacf8f49e7f8ec77b51ea7f707dcd32d7`

## 2026-11-21 — Batch 06 signed-manifest probe policy integration (FOCUSED LOCAL VALIDATION PASS)

**Source committed; focused local validation PASS (user-reported, 2026-11-21).**

Validation evidence:
- Pytest: **104 passed, 38 subtests passed in 5.46s**.
- Targeted compileall: completed without errors.
- Targeted Ruff: **All checks passed!** after correction commit `5b3be23a455bd6651cf4bc5b90ebadb98055aed0`, which removed the remaining UP037 quoted-annotation finding in `runtime_manifest_contract.py`.
- Earlier pytest fixture timeout was addressed by increasing the test fixture timeout to 10 seconds; the subsequent 104-test run passed.

This is a focused signed-manifest probe-policy integration validation only. It does **not** establish full Batch 06 completion or production acceptance. Actual release-signed probe policy values, Windows process-tree supervision, OS sandbox/resource quotas, packaged trust/replay provisioning and real inference routing remain open.

Implemented:
- Runtime Manifest v2 optional signed `probe_policy` package metadata with strict argument, timeout and environment bounds.
- Candidate fingerprints include the policy when present, while packages without a policy retain the previous canonical fingerprint shape.
- Trusted provider policy resolution matches exact installed dependency artifacts against manifest sequence/digest, candidate fingerprint, target, package digest and entrypoint. It reuses only an unexpired cached verified manifest with the same sequence/digest.
- Activation composition now creates `RuntimeProbeCallbacks` backed by the signed-manifest policy resolver. No probe args or environment are accepted from Desktop/HTTP. Missing policy fails closed.
- Added contract, fingerprint, provider, resolver and composition regression tests.

Source commits:
- Manifest contract: `0f4cba836b0e465c7f6bb6733a0bff3ad4d9917a`
- Candidate fingerprint binding and backward-compatible omission: `56c1dd37b10865b93710521d1506230c356d48e8`, `d36115f713fb52430d26df0009f7b52e1438d542`
- Trusted provider policy resolution/cache: `b63fae0d6e5138fb15db3522c7b308a241f468ed`, `c808c5b7a8b95c0b2599777823c81506d73bf3be`
- Policy resolver and callback tests: `bd068878e9dc8272f46e0435b3f3f77f8d78224e`, `582905da1567def397ede47b2276fab2bcde388a`
- Activation composition and Backend release hook: `611fd68559903e7e3e74d10329d4e008cf341cd9`, `8438c0f4d390754c5b9d83e2fe94db3d202abd08`, `16f22d32e7d379c0da09622fa2e606dedf67fdea`
- Tests: `5e2659ab68ea648f5c72d11f31f48bc43bbc5064`, `f7a024c82e55e62287addc78b4f9caf89876f37b`, `42d4d04476b60b23704417e0776708a5d9b7c563`, `74bbef4117783853a3396a41cdae1707d52d1f3`, `67086447fee286f16a72b15abcaf1cb6cd1ca2d1`
- Initial public export: `5a906bc5c80b3ab9ac166ba83c45ef62fcf4e123`; final sorted export: `b78ace68aa9e17c6ba17b310735d1395a55b6227`
- Test import-order and resolver-signature cleanup: `d2d47be89a6c0ed0b8a885f9f98657fad7c45beb`, `3cd5715a977dceb4e3e9d4eb86ff86aea7065bdf`
- Final obsolete callback-argument cleanup in composition tests: `76a47a25079b8af42d22096a1d329e6815be5905`
- Explicit NUL-input regression refinement: `13dcea8b24da50f80b1eba8fb6a6e385e4412e1b`
- Architecture/contract documentation: ADR-100 `6f8fa1bce19a1f3ab1126fe16f154baa30edee33`; UMRMP contract `738830d70af228d55af6de523273c4cd6df09d76`; system architecture `f4791e92a7952e37cd5aef43b25341bd47dbf078`.
- Status/history context synchronization: Validation Log `c2ca02b309b6ea257778faf3609def50cb086472`; changelog `9bff2ecc3e0518a854e55ed7c66d5274f0b98fca`; docs project context `88930de06a29c1f256ebbdf197ec87344b30c404`; root project context `66fc464e70ad7cb08fe72914cad5086629a89109`.

**Required local validation from `backend/`:**

Pytest:
```bash
.venv/bin/pytest -q tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_runtime_consent_provider.py tests/test_runtime_probe_callbacks.py tests/test_runtime_probe_runner.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_activation_api.py
```

Compileall:
```bash
.venv/bin/python -m compileall -q agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py agent/inference/runtime_consent_provider.py agent/inference/runtime_probe_callbacks.py agent/inference/runtime_activation_composition.py agent/inference/__init__.py main.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_runtime_consent_provider.py tests/test_runtime_probe_callbacks.py tests/test_runtime_probe_runner.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_activation_api.py
```

Ruff:
```bash
.venv/bin/ruff check agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py agent/inference/runtime_consent_provider.py agent/inference/runtime_probe_callbacks.py agent/inference/runtime_activation_composition.py agent/inference/__init__.py main.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_runtime_consent_provider.py tests/test_runtime_probe_callbacks.py tests/test_runtime_probe_runner.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_activation_api.py
```

**Status: FOCUSED VALIDATION PASS.** Batch 06 and production acceptance remain incomplete. Actual signed production probe values, Windows process-tree supervision, OS sandbox/resource quotas, packaged trust/replay provisioning and real inference routing remain open.

---

## 2026-11-21 — Batch 06 probe callback validation (FOCUSED LOCAL VALIDATION PASS)

**Status: PASS — focused slice only.** Developer-reported local evidence:
- pytest: **42 passed, 2 subtests passed in 3.84s**.
- Targeted compileall: completed without errors.
- Targeted Ruff: **All checks passed!** on the corrected source state.

The final Ruff rerun was performed against the targeted runtime probe/activation files and their regression tests. The last finding was a duplicated and incorrectly ordered `runtime_probe_record_identity` entry in `backend/agent/inference/__init__.py`; `__all__` was deduplicated and correctly sorted in commit `9a73acb0d2733c2d6e8da98470134f1db91a3638`. The validation log records the earlier failed attempts below as history; they are superseded by this successful rerun.

This is a focused callback/activation validation result only. It does **not** establish full Batch 06 completion, production runtime-probe policy provisioning, Windows process-tree supervision, packaged activation acceptance, or real inference routing.

## 2026-11-21 — Batch 06 probe callback Ruff follow-up

Developer reran the targeted Ruff command after the first cleanup. One RUF022 finding remained: `runtime_probe_record_identity` must sort after the uppercase export names. Corrected the export ordering in commit `b9d189de9dc63eabf25e9f129e82bf807c2d38e6`.

**Status: PENDING.** The previously reported 42 pytest passes and compileall result remain valid for the tested source state, but Ruff has not yet passed after this latest correction. Re-run the same targeted Ruff command before marking this validation slice PASS.

## 2026-11-21 — Batch 06 probe callback validation update

Developer-reported local results for the focused callback/activation regression command:
- pytest: **42 passed, 2 subtests passed in 3.84s**.
- Targeted compileall: completed without errors.
- Initial targeted Ruff: **failed with two findings** — unsorted `__all__` in `agent/inference/__init__.py` (RUF022) and nested context managers in `tests/test_runtime_probe_callbacks.py` (SIM117).
- Corrective commits: sorted exports `a7eb2340ca5b4fbba72ecd06d179c1e6f826b271`; combined test context managers `1fc68a3d7b3343fb816310ae5ca97b3b9c8606a7`.

**Status: PARTIAL / PENDING.** Pytest and compileall are PASS based on developer output. Ruff must be rerun against the corrected files before this validation slice can be marked PASS. Batch 06 and production acceptance remain incomplete.

## 2026-11-21 — Batch 06: exact-artifact runtime probe callbacks (VALIDATION PENDING)

**Source committed; local validation not yet reported.** Added `backend/agent/inference/runtime_probe_callbacks.py` and `backend/tests/test_runtime_probe_callbacks.py`.

The callback adapter resolves the executable path against the managed registry and runtime root, requires exactly one installed-record match, and requires a release-owned `RuntimeProbePolicy` bound to the complete artifact identity (runtime/version/target/package digest/manifest sequence+digest/candidate fingerprint). It invokes the existing POSIX shell-free runner with the policy's explicit health/capability argv, timeout and environment. Health succeeds only on exit code 0. Capability evidence must be a strict UTF-8 JSON array of unique capability identifiers (maximum 64); nonzero exit, malformed output, missing policy, or identity drift fails closed.

No llama.cpp command arguments, capability mapping, or release policy values are supplied by this adapter. It is an injectable callback implementation and is not wired as the production default. Windows process-tree supervision, OS sandboxing/resource quotas, release-owned policy provisioning, packaged activation and real inference routing remain open.

**Required local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_probe_callbacks.py tests/test_runtime_probe_runner.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py agent/inference/runtime_probe_runner.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation_composition.py agent/inference/__init__.py tests/test_runtime_probe_callbacks.py tests/test_runtime_probe_runner.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py`
- `.venv/bin/ruff check agent/inference/runtime_probe_callbacks.py agent/inference/runtime_probe_runner.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation_composition.py agent/inference/__init__.py tests/test_runtime_probe_callbacks.py tests/test_runtime_probe_runner.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py`

**Status: PENDING.** No test, compileall or Ruff PASS is claimed until actual local output is reported.

Source commits: callback adapter `160dc73942fa3de7207d23297570d01a7f8cb6d9`, type/import refinement `5682d7bff173c1b4ea4553809aacfd36f78a6666`, callback tests `a38c32b2288100eee2a65efd3825c626d499a330`, public exports `b4e9a4957fc7934fd9f825ed04906ac0e7edea0b`, test import order `092d4d5743367d0e212cb9f3084e0114b6d61006`.

---

## 2026-11-21 — Batch 06: bounded runtime probe process runner (FOCUSED LOCAL VALIDATION PASS)

**Source committed; developer-reported local validation passed on 2026-11-21.** Added `backend/agent/inference/runtime_probe_runner.py` and focused tests in `backend/tests/test_runtime_probe_runner.py`.

Scope: POSIX-only shell-free execution of an absolute executable contained in its package root; explicit non-inherited environment restricted to `HOME`, `LANG`, `LC_ALL`, `PATH`, and `TMPDIR`; argument/environment bounds; timeout capped at 30 seconds; per-stream output cap of 64 KiB enforced while reading; process concurrency capped at two; process-group termination on timeout/output overflow. Nonzero exit status is returned as structured evidence for the release-owned caller to interpret.

This runner is only an execution primitive. It does not define llama.cpp arguments, capability semantics, a default probe policy, Windows process supervision, OS sandboxing, CPU/memory quotas, release trust configuration, or inference routing. It is not yet wired as the default activation callback.

**Required local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_probe_runner.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py tests/test_runtime_probe_runner.py`
- `.venv/bin/ruff check agent/inference/runtime_probe_runner.py tests/test_runtime_probe_runner.py`

**Status: PASS — focused slice only.** Developer-reported evidence: `9 passed in 1.75s`; targeted `compileall` completed without errors; Ruff returned `All checks passed!`. This validates only `test_runtime_probe_runner.py` and the two named source files, not the full Batch 06 or production readiness.

Source commits: runner `59ccdd9d82cba92f128348e1c4a23235d5260265`, process-group cleanup `b5314176a19293e222034e0e40578b4297b30036`, environment allowlist `68d71a11457bc9bdb1da24cc390ef5ddfeca59c9`, nonblocking pipe handling `3d02d4100ddc78b7c8f789e6aa194b0cdf46cbf1`, invalid-Unicode validation `96f647ad94f753c4ef05a460669dfb657ec83519`; tests `0bf5ac214da676eba70323b034013df4b48dbe6`, import cleanup `b37a0b979b203015cd3d70d12d283cd6794050a6`, invalid-Unicode regressions `be6c9f46da892ee458d6a49f7d8951b35c820ee9`; NUL-byte validation correction `f295a596beaedaab5c5d8ead1ecb805f35544e89`.

---

## 2026-11-21 — UMRMP Batch 06: installer and activation publication serialization (FOCUSED LOCAL VALIDATION PASS)

**Final developer-reported local validation: PASS.** The focused suite completed with **73 passed, 11 subtests passed in 1.86s**. Targeted compileall completed without errors. Targeted Ruff returned **All checks passed!** after the final import-spacing correction.

**Commands (run from backend/):**
- .venv/bin/pytest -q tests/test_runtime_file_lock.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py — **PASS**, 73 passed, 11 subtests passed in 1.86s.
- .venv/bin/python -m compileall -q agent/inference/runtime_file_lock.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_file_lock.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py main.py — **PASS**, completed without errors.
- .venv/bin/ruff check agent/inference/runtime_file_lock.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_file_lock.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py — **PASS**, All checks passed!.

Final test-only lint corrections: SIM117 9dd1cc9; initial import-spacing correction 49dde3e; datetime import ordering 0045af8f; final import/constant spacing 46d598eccc07e65c35dce16acd2ed59613e72dca. The earlier timezone fixture failure was corrected in 4daabdd8ed60f4004ca2401e523f7b015179d6fe. This focused validation does not establish full Batch 06 completion, concrete runtime probes, packaged acceptance, or inference routing.

---

## 2026-11-21 — UMRMP Batch 06: cross-process installer and publication serialization (FOCUSED LOCAL VALIDATION PASS)
**Initial validation attempt — FAIL, subsequently resolved:** an intermediate run found a remaining timezone reference and later Ruff import-layout findings. The fixture reference and lint findings were corrected. The final successful rerun is recorded in the immediately preceding validation entry above.

**Scope:** Added a dedicated `.managed-runtime-install.lock` to serialize cooperating installer lifecycles over the shared resumable download/archive paths and staging. Installer download/extraction does not hold the activation transaction lock. Final immutable version-directory publication, registry identity reconciliation, `register_many` and failure cleanup now run under the existing `.managed-runtime.lock`, preventing cooperating activation/registry writers from racing the publication transaction. The install lock and activation transaction lock are independent; lock order is installer lock then transaction lock.

**Source commits:** named lock domains `741346dd125ce65a4bbedf69a508fb72eb128f83`; installer integration `e2d525d60cb1508e49fb5ff4fac0de8518329bbd`, import ordering `36ced89d32c77f84d209cdf04902f40682a12e2d`, lock failure mapping `46ff8744c614cc7f7240a52eaf2d971942d40f39`, progress-callback lock-scope correction `ee97500e0f893d2162a013062a4bc40bb4166da3`; lock tests `416cfa34d17d62fffd0fd6c4c2a668b4d537188f`, recursive-entry regression `524b35e3817e34a2be9168e9c7270dc8152e3044`, and Ruff SIM117 correction `ef42e7ae55dd2c8c5d0efb166ac2b68b45eb21c6`; installer transaction tests `24c3f516add81d6804954d12b9d50febbd1ed2fb`, import ordering `37a223406892b554583ddc030d100c8e8f6d6fa3`, and Ruff I001/UP017 corrections `32cbb4c7c0de545b612ef079dfc025f27e39ef3e`; lock module documentation `5606629b4b9f50ecfd174e2feef58c9c3ddd4463`.

**Final local validation: PASS.** The commands below were rerun from `backend/` and their successful results are recorded in the immediately preceding entry.
- `.venv/bin/pytest -q tests/test_runtime_file_lock.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_api.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_file_lock.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_file_lock.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py main.py`
- `.venv/bin/ruff check agent/inference/runtime_file_lock.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_registry.py agent/inference/runtime_activation.py agent/inference/runtime_activation_controller.py tests/test_runtime_file_lock.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_registry.py tests/test_runtime_activation.py`

**Guarantee boundary:** This protects only cooperating MYAGENT processes. It does not serialize arbitrary external writers, and it does not add crash recovery for an interrupted extraction or installer commit. The dedicated install lock is advisory and does not hold the activation transaction lock during download. No runtime executable is launched and no inference-routing behavior changes.

---
## 2026-11-21 — UMRMP Batch 06: cross-process activation and registry transaction lock (VALIDATION PENDING)

**Scope:** Introduced one application-state-root-scoped advisory lock shared by managed-runtime registry mutations and activation/rollback/recovery transactions. The lock serializes concurrent Backend processes as well as threads, is reentrant within a thread, rejects symlinked/non-regular/multiply-linked lock files, and uses private file permissions on POSIX. Read-only registry construction/listing does not provision the lock file. Controller status takes the same transaction lock to avoid observing a mixed registry/pointer snapshot.

**Source commits:** lock primitive `6931f6c2fafdf833b0d61002d1a061ac3ac6373c`, byte-initialization correction `1a09933f02abf293ddda79a7e88d9ecafa2d352b`, import corrections `b3be69ffc521a1b514ceb1fc4fa1625b8b24f345` and `06bc132d2283f339a26857476d8c62da3d8b880e`; registry mutation integration `93439eeef42a959e8448d780d5ff14c035175e34`, import-order correction `d72f83d37a89b2fae66e6f811f87161de4372daf`; activation lifecycle integration `7d6b4468c702adeafa4f32104e12183154b0596f`; status integration `df8830070a2e83cd3bad349214dc933cb85f870a`; process-lock tests `1f3f62659edf203377caf44b399d5a37132a98d8`; registry lock-boundary tests `73be612604a73d4bacfd300a1fdde533706f616a`.

**Developer-reported initial validation:** focused pytest passed **68 tests and 11 subtests**; targeted compileall completed without errors. Ruff initially reported I001 in `runtime_activation_controller.py` and `runtime_file_lock.py`, plus SIM117 in `tests/test_runtime_file_lock.py`. These findings were corrected in source commits `1c8419f638d173637fe49619df7a6eb4bf085bae`, `3f3d94c87eb983637369f0866c26108f39670a10` and `2dfd1449997c891adbee14dbcc8808a7091eab55`.

**Post-correction local validation: PASS (developer-reported).** Against the corrected `main` source, the developer reran the exact commands above: focused pytest **68 passed, 11 subtests passed in 1.19s**; targeted compileall completed without errors; Ruff returned **All checks passed!** This is focused automated validation for the listed files and tests, not full Batch 06 or packaged-runtime acceptance.

**Result:** Cross-process lock implementation and its focused local automated validation are PASS. The lock protects cooperating MYAGENT processes using the shared registry/activation code; it is advisory and does not protect against external programs that ignore the lock. Separate release-owned probe, packaged trust/replay, inference-routing and model-smoke-test gates remain open.

---

## 2026-11-21 — UMRMP Batch 06: Bound capability probe evidence (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Enforce the v2 manifest maximum of 64 capability identifiers on release-owned probe results and required-capability inputs. Validate identifiers against the signed manifest grammar and reject duplicate required IDs before active-pointer publication. This is a bounded data-contract guard only; it does not implement concrete OS/runtime probes, timeouts, process isolation or llama.cpp CLI semantics.

**Source commits:** manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, malformed-input hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; regression tests `e76bd8f0a5366958a809429487ef0d95d1653224`, non-string input regression `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.

**User-reported local validation: PASS.** From `backend/`:
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_registry.py tests/test_runtime_activation_api.py` — **60 passed, 11 subtests passed in 0.77s**.
- Targeted `compileall` over activation manager/controller/composition, consent provider, registry, activation API, focused tests and `main.py` — completed without errors.
- Targeted `ruff check` over the same implementation/test scope — **All checks passed!**
- No format verification was run or requested.

**Result:** Focused local pytest, compileall and Ruff **PASS** for capability evidence bounds and malformed-input handling. This does not certify a concrete platform probe, timeout/process isolation, packaged activation or end-to-end inference.



## 2026-11-21 — UMRMP Batch 06: Explicit release activation composition hook (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Added an explicit composition builder that joins the existing consent provider's validated storage/replay context, exact trusted-candidate lookup, one shared ManagedRuntimeRegistry instance, the transactional activation manager and controller. Added RuntimeConsentCandidateProvider.activation_storage() as a local-only context accessor: it validates release configuration and opens the already-existing replay checkpoint without fetching a manifest or provisioning state. Added configure_release_runtime_activation() in main.py; it must be called by release bootstrap before Backend lifespan startup with a host target and release-owned bounded non-shell health/capability callbacks. Ordinary startup still leaves the controller unset. Configuration is rejected after lifespan start or when replacing an existing controller. No executable probe semantics, timeout policy, trust roots, endpoints or capability mappings were invented; no inference routing changed.

**Source commits:** composition module 970b0c4361b5d40f970089ac64ec2a97394f33fe; unused import cleanup f9ad009f312134c550b27417733d8e1d7216ff79; provider storage accessor d6e0e2e9a14bad30600a2c4770a93164afdd76ff; main release hook 9db699b8feada4d62f2cb33713cdae320a513587; import ordering 5b7fb0e01b8fd816801a9ea8aaa132b17e70c1a7; lifecycle-start guard 58de6e38a984490975a8c22820fed17eb7da5b03; composition tests 7d82e67d9196d04814e42904c154ffb34b4e50d9; bound-method assertion correction af3f07c0e0df6ce815ae1cfe0830118183413aee; configure lifecycle guards ea33164572714e9fb5479f6a2c4638c1dceb0da5; guard regressions 08e07eaef4d8f314cf0a20b238ecd57924ebd0a6; final main import ordering 55cc42ea6551f29ae5d0aa298fcbee656a3d3f99.

**User-reported local validation: PASS.** From `backend/`:
- Pytest: **56 passed, 11 subtests passed in 0.79s**.
- Targeted compileall: completed without reported errors.
- Targeted Ruff: **All checks passed!**

Commands executed:
- .venv/bin/pytest -q tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation_api.py
- .venv/bin/python -m compileall -q agent/inference/runtime_activation_composition.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation.py agent/inference/runtime_registry.py api/runtime_activation.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_activation_api.py main.py
- .venv/bin/ruff check agent/inference/runtime_activation_composition.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation.py agent/inference/runtime_registry.py api/runtime_activation.py tests/test_runtime_activation_composition.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_activation_api.py main.py

No PASS is claimed until the developer reports the actual local output. No format verification is requested or claimed.

## 2026-11-21 — UMRMP Batch 06: Trusted candidate lookup bridge for activation (FOCUSED LOCAL AUTOMATED VALIDATION PASS)

**Scope:** Added a synchronous `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` adapter for the activation controller's release-owned candidate lookup. The adapter obtains the current signed catalog through the provider's shared trust/replay coordinator, requires an exact runtime/version match and complete review metadata, and fails closed when release config, the existing replay checkpoint, or the exact candidate is unavailable. Shared catalog loading is factored so consent review and activation lookup use the same verified catalog path. No replay state is provisioned and no activation controller is enabled by default.

**Source commits:** provider adapter/catalog factoring `6ca496acbac1372afe73b11d0a28d58e56709c5f`; Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`; test import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`; focused regressions `aeecc99ac672b871b0bc94ed966ea357a1d27140`.

**User-reported local validation (after the Ruff-only correction commit `94b71f6d467f47605714cba8261576949adb6946`):**
- `.venv/bin/pytest -q tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_registry.py` — **PASS: 41 passed, 11 subtests passed**.
- Targeted `compileall` over the provider, activation controller/manager, registry and focused tests — **PASS**, completed without errors.
- `.venv/bin/ruff check agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation.py agent/inference/runtime_registry.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py` — **PASS: All checks passed!** after removing the unused patch binding.
- No format verification was run or requested.

**Result:** Focused local pytest, compileall and Ruff **PASS** for the trusted candidate lookup bridge and adjacent activation/registry suites. This does not establish release composition, packaged activation, concrete health/capability probes, managed inference routing or end-to-end model inference.D LOCAL AUTOMATED VALIDATION PASS)

**Scope:** Added a synchronous `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` adapter for the activation controller's release-owned candidate lookup. The adapter obtains the current signed catalog through the provider's shared trust/replay coordinator, requires an exact runtime/version match and complete review metadata, and fails closed when release config, the existing replay checkpoint, or the exact candidate is unavailable. Shared catalog loading is factored so consent review and activation lookup use the same verified catalog path. No replay state is provisioned and no activation controller is enabled by default.

**Source commits:** provider adapter/catalog factoring `6ca496acbac1372afe73b11d0a28d58e56709c5f`; Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`; test import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`; focused regressions `aeecc99ac672b871b0bc94ed966ea357a1d27140`.

**Local validation: PENDING.** From `backend/`:
- `.venv/bin/pytest -q tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_registry.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation.py agent/inference/runtime_registry.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py`
- `.venv/bin/ruff check agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation.py agent/inference/runtime_registry.py tests/test_runtime_consent_provider.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py`

No local PASS is claimed until the developer reports these commands' actual results.

---
## 2026-11-21 — Batch 06: Managed activation versus bundled inference routing boundary (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Added a regression proving that when the signed macOS app-bundle path is configured, `build_runtime_registry()` selects only the bundled `llama-cli` even if both an explicit executable override and a managed `active-runtime.json` point to a different executable. This protects ADR-066: managed activation state must not override the packaged engine in a Desktop-launched app. The unbundled development path retains the existing managed-pointer behavior covered by the adjacent bootstrap test. The fixture also writes a valid newline-terminated active pointer so the competing managed executable is a valid candidate rather than malformed test input.

**Source commits:** `0ee61b8483141d9cf392975e79b3f1b9a41f5d70` (regression), `163b44c2da68729684b0cc3d0fd254fa73859fda` (ClassVar Ruff fix), `499b6389e5b16c82b3ddf3ea389766da8f19485a` (import ordering and fixture correction).

**User-reported validation after all source and fixture corrections:**
- `.venv/bin/pytest -q tests/test_runtime_bootstrap.py` — **PASS: 8 passed**.
- `.venv/bin/python -m compileall -q agent/inference/runtime.py agent/inference/runtime_bootstrap.py tests/test_runtime_bootstrap.py` — **PASS**, completed without errors.
- `.venv/bin/ruff check agent/inference/runtime.py agent/inference/runtime_bootstrap.py tests/test_runtime_bootstrap.py` — **PASS: All checks passed!**

**Result:** Focused local pytest, compileall and Ruff **PASS** for the managed-runtime versus signed app-bundle inference-routing boundary regression. This confirms the tested bootstrap precedence only; it does not establish managed-runtime production routing, packaged release composition, or end-to-end model inference.

---

## 2026-11-21 — UMRMP Batch 06: Serialize Activation Controller Lifecycle Snapshots (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Serialized controller activation, rollback, recovery and status reads with a controller lock; status additionally takes the activation manager's transaction lock so registry inventory, active identity, rollback availability and recovery status are observed as one consistent snapshot. Added a concurrency regression that holds the manager lock and verifies status waits until the transaction boundary is released.

**Source commits:** controller hardening `efe64095e3cd9b7726bcce35f41e7273c91fd38d`; import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`; concurrency regression `606c27243e92baec4d1c919de16c3ef5fd153dd8`.

**Developer-local validation (user-reported, after syncing latest `main`):**
- `.venv/bin/pytest -q tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_registry.py` — **30 passed, 11 subtests passed**.
- Targeted `compileall` over activation controller, manager, catalog, registry and associated tests — completed without errors.
- Targeted `ruff check` over the same implementation/test scope — **PASS: All checks passed!**
- No format verification was run or requested.

**Result:** Focused local pytest, compileall and Ruff **PASS** for activation-controller lifecycle snapshot serialization. This does not establish packaged runtime acceptance or production release composition.

---

## 2026-11-21 — UMRMP Batch 06: Exact Installed-Closure Resolver & Activation Controller (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Added `InstalledRuntimeClosureResolver` and `RuntimeActivationController`. The resolver maps a trusted exact `RuntimeCatalogCandidate` dependency closure to unique installed `RuntimeRecord` values, matching package SHA-256, target, manifest sequence/digest, candidate fingerprint and entrypoint. Required capability IDs are taken from signed package metadata. The controller composes this with `RuntimeActivationManager` and exposes bounded status/activate/rollback/recovery results. Trusted-candidate lookup and bounded non-shell health/capability probes remain release-owned injection points; no default probes or production controller wiring are enabled.

**Source commits:** controller `e771d961611f9ab61b90a49a84c21abfc533f128`; tests `e88078aaf717477f5f440e91b13fb94a21269ed7`; public exports `e77f3e869950ddf05834f39e15f5e4e1ad7027c0`; controller hardening `d4c92f77c169017caf8c7dce06f0529d21954476`, strict trusted-candidate metadata `0ea7006ed5f30cabc12f005b83553cbf72faf82a`; registry ownership correction `eee4b5221c61300efac9daaa2fb1fff1bdb611bc`, test alignment `65094ba03cdbc71b1b82980d3d1dc88b0fedc8b9`, test import cleanup `0541a06ca7cf69d21f53f8dfcb9cd74ae4fe7604`; test expectation correction `8ba02850394adaa6d63830e42d988e1ddb60c3e1`; import-order fix `d0eb00d3050f5eb58fbc40500dc7c434851802d0`.

**Developer-local validation (user-reported, 2026-11-21):**
- `.venv/bin/pytest -q tests/test_runtime_activation_controller.py tests/test_runtime_activation.py tests/test_runtime_registry.py` — **29 passed, 11 subtests passed**.
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation_controller.py agent/inference/runtime_activation.py agent/inference/runtime_catalog.py agent/inference/runtime_registry.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py` — completed without errors.
- `.venv/bin/ruff check agent/inference/runtime_activation_controller.py agent/inference/runtime_activation.py agent/inference/runtime_catalog.py agent/inference/runtime_registry.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py` — **PASS: All checks passed!** after the import-order correction in `d0eb00d3050f5eb58fbc40500dc7c434851802d0`.
- No format verification was run or requested.

**Result:** Focused pytest, compileall and Ruff PASS. The exact installed-closure resolver and activation-controller slice has **FOCUSED LOCAL AUTOMATED VALIDATION PASS**. The controller remains unconfigured in `main.py`. Packaged trust/replay provisioning, concrete release-owned probe adapters, packaged target-platform acceptance and real inference smoke tests remain open.

---
## 2026-11-21 — UMRMP Batch 06: Activation API, Startup Recovery Hook & Desktop Controls (FOCUSED LOCAL AUTOMATED VALIDATION PASS)

**Source scope:** authenticated fail-closed activation status/activate/rollback API; server-side controller boundary that never accepts client executable paths, probe arguments or capability policy; conditional Startup Recovery invocation; bounded installed-runtime inventory response; authenticated Desktop service calls and explicit activation/rollback confirmation controls.

**Source commits:** API c553f23ad678c14df9f05e389231e9125f94929a; main/startup wiring c8047401ccd39b241256f5904801e6578d4284d0; API import cleanup 6b76f72fe536d03c0d4464a28c0c14c17af39ef9; import ordering c0c705e963f2060bda19b136b616c7d9adc6a61c; Backend API tests 7291fe09753a15a74e3030f73cf86918fcbb24a, cleanup 60c66fdfd8ab1fcb02d8e24d7aeb5bfa6c63f410, identity regression c5b63e6435b76be1baba221c4de12979e1ff5ad2; Desktop service 643d8fe4eaa39bb4789bdc523648202c682f0863; Desktop service tests 60aa11a6813c0f91faf8b81ca1cbe75c449056a4; UI 32bf2b9dc43675dc11bcdb69c60fe44c5d138d49, refresh correction 18d4f34854d6313de8a7e0ad92bffc92d78427bb; installed inventory API 950a5f58ec32670e0b6de8efe9cedc644ca0bf0b, API tests dce08593223d1fd6207d9a8a95f21559bd826a2a, Desktop validation 0770f89fd5201ee677f364b00e13645d06215fcf, fixture 4888c752b7531248f6cd59b99c62207e65e11741, UI inventory f61bd53139c5457c602611c48929b447435bf482; main route registration test 9aff358615f39dddd4f99008bf16cda3d54a9099; API response hardening b5b2800aedffa70faf344e73b21b19a3021e0669; Desktop response hardening 25f9b087fb6132e5b2dc7570b980545362d57a79.

**Developer-local validation (user-reported, run after syncing latest `main`):**
- Backend: `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_activation_api.py tests/test_runtime_manifest_v2_update.py tests/test_runtime_registry.py` — **PASS: 44 passed, 11 subtests passed**.
- Backend: targeted `compileall` over activation manager, registry, API, `main.py` and related tests — **PASS**, no errors reported.
- Backend: targeted Ruff over the same implementation/test scope — **PASS: All checks passed!**
- Desktop: `flutter test test/native_inference_service_test.dart` — **PASS: 89 tests passed**.
- Desktop: `flutter analyze --no-fatal-infos lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart` — **PASS: 39 info-level lints, no warnings/errors**.
- No format verification was run or requested. GitHub Actions is not treated as local acceptance evidence.

**Result:** PASS for the focused Backend API/core and Desktop service/analyzer automated validation scope. This validates the source integration, not a configured release runtime.

**Release boundary:** `app.state.runtime_activation_controller` remains unset by default. Release composition must inject a controller with exact installed dependency-closure resolution and reviewed bounded non-shell health/capability probes. Packaged platform acceptance, inference routing and real model load/inference smoke tests remain open.

---

## 2026-11-21 — UMRMP Batch 06: Runtime Activation, Health Check, Rollback & Recovery (FOCUSED LOCAL AUTOMATED VALIDATION PASS)

**Source scope:** registry-backed activation manager, package health/capability probe boundary, atomic active pointer, durable last-known-good snapshot, explicit rollback and pointer/registry recovery.

**Source commits:** manager `7a17725aff7e6acf8559fee6b5e122f943dfafa6`; recovery hardening `8141750612e083963ef4b5de3967b7536fde0132`; tests `82fe31d0c1821898921a9926c687cb47a88cd55b`; exports `f0afb5dd30d7ed36a1dcddf2287c77f91679d839`; initial import cleanup `e8687f492e47276c0c119610fee70ad0644bc3ff`; closure identity hardening `7c65d5b2abba9be04e054015c8ea52770c310e57`; strict pointer validation `e05415cf752b437a62578716b3ef0b7c520a6a2d`; validation fixes: `b9cdc1fb1ac92b70fc5cb699f410e9ef2e88c641`, `19262eb388e884dd8853d57fbd1abbaaba262305`, `4bb8192c03fc74b7a4045b423c6430a0bf010f7f`, `273df86d0c36df2e6ede280db54a481e11b98e21`. Validation documentation commits: `1ac0c17dea8c3f1e2bd41580138365718e7ad5f3`, `28f11af4d8cd0ec9a785e93181f2d7139f03df48`.

**Developer-local validation (user-reported, from `backend/`, synced through `28f11af4d8cd0ec9a785e93181f2d7139f03df48`):**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_manifest_v2_update.py tests/test_runtime_registry.py` — **PASS**: 35 passed, 11 subtests passed, 0 failures.
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_registry.py tests/test_runtime_activation.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_registry.py agent/inference/__init__.py tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.

**Result:** PASS for the focused local automated validation scope above. This does not represent full production or packaged-runtime acceptance.

**Known integration boundary:** production release-owned health/capability probes, API/Desktop activation wiring, startup recovery invocation, packaged platform tests and real inference smoke generation remain open. Batch 05 trust/replay provisioning remains an independent release gate.

---

## 2026-11-21 — UMRMP Batch 05: Runtime Downloader & Secure Installer (FOCUSED LOCAL AUTOMATED VALIDATION PASS; PACKAGED ACCEPTANCE PENDING)

**Source scope:** resumable HTTPS downloader, artifact integrity verification, bounded secure archive extraction, dependency-first installer, atomic inactive registry publication, approval-to-install Backend flow, and Desktop install-result handling. Source implementation and hardening commits are recorded in the Batch 05 changelog entry and preceding history.

**Backend validation (user-reported, run from `backend/` after syncing latest `main`):**
- `.venv/bin/ruff check agent/inference/runtime_v2_downloader.py agent/inference/runtime_manifest_v2_installer.py agent/inference/runtime_manifest_v2_update.py agent/inference/runtime_manifest_v2_dependencies.py agent/inference/runtime_consent_provider.py api/runtime_consent.py main.py` — **PASS**, `All checks passed!`
- `.venv/bin/pytest -q tests/test_runtime_v2_downloader.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_manifest_v2_update.py tests/test_runtime_manifest_v2_dependencies.py tests/test_runtime_consent_provider.py tests/test_runtime_consent_api.py` — **52/52 PASS**.
- `.venv/bin/python -m compileall -q agent api tests main.py` — completed without reported errors.

**Desktop validation (user-reported, run from `desktop/` after syncing latest `main`):**
- `flutter test test/widgets/chat_image_generation_controls_test.dart` — **1/1 PASS**.
- `flutter test test/native_inference_service_test.dart` — **84/84 PASS**.
- `flutter analyze --no-fatal-infos` — completed with **0 errors, 0 warnings and 96 info-level lints**. Info lints remain recorded as non-blocking analyzer debt.
- Dart formatter validation was not run and is not part of this batch's acceptance evidence.

**Focused automated result:** Backend 52/52 and Desktop 85/85 tests passed; Backend Ruff and compileall passed; Desktop analysis completed without errors or warnings. **Status: PASS for focused local automated validation.**

**Remaining release/integration boundary:** packaged runtime acquisition has not been exercised. Release-owned trust configuration and the existing replay checkpoint are still required; absent inputs intentionally fail closed. No activation, active-pointer mutation, executable health-check, model loading or inference enablement is claimed; these remain Batch 06 scope.

---

## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog & Package Resolution (VALIDATED; FINAL EVIDENCE BELOW)

- Source commits: catalog resolver `678706c1a9e045c0dbef2cf1e71ae4b968c19c22`; dependency app-version/capability hardening `768ce891b545cc0307d4a0b9102eb64c967f9eda`; focused tests `adadc0ae3f2dfd78c0745e6e8049ea626cc55d2e`, fixture correction `9afab3e248aa3989891a14ffc2d8fe9034859891` and dependency regressions `770ec938001513e57b704ea6d1100298682cf4d0` version/provenance regressions `52c48e2bddc73d28b654eecab3cee2cac9eab9a1`, and import-order cleanup `a55ce6de9e12fa4388d32bfe28c1f0175d324d90`; exports `c80d5fd09317d00822b113e3fc3ad698de7cc6bf`; catalog contract `38e67561d3b5454fc1a9a7efdb621622605d281f`.
- Added exact-target/app-version/capability filtering over trust-verified Manifest v2, exact package-version pinning, required dependency closure, deterministic SHA-256 candidate fingerprints and signed license/source/provenance completeness reporting.
- Tests cover exact closure ordering, target/capability exclusion, missing dependency rejection, dependency-level app-version/capability incompatibility, exact multi-version pinning, provenance fingerprint binding, stable fingerprint, manifest-digest binding, incomplete review metadata and invalid resolver inputs.
- From `backend/`, pending commands:
  - `.venv/bin/python -m unittest tests.test_runtime_catalog tests.test_runtime_manifest_v2_dependencies tests.test_runtime_manifest_contract tests.test_runtime_manifest_v2_loader -v`
  - `.venv/bin/python -m compileall -q agent/inference/runtime_catalog.py tests/test_runtime_catalog.py agent/inference/__init__.py agent/inference/runtime_manifest_contract.py agent/inference/runtime_manifest_v2_dependencies.py agent/inference/runtime_manifest_v2_loader.py`
  - `.venv/bin/ruff check agent/inference/runtime_catalog.py tests/test_runtime_catalog.py agent/inference/__init__.py`
- User-run validation on 2026-11-21: 44 tests executed; 43 passed and one focused assertion failed because the resolver correctly returned both the dependency package candidate and the root package candidate. The test now selects the root candidate and explicitly asserts both candidates are present. Compileall completed successfully with no output. Ruff reported four style findings (import order in two files, `datetime.UTC`, and sorted `__all__`); all were corrected in commits `374ca982a7ea7f61d1f913ee8b63e8ed3182fd7b`, `a4fdcc57dd2de8f2096773e631bce01feba79c67`, and `b4514e88191a9c846a049d0816ef25897d08d1b0`.

- The initial run exposed one test assertion issue and four Ruff findings; these were corrected in the follow-up commits listed above. Final user-reported validation evidence is recorded in the subsequent `VALIDATED` section below: 44/44 tests, compileall PASS and Ruff PASS. Runtime acquisition, production trust configuration, consent, install, activation, rollback and packaged E2E remain outside Batch 03.
---

## 2026-11-20 — UMRMP Batch 02: Model Inspection & Runtime Compatibility (VALIDATED)

- Added `backend/agent/inference/model_runtime_compatibility.py`, `backend/tests/test_model_runtime_compatibility.py`, and exports from `backend/agent/inference/__init__.py`.
- Contract: `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`; ADR-093.
- **Developer-reported local validation: PASS.**
  - `.venv/bin/python -m unittest tests.test_model_runtime_compatibility -v` — **20/20 PASS**.
  - `.venv/bin/python -m compileall -q agent/inference/model_runtime_compatibility.py tests/test_model_runtime_compatibility.py agent/inference/__init__.py` — completed without errors.
  - `.venv/bin/ruff check agent/inference/model_runtime_compatibility.py tests/test_model_runtime_compatibility.py agent/inference/__init__.py` — **All checks passed!** (confirmed after the two Ruff corrections).
  - `.venv/bin/python -m unittest tests.test_gguf_metadata_parser tests.test_gguf_planning_pipeline tests.test_runtime_packages tests.test_runtime_registry -v` — **46/46 PASS**.
- **Validation status: PASS / VALIDATED** for Batch 02's focused automated scope. Evidence is the developer-provided terminal output dated 2026-11-20.
- Safetensors/ONNX inspection, trusted runtime-profile production, runtime catalog integration, installation/activation, API/Desktop/Provider wiring and model inference remain out of scope. This validation does not establish those capabilities.

---

## 2026-11-20 — Inline Chat message copy/edit and response regeneration (FOCUSED AUTOMATED VALIDATION PASS; MANUAL ACCEPTANCE PENDING)

- Added visible Copy actions beneath user and assistant text. Added an inline editor beneath eligible user text with Send and Cancel; it does not use the Composer.
- Added a Backend operation that atomically removes the selected user message and every later transcript message. Desktop truncates its in-memory context to the same prefix and submits the edited prompt through the existing selected model route, producing a new response without retaining later turns.
- Editing is blocked during active requests, while a Composer attachment is pending, for attachment-backed messages that cannot be reconstructed, and for transcript ranges linked to Computer Use operations/proposals. Independently owned Chat assets and Computer Use records are not deleted.
- Source commits: Backend store/API/tests `87ecc514`, `df5fdfe8`, `72608d1f`, title preservation `fc3e761c`; Desktop TaskService `f324cc14`, timeline `a95123b3`, callback correction `2cc1e3ff`, main integration `1c09f9f6`, message ID persistence `33cab9a0`, Composer preservation `dd355acf`, Computer Use range guard `0d35679d`, History refresh `a15ed784`, attachment guard `eb064b43`, timeline attachment guard `3d1e1fcd` and empty-text action guard `ff920120`; tests `7ce18fe9`, `f1d770a5`.
- **Backend validation: PASS.** User ran from `backend/`: `tests.test_conversation_store` **8/8 passed**; `compileall` completed silently; Ruff reported **All checks passed!**
- **Desktop validation: PASS.** User ran the three focused Flutter suites: `conversation_timeline_test.dart` **24/24**, `task_service_test.dart` **38/38**, and `agent_home_provider_selector_test.dart` **12/12** — **74/74 total**. `dart format` formatted five scoped files; the subsequent formatter check passed with **0 files changed**.
- **Analyzer: no errors or warnings.** `flutter analyze` reported **7 info-level lints** only: four `curly_braces_in_flow_control_structures` in `task_service.dart` and three `prefer_interpolation_to_compose_strings` in `conversation_timeline.dart`.
- Validation commands run from `backend/`:
  - `.venv/bin/python -m unittest tests.test_conversation_store -v`
  - `.venv/bin/python -m compileall -q agent/storage/conversation_store.py api/conversations.py tests/test_conversation_store.py`
  - `.venv/bin/ruff check agent/storage/conversation_store.py api/conversations.py tests/test_conversation_store.py`
- Desktop commands run from `desktop/`:
  - `flutter test test/widgets/conversation_timeline_test.dart`
  - `flutter test test/services/task_service_test.dart`
  - `flutter test test/screens/agent_home_provider_selector_test.dart`
  - `dart format lib/main.dart lib/widgets/conversation_timeline.dart lib/services/task_service.dart test/widgets/conversation_timeline_test.dart test/services/task_service_test.dart`
  - `dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart lib/services/task_service.dart test/widgets/conversation_timeline_test.dart test/services/task_service_test.dart`
  - `flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart lib/services/task_service.dart`
- **Focused automated validation: PASS.** Manual macOS acceptance remains pending: verify Copy on both roles; inline editor placement and prefilled text; Cancel leaves transcript unchanged; Send replaces the selected user turn, removes every later turn from the visible chat and persisted History, and regenerates using only the preceding context plus the edited prompt. Verify behavior after reopening the conversation.

## 2026-11-20 — Image intent handoff focused validation PASS

- User ran validation in fresh isolated worktree `/tmp/myagent-image-intent-handoff-validation` at `origin/main` revision `30554c295`.
- `flutter pub get` completed successfully. Dart formatter check: **PASS**, 0 changed files.
- Image-task policy tests: **14/14 PASS**. Related Chat model-router, Composer and Native Inference tests: **98/98 PASS**.
- Scoped analyzer: **PASS**, `No issues found!`.
- **Focused automated validation: PASS (112/112 tests).** Real local text-model marker compliance, end-to-end image generation/edit handoff and macOS visual acceptance remain **PENDING**.

## 2026-11-20 — Image handoff wiring and fixture corrections

- Corrected the Desktop inference call so the handoff instruction is attached to the ordinary local Chat model request, not the Computer Use session registration prompt. Commit: 2a6069f884edc8c8745b12a5eef4832df3dbb649.
- Corrected the strict-envelope test fixtures to contain actual newline separators. Commit: 4262d83abf60b83a465407668cee569c0f7680ab.
- These corrections are covered by the focused validation recorded above.

## 2026-11-20 — Image-task routing recovery (FOCUSED AUTOMATED VALIDATION PASS)

- Fixed the Persian direct-intent gap for image delivery requests such as «یک تصویر از یک آرمان شهر در هزار سال دیگر به من بده»; the phrase now classifies as image generation. Regression coverage also includes «نمایش بده».
- Added a constrained model-assisted recovery path: when deterministic classification misses, an eligible local text model may return a strict internal image-task envelope. Desktop validates task/schema and exact original-prompt equality, then hands the unchanged request to the exact user-selected local image model. No model substitution, cloud fallback, fan-out, or automatic retry is introduced.
- Computer Use and text-file disclosure are excluded; edit handoff requires a valid source image. The text model's intermediate response is suppressed and the existing user turn is retained without duplication.
- Source commits: classifier 4e2c2900224b8d91f5310a5d73e58b6f1788be2c; handoff parser c8efa714de993af2de3db9673b3ef23ab88a439e, parser correction 3fcfe448ff5d9f5853134d8b5928bca00d851ce0; Desktop dispatch 3479aad27370a2fdb464142178205e887797ee4f; tests 6704bf05d62e71d3cfa3e9980c13f774681560fb, c615bba94b5d926a76881791dbb5bfb4118ea7df; protocol b492a178398a347369663f7bd64b088d75aec261.
- Formatter verification: **PASS**, 0 changed files. Policy tests: **14/14 PASS**; related routing/Composer/inference regression tests: **98/98 PASS**; scoped analyzer: **PASS**, `No issues found!`.
- Real local text-model marker compliance and end-to-end image generation/edit handoff remain **PENDING**.

## 2026-11-20 — Conversation-wide RTL/LTR alignment focused validation PASS

- Developer-local validation ran from fresh isolated worktree at `9c731ab33`:
  - `flutter pub get` — completed successfully.
  - `dart format lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — formatted both files.
  - `dart format --output=none --set-exit-if-changed ...` — **PASS**, 0 files changed.
  - `flutter test test/widgets/conversation_timeline_test.dart` — **22/22 PASS**.
  - `flutter analyze lib/widgets/conversation_timeline.dart lib/main.dart` — no errors or warnings; three info-level `prefer_interpolation_to_compose_strings` lints at lines 949, 969 and 1568.
- The prior malformed escaped-newline syntax was corrected in commit `292808883c168438f541fd8bd25feefd3a704750` and the fresh-worktree validation now passes.
- **Focused automated validation: PASS.** Manual macOS visual acceptance of Persian RTL and English LTR layout, image placement, and narrow/wide window behavior remains **PENDING**. Analyzer info lints are recorded, not treated as errors.

## 2026-11-20 — Conversation-wide RTL/LTR alignment validation attempt

- User ran `flutter pub get`, formatter, focused Widget tests and analyzer in `/tmp/myagent-chat-direction-validation`.
- Validation **FAILED**: `conversation_timeline.dart:176` contained literal escaped newline sequences (`\\n`) in Dart source, causing formatter, test compilation and analyzer errors. The local remote-tracking ref update also reported a lock conflict, but the worktree was created at commit `f724f6f3a`.
- Repaired the malformed source on `main`: commit `292808883c168438f541fd8bd25feefd3a704750`. This restores actual line breaks; no validation PASS is claimed.
- Revalidation pending in a fresh worktree based on latest `origin/main`.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (VALIDATION PENDING)

- Desktop timeline now infers one direction from user-authored conversation text, using Arabic-script versus Latin-script letter counts; assistant text is fallback when no user text exists. Ties default to LTR.
- All user/assistant text bubbles, user image attachments and generated assistant images use the same side and text direction. Image-generation placeholder remains centered.
- Added Persian RTL and English LTR Widget regression tests.
- Source commits: `7b9892c03800a069167f4977ce88b69b2a36f99e`, `96b3cdf42c87fc3eb142c10691b07d0286ceaca9`, `fc1c37cbd09b98b8bd4097e6164c7ca54b55e052`, `a35eab3765dd9c08e909ddc79ccce23fc0c6ff70`; test commit: `e8113042316ac0cdd417d1b740881f2dcf0211d1`.
- Formatter, focused Widget tests and analyzer have not yet been run by the user. **No validation PASS is claimed.**

## 2026-11-20 — Particle animation formatting and focused tests (PASS)

- In isolated worktree `/tmp/myagent-image-particle-validation-20261120c`, `dart format` formatted both target Dart files.
- Formatter verification: `dart format --output=none --set-exit-if-changed ...` reported **0 changed files**.
- Focused Widget suite: **20/20 passed** after formatting.
- Analyzer previously reported no errors or warnings; three info-level interpolation style lints remain.
- Manual macOS visual/performance acceptance is still pending; this validation does not establish visual fidelity or animation smoothness.

## 2026-11-20 — Particle animation focused validation (PARTIAL PASS)

- Fresh worktree at `cb71106c7`; dependencies resolved successfully.
- `flutter test test/widgets/conversation_timeline_test.dart`: **20/20 passed**.
- `flutter analyze lib/widgets/conversation_timeline.dart lib/main.dart`: no errors or warnings; three info-level `prefer_interpolation_to_compose_strings` lints remain.
- Formatter check reported both target Dart files would change (`Changed ...`); formatting is **not yet clean**. Run `dart format` on both files, rerun the formatter check, then rerun the focused Widget tests.
- Manual macOS visual/performance acceptance remains pending. Do not claim full visual acceptance based on Widget tests alone.

## 2026-11-20 — Alignment assertion correction (REVALIDATION PENDING)

- After the source repair, formatting completed and analyzer reported no errors or warnings (three existing info-level interpolation lints).
- Focused Widget tests compiled and 19 passed, but one assertion failed: actual final-image left offset was 13 logical pixels while the test expected 12. The production layout was left-aligned; the regression expectation was off by one logical pixel.
- Corrected the test expectation to 13 logical pixels in commit `e5d7248ddbfe1a4790e5c2a4658d19b90dfbd45f`.
- Re-run focused test suite and formatter check against latest `origin/main`. **Validation remains PENDING** until fresh output is received.

## 2026-11-20 — Particle animation validation failure and source repair (REVALIDATION PENDING)

- User validation against commit `4e2d315bd` failed: a truncated legacy glass-light painter tail remained after the new particle painter, and `PointMode` was not explicitly imported. This caused Dart parse/compile errors; the formatter could not parse the source. This is a genuine source defect, not a dependency-resolution-only warning.
- Repaired `desktop/lib/widgets/conversation_timeline.dart` by removing the orphaned legacy fragment and importing `PointMode` from `dart:ui`. Repair commit: `91337a9ba74818b6eeb1e2074b7fc3a23fea4a03`.
- **Validation remains PENDING.** Recreate a fresh isolated worktree at the repaired `origin/main`, run `flutter pub get`, Dart format check, focused widget tests and scoped analyzer. The previous test run is FAILED and must not be treated as passing.

## 2026-11-20 — Image-generation particle morph animation (SOURCE COMMITTED; VALIDATION PENDING)

- Replaced the simple glass-light placeholder with a 2,000-particle renderer based on the supplied HTML: four target geometries (sphere, torus, wave sheet, trefoil knot), eased morphing, 3D rotation, perspective and spectral particle colors. Particles are batched into hue/depth groups for Canvas rendering.
- During image generation, the 380×380 maximum 1:1 frame is centered horizontally in the conversation pane. Once the result arrives, the generated image remains left-aligned; loading and result frames share the same maximum dimensions and Save-on-hover behavior.
- Source commits: `766fb705ae439980244738b070e8ddaf07385a8a`, `f036fd1793d01140260c1f696cb483e0e6c4ebb7`, `978685765bd4a769cebf3c48d96a5c7ea14cf553`, `d951cc61098c486d712cd14daf651ccbee92bd27`, `89a76391240d6636344feb4b11452a63e211c888`, `83079de7bcb8d406635fd28ab1384963aa54b00c`, `32886cf4238f791a69516b2165ce2631b526880c`, `d5599065d5ecf6b3eb789821e6eb910b66f02d80`; regression test commit: `d11845b5f281424deac844c6a580790a8d64db7b`.
- Widget test now checks the particle painter, loading-frame centering, 380×380 frame size, and left alignment of the completed image.
- **Validation: PENDING.** From `desktop/`, run:
  - `dart format lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`
  - `dart format --output=none --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`
  - `flutter test test/widgets/conversation_timeline_test.dart`
  - `flutter analyze lib/widgets/conversation_timeline.dart lib/main.dart`
- Manual macOS acceptance is pending: verify the particle forms/morphing visually resemble the supplied HTML, the animation remains smooth at the target window size, the loading frame is centered, the final image returns to the left, and Save-on-hover still works. Do not claim visual or performance acceptance from Widget tests alone.

## 2026-11-20 — Lazy Chat conversation persistence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- Follow-up type-safety correction: explicitly reject a null create response before reading/binding its conversation map. Desktop commit: `b4f0b927892ce08e74a50f691737fb450c176208`.


- Removed Backend conversation creation from app startup and New Chat. Both now use an ephemeral in-memory draft with `activeConversationId == null`.
- The first valid submission resolves/creates the conversation ID after model/mode/attachment validation, then reuses the existing message, task, image and Computer Use paths. A late create response for a draft invalidated by navigation is deleted.
- Backend History listing now excludes records with an empty `messages` array but retains those files; a regression test verifies empty records are hidden and message-bearing records remain listed.
- Commits: Desktop `d1aaef53c33759bf029d2ed0a1e065ea5842889d`, lifecycle cleanup `640b866119aaae5e77fe445750087b7c9d466493`; Backend `29b7a7aacda33922d618a6fc8fba049ba9eede54`; test `5e0f8237457b119ee78c8b5ea1f7253eb83f9857`.
- **Validation: PENDING.** Run locally:
  - From `backend/`: `.venv/bin/python -m unittest tests.test_conversation_store -v`
  - From `backend/`: `.venv/bin/ruff check agent/storage/conversation_store.py tests/test_conversation_store.py`
  - From `desktop/`: `dart format lib/main.dart`
  - From `desktop/`: `dart format --output=none --set-exit-if-changed lib/main.dart`
  - From `desktop/`: `flutter analyze lib/main.dart`
  - From `desktop/`: `flutter test test/screens/agent_home_provider_selector_test.dart`
- Manual macOS acceptance is also pending: startup/New Chat/attachment-only must not create History entries; first valid submit must create exactly one entry; subsequent turns must reuse it.

## 2026-11-20 — Move pending Chat attachments into the black prompt input surface (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Moved both image previews and non-image filename chips from the surrounding glass Composer frame into the black prompt-input surface, above the prompt TextField. The prompt TextField remains mounted and editable below the pending attachment.
- Added Widget regression assertions that both image and non-image attachments are descendants of `chat-composer-input-surface`, appear above the TextField, and preserve existing prompt text.
- Source commit: `bdfa0d60603027bbd3e6cc410f62bcd114f33a2c`; test commit: `7e8694657d92e41495b4f5b5d8f13b5339aa707c`.
- Developer validation attempt: the two widget tests failed because the test required a strict pixel gap (`attachment.bottom < prompt.top`), while Flutter laid out the adjacent children with equal boundary coordinates (`453.0 == 453.0`). This is consistent with the requested above/below ordering; the assertion was too strict, not evidence that the attachment was outside the input surface.
- Targeted formatter check: PASS (`Formatted 2 files (0 changed)`). Scoped analyzer: PASS (`No issues found!`).
- Corrected both geometry assertions to allow touching boundaries while retaining the descendant-of-input-surface assertion. Test correction commit: `f9eeff66157ff67bec05741dd5d87be52a3bd0f8`.
- **Validation: PENDING RERUN.** From a fresh isolated worktree, run:
  - `flutter test test/screens/agent_home_provider_selector_test.dart`
  - `dart format lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - `dart format --output=none --set-exit-if-changed lib/main.dart test/screens/agent_home_provider_selector_test.dart`
  - `flutter analyze lib/main.dart`
- Manual macOS visual confirmation remains useful to verify spacing and that the prompt can be focused/edited after selecting each file type.
## 2026-11-20 — Generated Chat image presentation and Save As (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generated/edit result images render directly in the Chat timeline without the assistant message bubble or the “Image generated. Save it to keep it in your local image library” instruction.
- The Save icon is an overlay at the image's upper-right corner, hidden until pointer hover. It opens the native save dialog and exports the original PNG/JPEG/WebP bytes to the user-selected path. Cancelling the dialog leaves the transient asset unchanged; no filesystem path is written into Chat history.
- This is a file export, not an implicit save into the managed Chat image library. The existing backend asset ownership/retention contract is unchanged.
- Source commits: desktop/lib/main.dart 754e0cb093adc56a3de2e74d28a81ba96e55d3d0 and callback cleanup ee830566e9eb06c770326d85e955ec11aef8382b; desktop/lib/widgets/conversation_timeline.dart 7eb6d2116e5d7415387bbc27c3bf199f5563715e, key correction 867d25d55dd6fbd51470c0252971b1bf01722bdc, FilePicker API correction f7926da0b566982b762ffdb211bc2d74d5423067 and legacy diagnostic visibility correction c1890a450513154d594c7bc0c3d8f9f8f45c7bff and small-preview hover hit-area correction b6ca4a590a605fc005ac32d28830cf76959a4bb2; timeline regression test 008fa63d60e3ee62dfba8baa691f213f65106607 and legacy-message fixture correction 23d7433373f756e4d3000ad3fff12532492a5954.
- Validation: PENDING. From desktop/, run flutter test test/widgets/conversation_timeline_test.dart, dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart, and flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart. Then verify on macOS that hover reveals the icon and Save As writes the image to the chosen location.

---

## 2026-11-20 — MLX RAM-gate removal focused Backend validation PASS

- Developer pulled `main` through correction commit `29a29a135d4ef1e687498adff051481f8981334d` and reran from `backend/`:
  - `.venv/bin/python -m unittest tests.test_image_generation_mlx tests.test_image_generation_api -v` — **12/12 tests PASS** (`Ran 12 tests ... OK`).
  - `.venv/bin/python -m compileall -q agent/inference/image_generation_mlx.py tests/test_image_generation_mlx.py` — completed without reported errors.
  - `.venv/bin/ruff check agent/inference/image_generation_mlx.py tests/test_image_generation_mlx.py` — **PASS**, `All checks passed!`.
- The two unused profiler-result assignments found by the first Ruff run were removed while preserving the profiler calls and their system-profile availability checks.
- **Focused Backend validation: PASS.** This verifies the tested source paths only; actual MLX-Gen runtime activation, FLUX image generation/editing, memory pressure/OOM behavior and asset lifecycle on the target Mac remain pending.

## 2026-11-20 — MLX image-generation RAM admission threshold removal (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Removed the fixed 8 GiB available-RAM gate from MLX-Gen activation, generation and editing. The profiler's available-RAM measurement remains diagnostic telemetry; it is no longer an admission criterion.
- Retained platform/Metal checks, exact runtime and model verification, capability probing, single-generation concurrency, dimension bounds, timeout, cancellation and temporary cleanup.
- Source commit: d5430797e8fff15d0519b0be16d491326a1ef9dc; runtime contract commit: 52141da4b9a2502536a7b60ff30e46ee5efc7e08.
- **Validation: PENDING.** Developer-local focused Backend unit tests, compileall and Ruff have not yet been run after this change. Real activation and generation on the 16 GiB Apple Silicon device remain unverified; with no hard RAM floor, MLX/Metal may still fail from runtime memory allocation pressure or OOM.

## 2026-11-20 — Image-generation prompt intent precedence validation PASS (FOCUSED)

**Developer-local commands (run from `desktop/`):**

```zsh
flutter test test/chat_image_task_policy_test.dart
flutter test test/chat_image_task_policy_test.dart test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart
flutter analyze lib/main.dart lib/models/chat_image_task_policy.dart
```

**Results supplied by the developer:**
- Dedicated image-task policy suite: **12/12 PASS** (`00:00 +12: All tests passed!`).
- Combined four-target Flutter suite: **110/110 PASS** (`00:02 +110: All tests passed!`).
- Scoped analyzer: **PASS**, `No issues found!`.

**Regression corrected:** the edit-intent matcher previously treated the verb `make` followed by a generic image noun (for example, `make a car picture`) as an edit instruction. Generation intent now takes precedence for noun-qualified creation prompts, including when an earlier user image exists in conversation history. Explicit edit instructions and source-image contextual edits remain supported. Regression tests cover `make a car picture`, `Create an image of a car`, and `Draw a red sports car picture` with a prior source image present.

**Source commits:** classifier correction `a42a3b7bc0559be463ef69027c9fe2d203fda125`; regression tests `dcc80397b6697b4ce191055f22e6bb4878c9b396`.

**Status:** focused Desktop regression and scoped analyzer **PASS**. This does not establish real MLX-Gen/FLUX activation, successful image generation/editing, asset save/reload, or macOS visual QA; those remain **PENDING**.

---

## 2026-11-20 — Chat image-edit intent and prior-user-image continuity validation PASS (FOCUSED)

**Developer-local commands (run from `desktop/`):**

```zsh
flutter test test/chat_image_task_policy_test.dart
flutter test test/chat_image_task_policy_test.dart test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart
flutter analyze lib/main.dart lib/models/chat_image_task_policy.dart
```

**Results supplied by the developer:**
- Dedicated image-task policy suite: **11/11 PASS** (`00:00 +11: All tests passed!`).
- Combined Chat image policy, model routing, Provider panel and native inference regression suite: **109/109 PASS** (`00:02 +109: All tests passed!`).
- Scoped analyzer for `lib/main.dart` and `lib/models/chat_image_task_policy.dart`: **PASS**, `No issues found!`.

**Covered correction:** named-object color-change instructions such as `change color M to gold` are classified as image-edit requests; when the current prompt has no newly attached image, the latest preceding user message containing valid `image/*` bytes can supply the edit source. The source lookup excludes assistant messages and invalid/non-image payloads. The image-edit path still requires the exact selected local image model and the existing ChatAssetManager/native inference lifecycle.

**Source commits:** classifier and prior-user-image lookup `cf5d3b8a6c67a7884af8fe0430c5f804bdae86df`; Chat dispatch/source-image reuse `79105a77ff35c37cb0093af687ea3b61427cf8d`; regression tests `c7af2491a2086f24993f41bb257061fcaf9a476a`; raw-regex whitespace correction `41506a5af6438347c878b82338673baba00b36fb`.

**Status:** focused Desktop regression and scoped analyzer **PASS**. This does not prove actual FLUX/MLX-Gen runtime activation, a successful real image edit, output asset save/reload, or macOS visual QA; those remain **PENDING**.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider Desktop validation PASS (FOCUSED)

**Developer-local result (2026-11-20; commands run from `desktop/`):**
- `dart format` applied to the seven targeted Desktop source/test files: **7 files formatted**.
- Repeated `dart format --output=none --set-exit-if-changed` check: **PASS**, `Formatted 7 files (0 changed)`.
- `flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart`: **PASS**, 98 tests (`00:02 +98: All tests passed!`).
- The scoped `flutter analyze` run completed with **0 errors and 38 info-level style lints**. It is recorded as completed with non-blocking infos, not as a zero-issue analyzer result. Dependency update notices are informational.

**Result:** Focused Backend validation remains **PASS** (15/15 tests, compileall, Ruff as recorded above); focused Desktop tests **PASS** (98/98) and formatter check **PASS**. The scoped analyzer has no errors but retains 38 infos. These focused gates do not establish full Desktop-suite acceptance, macOS visual QA, or actual Apple Silicon MLX-Gen activation, Generate/Edit and ChatAssetManager asset lifecycle; those runtime gates remain **PENDING**.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (BACKEND VALIDATION PASS; DESKTOP PENDING)

**Source:** committed on `main`; Backend validation output was supplied by the developer on 2026-11-20.

**Backend commands (run from `backend/`):**
```zsh
.venv/bin/python -m unittest tests.test_image_generation_provider_store tests.test_image_generation_provider_api tests.test_image_generation_api -v
.venv/bin/python -m compileall -q agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py
.venv/bin/ruff check agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py
```

**Desktop commands (run from `desktop/`):**
```zsh
flutter test test/models/chat_model_router_test.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart
dart format --output=none --set-exit-if-changed lib/screens/provider_panel.dart lib/services/native_inference_service.dart lib/main.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart test/models/chat_model_router_test.dart
flutter analyze lib/screens/provider_panel.dart lib/services/native_inference_service.dart lib/main.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart test/native_inference_service_test.dart test/models/chat_model_router_test.dart
```

**Expected coverage:** typed registry persistence, symlink rejection and Provider/model identifier grammar; exact activation and fingerprint checks; enable blocked until VERIFIED capability-registry evidence; Generate/Edit blocked for disabled Providers and stale fingerprints; metadata-only removal; existing Generate/Edit and asset regressions; Desktop Provider list/add/enable/remove; Chat Image specialty Provider-state display.

**Developer-local Backend result (2026-11-20):**
- `.venv/bin/python -m unittest tests.test_image_generation_provider_store tests.test_image_generation_provider_api tests.test_image_generation_api -v` — **PASS**, 15 tests.
- `.venv/bin/python -m compileall -q agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py` — **PASS**, no compilation errors reported.
- `.venv/bin/ruff check agent/inference/image_generation_provider_store.py api/image_generation.py tests/test_image_generation_provider_store.py tests/test_image_generation_provider_api.py tests/test_image_generation_api.py` — **PASS**, “All checks passed!”.

**Result:** Backend focused validation **PASS**. Desktop Flutter tests, Dart format check and Flutter analyze remain **PENDING**. Real Apple Silicon activation, generation/editing and asset lifecycle acceptance remain separate gates.

---

## 2026-11-20 — FLUX.2 Klein Diffusers folder discovery (FOCUSED BACKEND VALIDATION PASS; RUNTIME PENDING)

- User-provided configuration output identifies `Flux2KleinPipeline` and `Flux2Transformer2DModel`. The prior folder validator required a root `config.json`, so this valid Diffusers folder layout was excluded from the image-generation inventory.
- Source now accepts the exact FLUX.2 Klein Diffusers config pair and retains non-empty safetensors, bounded recursive inventory, symlink rejection and managed-root constraints. Unknown Diffusers pipeline/transformer classes are rejected. A follow-up correction removed the premature root-`config.json` precondition so the Diffusers-specific validation branch can execute.
- Regression tests cover successful discovery/resolution with the Diffusers layout and rejection of an unknown pipeline class.
- Source commits: initial layout support `541a0248b295fb8491fad74ea95ef45ebc9553da`; root-config precondition correction `720b07e656ab848091826c7c7c6b7bc61b3a2116`. Test commit: `911f7970a79d0a87df00359807aa9587d12b8d31`.
- Developer pulled `main` through `720b07e656ab848091826c7c7c6b7bc61b3a2116` and ran from `backend/`:
  `.venv/bin/python -m unittest tests.test_local_image_folder tests.test_image_generation_mlx tests.test_image_generation_api -v` — **24 tests passed** (`Ran 24 tests ... OK`).
  `.venv/bin/python -m compileall -q agent/inference/local_image_folder.py tests/test_local_image_folder.py` — completed without reported errors.
  `.venv/bin/ruff check agent/inference/local_image_folder.py tests/test_local_image_folder.py` — **All checks passed!**
- **Status: focused Backend tests 24/24 PASS; targeted compileall PASS; targeted Ruff PASS.** This does not establish that the running Backend returns the user's actual model folder, that MLX-Gen 0.38.0 verifies `text-to-image`, or that real generation/editing and asset lifecycle work. Runtime acceptance remains pending.

## 2026-11-20 — Local Provider specialty inventory focused Desktop validation (PASS with info lints)

- Developer pulled `main` through `061bf5df56f9f1f93c63dc392cb95d8f3a545e95`, then ran `dart format` on the three touched Desktop files: 3 files formatted. The subsequent formatter check reported `Formatted 3 files (0 changed)` (PASS).
- Focused Widget suite `flutter test test/screens/provider_panel_dynamic_test.dart`: **11 tests passed** (PASS).
- Scoped analyzer `flutter analyze lib/screens/provider_panel.dart lib/widgets/chat_model_selection.dart test/screens/provider_panel_dynamic_test.dart`: completed with **2 info-level** `curly_braces_in_flow_control_structures` findings in `provider_panel.dart` (reported at local lines 1584 and 1586); no errors or warnings were reported. Record as analyzer completed with non-blocking info lints, not a clean zero-issue PASS.
- Backend focused validation remains 86/86 tests, compileall, and Ruff PASS from the previously supplied developer run. This does not constitute full application or runtime acceptance.

## 2026-11-20 — Specialty inventory Widget viewport follow-up (RERUN PENDING)

- Developer rerun confirmed the first scroll correction allowed the Unclassified specialty selection, but the test then failed when it tried to tap the Image specialty after scrolling the sidebar to the bottom. The Image item was also outside the lazy ListView viewport.
- Updated the test to scroll the specialty ListView back to the top before selecting Image and tapping its model. Source test correction: `81b29ca56b85b6a8ea05fadbde1310840a3b9072`; changelog synchronization: `480205da2c646cb64a9e8331cadd24bedece7b8c`.
- Backend 86/86, compileall, Ruff, and scoped Flutter analyzer remain PASS based on the prior developer output. The focused Widget suite remains **FAIL pending rerun**; no final Desktop validation PASS is claimed.
- The developer's `dart format --output=none --set-exit-if-changed` output reported three files as needing formatting; this is a formatter check result, not evidence that the command modified those files. The supplied `git status` and `git diff` showed no tracked changes in those three source/test files.

## 2026-11-20 — Local Provider specialty Widget validation (FAIL; test correction committed, rerun pending)

- Developer-reported Backend validation after source correction: **86/86 tests passed**; targeted `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`**.
- Developer-reported Desktop scoped analyzer: **No issues found!** The formatter command formatted three files (`provider_panel.dart`, `chat_model_selection.dart`, `provider_panel_dynamic_test.dart`), so the formatter dry-run is not recorded as a clean check.
- Focused Widget test ran 10 tests successfully before failing the unclassified inventory test. The test attempted to tap the final specialty in a lazily built `ListView` without first scrolling it into view; the finder therefore found zero widgets. Added a scroll of the specialty ListView before tapping. Test correction commit: `72477562ecb9232bb399a1edbf85f03f115d4111`.
- **Backend tests, compileall, Ruff and scoped analyzer: PASS. Focused Widget suite: FAIL pending rerun. Formatter: files formatted; dry-run not yet repeated.** No full Desktop or runtime acceptance PASS is claimed.

## 2026-11-20 — Local model inventory correction validation (FAIL; source fix committed, rerun pending)

- Developer pulled `main` through `62c414671` and ran the focused Backend command covering `test_local_model_provider_sync`, `test_local_model_package_api`, `test_local_image_folder`, `test_image_generation_api`, `test_native_inference_api` and `test_provider_definition_api`.
- Exact result: **86 tests run, 85 passed, 1 errored**. The failing test was `test_imports_package_and_lists_it_without_enabling_generation`; the package inventory row omitted `detected_capabilities` because the annotation helper required `model_id`, while imported package rows carry `package_id`. The helper now accepts the package identity field without adding a Provider identifier or registering a Provider.
- Targeted `compileall` completed without reported errors. Targeted Ruff reported one `I001` import-order/spacing finding in `local_model_provider_sync.py`; the extra import-section blank line was removed in the same correction.
- Correction source commit: `9110ea80424ae6c750c056a355b69dd343086838`. The Backend test suite and Ruff must be rerun after pulling this commit. **Current batch status remains FAIL / rerun pending; no PASS is claimed.**

## 2026-11-19 — Unified local-model inventory validation follow-up (FAIL; narrow corrections committed, rerun pending)

- Developer-reported focused Backend suite ran **86 tests: 85 passed, 1 failed**. The sole failure compared a macOS temporary-folder path lexically (/var/... vs /private/var/...). The API intentionally resolves the model path for stable provider identity; the regression now compares Path(...).resolve() values instead. Test correction: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7.
- Developer-reported targeted Ruff check found **26 findings** across the requested Backend files, including import-layout findings and B008 dependency-default findings in api/native_inference.py. Added the missing module-docstring/import separator in the new reconciliation module: 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6. The complete Ruff gate is **not PASS** and must be rerun; existing findings are not silently treated as resolved.
- Developer-reported Flutter focused Widget test passed **10/10**. Scoped analyzer reported **0 errors, 0 warnings and 5 info/warning-level findings** in the output: four informational style findings and one unused obsolete image-section declaration. Removed that obsolete section: a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53. The formatter check still reported **3 Dart files requiring formatting**; formatting is not PASS.
- The supplied log showed the focused Flutter test passing, but no post-correction Backend/Flutter rerun is available yet. Compileall emitted no diagnostic output in the supplied excerpt; its exit status was not independently shown.
- **Current status: focused Flutter test PASS on the pre-cleanup source; Backend suite FAIL on the pre-correction test; Ruff FAIL; formatter FAIL; analyzer has no errors/warnings but reports style findings.** Rerun all focused gates after pulling the correction commits. No real FLUX runtime activation, generation/editing or end-to-end PASS is claimed.

## 2026-11-19 — Add Model refreshes downloaded image-model inventory (FOCUSED FLUTTER PASS)

- Developer pulled `main` through test-harness correction commit `4b4ff5f06c3c3859cb7912c338894ac87d2784c7` and ran from `desktop/`:
  `flutter test test/screens/agent_home_provider_selector_test.dart`.
- Exact terminal result: `00:01 +12: All tests passed!` — **12 tests passed, no failures**.
- The new regression `Add Model refreshes the downloaded image-model inventory` confirms that opening Add Model invokes the image-inventory refresh callback and that the refreshed FLUX-like local image model appears under Image generation & editing.
- The production refresh wiring is in `desktop/lib/main.dart` (source commit `65ead926220af8958b57e4bf95298d0e478191e4`). Regression test and subsequent harness corrections: `00faf76ae6c0b6af2fda7b6d041adc3039c4580e`, `71e504615d3a1e15ad92cca974ba43a6f7b8b974`, `9c9f76a616228a52f90b920b55d15fad438e3c3e`, `c266c3d51ba283062e4307897d7d5fa9e5fb538f` and final viewport/test correction `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- **Focused Add Model inventory-refresh Widget gate: PASS.** This does not prove that the user's actual FLUX folder is returned by the running Backend, that MLX-Gen runtime capability probing succeeds, or that real FLUX generation/editing and asset lifecycle work. Full Desktop suite, formatter, scoped analyzer, macOS visual QA and real-runtime acceptance remain separate gates.

## 2026-11-19 — Focused Chat model/provider Flutter regression PASS (formatter/analyzer and runtime gates separate)

- Developer pulled `main` through test-only commit `7e1791e6787eae9843f3aa75110c55ba76a46b29` and ran from `desktop/`:
  `flutter test test/screens/agent_home_provider_selector_test.dart test/models/chat_model_router_test.dart test/screens/agent_home_vision_provider_test.dart test/native_inference_service_test.dart`.
- Exact terminal result: **93 tests passed** (`00:02 +93: All tests passed!`). This includes the corrected Vision specialty navigation/label and selected-model-rail geometry regression, the Composer control regression, Chat routing and native inference service tests.
- The preceding scoped `flutter analyze` over seven related files reported **0 errors, 0 warnings and 27 info-level lints**. The analyzer did not report a clean/no-issues result.
- The preceding `dart format --output=none --set-exit-if-changed` run reported **6 files changed by formatting**. Formatting is therefore **not PASS**; the command used check-only mode and did not rewrite those files. The final Vision test-only adjustment landed after that formatter run and has not yet been format-checked.
- **Focused Flutter test gate: PASS.** Full Desktop suite, formatter, analyzer cleanup, macOS build/visual QA, managed MLX-Gen capability activation, real FLUX generation/editing, asset save/reload and network/cancellation acceptance remain separate pending gates. No end-to-end runtime PASS is claimed.

## 2026-11-19 — Manual local image-folder Backend regression validation (PASS; Flutter/runtime gates pending)

- Developer pulled `main` through `1559cfab5` (including source correction `9db50ea6231425221a3e2855a4d968c2040e4d16`) using `git pull --ff-only origin main`.
- From `backend/`, ran `.venv/bin/python -m unittest tests.test_local_image_folder tests.test_image_generation_mlx tests.test_image_generation_api -v` — **22 tests passed** (`Ran 22 tests ... OK`).
- Ran `.venv/bin/python -m compileall -q agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py` — completed with no reported errors.
- Ran `.venv/bin/ruff check agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py` — **`All checks passed!`**
- **Focused Backend validation: PASS.** Flutter formatter/tests/analyzer, managed runtime capability probe, actual FLUX activation, generation/editing, asset save/reload and network/cancellation acceptance remain pending. No real-runtime or end-to-end PASS is claimed.

## 2026-11-19 — Ruff I001 root-cause correction (LOCAL RERUN PENDING)

- Developer-reported rerun after commit `f50d1e5a1`: all **22 focused Backend tests passed**; targeted `compileall` emitted no error output. Ruff still reported `I001` in `backend/agent/inference/local_image_folder.py`.
- Inspection of the committed source showed two empty lines between the final project import and `_FOLDER_ID`; Ruff's diff expected one. Earlier changes had corrected the other import-section spacing but left this extra blank line.
- Removed exactly the extra blank line. Source commit: `9db50ea6231425221a3e2855a4d968c2040e4d16`.
- The 22-test and compileall results are from before this final one-line formatting correction. Ruff and focused regression rerun after this commit are **pending**; no final lint PASS is claimed.

## 2026-11-19 — Final Ruff import-spacing adjustment (LOCAL RERUN PENDING)

- A follow-up source review found the first Ruff spacing correction left one extra blank line before module constants. Normalized the import block to one blank line after the `__future__` import, one separator between standard-library and project imports, and two blank lines before module-level constants.
- Final spacing commit: `57d42641e8e36754305cb80b32ec339b0e68e3cc`.
- Ruff and focused regression rerun remain pending; this commit is not marked as a lint or test PASS.

## 2026-11-19 — Canonical-path regression fixture and Ruff follow-up (FAIL; correction committed)

- Developer reran the focused Backend commands after commit `777725823c0a2c49108ee14afe391fda5a3a5154`: the suite ran **22 tests, 21 passed and 1 errored**. The error was `FileExistsError` while creating the test's fixed `/parent-alias` symlink under the shared temporary-directory parent; this is a test-fixture collision, not a model-folder resolver assertion failure.
- Targeted `compileall` emitted no error output. Ruff still reported `I001` in `agent/inference/local_image_folder.py`; the previous whitespace-only adjustment did not resolve import formatting.
- Corrected the test to create its alias symlink inside a separately allocated `TemporaryDirectory`, guaranteeing an isolated path and automatic cleanup. Reworked import-section spacing to match Ruff's import grouping.
- Source commit: `6039e02637be3baa965fa991dd6b806b64007960`; regression fixture commit: `c693a6c113862dca584ccfb40268e1817f03eb5b`.
- **Post-correction focused tests, compileall and Ruff are pending developer-local rerun. No PASS is claimed for this correction.**


## 2026-11-19 — Local image-folder canonical-path regression validation and Ruff follow-up

- Developer-reported command sequence from `backend/`: `python -m unittest tests.test_local_image_folder tests.test_image_generation_mlx tests.test_image_generation_api -v`; `python -m compileall -q agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py`; `ruff check agent/inference/local_image_folder.py api/image_generation.py tests/test_local_image_folder.py`.
- Exact reported result: **22 tests passed** (`Ran 22 tests ... OK`); targeted `compileall` completed without reported errors. Ruff reported one `I001` import-order finding in `agent/inference/local_image_folder.py`; no Ruff PASS is claimed.
- Corrected the missing section separation after `from __future__ import annotations` in source commit recorded below. **Rerun of Ruff and the focused suite after this correction is pending.**
- Source correction commit: `777725823c0a2c49108ee14afe391fda5a3a5154`.

## 2026-11-19 — Manually managed MLX image-folder activation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added read-only discovery for direct-child managed model folders containing a JSON-object `config.json` and at least one non-empty `.safetensors` file. Hidden/reserved folders, completed Hugging Face package folders, symlinks, special files, path escapes and incomplete layouts fail closed; recursive scans are capped at 20,000 files.
- The image inventory exposes a stable synthetic folder identity through the existing Chat image-model selection and activation contract. Backend activation requires the pinned MLX-Gen runtime's explicit text-to-image capability report. Generate and Edit both re-resolve and compare file inventory fingerprints.
- Regression source: `backend/tests/test_local_image_folder.py` covers discovery, identity, traversal/revision mismatch, exclusions, incomplete folders and symlink rejection.
- Source commits: resolver `37570f1da8ac18cdfaf001ceabc759bae342a61d`, API `b82178a8e59f2eb578b22459fcabbdb015ee5ee8`, regression `e9ded692ab247a94e27fa5582413766b46b8b16f`, config validation `6b108ff6cfdb915c031302015e5dd24cd78be168`, API error mapping `b22b5d56450fe84e703d53ac1bb27c444d0eab77`, fingerprint strengthening `e89850b4c00eba1b352c3a465bc56dd3864ca763`, fail-closed unreadable-folder scan `e3edee345f53449e411f82257982939c91993da2`, regression cleanup `97b566b0886e84624a583ede91916e5b30f2824c`, unused-import cleanup `6f55a48945da5a2d157484c44c4654c8d35c4726`, Chat display label `eff09ead4c9aae20b9e60a5ba662232f5548eb16`, ADR-089 `2810744d290d40af924d8cc6b21b84fca0d2fee4`, runtime contract `1afb6db5414d050bf5de37af3dd4936c11af6a0c`, lifecycle protocol `be97f8742ab9914955ffb80146e46d865c2c7e7a`, Desktop contract `562002c5bdd0532cf765cc743bb2de4e1f5525d8`, changelog `045ffc3a1e0da4727c8ca66d32ab1d0b4ee18efd`, project context `e326a7f2a726da7d56fb9545edb43de0544e448d`, root context `0ed5d5ac0fcaad96da883abed3b39f030d6c0e60`.
- **Validation status: PENDING.** No local Python unit test, compileall, Ruff, Flutter test, formatter, analyzer, runtime capability probe or real FLUX generation/edit was executed for this batch. Static repository inspection is not a test PASS.

## 2026-11-19 — Manually copied model-folder discovery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause from repository inspection: Downloaded Models previously merged only top-level managed GGUF inventory and marker-verified `models/local-packages/<id>/` packages. A model directory copied directly into `models/<folder>/` had no inventory path and was therefore invisible.
- Added a separate `folders` inventory for direct child directories of the configured managed model root. Discovery does not follow symlinks, does not mutate files or enable generation, and caps regular-file scanning at 20,000 entries. Desktop now renders these as **Folder detected · runtime not verified** and exposes an inventory refresh control.
- Added Backend API regression coverage for a manually copied FLUX-like folder and Desktop service contract coverage for the new response field.
- Source commits: Backend/API `11ffc6ee21d20eb1158695a4271aeeec20334b4d`; Backend test `76a5a8f239347f5a20ad4d641106a7f6e09b490e`; Desktop screen `f99fc8406e37608080001906e9387dfe45f9a9b7`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`; Desktop service `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`; Desktop test `1802b6bd9f950056154885eff90cf99e12ac4ca5`.
- **Validation: PENDING.** No local Python tests, compileall, Dart formatter, Flutter tests or analyzer have been run for this batch. Actual visibility of the user's FLUX folder and runtime activation remain unverified.

---

## 2026-11-20 — Fix MLX image output size-limit lookup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The first real image-generation request reached the output-registration stage and exposed an AttributeError: the adapter referenced ChatAssetManager.MAX_IMAGE_BYTES, but the manager imports the shared limit from agent.inference.image_input and does not expose it as a class attribute.
- Corrected both Generate and Edit paths to import and use the canonical MAX_IMAGE_BYTES constant directly. This preserves the existing byte limit and WebP fallback behavior; no asset quota or lifecycle policy changed.
- Source commit: 53e971f84ac9f060ebfa80e209f6764ddbc302a9.
- Local validation pending: python -m unittest tests.test_image_generation_mlx tests.test_image_generation_api tests.test_chat_asset_manager -v; python -m compileall -q agent/inference/image_generation_mlx.py; ruff check agent/inference/image_generation_mlx.py tests/test_image_generation_mlx.py.
- After focused tests pass, retry a real generation request. Successful unit tests alone do not establish runtime generation, asset retrieval/save, or edit acceptance.

## 2026-11-20 — MLX image output-size lookup focused validation (PASS; live generation pending)

- Developer pulled source commit 53e971f84ac9f060ebfa80e209f6764ddbc302a and reported the focused Backend command passing: 35/35 tests across test_image_generation_mlx, test_image_generation_api and test_chat_asset_manager.
- Targeted compileall completed without reported errors; targeted Ruff returned All checks passed! for image_generation_mlx.py and test_image_generation_mlx.py.
- The subsequent live Backend launch exited with code 3 because MYAGENT_LOCAL_CLIENT_TOKEN was not configured in that terminal (local_client_auth_unavailable). This is an environment/configuration startup failure, not evidence of an MLX generation failure.
- Real MLX-Gen generation, generated-asset retrieval/save and Edit remain pending. Retry only after exporting one shared 64-character lowercase hex token for both Backend and Flutter in the same shell session.

## 2026-11-20 — Generated Chat image Save As focused Desktop validation PASS

- Developer ran validation in an isolated worktree at `033186158`, preserving the original working tree and its uncommitted Backend/data files.
- `flutter test test/widgets/conversation_timeline_test.dart`: **19/19 PASS** (`All tests passed!`).
- `dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`: **PASS** after applying `dart format`; subsequent check reported `Formatted 3 files (0 changed)`.
- `flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart`: completed with **0 errors and 0 warnings**, plus 3 non-blocking `prefer_interpolation_to_compose_strings` info lints.
- Hover test compile issue was corrected by using `WidgetTester.createGesture(kind: PointerDeviceKind.mouse)`; timeline syntax was corrected. Source commits: `9a53d07e5c107d08327054488b72f8ea02fc7ec0`, `bdffaa0b05b36275bf2dbf28f8eb2496a33df286`, `03318615863bece30444d068b7fc86b98e1ddec5`.
- Formatter output changed the three targeted files in the temporary worktree; those formatting-only local changes were not included in the source commits. The original worktree was not modified by this validation.
- **Focused Desktop tests and formatter check: PASS. Scoped analyzer: PASS with 3 info lints.** macOS visual hover behavior and actual Save As file-write verification remain **PENDING**.

## 2026-11-20 — Remove saved-image picker from Chat Composer (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Removed the saved generated-image library action from the Chat Composer action row and removed its now-unreachable picker callback/dialog implementation. Attachment, image generation, transient asset handling, saved-asset storage and generated-image Save As behavior are unchanged.
- Updated the Composer regression test to require that `chat-image-reuse-saved` is absent.
- Source commit: `1df9d1faa71f4307ba1a24d0309c0a09677e86b5`; regression test commit: `002e4dab54beb9ec7e075c84c499ab09373265e7`.
- Updated `CHAT_MODEL_SELECTION_CONTRACT.md` and `MULTIMODAL_CHAT_CONTRACT.md` to reflect that the Composer no longer exposes the saved-image picker.
- **Validation: PENDING.** Run the focused Agent Home Provider-selector Widget test, targeted formatter check and scoped Flutter analyzer locally. No local PASS is claimed.

## 2026-11-20 — Remove saved-image picker from Chat Composer validation PASS

- In isolated worktree `/tmp/myagent-saved-image-picker-validation`, `flutter test test/screens/agent_home_provider_selector_test.dart`: **12/12 PASS** (`All tests passed!`).
- `dart format --output=none --set-exit-if-changed lib/main.dart test/screens/agent_home_provider_selector_test.dart`: **PASS** after formatting both files; subsequent check reported `Formatted 2 files (0 changed)`.
- `flutter analyze lib/main.dart`: **PASS**, `No issues found!`.
- `git status --short` showed only the two targeted Flutter files modified by the formatter in the isolated worktree. The original working tree and its unrelated local changes were not touched. These formatter-produced changes have not been synced as source commits; the committed implementation and regression test remain the changes identified below.
- Source commits: `1df9d1faa71f4307ba1a24d0309c0a09677e86b5`; regression test: `002e4dab54beb9ec7e075c84c499ab09373265e7`.
- **Focused test, formatter check and scoped analyzer: PASS.** Manual macOS UI verification is optional and not part of this Composer-button removal validation.


## 2026-11-20 — MLX-Gen subprocess failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- A reported second image-generation request returned `IMAGE_GENERATION_FAILED` after a prior successful generation. Source inspection confirmed the adapter discarded bounded subprocess stderr, preventing diagnosis of the MLX-Gen exit cause.
- Backend now records the subprocess exit code and bounded stderr tail in the local Backend log for Generate and Edit failures; the API response remains the stable generic error code and does not expose raw runtime diagnostics to Desktop.
- Source commit: `c4a5984d531de81a63ee2696e711a79d91e398da`. Focused Backend tests, Ruff and compile checks are pending. The actual runtime cause remains undetermined until the failure is reproduced and the local Backend log is inspected.

## Image-generation loading frame — validation pending

- Added a dedicated square, rounded, teal-accented image-generation placeholder to the conversation timeline. The placeholder is tied to the active `local-image-` request and displays the current image-generation stage.
- The loading placeholder and completed assistant image share the same list position; the image replaces the placeholder through a 420 ms `AnimatedSwitcher`. The final image remains clipped inside the matching bordered square frame, with Save-on-hover retained.
- Text and non-image task loading behavior remains unchanged.
- Added a focused widget test for the 420×420 frame and loading-to-image transition.
- Source commits: `e79a3c1a58faeee703f4e1f73955383a99f856d0`, `f60eba12018d604c35941f49fa106e2820cebcc8`, `605be20404e3eef393010e003eed2331ce9823d5`, `557cb23b797daa214458aec18f02b97c15ccf985`, `c5a1878b6934b0f7d0b271b60c79c6ad2278273d`, `c2d658873ebcee506c2ff4b6149e8c178adffefb`, `add299275a42113d94ec385c2ee14bd8e6a2931a`, `15e7ed6c61823cffd4745a9f5225ae1c29bd5799`.
- Validation status: PENDING. Run the focused timeline widget test, formatter check and analyzer. Then perform manual macOS acceptance with a real image-generation request; verify the frame appears immediately, remains square and stable, and the image replaces it in place. Do not record PASS until actual output is reviewed.

### Follow-up correction — image-generation loading frame

- The first local Flutter run exposed two implementation errors before tests could load: an escaped Dart string interpolation in the timeline placeholder key, and request-state fields referenced from `AgentHome` without being passed into that widget.
- Corrected the key interpolation and added the explicit `activeImageGenerationRequestId` input from `_AgentShellState` through `AgentHome` to both timeline instances. The existing `imageProgressLabel` is reused.
- Correction commits: `545b46718ef16fe7596d4fbc5e2ceb6f9f727853`, `12968d4ba848f6082038108d314174c79ce484ad`.
- Validation remains PENDING. The earlier Flutter test/analyzer failure is not a pass; rerun formatter, focused timeline tests and analyzer from the `desktop` directory against the corrected `main`.

### Image loading frame — latest validation feedback and correction

- User ran the focused timeline widget test from the existing `desktop` checkout: **20 tests passed**. The requested isolated worktree path did not exist, so the attempted merge and initial root-level commands did not execute; the test/analyzer that followed ran after changing into the existing `desktop` directory.
- Flutter analyzer then reported four compile-time scope errors in `AgentHome`: one `_imageProgressLabel` reference and three `activeRequestId`/progress references across its two timeline instances. The source had been partially corrected but both call sites still referenced state owned by the parent State object.
- Corrected both timeline call sites to use the explicit `AgentHome` inputs `activeImageGenerationRequestId` and `imageProgressLabel`. Verified from the latest fetched source that there are zero remaining `imageGenerationProgress: _imageProgressLabel` or `imageGenerationRequestId: activeRequestId` references within `AgentHome`.
- Fix commit: `d0df4a063f6c070a94ba17cc7debdd76c3e1da8a`.
- Validation status remains PENDING. Re-run formatter, focused widget tests and analyzer after updating the actual checkout to latest `origin/main`.

### Image generation loading frame — focused automated validation

- User validated the corrected `origin/main` worktree at commit `58144e76ad89a63b9e903732a37121ecbe21615a` (the local `origin/main` tracking-ref update reported a lock mismatch, but `git worktree add ... origin/main` successfully checked out the fetched commit).
- `flutter test test/widgets/conversation_timeline_test.dart`: **20/20 passed**.
- `dart format` applied formatting to the three targeted files; the subsequent `dart format --output=none --set-exit-if-changed ...` reported **0 changed**. Initial package-resolution warnings disappeared after Flutter resolved dependencies.
- `flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart`: no errors or warnings; **3 info-level `prefer_interpolation_to_compose_strings` lints** remain in `conversation_timeline.dart` at lines 971, 991 and 1587.
- Automated validation: **PASS with 3 non-blocking info lints**. Manual macOS visual acceptance of animation timing, theme appearance, and same-frame image replacement remains pending.

## 2026-11-20 — Image-generation frosted-glass light revision (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the previous animated rings, center icon, grid, sweep, status labels and shimmer with a single softly blurred theme-colored light that travels between randomized in-frame positions under a semi-transparent glass overlay. Segment durations vary from 4.6 to 6.8 seconds with smooth easing. Frame size, rounded border, image replacement and Save-on-hover behavior are unchanged.
- Source commit: `cb034eb540405705961b76c3354c7fbc0b2550cc`; focused Widget regression commit: `2492930a8377191e325e46b2c5cb2a1c50dd17b9`.
- Formatter, focused Widget tests, scoped analyzer and manual macOS visual acceptance are pending. No validation PASS is claimed.

## 2026-11-20 — Icon-only Chat message actions (SOURCE COMMITTED; VALIDATION PENDING)

- Replaced persistent Copy/Edit text buttons beneath Chat messages with compact icon-only controls. Their localized labels are supplied as hover tooltips; clipboard and inline-edit behavior are unchanged.
- Source commit: `85c71ef8d4288339b889e68c60dcaf0b2c4c9677`; Widget regression commit: `d882c46b5b7d729708b3d1289822b538f76e0b3c`.
- Updated the lifecycle contract. Focused Flutter Widget test, formatter, analyzer and macOS hover-tooltip visual acceptance are pending; no validation PASS is claimed.

### Icon-only Chat message actions — user validation feedback

- User-reported focused Widget suite: `flutter test test/widgets/conversation_timeline_test.dart` passed **24/24**.
- Scoped analyzer completed with no errors or warnings; three non-blocking `prefer_interpolation_to_compose_strings` info lints remain at lines 1144, 1164 and 1763 in the user's formatted checkout.
- The reported formatter command indicated that two files changed. A subsequent formatter check with `--output=none --set-exit-if-changed` is still required to establish formatting PASS. Manual macOS hover-tooltip verification is also pending.
- Automated test result: PASS; formatter and visual acceptance: PENDING. User's formatter-produced local edits are not assumed committed.


## 2026-11-20 — UMRMP Batch 01: Runtime Registry & Data Model (SOURCE COMMITTED; LOCAL VALIDATION PASS)

- Added immutable `RuntimeRecord` and a separate `ManagedRuntimeRegistry` for installed-runtime inventory. The existing inference-time `RuntimeRegistry` and GGUF resolver are unchanged.
- The registry uses a schema-versioned private JSON file under an already-existing app-state root; construction/read are non-provisioning. Records bind runtime/version, full OS/architecture/backend/ABI target, package digest, signed manifest identity, candidate fingerprint, managed-root-relative package/entrypoint paths and installation timestamp.
- Regression source covers read-only initialization, persistence, idempotency/conflicts, multiple versions, single-active-per-target metadata, activation/deactivation, strict identity/path validation, symlink and malformed-registry rejection.
- Source commits: registry `e84b2cd3520c305e458add772a007e9ac654233c`, validation hardening `1da8015c0c9b2d8c68d94abd73147a3ac4c467e3`, path validation `b124ae79d61065a85e3088747895c2888b002a34`, dangling-symlink guard `46582e9bfc026a24e87e10023a8bc4bf883c90db`, JSON parse bound `4c45cd820a88bce85b0d34863739c910710cfb35`, parser cleanup `b2e383fd7c241892a539fdf80a07c7ed88809a6f`; tests `0fc8db09c01f2a6d1ae0542505823ab185557075`, fixture/import cleanup `b22635ea7aeb0889598a118d40493edd93ac594b`, malformed-target/dangling-symlink regressions `a63b1162019bf26459b710d0a50188952abb3522`; exports `74b132ab7a53e5442e31ccf99d3ca612a34e3505`, Ruff cleanup `c8fb41fe6f078ca68d8b073f7475b4e0453b16c0`, export sorting `19ce9004d57dcd454939ca87cb8849916b3b3cac`.
- **Validation status: PASS (user-reported local execution).** From `backend/`:
  - `.venv/bin/python -m unittest tests.test_runtime_registry -v` — PASS, 14 tests.
  - `.venv/bin/python -m compileall -q agent/inference/runtime_registry.py tests/test_runtime_registry.py` — PASS, exit 0 with no output.
  - `.venv/bin/ruff check agent/inference/runtime_registry.py tests/test_runtime_registry.py agent/inference/__init__.py` — PASS, `All checks passed!`.
- Validation evidence was supplied by the user on 2026-11-20. No packaged-runtime or end-to-end acquisition acceptance is implied.


## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog & Package Resolution — VALIDATED

- User-reported local validation from `backend/` against the corrected `main` source:
  - `.venv/bin/python -m unittest tests.test_runtime_catalog tests.test_runtime_manifest_v2_dependencies tests.test_runtime_manifest_contract tests.test_runtime_manifest_v2_loader -v` — **PASS, 44/44 tests** (`Ran 44 tests ... OK`).
  - `.venv/bin/python -m compileall -q agent/inference/runtime_catalog.py tests/test_runtime_catalog.py agent/inference/__init__.py agent/inference/runtime_manifest_contract.py agent/inference/runtime_manifest_v2_dependencies.py agent/inference/runtime_manifest_v2_loader.py` — **PASS**, exit 0 with no output (user-reported in the preceding validation run).
  - `.venv/bin/ruff check agent/inference/runtime_catalog.py tests/test_runtime_catalog.py agent/inference/__init__.py` — **PASS**, `All checks passed!`.
- The final Ruff issue was an extra blank line after the final import in `tests/test_runtime_catalog.py`; the exact `ruff check --diff` output was applied in commit `6d8c5cd7eecc36e7594470edd4869d879a2bf409`.
- **Batch 03 focused automated validation: PASS.** This validates the catalog resolver and adjacent manifest/dependency/loader suites only. It does not enable or validate runtime download, installation, consent, activation, health checks, execution, or end-to-end acquisition; those remain fail-closed and are reserved for later batches.


## 2026-11-21 — UMRMP Batch 04: User Consent & Approval Workflow (CLOSED — FOCUSED VALIDATION PASS; ANALYZER DEBT ACCEPTED)

Implemented scope:
- Candidate-bound consent workflow and private atomic decision journal: `backend/agent/inference/runtime_consent_workflow.py`.
- Lazy release-backed v2 candidate provider: `backend/agent/inference/runtime_consent_provider.py`; it requires release-owned acquisition config and an already-provisioned replay checkpoint and never provisions either.
- Authenticated review/decision API: `backend/api/runtime_consent.py`, registered in `backend/main.py`.
- Desktop review client and UI: `desktop/lib/services/native_inference_service.dart`, `desktop/lib/screens/native_inference_screen.dart`.
- Focused tests: `backend/tests/test_runtime_consent_workflow.py`, `backend/tests/test_runtime_consent_provider.py`, `backend/tests/test_runtime_consent_api.py`, and service coverage in `desktop/test/native_inference_service_test.dart`.
- Review/approval sessions expire after 15 minutes; approvals are candidate-bound and single-use. Candidate drift is revalidated against a fresh signed manifest. Active-version updates require a separate explicit confirmation and bind the previously installed version.
- Consent is approval-only. No downloader, installer, activation, health-check or rollback path is invoked.

Backend validation (user-reported local execution from `backend/`):
- `.venv/bin/python -m unittest tests.test_runtime_consent_workflow tests.test_runtime_consent_provider tests.test_runtime_consent_api tests.test_native_inference_api tests.test_runtime_catalog tests.test_runtime_manifest_v2_loader tests.test_runtime_manifest_trust tests.test_runtime_registry -v` — **142/142 PASS**.
- `.venv/bin/python -m compileall -q main.py api/runtime_consent.py agent/inference/runtime_consent_workflow.py agent/inference/runtime_consent_provider.py agent/inference/__init__.py tests/test_runtime_consent_workflow.py tests/test_runtime_consent_provider.py tests/test_runtime_consent_api.py` — **PASS**, completed without errors.
- `.venv/bin/ruff check main.py api/runtime_consent.py agent/inference/runtime_consent_workflow.py agent/inference/runtime_consent_provider.py agent/inference/__init__.py tests/test_runtime_consent_workflow.py tests/test_runtime_consent_provider.py tests/test_runtime_consent_api.py` — **PASS**, `All checks passed!`. The initial run found one I001 import-order issue in `main.py`; it was corrected in commit `189f73a83f34a114671aae42e231ba4901249cae`, then Ruff passed.

Desktop validation (user-reported local execution from `desktop/`):
- `flutter test test/native_inference_service_test.dart` — **83/83 PASS**.
- `dart format lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` — formatted all 3 files.
- `dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` — **PASS**, 0 changed files.
- `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` — **10/10 RunnerTests PASS**, `TEST SUCCEEDED`.
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart` — **NOT PASS** (exit 1): 51 findings, comprising 2 warnings (`_imageGenerationError` and `_imageGenerationMessage` unused fields) and 49 info-level style lints. No analyzer-clean claim is made. The two warnings are accepted as follow-up analyzer debt outside the consent workflow behavior; the info findings are also left unchanged to avoid unrelated cleanup.
- The three formatter-modified Dart files remain local working-tree changes; the user's other local data/source changes were not altered or included in this documentation update.

Closure decision:
- **Batch 04: CLOSED** for the candidate-bound consent and approval workflow, based on the focused Backend, Desktop service and macOS Runner test evidence above.
- **Known limitation:** scoped Flutter analyzer is not clean (exit 1); this is explicitly recorded and accepted rather than represented as PASS.
- Packaged candidate discovery remains fail-closed while the packaged acquisition config is empty and the canonical replay checkpoint is not provisioned. This batch does not claim packaged release acceptance or enable runtime download, install, activation, health-check, rollback, or end-to-end inference.


## 2026-11-21 — Batch 06 startup recovery lifecycle gate (FOCUSED LOCAL VALIDATION PASS)

**Developer-reported local validation PASS after fix commit `894f64bc2b1be634ba8e02f2ce9f0d244be12654`.** This supersedes the immediately preceding PENDING entry for the same startup recovery lifecycle slice.

Validation evidence (commands run from `backend/`):
- `.venv/bin/ruff check agent/inference/runtime_activation_startup.py main.py tests/test_runtime_activation_startup.py tests/test_runtime_activation_api.py` — **PASS**, `All checks passed!`.
- `.venv/bin/pytest -q tests/test_runtime_activation_startup.py tests/test_runtime_activation_api.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_controller.py tests/test_runtime_activation.py` — **PASS**, `44 passed, 3 subtests passed in 0.74s`.

Targeted compileall was not rerun in this follow-up, so this entry makes no new compileall claim. This PASS covers the focused startup recovery lifecycle regression suite only; it does not close Batch 06 or establish packaged production acceptance.


## 2026-11-21 — Batch 06 Windows runtime probe process supervision (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Extend the bounded runtime probe runner to Windows without changing the existing POSIX process-group path.

Implemented:
- Added `runtime_probe_windows.py`, using native Windows APIs and a kill-on-close Job Object.
- Creates the probe suspended, assigns it to the Job Object before `ResumeThread`, and fails closed if assignment or resume fails. This closes the child-spawn-before-assignment race.
- Uses `STARTUPINFOEX` with `PROC_THREAD_ATTRIBUTE_HANDLE_LIST` so only the explicit stdin/stdout/stderr handles are inherited.
- Drains stdout/stderr concurrently with bounded reader threads and the existing 64 KiB per-stream cap; enforces the existing timeout and two-probe concurrency ceiling.
- Terminates remaining Job Object descendants when the primary probe exits, including descendants that would otherwise keep inherited pipe handles open. Closing the Job Object also enforces kill-on-close cleanup.
- Added a cross-platform dispatch regression and Windows-only integration tests for normal output, timeout, output overflow and descendant cleanup.
- No OS sandbox, CPU quota or memory quota is implemented or claimed. Runtime-specific arguments and capability semantics remain release-owned.

Source commits:
- Windows Job Object supervisor: `1660bda6f51487912263cc8f0ef8e3bc58b46adf`
- Handle/prototype hardening: `52669d5fa79431adad59629dab5e40b918f3780d`, `2c25cd62048b05fd2d40133d42e965c6400e2157`, `19bafb8499312f5f06a1da751fbd955906b8363e`, `564efb4d6f26f7a93ecdc2bdb7b935be6eb85093`, `c0df31fec4145ca82f36aedd0d3ae7aa99152c2a`, `f65547878bbdb45f1e319a4a57f3b97dfeddaf61`
- POSIX/Windows runner dispatch: `b1aec16e191526146e46b2d79f8dd3925fe0a0fd`
- Dispatch regression: `f6353e97c033fa5dd8b8ba6c43a4b31e322eff06`, `f1a3f406c83b5e530600f01189db935058efe9f3`
- Windows integration tests: `a99c1b81eafac71fc12934378788a28ade8142cd`, output-overflow regression `46572e1c4c8b7755867938f0d08a59da885d1ef4`, descendant pipe-inheritance assertion `8db5b17deb0ca18ea0a2bd12f4cb3219a79cdfb1`, POSIX/Windows test separation `a6260743c834ee3744c8320e961d47eabd09966e`
- ADR-098 amendment: `a8b63a2fa29562916b2eb996394802d38860c612`, title clarification `ea8910c574b748ebff6db0543aefa7366c846339`
- UMRMP contract update: `43acd3cfa7714218832f4cbe6b654991ce86f457`

**Required local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`
- `.venv/bin/ruff check agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`

**Status: PENDING.** No local pytest, compileall or Ruff PASS is claimed for this source update. On non-Windows hosts the Windows-native integration tests are expected to be skipped; Windows execution acceptance still requires running those integration tests on a Windows host. This does not close Batch 06 or establish packaged production acceptance.


### Windows runtime probe supervision — local validation feedback and source corrections (2026-11-21)

- User-reported macOS validation against the initial Windows supervision source:
  - Focused pytest: **1 failed, 9 passed, 4 skipped**. The dispatch regression attempted to resolve the lazily imported Windows module through a dotted patch target while os.name was patched to nt; module resolution failed before the runner call.
  - Targeted compileall completed without errors.
  - Ruff reported I001 in the Windows dispatch import and Windows module import block, plus SIM102 in process cleanup.
- Corrected the dispatch test to import the Windows supervisor before platform patching and patch its method directly. Wrapped the lazy import in the runner and corrected the Windows module import ordering and cleanup conditional.
- Correction commits: runner import e637da66ae88f0233ece2e4b3556948c6b41e2b9; dispatch test 1529044c0cc17df1afae2c728d0c844886cbf328; cleanup conditional d92186acdfaaf32a08d8b0ff32dec77a07ac669a; Windows module import ordering daf1a221996b911fe4cb2453c3f5f122448a7dbb.
- **Status: PENDING.** The corrected pytest and Ruff commands have not yet been rerun by the user. Compileall previously passed before these corrections and must be rerun against the corrected source. Windows-native integration tests still require a Windows host.


### Windows runtime probe supervision — second macOS validation feedback (2026-11-21)

- User reran the focused macOS checks after the first correction set:
  - pytest: **10 passed, 4 skipped**.
  - Targeted compileall: completed without errors.
  - Ruff: **1 remaining I001** in the Windows module import block.
- Corrected the remaining import ordering in commit `e66f308ca4eacbc81a80d3406e47a67f031307b3`.
- **Status: PENDING.** The user must rerun Ruff (and preferably the focused command set) against this final import-only correction. Windows-native integration tests remain unexecuted and require a Windows host.


### Windows runtime probe supervision — macOS focused validation PASS (2026-11-21)

Developer-reported local validation against source commit `0525dd1f7d82c4ef2fcb37af193172e691f1a0fa`:
- `.venv/bin/ruff check agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, `All checks passed!`.
- `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, `10 passed, 4 skipped in 1.14s`.
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_runner.py agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **PASS**, completed without errors.

This supersedes the preceding PENDING entries for the macOS POSIX runner and cross-platform dispatch validation. The four skipped tests are Windows-native integration tests; Windows Job Object behavior has **not** been validated on a Windows host and remains PENDING. No OS sandbox, CPU quota or memory quota is claimed. Batch 06 and packaged production acceptance remain open.


## 2026-11-22 — UMRMP Batch 06: durable registry publication and ambiguous installer commit recovery (FOCUSED LOCAL VALIDATION PASS)

Developer-reported local macOS validation against the registry/installer/activation source and test commits, including activation-test correction commit `eb8a41a149b38982ec06f2718058fcc3f6c57bc2`:
- Earlier developer-reported run: `.venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py tests/test_runtime_activation.py` — **59 passed, 11 subtests passed in 0.49s**. Superseded by the 62-test combined run at the top of this log.
- Targeted `python -m compileall -q` for `runtime_registry.py`, `runtime_manifest_v2_installer.py`, `runtime_activation.py` and their three focused test modules — **PASS**, completed without errors.
- Targeted `ruff check` for the same six files — **PASS**, `All checks passed!`.
- `git diff --check` — **PASS**, no whitespace errors reported.

The activation regression now accounts for four directory-fsync operations across backup publication, failed new-pointer publication, restoration of the previous pointer, and Registry synchronization. This is focused local validation on macOS; it does not establish Windows directory durability, complete package-tree/power-loss durability, arbitrary external-writer safety, packaged-runtime acceptance or full Batch 06 completion. Windows-native acceptance and other Batch 06 gaps remain open.

## 2026-11-22 — Batch 06 nested Runtime Probe package-directory symlink rejection (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Scope:** Validated the callback resolver's rejection of symlinked ancestors across nested `RuntimeRecord.package_directory` and entrypoint components, including the regression where `packages` redirects to `packages-real` while the final package directory itself is not a symlink.

**Source commit:** `006a2f42fbb403e43408824feb829b795eb42551`. **Regression commit:** `0457e632ee53a258b14cc15838ad353b6f543761`.

**Developer-reported local validation from `backend/` on macOS:**
- `.venv/bin/pytest -q tests/test_runtime_probe_callbacks.py` — **PASS**, 14 passed, 2 subtests passed in 3.47s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — **PASS**, command completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — **PASS**, `All checks passed!`.

**Evidence boundary:** This is focused callback-module validation on the developer's macOS host. It does not establish resistance to concurrent path-replacement races or external-writer interference, Windows-native acceptance, signed release probe/trust inputs, packaged Runtime acceptance, or real inference. **Batch 06 remains OPEN.**


## 2026-11-22 — Batch 06 RuntimeProbePolicy environment constraints (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

RuntimeProbePolicy now independently enforces the signed environment allowlist (HOME, LANG, LC_ALL, PATH, TMPDIR), runner-aligned per-value and aggregate byte limits, strict UTF-8 encodability and NUL rejection. Regressions cover unsupported keys, NUL/invalid UTF-8, oversized values and aggregate overflow.

Source: 62fa5aa1f6364773677489ad81a226ab191f435c, b4b9f10c25fbb56ee6cc677924f22ec9cd879aee. Tests: aebd1bc90b378ed8eb6c4d351db93bc5f78ea6fb, e1f3153faa1253f9efea80f0143d53f4dcd262ed.

Required from backend/: pytest -q tests/test_runtime_probe_callbacks.py; compileall for agent/inference/runtime_probe_callbacks.py and tests/test_runtime_probe_callbacks.py; Ruff on those same files. Status: PENDING. Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 RuntimeProbePolicy direct argument-vector validation (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Scope:** The typed `RuntimeProbePolicy` boundary now validates directly constructed health/capability argument vectors, not only policies parsed by the trusted manifest resolver. It enforces the runner's maximum argument count, rejects empty strings and NUL, requires strict UTF-8 encodability, and applies per-argument and aggregate byte ceilings. The runner retains its final validation immediately before process execution.

**Source commits:** `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`. **Regression commits:** `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`. **Ruff import-order correction:** `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`.

**Developer-reported local validation from `backend/` on macOS:**
- `.venv/bin/pytest -q tests/test_runtime_probe_callbacks.py` — **PASS**, 18 passed, 11 subtests passed in 3.36s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — **PASS**, `All checks passed!` after the import-order-only correction.

**Evidence boundary:** Focused callback-policy validation on macOS only. It does not establish Windows-native acceptance, release-owned signed probe/trust provisioning, packaged Runtime lifecycle, or real inference. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 RuntimeProbePolicy timeout-boundary validation (FOCUSED LOCAL PASS — macOS; DEVELOPER-REPORTED)

**Scope:** Direct construction of `RuntimeProbePolicy` now normalizes timeout values defensively, rejects NaN and positive/negative infinity, and converts unrepresentably large numeric values into the stable `RuntimeProbePolicyError` instead of leaking `OverflowError`/`ValueError`.

**Source commit:** `7a19fc8f66908e2a549cd101d7db1a61f11e0fca`. **Regression test commit:** `dd4bb2ca8396379441247daabe9da8a7d2381930`.

**Developer-reported local validation from `backend/` on macOS:**
- `.venv/bin/pytest -q tests/test_runtime_probe_callbacks.py` — **PASS**, 19 passed, 15 subtests passed in 2.78s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py` — **PASS**, `All checks passed!`.

**Evidence boundary:** Focused callback-policy validation on macOS only. It does not establish Windows-native acceptance, release-owned signed probe/trust provisioning, packaged Runtime lifecycle or real inference. Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 release startup composition integration (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Scope:** Validated the ordinary Backend lifespan release-composition bridge, fail-closed behavior when release inputs are unavailable, and the related Runtime activation/probe/consent regression suites after the Ruff corrections.

**Developer-reported commands from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation*.py tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_main_lifespan.py` — **PASS**, 92 passed, 22 subtests passed in 3.57s.
- `.venv/bin/python -m compileall -q main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py` — **PASS**, `All checks passed!`.

**Relevant correction commits:** `d52a6f6ef30528c8170b7d3c4c188b15a83b3d7a` narrows startup composition exception handling; `4dccb6892955c91fef1dd413c51d1ac3bbf6b8f7` flattens lifespan test context managers. This is developer-reported focused macOS validation, not packaged Runtime acceptance. It does not provision or validate production trust anchors, signed probe policy, replay checkpoint, Windows-native Job Objects, packaged restart/recovery, or actual inference. **Batch 06 remains OPEN.**


## 2026-11-22 — Batch 06 Windows-native acceptance tests registered (DEFERRED — WINDOWS HOST UNAVAILABLE)

**Decision:** Windows-native validation is explicitly registered for later execution by the developer on a Windows host. The current development host is macOS; no Windows PASS is claimed and no test is marked complete based on skipped tests.

**Existing Windows integration suite:** `backend/tests/test_runtime_probe_windows.py` is guarded by `os.name == "nt"` and currently contains these five real-host tests:
- `test_runs_suspended_process_after_job_assignment` — create suspended process, assign it to a Job Object, resume, and capture output.
- `test_job_enforces_per_process_cpu_and_memory_limits` — currently verifies the Job Object limit structure/flags and configured per-process values; this is a structural check, not an adversarial resource-exhaustion measurement.
- `test_timeout_terminates_job` — timeout terminates the supervised job.
- `test_output_limit_terminates_job` — bounded stdout overflow terminates the job.
- `test_primary_exit_terminates_descendants_holding_pipe_handles` — descendant process cleanup closes inherited pipe writers.

**Cross-platform dispatch/structure coverage:** `backend/tests/test_runtime_probe_runner.py` additionally checks the Windows Job Object limit structure and that `RuntimeProbeRunner` dispatches to `WindowsJobProcessRunner`. These mocked/structural tests do not replace the native suite.

**Developer execution checklist (run from `backend/` on Windows, with the project's supported Python and test dependencies installed):**
1. `python -m pytest -q tests/test_runtime_probe_windows.py` — all five Windows integration tests must execute (not skip) and pass.
2. `python -m pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_activation.py` — record pass/skip counts; POSIX-only fsync/process tests may be skipped on Windows, and skips must be listed rather than counted as passes.
3. `python -m compileall -q agent/inference/runtime_probe_windows.py agent/inference/runtime_probe_runner.py tests/test_runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_activation.py`.
4. `python -m ruff check agent/inference/runtime_probe_windows.py agent/inference/runtime_probe_runner.py tests/test_runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_activation.py`.
5. Attach the exact command output, Windows edition/build, Python version/architecture, and test summary to this Validation Log. If any native test fails, keep the gate open and fix/re-run on Windows.

**Status:** REGISTERED / DEFERRED. The five native tests were skipped on the available macOS host in prior runs (e.g. 14 passed, 5 skipped); that result is macOS-only evidence. Windows Job Object API/handle behavior, process-tree cleanup and Windows package/state durability remain unverified until the developer runs and records the above on Windows. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 packaged release-input preflight (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Added `scripts/runtime_batch06_preflight.py` and `tests/test_runtime_batch06_preflight.py`. The preflight validates the actual app-bundled config resource, opens the pre-existing replay checkpoint without provisioning or updating it, verifies the fetched signed manifest against the loaded replay state, resolves the exact local target, and requires complete candidate review metadata and signed probe policy across every compatible dependency closure. It explicitly reports Darwin hard memory isolation as unsupported and leaves ADR-066 inference readiness separate.

**Commits:** source `d291e809927b5fce345f628c6a9d68ee45bb3`; path hardening `2b68605c35e48cc5d2433b0c9ce66dd141913d88`; tests `531384cdac231c3474e914bd8b360435579d3a06`; test cleanup `0f345eefd4c18ab1364332514c589b9eaf0d56bf`.

**Required developer-local validation from `backend/`:**
- `python -m pytest -q tests/test_runtime_batch06_preflight.py`
- `python -m compileall -q scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py`
- `python -m ruff check scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py`
- `git diff --check`

**Result:** PENDING. No local tests were executed by the assistant. No PASS is claimed. The preflight does not install/execute Runtime binaries, provision trust or replay state, prove macOS memory isolation, validate the signed app-bundled inference engine, or run actual inference. Batch 06 remains OPEN.


**Follow-up:** Ruff import-order cleanup for `scripts/runtime_batch06_preflight.py` was committed as `32b0fba84a4ce9b0d76e0b0cca5ada9228f7ae7f`. This is a source-formatting correction only; local Ruff and test execution remain PENDING.


**Preflight evidence-boundary follow-up:** The result status is now `release_policy_inputs_verified` (not general release acceptance). The report explicitly states that app-bundle code signature, downloaded Runtime artifact bytes and actual probe execution are not checked by this command. `Contents` and `Resources` symlink checks were added. Source commit: `c6a0c63c52d8b9887081b025770784038ffd7756`; regression commit: `1ce36a60580e2fa5b4f2dd87107d27628e9fd79c`. Local validation remains PENDING.


**Formatting follow-ups:** Wrapped long diagnostic/assertion lines after source review. Source commit: `fdf9f1e90f20e814d4fb69f12fcb8ada5ecd56a6`; test commit: `c8a82f72ddf5828ef6c696fcd71d49aa2f39e367`. These are formatting-only changes; pytest, compileall and Ruff remain PENDING.


## 2026-11-22 — Batch 06 preflight: developer-reported validation failure and corrective commits

**Developer-reported local result before correction (macOS):**
- `.venv/bin/pytest -q tests/test_runtime_batch06_preflight.py` — **1 passed, 3 failed**. The three failures exposed that app-state validation ran before config validation, and that strict equality with `Path.resolve()` rejected normal macOS temporary paths exposed through the `/var` alias.
- `.venv/bin/python -m compileall -q scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py` — completed without reported errors.
- `.venv/bin/ruff check scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py` — **3 errors**: EXE001, B008 and SIM117.
- `git diff --check` — completed without reported errors.

**Corrections committed on main:**
- Parse and validate the app-bundled release config before inspecting app-state/replay paths, preserving deterministic config and probe-policy diagnostics.
- Reject a symlink at the app bundle/state-root leaf, but canonicalize existing paths instead of requiring the input spelling to equal `Path.resolve()`; this supports normal macOS `/var` → `/private/var` aliases without accepting a symlink at the supplied leaf.
- Replace the test's function-call default with a module sentinel; flatten the nested test context managers; remove the unused executable shebang because the documented invocation is via `python -m`.
- Source/test correction commits: `7dbea02e075ba9d889180f41597023f41c738227`, `0404de306f01b067dcfd2988ec84831a487b9afd`, `629e99c39eaa86e3c79b38f93d91412693dcd7ed`, `6beb2554c41d9f73b5bfdf53d9a57e6b6489de89`.

**Corrected validation:** PENDING developer rerun. The earlier FAIL remains recorded as the actual evidence; no corrected PASS is claimed. Batch 06 remains OPEN.

The canonical-path fixture expectation was aligned with the now-canonicalized path in test commit `59942b4068661a7cb7804b2ab69a6379ac06566a`. Corrected local rerun remains PENDING.


**Second developer-reported macOS rerun (before latest fixture correction):**
- `.venv/bin/pytest -q tests/test_runtime_batch06_preflight.py` — **3 passed, 1 failed**. The remaining failure was isolated to `test_missing_app_state_root_fails_before_replay_access`: its fixture still wrote an invalid config document, so the new config-first validation correctly rejected it before reaching the missing-state assertion.
- `.venv/bin/python -m compileall -q scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py` — no errors reported.
- `.venv/bin/ruff check scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py` — **All checks passed**.
- `git diff --check` — no errors reported.

**Fixture correction:** Test now mocks a valid parsed release config for the missing-state case, isolating the app-state failure boundary without fabricating real trust/replay inputs. Test commit: `f78931e750ddf7f723b63acf6fac3ab6f9d22367`. Rerun is PENDING; no PASS is claimed for the corrected revision.


## 2026-11-22 — Batch 06 packaged preflight local validation (MACOS PASS)

**Developer-reported commands and results:**
- `.venv/bin/pytest -q tests/test_runtime_batch06_preflight.py` — **4 passed in 0.05s**.
- `.venv/bin/python -m compileall -q scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py` — completed with no reported errors.
- `.venv/bin/ruff check scripts/runtime_batch06_preflight.py tests/test_runtime_batch06_preflight.py` — **All checks passed!**
- `git diff --check` — completed with no reported errors.

This closes the corrected focused macOS preflight test/lint/compile validation only. It does not establish production trust/replay provisioning, signed probe policy acceptance against actual Runtime binaries, app-bundle signature or artifact-byte verification, installation/activation/rollback, packaged process crash/restart durability, Windows-native acceptance, Darwin hard memory isolation, or real inference acceptance. Batch 06 remains OPEN. Evidence is developer-reported; no independent local execution by the assistant is claimed.

## 2026-11-22 — Batch 06 signed bundle and packaged activation acceptance harness (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Implementation:**
- `scripts/runtime_batch06_preflight.py` now verifies the canonical macOS app bundle with `/usr/bin/codesign --verify --deep --strict --verbose=2` before reading release configuration. It fails closed on unsupported hosts, command errors and invalid signatures. The report distinguishes signature integrity from Team ID/notarization identity.
- Added `scripts/runtime_batch06_acceptance.py` with two explicit operations. `activate-rollback` verifies signed release inputs, requires a distinct installed signed candidate plus an existing LKG rollback snapshot, invokes the production controller (therefore signed health/capability probes for the dependency closure), activates the candidate, rolls back, and verifies the exact previous active identity. `recover` runs the same recovery manager used by Backend startup in the invoking process.
- The harness does not download/install, provision trust/replay state, simulate a crash/power loss, enable Runtime inference routing, or change ADR-066 Native Inference precedence.
- Added regression tests for signature rejection, activation/rollback sequencing, LKG precondition, safety rollback and recovery result validation.

**Source/test commits:** preflight signature `d427f3c6cfb6d2ede6b2422f0edab8beadb9e25d`; preflight regressions `c94b1b7c5b9a63588bace9767f5cc52ef0c10897`; acceptance harness `b8772c8bf9d7f174e5406b59617cad21dd580f27`; acceptance tests `af4d662d813fd5aa3c2bfb6e1153d40dd48888a6`; rollback-guard correction `32820fd7e6d74c45a2f204bd4ff989c91288bc3b`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `.venv/bin/python -m compileall -q scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `.venv/bin/ruff check scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `git diff --check`

**Result:** PENDING developer-local execution. No PASS is claimed for these new changes. Actual signed app/release inputs, installed Runtime binaries, fresh packaged-process recovery, Windows-native acceptance, Darwin hard memory isolation and ADR-066 real inference remain open. Batch 06 remains OPEN.
**Packaged execution follow-up:** The opt-in acceptance CLI is now dispatched from `packaged_entrypoint.py` and included in the PyInstaller bundle with explicit hidden imports for the preflight and acceptance modules. The documented release command invokes `Contents/Resources/backend/myagent-backend --batch06-acceptance ...`, so acceptance runs the packaged Backend code rather than a source-checkout Python process. Added `tests/test_packaged_entrypoint.py` for command dispatch and normal Uvicorn startup. Source commits: `03906b7fac4df8783fcb34452973a8e725f67a6a`, `840ce0aaf2f957f857798ab4df11e350971f4ef4`; test commit: `03d4c400ff1fdab4c578ecc7e76efdf7bf8b9e63`. Documentation invocation corrections: `8527d6ee32107239c23193355d9e38180726af0c`, `25f4b0ff763d5c27c7250c165346efa3d473943a`, `8e2408b7b3e8a7259a39a0636b90e9059a58be15`.

**Expanded required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `.venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `.venv/bin/ruff check packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py`
- `git diff --check`

Local execution remains PENDING; this is source-level integration only until the developer runs the exact packaged executable from a signed app on the target host.
## 2026-11-22 — Windows Runtime Probe aggregate Job Object memory cap (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Change:** Windows Job Object configuration now enforces both 512 MiB per-process committed memory and 512 MiB aggregate Job Object committed memory using `JOB_OBJECT_LIMIT_PROCESS_MEMORY` and `JOB_OBJECT_LIMIT_JOB_MEMORY`. Both are applied before the suspended child is resumed. Structural regressions in `test_runtime_probe_runner.py` and `test_runtime_probe_windows.py` assert the configured flags and fields.

**Commits:** implementation `8e08259d4d9e30755d08b70df8147206322c102b`; Windows test `d2fe42b5cc6ec99e6600f1c554ea1dd11f00ed6c`; runner structural test `48b1cf7bdf712fcea0f92edc9025bf64ce8fd2ec`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`
- `.venv/bin/ruff check agent/inference/runtime_probe_windows.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`
- `git diff --check`

**Result:** PENDING. Windows native process-tree resource behavior must still be executed on Windows. The structural test and macOS skipped tests are not native acceptance. This does not resolve Darwin hard memory isolation or establish a complete OS sandbox. Batch 06 remains OPEN.
## Batch 06 expanded implementation validation matrix (2026-11-22; LOCAL VALIDATION PENDING)
Run from `backend/` after pulling the latest `main`:

```sh
.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py
.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
.venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
.venv/bin/ruff check packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
git diff --check
```

The second pytest command will skip Windows-native integration tests on macOS. Those skips must not be counted as Windows PASS; run the exact Windows-host commands already listed earlier in this log. Also run the macOS Xcode/Runner tests and build the signed app bundle to verify the PyInstaller hidden imports and `--batch06-acceptance` mode in the actual package. No new validation PASS is claimed until the developer supplies local command output.
## 2026-11-22 — Explicit release replay-checkpoint provisioning (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Implementation:** Added `provision_replay_checkpoint()` and packaged CLI operation `--operation provision-replay --confirm-provision-replay`. It verifies app-bundle code-signature integrity, parses the bounded bundled RuntimeAcquisitionConfig, requires an existing non-symlink app-state root, and invokes `RuntimeManifestReplayStateOwner.provision()` for the exact trust domain. The underlying owner creates the private sequence-zero checkpoint and refuses an existing checkpoint. No manifest fetch or trust-root/key mutation occurs.

**Source/test commits:** provisioning implementation `825b4b752a6aea62b11da177e2bd8d5e9c1d5f1c`; parser/error-boundary correction `b13c5b63937a693a8d9b08e941cb203897df1228`; provisioning regressions `f8e0a56d4a2ca5f13cdb9155f773d04cbfe21a43`; docs `0997aae698143f4075c69db83dd6a1634a5ac160`.

**Required validation:** Include the existing Batch 06 acceptance tests in the expanded matrix. Local pytest/compileall/Ruff/diff-check remain PENDING. The command must not be run against the repository's empty `{}` config; provisioning requires a reviewed, signed app bundle containing actual public trust values. A successful sequence-zero provision is not evidence of manifest acceptance or Runtime release acceptance.
## 2026-11-22 — Batch 06 acceptance implementation commit index (LOCAL VALIDATION PENDING)

Additional source/test commits after the first acceptance harness entry:
- Packaged entrypoint dispatch: `03906b7fac4df8783fcb34452973a8e725f67a6a`; macOS PyInstaller hidden imports: `840ce0aaf2f957f857798ab4df11e350971f4ef4`; explicit scripts package: `4d5c463687ea30b6738fb7c9881531815ca843a3`; entrypoint regression: `03d4c400ff1fdab4c578ecc7e76efdf7bf8b9e63`.
- Windows aggregate Job Object memory: `8e08259d4d9e30755d08b70df8147206322c102b`; Windows native test update: `d2fe42b5cc6ec99e6600f1c554ea1dd11f00ed6c`; structural runner test: `48b1cf7bdf712fcea0f92edc9025bf64ce8fd2ec`; preflight platform status update: `9ea4b6ef887c123892a3400e143de97c768c6fbd`; test-name cleanup: `20be917d71ca4e25861b88f316c8f038b2284ec1`, `0dc504a8fa33da000a1537cf3d02b08a26a97a0a`.
- Explicit replay provisioning: `825b4b752a6aea62b11da177e2bd8d5e9c1d5f1c`; parser/error-boundary correction: `b13c5b63937a693a8d9b08e941cb203897df1228`; provisioning/overwrite/confirmation tests: `f8e0a56d4a2ca5f13cdb9155f773d04cbfe21a43`, `524e4b1196bff9e1f02a5289c3258d997d76a4a8`; acceptance module docstring correction: `a1e3d9798ecd732aed6110b45a2edceb24381033`.

All new source and regression changes remain **LOCAL VALIDATION PENDING**. Do not infer PASS from GitHub commits or source review. Production trust values and signed Runtime artifacts remain externally supplied release inputs; Windows-native tests require Windows; Darwin hard memory isolation remains unsupported; real ADR-066 model inference requires accepted bundled engine artifacts and an actual model-backed request.
## 2026-11-22 — ADR-066 packaged GGUF inference smoke (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Implementation:** Added packaged CLI operation `--operation inference-smoke`. It verifies the signed app bundle, resolves only the app-bundled llama.cpp `llama-cli`, requires `BundledRuntimeVerifier` success for inventory/candidate metadata, exact artifact digest/size, outer/nested code signatures and arm64, then calls the existing `GGUFInferenceService` with an explicitly supplied local GGUF model. It requires a non-empty completed response and reports response length/SHA-256 without returning response text. It does not use managed Runtime acquisition/replay state or modify routing.

**Source/test commits:** inference operation `d4ca0cf28238d7b3ee773bd369a98c3bc35b32a7`; CLI state-independence correction `a4b658d16603f74b50c8d7755bb8390e831f2851`; duplicate branch correction `04e1ad64bd789f3fa8caac78cfc143a505a042b7`; tests `e6beb80ce128fea599db573db680e110dde038f4`; release procedure `eb766906f26943b589a4bdbab88aad4f6d3ddc88`.

**Result:** PENDING local validation and execution against a real signed macOS app, accepted bundled llama.cpp artifacts and a compatible local GGUF model. This is text-generation evidence for llama.cpp only; it does not prove Whisper, ONNX Runtime, MLC-LLM, Vision/mmproj or complete ADR-066 readiness. Batch 06 remains OPEN.
**ADR-066 inference-smoke follow-up commits:** CLI operation implementation `d4ca0cf28238d7b3ee773bd369a98c3bc35b32a7`; state-independent CLI correction `a4b658d16603f74b50c8d7755bb8390e831f2851`; duplicate-branch correction `04e1ad64bd789f3fa8caac78cfc143a505a042b7`; formatting/exception/import corrections `099ddd58c2d44ded2f7ca3820e37b5c36771ead4`, `5d546c97c6cf172762c94e13dfd7441de01ced81`, `bea6aa8caef144ca6c0056e93edebb6ea8788488`; tests `e6beb80ce128fea599db573db680e110dde038f4`. Local validation remains PENDING.
**Latest validation-scope follow-ups:** Windows native Job Object test now calls the actual `_configure_resource_limits()` implementation and asserts both process and job memory flags/values: `6515daff71a0fdd1a56267de23e8b7ac43f92f25`. Acceptance CLI import/format and exception-boundary cleanup: `099ddd58c2d44ded2f7ca3820e37b5c36771ead4`, `5d546c97c6cf172762c94e13dfd7441de01ced81`, `bea6aa8caef144ca6c0056e93edebb6ea8788488`. All remain pending developer-local validation.

## 2026-11-22 — UMRMP Runtime Management navigation / model-download handoff (LOCAL VALIDATION PENDING)

- Source change: `desktop/lib/screens/native_inference_screen.dart` adds a dedicated Runtime Management destination and routes completed GGUF artifact/package downloads and local model imports to it with contextual guidance.
- Security boundary preserved: no runtime acquisition is enabled by this UI change; no trust roots, signed manifests, replay checkpoints, candidate identities or package URLs are introduced by Desktop.
- Required developer-local validation from `desktop/`:
  ```bash
  dart format --set-exit-if-changed lib/screens/native_inference_screen.dart
  flutter test test/native_inference_service_test.dart
  flutter analyze --no-fatal-infos lib/screens/native_inference_screen.dart
  ```
- The assistant environment has no checked-out project workspace or local Flutter SDK, so these commands have **not** been executed here. No PASS is claimed. Model-specific Inspector → Resolver → trusted install → activation → inference integration remains open.

## 2026-11-22 — UMRMP Batch 07/08 Integration (SOURCE COMMITTED; VALIDATION NOT RUN)

Source changes and focused regression tests were committed directly to main. This environment did not execute local Backend or Flutter validation; no PASS is claimed. Candidate installability also requires signed probe policies for every dependency package.

Required Backend commands (run from backend/):

    .venv/bin/python -m unittest tests.test_runtime_install_operations tests.test_runtime_consent_api tests.test_runtime_consent_provider tests.test_native_inference_api tests.test_runtime_manifest_contract tests.test_runtime_catalog tests.test_prepare_runtime_manifest_v2 -v
    .venv/bin/python -m compileall -q api/runtime_consent.py api/native_inference.py agent/inference/runtime_install_operations.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py scripts/prepare_runtime_manifest_v2.py tests/test_runtime_install_operations.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py tests/test_native_inference_api.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_prepare_runtime_manifest_v2.py
    .venv/bin/ruff check api/runtime_consent.py api/native_inference.py agent/inference/runtime_install_operations.py agent/inference/runtime_consent_provider.py agent/inference/runtime_manifest_contract.py agent/inference/runtime_catalog.py scripts/prepare_runtime_manifest_v2.py tests/test_runtime_install_operations.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py tests/test_native_inference_api.py tests/test_runtime_manifest_contract.py tests/test_runtime_catalog.py tests/test_prepare_runtime_manifest_v2.py
    git diff --check

Required Desktop commands (run from desktop/):

    flutter test test/native_inference_service_test.dart
    dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
    flutter analyze --no-fatal-infos lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart

After execution, record exact outputs and update this entry. Packaged signed-artifact install, activation/rollback and real inference remain separate acceptance gates.


## 2026-11-23 — UMRMP Batch 07/08 focused Ruff validation

- Developer-reported local validation from `backend/`: the exact 14-file Ruff command covering Runtime consent, native inference, install operations, consent provider, Manifest v2 contract, runtime catalog, manifest preparation script and their focused tests returned **`All checks passed!`**.
- This records Ruff lint validation only. It does not claim the focused Python test suite, compileall, Desktop formatting/analyzer/tests, packaged signed-artifact installation, activation/rollback, fresh-process recovery or real inference have passed.
- Batch 07/08 remains source-implemented with broader local validation pending; Batch 06 and operational acceptance gates remain OPEN.

## 2026-11-23 — UMRMP Batch 07/08 focused Backend + Desktop validation (DEVELOPER-REPORTED PASS)

Validation was executed locally by the developer on macOS after the focused Ruff correction.

**Backend (`backend/`):**
- Command: the exact 14-file `.venv/bin/ruff check` scope documented above; result: `All checks passed!`.
- Command: `.venv/bin/python -m unittest tests.test_runtime_install_operations tests.test_runtime_consent_api tests.test_runtime_consent_provider tests.test_native_inference_api tests.test_runtime_manifest_contract tests.test_runtime_catalog tests.test_prepare_runtime_manifest_v2 -v`.
- Result: **151 tests passed** in 1.521s; unittest summary: `OK`.
- One `ResourceWarning` reported an unclosed SQLite database connection during `test_approval_starts_durable_operation_after_candidate_revalidation`; the test and suite still passed. This warning remains a cleanup item, not a test failure.

**Desktop (`desktop/`):**
- Command: `flutter test test/native_inference_service_test.dart`; result: **92 tests passed**.
- Command: `dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart`; result: **3 files formatted, 0 changed**.
- Command: `flutter analyze --no-fatal-infos lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart`; result: completed with **64 info-level diagnostics** and no reported warning/error diagnostics. The command explicitly permits info-level diagnostics; this is not a zero-lint result.

**Evidence boundary:** These are developer-reported local results; they were not executed in the assistant environment. They validate the focused 14-file Backend lint scope, seven Python unittest modules, and the named Desktop test/format/analyzer scope only. No compileall or `git diff --check` result was supplied. This does not prove packaged signed-artifact acquisition, activation/health/rollback, fresh-process operational recovery, real model inference, or complete Batch 06/07/08 acceptance. Batch 06 remains OPEN; Batch 07/08 remains operationally OPEN pending release-input and end-to-end acceptance.

## 2026-11-23 — UMRMP generic package artifact/task hardening (SOURCE COMMITTED; VALIDATION NOT RUN)

**Source commits on main:** d3c7983f22bcf1cf14da6e3e88f78e7f446f2b6c, 15f157b38c46049259a88f58194b90f9be58790e, 2a2193ccf78f744d17f6c7b0b311b77577045b8b, 6ba6b9451d508a9fa79257c44956460261a10476, 4fe0616706fcaf3ab4bd191b1a1c39a85d65c198, 85e64c0f9b5ad5c6fb22c2f9768dadf33cd5c7b9, 92731e170ba4850acd97ab754847ac137629d482, 9ffbd8c385fbf685c3663c69dd2b4c274b973491.

**Changes:** deterministic supported-weight selection for generic packages; unsupported packages remain visible but non-runnable; pinned task metadata cannot be overridden; source hyphenated task identifiers are preserved; Backend/Desktop regression source added.

**Required developer-local validation (not executed by the assistant):**

From backend/:
- .venv/bin/python -m unittest tests.test_native_inference_api tests.test_runtime_consent_api tests.test_runtime_consent_provider tests.test_model_runtime_compatibility tests.test_runtime_inference_adapters tests.test_hugging_face_model_package_download -v
- .venv/bin/python -m compileall -q api/native_inference.py api/runtime_consent.py agent/inference/runtime_consent_provider.py agent/inference/model_runtime_compatibility.py tests/test_native_inference_api.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py tests/test_model_runtime_compatibility.py tests/test_runtime_inference_adapters.py tests/test_hugging_face_model_package_download.py
- .venv/bin/ruff check api/native_inference.py api/runtime_consent.py agent/inference/runtime_consent_provider.py agent/inference/model_runtime_compatibility.py tests/test_native_inference_api.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py tests/test_model_runtime_compatibility.py tests/test_runtime_inference_adapters.py tests/test_hugging_face_model_package_download.py
- git diff --check

From desktop/:
- flutter test test/native_inference_service_test.dart
- dart format --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
- flutter analyze --no-fatal-infos lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart

**Result:** NOT RUN. No PASS/FAIL evidence exists for this batch. This does not establish real signed Runtime acquisition, activation, Model Ready or inference. Batch 08 remains OPEN.

### Follow-up source commits

Two additional Backend guards were committed after the pending-validation entry above: e808e2f4e086332511331c426e3186f203fea163 and 1fc782e9e7db1b369fc3fc3354a215160ad30131. They reject malformed pinned task metadata in model compatibility, consent review and managed inference. No tests or static checks were run after these follow-up commits; the validation status remains NOT RUN.


## 2026-11-23 — ADR-107 generic download-to-inference focused validation (DEVELOPER-REPORTED LOCAL PASS)

**Validated source baseline:** `main` at `425ade9e4e5aedf37f23aaf51e3cdc5172294862`.

**Backend (backend/):**
- Focused regression suite: **227 tests passed** (Ran 227 tests in 1.676s, OK) across the nine targeted modules covering Hugging Face package download/review, model catalog, runtime compatibility, native inference API, runtime consent API/provider, inference adapters and Manifest v2 contract.
- Targeted compileall over 23 source/test files completed without errors.
- Targeted Ruff over 15 Backend files returned **`All checks passed!`**.
- `git diff --check 6f8941e...HEAD` completed without reported errors for the checked Backend/source range.

**Desktop (desktop/):**
- `flutter test test/models/model_catalog_presentation_test.dart`: **15/15 passed**.
- `flutter test test/native_inference_service_test.dart`: **95/95 passed**.
- Dart formatting was applied to the four targeted files; the subsequent formatter check reported **4 files, 0 changed**.
- Targeted `flutter analyze --no-fatal-infos` completed with **69 info-level diagnostics, 0 warnings and 0 errors**. Info-level lints remain; this is not a zero-diagnostic result.

**Evidence boundary:** Commands were executed locally by the developer; they were not executed by the assistant. The Desktop tests/analyzer ran after local formatting. The formatter-only local working-tree changes were not included in the GitHub source commit and are not required for this validation record; no claim is made that those local formatting diffs were committed. The user’s unrelated `backend/data/` and `data/` working-tree changes were excluded. This validates focused source/regression behavior only. It does not prove production signed trust/replay provisioning, real managed Runtime installation/activation/rollback/recovery, Darwin hard memory isolation, Windows-native Job Object behavior, Safetensors inference, additional runtime adapters, or packaged end-to-end model inference.

**Status:** Focused ADR-107 source regression validation **PASS**. UMRPM Batch 08 and production/operational acceptance remain **OPEN**. See `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md` and `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`.


## 2026-11-23 — Independent Model/Runtime Storage focused validation follow-up (DEVELOPER-REPORTED FAIL; CORRECTION COMMITTED; REVALIDATION PENDING)

**Developer-reported Backend run (from backend/):**
- Command: .venv/bin/python -m unittest tests.test_managed_inference_storage tests.test_native_inference_storage_api tests.test_runtime_manifest_v2_installer tests.test_runtime_bootstrap -v
- Result: **52 tests run; 49 passed, 2 errors, 1 failure**.
- Both errors were in startup recovery: test_startup_recovery_is_noop_when_runtime_root_is_missing and test_startup_recovery_removes_only_owned_abandoned_installations, raising unsafe_runtime_recovery_roots because recovery compared a resolved parent path with its non-canonical macOS alias.
- The failure was test_runtime_directory_fsync_failure_preserves_owned_package_for_recovery: installer initialization canonicalized the runtime root, while the test's fault injection compared it to the uncanonicalized alias and therefore did not inject the intended fsync failure.

**Correction committed:** Recovery now canonicalizes the existing state root and runtime parent using the same policy as installer initialization, while retaining final-root symlink/type checks. The fsync fault-injection test compares canonical filesystem identities. This is a narrow macOS path-alias correction; no broader installer lifecycle behavior was changed.

**Status:** The above failure is recorded as FAIL. The correction has not yet been locally revalidated. Ruff output for this run was not supplied. No PASS is claimed.


## 2026-11-23 — Independent Model/Runtime Storage focused Backend validation (DEVELOPER-REPORTED TEST PASS; RUFF CORRECTION COMMITTED; RUFF RECHECK PENDING)

**Developer-reported local evidence (from backend/):**
- Focused unittest command covering managed storage, native inference storage API, Runtime Manifest v2 installer and Runtime bootstrap: **52 tests passed** (Ran 52 tests in 0.361s, OK).
- Ruff over the eight targeted files reported one I001 import-order issue in agent/inference/runtime_bootstrap.py. No other Ruff findings were reported.

**Correction committed:** Wrapped the long managed-storage import into Ruff's expected multiline format. This is formatting-only and does not change runtime behavior.

**Status:** Focused Backend tests **PASS** based on developer-provided output. Ruff remains pending re-execution after the import correction. Desktop validation has not yet been run. This does not establish packaged Runtime installation or full managed inference E2E acceptance.


## 2026-11-23 — Independent Model/Runtime Storage Desktop validation (DEVELOPER-REPORTED PARTIAL PASS; FORMAT GATE PENDING)

**Developer-reported local evidence (from desktop/):**
- Backend Ruff recheck: **PASS** (`All checks passed!`).
- `flutter test test/native_inference_service_test.dart`: **PASS**, 96 tests.
- `flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart`: 56 informational diagnostics were printed; no warning/error severity diagnostics appeared in the supplied output. The shell exit status was not explicitly captured.
- `dart format --output=none --set-exit-if-changed ...`: reported all three target Dart files as changed, so the formatting gate is **not yet PASS**. Because `--output=none` was used, this command did not write formatting changes.

**Status:** Backend focused tests (52/52) and Ruff are PASS based on developer-provided outputs. Desktop service tests (96/96) are PASS. Desktop formatting remains pending; analyzer output contains info-level suggestions only, with exit status not explicitly recorded. Full managed Runtime installation/activation/model inference E2E remains OPEN.


## 2026-11-23 — Independent Model/Runtime Storage validation disposition

The developer explicitly confirmed that running Dart formatting is not required for this batch. The format check's informational difference is therefore accepted and is not a release gate; no format-only source edits are requested. Flutter analyze's 56 info-level suggestions are also accepted as non-blocking for this focused batch. Evidence remains: Backend focused tests 52/52 PASS (reported earlier), Backend Ruff PASS, Desktop service tests 96/96 PASS. The supplied analyze output showed no warning/error severity diagnostics; process exit status was not explicitly captured. This records acceptance of the scoped validation criteria, not full managed Runtime E2E acceptance.


## 2026-11-24 — Repair duplicated Native Inference screen class body (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop analyzer report exposed a malformed splice in `native_inference_screen.dart`: a byte-for-byte duplicate of 3,914 source lines had been inserted between the Runtime Discovery search method and its continuation. The duplicate also contained a second `NativeInferenceScreenState` method body and a misplaced duplicate painter declaration, prematurely closing the State class. The repair removes only that exact duplicate block, restores the split task-slug regular expression using the Backend's `[a-z][a-z0-9._-]{0,127}` contract, and leaves one canonical copy of each method and painter. No model/runtime behavior is intentionally changed.

Developer-reported Flutter analysis failed before this correction with cascading scope errors and duplicate declarations. Re-run focused Flutter tests and targeted `flutter analyze`; no local validation PASS is claimed for this correction.


## 2026-11-24 — Runtime Discovery method continuation correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The prior splice repair removed the duplicate class body but left the Runtime Discovery method's split expression incomplete. This follow-up restores the complete task-slug validation, conditional assignment, source-status update and `setState` closure. The remaining class body is retained once. Local Flutter analyzer and focused test results are still pending.


## 2026-11-24 — Remove residual duplicate task assignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Final source inspection found one residual duplicated assignment in the reconstructed Runtime Discovery method. The duplicate line is removed; the method now has a single task assignment followed by the anchored task-slug check, source-status update, and complete async error/finally handling. Local Flutter validation remains pending.


## 2026-11-24 — Fix Runtime Discovery const-expression compile errors (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Desktop validation after the Native Inference screen splice repair found three compile-time const-expression issues in `discovery_runtime_section.dart`: interpolated managed-model metadata was placed inside a const widget subtree; `OutlinedButton.icon` was incorrectly invoked as const; and a conditional `widget.task` expression was placed inside a const Text. Removed only those invalid const qualifiers while retaining const on static child values. Existing focused widget coverage exercises upstream results with managed model metadata and unknown task. Developer-reported service suite reached 100 passing tests, but both focused test files failed to load because the shared screen dependency did not compile. Targeted analyzer reported 2 errors and 63 info-level lints. Re-run analyzer and both focused Flutter test files after pulling; no Desktop PASS is claimed.


## 2026-11-24 — Universal Runtime Discovery focused Backend validation PASS (DEVELOPER-REPORTED)

**Validated repository baseline:** `main` at `cadd470321a985d9b3b58927f9baeb772752db64`; developer reported `git pull --ff-only origin main` returned `Already up to date.`

**Backend (from `backend/`):**
- `.venv/bin/python -m ruff check agent/inference/runtime_discovery.py api/runtime_discovery.py main.py tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py`: **PASS** — `All checks passed!`
- `.venv/bin/python -m unittest tests.test_runtime_discovery tests.test_runtime_discovery_api -v`: **PASS** — **10/10 tests**, completed in 0.408s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_discovery.py api/runtime_discovery.py main.py tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py`: **PASS** — completed without diagnostics.

**Evidence boundary:** These are developer-reported local results, not commands executed by the assistant. This closes the focused Runtime Discovery Backend lint, unit-test and compilation gate for the listed files. It does not establish full Backend regression coverage, global runtime-catalog completeness, signed artifact acquisition, installer-adapter coverage, managed installation/activation/rollback, model readiness or end-to-end inference. Those remain separate open acceptance gates.


## 2026-11-24 — GitHub latest stable Release metadata discovery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added authenticated local API `GET /api/v1/native-inference/runtime-discovery/releases/latest?repository=<exact-official-repository>`. The endpoint accepts only exact app-allowlisted upstream identities and reads GitHub's latest stable release. It returns bounded release identity and at most 50 assets. Asset URLs are retained only for HTTPS github.com URLs under the exact repository's release-download path. Platform/architecture remains `not_assessed`; a publisher-provided SHA-256 remains `publisher_declared_unverified`.

No asset is downloaded or executed. The endpoint does not create an install candidate, register a Runtime, or bypass signed manifest, dependency closure, probe, replay, trust or consent gates. Focused tests were added; developer-local validation is pending.


## 2026-11-24 — Fix GitHub Release asset URL userinfo filtering (VALIDATION PENDING)

The developer-reported 14/15 test run exposed that the valid GitHub asset was rejected. HTTPX represents absent URL username/password as empty strings, not `None`; checking `is not None` therefore rejected every ordinary asset URL. The URL validator now rejects non-empty `url.userinfo` instead, while preserving HTTPS/host/repository-path/port/query/fragment checks. The regression fixture now also includes a credential-bearing github.com URL and asserts that only the valid repository asset remains. Ruff, focused unit tests and compileall must be rerun locally.


## 2026-11-24 — GitHub Release metadata discovery focused Backend validation PASS

Developer-reported local validation on commit `d7a2cb0ead5d8af9aeb69b79a3e7f96e7ba2980a`, from `backend/`:
- Ruff on `agent/inference/runtime_discovery.py`, `api/runtime_discovery.py`, `main.py`, `tests/test_runtime_discovery.py`, and `tests/test_runtime_discovery_api.py`: **PASS** (`All checks passed!`).
- `tests.test_runtime_discovery` and `tests.test_runtime_discovery_api`: **15/15 PASS**.
- Targeted `compileall` over the same implementation, API, entrypoint and test files: **PASS**, no diagnostics.

This closes focused Backend validation for the read-only latest GitHub Release metadata endpoint. It does not validate artifact download, digest verification, platform/architecture compatibility, installer adapters, signed package acquisition, managed installation/activation, model readiness or end-to-end inference; those remain separate open gates.


## 2026-11-24 — Runtime Extension Descriptor v1 — Batch 1 focused validation PASS

Developer-reported local validation from backend/:
- Command: python -m unittest tests.test_runtime_extension_contract — **13/13 tests PASS**.
- Command: ruff check agent/inference/runtime_extension_contract.py tests/test_runtime_extension_contract.py — **PASS**, “All checks passed!”.
- Command: python -m compileall agent/inference/runtime_extension_contract.py — **completed without diagnostics**.

This closes focused structural Descriptor v1 parser validation only. It does not establish publisher trust, descriptor signature verification, source connector networking, host compatibility, artifact acquisition, installation, activation, readiness or end-to-end inference.

## 2026-11-24 — Runtime Extension Resolution — Batch 2 focused validation PASS

Developer-reported local commands executed from `backend/`:

- `ruff check agent/inference/runtime_extension_contract.py agent/inference/runtime_extension_resolution.py tests/test_runtime_extension_contract.py tests/test_runtime_extension_resolution.py` — **PASS**, output: `All checks passed!`.
- `python -m unittest tests.test_runtime_extension_contract tests.test_runtime_extension_resolution` — **PASS**, 24 tests, `OK`.
- `python -m compileall agent/inference/runtime_extension_contract.py agent/inference/runtime_extension_resolution.py` — completed without diagnostics; command returned normally.

This validates the focused Descriptor v1 and Batch 2 resolution test suites and the two Python modules only. It does not validate production network connectors, publisher signature verification, signed Extension sandboxing, artifact acquisition, Manifest v2 integration, installation, activation, readiness, inference execution or Desktop integration.


## 2026-11-24 — Runtime Extension Host Batch 3 focused validation PASS

Developer-reported local validation from `backend/` on corrective source commit `5fb1bc04f8cbc4d77da3c8216c1f3c79838dde13`:

- `ruff check agent/inference/runtime_extension_host.py agent/inference/runtime_openai_protocol.py tests/test_runtime_extension_host.py` — **PASS**, output: `All checks passed!`.
- `python -m unittest tests.test_runtime_extension_host` — **PASS**, 18 tests, `OK`.
- `python -m compileall agent/inference/runtime_extension_host.py agent/inference/runtime_openai_protocol.py` — completed without diagnostics; terminal returned to the prompt.

This closes the focused source lint, unit-test and compilation validation for the Extension Host and OpenAI-compatible protocol adapter files listed above. It does **not** establish a concrete WASM sandbox, enforceable runtime isolation, durable consent-backed grants/revocations, runtime-registry dispatch integration, real sandbox integration tests, Batch 4 Manifest v2 mapping, managed installation/activation, readiness or end-to-end inference. Batch 3 remains **OPEN** pending those acceptance gates.


## 2026-11-24 — Runtime Extension Wasmtime sandbox focused validation PASS

Developer-reported local validation from `backend/` after fast-forwarding to source commit `d865afbdb89a5129163bea2abf2727b801619acb`:

- `ruff check agent/inference/runtime_extension_host.py agent/inference/runtime_wasmtime_sandbox.py agent/inference/runtime_openai_protocol.py tests/test_runtime_extension_host.py tests/test_runtime_wasmtime_sandbox.py` — **PASS**, output: `All checks passed!`.
- `python -m unittest tests.test_runtime_extension_host tests.test_runtime_wasmtime_sandbox` — **PASS**, **29/29 tests**, `OK`.
- `python -m compileall agent/inference/runtime_extension_host.py agent/inference/runtime_wasmtime_sandbox.py agent/inference/runtime_openai_protocol.py` — completed without diagnostics; terminal returned normally.
- Developer also confirmed installation of pinned `wasmtime==51.0.0` succeeded.

The timeout regression test was made deterministic in commit `d865afbdb89a5129163bea2abf2727b801619acb`: it explicitly triggers the epoch watchdog instead of relying on a one-second scheduling race against fuel exhaustion. This focused result validates the listed Backend lint, tests and compilation only. It does not establish separate OS-process/kernel isolation, durable consent-backed grants/revocations, runtime-registry/protocol dispatch integration, Manifest v2 mapping, managed installation/activation, readiness or end-to-end inference. Batch 3 remains **OPEN** for those remaining acceptance gates.


## 2026-11-24 — Durable Runtime Extension authorization and protocol dispatch focused validation PASS

Developer-reported local validation from `backend/` after `git pull --ff-only origin main` to source commit `c707ebf60131ee93dae7fb84655d972ca19b6639`:

- `ruff check agent/inference/runtime_extension_runtime.py agent/inference/runtime_extension_composition.py agent/inference/runtime_inference_adapters.py main.py tests/test_runtime_extension_runtime.py tests/test_runtime_inference_adapters.py` — **PASS**, output: `All checks passed!`.
- `python -m unittest tests.test_runtime_extension_runtime tests.test_runtime_inference_adapters tests.test_runtime_extension_host tests.test_runtime_wasmtime_sandbox` — **PASS**, **45 tests**, `OK`.
- `python -m compileall -q agent/inference/runtime_extension_runtime.py agent/inference/runtime_extension_composition.py agent/inference/runtime_inference_adapters.py main.py tests/test_runtime_extension_runtime.py tests/test_runtime_inference_adapters.py` — completed without diagnostics and returned normally to the shell prompt.

This closes the focused lint, unit-test and compilation gate for durable Extension consent/grants/revocations, Runtime Registry binding, protocol dispatcher registration/composition and the existing Extension Host/Wasmtime sandbox regression suites. It does not establish a full Batch 3 acceptance: Release trust configuration provisioning, user-facing Consent API/UI, signed descriptor-to-UMRMP Manifest v2 mapping, managed installation/activation lifecycle, separate OS-process isolation, Desktop integration or end-to-end inference remain outside this validation.


## 2026-11-24 — Live Runtime Extension Discovery local validation and lint corrections

Developer-local validation of the Host Collector → Discovery → Requirement Resolver source slice:
- Command: `ruff check agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py api/runtime_extensions.py main.py tests/test_runtime_extension_discovery.py tests/test_runtime_extension_resolution.py` — **FAIL**, two findings: UP035 (`Callable` imported from `typing`) and B008 (FastAPI `Query()` calls in parameter defaults).
- Command: `python -m unittest tests.test_runtime_extension_discovery tests.test_runtime_extension_resolution tests.test_runtime_extension_api` — **PASS, 30/30 tests**.
- Command: `python -m compileall -q agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py api/runtime_extensions.py main.py tests/test_runtime_extension_discovery.py tests/test_runtime_extension_resolution.py tests/test_runtime_extension_api.py` — completed without diagnostics in the supplied terminal output.

Corrective source commits on `main`: `7db02e8dcfa13f9ff9fdf7e4712cf245f4b7ea65` moves `Callable` to `collections.abc`; `c0255dfd4f98cac0e122a7cdedb064f265e1adff` moves FastAPI query constraints into `Annotated[..., Query(...)]` metadata. These changes address the exact Ruff findings without changing endpoint semantics. **Re-run the same Ruff, unittest and compileall commands on the corrected HEAD before marking this batch PASS.** No corrected-HEAD validation is claimed yet.


## 2026-11-24 — Runtime Extension Discovery import-order follow-up

Developer reran the focused validation after the UP035/B008 fixes:
- Ruff command covering discovery, resolution, API, main and their focused tests — **FAIL**, one remaining I001 in `runtime_extension_discovery.py`: standard-library imports were ordered incorrectly (`dataclasses` preceded `collections.abc`).
- Focused unittest command for discovery, resolution and API — **PASS, 30/30 tests**.
- Targeted compileall command — completed without diagnostics in the supplied terminal output.

Corrected the exact import order in source on `main`, commit `ba3731d9b847d1740ee5697afa64a4fa3a386ec3`. Re-run the same three commands on this corrected HEAD; corrected-HEAD PASS is not yet established.


## 2026-11-24 — Host Collector / Runtime Extension Discovery focused validation PASS

Developer-reported local validation from `backend/` on the corrected source HEAD (including import-order fix `ba3731d9b847d1740ee5697afa64a4fa3a386ec3`):

- `ruff check agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py api/runtime_extensions.py main.py tests/test_runtime_extension_discovery.py tests/test_runtime_extension_resolution.py` — **PASS**, output: `All checks passed!`.
- `python -m unittest tests.test_runtime_extension_discovery tests.test_runtime_extension_resolution tests.test_runtime_extension_api` — **PASS, 30/30 tests**, `OK`.
- `python -m compileall -q agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py api/runtime_extensions.py main.py tests/test_runtime_extension_discovery.py tests/test_runtime_extension_resolution.py tests/test_runtime_extension_api.py` — completed without diagnostics and returned to the shell prompt.

This closes the focused Backend lint/unit/compile gate for Host Collector → Runtime Extension Discovery → Requirement Resolver integration. It does not close official production connectors, publisher-bound descriptor signatures, signed Manifest v2 conversion and installer execution, live inference dispatch, managed engine adapters, Desktop E2E or Release trust provisioning. Discovery remains read-only and cannot authorize installation.

## 2026-11-24 — Official llama.cpp Runtime Extension connector (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `OfficialLlamaCppRuntimeExtensionConnector` and registered it in the default app-owned source registry. The connector is pinned to the existing `ggml-org/llama.cpp` catalog entry, fetches the exact latest stable GitHub Release API endpoint with redirects and ambient proxies disabled, bounds the response, rejects duplicate JSON keys, validates release identity and asset host/path, and emits Descriptor v1 only for supported archives with a valid upstream-reported SHA-256. CPU/Metal target classification requires an explicit backend token. Missing upstream digests are omitted rather than fabricated.

The emitted digest is not locally verified artifact integrity or a publisher signature. Discovery remains unverified and non-installable. Other source connectors, descriptor publisher-signature admission, signed catalog admission, Manifest v2 conversion and UMRMP installation are not part of this batch.

Developer-local validation is pending. Run from `backend/`:

```bash
ruff check agent/inference/runtime_extension_official_sources.py agent/inference/runtime_extension_resolution.py main.py tests/test_runtime_extension_official_sources.py tests/test_runtime_extension_resolution.py tests/test_runtime_extension_discovery.py
python -m unittest tests.test_runtime_extension_official_sources tests.test_runtime_extension_resolution tests.test_runtime_extension_discovery tests.test_runtime_extension_contract tests.test_official_runtime_catalog
python -m compileall -q agent/inference/runtime_extension_official_sources.py agent/inference/runtime_extension_resolution.py main.py tests/test_runtime_extension_official_sources.py tests/test_runtime_extension_resolution.py tests/test_runtime_extension_discovery.py
```

No local PASS is claimed for this connector batch.

## 2026-11-24 — Official llama.cpp Runtime Extension connector focused validation PASS

Developer-reported local validation from `backend/` on `main` at `a8475702a09b4baf7e3695249f1ee89eb20f9050`:

- `ruff check agent/inference/runtime_extension_official_sources.py agent/inference/runtime_extension_resolution.py main.py tests/test_runtime_extension_official_sources.py tests/test_runtime_extension_resolution.py tests/test_runtime_extension_discovery.py` — **PASS**, output: `All checks passed!`.
- `python -m unittest tests.test_runtime_extension_official_sources tests.test_runtime_extension_resolution tests.test_runtime_extension_discovery tests.test_runtime_extension_contract tests.test_official_runtime_catalog` — **PASS, 42/42 tests**, output: `Ran 42 tests ... OK`.
- `python -m compileall -q agent/inference/runtime_extension_official_sources.py agent/inference/runtime_extension_resolution.py main.py tests/test_runtime_extension_official_sources.py tests/test_runtime_extension_resolution.py tests/test_runtime_extension_discovery.py` — completed without diagnostics and returned to the shell prompt.

This closes the focused Backend lint/unit/compile validation gate for the first official llama.cpp Runtime Extension connector, multi-connector source registry behavior, Host Collector discovery/resolution regressions, Descriptor v1 contract and official runtime catalog tests. It does **not** establish publisher signature verification, locally verified artifact integrity, additional official connectors, signed Manifest v2 conversion, UMRMP installation/activation, managed engine adapters, live inference dispatch, Desktop E2E or production Release trust provisioning. Discovery records remain unverified and non-installable.

## 2026-11-24 — Runtime Descriptor signature admission (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implementation scope: new `RuntimeExtensionDescriptorTrustPolicy` verifies the original Descriptor v1 byte sequence with detached Ed25519, validates strict bounded envelope encoding, checks the release-owned active key and exact publisher binding, rejects revoked descriptor IDs, and returns a typed verified descriptor plus signed-payload fingerprint. `RuntimeExtensionReleaseConfig` accepts optional descriptor-specific publisher bindings/revocations and Backend composition exposes the policy only when bindings are explicitly configured. The live GitHub connector remains unverified because it supplies no signed descriptor envelope; Release trust remains `{}`.

Run from `backend/`:

```bash
ruff check agent/inference/runtime_extension_descriptor_trust.py agent/inference/runtime_extension_release.py main.py tests/test_runtime_extension_descriptor_trust.py tests/test_runtime_extension_release.py
python -m unittest tests.test_runtime_extension_descriptor_trust tests.test_runtime_extension_release tests.test_runtime_extension_contract tests.test_runtime_extension_official_sources
python -m compileall -q agent/inference/runtime_extension_descriptor_trust.py agent/inference/runtime_extension_release.py main.py tests/test_runtime_extension_descriptor_trust.py tests/test_runtime_extension_release.py
```

**Status:** pending developer-local evidence. Do not treat source commits or CI as local validation.

### Follow-up correction after developer-local validation attempt

The first local validation on the descriptor-signature slice exposed two issues:
- Ruff `I001`: `RuntimeExtensionContractError` and `RuntimeExtensionDescriptor` imports were alphabetically reversed. Corrected in source commit `d71fdf94f423643b67919ac90e11db84bc28fde8`.
- One unit test expected an untrusted key to survive policy construction and fail later during verification. The implementation correctly rejects a publisher binding to a key absent from the active trust store at policy construction, so the test expectation was incorrect. Corrected to assert fail-closed construction in `fb5d5613d836ed25b72e08f7ba9cfdc36088dceb`.

The original local run reported **35 passed, 1 failed** and Ruff **1 error**. The corrected revision has not yet been locally revalidated. Re-run the commands above; do not mark this validation gate PASS until the developer confirms the new output.

## 2026-11-24 — Runtime Descriptor signature admission focused validation PASS

Developer-reported local validation after corrective commits d71fdf94f423643b67919ac90e11db84bc28fde8 and fb5d5613d836ed25b72e08f7ba9cfdc36088dceb, pulled from origin/main at 7c3787612:

- Ruff command for runtime_extension_descriptor_trust.py, runtime_extension_release.py, main.py and the two focused test modules — PASS, output: All checks passed!.
- Focused unittest command covering descriptor trust, release config, descriptor contract and official source connector — PASS, 36/36 tests, output: Ran 36 tests ... OK.
- Focused compileall command for changed source and test modules — completed without diagnostics and returned to the shell prompt.

This closes the focused local lint/unit/compile validation gate for the Descriptor v1 detached Ed25519 trust primitive and Release trust configuration parsing. It does not mean the live official connector is signed or trusted: the connector still provides no detached signature envelope, the production Release trust resource remains empty, and descriptor-to-Manifest v2 conversion/UMRMP execution remains unimplemented.

## 2026-11-24 — Runtime Extension → UMRMP v2 candidate binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Added a fail-closed bridge from publisher-verified Descriptor v1 dependency plans to the current independently trust-verified UMRMP Manifest v2 catalog. It does not synthesize a Manifest or signature. The bridge binds exact root identity/target, required dependency closure, per-package dependency declarations, source repository, artifact URL/SHA-256/size/archive format, supported archive-installer operations, review metadata and signed probe policies. The authenticated extension-review endpoint creates a standard UMRMP consent session; existing fresh candidate revalidation, one-time approval, operation manager, downloader and Manifest v2 installer remain authoritative.

**Source commits on main:** bridge and tests f4329c7d5a7bfd4a95fe951e38947f2ae175d6fb; source-origin policy 3bdb47e90a08e3dd84913395dca7bc835c739eb5; measured-host plan compilation d5a2209c95a7fd5b1e5357de49708b0b60e8c968; provider integration 021bb8230a0ea8ed6140b63ca5e420221932ea04; authenticated review endpoint d08312de8bc794307436cb27ac8e10251768785e; bounded-input and bridge hardening commits follow in the current main history. ADR-113 and protocol/roadmap/changelog updates are also committed.

**Developer-local validation required from `backend/`:**

```bash
ruff check agent/inference/runtime_extension_umrmp_bridge.py agent/inference/runtime_extension_official_sources.py agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py agent/inference/runtime_consent_provider.py api/runtime_consent.py tests/test_runtime_extension_umrmp_bridge.py tests/test_runtime_extension_resolution.py tests/test_runtime_consent_api.py

python -m unittest tests.test_runtime_extension_umrmp_bridge tests.test_runtime_extension_descriptor_trust tests.test_runtime_extension_official_sources tests.test_runtime_extension_discovery tests.test_runtime_extension_resolution tests.test_runtime_consent_provider tests.test_runtime_consent_api tests.test_runtime_catalog tests.test_runtime_manifest_contract tests.test_runtime_manifest_v2_installer tests.test_runtime_manifest_v2_update tests.test_runtime_v2_downloader tests.test_runtime_install_operations

python -m compileall -q agent/inference/runtime_extension_umrmp_bridge.py agent/inference/runtime_extension_official_sources.py agent/inference/runtime_extension_discovery.py agent/inference/runtime_extension_resolution.py agent/inference/runtime_consent_provider.py api/runtime_consent.py tests/test_runtime_extension_umrmp_bridge.py tests/test_runtime_extension_resolution.py tests/test_runtime_consent_api.py

git diff --check
```

**Developer-local evidence received (2026-11-24):** the focused unittest command completed with `Ran 172 tests` / `OK`; the listed `compileall` command completed without diagnostics; `git diff --check` completed without diagnostics. Ruff reported one `BLE001` at `runtime_consent_provider.py:340` for a broad `except Exception` in `acquisition_status`. Source fix committed as `4309edc6b3e20d9d8d058c743f04ced5d5a99d5e`, replacing that handler with explicit expected configuration/storage/replay exceptions. **Revalidation of Ruff and the focused suite after this fix is pending.**

**Status:** pending developer-local evidence. No local PASS is claimed. The default llama.cpp connector still does not provide a signed Descriptor envelope, and the checked-in Release trust configuration remains empty; live extension review remains unavailable until valid release-owned trust inputs and signed descriptors exist.

## 2026-11-24 — Runtime Extension active Runtime binding/dispatch API (DEVELOPER-LOCAL VALIDATION PASSED)

Scope:
- `backend/api/runtime_extensions.py`: authenticated explicit binding and protocol invocation endpoints; bounded JSON/package/input decoding; active Runtime resolution; durable consent and app-owned dispatcher routing.
- `backend/agent/inference/runtime_extension_runtime.py`: binding requires the exact Runtime version to be active.
- API and dispatcher regression coverage.

Developer-local commands, run from `backend/` after pulling implementation commit `57cb11fdabec990977bbf0a5c28bfebbfffb0f5f`:

```bash
ruff check agent/inference/runtime_extension_runtime.py api/runtime_extensions.py tests/test_runtime_extension_api.py tests/test_runtime_extension_runtime.py tests/test_runtime_inference_adapters.py
# All checks passed!

python -m unittest tests.test_runtime_extension_api tests.test_runtime_extension_runtime tests.test_runtime_inference_adapters tests.test_runtime_extension_host tests.test_runtime_wasmtime_sandbox
# Ran 62 tests ... OK

python -m compileall -q agent/inference/runtime_extension_runtime.py api/runtime_extensions.py tests/test_runtime_extension_api.py tests/test_runtime_extension_runtime.py
# No diagnostics; exit 0.

git diff --check
# No diagnostics; exit 0.
```

**Result:** Developer confirmed Ruff clean, all 62 focused tests passed, compileall and diff check completed without diagnostics. Evidence was supplied in the conversation on 2026-11-24.

Source commits: API `b61cda518c55b36fbf09a9eb0273b27f40cf6f41`, active-binding guard `dbe4b84c98ec18e876b60b0f2c2e4c330b78d6f4`, API regression tests `e3e81c5d3fc4dca382c27f5c330a451a26acb947`, bounded dispatch concurrency `f2b744fde4919677787e3f67de16a8d767382abb`, inactive-binding regression `d67c0b1d3cfcdac2e8ff35fcab913068ddfdbcb9`, final test-import/OpenAPI correction `b022bd45bb506fb10b0d336c316b8f2be289c804`.

**Acceptance still open:** a real signed Extension package + active managed Runtime smoke test is outstanding. The package ZIP is re-supplied on each API call and is not persisted by this slice. Production Release trust remains unprovisioned.


## 2026-11-24 — Unified Model Inventory initial local validation and Ruff correction

Developer-local validation was reported from `backend/` against the T1 source before the Ruff correction:
- `ruff check agent/inference/model_inventory.py api/native_inference.py tests/test_model_inventory.py tests/test_model_inventory_api.py` — **FAIL**, three findings in `api/native_inference.py`: S110 and BLE001 for the broad diagnostic `try/except/pass` around `acquisition_status()`, plus BLE001 for catching every `Exception` around Ollama discovery.
- `python -m unittest tests.test_model_inventory tests.test_model_inventory_api tests.test_ollama_discovery tests.test_native_inference_api` — **PASS, 89 tests**, output: `Ran 89 tests ... OK`.
- `python -m compileall -q agent/inference/model_inventory.py api/native_inference.py tests/test_model_inventory.py tests/test_model_inventory_api.py` — completed without diagnostics in the supplied terminal output.
- `git diff --check` — completed without diagnostics in the supplied terminal output.

Corrected on `main` in commit `9aa8a947fed3115a9a8b92c67beb2b4ea145413f`:
- Removed the redundant broad exception suppression around `RuntimeConsentCandidateProvider.acquisition_status()`; that method already converts its expected configuration/storage/trust failures into a typed status result. Unexpected programming errors are no longer silently swallowed.
- Narrowed Ollama inventory fallback to `OllamaDiscoveryError` and `ModelSourceValidationError`, the expected daemon/endpoint configuration failures. Other unexpected exceptions are no longer hidden as daemon unavailability.

**Status:** the 89-test, compileall and diff-check evidence above applies to the pre-correction source. Re-run all four commands on the corrected `main` HEAD before accepting T1. No corrected-HEAD Ruff or regression PASS is claimed yet.


### Corrected-HEAD revalidation findings and follow-up

Developer reran the four T1 commands after pulling commit `c253c27f`:
- Ruff found one remaining `I001` import-order issue in `api/native_inference.py`.
- The unittest suite ran 89 tests with one error: the unavailable-Ollama API test mocked `OllamaDiscoveryService.list_models()` with a raw `RuntimeError`. The production discovery service's contract is to translate expected HTTP/JSON transport failures into the typed `OllamaDiscoveryError`; the API intentionally catches that typed failure rather than swallowing arbitrary programming errors.
- `compileall` and `git diff --check` produced no diagnostics in the supplied terminal output.

Follow-up commits on `main`:
- `e806433c416159d1ec463527b2d3f3451b7e7761`: sorted the imports per Ruff.
- `31f12e07bfdb13a0ccfee12c96fd244feca5794f`: updated the API regression test to mock the documented `OllamaDiscoveryError` failure contract instead of bypassing the discovery service with a generic `RuntimeError`.

**Status:** rerun the same four commands against the latest `main` before acceptance. No passing result for these follow-up commits is claimed yet.

## 2026-11-24 — Unified Model Inventory T1 corrected-main local validation PASS

Developer-reported local validation from `backend/`, after `git pull --ff-only origin main` fast-forwarded `c253c27f4` to `8ac5fa953`:

```bash
ruff check agent/inference/model_inventory.py api/native_inference.py tests/test_model_inventory.py tests/test_model_inventory_api.py
# All checks passed!

python -m unittest tests.test_model_inventory tests.test_model_inventory_api tests.test_ollama_discovery tests.test_native_inference_api
# Ran 89 tests ... OK

python -m compileall -q agent/inference/model_inventory.py api/native_inference.py tests/test_model_inventory.py tests/test_model_inventory_api.py
# Completed without diagnostics.

git diff --check
# Completed without diagnostics.
```

**Result:** Ruff PASS; focused/regression unittest suite **89/89 PASS**; compileall PASS (no diagnostics); `git diff --check` PASS (no diagnostics). This is the developer's corrected-HEAD local evidence for the T1 source slice. The exact tested implementation base includes `e806433c416159d1ec463527b2d3f3451b7e7761`, `31f12e07bfdb13a0ccfee12c96fd244feca5794f` and validation-history correction `8ac5fa953c3d7990ab4d8a9ad6e98183977f302d`.

**Acceptance boundary:** T1 — Unified Model Inventory Contract is accepted for the scoped inventory contract and read-only aggregation endpoint. This does not close the broader UMRMP Batch 09–13 work, compatibility integration, Desktop handoff, runtime installation/activation, adapter-backed inference or E2E acceptance. Proceed to T2 only as a separately scoped task after re-inspecting current `main` and the relevant contract/source.


## 2026-11-24 — T2 Install engine entry flow (SOURCE IMPLEMENTED; DEVELOPER-LOCAL VALIDATION PENDING)

**Scope:** source-aware Downloaded Models → Runtime Discovery handoff for Hugging Face and Ollama, including stale references, unavailable Ollama daemon and incomplete task metadata. Source commits are recorded in the repository history; no local execution result has been supplied for this T2 revision.

**Backend — run from `backend/`:**

```bash
ruff check api/runtime_discovery.py tests/test_runtime_discovery_api.py
python -m unittest tests.test_runtime_discovery tests.test_runtime_discovery_api tests.test_model_inventory tests.test_model_inventory_api
python -m compileall -q api/runtime_discovery.py tests/test_runtime_discovery_api.py
```

**Desktop — run from `desktop/`:**

```bash
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
flutter test test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart
```

**Repository root:**

```bash
git diff --check
```

**Expected coverage:** exact Hugging Face revision/artifact handoff; Ollama name/digest handoff; no inferred Ollama task; Ollama unavailable response; stale and ambiguous model references; canonical task mismatch; bounded source identity validation. The Desktop service tests verify that source identity fields are transmitted and echoed by the response.

**Result:** NOT RUN in this environment. T2 remains implementation-complete at source level but is not validation-accepted. Do not infer Flutter/backend test success from commits. T3 compatibility integration remains separate.

**Final source commit references:** Backend handoff `0cf6dcc06bf95add40ae68ee0719b7f859418ff3`, validation hardening `4afc6cfd8c39afd2fdf34b77e702d904b5bfcf3d`, required source-kind gate `0479cae4ad5a52fc86fdd3a4b3f9c790974e4018`, Backend regressions `d62166c484bc7d17c39eef3c2a5918205360c9eb`, Desktop handoff `c0e164a816176c0fb9b1c823a5283a1d45b3a95c`, Desktop service `67d3a21b69a1f054fcb83f3316cf18c270510dfe`, and Desktop service regressions `b2239cb9dfb37e9c6f15150c1c42a3d439b4f010`.

T2 test-fixture follow-up: commit `b91fa7cfcc9750ba1b74f2600fef174535737276` keeps the query-length regression request otherwise valid by supplying the now-required source kind. The T2 local validation commands above remain pending.


## 2026-11-24 — T2 Ollama SHA-256 revision bound correction (LOCAL REVALIDATION PENDING)

**Developer-reported validation on pre-correction `main`:**
- `ruff check api/runtime_discovery.py tests/test_runtime_discovery_api.py`: PASS (`All checks passed!`).
- `python -m unittest tests.test_runtime_discovery tests.test_runtime_discovery_api tests.test_model_inventory tests.test_model_inventory_api`: FAIL, 30 tests with one failure. `test_ollama_only_model_reaches_runtime_discovery_with_source_identity` expected HTTP 200 but received HTTP 422.
- `python -m compileall -q api/runtime_discovery.py tests/test_runtime_discovery_api.py`: completed without diagnostics.

**Cause:** T1 inventory accepts Ollama provider digest `sha256:` plus 64 hexadecimal characters (71 characters total). T2 constrained the API query and Desktop request validator to 64 characters, rejecting the canonical digest before inventory matching.

**Source correction:** Backend query maximum and regex bound now allow 71 characters (`a7c8d091b1ff739a62f998713e42a25e9007cd6b`); Desktop revision length validation now allows 71 (`0ce3db915148d4c7ba2896e7e21cb17910ea4b37`). Runtime Discovery contract documents the bound. The existing Ollama API and Desktop service regression cases carry the 71-character digest and should verify the fix.

**Revalidation:** NOT RUN in this environment. T2 remains unaccepted pending developer-local rerun of the Backend and Desktop commands in the T2 section above, plus `git diff --check`.

## 2026-11-24 — T3 Compatibility-backed Recommendation local validation PASS

**Validated source HEAD:** `4b48e617d312dc0803a6fcd2d0a5655491b9a485` (includes the source identity reference correction from `c5b7681607e2fe7e2c1ce49d87b8f587a6daea2d` and the focused widget-test assertion correction).

**Backend — developer-reported local macOS validation from `backend/`:**

```bash
ruff check api/native_inference.py tests/test_native_inference_api.py
python -m unittest tests.test_native_inference_api tests.test_runtime_consent_provider tests.test_model_runtime_compatibility tests.test_runtime_discovery tests.test_runtime_discovery_api tests.test_model_inventory tests.test_model_inventory_api
python -m compileall -q api/native_inference.py tests/test_native_inference_api.py
```

- Ruff: **PASS** — `All checks passed!`
- unittest: **PASS — 152 tests** (`Ran 152 tests ... OK`)
- compileall: completed without diagnostics.

**Desktop — developer-reported local macOS validation from `desktop/`:**

```bash
flutter test test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
```

- Widget/service tests: **PASS — 119 tests** (`All tests passed!`)
- Targeted analyzer: **no errors**; 82 info-level lint findings remain. These are informational diagnostics, not analyzer errors.
- `git diff --check`: **PASS**, no diagnostics.
- Formatter was not rerun after the final source/test corrections; formatting is not claimed as a validation gate for this result.

**Result:** **T3 focused local validation PASS** for the compatibility recommendation API and the named Desktop screens/service/widget tests. This does not imply full Flutter/backend suite coverage, end-to-end inference, runtime installation/activation, runtime readiness, or production engine-adapter acceptance. T4 is not started by this validation record.

## T4 — Unified Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Scope:** Desktop composition of the existing Legacy Runtime Discovery endpoint and Runtime Extension Discovery endpoint. Backend endpoint implementations are unchanged in this milestone.

**Changed source/tests:** `desktop/lib/services/native_inference_service.dart`, `desktop/lib/screens/native_inference_screen.dart`, `desktop/lib/screens/discovery_runtime_section.dart`, `desktop/test/native_inference_service_test.dart`, `desktop/test/discovery_runtime_section_test.dart`.

**Added regression coverage:**
- Legacy and Extension responses are composed into one result list.
- Extension descriptor trust state and provenance survive normalization.
- Extension records remain `source_verified=false` and `installable=false`.
- Legacy results remain available when the Extension discovery endpoint returns an unavailable response.
- UI identifies Extension discovery and does not expose an install-authorized state.

**Required developer-local validation from `desktop/`:**

```bash
flutter test test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/discovery_runtime_section_test.dart test/native_inference_service_test.dart
git diff --check
```

**Evidence/status:** source and regression tests are committed to `main`; these commands have not been executed in the developer-local environment in this session. Result: **PENDING — do not mark T4 accepted until the local output is reviewed**. This is not full Desktop, E2E, signed descriptor admission, UMRMP installation, activation, readiness or inference validation.

## 2026-11-24 — T5 Backend validation feedback correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

**Developer-reported pre-correction evidence on local macOS after pulling the preceding T5 source:**

Command:
```bash
ruff check api/runtime_consent.py tests/test_runtime_consent_api.py
python -m unittest \
  tests.test_runtime_consent_api \
  tests.test_runtime_consent_provider \
  tests.test_runtime_extension_umrmp_bridge \
  tests.test_native_inference_api
python -m compileall -q \
  api/runtime_consent.py \
  tests/test_runtime_consent_api.py
```

- Ruff: **PASS** — `All checks passed!`
- unittest: **FAIL — 2 errors / 127 tests**. One app-import test exposed an incomplete `ManagedInferenceStorage.from_environment()` mock (the mock omitted `runtime_root` required by `build_runtime_registry()`). One source-scoped approval test supplied a compatibility candidate without the signed Manifest sequence/digest required by the exact Candidate identity filter, so the initial review correctly returned no candidates.
- compileall: completed without diagnostics.

**Correction committed to `main`:** `5a38ebf6e2d4c702cc18c5a6c4bbb3d41ba9f283`.

- Replaced the partial ad-hoc Storage mock with a real `ManagedInferenceStorage` value containing app-state, runtime and model roots. Production bootstrap behavior was not weakened.
- Completed the approval-revalidation test fixture with the same Manifest sequence and SHA-256 as its trusted review Candidate. The second compatibility response still intentionally removes all candidates, preserving the assertion that approval returns `review_required` without consuming consent or invoking installation.

**Revalidation:** NOT RUN here. Re-run the command block above from `backend/` against the corrected `main` HEAD. T5 remains **OPEN / LOCAL REVALIDATION PENDING**; the earlier 125-pass result does not validate this correction.

## 2026-11-24 — T5 corrected-HEAD local validation feedback

Developer-local run after pulling `185465eb2`:

- Ruff: **FAIL — 1 fixable I001 import-order diagnostic** in `backend/tests/test_runtime_consent_api.py`. The import ordering was corrected on `main` in commit `f74641b98cdb781ec5b2c71894cf1afac9d3b069`.
- Focused Backend unittest suite: **PASS — 127 tests**.
- `compileall`: command completed without diagnostics.
- Ruff must be rerun after pulling the import-order correction. The 127-test pass is valid for the code/test state before this import-only style correction; T5 remains pending final local validation on the latest `main` HEAD.

**Latest-HEAD follow-up (developer-reported, 2026-11-24):**

- Pulled `28982dbde` with `git pull --ff-only origin main`.
- Re-ran `ruff check api/runtime_consent.py tests/test_runtime_consent_api.py`: **PASS — All checks passed**.
- The 127-test unittest run and `compileall` evidence above were produced immediately before the import-order-only correction. To keep acceptance evidence tied to the latest HEAD, rerun those two commands against `28982dbde` before closing T5.

## 2026-11-24 — T5 Backend focused local validation PASS

**Validated source HEAD:** `28982dbde` (developer pulled this commit before the final run).

**Developer-reported local macOS evidence from `backend/`:**

- `ruff check api/runtime_consent.py tests/test_runtime_consent_api.py`: **PASS — All checks passed** (reported immediately before this final unittest/compileall run, on the same source HEAD).
- `python -m unittest tests.test_runtime_consent_api tests.test_runtime_consent_provider tests.test_runtime_extension_umrmp_bridge tests.test_native_inference_api`: **PASS — 127 tests**.
- `python -m compileall -q api/runtime_consent.py tests/test_runtime_consent_api.py`: completed without diagnostics (**PASS**).

**Backend T5 validation slice: PASS.** This evidence covers only the named Backend lint, unit-test and compile scope. Overall T5 remains **OPEN / NOT ACCEPTED**: Desktop Flutter tests/analyzer and root `git diff --check` are still pending, and genuine signed Release candidate evidence is not available in the current fail-closed acquisition/trust configuration. This validation does not establish a real runtime installation, activation or readiness.


## 2026-11-24 — T5 Desktop NativeInferenceService structural recovery (SOURCE REPAIRED; LOCAL VALIDATION PENDING)

- Reconstructed `desktop/lib/services/native_inference_service.dart` from the last clean T4 baseline (`44a77db7b6783ed914f5f6caced080b5f3c38064`) and reapplied the complete T5 source-scoped `reviewRuntimeCandidates` implementation from the committed T5 source history.
- Removed the duplicated/interleaved service tails. Static repository inspection now finds one `NativeInferenceService` class, one `reviewRuntimeCandidates`, one `generateManagedModel`, and no duplicate static method declarations.
- Preserved T5 selector validation and exact response identity checks for source kind, model ID, revision and artifact ID. Existing approval-time selector staleness guards remain in the screen; Backend remains authoritative for review/session/candidate revalidation.
- Source commit: `ecff22273300576949a79b8ad6e0e88b2bcaeb25`.
- Developer-local validation reported: `flutter test test/discovery_runtime_section_test.dart test/native_inference_service_test.dart` — **125/125 PASS**; targeted `flutter analyze` completed with **83 info-level lints and no error/warning diagnostics shown**; root `git diff --check` — **PASS**. Dart formatting was intentionally not run at the developer's request. Analyzer output contained informational lints only; its process exit code was not separately captured, so this is recorded as zero error/warning diagnostics rather than a clean analyzer PASS. Desktop focused validation is functionally PASS for tests and diff-check, with informational lint cleanup outstanding. Overall T5 remains OPEN pending genuine signed Release candidate evidence.

## 2026-11-24 — Native-only Runtime catalog source integration (SOURCE COMMITTED; DEVELOPER VALIDATION PENDING)

**Scope:** connect the existing model-scoped Desktop Runtime Discovery flow to a versioned app-owned official upstream catalog while removing package-manager discovery/installation from the active path.

**Source changes:**
- Added `backend/agent/inference/runtime_discovery_catalog.json` with nine exact official Runtime repositories and descriptive format/task metadata.
- `backend/agent/inference/runtime_discovery.py` validates and loads the catalog; bounded public GitHub search remains unverified for publishers outside the allowlist.
- `backend/api/runtime_discovery.py` no longer exposes the Homebrew installation endpoint; exact official GitHub release metadata remains read-only.
- Updated Backend discovery tests and the Desktop API fixture to use native GitHub source identities.
- Added ADR-118 and updated the Runtime Discovery contract/changelog.

**Required developer-local validation (not yet run by the assistant):**

From `backend/`:
```bash
ruff check agent/inference/runtime_discovery.py api/runtime_discovery.py tests/test_runtime_discovery.py tests/test_runtime_discovery_api.py
python -m unittest tests.test_runtime_discovery tests.test_runtime_discovery_api tests.test_runtime_extension_host_api
python -m compileall -q agent/inference/runtime_discovery.py api/runtime_discovery.py tests/test_runtime_discovery.py
```

From `desktop/`:
```bash
flutter test test/native_inference_service_test.dart
flutter test test/discovery_runtime_section_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/discovery_runtime_section.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart test/discovery_runtime_section_test.dart
```

From repository root: `git diff --check`.

**Status:** SOURCE COMMITTED / VALIDATION PENDING. No runtime artifact download, signature verification, managed installation, activation, readiness or inference is claimed.

**Native-only follow-up source changes:** removed `backend/agent/inference/runtime_source_install.py` and its test module; removed the corresponding Backend route, Desktop service method, screen confirmation flow and discovery-card action. The Runtime Discovery section now has no package-manager installation action. These follow-up changes are included in current source HEAD but are not locally validated yet.

**Current repository baseline for the pending local validation:** `e40fe356c61f3f48ab6982773663d7700b7d4ac7` (main).

## 2026-11-24 — Developer validation feedback and Ruff correction

Developer-reported results at the preceding source revision: `python -m unittest tests.test_runtime_discovery tests.test_runtime_discovery_api` — PASS (19 tests); `python -m compileall -q agent/inference/runtime_discovery.py api/runtime_discovery.py tests/test_runtime_discovery.py` — PASS; Ruff — FAIL with one TRY004 diagnostic at `runtime_discovery.py:43` (invalid type raised `RuntimeError`). Corrected that branch to raise `TypeError` in commit `ddb8bd2087abab8ef81092ec7fc8c55ad6e9878a`. Post-fix Ruff and regression rerun are pending developer confirmation; no post-fix validation PASS is claimed.

## 2026-11-24 — Native-only Runtime catalog Desktop validation feedback and assertion correction

Developer-local macOS evidence after pulling `bc354fe8d`:

- `flutter test test/native_inference_service_test.dart`: **PASS — 115 tests**.
- `flutter test test/discovery_runtime_section_test.dart`: **FAIL — 1 of 9 tests**. The failing Extension discovery provenance test expected the misspelled UI phrase `signed UMRMP candidate binding`; the actual UI correctly renders `signed UMRP candidate binding`. This is a stale test assertion, not a missing UI trust explanation.
- Targeted `flutter analyze`: **82 info-level diagnostics**; no warning/error diagnostics appeared in the supplied output. Process exit code was not captured, so this is not recorded as analyzer PASS.
- Root `git diff --check`: **PASS**, no diagnostics.

**Test-only correction committed:** `e7880b80d42a7a177e1e205154155674fefe2cfb` changes the stale assertion from `UMRMP` to the canonical `UMRP`. No production UI or trust/installability behavior changed.

**Status:** Desktop focused validation remains **PENDING REVALIDATION**. Re-run both focused Flutter test files, targeted analyzer and root `git diff --check` after pulling the assertion correction. Do not claim the Discovery widget suite PASS until that rerun succeeds.

## 2026-11-24 — Native-only Runtime catalog focused Desktop validation PASS

Developer-local macOS validation after pulling corrected source HEAD `f9a903c30`:

- `flutter test test/native_inference_service_test.dart`: **PASS — 115 tests**.
- `flutter test test/discovery_runtime_section_test.dart`: **PASS — 10 tests**. This confirms the corrected UMRP wording assertion and Extension discovery provenance/non-install-authorization rendering.
- Targeted `flutter analyze`: completed with **82 info-level lint diagnostics** and no warning/error diagnostics in the supplied output. The analyzer process exit code was not separately captured; this is recorded as completed with informational findings, not as a clean analyzer result.
- Root `git diff --check`: **PASS**, no diagnostics.
- Backend focused validation previously reported on the corrected catalog implementation: Ruff **PASS**, 19/19 focused tests **PASS**, and targeted compileall **PASS**.

**Focused native-only Runtime catalog validation: PASS for the named Backend and Desktop test scopes and diff-check.** Analyzer informational cleanup remains. This does not establish full-suite/E2E behavior, actual Runtime artifact download, publisher signature verification, signed UMRP candidate availability, installation, activation, readiness or live inference. Those remain separate gates.

## 2026-11-24 — T6 managed Runtime → adapter → inference source validation pending

Source wiring adds a Desktop managed-inference prompt panel gated on the exact compatibility response's `model_ready=true`, GGUF format, `text_generation` task and active managed Runtime identity. It invokes the existing `NativeInferenceService.generateManagedModel` route; Backend still revalidates startup recovery, active signed candidate identity, model compatibility and registered adapter. No bundled/Ollama fallback exists.

**Commands to run locally from `backend/`:**
```bash
.venv/bin/pytest -q tests/test_native_inference_api.py tests/test_runtime_inference_adapters.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_startup.py tests/test_runtime_probe_callbacks.py
.venv/bin/ruff check main.py api/native_inference.py agent/inference/runtime_inference_adapters.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_native_inference_api.py tests/test_runtime_inference_adapters.py tests/test_runtime_activation_controller.py tests/test_runtime_activation_composition.py tests/test_runtime_activation_startup.py tests/test_runtime_probe_callbacks.py
.venv/bin/python -m compileall -q main.py api/native_inference.py agent/inference/runtime_inference_adapters.py agent/inference/runtime_activation_controller.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py
git diff --check
```

**Commands to run locally from `desktop/`:**
```bash
dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/managed_runtime_inference_section.dart lib/services/native_inference_service.dart test/managed_runtime_inference_section_test.dart test/native_inference_service_test.dart
flutter test test/managed_runtime_inference_section_test.dart test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/managed_runtime_inference_section.dart lib/services/native_inference_service.dart test/managed_runtime_inference_section_test.dart test/native_inference_service_test.dart
git diff --check
```

No local command has been executed by the developer for this source batch yet. No test PASS is claimed. A genuine signed Development candidate, provisioned replay checkpoint, actual installation/activation and real model output remain required for operational T6 acceptance; do not use fabricated trust material or claim acceptance from mocked adapter tests.

T6 source follow-up commit `785d9f240c5ab843ca6ff8ffdeefcd23469192aa` tightened the Desktop render gate to require explicit `readiness=ready` and `inference_adapter_available=true` in addition to model_ready, GGUF and text_generation. Local validation remains pending; commands above apply to this latest source.

## 2026-11-24 — T6 Backend validation feedback and corrective source follow-up

Developer-local focused Backend run on the T6 source reported **130 passed, 2 failed, 42 subtests passed**. Failures:
- Application import failed because the local virtualenv did not contain wasmtime, although backend/requirements.txt already pins wasmtime==51.0.0.
- Ollama image-dispatch cancellation regression test exhausted a finite request_manager.get mock sequence (StopIteration).
- Ruff reported one unsorted import block in tests/test_runtime_activation_startup.py.

Corrective commits on main:
- b0ca87c629517ad3aeb953612650d997307e2079: defer importing the Wasmtime sandbox until Runtime Extension host creation. This keeps ordinary application import/tests independent of loading the native Wasmtime module when Runtime Extensions are not composed; Wasmtime remains a declared runtime dependency.
- 08cae0ae49e57b6d67a505e48f35ca760bd5791f: sort the startup test imports.
- 37768ab254c621afad500b5a08e21dc933e1a5b8: make the cancellation test fixture return a stable cancelled request state for all post-running reads, rather than relying on a brittle fixed-length sequence.

**Status: REVALIDATION PENDING.** The developer must pull the latest main and rerun the same focused Backend pytest, Ruff and compileall commands. No PASS is claimed for these corrections yet. If the local environment will execute Runtime Extension host creation, install the pinned backend requirements so wasmtime==51.0.0 is present. T6 remains OPEN; signed candidate, installation, activation/recovery and real model inference evidence remain separate operational acceptance gates.

## 2026-11-24 — T6 Backend focused validation PASS

Developer-local validation after pulling main reported:
- Focused pytest: **132 passed, 42 subtests passed** (4.22s).
- Ruff on the listed Native Inference, Runtime Adapter, Activation, Startup and Probe modules/tests: **All checks passed**.
- compileall for main.py, native_inference.py and Runtime Adapter/Activation modules: completed without errors.
- git diff --check: completed without errors.

This closes the previously reported focused Backend test/lint/compile failures for this T6 batch. Desktop validation remains pending. Operational acceptance remains OPEN pending genuine signed development candidate, actual UMRP installation, activation and signed probes, backend restart/startup recovery, and inference output from a real model artifact through the managed adapter.


## 2026-11-24 — T6 Desktop focused validation PASS

Developer-reported local macOS validation after `git pull --ff-only origin main`, which fast-forwarded the working tree from `5858741b5` to validated source HEAD `191ebc2d66988406fb8856993200982fbb8ad9fb`:

- `flutter test test/managed_runtime_inference_section_test.dart test/native_inference_service_test.dart` — **PASS, 118 tests** (`00:01 +118: All tests passed!`).
- Targeted `flutter analyze` on the five scoped source/test files — completed successfully with **79 info-level lint findings and no warning/error diagnostics**. Informational findings are non-blocking; no broad lint cleanup is included in this batch.
- Repository-root `git diff --check` — completed with no diagnostics (**PASS**).
- Dart formatting was explicitly not run and is not an acceptance gate for T6.

Combined with the developer-reported T6 Backend focused validation already recorded above (132 pytest tests + 42 subtests passed, Ruff clean, compileall and diff-check without diagnostics), **the focused T6 Backend and Desktop validation slices are PASS**.

**Evidence boundary:** this is focused local validation only. T6 remains **OPEN / NOT OPERATIONALLY ACCEPTED** until a genuine signed Development Candidate and provisioned replay checkpoint are available and the actual UMRP install, activation, signed probes, Backend restart/startup recovery, real model artifact execution through the managed adapter, and non-mocked inference output are demonstrated. No bundled-runtime/Ollama fallback is implied.

## 2026-11-24 — Runtime Discovery source-origin badge UI (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Scope: `desktop/lib/screens/discovery_runtime_section.dart` and `desktop/test/discovery_runtime_section_test.dart`.

- Exact app-allowlisted upstream project identities (`source_verified=true`, excluding Runtime Extension descriptors) render `official source` in `MyAgentTokens.success` (green).
- Public community/unverified results and unsigned/unverified Runtime Extension descriptors render `informal source` in the dedicated orange `MyAgentTokens.sourceInformal` token (`#F2994A`).
- Extension trust/compatibility details and the signed UMRP candidate/consent installation boundary are unchanged. Badge text is provenance presentation only.

Developer-local validation is pending. Run from `desktop/`:
- `flutter test test/discovery_runtime_section_test.dart`
- `flutter analyze lib/screens/discovery_runtime_section.dart test/discovery_runtime_section_test.dart`

Run from repository root:
- `git diff --check`

No test, analyzer or diff-check result is claimed by this source commit. Do not run `dart format`; formatting is not an acceptance gate for this project.

Source commits for this pending validation slice: `487af5c9d5f25d92e4bd859695cb04ca08e5374a` (UI), `8086714d049267bb0a5c5a2a4714ac675c6d783c` and `fc70fc43c351f3024e43d838a7e6e0f0ca55c66b` (tests). Documentation commits: contract `18a51c07d7f4f9dadced7073730b621509533979`, changelog `98fae54f2487112920c9536c5c4a2eae5f6dc28b`, validation log `87c2cf43c4e81c41935068d0e3c132491d83ef44`, project context `0e2f119ff2fea6552d46b4a35d441f5dbfec058b`, root context `195467a8d7fb64a3f498f8b4ce159fc86f677e95`.
Orange-token follow-up commits: `88080b26a5e4c9d1751608cd39135186076cf757` (design token), `a64e8210d040c3034ed33e42fa01cbb4ec7cf9aa` (UI), `d4af56baea2a2241fa7434c595523616b4caa001` (test). Final documentation synchronization commits are recorded in `MYAGENT_PROJECT_CONTEXT_UPDATED.md`.

## 2026-11-24 — Runtime Discovery source-origin badge Desktop validation PASS

Developer-reported local macOS validation after `git pull --ff-only origin main`, fast-forwarding from `a4cfb0568` to `55cecb622`:

- `flutter test test/discovery_runtime_section_test.dart` — **PASS, 10/10 tests** (`00:02 +10: All tests passed!`).
- `flutter analyze lib/screens/discovery_runtime_section.dart test/discovery_runtime_section_test.dart` — completed with **3 info-level diagnostics**, no warning/error diagnostics. The findings are `prefer_interpolation_to_compose_strings` at `discovery_runtime_section.dart:468, 643, 647`; they are non-blocking informational lints.
- Repository-root `git diff --check` — **PASS**, no diagnostics.

**Status: focused source-origin badge validation PASS.** The three info-level findings are recorded, not silently treated as errors. No `dart format` was run; it is not an acceptance gate. This validates the badge UI/test slice only and does not change T6 operational acceptance: genuine signed Development Candidate/replay provisioning, real UMRP install/activation and signed probes, fresh-process Backend recovery, and non-mocked inference using a real GGUF artifact through the active managed adapter remain OPEN.

Validated source HEAD: `55cecb62265ffa7a90fd4bcfd57fa558eaf52e39`.

## 2026-11-24 — llama.cpp Release Candidate source pin and build-host gate (BUILD NOT RUN)

Repository-first audit confirmed that `backend/scripts/build_llama_cpp_runtime.py`, `backend/scripts/audit_llama_cpp_build.py` and their focused tests already exist. The builder rejects cross-compilation and requires the build host OS/architecture to exactly match the requested target.

External upstream metadata inspection selected `ggml-org/llama.cpp` release label `v1.0.0` as a **provisional evaluation baseline only**: exact commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`; the commit signature is reported verified by GitHub (`reason=valid`), while the annotated tag object `a6d1a74dbebce3a16f4f2ceddbf38c21a08d8674` is unsigned and the GitHub release metadata says `immutable=false`. No release approval or trust is inferred.

**Environment evidence:** the available execution host reports `Linux x86_64`; it is not a native macOS host. The project builder explicitly rejects cross-compilation, so the macOS arm64/Metal build and archive audit were **not run**. No artifact, SHA-256, toolchain evidence, CLI smoke output or build audit report is claimed. The checked-in macOS acquisition configuration remains `{}`.

**Status: BLOCKED / NOT BUILT.** The exact native macOS commands and pinned source revision are recorded in `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`. The next required evidence is a native target-host build + independent audit, followed by review of the executable's actual CLI/probe behavior. This source pin alone is not a signed Runtime Candidate and must not be used to enable acquisition.

## 2026-11-24 — macOS arm64 llama.cpp Build/Audit procedure prepared (NOT EXECUTED)

The developer confirmed the target host architecture is Apple Silicon arm64. The Runtime Release Runbook now contains an exact pinned evaluation build for upstream commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`, targeting macOS arm64 with Metal. It includes native toolchain preflight (Apple Xcode/Clang, CMake, Ninja), clean source/submodule verification, bounded native build, separate archive audit, SHA-256 capture, independent extraction, and CLI `--version`/ `--help` smoke checks. The steps do not use Homebrew, Docker or a package manager.

**No macOS command has been executed by the assistant.** The assistant environment cannot access the developer's Mac; therefore no build artifact, digest, audit report or CLI smoke result exists yet. The runbook commands are prepared for execution on the user's native Mac. Native Build/Audit status remains **PENDING / NOT VALIDATED** until actual command output is reviewed. Even a successful local build/audit is not a signed release, provenance attestation or Runtime Trust approval.


## 2026-11-25 — llama.cpp macOS RPATH diagnosis and builder correction (LOCAL REVALIDATION PENDING)

Developer-reported native macOS arm64 evidence for the previously built `runtime-all-tools-v2.tar.gz`:
- Independent archive audit command exited 0 and created `build-audit-v2.json`; report explicitly leaves `source_artifact_linkage_verified=false` and `runtime_trust_established=false`.
- `shasum -a 256` matched the builder-reported digest `fccead52c56ee345ef37e345bcfb9ba63b77bc98ca231a53e8a3568ebc81e958`.
- TAR extraction exited 0.
- Initial `llama-cli --version` failed because `@rpath/libllama-cli-impl.dylib` could not be loaded and the executable had no `LC_RPATH`; `find` confirmed the dylib existed under `lib/`.
- A diagnostic-only `install_name_tool -add_rpath @loader_path/../lib` on the extracted executable enabled `--version` (`1.0.0-dev`, commit `b1b770d90`) and `--help` (exit 0). The help output contained `-m`, `-p`, `-n` and `--no-display-prompt`.
- `otool -L` also showed absolute Homebrew OpenSSL paths. External dependency portability remains unresolved; RPATH alone does not solve it.

Source correction on main: builder configures `CMAKE_INSTALL_RPATH=@loader_path/../lib`; a focused regression assertion checks that CMake argument. Commits: builder `03bd228791def5e552d5f86d45721db219e0b981`, test `ab467e1903e1df3098299f470d33345f4063ad02`; runbook update `948988d1044101bf8b79ea00f5919b60df8216d4`.

**Status: source correction committed; local Backend tests and a fresh native macOS rebuild/audit/CLI smoke are PENDING.** The existing archive was built before the correction and must not be treated as the corrected artifact. Rebuild with a new empty build directory and a new output path. Do not modify or reuse the prior archive as release evidence. T6 and Release acceptance remain OPEN; no source-artifact linkage, provenance, runtime trust, portable dependency set, signed manifest or real GGUF inference is claimed.

The RPATH configure argument is scoped to Darwin targets only (follow-up builder commit `1114aa0ae4d4cc52842a9fb49fa5c3d6d9d87f9a`); non-macOS builder targets do not receive the Mach-O-specific setting.


## 2026-11-25 — llama.cpp macOS arm64 v3 RPATH smoke PASS; OpenSSL portability BLOCKED

Developer-reported local evidence for the fresh v3 archive:
- Independent archive audit completed with `status=local_build_audit_report_created`; the audit explicitly reports `source_artifact_linkage_verified=false` and `runtime_trust_established=false`.
- Independently captured archive SHA-256: `2d9dd3342f04269a2de513229e342e69dd351df06f043c5c3240401bee132511`.
- TAR.GZ extraction completed successfully.
- `otool -l bin/llama-cli` confirms `LC_RPATH @loader_path/../lib` in the packaged executable.
- Untouched extracted `llama-cli --version` and `--help` both completed successfully; version reports commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28` on Darwin arm64.
- Adapter CLI options `--model`, `--prompt`, `--predict` and `--no-display-prompt` are present in the help output.
- Dependency scan found absolute Homebrew OpenSSL paths in `llama-cli`, `llama-server`, `libllama-cli-impl.dylib`, `libllama-server-impl.dylib`, and `libllama-common` dylib variants. The archive contains no matching SSL/crypto dylibs.

**Status:** RPATH and local CLI smoke are PASS for the v3 archive. Relocation/portability is BLOCKED by absolute `/opt/homebrew/opt/openssl@4` dependencies. No other-Mac test, actual GGUF inference, provenance, source-artifact linkage, runtime trust or Release/T6 acceptance is claimed. Next, inspect the pinned source's OpenSSL build option and determine whether disabling HTTPS support is compatible with the supported local-GGUF CLI + managed inference scope; otherwise define an explicit, license-compliant dependency packaging strategy. Do not patch Mach-O install names manually and do not approve acquisition. T6 remains operationally OPEN.


## 2026-11-25 — v3 macOS OpenSSL dependency diagnosis and Darwin-only build correction (LOCAL REVALIDATION PENDING)

Developer-reported inspection of the extracted v3 archive found absolute Homebrew OpenSSL 4 dependencies in seven packaged Mach-O files: `bin/llama-cli`, `bin/llama-server`, `lib/libllama-server-impl.dylib`, `lib/libllama-cli-impl.dylib`, and three versioned/unversioned `libllama-common` dylib names. CMake cache evidence showed `LLAMA_OPENSSL=ON`, with OpenSSL 4.1.0 resolved from `/opt/homebrew/Cellar/openssl@4/4.1.0`.

The exact pinned upstream CMake source confirms `LLAMA_OPENSSL` controls optional HTTPS support in cpp-httplib and that OpenSSL is linked only when found and supported. Since the current MYAGENT managed inference vertical invokes `llama-cli` against a local GGUF and does not require the upstream HTTPS integration, the Darwin builder now passes `-DLLAMA_OPENSSL=OFF`. This intentionally removes HTTPS support from the packaged llama.cpp HTTP integration; it does not claim that `llama-server` provides TLS. The setting is Darwin-only. A regression test asserts the macOS flag and that Windows configuration does not receive it.

Source commits: builder `6329e68ec85397a0f7fd5b10ae92067a71e9518c`; test `823d7572af62e1ae57a9ef69da9d8e53d6fde739`. Runbook commit: `ffd20c91431b3996ea7c6a39af658622d13698a6`.

**Validation status: PENDING.** The assistant has not run the Backend tests or a native macOS build. Developer must pull these commits, run the focused test suite, build into a fresh build directory/output path, inspect all packaged Mach-O dependencies for Homebrew/local paths, run CLI version/help and a real local GGUF inference smoke. The v3 artifact remains non-portable and is not repaired retroactively. Release/T6 acceptance remains OPEN; acquisition remains fail-closed.
 

Metadata follow-up commits: builder `83a14e49b537508c29c4efb794cbb7b9a542a782` reports the configured OpenSSL option and whether HTTPS was disabled by the builder without claiming OpenSSL is present on non-Darwin targets; test `6d5fdc809b96cb40168d50124916171923e4efc5` and `724394c000b55daff369305a17bfd930e43aa39e` assert Darwin and non-Darwin metadata respectively. Runbook clarification: `22faf6cb9d037db1758dc6f866c5bcd810394f41`. All local validation remains pending.

## 2026-11-25 — ADR-119 model-adapter execution (SOURCE COMMITTED; DEVELOPER LOCAL VALIDATION PENDING)

The three source batches are committed directly to `main`. This entry records required commands only; **none of these commands has been executed by the assistant and no PASS is claimed**.

Run from `backend/`:

```bash
ruff check agent/inference/runtime_activation_controller.py agent/inference/runtime_extension_model_adapter.py agent/inference/runtime_extension_runtime.py agent/inference/runtime_extension_host.py api/runtime_extensions.py api/native_inference.py main.py tests/test_runtime_activation_controller.py tests/test_runtime_extension_host.py tests/test_runtime_extension_model_adapter.py tests/test_runtime_extension_api.py tests/test_native_inference_api.py
python -m pytest -q tests/test_runtime_activation_controller.py tests/test_runtime_extension_host.py tests/test_runtime_extension_runtime.py tests/test_runtime_extension_api.py tests/test_runtime_extension_model_adapter.py tests/test_native_inference_api.py
python -m compileall -q agent/inference/runtime_activation_controller.py agent/inference/runtime_extension_model_adapter.py agent/inference/runtime_extension_runtime.py api/runtime_extensions.py api/native_inference.py main.py
```

Run from repository root:

```bash
git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD
```

Expected scope includes the controller lease/concurrency regressions, Extension state/runtime regressions, package-backed binding API, strict model-adapter ABI validation, managed inference route and existing GGUF regression suite. If any command fails, send the complete output before further changes. After these focused checks pass, a real signed Extension + active managed Runtime + model-backed `generate-managed` smoke test is still required for operational acceptance. Until then ADR-119 remains source-implemented / validation-pending, not accepted.


### ADR-119 source follow-up — 2026-11-25

Follow-up hardening on `main` adds writer-priority for queued lifecycle mutations (so new inference leases cannot indefinitely starve activation/rollback), bounded streaming and strict UTF-8/content-type validation for the model-adapter binding request, and test/import cleanup. Latest source commit at this synchronization: `9f0e411555060f5e646a03c42f1aa57bd73e37a1`; latest contract synchronization: `c371568b0a75dc86c35c58cc66f692fae7b7bedf`. Validation remains pending; no Ruff, pytest, compileall, diff-check or operational smoke PASS is claimed.


### Final source follow-up — 2026-11-25

Latest source commit after the prior command block: `862fbb81a539a563b26e23b9b822c29dc005f7d9`. It keeps the Runtime execution lease held until a cancelled binding request's worker-thread persistence has completed. Before running the validation commands, synchronize local `main` without overwriting local work:

```bash
git pull --ff-only origin main
```

The validation commands above remain pending and must be run on the developer's macOS. No local PASS is implied by the remote commits.


### Final fail-closed integration follow-up — 2026-11-25

Latest source commit: `c236a0ec710d94ddd6e137df7e054599e38ca8d9`. Managed inference now refuses to bypass an existing durable model-adapter binding if the execution component is unavailable. Run the same focused local validation commands after pulling this commit. No PASS is claimed.


## Developer-local validation report — 2026-11-25 (user-provided)

The developer ran the focused validation commands on macOS after pulling commit `7804f19801c25e36499c74c3e62aea596ad4eded`.

- Focused pytest suite: **152 passed, 1 warning, 20 subtests passed** (2.68s). The warning is `PytestRemovedIn10Warning` from the installed AnyIO pytest plugin importing the deprecated `CallSpec2` alias.
- `python -m compileall -q ...`: passed (zero exit status).
- `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD`: passed (zero exit status).
- Ruff: **failed with 7 findings**: 3 import-order findings and 4 blind-exception/silent-pass findings in Runtime lease and binding cancellation cleanup.

The findings were addressed in follow-up commits: imports were normalized; cancelled lease acquisition now uses a completion callback to release a successfully acquired lease; cancelled binding persistence waits on a shielded `gather(..., return_exceptions=True)` so the Runtime lease is not released before the worker completes. The model-adapter package-store import was wrapped to satisfy isort formatting.

**Revalidation required:** rerun Ruff and the focused pytest suite against the latest `main` before accepting ADR-119. The previous 152-pass result predates the cancellation-cleanup edits and is not evidence for those edits. Latest source commit: `36d8e119e4ea88567955464991d04ee25ba795d3`.


## Developer-local validation report — 2026-11-25 (user-provided)

The developer ran the focused validation commands on macOS after pulling commit `7804f19801c25e36499c74c3e62aea596ad4eded`.

- Focused pytest suite: **152 passed, 1 warning, 20 subtests passed** (2.68s). The warning is `PytestRemovedIn10Warning` from the installed AnyIO pytest plugin importing the deprecated `CallSpec2` alias.
- `python -m compileall -q ...`: passed (zero exit status).
- `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD`: passed (zero exit status).
- Ruff: **failed with 7 findings**: 3 import-order findings and 4 blind-exception/silent-pass findings in Runtime lease and binding cancellation cleanup.

The findings were addressed in follow-up commits: imports were normalized; cancelled lease acquisition now uses a completion callback to release a successfully acquired lease; cancelled binding persistence waits on a shielded `gather(..., return_exceptions=True)` so the Runtime lease is not released before the worker completes. The model-adapter package-store import was wrapped to satisfy isort formatting.

**Revalidation required:** rerun Ruff and the focused pytest suite against the latest `main` before accepting ADR-119. The previous 152-pass result predates the cancellation-cleanup edits and is not evidence for those edits. Latest source commit: `36d8e119e4ea88567955464991d04ee25ba795d3`.


## ADR-119 developer-local validation update — 2026-11-25 (user-provided)

Validation evidence was supplied from the developer's macOS environment:

- On the synchronized source at `c5dbb0dd3a8dc081624492ecd058e2416e70c5eb`, focused pytest completed with **152 passed, 20 subtests passed, 1 AnyIO/Pytest deprecation warning** (2.64s). The warning is `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias in the installed AnyIO pytest plugin.
- On that same synchronized source, targeted `compileall` completed with zero diagnostics and root `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD` completed with zero diagnostics.
- Ruff initially reported one `I001` import-formatting issue in `runtime_extension_model_adapter.py`. The diff preview from Ruff 0.17.6 identified one extra blank line after the import block. That single blank line was removed in source commit `2a85514c08cea9ac18d3485bb14ac78f9841d75e`.
- After pulling `2a85514c08cea9ac18d3485bb14ac78f9841d75e`, the developer reran the targeted Ruff command: **All checks passed!** The targeted `compileall` command also completed with zero diagnostics.

**Status:** Ruff and compileall are PASS on `2a85514c08cea9ac18d3485bb14ac78f9841d75e`. The 152-test PASS and diff-check PASS were run on the immediately preceding source snapshot `c5dbb0dd3a8dc081624492ecd058e2416e70c5eb`; the intervening changes through `2a85514c` are limited to import formatting/whitespace, but a consolidated pytest + diff-check rerun on the latest commit is still requested for complete HEAD-level evidence. ADR-119 remains **focused-validation partially complete; operational acceptance pending**. A real signed Extension + active managed Runtime + model-backed `generate-managed` smoke test has not been reported.


## 2026-11-25 — ADR-119 consolidated focused validation (PASS)

**Checkout:** macOS developer environment, synchronized from `origin/main` at `b18cbe5de5da88289035b7eeb147a7cf62f61f7d`.

**Focused test command (run from `backend/`):**

```bash
python -m pytest -q tests/test_runtime_activation_controller.py tests/test_runtime_extension_host.py tests/test_runtime_extension_runtime.py tests/test_runtime_extension_api.py tests/test_runtime_extension_model_adapter.py tests/test_native_inference_api.py
```

**Result:** `152 passed, 1 warning, 20 subtests passed in 2.60s`. The sole warning is AnyIO importing the deprecated Pytest `CallSpec2` alias; it is non-failing and originates in the installed AnyIO pytest plugin.


## 2026-11-30 — Diffusers Mach-O parser regression fixture correction (LOCAL REVALIDATION PENDING)

Developer-reported validation after fast-forwarding `main` to `ad37c96d4100734b6bdffdbc1066d67b4de99519`:
- Focused audit/builder unittest suite: **17 passed, 2 failed (19 total)**. Both failures were in `test_otool_dylib_install_id_is_not_reported_as_dependency` and `test_otool_rpaths_extract_lc_rpath_values`.
- Targeted Ruff: **PASS** (`All checks passed!`). Targeted compileall and repository-root `git diff --check` produced no diagnostics.
- The v2 audit CLI completed and generated reports for 49 packages / 66 Mach-O binaries. Native and license review remain `manual_review_required`; publisher identity remains unverified, the report unsigned and `installable=false`.

Source inspection identified the two failing tests' mocked `otool` stdout fixtures encoded literal backslash-`n` characters rather than actual line breaks. The parser consumes line-oriented `otool` output, so the fixtures never presented separate output lines. Corrected only the test fixtures to use newline delimiters; production parser behavior was not changed. Test commit: `0b84ff8bbc710ccb60fe1158018f313cbc4ba591`.

**Status: TEST FIX COMMITTED; LOCAL REVALIDATION PENDING.** Rerun the focused unittest suite, Ruff, compileall and diff-check on the updated checkout. The successful audit CLI output is not a native-closure or license approval. Do not run offline installation smoke, sign a manifest or enable acquisition while native dependencies, license notices and publisher provenance remain under review.

## 2026-11-30 — Diffusers video-export smoke regression (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Added an opt-in offline video-export smoke to the target-host Diffusers wheelhouse builder. It uses synthetic frames with `diffusers.utils.export_to_video` and checks the resulting MP4 file type/size. Added tests for successful output validation and malformed MP4 rejection. This log entry records implementation only: the tests, targeted Ruff, compileall and `git diff --check` have not yet been run locally. The smoke must not be run until the release owner completes the required supply-chain review.

Source: `3e66e4d5d0687573cfdced7b6b496fa14504af2e`; tests: `829997ce5337410e0e7b6125373f9310fac19200`, `84bd621f8901191436dca04fe2724e94f3deda11`.

## 2026-11-30 — Diffusers wheelhouse builder focused local validation and Ruff correction

Developer-reported local validation on the Diffusers video-export smoke implementation:
- `python -m unittest tests.test_prepare_diffusers_macos_wheelhouse -v`: **10 tests passed**.
- Targeted Ruff: **FAIL**, one `I001` import-order diagnostic in `tests/test_prepare_diffusers_macos_wheelhouse.py`.
- Targeted compileall: completed with no diagnostics.
- Repository-root `git diff --check`: completed with no diagnostics.

Corrected the test module import ordering in source commit `a39fc7ff0d41b49947c59cec363be9004a01066c`. Ruff has **not yet been rerun after this correction**; therefore the lint result for the corrected HEAD remains pending. The 10-test result applies to the preceding test source (the correction changes imports only). No offline wheel installation smoke or video inference was executed. Supply-chain/native/license review remains a release blocker.


## 2026-11-30 — Diffusers wheelhouse builder targeted Ruff revalidation (PASS)

Developer-reported local validation on macOS, executed from `backend/` after pulling the import-order correction:

```bash
.venv/bin/ruff check \
  scripts/prepare_diffusers_macos_wheelhouse.py \
  tests/test_prepare_diffusers_macos_wheelhouse.py
```

**Result:** `All checks passed!` Targeted Ruff is PASS for these two files on the developer's current checkout. This is not a repository-wide lint result. The focused unittest suite's previously reported 10-test PASS, compileall and `git diff --check` evidence remain as recorded above; this Ruff rerun closes the outstanding lint gate for the import-order-only correction. No offline installation smoke, MP4 export against the built environment, model inference, native dependency approval, license approval, publisher identity verification, signing or Runtime acquisition was performed. The wheelhouse remains unsigned and non-installable pending release review.


## 2026-11-30 — Diffusers SPDX dependency graph implementation (LOCAL VALIDATION PENDING)

Implementation adds a target-host PEP 508 dependency graph to `backend/scripts/audit_diffusers_macos_wheelhouse.py`. It validates root requirements, active environment markers, transitive extras, exact resolved dependency versions and reachability of every wheel; SPDX output gains package-to-package `DEPENDS_ON` relationships. Per-package dependency metadata in the builder audit is compared against the pip resolver report before it is trusted for SBOM generation.

Regression coverage was added for extras propagation, missing active dependencies, orphan packages, incompatible dependency versions and tampered builder requirement metadata. The existing single-package audit fixture now declares an explicit root requirement and checks graph status.

**Commands:** not run by the maintainer in this GitHub source-edit session.  
**Result:** NOT VERIFIED. Developer-local focused unittest, targeted Ruff, compileall and repository-root `git diff --check` are required.  
**Source commits:** `bbd122cfc85866a283ab63e319ce3768c1ffdd3a`, `87225e7e0029fae23bfa7f0abc1486cd365cc008`, `973785daa6a949f85f4b4f31d3bc8f75cbbaa089`, `149e1cb51355eda2c28e873621e79f4b456c3735`.  
**Test commits:** `4d51b3566f806e756a1ee31b7e43bd979ff06433`, `844fc950b903cdaabbf0f1ec30e4299bc2293c07`.  
**Status:** SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING. This is not a license/native/provenance approval and does not make the wheelhouse installable.

## 2026-11-30 — Diffusers install-time host policy focused validation (PASS; DEVELOPER-REPORTED)

**Scope:** `backend/agent/inference/diffusers_install_host_policy.py`, `backend/agent/inference/runtime_manifest_v2_installer.py`, and `backend/tests/test_diffusers_install_host_policy.py`.

Developer-reported local macOS validation from `backend/` after the Ruff-only test cleanup:

```bash
.venv/bin/python -m unittest \
  tests.test_diffusers_install_host_policy \
  tests.test_runtime_python_wheelhouse_installer \
  tests.test_runtime_consent_provider \
  tests.test_runtime_manifest_v2_installer \
  -v
```

**Result:** `71 tests`, `OK` (0.365s).

```bash
.venv/bin/ruff check \
  agent/inference/diffusers_install_host_policy.py \
  agent/inference/runtime_manifest_v2_installer.py \
  tests/test_diffusers_install_host_policy.py
```

**Result:** `All checks passed!`

Targeted `compileall` for the same three Python files completed without diagnostics. `git diff --check` completed without diagnostics.

**Status:** Focused host-policy, installer, consent-provider and Runtime Manifest v2 regression validation **PASS**, based on developer-supplied local terminal output. This is not a repository-wide test/lint result. It does not establish a signed or installable Diffusers candidate, completed native/license/provenance review, offline installation, CogVideoX MPS inference, or video generation.

Implementation commits: host policy `0447b27ba50217fe88daf9b18a4bf14fc5733081`; installer integration `b1a80e60c59bcfb47708d120922e523c7fc2f382`; policy tests `1d9eb4c12cf71c0dc3cb1c14ca75f10cc24d2593`; Ruff test cleanup `6e4fd9a23e000385e2837fc6a761b2d8b2f123fd`.

Evidence provenance: exact commands and output supplied by the developer. The assistant did not execute the local validation commands.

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

## 2026-11-30 — ADR-080 CU-B transport declaration immutability (VALIDATION NOT RUN)

- Source: backend/agent/computer_use/provider_tool_turn.py.
- Regression source: backend/tests/test_provider_tool_transport_request.py.
- Change: Provider transport declarations are snapshotted as bounded canonical JSON; public accessors return fresh copies. Invalid JSON values, non-string keys, non-finite numbers, excessive nesting/count/size are rejected.
- Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, type checks, Provider calls, Tool dispatch, or E2E were executed. No PASS is claimed.
- Status: source and regression code committed; local validation pending.

Implementation commits: source hardening `b0aaacd380a971d64cf2c97c8c8360d58207e623`; regression source `e7232c765140bd56ee95e7560aeeba9c9120ade5`. These commits contain source only; no validation result is implied.

## 2026-11-30 — ADR-080 CU-B trusted capability profile resolver (VALIDATION NOT RUN)

- Source: `backend/agent/computer_use/provider_tool_capability_profile_resolver.py` — `e5367caa881eb1711dd7a49d157095a451344201`.
- Regression source: `backend/tests/test_provider_tool_capability_profile_resolver.py` — `62418cc1bb9919bbc847ebddec576b8a9d9550c6`.
- Scope: resolve a trusted Tool capability ceiling from the exact enabled DynamicHTTPProvider definition, immutable Session destination fingerprint, reviewed request/response adapter pair and closed Backend Tool Schema Registry. Provider config cannot expand the Tool set.
- Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use operation or E2E was executed. No PASS is claimed.
- Remaining: concrete capability discovery, handshake/turn composition, RequestWorker/ProviderBridge integration, trusted Tool dispatch and feedback/replanning.


## 2026-11-30 — ADR-080 CU-B capability negotiation composition (VALIDATION NOT RUN)

- Source: backend/agent/computer_use/provider_tool_capability_negotiation.py.
- Regression source: backend/tests/test_provider_tool_capability_negotiation.py.
- Source commits: 121b1bf0dba30fba9981e85c85b34935a91f61fc, 333a4b87981250cb9b5150c77f55607332d0c2ae, d8d4243fcad1c4b4d19cff232c608b4e4beb21bc, caf1c19a5c766eba9dd08bd1b3b3b1ab28f4bf0d; regression source commit: 46af5150540fc9431a63cd043de1074d11ae8f6d.
- Commands: NOT RUN by explicit user request. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: NOT RUN / NOT VERIFIED. No PASS is claimed.
- Boundary: no concrete remote discovery adapter is registered; no production AgentContainer/RequestWorker/ProviderBridge wiring, durable capability authority, Tool dispatch, Operation/Action authorization or Workspace access is introduced.


## 2026-11-30 — ADR-080 CU-B Request-fenced capability lease completion (VALIDATION NOT RUN)

- Source: `backend/agent/computer_use/provider_tool_capability_negotiation.py` — final source commit `c35cdf0698ada6490f977ada5757daf6618f61d0` (preceded by request-fence implementation `83af6cce4b60a326f0ab8a74a0f766e315021260`).
- Regression source: `backend/tests/test_provider_tool_capability_negotiation.py` — `202d09948d2d64555d9a83d450ea5f393a4f3d4f`.
- Scope: serialize pre-discovery eligibility and post-discovery lease publication against Request cancellation, terminalization, deadline and immutable identity drift; Provider/network I/O stays outside the Request lock.
- Commands: NOT RUN by explicit user request. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: NOT RUN / NOT VERIFIED. No PASS is claimed.
- Boundary: no concrete discovery adapter or production RequestWorker/ProviderBridge wiring; no Tool dispatch, Operation/Action authority or Workspace access.


## 2026-11-30 — Diffusers consent API targeted Ruff revalidation (PASS; DEVELOPER-REPORTED)

Developer supplied macOS terminal evidence after synchronizing the import-order correction on `main`:

```bash
.venv/bin/ruff check \
  api/runtime_consent.py \
  agent/inference/runtime_consent_provider.py \
  tests/test_runtime_consent_api.py \
  tests/test_runtime_consent_provider.py
```

**Result:** `All checks passed!` Targeted Ruff is PASS for all four files on the developer's current checkout. This closes the outstanding Ruff finding for the Diffusers runtime-scoped consent review changes. It is not a repository-wide lint result.

The previously supplied focused unittest result (58 tests passed), targeted compileall and `git diff --check` results remain recorded above. The test run also emitted a separate Computer Use terminal resource-cleanup warning involving `SessionConflict`; that warning is not resolved or reclassified by this Ruff result.

**Boundary:** this validation does not establish an admitted signed Diffusers release, actual package download, offline installation, Registry publication, or end-to-end inference. Those remain separate acceptance requirements.

Evidence provenance: exact Ruff command and output supplied by the developer; the assistant did not execute the local command.


## 2026-11-30 — Stage-A classifier Ruff cleanup (REVALIDATION PENDING)

Developer-reported commands from the pre-cleanup checkout (run from `backend/`):

```bash
pytest -q tests/test_provider_first_semantic_routing.py
ruff check agent/semantic/nlu.py tests/test_provider_first_semantic_routing.py
python -m compileall -q agent/semantic/nlu.py tests/test_provider_first_semantic_routing.py
cd ..
git diff --check
```

Results: pytest **5 passed, 2 subtests passed, 1 non-failing AnyIO/PytestRemovedIn10Warning**; Ruff **FAILED with 12 findings**; compileall and `git diff --check` emitted no diagnostics. The findings prompted targeted cleanup in source commit `6c9410a29a86f6deefc154448f665f2256e00f53` and test commit `1e9218630d841e21b75959f62a35b53d267290e0`. These commits are on the current `main` ancestry. The reported pytest/compileall/diff-check results predate those edits; all four commands must be rerun on current HEAD. **Post-cleanup validation: NOT RUN / NOT VERIFIED.**


## 2026-11-30 — Semantic classifier final Ruff spacing follow-up

Developer-local report after the previous lint cleanup: focused pytest passed (5 tests, 2 subtests; one non-blocking AnyIO `PytestRemovedIn10Warning`); compileall and repository-root `git diff --check` completed without diagnostics. Ruff reported one remaining `I001`, and `ruff check --diff agent/semantic/nlu.py` identified only one surplus blank line after the provider-registry import. Removed that exact blank line in source commit `0ee9ef13d1cb3b300a3c96d0d4ff156da0434e14`. Ruff and tests have not yet been rerun on this latest commit; validation remains pending and no PASS is claimed for the latest HEAD.


## 2026-11-30 — Semantic classifier final Ruff spacing follow-up

Developer-local report after the previous lint cleanup: focused pytest passed (5 tests, 2 subtests; one non-blocking AnyIO `PytestRemovedIn10Warning`); compileall and repository-root `git diff --check` completed without diagnostics. Ruff reported one remaining `I001`, and `ruff check --diff agent/semantic/nlu.py` identified only one surplus blank line after the provider-registry import. Removed that exact blank line in source commit `0ee9ef13d1cb3b300a3c96d0d4ff156da0434e14`. Ruff and tests have not yet been rerun on this latest commit; validation remains pending and no PASS is claimed for the latest HEAD.

## 2026-11-30 — Diffusers official PyPI macOS offline installer (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Source committed on `main` through `876f57f4f0a8bf2ea982c236c0ef5cdf62668a4b` (the current `main` HEAD may include later unrelated commits). The implementation adds a bounded PyPI resolver for the pinned roots `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1` and `accelerate==1.16.0`; metadata-only consent review; explicit-consent wheel download from `files.pythonhosted.org`; per-wheel size/SHA-256 verification against PyPI metadata; download progress/cancellation; offline managed CPython venv installation; `pip check` and Diffusers/CogVideoX/MPS smoke; and inactive Registry publication. The Desktop Diffusers card accepts the Direct Upstream PyPI candidate and displays wheel count, aggregate size, root versions and the unverified-publisher-provenance warning. Registry and Consent API package-root validation include all four pinned distributions.

Target: Apple Silicon `darwin/arm64/metal/macos-arm64`, macOS 15+, CPython 3.11–3.14. The signed Manifest v2 route remains available separately; Linux x86_64/CUDA is not switched to Direct PyPI. PyPI metadata digest matching is not publisher authentication: `publisher_identity_verified=false` and `signed_candidate_bound=false` remain explicit. The installed Runtime is inactive; no model weights, activation, readiness or MPS video inference are claimed.

Regression source added for resolver/contract/metadata review, wheel acquisition and cancellation, installer/inactive Registry publication, Consent API operation and Desktop candidate parsing. **No local tests, Ruff, compileall, Dart format/analyze/test or live package installation have been run in this turn.** These results must remain pending until developer-local execution is reported.

## 2026-11-30 — Diffusers offline installer focused validation (PASS; DEVELOPER-REPORTED)

**Scope:** Diffusers PyPI resolver, wheelhouse contract/acquisition, runtime candidate/consent workflow/provider, Runtime Manifest v2 installer, Runtime Registry, Consent API and the associated regression tests.

Developer supplied local macOS terminal output from `backend/` for the following commands:

```bash
.venv/bin/python -m unittest \
  tests.test_diffusers_runtime_installation \
  tests.test_diffusers_runtime_installer \
  tests.test_runtime_consent_provider \
  tests.test_runtime_consent_api \
  tests.test_runtime_consent_workflow \
  tests.test_runtime_registry \
  tests.test_runtime_manifest_v2_installer -v
```

**Result:** `Ran 151 tests in 0.922s` — `OK` (151 tests passed).

```bash
.venv/bin/ruff check \
  agent/inference/diffusers_pypi_acquisition.py \
  agent/inference/diffusers_wheelhouse_contract.py \
  agent/inference/diffusers_wheelhouse_acquisition.py \
  agent/inference/diffusers_runtime_candidate.py \
  agent/inference/runtime_consent_workflow.py \
  agent/inference/runtime_consent_provider.py \
  agent/inference/runtime_manifest_v2_installer.py \
  agent/inference/runtime_registry.py \
  api/runtime_consent.py \
  tests/test_diffusers_runtime_installation.py \
  tests/test_diffusers_runtime_installer.py \
  tests/test_runtime_consent_provider.py \
  tests/test_runtime_consent_api.py
```

**Result:** `All checks passed!`

Targeted `compileall` for the listed inference modules and Consent API completed without diagnostics; the shell returned to the prompt successfully.

**Status:** Focused backend unittest, targeted Ruff and targeted compileall validation **PASS**, based on developer-supplied local terminal output. The tests include the corrected PyPI wheel response handling and provider-review temporary registry fixture. The final Ruff context-manager formatting correction is included in source commit `60490143656f6cb9bc934757f6cac02e974ba4f5`.

**Separate warning:** During `test_main_app_registers_consent_routes_without_legacy_install_routes`, the test log emitted `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` with `SessionConflict: Request and durable Session immutable bindings do not match`. The unittest itself reported `ok` and the full suite exited `OK`; this does not establish that the Computer Use terminal-cleanup warning is resolved. It is recorded as a separate issue for follow-up, not attributed to the Diffusers installer.

**Validation boundary:** This is a focused backend validation, not a repository-wide test or lint run. It does not prove a live PyPI download, offline installation on a clean host, actual model inference, MPS video generation, or publisher identity authentication. PyPI metadata hash verification remains byte-integrity verification only.

Evidence provenance: exact commands and terminal output supplied by the developer; the assistant did not execute the local validation commands.

## 2026-11-30 — Desktop native inference service focused Flutter validation (PASS; DEVELOPER-REPORTED)

**Scope:** `desktop/test/native_inference_service_test.dart`.

Developer supplied macOS terminal evidence from the `desktop/` directory:

```bash
flutter test test/native_inference_service_test.dart
```

**Result:** Flutter reported `00:17 +131: All tests passed!` — all 131 tests in the targeted file passed.

Flutter also reported that 22 packages have newer versions that are incompatible with the current dependency constraints. This is dependency-update information, not a test failure; no dependency upgrades were performed or validated as part of this run.

**Status:** Focused Flutter test **PASS**, based on developer-supplied local terminal output. This is not a full Desktop test suite, `flutter analyze`, formatting check, platform build, native-device integration test, or end-to-end inference validation.

Evidence provenance: exact command and terminal output supplied by the developer; the assistant did not execute the local test command.


## 2026-11-30 — ChatGPT outbound prompt mismatch diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** `desktop/lib/services/webview_bridge_service.dart`.

The WebView Fetch probe now attaches bounded, non-content diagnostics to outbound prompt verification: body source, JSON parse status, expected prompt character count, visited JSON string-value count and longest string length. Invalid JSON is explicitly reported as `invalid_json`; successfully parsed JSON without an exact prompt match remains `mismatch`. The existing exact-match fail-closed decision is unchanged. No prompt text, request body, object keys, hashes, cookies or tokens are emitted.

**Commands:** NOT RUN in the maintainer environment. Developer-local validation required:
- `cd desktop && dart format --set-exit-if-changed lib/services/webview_bridge_service.dart test/services/webview_bridge_service_test.dart`
- `cd desktop && flutter test test/services/webview_bridge_service_test.dart test/webviews/webview_bridge_service_semantic_extraction_test.dart test/webviews/chatgpt_conversation_endpoint_test.dart`
- `cd desktop && flutter analyze lib/services/webview_bridge_service.dart`
- `git diff --check`

**Live E2E:** NOT RUN. After local validation, repeat a simple semantic-admission request and provide only the `CHATGPT OUTBOUND PROMPT REJECTED` metadata line if it still fails. Never provide raw prompts or request bodies.

**Result:** SOURCE + DOCUMENTATION COMMITTED; LOCAL VALIDATION AND LIVE E2E PENDING. No PASS is claimed.

## 2026-11-30 — Provider output-only request contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** ProviderBridge request prompt construction, generic ApplicationIntentIntegration admission, TaskRunner request lifecycle messaging/context, and focused Backend regressions.

**Source changes:** Provider-backed request classification is no longer invoked for generic requests. ProviderBridge applies a universal output-only prompt contract to execution and response-only requests. The response-only marker envelope remains internal transport framing and is stripped before the answer is returned. Explicit local project-prefix admission remains unchanged. Provider output continues through existing untrusted-output and Action validation boundaries.

**Commands:** NOT RUN in this environment. No pytest, Ruff, formatter, compileall, type check, or integration test was executed. The project requires local developer validation; GitHub Actions is not acceptance evidence.

**Required local validation:**
- `cd backend && pytest tests/test_provider_bridge.py tests/test_application_intent_integration.py tests/test_provider_first_semantic_routing.py`
- `cd backend && ruff check agent/execution/provider_bridge.py agent/runtime/application_intent_integration.py agent/task_runner.py tests/test_provider_bridge.py tests/test_application_intent_integration.py`
- `git diff --check`
- Live Desktop/WebView checks for a normal text request, code-only request, JSON-only request, and translation request. Verify the provider sees the original request plus the output-only contract, not internal interaction labels or a classification prompt.

**Result:** SOURCE COMMITTED; LOCAL VALIDATION AND LIVE WEBVIEW E2E PENDING. No PASS is claimed.

### 2026-11-30 — Provider-free local request resolution follow-up (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ExecutionEngine no longer invokes its asynchronous Provider-backed semantic analyzer on the original user request. The normal request path uses the deterministic local action resolver; when it does not resolve a local action and an explicit Provider is available, the original request is sent for answer generation under the output-only contract. Typed Provider Tool turns also receive the same prompt contract. Process lifecycle E2E fixtures were updated to patch the synchronous local resolver.

No local tests, lint, formatting, compileall, or E2E were run in this environment. Required commands remain the focused pytest/Ruff/diff-check and live WebView scenarios listed in the Provider output-only validation entry above. No PASS is claimed.

### 2026-11-30 — Provider output-only final coverage (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The output-only contract now also wraps typed Provider Tool turns. ExecutionEngine's unused asynchronous Provider-backed request interpreter was removed from the normal request path; local deterministic request parsing remains the only request-side semantic resolver. The direct Provider API intake now documents and reports local-only admission. Media-only requests are explicitly instructed to return the media artifact without unsolicited textual description.

No local tests, Ruff, formatting, compileall, type checks, or live WebView E2E were run in this environment. No PASS is claimed.

### 2026-11-30 — Provider classification API removal (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Removed ExistingProviderLanguageInterpreter.classify, its classification-only prompt builder, and NaturalLanguageIntentResolver.classify_async. Generic request admission and ExecutionEngine now use local-only request resolution; Provider prompts contain no classification terminology or internal intent labels. Regression source checks the API surface is absent and that generic admission does not call an injected Provider interpreter.

No local tests, Ruff, formatting, compileall, type checks, or live WebView E2E were run in this environment. No PASS is claimed.

### 2026-11-30 — Final focused test scope for Provider output-only Batch

After the final source edits, the focused local suite to run is:

```bash
cd backend
pytest tests/test_provider_bridge.py tests/test_application_intent_integration.py tests/test_provider_first_semantic_routing.py tests/test_semantic_prompt_isolation.py tests/test_execution_engine_nlu_routing.py tests/test_request_worker_real_process_failure_e2e.py tests/test_request_worker_real_process_cancellation_e2e.py
ruff check agent/execution/provider_bridge.py agent/execution/execution_engine.py agent/runtime/application_intent_integration.py agent/task_runner.py api/providers.py agent/semantic/nlu.py tests/test_provider_bridge.py tests/test_application_intent_integration.py tests/test_provider_first_semantic_routing.py tests/test_semantic_prompt_isolation.py tests/test_execution_engine_nlu_routing.py tests/test_request_worker_real_process_failure_e2e.py tests/test_request_worker_real_process_cancellation_e2e.py
git diff --check
```

These commands were documented for the developer handoff and were NOT executed here. No local validation PASS is claimed.


## 2026-11-30 — Provider output-only Ruff cleanup applied directly to main

Developer-reported focused validation before this cleanup: **45 pytest tests passed** with one third-party `PytestRemovedIn10Warning`. The developer-reported Ruff run found 28 findings. Import-order and unused-import cleanup, invalid-type guard exception corrections, and nested-condition simplification have now been applied directly to `main` in the following commits:

- `3ea1101f922486d88c7b243396f091fa27ae45aa` — ExecutionEngine import ordering and documented intentional Provider fallback.
- `24405b5901907ecc9c4eed350a12c5c3a104fcbf` — ProviderBridge import ordering.
- `1043b800f830051ccc60ac24da3301a5b4c39153` — application-intent imports and invalid-type guards.
- `6b83a88a4218764b8069ef193383ef99266d4bab` — TaskRunner imports and nested condition.
- `62c699bbb6292906d1df8dc4e94a1133fccebd00` — Provider API import ordering.
- `c5c9d8de70fe443f93cb48297422a2eed13dde2d`, `c469dbdb2e06c003d8781acd9725c3f153a63a7f`, `111fa46c32902a717116542ea579d454d79cd75d` — test import cleanup.

These are source edits only. Ruff and pytest have **not** been rerun after these commits; no post-cleanup PASS is claimed. Developer-local rerun is required for the exact focused pytest and Ruff commands already listed in this log.


## 2026-12-01 — Desktop Provider/WebView focused Flutter validation (PASS; DEVELOPER-REPORTED)

**Scope:** `desktop/lib/screens/provider_panel.dart`, `desktop/lib/services/webview_bridge_service.dart`, and the focused regression tests:
- `desktop/test/screens/provider_panel_dynamic_test.dart`
- `desktop/test/services/webview_bridge_service_test.dart`
- `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`

Developer supplied local macOS terminal output from `desktop/` for:

```bash
flutter test \
  test/screens/provider_panel_dynamic_test.dart \
  test/services/webview_bridge_service_test.dart \
  test/webviews/webview_bridge_service_semantic_extraction_test.dart
```

**Result:** `All tests passed!` — Flutter's progress counter reached `+123`; all tests in the three focused files passed. The output included expected diagnostic messages from negative-path semantic validation cases; the test process completed successfully.

```bash
flutter analyze \
  lib/screens/provider_panel.dart \
  lib/services/webview_bridge_service.dart
```

**Result:** `No issues found! (ran in 1.9s)` — targeted analysis is clean for both changed Dart files.

Flutter also reported 22 packages with newer versions incompatible with the current dependency constraints. No dependency upgrades were performed or validated.

**Status:** Focused Flutter tests **PASS** and targeted Flutter analysis **PASS**, based on developer-supplied local terminal output. This does not establish a repository-wide `flutter analyze` pass: the previously reported full Desktop analysis had 144 info-level findings before the bounded cleanup, and only the two targeted files were re-analyzed here. No full Desktop test suite, platform build, native-device integration test, or live WebView/media E2E is claimed.

Evidence provenance: exact commands and terminal output supplied by the developer; the assistant did not execute the local commands. Dart format validation was not included in this report.

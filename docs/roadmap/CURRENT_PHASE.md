## 2026-11-11 — ADR-076 Batch 4 Native Input focused local validation PASS

The developer validated source baseline `4b7cefb947d4bb8b02e634d4e7dc9bdfc3261e29` on the local Mac. Swift `swiftc -typecheck backend/agent/computer_use/macos_native_input.swift` completed without diagnostics; `pytest -q backend/tests/test_computer_use_macos_native_input.py` passed **14/14** tests. This closes Batch 4's focused adapter-contract validation gate only. No production Action catalogue or Operation execution wiring is added; Batch 5 owns catalogue integration. Actual CGEvent dispatch, macOS TCC attribution, live UI side-effect verification and full Computer Use E2E remain Batch 7 gates. Exact evidence: `docs/history/VALIDATION_LOG.md`. Preserve `backend/data/`.

---


## 2026-11-11 — ADR-076 Batch 4 Native Input scope accepted; source implementation not started

Batch 4 is scoped in ADR-076. The implementation will add a separate fixed-purpose Swift/Quartz CGEvent helper and a typed Python adapter for semantic click, visual click and a restricted non-destructive key allowlist. `TYPE_TEXT` remains explicitly excluded. The adapter must use Batch 3 Operation target revalidation and ProcessManager cancellation/timeout. It will not be connected to product Action execution or add catalogue entries; Batch 5 owns that integration. Native macOS/TCC and real dispatch acceptance remain Batch 7 gates. Preserve `backend/data/`.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution (FOCUSED LOCAL TEST VALIDATION PASS)

The developer validated Batch 3 on the local Mac at source checkout `3f3974625d018f0e18b3ee7151091d3e9f7ed4d9`. Five focused Backend suites passed: Target Resolution 5/5, Observation Snapshot Registry 19/19, Visual Evidence Store 7/7, Operation Action Execution 9/9 and Operation Terminal Verification 8/8 — **48/48 total**. Exact commands and evidence provenance are in `docs/history/VALIDATION_LOG.md`.

**Status:** Batch 3 focused local test gate PASS. This does not establish formatter/analyzer/compile/build success, native Quartz dispatch, live macOS/TCC, actual pre-dispatch consumer integration or full Computer Use E2E acceptance. Proceed to Batch 4 only for native-input API/integration; do not add Actions before Batch 5 catalogue/policy/verifier readiness. Preserve `backend/data/`.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution source implemented; local validation pending

- Recorded Batch 3 domain boundary, dependencies, affected files and acceptance criteria in ADR-076.
- Implemented Operation-bound semantic AX target binding with source timestamp freshness (30-second maximum age; 2-second future skew), exact request/Operation digest/application/window/element/process identity and a trusted live-revalidation callback.
- Implemented Operation-bound visual target binding against exact local Visual Evidence ownership and digest, with validated image dimensions and in-bounds image-relative integer pixels. The visual metadata method does not return image bytes.
- Added direct/regression test source in backend/tests/test_computer_use_operation_target_resolution.py.
- Batch 3 does not enable native input or add Action catalogue entries. Batch 4 owns Quartz coordinate mapping and native live-window revalidation; Batch 5 owns Action catalogue integration.
- **LOCAL VALIDATION PENDING:** no tests, formatter, analyzer, compile, build or macOS/TCC checks were run during coding. After all Batch edits, request the minimum essential local tests one command at a time and wait for developer output.
- Native macOS/TCC and full Computer Use E2E remain open. Preserve backend/data/.

---

## 2026-11-11 — Native GGUF Debug-bundle smoke acceptance (DEVELOPER-REPORTED PASS; PHASE OPEN)

- The developer validated the bundled llama.cpp runtime on macOS arm64 / Apple M4 with `dolphin3-ollama.gguf`.
- Standalone CLI generation and direct Backend `POST /api/v1/native-inference/gguf/generate` both returned non-empty model output; the API returned HTTP 200 and the subsequent status reported `verified_for_generation=true` and `ready_for_generation=true`.
- This is a bounded local runtime/API acceptance result for one Debug app bundle and one GGUF model. It does not close Native Inference / Phase 25.7.
- Remaining gates include automated Backend/Flutter regressions, complete Desktop UI-to-Backend E2E, Release packaging and distribution signing/notarization, Windows, all-engine packaging, other model families, and cancellation/timeout/restart/resource acceptance.
- Full evidence and provenance: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-12 — ADR-076 is the sole open Computer Use contract; Batch 2 source implemented

- ADR-076 in `docs/03_ARCHITECTURE_DECISIONS.md` is the **only open normative Computer Use contract**. The former Phase 17 Screen Observation contract and ADR-072 standalone Computer Use contract authority are closed/retired; the old redesign proposal is closed as superseded. Historical notes and macOS acceptance checklists are not competing contracts.
- Batch 2 — Accessibility + local Visual Capture with separate explicit consent and independent modality lifecycles — has source and direct/regression test changes committed on `main` (source/test baseline recorded in `docs/history/VALIDATION_LOG.md`). This supersedes the stale “source not implemented” status below.
- **Batch 2 focused local test validation: PASS (developer-reported, 75/75).** The five essential Backend modules passed 40/40 and the four focused Flutter suites passed 35/35 on checkout `f4c46f7d3166ac2d9004d595fb61b41c7aa65926`; exact commands and scope are recorded in `docs/history/VALIDATION_LOG.md`.
- Batch implementation rule: finish all production code, integration and direct/regression test-source changes before running any test. No tests, formatting, analyzer, compile or build commands during coding. See ADR-076 Amendment C.
- This PASS does not establish live ScreenCaptureKit capture, actual responsible-client Screen Recording TCC attribution, packaged macOS behavior or end-to-end Computer Use acceptance; those remain OPEN. macOS Screen Recording TCC and Accessibility TCC remain independent. No modality fallback, whole-display capture, persistent recording or Provider image disclosure is permitted. Preserve `backend/data/`.
- Do not infer scope for future ADR-076 batches from numbering. Define each batch from current source, dependencies and contract evidence first.

---

## 2026-11-10 — ADR-076 Desktop runner focused validation PASS (DEVELOPER-REPORTED)

- The bounded Desktop Operation runner now distinguishes pre-dispatch admission rejection from an attempted/unknown Action outcome. The former does not claim a possible native side effect; the latter remains fail-stop and non-replayable.
- Added a focused regression for invalid admission response, proving no Execute or finalization call occurs.
- Source commit: a7aad8722a0fc348fed73e42fb95dba8d96033aa.
- **Validation:** runner 7/7, timeline 12/12, Operation transport 8/8, native inference 43/43 — **70/70 PASS**. Targeted analyzer: 0 errors, 0 warnings, 27 info notices. `git diff --check` completed without errors. Five Desktop files were formatted before testing; exact commands/results are recorded in `docs/history/VALIDATION_LOG.md`.
- Batch 2 scope and acceptance criteria are now recorded in ADR-076 and its source/direct regressions are implemented. The focused Backend and Flutter test gate is PASS (75/75); live macOS/TCC and end-to-end acceptance remain open.
- Native macOS/TCC and end-to-end acceptance remain open.
- No Backend changes, Action catalogue expansion, backend/data/, process-wide Execution Gate, native input or screenshot path.

---

## 2026-11-10 — ADR-076 Desktop Action lifecycle orchestration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- **Existing implementation:** Operation proposal extraction, authenticated create/list/read/decision transport, conversation-scoped reload and canonical Operation card with one approval surface. Legacy Action proposals remain available for effects outside the current Backend descriptor catalogue.
- **New orchestration:** after the single Operation approval, Desktop derives the bounded launch/focus sequence only from the Backend-canonical envelope, submits Action admission with stable idempotency keys, executes by the Backend-returned durable Action ID, and requests independent Operation finalization after all Actions succeed.
- **Ordering and recovery:** launch precedes focus when both are allowed. A later Action is not admitted unless the prior Action has verified success. Continue is available only when the durable Action ledger is a verified-success prefix; an admitted/unknown Action is never replayed automatically.
- **Approval model:** no per-Action approval prompts or controls. Continue resumes an already-approved Operation; it does not create a new approval or expand its immutable scope.
- **Tests added:** runner tests cover sequential execution, fail-stop behavior, ambiguous admission fencing, safe resume, idempotent success replay and unsupported scope rejection. Widget tests cover continuation visibility and the no-replay state.
- **Source commit:** `ffaacc9a055292985c05818dbe8a02daf14e0b41`.
- **Local validation:** formatter, focused Flutter tests and targeted analyzer for this new source slice are pending developer execution. No PASS is claimed.
- **Still open:** native macOS/TCC acceptance, packaged runtime checks and end-to-end Computer Use acceptance.
- **Invariant:** Backend authority retained; no process-wide Execution Gate; no Action catalogue expansion, native input or screenshot path; preserve `backend/data/`.

---

## 2026-11-10 — ADR-076 Desktop Operation transport validated; UI integration next

- **Completed:** authenticated Operation lifecycle API client and eight mocked HTTP tests.
- **Local validation PASS:** focused Flutter test **8/8**; targeted analyzer **No issues found** on source baseline `b2eb69e7199f56bf505dce32eb1f5b8a6d3572d4` (developer-reported).
- **Next bounded batch:** inspect conversation timeline, message rendering, approval components and existing orchestration/tests; implement the bounded Operation card with one approval surface and wire create/list/read/decision/admission/execution/finalization to the service.
- **Still open:** UI/orchestration validation, native macOS/TCC acceptance and end-to-end Computer Use acceptance.
- **Invariant:** Backend remains authoritative. No process-wide Execution Gate may be reintroduced. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Desktop Operation API client (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added authenticated Desktop Operation lifecycle transport in `desktop/lib/services/computer_use_operation_service.dart`: create, conversation-scoped list/read, approve/reject, constituent Action admission, execution by durable Action ID, and independent terminal finalization.
- The service uses the existing local Desktop bearer authentication, forwards Backend-generated approval/digest identities unchanged, validates bounded identifiers and response envelopes, and never constructs trusted descriptors or dispatches native input itself.
- Added eight mocked HTTP Flutter tests covering each lifecycle route, authentication, conversation scoping, malformed inputs, Backend-declared failures and malformed list responses.
- Desktop Operation UI/orchestration is not wired yet. Local Flutter test/format/analyzer validation is pending; this source batch does not claim end-to-end Computer Use acceptance.

- Next: wire the Operation lifecycle into the Desktop conversation UI with one approval surface per bounded Operation; preserve the existing legacy Action flow for compatibility until migration tests pass.
- No process-wide Execution Gate, new Action type, native dispatch path, or `backend/data/` change.

---

## 2026-11-10 — ADR-076 Batch 1 runtime slice (SOURCE IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS)

- Added pre-dispatch enforcement of the immutable Operation deadline; native Action timeout is clamped to the remaining whole-second Operation budget.
- Expired-before-dispatch Actions are durably closed without native dispatch; persistence uncertainty retains the request fence and blocks retry.
- Backend lifespan now recovers interrupted Operation records before recovering interrupted request lifecycles.
- Focused regression tests added for deadline enforcement, Computer Use request recovery and startup ordering. Developer-reported local validation on source commit `0f5130ca9c56ea458b8fa69a20589849aadd5b48`: **49/49 tests PASS**; compileall and diff-check completed without reported errors. This validates only the six focused modules, not the full Backend suite.
- Next: continue Batch 1 lifecycle/approval integration review, then proceed to observation and target-resolution batches. No process-wide Execution Gate; preserve `backend/data/`.

---

## 2026-11-11 — Computer Use process-wide execution gate removed (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Product-owner decision recorded in ADR-078 Amendment F: remove the process-wide `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` gate for all Computer Use capabilities.
- Backend Chat Action execution, durable Operation Action execution and terminal verification are composed enabled by default; no one-shot inventory validation permit or replacement global gate is introduced.
- Existing per-request Computer Use enablement, proposal/approval lifecycle, policy validation, request identity, cancellation, timeout, adapter/TCC checks and evidence validation remain.
- The inventory permit proposal is withdrawn. Product Chat live inventory can now be validated through the normal Chat path after local source validation.
- Local Backend/Swift/Flutter validation has not yet been run for this change. Preserve `backend/data/`.

---

## 2026-11-11 — One-shot Product Chat inventory validation permit design proposed (NO RUNTIME CHANGE)

- Source audit confirms the target-free `observe_running_applications` Chat Action, ordinary proposal/approval lifecycle, public schema-v1 projection, and request-bound evidence validation are already present.
- The isolated local diagnostic is not Product Evidence and cannot establish Product Chat acceptance.
- A design proposal for a one-shot, in-memory, short-lived local Desktop permit is recorded at `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_VALIDATION_PERMIT_PROPOSAL.md`. It would allow only one already-approved inventory proposal through the existing execution use case, without changing the global gate or creating an alternate observer/result path.
- **Proposal status: NOT ACCEPTED.** No runtime code, endpoint, UI control, new gate, or bypass is authorized. Explicit security/architecture approval is required before implementation.
- Until approval, live Product Chat inventory remains blocked; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset/default-off, `RUN_PROCESS` disabled, and preserve `backend/data/`.

---

## 2026-11-11 — Gate-off Product Chat safety hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source audit confirmed that `observe_running_applications` already traverses the canonical Chat proposal/approval/execution path and is projected to public result schema v1 with request-bound TrustedCapabilityRegistry evidence.
- Found and fixed one lifecycle omission: the managed proposal-cancellation allowlist included `observe_ui_text` but not `observe_running_applications`. The global inventory action now delegates cancellation through the same request-scoped ComputerUseEngine/ProcessManager boundary.
- Added API regressions for cancellation support and for the default-off safety invariant: inventory may be proposed/approved, but execution returns `disabled / execution_disabled`, leaves the proposal unclaimed/approved, and does not invoke ActionExecutor.
- No new route, diagnostic evidence bridge, Operation catalogue expansion, environment override, TCC change, or Execution Gate change. `backend/data/` untouched.
- **Local validation pending.** This batch does not establish live Product Chat inventory or Product Evidence acceptance. A separate security-approved design is still required before any live product-path execution while the global gate remains default-off.

---

## 2026-11-10 — ADR-078 Amendment A diagnostic source implementation (LOCAL VALIDATION PENDING)

- Added the isolated Backend service and dedicated local-Desktop-authenticated route at `POST /api/v1/computer-use/diagnostics/running-applications`.
- Registered the router in `backend/main.py`; it accepts no request body or exactly `{}`, rejects caller-selected targets/timeout/PID/helper paths, and returns `Cache-Control: no-store`.
- Service invokes only `MacOSAccessibilityObserver.discover_running_applications(timeout_seconds=10)`, binds a Backend-generated request identity to ProcessManager, enforces one active diagnostic and a two-second cooldown, validates the bounded text result and creates a diagnostic-only SHA-256 checksum.
- Added a Desktop HTTP client and an explicit Settings screen. The result is held only in view memory and explicitly marked as not Product Computer Use evidence.
- Added focused Backend API/service tests and Flutter HTTP-client tests. **Not run locally in this implementation step.**
- Execution Gate, ComputerUsePolicy, Chat Action allowlist, Durable Operation Action catalogue, TCC permissions and `backend/data/` were not changed.
- Next: run focused Backend and Flutter tests on the developer Mac, then invoke the UI diagnostic and inspect actual helper TCC attribution. Product Chat E2E remains OPEN.

---

## 2026-11-10 — ADR-078 Amendment A accepted: restricted local inventory diagnostic (IMPLEMENTATION PENDING)

- Architecture review inspected the existing `MacOSAccessibilityObserver.discover_running_applications`, its `ProcessManager` bounded subprocess lifecycle, local Desktop bearer authentication, the Chat approvals router and process-level execution gate.
- Accepted a separate local-Desktop-authenticated diagnostic route: `POST /api/v1/computer-use/diagnostics/running-applications`. It is not a Computer Use Action and must call only the existing read-only observer.
- The diagnostic is constrained to an empty request, Backend-owned maximum 10-second timeout, Backend-generated diagnostic ID, one concurrent request, cooldown, bounded text-only response and diagnostic-only SHA-256 checksum.
- It must not call the execution use case/engine, approval or Operation stores, or TrustedCapabilityRegistry; it must not persist/log inventory, send it to Providers, or mutate policy, Action catalogues, TCC, or execution gate.
- Added the dedicated diagnostic API contract. No runtime/API/UI code has been implemented in this architecture-recording step; no tests were run and no PASS is claimed.
- Next: implement the separate diagnostics router/service, process context and local Desktop UI in a bounded source batch; add API/auth/isolation/privacy/lifecycle tests; then run local Backend and Flutter validation.
- Product Chat inventory acceptance and ADR-073 E2E remain OPEN. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset/default-off and preserve `backend/data/`.

---

## 2026-11-10 — ADR-078 local validation evidence recorded; live inventory acceptance remains next

- Backend validation on `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`: adapter **52/52 PASS**; full Backend suite **2,666 tests, 11 skipped, no failures**; `compileall -q .` and `git show --check` reported no errors.
- Swift helper/type-check batch: **3/3 PASS**.
- Desktop: Accessibility focused tests **9/9 PASS**; analyzer reports **17 info-level lints**. Debug Runner launched and displayed in-app permission status.
- In-app Runner status: Accessibility Granted; Screen Recording Granted; Automation confirmed by System Events response.
- Next acceptance task: validate the real target-free `observe_running_applications` path and its bounded, request-bound SHA-256 evidence under the existing safety boundary. The operation must remain read-only; no app activation, focus, input dispatch, screenshot or media fallback.
- Important constraint: the Backend process execution gate remains default-off. Do not enable it or claim live inventory/E2E acceptance while it is off. The next work is a safe validation design/review that does not require enabling the gate, then proceed only through an explicitly permitted route.
- Preserve `backend/data/`; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.
- **Safe-validation review result:** there is no supported independent product-path invocation in the current contract. The real Chat path uses the existing approval/execution lifecycle and remains behind the default-off process gate. Calling the Swift helper directly would run outside the Backend request identity, approval lifecycle and trusted evidence registry, so it is diagnostic only—not product acceptance.
- **Decision:** do not bypass or temporarily enable the gate. Live inventory acceptance is blocked pending an explicitly approved, narrowly scoped validation design/architecture decision that preserves the execution boundary. Unit tests and direct helper diagnostics cannot substitute for that evidence.

---

## 2026-11-10 — Backend global AX application inventory batch (HISTORICAL STATUS; SUPERSEDED BY LOCAL VALIDATION PASS)

- Implemented a separate target-free read-only action for explicit global running-application and visible-window-title inventory requests.
- Existing target-specific `OBSERVE_UI_TEXT` intent binding remains fail-closed. Legacy targeted model output is canonicalized only for a matching global User intent, and its model-selected application ID is discarded.
- Added bounded NSWorkspace/AXUIElement discovery, request-bound digest evidence, and regression tests. At the time of this entry, local validation had not yet been run; subsequent validation evidence is recorded in the entry above and in `docs/history/VALIDATION_LOG.md`.
- Superseded next step: local Backend validation was subsequently reported PASS. Remaining work is live inventory/evidence and ADR-073 E2E acceptance; keep Execution Gate default-off and preserve `backend/data/`.

---

## 2026-11-10 — B1B Backend lifecycle implementation validated; macOS acceptance is next

- Tested source commit: `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Developer-reported full Backend discovery from `backend/`: `python -m unittest discover -s tests -v` — **2,649 tests, 0 failures, 11 skipped, 12.605 seconds**.
- B1B authenticated Operation lifecycle API is implemented: local-Desktop-authenticated Action admission, Action execution and Operation finalization; scope remains `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`, with the process execution gate default-off.
- **Next acceptance boundary: Batch 2H / ADR-073 local Debug macOS acceptance.** Run the existing text-only TCC runbook from `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`: local static/automated validation, live Accessibility and Automation responsible-process checks, harmless explicitly approved application controls, text-only observation, and approval/rejection/cancellation/timeout/fail-closed checks.
- The Swift TCC preflight is diagnostic only; its Accessibility result does not establish trust for MyAgent Runner/Backend, and Automation must be tested through the explicit System Events probe. Do not infer TCC acceptance from helper output.
- **Do not enable** `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` for ordinary use or mark Computer Use accepted until all local acceptance evidence is reviewed. Preserve `backend/data/`; no Provider media disclosure or screenshot fallback.

**Status:** B1B Backend unit-test gate PASS. Batch 2H / ADR-073 live macOS TCC and E2E acceptance OPEN.

---

## 2026-11-10 — B1B authenticated Operation Action lifecycle API (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- The local-Desktop-authenticated admission, execution and terminal-finalization routes are implemented on `main`; scope remains the two application Actions only.
- Developer-reported focused validation: new Operation API suite **7/7 PASS** at `15cde220e7151eaacbdb51f9e2ef8fee6374fc50`. Related regression suites passed **99/99** on its immediate predecessor `f64467d28c27489d1c9567c7e805e63c624d434b` (Action admission, execution, terminal verification, Operation store, AgentContainer composition and approval API).
- On current HEAD, `compileall -q agent core tests` and root `git diff ... --check` completed without reported errors.
- Full Backend suite, formatter, packaged macOS/TCC and live OS acceptance remain unreported. Execution Gate stays default-off; preserve `backend/data/`.

---

## 2026-11-10 — B1B authenticated Operation Action lifecycle API (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added local-Desktop-authenticated routes for constituent Action admission, execution and Operation terminal verification:
  - `POST /api/v1/computer-use/operations/{operation_id}/actions`
  - `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/execute`
  - `POST /api/v1/computer-use/operations/{operation_id}/finalize`
- Admission accepts only the Action name and parameters plus the exact Operation/request/approval identity and idempotency key. The API constructs the fixed Backend-owned Computer Use Action envelope (30-second timeout; non-destructive flags false); the trusted descriptor builder and atomic RequestStateManager admission coordinator remain authoritative.
- Execution consumes only the durable admitted Action ID and exact identity tuple through the existing OperationActionExecutionUseCase. Finalization delegates to the independent OperationTerminalVerificationUseCase.
- The process execution gate is checked before Action admission/execution; a disabled gate creates no durable Action claim. Every route inherits the router's local Desktop bearer authentication. No Provider-facing route or caller-supplied descriptor/attestation was added.
- Scope remains exactly `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; no Action allowlist expansion, OS input dispatch, TCC change or `backend/data/` modification.
- Added `backend/tests/test_computer_use_operation_api.py` for fixed Action envelope construction, gate-off admission, exact identity handoff, finalization handoff and local-client authentication.
- **Validation:** new API tests and related regression suites have NOT YET been run locally. Status: SOURCE UPDATED — LOCAL VALIDATION PENDING. Preserve local `backend/data/`; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-10 — Operation Terminal Verification and Atomic Finalization (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- Base: main / 965187bd3834cecb51b5f85fc914beffd1ddc2ed. Implementation commit: `5b326d5b8f94b4f4608145ea04bd18787af94a23`. This follows the developer-reported B1B local results: OperationEvidenceStore 5/5 and integration selection 74/74 passed; the five earlier regressions were individually rerun and passed (included in the 74). Exact shell command strings were not supplied. Full suite, compileall, formatter and diff-check remain unreported.
- Added the internal OperationTerminalVerificationUseCase. It reopens and re-hashes every Action evidence record using the full durable binding, validates the approved parameter digest, target, postcondition and positive result, then atomically transitions executing→verifying to close later Action admission.
- Added independent read-only macOS Operation-state verification for the current bounded slice: exactly one approved application target and the canonical application_running/application_focused conditions.
- Operation evidence is capability/provenance/digest/freshness checked and persisted before terminal state. Positive verification atomically finalizes succeeded; a verified miss persists failed with its durable failure evidence; uncertainty or cancellation race persists unknown.
- Added RequestStateManager.run_if_operation_scope_active so the short verification claim and terminal record write serialize against request cancellation. The request lock is not held during OS evidence acquisition. Operation scope release occurs only after the durable terminal record.
- AgentContainer shares one evidence-store instance per approval-store path between Action execution and terminal verification. The new internal factory defaults disabled.
- Focused regression tests added for success, failure, unknown, gate-off, cancellation race, evidence binding, terminal immutability, scope-guard behavior, macOS verifier behavior and composition.
- No HTTP route, Provider surface, Action allowlist expansion, OS input dispatch, process-gate enablement or backend/data/ change.
- **Focused local validation:** terminal verification 9/9, Action admission 7/7 and AgentContainer composition 15/15 passed at `9bbe087f8e4e0502b2e6ec0d914f60cf901f6ac3`; compileall completed without reported errors. After pulling `f64467d28c27489d1c9567c7e805e63c624d434b`, Operation store passed 16/16 and `git diff ... --check` was clean. The intervening commit changes only the test fixture and docs. Full Backend, formatter and live macOS/TCC acceptance remain unreported.
- Next source-backed gap: add the bounded local-Desktop authenticated HTTP lifecycle for Action admission, Action execution and Operation finalization. The descriptor builder, admission coordinator, executor and terminal verifier already exist internally. Preserve default-off execution, exact request fences, local-client auth and the two-action allowlist; do not add Provider-facing access.

---

## 2026-11-09 — B1B failure-path corrections (SOURCE UPDATED; LOCAL RETEST PENDING)

- Corrected the Operation Action executor's evidence-reader invocation to honor the trusted reader's keyword-only `request_id` and `content_ref` contract. Previously the positional call raised `TypeError`, which was caught as an evidence-persistence failure and incorrectly downgraded verified success/failure outcomes to `unknown`.
- Corrected Request Fence persistence-failure handling in the admission coordinator: unwrap the nested durable ledger `entry` returned by the RequestStateManager claim callback before reading `action_id` and `action_digest`; transition that exact durable Action claim to `unknown`.
- Existing focused tests already exercise both contracts: the execution fixture exposes a keyword-only `read_evidence`, and the admission failure test asserts Operation and Action ledger statuses become `unknown`. Test expectations were not weakened or changed.
- Developer-reported pre-fix local validation: Evidence Store 5/5 passed; integration selection 69/74 passed with five failures; all five failures reproduced individually. Source review identified the two implementation defects above.
- **Post-fix local validation: PENDING.** No local test, compile, formatter, runtime, diff-check or macOS/OS action was run by the assistant. Do not claim a post-fix PASS until the developer runs the focused and integration suites.
- Execution Gate remains default-off. No HTTP route, capability expansion, OS dispatch or `backend/data/` change.

---

## 2026-11-09 — B1A review hardening: validate Operation ID before file lookup

- **Scope:** enforce the 32-character lowercase-hex Operation identifier invariant at the shared _read_operation boundary, so every lookup path (including approval decision) rejects malformed IDs before constructing a filesystem path.
- **Dependencies:** existing Operation record schema and ComputerUseApprovalStore path ownership; no storage format or API contract change.
- **Files:** backend/agent/computer_use/approval_store.py; backend/tests/test_computer_use_operation_store.py.
- **Acceptance:** malformed Operation IDs fail with ValueError before any Operation file lookup; valid IDs retain existing behavior; legacy per-Action records remain unchanged.
- **Regression test added:** test_decision_rejects_non_opaque_operation_id_before_lookup.
- **Validation:** tests NOT RUN by standing user instruction; no PASS claim. Exact local command remains python -m unittest tests.test_computer_use_operation_store -v from backend/.
- **Status:** SOURCE UPDATED — VALIDATION PENDING. B1A remains unaccepted until local validation is authorized and recorded.

---

## 2026-11-09 — Batch 1A source update

B1A source now contains the canonical Operation model, isolated durable Operation records in the existing approval-store namespace, identity/digest-bound approval, expiry and startup recovery-to-unknown. Focused tests were added but NOT RUN by instruction. Status: SOURCE UPDATED — VALIDATION PENDING. B1A commit: `8da64e15d4d3f645aa009292b4e6df9b84c44c83`. Next: B1B (API + request admission), after B1A validation is authorized. Execution gate and OS capabilities remain unchanged.

---

## 2026-11-09 — Batch 1 Operation Runtime specification

Source-grounded specification: [BATCH_1_OPERATION_RUNTIME_SPEC.md](../implementation/BATCH_1_OPERATION_RUNTIME_SPEC.md). Current source review confirms runtime approval/execution is per Action; Operation-level runtime remains NOT STARTED. Next bounded step: B1A (Operation domain + durable record), after verifying storage-root and startup/recovery behavior. No tests were run and no runtime code changed.

---

## 2026-11-09 — Computer Use implementation continuity pointer

The durable Computer Use batch register and next-step handoff are maintained in [IMPLEMENTATION_STATE.md](../implementation/IMPLEMENTATION_STATE.md). At the inspected baseline: Batch 1 contracts are accepted but runtime is not started; Batch 2 is in progress (2A source updated / local validation pending, 2B pending); Batches 3–7 are not started. Execution Gate remains default-off and Provider media disclosure remains prohibited. Reconcile this pointer with current source and validation evidence before implementation.

---

## 2026-11-07 — ADR-075 Batch 2H TCC preflight (HELPER BUILD/ACCESSIBILITY TRUST PASS; ACTUAL DEBUG APP ACCEPTANCE OPEN)

- Added a macOS Swift Accessibility trust preflight helper and a strict Python CLI wrapper. Default mode is read-only/no-prompt; the prompt option requires explicit `--request-accessibility`.
- Reports helper and parent process identity for TCC correlation; does not claim responsible-code identity or Automation permission. Apple Events remains `not_checked`.
- Added focused regression tests for platform gating, explicit prompt binding, strict schema/process identity, helper failure and timeout.
- Contract: `docs/backend/COMPUTER_USE_MACOS_TCC_PREFLIGHT.md`; live acceptance remains in `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.
- Source commits: `4271cdb1b9f90ea10d0beac11c6c0274eb73e513` (initial Swift helper), `9f0fb750dbb35922e1db66d66d91116a5f13549e` (AppKit and fixed process-path buffer), `8435846404180ca4d9cf12d673b2e741d78ad648` (Python wrapper), `4b3a4bb2ce88adc3764c2e0936baeba10b79bdaf` (tests), `a18f582b6efcc425435cd917d487ffa1d2dfcc38` (acceptance runbook), `93dbc7016b35528948f568e49fc19070da64676f` (contract), `16a5a5100a4c83783259bc34b180ba21fde656b1` (ADR status).
- Developer-reported local validation at checkout `0fcd9ef10f4a9608954e52cf54df79f8c272e030`: focused Python tests **9/9 PASS**, `compileall` PASS, diff-check PASS. Swift validation exposed two compile errors (`NSRunningApplication` import and unavailable `PROC_PIDPATHINFO_MAXSIZE` macro); both are fixed in `9f0fb750dbb35922e1db66d66d91116a5f13549e`. Retest `swiftc -typecheck` and direct helper execution is pending.
- **Status: Batch 2H PARTIAL / IN PROGRESS.** Live Debug TCC, real action/approval E2E, and ADR-073 acceptance remain open. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; preserve `backend/data/`.

---

## 2026-11-04 — Local Chat GGUF dispatch fix (SOURCE UPDATED; VALIDATION PENDING)

- Local Chat now dispatches managed GGUF models through the GGUF inference endpoint using the configured model path; Ollama models retain their existing path.
- GGUF Computer Use/disclosure remains explicitly unsupported and fail-closed. Local test/build and live model validation are pending.

## 2026-11-04 — Task admission diagnostics / macOS execution audit (SOURCE UPDATED; ACCEPTANCE PENDING)

- Added stable Task API `error_code` fields and Desktop diagnostic logging so the next rejection identifies its validation branch without exposing prompt text.
- Local Ollama Chat Computer Use uses the native inference endpoint, not the Task queue. The Task queue logs should be traced separately from Local Ollama proposal admission.
- Local Ollama request registration is present in `backend/api/native_inference.py`; stale lifecycle documentation is corrected in the next documentation sync.
- OS execution remains disabled in `backend/api/computer_use_approvals.py` (`enabled=False`). The Accessibility helper currently checks trust but does not prompt; Debug/Release entitlements differ for Apple Events. macOS packaged/TCC and real Ollama action acceptance remain required.
- Local validation of these latest commits is pending. Keep `enabled=False` and `execution_enabled=False`.

## 2026-11-04 — ADR-073 Flutter regression revalidation (LOCAL SUITES PASS; OS ACCEPTANCE OPEN)

- Latest developer-reported local results after pull to `4fd25fcf17e7733dec93362e270e71b942d8d6e7`: focused conversation timeline widget tests **9/9 PASS**; full Flutter suite **455/455 PASS**.
- Backend full suite **2,355 OK, 11 skipped**; `compileall agent api tests` and `git diff --check` clean.
- The earlier oversized legacy-image widget test failure and its stream-channel shutdown output are superseded by the successful text-only focused/full reruns.
- Runtime `TASK SEND/QUEUE/REJECTED: invalid_request` messages appeared in the terminal; their origin is not yet established and they remain a diagnostic follow-up, not a test result.
- Remaining acceptance: packaged macOS build, Accessibility and Automation TCC permission verification, live Local Ollama end-to-end request/proposal/approval/release/action/result verification, and safety review. Keep `enabled=False` and `execution_enabled=False`; Batch 6 is not accepted yet.

## 2026-11-04 — ADR-073 Flutter text-only regression follow-up (REVALIDATION PENDING)

- Latest developer-reported Backend validation: **2,355 tests OK; 11 skipped**; compileall and `git diff --check` clean.
- Flutter suite failed only at the obsolete >12 MiB image observation widget test, followed by a test-platform stream shutdown error. The test has been replaced with a bounded text-only regression; the UI also suppresses legacy encoded image fields.
- Commits: `73b615caa8fce80e71cce3ca95b05bbeacba8949`, `33bfbf075ebb5791549003f9f47459d712019edd`.
- Rerun focused and full Flutter tests. This does not enable OS execution; keep both execution gates disabled pending packaged macOS/TCC and Local Ollama E2E acceptance.

---

## 2026-11-04 — ADR-073 text-only Computer Use UI/cancellation alignment (LOCAL VALIDATION PENDING)

- Chat proposal cards no longer contain the legacy image/Base64 observation renderer; results are presented as text only.
- The cancellation API now advertises managed `OBSERVE_UI_TEXT` cancellation and rejects legacy `READ_SCREEN`; regression source was updated accordingly.
- Source commits: `54cc1b0225ba2fe1f3f5ffea04d6da6a68dbdff8`, `69789bdca7fd8c6a4125fd754c013bf58d645353`, `9ae9bcc4c8965fd1c0a20be5f61afba635d50145`, `12f956c342681feca1defab5a0d733a314e2a0dd`.
- Focused Backend and Flutter validation must be rerun against this source. This is text-only contract hardening, not OS execution enablement. Keep both feature gates disabled.

---

## 2026-11-04 — ADR-073 Backend full-suite triage (TEST FIXES COMMITTED; RERUN PENDING)

- Developer-reported full Backend suite: **2,354 run; 1 failure, 3 errors, 11 skipped**.
- Triage identified stale image-era test assumptions: image-bearing result fixture, `READ_SCREEN` capability expectation, and imports of Batch 5-retired screenshot modules.
- Test-only alignment committed on `main`; no runtime code changed. Full suite rerun plus compileall/diff-check are required before Backend validation can be marked PASS.
- Keep `enabled=False` and `execution_enabled=False`; Batch 6 remains partial/not accepted.

---

## 2026-11-04 — ADR-073 Backend full-suite triage (TEST FIXES COMMITTED; RERUN PENDING)

- Developer-reported full Backend suite: **2,354 run; 1 failure, 3 errors, 11 skipped**.
- Triage identified stale image-era test assumptions: image-bearing result fixture, `READ_SCREEN` capability expectation, and imports of Batch 5-retired screenshot modules.
- Test-only alignment committed on `main`; no runtime code changed. Full suite rerun plus compileall/diff-check are required before Backend validation can be marked PASS.
- Keep `enabled=False` and `execution_enabled=False`; Batch 6 remains partial/not accepted.

---

## 2026-11-04 — ADR-073 Batch 6 full Flutter regression evidence

- Developer-reported local `flutter test`: **456/456 PASS**.
- Developer-reported `flutter analyze`: 16 info-level lints, 0 warnings, 0 errors.
- Dart format check-only command reports that `lib/main.dart` requires formatting; it did not modify the file. Formatting remains open.
- Next validation gates: full Backend suite and compile/diff checks; then packaged macOS/TCC and live Local Ollama text-file approval/release E2E. Keep `enabled=False` and `execution_enabled=False`; Batch 6 is not accepted yet.

---

## 2026-11-04 — ADR-073 Batch 6 text ingress size-bound correction (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Unified the Desktop picker, Flutter upload client, authenticated Backend ingress and Local Ollama disclosure-release preflight on a single **64 KiB** maximum.
- Oversized disclosures are rejected before the durable one-time release claim, so invalid payloads cannot consume an approval before failing inference.
- Added Backend boundary tests for 64 KiB acceptance / 64 KiB + 1 rejection and for pre-release rejection. Local Backend/Flutter validation remains pending; feature gates stay disabled.

---


**Current scope:** connect the existing bounded text-file ingress and durable disclosure review to the main Chat Composer without restoring image/media transfer.

- Composer picker: TXT, Markdown, JSON and CSV; Local Ollama Computer Use only; Desktop selection limit 64 KiB, strict UTF-8 and NUL rejection.
- Upload: authenticated request-bound text ingress after exact local session registration.
- Review: blocking explicit approve/reject dialog with filename, selected destination, MIME, byte count and SHA-256; reject/dismiss aborts the inference turn.
- Delivery: only approved disclosure ID+digest accompanies the exact Local Ollama request. Backend one-time release rechecks request/conversation/provider/model identity and adds UTF-8 content as untrusted text.
- Tests added: Backend approved-disclosure release and malformed identity; Flutter NativeInferenceService disclosure request binding and malformed input; existing ingress service tests cover upload and review API.
- **Local validation NOT RUN:** Backend focused test/compileall/diff-check, Dart format, focused Flutter tests, analyzer, full suites, packaged macOS build, TCC and Local Ollama E2E.
- Keep Computer Use `enabled=False` and `execution_enabled=False`. Do not mark Batch 6 accepted until local evidence is recorded.

---

> **Scope correction:** The older CU-BD-04 image-delivery material below is historical and superseded by ADR-073. Do not implement or validate PNG/JPEG/screenshot ingress for Computer Use. The active scope is the text-only Batch 6 flow described above.

## 2026-11-03 — CU-BD-04 approved image delivery to selected Local Ollama model (LOCAL VALIDATION PENDING)

## CU-BD-04 — Desktop ingress integration (2026-11-03)

**Status: SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING.** Local Ollama Chat now has a request-bound application/window selection, capture, disclosure review and explicit approval flow. Only approved opaque disclosure references are forwarded to Ollama. GGUF, WebView/remote Provider and file-picker ingress remain unsupported. Feature gates remain disabled. Next gate: user-machine Flutter tests/analyze/format, focused Backend tests, macOS TCC permission validation and real Ollama image-inference verification.

- Added a Local Desktop-authenticated Computer Use session-admission route. It registers the exact request, conversation, prompt, Provider ID and model ID before capture; the subsequent Local Ollama request must match that same created request identity.
- Local Ollama generation now accepts up to four disclosure references (opaque disclosure ID + immutable digest). Before generation, Backend verifies every record is approved and matches the exact request/conversation/Provider/model; only PNG/JPEG disclosures are accepted, with a 10 MiB per-image and 20 MiB aggregate bound.
- The trusted disclosure service claims each approved record once, revalidates the stored payload envelope and integrity, and supplies bytes only to the selected Local Ollama adapter. Ollama receives base64 image content through its native images field; ordinary text-only calls retain the original request shape. No payload bytes are returned to Desktop or the API response.
- GGUF and remote/WebView Providers do not yet accept these attachments; unsupported request fields remain rejected. This is not a general multimodal Provider abstraction.
- Added regression source for model-bound registration, exact approved release, wrong/pending disclosure rejection, Ollama image encoding and size limits, and pre-capture session admission. No tests, compile checks, live Ollama calls or macOS TCC checks were run for this batch.
- Source commits: ad6679cfffcd66d2fc8f0047556f4687a0076742, f8199d27aeed53d102f2c0c01faba37e291b99da, 7dbd824751b14d7b4c45bcfd416a7fdd04d8f9bc, 51591a11356fdeb908b60b7724221c04eea4882b, 7e1eba7454a8af4d5c5a823e1b9acb9306a8268a, fb9d4cf1e2de2c32e67a72e6ca99f47f4765a539, e606f358e7ddfc1707227c164c86b807b1eee21f, fc54eb6c002b5db5fd351a334e3b49158664de5d, b0d57395033b1089776fcd53ca612aa0cb36da40.

---

## 2026-11-03 — CU-BD-04 selected-window capture source (LOCAL VALIDATION PENDING)

- Replaced synthetic macOS window IDs with current CoreGraphics window numbers obtained from a bounded Swift/CoreGraphics enumeration filtered by the selected application process ID. Window titles remain display metadata; capture authority is the numeric window ID.
- Added MacOSScreenObserver.capture_window_png_base64(), which invokes screencapture with the numeric -l window ID, argument-vector execution, bounded timeout/size, PNG signature validation and temporary-file cleanup. The existing full-display observation API remains available and unchanged in intent.
- Added ComputerUseCaptureService to re-discover the selected window immediately before capture, reject stale/foreign window IDs, capture only that window, validate PNG bytes and stage them in the request-scoped payload store as COMPUTER_TO_AGENT for the exact canonical Provider/model destination.
- Added authenticated Local Desktop discovery/capture routes: GET /api/v1/computer-use/capture/applications, GET /capture/windows and POST /capture/window. The capture route returns only opaque payload metadata and explicitly indicates that disclosure approval is required; it never returns image bytes. Request cancellation is rechecked after capture and newly staged bytes are removed if the request became terminal.
- Capture retries are idempotent per request/idempotency key within the process lifetime; key reuse with a different source or destination is rejected. Payload references remain bounded by the payload-store TTL.
- Added focused regression source for current-window binding, stale window rejection, PNG validation, capture idempotency, API metadata-only response, CoreGraphics window IDs and observer argument safety. No tests, compile checks or live macOS TCC checks were run for this batch.
- Scope still open: user-selected file import, Flutter/Desktop capture UI, remote Provider authoritative model registration and selected-Provider attachment delivery. The internal one-time disclosure release service is not yet connected to Provider request construction. Feature gates remain disabled.
- Source commits: 4cae3415fc09d73c6984c00b6305ce2332885087, 50421a52110727318983bc9c0caa556eb836c800, 952a10c8fa109f2e9a21a46f17eaf4db95311c7c, 46b561a5323d05dfcf0070a528b03df9386d0dc9, e1c858d67d5747b865f5e2734d97bda384b3e2c9, 3817c1cde61c1d78d30061c47552c18a640cfa72, f535ece93c43facd5cf8f4ee661df92e07d4e560.

---

## 2026-11-03 — CU-BD-04 durable disclosure review and one-time release source (LOCAL VALIDATION PENDING)

- Added a dedicated ComputerUseDisclosureStore, separate from Action approval records. Disclosure records bind request, conversation, exact Provider/model, opaque payload reference, source label, MIME type, byte length, SHA-256, sensitivity and expiry into an immutable digest.
- Added authenticated Local Desktop API routes to create a disclosure review record from an already-staged trusted payload and to approve/reject it. The API checks request/conversation ownership, active Computer Use request state, persisted Provider/model identity, ingress direction and exact canonical payload destination. It returns metadata only, never payload bytes.
- Added ComputerUseDisclosureService.release(): it durably claims an approved disclosure before reading payload bytes, revalidates envelope metadata and uses read_for_provider() for exact request/Provider/model and integrity enforcement. Claiming is at-most-once; interrupted releases recover as unknown and are never replayed.
- AgentContainer now owns the disclosure store/service, cancels pending/approved disclosures on request termination, and recovers interrupted releases at Backend startup. The service is rebound to the current payload store after lifecycle restart.
- Added store, service, API and AgentContainer regression source. No tests, compile checks or live macOS capture checks were run for this batch.
- Scope boundary: this batch implements the durable approval/release boundary only. Trusted app/window/file capture and attachment delivery into the selected Provider request are still outstanding; remote Provider model identity is not yet registered. No endpoint exposes released bytes to Desktop, and all Computer Use feature gates remain disabled.
- Source commits: c40b03a461f5893be5f81ed84311e8053715aad6, 0ab4965761ccf60732e23211ce7d415b664786de, 96fea0651eb96f8ed4cc40e995313fd62ad6de64.

---

## 2026-11-03 — CU-BD-04 local Provider/model identity binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Local Ollama and GGUF request registration persists the exact selected model ID with the selected Provider. A retry with a different model is not considered the same request.
- Proposal intake compares its Provider/model fields to the registered request identity and rejects any mismatch before writing a proposal.
- This is a Local request-identity security slice, not the complete CU-BD-04 capture/disclosure/delivery workflow. Remote Provider model identity remains unbound in RequestState and must be integrated before remote ingress can be enabled.
- Commit: 875a9c12cb4d0979bbcabc69afc81e52c284b484.
- LOCAL VALIDATION PENDING: see docs/history/VALIDATION_LOG.md. Keep all Computer Use feature gates disabled.

---

## 2026-11-03 — CU-BD-04 first security sub-slice (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added exact Provider/model-bound ingress payload reads in the trusted payload store and regression tests for request/provider/model mismatch and direction isolation.
- Commit: `e733d5a65d2450b0fdfb044f917b6454df59abfc`.
- This does not complete CU-BD-04. Explicit source capture, disclosure approval/release and Provider attachment delivery remain to be implemented. Feature gates stay disabled.
- Required local validation: see `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-02 — CU-04C live macOS Debug, managed process lifecycle and Workspace regression (USER-REPORTED LOCAL PASS; FULL ACCEPTANCE OPEN)

- Developer-reported local macOS Debug checks verified Calculator launch, focus and close state through the injected ProcessManager-backed adapter; READ_SCREEN returned a valid PNG (1,756,931 bytes).
- Terminal-context `screencapture` and System Events probes returned code 0. This does not establish TCC permissions for the Flutter app identity or packaged Release, and permission-denied behavior has not been forced.
- Developer-reported ProcessManager cancellation/timeout probes passed with zero active child processes after completion; the related regression batch passed 39/39.
- Workspace regression: **53 tests + 2 subtests PASS** across nine focused modules (pytest; 0.29s).
- Remaining gates: independently validate Flutter/packaged-app TCC, permission-denied fail-closed behavior, actual click/type/key effects, and final security review. Do not infer activation readiness from Debug Terminal success.
- API execution remains disabled (`enabled=False`); `execution_enabled=False` remains unchanged. No OS Action execution is accepted or enabled.

---

## 2026-11-02 — CU-04C focused Backend validation checkpoint

- User-reported local validation: 73/73 focused Backend tests PASS across verification, ProcessManager, macOS adapter, execution use case and approval API suites.
- User-reported `python -m compileall agent api tests`: PASS.
- Remaining acceptance gates: opt-in live macOS Debug smoke/TCC checks, controlled real cancellation and timeout/permission behavior, and Workspace non-regression.
- Execute API remains disabled (`enabled=False`); `execution_enabled=False` remains unchanged. No Release work is in scope.

---

## 2026-11-01 — Batch C composition and policy alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- AgentContainer now injects the existing ProcessManager and WorkspaceManager into MacOSComputerAdapter, so its optional RUN_PROCESS implementation is backed by the Workspace-rooted TerminalProcessBoundary rather than an unconfigured adapter.
- The Chat Computer Use policy allowlist now contains only the six currently permitted non-destructive actions. CLOSE_APPLICATION remains destructive and RUN_PROCESS remains policy-disabled; adapter implementation/capability alone does not grant authority.
- Added focused composition/policy tests covering dependency identity and fail-closed policy decisions. Tests and compileall have NOT been run locally. API execution remains `enabled=False`.

## 2026-11-01 — Batch B implementation update (LOCAL VALIDATION PENDING)

- Implemented Local Ollama/GGUF request identity registration into RequestStateManager, guarded by exact ConversationStore ownership and idempotent request identity checks.
- Serialized RequestStateManager request creation with Computer Use admission and rejected duplicate request IDs; allowed cancellation while a Local request is still in its initial created state.
- Aligned the Backend Execute response with Flutter's required `execution_enabled=false` field.
- Added Backend regression tests for Local identity persistence/idempotency/collision/cancellation, conversation binding and Execute DTO parity.
- Validation is pending: tests and compile checks have not been run locally. Keep the API execution feature gate disabled.

## 2026-11-01 — Computer Use current repository status

- Full inventory and gap analysis: `docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md`.
- Workspace/IDE Phase 11/17 capabilities are implemented; do not rebuild discovery, observation, guarded input, process-boundary or workflow primitives.
- Chat proposal/approval, one-time claim/recovery, typed single-Action use case, AgentContainer composition and authenticated Execute/Status routes exist in Source.
- Execute/Status API composition keeps the use case `enabled=False`; OS Action execution remains disabled. API presence is not activation.
- Batch B source now addresses Local Chat RequestState identity lifecycle and Execute DTO parity; local validation is pending. Remaining blockers: capability/dependency policy parity, Provider/WebView proposal extraction, execution UI, adapter-level cancellation and post-action verification.
- The 2026-11-01 audit was static; no local tests were run for it. Historical validation evidence remains attributed to its original reports.
- Older dated entries retained below are historical snapshots as of their own dates; they are not the current Computer Use status where they conflict with this 2026-11-01 update.
- Canonical runtime contract: `docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md`; implementation checklist: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.

- Added typed single-Action execution DTOs, bounded coordinator and disabled-by-default approval-consuming use case.
- Added direct Backend tests for canonical ActionExecutor dispatch, replay protection, digest/identity checks, request opt-in/cancellation and timeout-to-unknown handling.
- The typed use case is composed through AgentContainer and authenticated Execute/Status routes exist; API composition passes enabled=False, so OS Action execution remains disabled. Local Chat request identity and end-to-end Desktop execution lifecycle remain incomplete.
- The RequestStateManager cancellation/admission race remains an enablement blocker. Local tests have not been run.
- Canonical contract: `docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md`; roadmap: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`; validation: `docs/history/VALIDATION_LOG.md`.

## 2026-10-31 — CU-04B authentication validated; CU-04C execution runtime design started

- CU-04B source is implemented and local Debug validation is **USER-REPORTED PASS**: Backend focused suites 54/54 + 14/14, Flutter auth test 2/2, Python compileall, macOS Debug build, unauthenticated auth-check 401 and Flutter-authenticated readiness 200. `flutter analyze` still reports 35 issues; packaged Release credential flow is not validated. Full evidence: `docs/history/VALIDATION_LOG.md`.
- Debug Backend launch must retain both `MYAGENT_APP_BUNDLE_PATH` (Debug app bundle discovery) and `MYAGENT_LOCAL_CLIENT_TOKEN` (256-bit local caller credential). They serve different purposes.
- At the 2026-10-31 snapshot, CU-04C was treated as **DESIGN ONLY** and no connected execution use case or Execute endpoint was present. This historical snapshot is superseded by the 2026-11-01 source status above: AgentContainer composition and authenticated Execute/Status routes now exist, while API execution remains disabled.
- Canonical CU-04C design: `docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md`; roadmap: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.
- Hard constraints: one approved proposal authorizes exactly one Action; reconstruct execution input server-side; claim before side effects; route through ActionExecutor → ComputerUseEngine → trusted adapter; never replay an unknown outcome; do not reuse multi-step workflow orchestration; preserve single-process store constraint until storage is made cross-process safe.

## 2026-10-31 — CU-03 cancellation-bound unconsumed approval invalidation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- The durable approval store now transitions matching, unexpired `pending_approval` and unconsumed `approved` records to `cancelled`; rejected/expired records and other requests are left unchanged. Repeated cancellation is idempotent.
- The task-cancel endpoint invokes invalidation, terminal status polling and startup reconciliation retry it for persisted cancelled requests, and the approval decision endpoint independently refuses late approval for a cancelled owning request. Proposal admission also rejects a late submission when its Task-backed request is already cancelled. This implementation currently covers Task API-backed Chat; Local Ollama/GGUF generation cancellation remains a separate open integration.
- Added store and API regression tests for request scoping, immutable prior decisions, idempotency and late-approval rejection. No tests or compile checks have been run in this source-editing environment; local validation is pending. OS Action execution remains disabled.

## 2026-10-31 — CU-02 Local model envelope verification and GGUF identity audit

- Confirmed the GGUF adapter returns `model_id = model.name` and the absolute `model_path`; the API envelope uses `Path(model_path).name`.
- Confirmed Flutter validates GGUF `computer_use.model_id` against the selected path basename (`split(Platform.pathSeparator).last`). These values match for the supported local path representation; no production mismatch was present, so no runtime behavior change was required.
- Added Backend API regression coverage for Ollama and GGUF version-1 envelopes, provider/conversation/request correlation, strict boolean validation, required/bounded identities, disabled-mode metadata rejection, GGUF basename identity, and fail-closed runtime verification.
- Computer Use output remains explicitly untrusted: `proposal_available=false` and `execution_enabled=false`. No semantic proposal parsing, approval, Action execution, or OS interaction is enabled by CU-02.
- Validation evidence supplied by the developer on 2026-10-31: Flutter focused NativeInferenceService tests 23/23 PASS; full Flutter suite 430/430 PASS; Backend native inference suite 27/27 PASS; request identity/persistence suite 12/12 PASS. `flutter analyze` reported 34 info/warning issues and no errors in the supplied output.
- These test results predate the newly added Backend CU-02 regression cases and therefore do not validate those additions. Re-run the focused Backend module after this commit. GGUF/Ollama model-backed E2E and verified bundled-runtime generation remain NOT RUN; GGUF still fails closed unless bundled runtime verification succeeds.
- Source baseline: `94d884835f04f41169699d4fd0e0bed799de9f3b`. New test source and documentation are committed separately; no test execution is claimed for the new revision.

## 2026-10-31 — CU-01 Flutter validation update

- Focused agent_home_provider_selector_test.dart: PASS (8 tests; developer-reported).
- Full Flutter test suite: PASS (430 tests; developer-reported).
- flutter analyze: 34 warning/info issues; no errors in supplied output.
- This supersedes the earlier pending status for the Flutter test compile repair. The complete Computer Use approval/runtime/device lifecycle remains a later scope and is not claimed complete by these tests.

## 2026-10-31 — CU-01 test-fixture compile repair (SOURCE FIXED; LOCAL VALIDATION PENDING)

- Fixed the four `AgentHome` constructor calls in `desktop/test/screens/agent_home_provider_selector_test.dart` by passing `computerUseEnabled: false` and a no-op `onComputerUseChanged` callback.
- This is a test-fixture compatibility change only. It does not change production Composer behavior or the existing Workspace Computer Use implementation.
- Source commit: `2857d4fa0ac0aa16de4a72313adb55b2a8dff581`.
- Next validation gate: run the focused widget test, analyzer, and full Flutter suite locally; then run the existing Workspace Computer Use regression checks. Do not claim CU-01 accepted until those gates pass.

## 2026-10-31 — Computer Use in Chat (CU-00 baseline recorded; implementation NOT STARTED)

**Product decisions:** Local execution; Selected provider/model only; Every Action requires its own explicit approval.

**Normative contract:** `docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md`  
**Architecture decision:** ADR-069 in `docs/03_ARCHITECTURE_DECISIONS.md`.

**Current status:** CU-00 documentation baseline recorded. Repository source inventory is partial; no Computer Use runtime/chat implementation was changed and no local tests were run for this workstream.

**Next work:**
1. Complete CU-00 source/test inventory for Composer state, Chat send paths, Task API, Provider adapters, Local inference, RequestWorker, Action pipeline, approval/storage, Computer Use composition and OS adapters.
2. Begin CU-01 only after mapping the actual extension points: connect the toggle to a default-false Chat request flag and enforce the single selected provider while preserving ordinary Chat behavior.
3. Then implement CU-02 Local Model adapter, CU-03 per-action approval lifecycle, CU-04 local runtime/observe/verify, and CU-05 security/reliability/E2E as separate gated batches.

**Validation:** NOT RUN. Do not mark any batch accepted without local command output and evidence in `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-29 — Discovery catalog pagination (SOURCE UPDATED; VALIDATION PENDING)

- Current focus: verify first-load discovery results, provider switching, arbitrary-name search, and 8-model backend pagination for Hugging Face and Ollama.
- Source changes are on main; implementation is not accepted until local API/unit tests and Flutter checks pass.

---

## 2026-10-29 — Local AI backdrop and back navigation (SOURCE UPDATED; VALIDATION PENDING)

- Local AI Setup now uses the shared main-app backdrop component instead of its independent teal gradient.
- Added a visible “Back to MyAgent” button to the top of the Local AI content area.
- Validation remains pending; check contrast and navigation behavior in the running macOS Debug app.

---

## 2026-10-29 — Reference UI refinement (SOURCE UPDATED; VALIDATION PENDING)

- Continued the five-destination Local AI navigation pass using the supplied discovery, storage, downloaded-model, and system/engine references.
- Wide layouts now group status/specification fields in two columns; Model Storage emphasizes its location edit action and keeps setup/import controls compact; engine cards are shorter with pale logo surfaces; the background gradient was retuned to the reference palette.
- Added a local procedural cyberpunk thumbnail as the fallback when catalog data has no usable image URL. It is not the exact artwork shown in the reference.
- No local visual QA or runtime tests were run after this update. The contract remains PARTIAL / NOT ACCEPTED until user verifies a fresh Debug screenshot and remaining functionality.

---

## 2026-10-29 — Hardware & Model Tuning rail destination (SOURCE UPDATED; VALIDATION PENDING)

- Reassigned the fifth navigation dot from the local prompt page to **Hardware & Model Tuning**, as clarified by the user. The local prompt remains available within Downloaded Models.
- Added controls for automatic/CPU/GPU-layer targeting, approximate CPU thread budget, context window, and Fast/Balanced/Complex Reasoning generation profiles. The screen clearly labels CPU share as approximate thread allocation, not a hard OS resource quota; GPU offload is marked unconfirmed unless backend Metal capability is reported.
- Extended the GGUF generation API to validate and pass `--threads`, `--n-gpu-layers`, and `--ctx-size` into the existing bundled llama.cpp CLI. Added backend tests for these arguments and invalid ranges, plus a desktop service request test.
- Accelerator/driver installation remains disabled by design; settings currently apply to GGUF requests and are not a global Ollama configuration. The controls are session state (not persisted across app restart). No local tests/build or visual comparison has yet been run after these changes. Status remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Discovery card actions connected (SOURCE UPDATED; VALIDATION PENDING)

- Ollama Discovery cards now start the existing consent-confirmed local Ollama pull flow for the selected model ID. Hugging Face model details can select a GGUF artifact and reveal the pinned-metadata/digest review and consent workflow in the Discovery view.
- The UI still needs target-device rendering review; the exact cyberpunk model artwork is not yet tracked as an app asset. No Flutter tests, formatter, analyzer or macOS build have been run by the assistant.

---

## 2026-10-29 — Local AI Setup reference-driven navigation/layout pass (SOURCE UPDATED; VISUAL VALIDATION PENDING)

- Reworked the screen from one long stacked page into five navigable views, matching the four supplied reference views plus the existing local prompt view: System & Inference Engines, Model Storage, Discovery Models, Downloaded Models, and Try a local model. The navigation rail uses the reference's five circular selection markers.
- Moved the Hugging Face/Ollama provider selector into the Discovery heading row, retained provider-specific search and reset behavior, and made Discovery search populate when the screen refreshes.
- Removed duplicate inner headings so each view has a single primary heading. Model grids retain responsive 1–4 column behavior and a maximum of 20 cards per page. Bundled engine inventory now renders as a responsive card grid with separate integrity/readiness labels.
- Reference artwork is not yet tracked as an app asset; model cards still use supplied HTTPS metadata thumbnails or a generic fallback. No screenshot comparison, Dart formatter, Flutter tests/analyzer, or macOS build was run in this environment.
- Next: add the approved reference artwork as a tracked asset, visually compare all four screens on macOS at the reference viewport, refine device-specification two-column layout and card-level discovery download interaction, then run required local validation. Status remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Local AI Setup visual redesign pass (VALIDATION PENDING)

- [x] Apply teal/green gradient and light mint model-card visual treatment based on supplied references.
- [x] Increase model card image area and roundness; use HTTPS metadata thumbnails when available and a generic fallback otherwise.
- [x] Improve contrast for system and storage status values; align bundled engine card surfaces with the teal palette.
- [ ] Add the exact approved model artwork as a tracked asset and match the reference's left navigation treatment where appropriate to the existing app shell.
- [ ] Run Dart formatting, Flutter service tests, Flutter analyze, and macOS Debug build locally.
- [ ] Capture the actual screen and compare it against all four reference images at matching viewport sizes.
- Status: visual redesign source updated on `main`; not visually verified; contract remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Local AI setup contract continuation: model cards and storage editing (VALIDATION PENDING)

- [x] Add responsive model-card grids for managed GGUF, installed Ollama, discovery results and advisory recommendations.
- [x] Enforce at most 20 cards per page; add previous/next pagination and reset the discovery page on provider/search changes.
- [x] Keep compatibility unknown/neutral when metadata does not explicitly establish compatible or incompatible.
- [x] Add backend-validated storage location editing without moving existing files; add service-level regression tests for the request contract and relative-path rejection.
- [ ] Run `cd desktop && dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`.
- [ ] Run `cd desktop && flutter test test/native_inference_service_test.dart`.
- [ ] Run `cd desktop && flutter analyze`; review all findings.
- [ ] Run `git diff --check` and a Debug macOS build on the developer checkout.
- [ ] Complete card-level explicit download actions and metadata-backed OS/architecture/RAM/storage/backend compatibility; verify storage path/import behaviors and lifecycle cancellation/progress.
- Source was updated directly on `main`; local execution has not been performed by the assistant. Contract remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — GGUF CLI non-interactive launch correction (SOURCE UPDATED; VALIDATION PENDING)

- [x] Reproduce the reported hang from process evidence: the bundled CLI was blocked in interactive input handling after the HTTP request exceeded 300 seconds.
- [x] Update GGUFInferenceService to pass --no-conversation and stdin=asyncio.subprocess.DEVNULL; add regression assertions for both.
- [ ] Run focused unit tests, compile checks and git diff --check on the developer's local checkout.
- [ ] Retry generation through the bundled runtime from the Debug app and record a non-empty real-model response plus the resulting native-inference status.
- Source commit: 737a3da28a31d2ee00cdc29d7aa89b3bbe555662; test commit: a01a23d15aa6576b5a0527ea66ba597fe7c31d70.
- Phase 25.7 remains OPEN / NOT ACCEPTED. No release build or launch/release testing is included.

---
## 2026-10-27 — llama.cpp macOS Apple Silicon release path (RUNBOOK ADDED; EXECUTION BLOCKED)

- [x] Add target-specific runbook at docs/protocols/LLAMA_CPP_MACOS_ARM64_RELEASE_RUNBOOK.md covering immutable upstream source selection, Apple Silicon/Metal build, binary and license review, package measurements, Manifest v2, Ed25519 signing, trust-config provisioning, replay state, and clean-machine acceptance.
- [x] Audit existing adapter contract: runtime ID must be `llama.cpp-cli`, entrypoint kind `native_executable`, and invocation uses `--model`, `--prompt`, `--n-predict`, `--no-display-prompt`, `--simple-io`; official upstream CLI docs list these flags. This establishes documented CLI-shape compatibility only, not real-binary E2E acceptance.
- [ ] Run a real packaged CLI smoke test for version, local GGUF loading, stdout output, timeout/exit handling, and inference through `GGUFInferenceService` on clean macOS arm64.
- [x] Implement source-level explicit Metal target detection: macOS `system_profiler` must report `Metal Support`; only `darwin/arm64` plus positive evidence selects `metal/macos-arm64`. Unknown/negative results remain `cpu/generic`. Focused regression tests added; local execution pending.
- [ ] Obtain a reviewed immutable upstream commit, approved production signing-key custody, approved HTTPS manifest/artifact hosts, and a final smoke-tested arm64 archive.
- [ ] Execute the runbook locally, record actual validation evidence, provision trust config/replay state through the reviewed app-release path, and complete packaged macOS inference E2E.
- The runbook is documentation only. No build, signing, publication, trust-config replacement, or local test execution was performed by this change. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

---

## 2026-10-26 — Runtime release signing preparation scaffold (VALIDATION PENDING)

- [x] Add a release tool to validate v2 manifest metadata and local archive sizes/SHA-256, sign exact payload bytes with Ed25519, and render the public release trust config without exporting the private seed.
- [x] Add focused test sources and document release key custody, host allowlisting, immutable source/provenance requirements, replay-state provisioning, publication and clean-machine validation.
- [ ] Run the focused backend signing/manifest/catalog tests, compile checks and `git diff --check`.
- [ ] Select and review immutable upstream runtime source/builds, licenses, entrypoints, dependency closures and target-specific artifacts.
- [ ] Provision the production signing key through an approved secret manager; confirm the manifest/artifact HTTPS host and stable trust-domain identity.
- [ ] Publish signed manifest and verified packages, provision replay state through a reviewed release flow, replace the bundled empty config in the signed app release, and validate macOS + Windows packaged installs.

This is preparation tooling only. No production trust material or real runtime packages have been created or published. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime install operation preflight (SOURCE UPDATED; VALIDATION PENDING)

- [x] Before creating a durable install operation, parse the release-owned runtime acquisition configuration, validate managed runtime storage, and require the existing replay checkpoint for the configured trust domain.
- [x] Add a regression test for the checked-in empty `{}` config; it must fail with 503 / `RUNTIME_INSTALL_CONFIGURATION_INVALID` without queueing work.
- [ ] Run the focused API tests, compile checks, and `git diff --check` from `backend/`.
- [ ] Supply reviewed release endpoint/host allowlist/public Ed25519 trust root, signed runtime manifest, and verified package artifacts.
- [ ] Complete clean-machine macOS 15 runtime installation, model acquisition/load, and real inference generation end-to-end.

This hardening prevents a false queued state; it does not supply trust material or enable acquisition. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime Manifest Contract v2 parser (VALIDATION PENDING)

Added an additive, side-effect-free schema-v2 parser and focused positive/negative/compatibility test sources. Local execution is unavailable in this environment. The v2 parser is not yet integrated into signature verification, the trusted loader, or catalog responses; schema-v1 candidates remain non-installable. No download, extraction, installation, activation, model loading or generation is enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime catalog installability gate (validation pending)

Catalog-check responses now mark schema-v1 runtime candidates non-installable and expose a review-only state. Focused API regression coverage was updated; local execution remains required. No download, installation, activation, model loading, or generation is enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Batch A: runtime resource preflight (validation pending)

Added a read-only resource preflight helper and focused unit tests. Added the runtime dependency lifecycle contract. No API/UI wiring or acquisition is enabled. Local tests have not been run by the assistant; acceptance awaits developer-run focused tests. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — App-managed Runtime decision

The product owner requires MYAGENT to download and manage the native Runtime and all required dependencies. ADR-061 defines signed target-specific dependency closure, candidate-bound consent, bounded downloads, verification, staged activation/rollback, and a separate model artifact lifecycle. This is documentation only; the checked-in acquisition config remains an intentionally rejected `{}` and runtime/model acquisition is not enabled. Next: contracts and storage preflight, consent-bound orchestration, model download, real GGUF load/generation, Provider Router integration, then macOS/Windows validation. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — macOS acquisition-config handoff validation update (USER-REPORTED PASS; ACCEPTANCE STILL OPEN)

The developer reports that `flutter run -d macos` built and launched `desktop.app`, the focused backend API suite passed **7/7**, and `xcodebuild test -project Runner.xcodeproj -scheme Runner` completed with **TEST SUCCEEDED** and all seven `RunnerTests` passing after the test target import was corrected from `Runner` to `desktop`. The seven cases cover directory, invalid UTF-8, malformed/empty JSON, missing resource, oversized resource, symlink, and valid bounded UTF-8 JSON behavior. The developer also inspected the built app and confirmed `Contents/Resources/runtime-acquisition-config.json` exists, contains `{}`, and parses as valid JSON. These are developer-reported local results; the assistant did not run the commands.

This establishes the packaged resource's presence/content and focused reader/API tests only. Since the empty object is intentionally rejected by the reader, this does not establish valid production trust configuration or enable catalog acquisition. Remaining gates: review release-owned trust/endpoint configuration and replay-state provisioning, verify the backend remains fail-closed in the packaged launch path, and complete broader Native Inference / Phase 25.7 acceptance. Runtime acquisition, download, installation, activation, model loading and generation remain disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

---

## 2026-10-24 — Bounded read and backend fail-closed coverage (VALIDATION PENDING)

The macOS resource reader now bounds actual reads at 64 KiB + 1 byte; backend API regression tests cover absent and invalid acquisition configuration. These test sources are committed but unrun. The bundled config remains `{}` and is rejected, preserving fail-closed behavior without fabricated production trust values. Run backend unit tests and macOS XCTest/build, inspect the packaged app resource, then review release trust artifact and replay-state provisioning. Runtime acquisition and generation remain disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Bounded macOS acquisition-config handoff (SOURCE ADDED; VALIDATION PENDING)

The macOS launcher now reads the bundled `runtime-acquisition-config.json` through a 64 KiB strict-UTF-8/non-symlink/regular-file reader and conditionally passes it as `MYAGENT_RUNTIME_ACQUISITION_CONFIG`. The Xcode project includes the reader and resource. The checked-in resource is `{}` and is intentionally rejected, so there are no fabricated production trust values and catalog checks remain unavailable by default. Seven XCTest cases were added but not run. macOS build/test, packaged bundle inspection, backend config validation, release-owned trust artifact review, and replay-state provisioning review remain open. Do not enable acquisition, download, install, activation, model loading or generation. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — ADR-060 acquisition-config delivery decision (IMPLEMENTATION OPEN)

ADR-060 records the release-owned configuration boundary for Runtime catalog checks: the signed application bundle is to carry `runtime-acquisition-config.json`; the trusted launcher must pass at most 64 KiB of strict UTF-8 JSON via `MYAGENT_RUNTIME_ACQUISITION_CONFIG` only after regular-file/non-symlink checks. The backend must validate schema and trust policy. No inherited-environment fallback or fabricated production trust values are allowed.

This is design-only. The current macOS launcher has not implemented the handoff and no reviewed resource/packaging inclusion rule is present. Keep catalog checks fail-closed; no download, installation, activation, model loading or generation. No local tests or packaged build were run. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


The implementation status above supersedes this older design-only note. The bounded bundle handoff and XCTest source have since been added; validation, reviewed release trust configuration, and replay-state provisioning remain open.
---

## 2026-10-23 — Current source status correction: macOS Backend Supervisor exists

A fresh source review supersedes older historical notes below that say the repository has no backend process supervisor. Current source includes desktop/lib/services/backend_supervisor.dart; desktop/lib/main.dart invokes it before starting the UI; and desktop/macos/Runner/AppDelegate.swift launches the packaged backend/myagent-backend, resolves the macOS Application Support directory, and injects MYAGENT_APP_STATE_ROOT plus MYAGENT_MANAGED_RUNTIME_ROOT. This is source-level evidence only. Local Flutter tests, analyzer, packaged-app readiness/termination tests and release packaging were not run in this turn. The Dart supervisor currently reports unsupported platforms outside macOS, and startup does not stop the UI when the supervisor result is not ready. Windows lifecycle remains open.

The developer also reports `python -m unittest tests.test_runtime_catalog_check_api` passed 5/5. That validates the focused API test module only; successful manifest verification is mocked. Production trust/endpoint configuration, consent-bound acquisition, model catalog/lifecycle and real Provider Router generation remain blockers. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Development backend launch command confirmed (PRODUCTION LAUNCHER STILL UNVERIFIED)

The developer confirms that the local development backend is launched from the `backend/` directory with the project virtual environment active, using `python3 -m uvicorn main:app --host 127.0.0.1 --port 8765`. This matches the Desktop health-check address `http://127.0.0.1:8765/health`. The development launch path is therefore known; the remaining launcher question is specifically how the packaged Desktop application starts/manages the backend and supplies its environment. This user-provided command does not by itself establish production process ownership or an application-support directory contract. Do not guess the packaged launcher, provision replay state at ordinary startup, or enable runtime downloads. No code changed and no tests were run in this documentation update. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Expanded backend-launcher audit (BLOCKED; DOCUMENTATION ONLY)

The repository tree was rechecked on `main`. The root contains only `.gitignore`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and `MYAGENT_PROJECT_RULES.md`; no repository-owned launch/deploy/packaging script or directory was found. The only GitHub Actions workflows are `.github/workflows/backend-ci.yml` (compile + Python unit tests) and `.github/workflows/desktop-ci.yml` (Flutter analyze + tests); neither launches or packages the app/backend. `desktop/lib/main.dart` starts the Flutter `BridgeServer` and UI, and `desktop/macos/Runner/AppDelegate.swift` contains no backend process management. `backend/main.py` defines the FastAPI app and runtime registry but does not invoke Uvicorn or supervise a process. The repository therefore does not identify the actual development or packaged-production backend launcher. No platform application-support API or path-transfer contract can safely be wired until that external/omitted launch owner is identified. No code, dependencies, environment contracts, or tests were changed/run. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Replay-state lifecycle owner (USER-REPORTED PASS; CLEANED REVISION)

The developer reran the focused trust suite (19/19) and the seven-module runtime regression suite (78/78) after duplicate-definition cleanup. This closes the local unit-test recheck for this slice, based on developer-reported output. It does not close Desktop integration or production release gates. App state-root composition, reviewed production trust/endpoint configuration, and candidate-identity-bound Desktop consent remain incomplete. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Replay-state lifecycle owner (USER-REPORTED PASS; RECHECK REQUIRED)

The developer reports 19/19 focused trust tests and 78/78 tests across the seven runtime regression modules passing. This was before removal of a duplicate class definition, so rerun both commands against the cleaned revision. Do not wire replay state into startup yet: app state-root composition, reviewed production trust/endpoint configuration, and candidate-identity-bound Desktop consent remain incomplete. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Replay-state lifecycle owner implemented (VALIDATION PENDING)

Added an explicit lifecycle primitive for the durable replay checkpoint and four focused security tests. Run the trust/replay suite and seven-module runtime regression suite before considering this slice validated. Do not wire it into startup: application state-root composition, approved release trust/endpoint configuration, and candidate-identity-bound Desktop consent remain incomplete. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Config-bound manifest transport (USER-REPORTED PASS; 74 TESTS)

The developer reports 13/13 focused fetcher tests and 74/74 combined runtime regression tests passing; see `docs/history/VALIDATION_LOG.md`. These results cover the config-bound transport seam and the seven named unittest modules only. The next gate remains application-owned replay-state provisioning and candidate-identity-bound Desktop consent, alongside reviewed production trust-root/endpoint configuration. Do not enable startup acquisition. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---


## 2026-10-24 — Runtime acquisition config validation (USER-REPORTED PASS; 73 TESTS)

The developer reports 12/12 focused tests and 73/73 combined runtime regression tests passing; see `docs/history/VALIDATION_LOG.md`. The config parser and negative-path tests are now implemented. Remaining work is not merely schema validation: establish reviewed release-owned key/endpoint configuration, define safe application-owned replay-state provisioning, and implement candidate-identity-bound user consent in Desktop. Do not activate startup acquisition. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime acquisition config validation (SOURCE IMPLEMENTED; VALIDATION PENDING)

A strict `RuntimeAcquisitionConfig` parser now validates a release-owned manifest endpoint, a duplicate-free canonical hostname allowlist and the trust-store schema. Focused tests were added but have not yet been run. This is configuration validation only; it does not establish that the config came from a signed application release, provide production key/endpoint values, provision replay state, or activate network acquisition. Next: run focused and combined runtime tests, then design application-owned replay-state provisioning and candidate-bound desktop consent. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime acquisition gate review (69 TESTS USER-REPORTED PASS; PRODUCTION ACQUISITION BLOCKED)

The developer reports 69/69 passing across the runtime manifest fetcher, downloader, loader, signatures, trust, updater and package suites; see `docs/history/VALIDATION_LOG.md`. Source review confirms that trust-store parsing and durable replay storage primitives exist, but no approved production trust-root artifact, release endpoint contract, application-owned replay-state provisioning lifecycle, or candidate-bound desktop consent UI has been established. The updater's consent callback is only a backend seam. Next: define the release-owned trust/endpoint configuration and replay-state lifecycle, then implement candidate-identity-bound consent UI/integration and fail-closed tests. Do not enable startup acquisition. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Signed-manifest fetch transport (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added a standalone bounded HTTPS transport for detached-signed runtime manifest responses, with host allowlisting, redirect rejection, timeout and response-size limits, strict JSON parsing, duplicate-key rejection, and exact payload-byte decoding. Eight focused tests were added but not run locally. This transport is not wired into startup and does not establish trust. Next: run the focused tests locally, then review the production trust-root artifact, endpoint/host allowlist, replay-state provisioning and candidate-bound consent UI before implementing any acquisition orchestration. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Production runtime trust and consent gate (AUDIT COMPLETE; ACQUISITION BLOCKED)

Audit of the trust store, durable replay state, signed manifest loader, updater, downloader and startup boundary is recorded in `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`. The source has trust/replay and bounded transport primitives, but no approved production public key/trust-root artifact, signed-manifest endpoint/transport contract, replay-state provisioning lifecycle, or user-facing consent UI was found. Therefore the downloader must not be wired into startup or production acquisition yet. No production key was invented, no acquisition code was enabled, and no tests were run for this documentation-only audit. Next gate: define/review those release-controlled inputs and consent identity contract, then implement the acquisition service with fail-closed tests. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Runtime updater existing-version integrity (USER-REPORTED PASS)

The developer reports **10/10** tests passing in `tests.test_runtime_update` and **61/61** passing across the downloader, updater, package, manifest-loader, manifest-signature, and manifest-trust suites. The updater now verifies that an existing version directory's regular-file contents match the verified archive before reuse/activation, with regression coverage for modified-content rejection and matching-version reuse. Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`. This is user-reported local validation, not assistant-run validation. Runtime acquisition is not wired into startup; no automatic download or production inference activation is enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Runtime downloader refused-redirect response cleanup (USER-REPORTED PASS)

The developer reports **8/8** tests passing in `tests.test_runtime_downloader` and **59/59** passing across downloader, updater, runtime packages, manifest loader, manifest signatures, and manifest trust modules. The focused regression confirms that the response body for a refused HTTP 302 redirect is closed; the combined rerun did not show the earlier ResourceWarning. Details and exact command: `docs/history/VALIDATION_LOG.md`. This is user-reported unit-test evidence, not assistant-run validation. No runtime download/startup acquisition path was enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Typed Native Inference registry dependency (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added `api.native_inference_dependencies.get_native_runtime_registry` and focused tests for configured, missing, and invalid application state. This makes the startup-composed registry injectable into future routes, but does not add an inference endpoint or Provider Router integration. The new tests have not been run locally; use `python -m unittest tests.test_native_inference_dependencies tests.test_runtime_bootstrap tests.test_native_inference_foundation tests.test_runtime_update` from `backend/`. No runtime download or installation is enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — FastAPI runtime-registry startup composition (VALIDATION PENDING)

Implemented environment-driven registry construction and stored it on `app.state.native_runtime_registry`. The startup path only resolves an existing explicit executable or managed active pointer; it does not perform network activity or acquisition. Added focused bootstrap tests; local execution is still required. Next bounded slice after validation: introduce a typed service/API dependency that consumes this registry, without triggering downloads or bypassing explicit consent. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Managed runtime registry pointer validation (USER-REPORTED PASS)

The developer reports 18 passing tests for Native Inference Foundation + runtime updater and 68 passing tests across seven runtime/inference modules. Exact commands are recorded in `docs/history/VALIDATION_LOG.md`. This validates the focused pointer-resolution tests within the reported suites, not application startup integration. Audit of `backend/main.py` found no Native Inference service composition or RuntimeRegistry configuration, so the next bounded implementation task is to identify the intended service/API integration boundary before wiring it; do not add automatic acquisition. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Managed runtime registry pointer integration (VALIDATION PENDING)

The RuntimeRegistry source now supports a configured managed install root and resolves its active runtime pointer fail-closed. Focused tests were added but not run. This does not complete startup orchestration or enable downloads; the next implementation slice must integrate the runtime location/configuration into application startup and preserve explicit user consent before acquisition. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Host OS/CPU target detection slice (VALIDATION PENDING)

Implemented `PlatformCapabilityDetector.detect_host()` on `main` and added focused tests. The helper normalizes host OS/CPU architecture and intentionally uses `cpu`/`generic` defaults; accelerator and ABI detection remain unimplemented. Tests were not executed by this change. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; runtime acquisition remains disabled.

---

## 2026-09-28 — Batch 228 Closure & Fresh Audit

Batch 228 — Canonical Natural-Language Intent Resolution Integration is merged to `main` via PR #248 at `72d39e51cfd926de928285f5dbfe6f6a09de4250` and Issue #228 is completed.

Developer-machine MPA-05 acceptance passed through the real Desktop → provider/NLU → backend → canonical Action path:
- request ID: `2ccf171a-a11b-4945-86bb-01f510396679`;
- task terminal state: `completed`;
- canonical action: `create_file`;
- workspace: `/Users/milad/Documents/Develop/test`;
- artifact: `acceptance_probe.txt`;
- exact content verified: `MYAGENT_ACCEPTANCE_OK`.

A fresh post-closure inspection of the canonical project context, system architecture, roadmap/current-phase records, Batch 228 contract and the Phase 23.7 crash-recovery contracts confirms:
- the canonical mutation boundary remains `ActionProtocol → ActionValidator → ActionExecutor`;
- `ProjectExecutionLoop` remains the sole project orchestration authority;
- Batch 228 adds no execution/planner/scheduler/recovery authority;
- Phase 23.7 remains closed after Batch 23.7.7;
- no subsequent Phase is defined by the current roadmap/context;
- the next architectural Phase must not be invented until another bounded gap is established by fresh repository/code/contract evidence.

**Status: Batch 228 CLOSED. Phase 23.7 CLOSED. Next Phase: NOT DEFINED — bounded target selection requires a subsequent evidence-based audit.**

---

## 2026-09-27 — Phase 23.7.7 — Command Filesystem-Effect Reconciliation & Production Crash Acceptance — CLOSED

Batch 23.7.7 closes the bounded post-Phase-23.7 audit gap.

Delivered:
- durable absent-target preconditions for `touch` and `mkdir`;
- authoritative filesystem reconciliation through the existing `FileSystemManager`;
- fail-closed ambiguity handling;
- literal production command crash/recreation acceptance through the canonical `ProjectExecutionLoop`;
- no new recovery/execution authority.

Validation:
- **42/42 tests PASS**;
- literal production command crash/recreation acceptance PASS;
- `python -m compileall agent tests` — PASS;
- `git diff --check` — PASS;
- `git diff main...HEAD --check` — PASS;
- working tree clean.

**Status: CLOSED — Batch 23.7.7 complete; Phase 23.7 complete after the post-closure audit gap was closed.**

---

## 2026-09-27 — Phase 23.7.5 — Canonical ExecutionLoop Crash Recovery — CLOSED

Batch 23.7.5 is implemented and locally validated.

Validation:
- **40/40 tests PASS**;
- `python -m compileall agent tests` — PASS;
- `git diff --check` — PASS;
- `git diff main...HEAD --check` — PASS;
- clean working tree;
- validated head: `b47b02bd1a780509019594586ac07cfd53404396`.

The canonical `ProjectExecutionLoop` now consumes evidence-only reconciliation for durable UNKNOWN operations. EFFECT_PRESENT prevents duplicate execution, EFFECT_ABSENT routes through existing bounded recovery policy, EFFECT_UNKNOWN remains fail-closed, and stale reconciliation identity is rejected.

Production crash acceptance and authoritative real-world side-effect evidence remain the explicit boundary of Batch 23.7.6.

**Status: CLOSED — Batch 23.7.5 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.4 — Filesystem / Process Side-Effect Reconciliation — CLOSED

Batch 23.7.4 is implemented and locally validated.

Validation:
- focused reconciliation + durable outcome suite: **15/15 PASS**;
- Phase 23.7 intent/classification/outcome/execution/loop/application regression: **51/51 PASS**;
- `python -m compileall agent tests` — **PASS**;
- `git diff --check` — **PASS**;
- `git diff main...HEAD --check` — **PASS**;
- `git status --short` — **clean**.

Implementation head: `eaf613ee9b591f25b5bad08e441c0ab2cb306169`.

The batch establishes evidence-only filesystem reconciliation for create/write/delete/move with durable precondition-aware attribution, plus bounded process/command postcondition evidence and fail-closed UNKNOWN semantics. It introduces no retry, mutation, recovery or execution authority.

**Status: CLOSED — Batch 23.7.4 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.4 — Filesystem / Process Side-Effect Reconciliation — DEFINED

A fresh repository/code/contract audit was completed after Phase 23.7.3 closure and merge.

### Confirmed gap

Durable `OperationOutcome.UNKNOWN` now prevents unsafe automatic retry, but the repository still lacks an operation-specific evidence boundary that can distinguish whether filesystem/process side effects definitely occurred.

### Current repository evidence

- `FileSystemManager` provides symlink-safe workspace access and file metadata/content hashing.
- `create_file` currently delegates to `write_text`; reconciliation therefore follows actual runtime semantics.
- `delete_file` and `move_file` expose observable source/destination state but require durable precondition evidence for unambiguous attribution after a crash.
- `ProcessManager` tracks live processes in memory only; process identity does not survive process recreation.
- Current process/command results are known when execution returns normally; post-crash historical execution cannot be inferred from a PID/process-list observation alone.
- `OperationOutcomeStore` records UNKNOWN but is not itself an evidence collector.
- `ProjectLifecycleCheckpointStore` is checkpoint persistence, not side-effect reconciliation.

### Bounded target

`Durable UNKNOWN → Operation-specific Evidence → EFFECT_PRESENT / EFFECT_ABSENT / EFFECT_UNKNOWN → existing recovery handling`

Definition: `docs/history/PHASE23_BATCH23_7_4_FILESYSTEM_PROCESS_RECONCILIATION_DEFINITION_2026-09-27.md`

Contract: `docs/backend/FILESYSTEM_PROCESS_SIDE_EFFECT_RECONCILIATION_CONTRACT.md`

### Scope

- operation-specific filesystem evidence for create/write/delete/move;
- precondition-aware attribution where required;
- bounded process/command postcondition evidence;
- explicit unknown when historical process execution cannot be proven;
- stale identity and malformed evidence rejection;
- proof that reconciliation performs no execution and no mutation.

### Non-goals

rollback, transactional filesystem, distributed transactions/locks, process resurrection/checkpointing, automatic retry policy, new recovery/execution authority, concurrent reconciliation and unrelated Desktop/API changes.

**Status: CLOSED — Batch 23.7.4 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.3 Defined — Durable Outcome & Crash Recovery Boundary

Batch 23.7.3 is now **DEFINED — implementation pending** after a fresh repository/code/contract audit.

- Definition: `docs/history/PHASE23_BATCH23_7_3_DURABLE_OUTCOME_CRASH_RECOVERY_DEFINITION_2026-09-27.md`.
- Contract: `docs/backend/DURABLE_OPERATION_OUTCOME_CRASH_RECOVERY_CONTRACT.md`.
- Boundary: `OperationIntent + SideEffectClassification → DurableOperationOutcome → RecoveryClassification → ProjectExecutionLoop`.
- Durable `IN_PROGRESS` must be persisted before external side effects.
- Restart must not reset `IN_PROGRESS` to `NOT_STARTED`; ambiguous execution becomes explicit `UNKNOWN`.
- `UNKNOWN` is never silently retried; reconciliation/fail-closed handling is Batch 23.7.4.
- `SUCCEEDED` is not re-executed; verification remains a separate authority.
- No exactly-once claim or new recovery/execution authority is introduced.

**Status: ACTIVE — Batches 23.7.1 and 23.7.2 closed; Batch 23.7.3 defined.**

---

## Phase 23.7.1 — Durable Operation Intent & Identity Contract — CLOSED

Batch 23.7.1 is implemented, locally validated and ready for documentation closure.

Validation:
- `python -m unittest tests.test_durable_operation_intent` — **6/6 PASS**
- `python -m unittest tests.test_action_protocol tests.test_action_executor_contract tests.test_action_executor_failure tests.test_action_validator_identity tests.test_action_validator_parameter_types tests.test_project_lifecycle_executor` — **42/42 PASS**
- `python -m compileall agent tests` — **PASS**
- `git diff main...HEAD --check` — **PASS**
- `git status --short` — **clean**

Implementation: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_IMPLEMENTATION_2026-09-27.md`.
Contract: `docs/backend/DURABLE_OPERATION_INTENT_IDENTITY_CONTRACT.md`.

**Status: CLOSED — stable operation identity and durable `INTENDED` evidence validated.**

---

## Phase 23.7.2 — Action Side-Effect Classification — CLOSED

Batch 23.7.2 is implemented, locally validated and documentation-closed.

Validation:
- `python -m unittest tests.test_action_side_effect_classification` — **10/10 PASS**
- relevant Action/OperationIntent/ProjectLifecycle regression suite — **48/48 PASS**
- `python -m compileall agent tests` — **PASS**
- `git diff main...HEAD --check` — **PASS**
- `git status --short` — **clean**

Implementation: `docs/history/PHASE23_BATCH23_7_2_ACTION_SIDE_EFFECT_CLASSIFICATION_IMPLEMENTATION_2026-09-27.md`.
Contract: `docs/backend/ACTION_SIDE_EFFECT_CLASSIFICATION_CONTRACT.md`.

**Status: CLOSED — deterministic, fail-closed Action side-effect classification validated.**

---

## Next Batch — Phase 23.7.3

**Durable Outcome & Crash Recovery Boundary — DEFINITION REQUIRED**

Next step: perform a fresh repository/code/contract audit for durable operation outcomes and crash recovery before defining the bounded 23.7.3 contract. No implementation is claimed yet.

---

# Current Phase — Phase 23.7

**Completed architectural phase:** Phase 23.7 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery.

Phase 23.6.11 is closed. A fresh repository/code/contract audit identified the next distinct gap: durable knowledge of external side-effect outcome across process crash.

## Definition

Target:
`Durable Operation Intent → ActionProtocol → ActionValidator → ActionExecutor → Durable Outcome → Reconciliation/Recovery → ProjectExecutionLoop`

Contract: `docs/backend/CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_CONTRACT.md`
Definition: `docs/history/PHASE23_7_CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_DEFINITION_2026-09-27.md`
Issue: #239

### Bounded batches

1. 23.7.1 — Durable Operation Intent & Identity Contract
2. 23.7.2 — Action Side-Effect Classification Contract
3. 23.7.3 — Durable Outcome & Crash Recovery Boundary
4. 23.7.4 — Filesystem / Process Side-Effect Reconciliation
5. 23.7.5 — Canonical ExecutionLoop Crash Recovery
6. 23.7.6 — Production Crash Acceptance
7. 23.7.7 — Command Filesystem-Effect Reconciliation & Production Crash Acceptance

### Acceptance principles

- stable operation identity across restart;
- durable intent before external execution;
- known success is not duplicated;
- UNKNOWN is explicit and cannot silently retry;
- stale identity fails closed;
- existing recovery/replan budgets remain authoritative;
- mutation remains inside ActionProtocol/Validator/Executor;
- ProjectExecutionLoop remains the sole orchestration authority;
- exactly-once for arbitrary external systems is not claimed.

### Non-goals

distributed transactions/2PC, provider failover, distributed locks, parallel execution, generic step checkpointing, filesystem rollback/transactional filesystem, exactly-once arbitrary external systems, new execution/recovery authorities and unrelated Desktop/API changes.

**Definition status:** ACTIVE — Batch 23.7.1 and Batch 23.7.2 are closed; Batch 23.7.3 requires a fresh repository/code/contract audit and definition before implementation.

---

## Phase 23.6.11 — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation — CLOSED

Batch 23.6.11 closes the production multi-generation restart/replan continuation gap identified after Phase 23.6.10.

Validation:
- 9/9 focused production/restart acceptance tests PASS
- python -m compileall agent tests — PASS
- git diff main...HEAD --check — PASS
- git status --short — clean

Validated implementation head: `52794a84ce838c366fcc2ebc9f3ec4c1412bdfd1`.

The acceptance proves real Revision 1 admission/activation, fresh application-boundary rehydration from durable Revision 1 state, REPLAN from the active revised generation, real Revision 2 admission/activation and canonical execution of newly admitted work. The process-recreation boundary is represented by a valid paused checkpoint derived from actual durable Revision 1 state; literal crash-level checkpointing and step-level checkpointing are not claimed.

Implementation: `docs/history/PHASE23_BATCH23_6_11_PRODUCTION_MULTI_GENERATION_RESTART_SAFE_REPLAN_IMPLEMENTATION_2026-09-26.md`.

Status: **CLOSED — Phase 23.6.11 complete; Phase 23.6 remains active.**

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.11 — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation — DEFINED

### Context

A fresh post-23.6.10 repository/code/contract audit confirmed that production can now rehydrate an already-active revised execution after process recreation, including its revised execution model and executable operation binding. However, the production application boundary suppresses production replan composition when resuming a revised execution, so a later REPLAN cannot admit the next revision after restart. The current production replan composition also assumes its source plan is the original parent plan rather than the durably active revised plan.

This leaves one lifecycle gap:

Revision N → process restart → rehydrate Revision N → REPLAN → Revision N+1 → durable activation → canonical ProjectExecutionLoop

### Target

Make the durably active revised generation the authoritative source for subsequent production replanning, including after process recreation, while preserving the existing planner, admission, reconciliation, activation, ProjectExecutionLoop and Action execution authorities.

### Architectural boundary

durable active Revision N → production rehydration → canonical ProjectExecutionLoop → REPLAN → existing planner → revision admission/reconciliation → durable Revision N+1 activation → canonical ProjectExecutionLoop

The batch owns only the composition and state-source correction required to continue production replanning across generations. It does not introduce a planner, scheduler, executor, verifier, recovery engine or second execution loop.

### Required invariants

1. After restart, the active durable revision is the source of truth for the next replan; the original parent plan is not silently substituted.
2. A production REPLAN emitted from active Revision N can be admitted as Revision N+1 without requiring a fresh initial execution.
3. parent_revision_id / revision lineage remains exact across generations.
4. execution_lineage_id remains unchanged for the lifetime of the execution lineage.
5. plan_revision_id, plan_id, execution model and executable operation binding remain mutually consistent after each activation.
6. Replan budget is consumed exactly once per admitted generation and never bypassed by process recreation.
7. Already COMPLETED + VERIFIED unaffected tasks remain admitted and are not re-executed.
8. Modified/dependency-changed evidence is invalidated only according to the existing deterministic reconciliation contract; added tasks enter normal canonical execution.
9. A failed N+1 admission/activation cannot corrupt or falsely activate Revision N.
10. Stale parent-plan or stale-revision resume/replan requests fail closed.
11. The canonical ProjectExecutionLoop remains the sole orchestration authority.
12. Existing ActionProtocol/ActionValidator/ActionExecutor remain the only mutation/execution boundary.

### Acceptance path

The acceptance evidence must demonstrate the real production lifecycle, not manually seeded revised state:

real Revision N admission → durable activation → process recreation → Revision N rehydration → canonical execution → REPLAN → real Revision N+1 admission → durable activation → canonical execution of newly admitted work → verification/terminal handling

At minimum, one test must prove that the second generation is created after the process-recreation boundary and that the second generation's source plan is the active Revision N rather than the original parent plan.

### Failure semantics

Fail closed for:

- missing or ambiguous active revision during resumed replan;
- mismatch between active revision, plan, execution model or operation binding;
- stale parent plan or revision identity;
- invalid lineage transition;
- exhausted or inconsistently consumed replan budget;
- invalid candidate/reconciliation output;
- persistence or activation failure for N+1;
- any attempt to mutate N after N+1 activation failure.

### Non-goals

- new planner;
- new scheduler;
- new executor;
- new verifier;
- new recovery engine;
- provider failover;
- concurrent replanning;
- concurrent multi-task resume;
- step-level checkpointing;
- filesystem/artifact rollback;
- distributed cross-store transaction semantics;
- Desktop/API changes unless a concrete existing production composition requires them;
- GitHub Actions as acceptance evidence.

### Expected validation

Local developer-machine validation only:

- focused Phase 23.6.11 tests;
- real production multi-generation restart/replan acceptance;
- Phase 23.6 regression suite covering prior revision/restart/replan behavior;
- python -m compileall agent tests;
- git diff main...HEAD --check;
- clean working tree before closure.

GitHub Actions is not acceptance evidence.

Status: **DEFINED — implementation pending local validation.**

## Phase 23.6.10 — Production Revised Execution Rehydration & Resume — CLOSED

Batch 23.6.10 closes the production process-recreation gap after 23.6.9. The application boundary now rehydrates durable revised execution context, including the active revised model and executable operation binding, and returns control to the existing ProjectExecutionLoop without rebuilding the parent five-task graph.

Validation: 8/8 focused; 38/38 restart/replan regression; 41/41 production/routing/Action regression; compileall PASS; diff-check PASS; working tree clean.

Implementation: docs/history/PHASE23_BATCH23_6_10_PRODUCTION_REVISED_EXECUTION_REHYDRATION_RESUME_IMPLEMENTATION_2026-09-26.md.

Status: CLOSED — Phase 23.6.10 complete; Phase 23.6 remains active.

Next: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.10 — Production Revised Execution Rehydration & Resume — DEFINED

Fresh post-23.6.9 repository/code/contract audit identified the next bounded production gap: domain-level revised execution state and restart/resume identity are durable, but `ProjectExecutionApplicationBoundary` still reconstructs its model/binding from the original caller-supplied five-task production plan. A process-recreated execution with a durably activated revised TaskGraph therefore cannot re-enter the revised production graph through the same application boundary.

Target:
`persisted revised execution state + active revision → production rehydration → revised executable context → existing ProjectExecutionLoop`

Definition: `docs/history/PHASE23_BATCH23_6_10_PRODUCTION_REVISED_EXECUTION_REHYDRATION_RESUME_DEFINITION_2026-09-26.md`.

Status: **DEFINED — implementation pending local validation**.

Next: implement the bounded production rehydration seam and validate real process-recreation continuation locally.

---

## Phase 23.6.9 — Production Revised-Task Execution Binding — CLOSED

Batch 23.6.9 closes the production execution-binding gap for genuinely added or invalidated revised tasks. Revised `ACTION_EXECUTION` operations now carry an explicit canonical `ActionRequest` through the existing operation binding and production ActionExecutor boundary, with fail-closed behavior when no valid binding exists.

Validation:
- **50/50 focused tests PASS**
- **68/68 regression tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean

Production acceptance proves added revised-task execution, Action-bound verification continuity, failure atomicity and restart/resume binding reconstruction.

Definition: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_DEFINITION_2026-09-26.md`.
Implementation: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_IMPLEMENTATION_2026-09-26.md`.

Status: **CLOSED — implementation and local acceptance validated**.

Next: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — CLOSED

Batch 23.6.8 closes the production composition gap identified after Phase 23.6.7.

Implemented:
- concrete production `ProjectExecutionReplanHandler` composition through `ProjectProductionReplanComposition`;
- canonical `TaskReplanRequest` binding to the existing planner/admission/reconciliation/activation authorities;
- durable revised-state persistence before revised-context continuation;
- restart-safe active-revision lineage reconstruction through the existing execution-state store;
- failure-atomic parent replan-attempt handling;
- production-path acceptance coverage through the existing `ProjectExecutionLoop`;
- no second planner, scheduler, executor, verifier, recovery engine or execution loop.

Validation:
- **40/40 focused tests PASS**
- **55/55 regression tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean

History: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_IMPLEMENTATION_2026-09-26.md`.

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — DEFINED

Fresh audit after Phase 23.6.7 found that the existing replan admission, reconciliation, durable activation, context validation and canonical loop are individually present, but the production composition that wires them through the existing `ProjectExecutionReplanHandler` contract is not yet established as a verified real execution path.

Definition: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_DEFINITION_2026-09-26.md`.

Target:
`TaskReplanRequest → Production Replan Composition → existing Planner/Admission/Reconciliation/Activation → durable revised state → ProjectExecutionLoop`

Status: **CLOSED — implementation and local acceptance validated**.

Next: implement the bounded production composition and validate the real canonical-loop replan path locally.

---

## Phase 23.6.7 — Domain Revised-Execution Identity Invariant Hardening — CLOSED

Batch 23.6.7 closes the remaining bounded domain-state identity gap after persistence schema hardening.

Implemented:
- revised ProjectExecutionState requires explicit non-empty plan_revision_id and execution_lineage_id;
- missing/null/empty/malformed revised identity fails closed;
- revised matches_model() requires an explicit exact requested revision;
- initial/legacy state with replan_attempts == 0 remains backward-compatible;
- no new lifecycle authority was introduced.

Validation:
- **37/37 focused tests PASS**
- **52/52 regression tests PASS**
- compileall — PASS
- git diff main...HEAD --check — PASS
- git status --short — clean

History: docs/history/PHASE23_BATCH23_6_7_DOMAIN_REVISED_EXECUTION_IDENTITY_INVARIANT_IMPLEMENTATION_2026-09-26.md.

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.6 — Durable Revised Execution-State Schema & Legacy Identity Hardening — CLOSED

Batch 23.6.6 hardens the persistence boundary so revised execution state cannot be reconstructed with synthetic revision/lineage identity.

Implemented:
- revised persisted state requires explicit non-empty `plan_revision_id` and `execution_lineage_id`;
- malformed/null revised identity fails closed before execution;
- `replan_attempts` is schema-validated as an integer;
- genuine legacy initial state with `replan_attempts == 0` remains backward-compatible.

Validation:
- **32/32 focused tests PASS**
- **47/47 regression tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean after final validation

History: `docs/history/PHASE23_BATCH23_6_6_DURABLE_REVISED_EXECUTION_STATE_SCHEMA_IMPLEMENTATION_2026-09-26.md`.

Next: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

ze-limit protections;
- perform only bounded documentation/code hygiene for the duplicate 23.6.5 contract section and duplicate decorator.

Definition: `docs/history/PHASE23_BATCH23_6_6_DURABLE_REVISED_EXECUTION_STATE_SCHEMA_DEFINITION_2026-09-26.md`.

No new planner, scheduler, executor, verifier or recovery authority is permitted.

Next: implement the narrow persistence/schema hardening and its regression coverage, then validate locally before closure.

---

## Phase 23.6.5 — Durable Revised Execution Restart/Resume & Revision Identity Hardening
**Status: CLOSED — locally validated and documentation-closed**

Batch 23.6.5 closes the restart/resume boundary for durably persisted revised execution state.

Implemented:
- exact active plan_revision_id required for revised restart/resume;
- stale revision and missing revision fail closed before execution;
- fresh initial execution remains backward-compatible;
- revised PAUSED resume requires exact revision identity;
- old-plan restart/resume is rejected;
- process-recreation regression proves persisted revised state drives canonical continuation without duplicate verified work.

Validation: **58/58 directly reported tests PASS; compileall PASS; diff-check PASS; working tree clean in the supplied validation output**.

History: docs/history/PHASE23_BATCH23_6_5_DURABLE_REVISED_EXECUTION_RESTART_RESUME_IMPLEMENTATION_2026-09-26.md.

Next: fresh repository/code/contract audit for the next Phase 23.6 bounded slice.
---

## Phase 23.6.4 — Durable Revised Execution-State Activation & Canonical Loop Integration — CLOSED

Batch 23.6.4 is implemented, locally validated and documentation-closed.

Validation: **53/53 directly reported tests PASS; compileall PASS; diff-check PASS; working tree clean**.

History: `docs/history/PHASE23_BATCH23_6_4_DURABLE_REVISED_EXECUTION_STATE_ACTIVATION_IMPLEMENTATION_2026-09-26.md`.

Next: fresh repository/code/contract audit for the next Phase 23.6 batch. No new planner, scheduler, executor, verifier or recovery authority is permitted.

---

## Phase 23.6.4 — Durable Revised Execution-State Activation & Canonical Loop Integration — CLOSED

The fresh architectural audit after Phase 23.6.3 identified the remaining bounded gap: the admitted immutable plan revision and deterministic reconciliation result are not yet materialized into durable active execution state and re-entered through the canonical ProjectExecutionLoop.

Definition:
- `docs/history/PHASE23_BATCH23_6_4_DURABLE_REVISED_EXECUTION_STATE_ACTIVATION_DEFINITION_2026-09-26.md`

Scope:
- materialize revised durable ProjectExecutionState;
- preserve execution lineage and activate new plan/revision identity;
- consume exactly one bounded replan attempt;
- preserve valid unchanged COMPLETED + VERIFIED evidence;
- invalidate MODIFIED / DEPENDENCY_CHANGED verification admission;
- admit ADDED tasks as canonical nonterminal work;
- prevent REMOVED tasks from dispatch;
- construct the revised execution model;
- return control to the existing ProjectExecutionLoop;
- fail closed on stale identity, invalid transitions, persistence failure or stale old-plan resume.

No new planner, scheduler, executor, verifier or recovery authority is permitted.

Status: **CLOSED — locally validated and documentation-closed.**

---

# Current Phase — Phase 23.6

**Active architectural phase:** Phase 23.6 — Durable Replan & Revisable Project Execution.

Phase 23.6.1, 23.6.2 and 23.6.3 are now implemented, locally validated and documentation-closed. Phase 23.6.3 closes the planner-candidate revision admission gap; it does not yet materialize durable revised execution state or integrate revised-plan execution into `ProjectExecutionLoop`.

### Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition — CLOSED

Implemented:
- explicit `TaskReplanRequest` admission;
- active mission/project/workspace/execution-lineage and plan-revision validation;
- single delegation to the existing planner authority;
- bounded candidate-plan validation;
- deterministic candidate plan identity;
- immutable `ProjectPlanRevision` lineage;
- deterministic TaskGraph reconciliation through the existing 23.6.2 boundary;
- fail-closed admission without durable revised-state mutation or task execution.

Validation:
- **37/37 regression tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean
- Local developer-machine validation is authoritative; GitHub Actions is not acceptance evidence.

History: `docs/history/PHASE23_BATCH23_6_3_PLANNER_CANDIDATE_REVISION_ADMISSION_IMPLEMENTATION_2026-09-26.md`

### Next architectural gate

Before defining or implementing the next Phase 23.6 batch, perform a fresh repository/code/contract audit focused on durable revised `ProjectExecutionState` materialization, replan-budget persistence and lineage activation, stale old-plan resume rejection, canonical `ProjectExecutionLoop` integration against the revised plan, evidence preservation/invalidation under revision, and restart/resume semantics after revision.

No new planner, scheduler, executor, verifier or recovery authority may be introduced.

# Current Phase — Phase 23.6

**Active architectural definition:** Phase 23.6 — Durable Replan & Revisable Project Execution.

Phase 23.5 is closed and merged to main. Fresh repository/code/contract inspection identified the remaining Phase 23 gap: the repository can emit a bounded REPLAN intent but cannot yet durably admit a new plan revision, reconcile it with existing execution evidence, and resume canonical execution against the revised plan.

### Phase 23.6 Scope

- Consume explicit TaskReplanRequest; do not infer replan intent.
- Delegate plan generation to the existing planner authority.
- Admit an immutable plan revision with explicit lineage.
- Deterministically reconcile unchanged, modified, removed, added and dependency-changed tasks.
- Preserve valid COMPLETED + VERIFIED evidence unless an explicit revision-impact rule invalidates it.
- Persist revised execution state and replan budget before execution resumes.
- Return control to the existing ProjectExecutionLoop.
- Fail closed on stale plan identity, ambiguous reconciliation, malformed plan output and persistence failure.
- Do not introduce a second planner, scheduler, executor, verifier or recovery authority.

Contract: `docs/backend/PROJECT_REPLAN_REVISION_CONTRACT.md`
ADR: `ADR-035 — Durable Replan & Revisable Project Execution`

**Definition status:** Phase 23.6.1 CLOSED — locally validated and documentation-closed. Phase 23.6.2 CLOSED — locally validated and documentation-closed. Phase 23.6.3 is the next defined implementation batch.

### Phase 23.6.1 — Durable Plan Revision Identity & Lineage — CLOSED

Implemented and locally validated:
- immutable `ProjectPlanRevision` with deterministic revision identity;
- durable mission/project/workspace/execution-lineage binding;
- parent revision and previous-plan identity;
- triggering task/request identity;
- bounded revision number and replan attempt;
- `ProjectExecutionState.plan_revision_id` and `execution_lineage_id`;
- durable persistence and legacy-payload compatibility.

Validation evidence:
- **17/17 tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- working tree clean
- local developer-machine validation is authoritative.

History: `docs/history/PHASE23_BATCH23_6_1_DURABLE_PLAN_REVISION_IDENTITY_AND_LINEAGE_2026-09-26.md`

### Phase 23.6.2 — Durable TaskGraph Revision Reconciliation — CLOSED

Implemented and locally validated:
- deterministic old/new TaskGraph reconciliation;
- mutually exclusive UNCHANGED, MODIFIED, REMOVED, ADDED and DEPENDENCY_CHANGED classification;
- execution-status exclusion from semantic fingerprinting;
- explicit evidence preservation/invalidation semantics;
- canonical PENDING admission for added tasks;
- mission/project identity preservation and fail-closed validation.

Validation evidence:
- **7/7 tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean
- local developer-machine validation is authoritative.

History: `docs/history/PHASE23_BATCH23_6_2_DURABLE_TASKGRAPH_REVISION_RECONCILIATION_IMPLEMENTATION_2026-09-26.md`

### Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition — IMPLEMENTED / LOCAL VALIDATION PENDING

Implemented:
- explicit `TaskReplanRequest` admission;
- active execution/project/mission/workspace/revision lineage validation;
- single delegation to the existing `SemanticPlanner` authority;
- bounded candidate validation through the existing `BoundedReplanValidator`;
- deterministic candidate plan identity;
- immutable `ProjectPlanRevision` lineage;
- composition with the existing TaskGraph reconciliation boundary;
- no durable state mutation or task execution.

Local developer-machine validation remains the acceptance gate.

History: `docs/history/PHASE23_BATCH23_6_3_PLANNER_CANDIDATE_REVISION_ADMISSION_DEFINITION_2026-09-26.md`

Production ProjectExecutionLoop integration and durable revised execution-state materialization remain later Phase 23.6 scope.

---

# Current Phase — Phase 22

**Active post-closure implementation batch:** Batch #228 — Natural-Language Understanding / Intent Resolution architectural correction.

Status: **IN PROGRESS**. This is a bounded batch inside the Manual Product Acceptance Gate, not a new Phase.

Current acceptance blocker: MPA-05 Workspace/Action simple coding request. The canonical user request must resolve semantically before execution; arbitrary human-language requests and equivalent phrasings must resolve through one language-independent canonical intent boundary.

Contract: `docs/backend/NATURAL_LANGUAGE_INTENT_RESOLUTION_CONTRACT.md`
ADR: `ADR-029 — Existing Provider-backed Natural-Language Understanding`
Issue: #228
Branch: `batch/nlu-intent-resolution-multilingual`

Batch completion requires local developer-machine validation, documentation evidence and an unchanged rerun of MPA-05. Until that evidence exists, MPA-05 remains FAIL and the Manual Product Acceptance Gate remains IN PROGRESS.

---

**Status:** Phase 22 — Full Product Acceptance — CLOSED.

## Final implementation state

Backend production acceptance is closed after the positive and negative real developer-machine evidence:

- Batch 22.1 — Runtime Probe & Acceptance Boundary Audit: COMPLETED — PR #219, merge b9d17a83781d8e02ffebf28cf65ff632db51b6f8
- Batch 22.2 — Production Composition Gap Closure: COMPLETED — PR #220, merge 29913eab669af99e5b4f3c70784fa292557e802f
- Batch 22.3 — Real Product Construction / Execution Acceptance: PASS — PR #221, merge f39a9a015e09b06660995e09cfd6f275dcda78ae
- Batch 22.4 — Real Verification + Failure / Recovery Acceptance: PASS — PR #222, merge cbea06d109f5f7633d2da91eda6b2d882af660ec

## Post-closure product gate

The implementation phase is closed, and the **Manual Product Acceptance Gate** is now in progress on the real developer machine.

Completed gate items:
- MPA-01 — Startup: PASS
- MPA-02 — Agent Shell: PASS
- MPA-03 — Provider Runtime: PASS after fixing and locally validating the real Desktop ↔ Backend request identity contract.

Remaining gate items continue through Provider Bridge, Workspace, task lifecycle, Action execution, cancellation, failure/recovery, history/persistence, security boundary and the critical complex-project scenario.

Plan and evidence template:
docs/history/PHASE22_MANUAL_PRODUCT_ACCEPTANCE_GATE_2026-09-24.md

The gate must cover Desktop startup, Provider WebView/Bridge, Workspace, real task lifecycle, Action execution, cancellation, failure/recovery, history/persistence, security boundary, and especially autonomous complex-project construction.

**Do not mark the Manual Product Acceptance Gate PASS until all 22 gate items have real local evidence.**

## Acceptance authority

Local developer-machine execution is authoritative. GitHub Actions is not acceptance evidence.

## Next planning gate

Phase 23 must not be selected from assumption or from backend-only acceptance. First complete the Manual Product Acceptance Gate, record the actual evidence in docs/history/VALIDATION_LOG.md, classify any failure, and then perform fresh repository/architecture/contract/implementation inspection before selecting the next phase.

## 2026-10-18 — Phase 25.7 remediation target: plan-first Project Creation

A fresh source audit established a concrete Phase 25.7 conformance gap: the generic provider-backed Project submission path initialized the Project and immediately invoked `ProjectExecutionApplicationBoundary.run()`, without a user review/Resume Build boundary. A first implementation slice is now on `main`: validated plan/control-plane files and lifecycle are persisted, the generic request stops at `planning_review_required`, the Project API/Desktop expose the plan and Resume Build, and resume delegates to the existing execution application after plan-file reconciliation.

**Status: IMPLEMENTED IN SOURCE / NOT VALIDATED.** New regression tests have been added but have NOT RUN. Do not mark Phase 25.7 accepted. Next gate: run focused backend tests, the full relevant backend suite, Dart format/analyze and Desktop tests on the developer machine; fix all failures; then execute the real unprefixed PROJECT request through Desktop and collect artifact/read-back, task/dependency/routing, terminal-state, verification and refreshed UI evidence. Phase 28 remains RESERVED / NOT ACTIVE under its existing activation gate.


## Proposed Workstream — Native Inference Engine (NOT ACTIVE)

**Status: DESIGN BASELINE RECORDED — NOT ACTIVE; implementation gate not yet passed.**

A separate workstream is recommended because native inference spans backend provider routing, model lifecycle, native dependencies, packaging, system resource planning, and Windows/macOS validation. It must not be folded into the unresolved Phase 25.7 remediation or treated as evidence that the Manual Product Acceptance Gate is complete.

- Contract: `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`
- Architecture decision: ADR-054 in `docs/03_ARCHITECTURE_DECISIONS.md`
- First proposed vertical slice: in-process GGUF runtime through llama.cpp.
- Follow-on formats: Safetensors and ONNX, each gated by compatibility and platform evidence.
- Non-goal: any WebView or bridge changes.

### Activation gate
Before implementation, inspect current source and repository state, map the existing Provider Router/ProviderDefinition lifecycle and API contracts, confirm dependency licensing and packaging approach for Windows/macOS, define stable errors and lifecycle/cancellation semantics, and add focused test plans. Do not start by adding broad heavyweight dependencies or claiming all formats are supported.

The workstream remains proposed until this gate is completed. Phase 25.7 remains OPEN / NOT ACCEPTED; the Manual Product Acceptance Gate remains in its recorded state.


## 2026-10-24 — Runtime updater security review (VALIDATION PENDING)

The bounded security review found and patched two filesystem path-redirection cases: symlinked `.staging` and symlink/non-directory existing version targets. Regression tests were added but have not yet been run locally. Next gate: run `python -m unittest tests.test_runtime_update` from `backend/`, then continue with downloader redirect/deadline/streaming design and production trust-root/consent integration only after the focused suite passes. No runtime acquisition or generation was enabled. Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-10-24 — Runtime downloader transport slice (VALIDATION PENDING)

Added a standalone HTTPS-only package downloader with redirect refusal, finite timeout, exact-size bounded reads and optional Content-Length validation, plus focused tests. Next gate is local validation of downloader + updater + signed-manifest suites. Do not wire the downloader into acquisition until these pass and production trust-root/provenance and explicit consent integration are resolved. Runtime acquisition/generation remain disabled; Phase 25.7 stays OPEN / NOT ACCEPTED.

## 2026-10-31 — CU-01 — Chat Composer and Backend request-intent wiring

- Composer Computer Use state is now owned by AgentShell and controlled by AgentHome; the web-search toggle retains its prior local behavior.
- Provider-backed Chat sends the explicit `computer_use_enabled` boolean (default `false`) with the selected provider and conversation ID. The one-turn value is captured and reset after submission; new/opened conversations reset it as well.
- When the selected provider is Local and Computer Use is enabled, Chat refuses the send with an explanatory message. The Local inference path is intentionally not modified in CU-01.
- Backend rejects non-boolean values and requires exactly one selected provider when enabled. The flag is stored in RequestState and propagated through deferred TaskRunner execution. No proposal, approval, OS action, or Workspace execution path is invoked by this batch.
- Workspace non-regression is binding: this change adds a Chat request path only; no Workspace Computer Use runtime, adapter, policy, or execution code was changed.
- Source commits: `23b067ff9c05fc674fbabde8779f21a8476ef2e9`, `df5f98c31e9091646a8f221d6a2e275945d9bd1b`, `1f0a57093fef914576a402b7402434914eec6c35`, `2341dab6445b64a898639da041158c14c5736f63`, `b2f226278f933f5f69cda0f17ff213844501a39e`, `b1c58f824d18afbee9d98b26cda6852c47766435`, `fa73d95ba32843f28b1a4890e6838f8181bec095`, `1af590883ff0c06e6fc087afcdec5b50f47f3a96`, `f6d4b9703abb5f9ecd642af95df8278155f83ee5`, `557f29f1f1a0284853cbeb97ebb35f2898d50fff`, `223c9e36903e06b14d9996d43acfcd44a8d94582`.
- Local validation: NOT RUN. Focused Backend/Flutter tests, full suites, analyzer, macOS build and explicit Workspace Computer Use regression checks remain required. No PASS is claimed.
- Canonical contract: `docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md`; ADR-069 remains the architecture decision.

**CU-01 status:** SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING. Do not mark Computer Use Chat complete until focused and Workspace regression gates pass.


### CU-BD-04 update — user-selected file ingress (2026-11-03)

Source now includes explicit PNG/JPEG file selection in addition to selected-window capture. Backend enforces request/provider/model identity, MIME/signature and filename validation, streaming 8 MiB size bound, and opaque payload staging. Desktop sends the file only after a separate disclosure approval. Backend/Flutter regression tests are added but NOT RUN. GGUF and remote/WebView Providers remain unsupported; feature gates remain disabled.


## 2026-11-04 — ADR-073 Batch 6 full Backend regression rerun PASS (DEVELOPER-REPORTED)

The developer reran `python -m unittest discover -s tests -v` from `backend/`: **2,354 tests passed, 11 skipped, 0 failures/errors**. `python -m compileall agent api tests` and `git diff --check` also completed without reported errors. The stale image-era test assumptions were aligned with the text-only contract and retired screenshot modules without restoring media paths.

**Status:** Full Backend regression gate PASS based on developer-reported local evidence. This does not constitute full ADR-073/Batch 6 product acceptance. Flutter formatting follow-up, packaged macOS build/TCC permissions and live Local Ollama end-to-end validation remain outstanding. Keep Computer Use gates `enabled=False` and `execution_enabled=False`.


## 2026-11-04 — Desktop formatting discrepancy resolved

The developer ran `dart format lib/main.dart` from `desktop/` and reported **0 changed**. The supplied diff showed only the formatter line-wrap adjustment for the fallback backend startup error string. That exact formatting-only change is now on `main` in commit `c7b676fcf4250c63238bc6347d37f03eb70114db`. No runtime behavior changed.

The developer's local status also shows extensive modified/untracked `backend/data/` runtime/test artifacts. Preserve them; do not clean/reset or stage them wholesale. Remaining Batch 6 validation includes Flutter analyzer follow-up, packaged macOS/TCC checks and live Local Ollama E2E. Computer Use feature gates remain disabled.

## 2026-11-07 — ADR-075 Batch 2H Swift preflight build/invocation PASS (DEVELOPER-REPORTED; LIVE TCC OPEN)

- At checkout 80f283fda75940afe8fc1c71d78dccf0f4a8e062, developer reported successful swiftc -typecheck, direct Swift helper execution and Python wrapper execution.
- Both no-prompt invocations returned schema-valid JSON with accessibility_trusted=false and automation_status=not_checked. This is not evidence of granted Accessibility or Automation permission.
- Next: explicit opt-in Accessibility prompt, inspect responsible app identity in macOS System Settings, then rerun no-prompt diagnostic. Actual Automation operation and ADR-073 E2E remain open. Keep execution gate unset.

## 2026-11-09 — Batch 1B Backend foundation (PARTIAL / LOCAL VALIDATION PENDING)

Backend now derives a persistent Workspace UUID from its own workspace configuration and binds a deterministic effective ComputerUsePolicy fingerprint (policy fields + adapter platform/capability surface) into new Operation digests. Authenticated create/list/get/decision Operation routes are added beside the legacy per-Action API. Requested Action scope is checked against effective policy/capabilities; pending Operations are cancelled when an idle Computer Use session is completed. Regression tests were added but NOT RUN. Durable Action-ledger admission and Operation-level request/cancellation fencing remain open; B1B is not accepted. Keep Computer Use execution disabled/default-off.


## 2026-11-09 — B1B durable Action ledger and request fence (PARTIAL / VALIDATION PENDING)

The existing Operation store now supports sequential durable Action admission, per-Operation idempotency, digest/scope/count/deadline checks and trusted outcome recording. Dependent Actions require verified success; unknown outcomes and interrupted admissions fail closed. RequestStateManager now fences Operation Action admission against cancellation and supports exact-token release. Tests were added but NOT RUN. Public HTTP admission remains deferred until Backend ActionProtocol/policy/fresh-target validation can produce a trusted descriptor; executor integration and Operation terminal finalization remain open. Execution gate stays default-off.

 
## 2026-11-09 — B1B Operation terminal-success attestation (PARTIAL / VALIDATION PENDING)

The Operation store now has an internal success-finalization boundary that requires all ledger Actions to be durably verified successful and every canonical Operation success condition to be independently attested. The attestation is bound to the Operation digest and local evidence reference, persisted durably, validated on read and immutable/idempotent. Tests were added but NOT RUN. Trusted local verifier/executor integration, the descriptor builder, HTTP Action admission, request-scope release and integration/race coverage remain open. Execution Gate remains default-off.


## 2026-11-10 — ADR-076 Desktop Operation Card and single approval surface (FOCUSED VALIDATION PASS)

The Desktop Operation lifecycle client and conversation approval surface have passed focused developer-machine validation at checkout `313b9ac7b9da62713bd3506cbf3361970e54ba3d`: 62/62 focused Flutter tests passed (43 inference/parser, 11 conversation timeline/widget, 8 Operation lifecycle service). The approval widget regression now scrolls the single Operation-level Approve control into view before tapping. `flutter analyze` completed without errors and reported three pre-existing info-level lints in `native_inference_service.dart`; `git diff --check` completed without reported output.

**Status:** focused Desktop batch PASS. This does not close ADR-076 as a whole: Operation Action admission/execution orchestration, trusted dispatch/finalization integration, and broader Backend/macOS/TCC/end-to-end validation remain separate open work. No process-wide Execution Gate was introduced.


## 2026-11-11 — ADR-076 Batch 5 Extensible durable Action runtime (FOCUSED LOCAL VALIDATION PASS)

- **Status:** Batch 5 implementation and focused Backend validation complete. The spec-driven runtime resolves trusted adapter/verifier bindings, enforces authorization and target revalidation before dispatch, and records independently verified outcomes. The verifier-unavailable regression now reliably resolves the verifier at invocation time and preserves UNKNOWN/no-retry semantics.
- **Developer-reported validation:** 57 passed, 23 subtests passed across the five focused Backend suites on `232a12d168c9ff83ed397018ef4f5ac5da211ba7`; the isolated unavailable-verifier regression passed 1/1. See `docs/history/VALIDATION_LOG.md`.
- **Scope boundary:** production catalogue remains Launch/Focus only; no new Action is enabled and Batch 4 Native Input remains disconnected from durable Operation execution. Live native dispatch, TCC and product E2E remain Batch 7 gates.
- **Next ADR-076 batch:** Batch 6 — Session Orchestrator. Do not begin Batch 7 acceptance or infer it from this focused Backend validation.
- Preserve `backend/data/`; no runtime data artifacts were changed.

## 2026-10-02 — Phase 25.7.0.18 — Extractor profile PATCH persistence regression

- Real Desktop smoke reported: `Exception: Failed to update provider definition` while saving the newly calibrated profile.
- Repository inspection isolated a backend contract mismatch: the extractor emits `discovery: extractor_behavioral`, while the v2 normalizer accepted only `behavioral`. The PATCH request omits `provider_type`, so request validation takes the normalizer path and rejects the extractor marker before persistence.
- Updated the normalizer to accept and preserve both `behavioral` and `extractor_behavioral`; existing profile compatibility remains intact.
- Added a backend API regression test that PATCHes an extractor-native v2 profile and verifies persisted GET read-back.
- **Validation status: PENDING developer-machine execution.** No backend test pass is claimed here. Run the focused test and backend suite before retrying Desktop E2E.
- PR #289 remains Draft; the failed smoke is not accepted as successful calibration.

Status: **FIX IMPLEMENTED — LOCAL BACKEND VALIDATION AND DESKTOP RETEST REQUIRED.**
---

## 2026-10-02 — Phase 25.7.0.18 — Calibration contract compatibility regression coverage

- Repository inspection found the bridge calibration predicate had been changed to accept only `extractor_behavioral`, while the canonical Provider Interaction Contract and existing persisted v2 profiles use `behavioral`.
- Commit `41f8d0403db4bdf41bcdbe4c45b1ca26f62476bc` restores compatibility with both discovery markers without changing the extractor-native source of truth.
- Added a focused regression test proving `extractor_behavioral` profiles are recognized, while retaining the legacy `behavioral` profile test in commit `ed4080ba251adf7b2076ddd34d1ef3de38b1b5e6`.
- Developer-machine validation reported by the user after fast-forwarding to branch HEAD `76278e9583bd7933714154be0077c26d2d8470cf`:
  - `flutter analyze`: **PASS — No issues found**.
  - `flutter test test/services/webview_bridge_service_machine_response_test.dart`: **PASS — all tests passed**.
  - `flutter test`: **PASS — all tests passed**.
  - `git diff --check` was invoked from `desktop/`, so this verifies the Desktop subtree only; repository-root diff check remains to be run.
- Real arbitrary-provider Desktop smoke remains pending. Keep PR #289 in Draft until that acceptance gate passes.

Status: **LOCAL DESKTOP ANALYSIS + TESTS PASS — REAL DESKTOP SMOKE AND ROOT DIFF CHECK PENDING**.
---

## 2026-10-02 — Phase 25.7.0.18 — Developer-machine analyzer blocker and correction

- Developer-machine evidence reported by the user after fetching PR #289 head:
  - First dependency resolution attempt failed with Pub authentication HTTP 403; a subsequent `flutter analyze` resolved dependencies successfully.
  - `flutter analyze` then reported a Dart syntax error at `desktop/lib/services/web_interaction_extractor_service.dart:185` (`Expected to find ','` / excess positional argument), plus analyzer lint diagnostics in the same file.
- Corrected the malformed JavaScript cleanup expression and converted Dart string concatenation to interpolation in the affected paths.
- Restored the escaped JavaScript whitespace regex so the runtime script retains its intended `/\\s+/g` expression.
- Correction commits: `530cd5eba24cb1370ce81d71d5a09be9c5eba2f7`, `49133f547cf6ee284da4b1b326f95abbd2c2b626`.
- No validation pass is claimed for these corrections yet. Developer-machine `flutter analyze`, focused tests, and real arbitrary-provider Desktop smoke must be rerun at the latest branch head.

Status: **FIX APPLIED — REVALIDATION REQUIRED; PR remains DRAFT.**

## 2026-10-02 — Phase 25.7.0.18 — Vendor-SDK exclusion and bounded response selector hardening

- Repository-wide code search on the current branch found no `anthropic`, OpenAI SDK, or Google Generative AI SDK references.
- Backend dependency policy is unchanged: internal FastAPI/Starlette/Pydantic/Uvicorn ecosystem packages remain permitted; vendor model SDKs are not runtime dependencies of this feature.
- The supplied prototype's `vision.py` / Anthropic path remains reference-only and is not copied into MYAGENT.
- Hardened calibration profile generation so a response node without `role`, `aria-live`, or `aria-label` no longer falls back to a bare tag selector such as `article`; calibration now fails closed instead of persisting an overly broad response selector.
- Response attribute values are serialized with `jsonEncode` before selector construction.
- PR #289 CI at the previous head showed a new Desktop analyze failure, while the base commit's Desktop CI was green. The exact analyzer diagnostic was not available from the connector output; local developer-machine validation remains required before acceptance.
- Backend CI failures observed on the PR head are pre-existing relative to base `64da313391a5c367e1529bcc2ac0125d174ac771` and are unrelated to this extractor change.

Status: **IMPLEMENTATION CONTINUES — vendor dependency excluded; response selector hardened; Desktop validation still pending.**

## 2026-10-02 — Phase 25.7.0.18 — Web Interaction Extractor dependency audit and integration start

- Audited the supplied `web_interaction` prototype before adoption.
- `extractor.js` itself has no external imports, network fetches, Playwright dependency, or vendor SDK dependency; it is executable browser JavaScript.
- The prototype wrapper is **not dependency-free**: `requirements.txt` declares FastAPI, Uvicorn, Playwright, Pydantic and Anthropic, and `vision.py` imports Anthropic. Those dependencies are intentionally not introduced into MYAGENT Desktop runtime.
- The prototype's standalone Playwright browser architecture is also not adopted because MYAGENT must operate in the user's existing authenticated Flutter WebView session.
- Implementation started on branch `phase25-batch25-7-0-18-web-interaction-extractor-2026-10-02`:
  - bundled `desktop/assets/web_interaction/extractor.js`;
  - added `WebInteractionExtractorService` using the live `WebViewController`;
  - replaced the bridge's calibration dependency on the previous discovery service;
  - preserved fail-closed Interaction Profile v2 semantics and provider-neutral discovery.
- No local `flutter analyze`/test result is claimed in this environment. Real Desktop smoke is pending.

Status: **IMPLEMENTED — dependency boundary verified; local validation and real Desktop smoke pending.**

## 2026-10-02 — Phase 25.7.0.17 — Dart interpolation compile failure and correction

Developer-machine validation evidence reported by the user at head `a59721e6fb15d6061a95509ddecbd7ad568c4526`:
- `flutter analyze`: **FAIL** — two `missing_identifier` errors in `desktop/lib/services/web_interaction_discovery_service.dart` at lines 161–162.
- Focused Flutter tests: **BLOCKED** — all five test files failed to compile because JavaScript regex end anchors (`$`) inside Dart's interpolated triple-quoted script were not escaped for Dart.
- Root cause: Dart interpreted the JavaScript regex end-anchor dollar signs as interpolation syntax.
- Correction committed in `b11ac6c905e95aef4a55fd126a20a3103f8af79b`: escaped the two end-anchor dollar signs in the Dart source so the generated JavaScript retains its regex semantics.
- Validation at the corrected head is **PENDING**. Do not treat the earlier compile failure as resolved until local `flutter analyze` and the focused tests pass.
- Real arbitrary-provider Desktop smoke remains pending; PR #288 remains **DRAFT / NOT VALIDATED**.

Status: **FIX APPLIED — LOCAL REVALIDATION REQUIRED.**

## Follow-up — reject stale response text during automated requests

- Added a runtime guard: if a configured response candidate of at least 12 normalized characters already appears in the pre-submit full-page baseline, the candidate is rejected as stale.
- Added a focused regression test for the observed `You said: Say hello` false positive.
- This prevents the observer from accepting the old response as the new capability-probe result; it does not claim the Provider successfully submitted the prompt.
- Developer-machine `flutter analyze` and focused tests remain pending at the current head.


## 2026-10-02 — Phase 25.7.0.17 — Real smoke exposed stale selector and response-transition false positive

- Developer-machine real Desktop smoke reached the automated capability probe.
- Provider `openaifx`: the probe text was injected and configured click strategy reported a target, but response observation returned an existing 19-character response (`You said: Say hello`) rather than evidence of a fresh answer. This run does **not** prove successful submission.
- Claude WebView: configured selector `[id="_r_6k_"]` was no longer found, resulting in `configured_submit_not_found`.
- Applied code changes:
  - stable semantic selector attributes now take priority over element IDs;
  - common generated React IDs such as `_r_6k_` are rejected as calibration selectors;
  - calibration snapshots response-node text before the observed submit action;
  - response calibration requires a new eligible response node or changed text in a pre-existing response node;
  - unrelated attribute-only mutations no longer count as response evidence.
- Added focused test assertions for stable-selector and fresh-response safeguards.
- These code changes have **not** yet been validated on the developer machine; the previous 26/26 result applies to the prior head only.
- Real arbitrary-provider smoke remains pending.

Status: **FAIL — previous smoke exposed false-positive calibration/submission evidence; corrective code committed, validation and repeat smoke pending.**

## 2026-10-02 — Phase 25.7.0.17 — Desktop validation PASS after WebKit hardening

- Developer-machine `flutter analyze`: **PASS — No issues found**.
- Focused Desktop tests: **26/26 PASS**.
- Validation ran after `git pull --ff-only` at branch head `2367e0a21fb7696f0ec52777f17e331c936a6133`.
- The WebKit calibration hardening remains in place; the prior lint blocker is resolved.
- Real arbitrary-provider Desktop smoke must now be repeated against this validated head.

Status: **PASS — Desktop focused validation complete; real arbitrary-provider Desktop smoke remains the only acceptance gate.**

## 2026-10-02 — Phase 25.7.0.17 — Calibration script lint correction

- Developer-machine `flutter analyze` after WebKit hardening reported one remaining `unnecessary_string_escapes` diagnostic in the generated calibration script.
- Corrected the JavaScript whitespace normalization to construct the `\\s+` expression at runtime, avoiding Dart string escape semantics while preserving JavaScript behavior.
- Focused Desktop tests remain **26/26 PASS** from the same developer-machine run; `flutter analyze` must be rerun at the new head.
- Real arbitrary-provider Desktop smoke remains blocked until the new Desktop validation is green.

Status: **VALIDATION PENDING — one lint correction applied; smoke remains pending.**
## 2026-10-02 — Phase 25.7.0.17 — Real Desktop smoke calibration-start failure

- Developer-machine real Desktop smoke attempted with the existing Web Provider WebViews.
- WebView navigation completed, but behavioral calibration failed at `runJavaScript` with:
  `PlatformException(FWFEvaluateJavaScriptError, Failed evaluating JavaScript., Instance of 'NSError', null)`.
- The failure occurred before user interaction was observed, so no calibration profile was generated and no automated second request could be accepted.
- This is a **runtime calibration bootstrap failure**, not evidence of a vendor-specific interaction mismatch.
- Follow-up hardening commit replaces the calibration bootstrap script with a more WebKit-conservative implementation, uses `document.body || document.documentElement`, removes unnecessary DOM API assumptions, and exposes runtime error state.
- Internal validation of the generated script: syntax PASS and initial execution against a mock DOM PASS.
- Developer-machine `flutter analyze` / focused tests must be rerun after the hardening commit.
- Real arbitrary-provider Desktop smoke remains pending.

Status: **SMOKE BLOCKED — calibration bootstrap failure fixed in code; developer-machine rerun pending.**

## 2026-10-01 — Phase 25.7.0.17 — Revised Desktop focused validation PASS

- Developer-machine `flutter analyze`: **PASS — No issues found**.
- Focused Desktop tests: **26/26 PASS**.
- Included:
  - `test/screens/provider_panel_lifecycle_test.dart`
  - `test/services/web_interaction_discovery_service_test.dart`
  - `test/services/webview_bridge_service_submit_strategy_test.dart`
  - `test/services/webview_bridge_service_machine_response_test.dart`
  - `test/webviews/ai_webview_manager_test.dart`
- Validation was run after `git pull --ff-only` at the corrected head following commit `7610d3ceb77f9534bc4390555a3ebd5763f50125`.
- Previous calibration-script lint and session-key test failures are resolved.
- Backend focused validation on the same revised architecture remains **33/33 PASS**; compileall and diff checks are already recorded as PASS.
- Real arbitrary-provider Desktop smoke remains the only outstanding acceptance gate.

Status: **PASS — revised Desktop focused validation complete; Batch 25.7.0.17 remains open pending real arbitrary-provider Desktop smoke.**

## 2026-10-01 — Phase 25.7.0.17 — Revised Desktop validation blocker fixes

- Developer-machine backend focused suite on behavioral-calibration architecture: **33/33 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- Baseline-to-HEAD diff check: **PASS**.
- Revised Desktop `flutter analyze` initially exposed 6 issues.
- Corrective commits removed the obsolete `authenticated` call, removed an unused lifecycle helper, eliminated unnecessary Dart string escapes in the calibration script, and preserved provider configuration propagation.
- Desktop analyze/tests must be rerun on the developer machine against the latest head.
- Real arbitrary-provider Desktop smoke remains pending.

Status: **IMPLEMENTED — BACKEND PASS / DESKTOP RERUN PENDING / REAL SMOKE PENDING.**

## 2026-10-01 — Phase 25.7.0.17 — Behavioral calibration implementation validation reset

- Previous backend/Desktop PASS evidence is **superseded** because the interaction architecture was revised.
- New implementation adds behavioral WebView calibration, generated version-2 interaction profiles, fail-closed pre-calibration sending, and removes the internal login gate.
- No local validation is claimed yet for this revised implementation.
- Required commands must be rerun on the developer machine after `git pull --ff-only`.
- Final acceptance still requires a real Desktop smoke with a completely arbitrary, non-vendor-named Web Provider where the user sends the calibration message manually inside the WebView.

Status: **IMPLEMENTED — VALIDATION PENDING / PR remains DRAFT.**


## 2026-10-01 — Phase 25.7.0.17 — Backend focused validation PASS

- Developer-machine focused backend suite:
  `python -m unittest tests.test_dynamic_provider_runtime tests.test_provider_definition_api tests.test_provider_capability_discovery`
  - **31/31 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**; no errors reported.
- `git diff phase25-batch25-7-0-12-baseline-delta-response-observation-2026-10-01...HEAD --check`: **PASS**; no errors reported.
- The only emitted diagnostic was the pre-existing Python `datetime.utcnow()` deprecation warning in `backend/agent/providers/core/provider_connection.py`; it did not fail the suite or any acceptance gate.
- Remaining acceptance gate: **Real Desktop smoke using a completely arbitrary, non-vendor-named Provider ID/domain driven only by `ProviderDefinition.configuration.web_interaction`**.

Status: **PASS — backend focused validation and repository integrity checks complete; Batch 25.7.0.17 remains open only for the required real arbitrary-provider Desktop smoke.**

## 2026-10-01 — Phase 25.7.0.17 — Desktop focused validation PASS

- Branch: `phase25-batch25-7-0-17-true-dynamic-provider-adapters-2026-10-01`.
- `git pull --ff-only`: **PASS**; branch fast-forwarded to `ffe65cb40ee2e81f140dcf5d037a5bb975ddc270`.
- `flutter analyze`: **PASS — No issues found**.
- Focused Desktop tests: **22/22 PASS**.
- Covered:
  - `test/screens/provider_panel_lifecycle_test.dart`
  - `test/services/webview_bridge_service_submit_strategy_test.dart`
  - `test/services/webview_bridge_service_machine_response_test.dart`
  - `test/webviews/ai_webview_manager_test.dart`
- The validation confirms the current generic Desktop test contract is synchronized with `interactionConfiguration` and the declarative provider-neutral Web interaction runtime.
- Real Desktop smoke remains pending.
- Backend focused validation, compile/diff checks remain pending for final Batch acceptance.

Status: **PASS — Desktop focused validation complete; Batch 25.7.0.17 remains open pending backend validation and real arbitrary-provider smoke.**

## 2026-10-01 — Phase 25.7.0.13 — Provider Capability Profile Lifecycle Initialization

- Branch: `phase25-batch25-7-0-12-baseline-delta-response-observation-2026-10-01`.
- Focused backend validation: **16/16 PASS** (tests.test_provider_capability_discovery, tests.test_provider_definition_api).
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS** after removal of the two historical trailing-whitespace lines in commit `9a183ce358b9ef44ce78f97d89e6cdc970a7987f`.
- `git diff main...HEAD --check`: **PASS**.
- Implementation commits: `83b82b157325bec07000520cdcbe33c5cd754bbd`, `d8eff9b36b5a8a4152343ae596f2c886c112439d`.
- Capability lifecycle now materializes a durable profile immediately, schedules non-blocking discovery, re-triggers after authenticated Web runtime registration, and preserves an existing non-empty profile across transient empty discovery retries.

Status: **PASS — Batch 25.7.0.13 locally validated and documentation-closed.**

## 2026-10-01 — Phase 25.7.x — Real Desktop Capability Discovery Acceptance

- Branch: `phase25-batch25-7-0-12-baseline-delta-response-observation-2026-10-01`.
- Validated head: `9d7b62be894792c915a8cbf6aff716824d595277`.
- `flutter test`: **192/192 PASS**.
- `flutter analyze`: **PASS — No issues found**.
- `git diff --check`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- Real Desktop macOS E2E: **PASS**.
- Submit resolver: nearby non-semantic control rejected; semantic send control scored 60 and `discovered-submit-control` was selected.
- Response observer: actual machine-readable capability JSON reached 3/3 stable samples and emitted `EXECUTION COMPLETED EVENT SENT`.
- Capability discovery API persisted **14** evidence records and the subsequent profile read returned the same non-empty capability profile.
- The separate Issue #277 full Project E2E acceptance remains open.

Status: **PASS — Phase 25.7.x real Desktop capability discovery acceptance closed.**

## 2026-10-01 — Phase 25.7.0.6 — Behavioral Submit Discovery Rework

- Branch: phase25-reconciliation-2026-09-29.
- Repository structural validation: PASS — production resolver contains generic behavioral candidate discovery and no provider/vendor-specific identifiers.
- Test-source validation: PASS — submit strategy regression coverage asserts the behavioral discovery markers and rejects provider-specific identifiers.
- Local Flutter/Dart execution: NOT RUN in this environment.
- Real Desktop E2E: NOT RUN in this environment.

Status: IMPLEMENTED — local runtime validation and real Desktop E2E evidence pending.

## 2026-10-01 — Phase 25.7.0.6 — Dynamic Provider UI Interaction Discovery & Safe Activation — Local Validation

- Branch: `phase25-reconciliation-2026-09-29`.
- Dedicated submit-strategy tests: **2/2 PASS**.
- Full Flutter test suite: **187/187 PASS**.
- `flutter analyze`: **PASS — No issues found**.
- `dart format` on the two Phase 25.7.0.6 Desktop files: **PASS**.
- Validation confirms the generic submit-strategy contract is syntactically valid and provider-neutral after the resolver hardening and regression-test correction.
- Real Claude Desktop E2E is **not yet revalidated** after the latest implementation; AC-10 remains open.

Status: **PASS — local validation complete; Batch 25.7.0.6 remains open pending real Claude Desktop E2E and capability-evidence persistence confirmation.**

## 2026-09-30 — Phase 25.7.x AC-3 — Trusted Official Metadata Adapter — Local Validation

- Scope: bounded official-source capability metadata adapter associated explicitly with a Provider definition.
- Implementation: `backend/agent/providers/official_metadata.py`.
- Integration: `CapabilityDiscovery` consumes the adapter before the controlled runtime probe; production `AgentContainer` wires the adapter explicitly.
- Local focused validation: **51/51 PASS** across capability discovery, provider-definition API, provider persistence, dynamic routing/runtime, routing integration and production execution application.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- The 51-test suite includes trusted official metadata identity/domain/provenance tests, persistence/reload tests, production durable-profile loading and the provider-definition lifecycle regression fixed in commit `ccefe8166ddf9eae821c39e9d0a8172af90c2014`.
- Working tree contains pre-existing/runtime-generated request artifacts plus provider capability/provider data and unrelated Desktop files; these were not reset or included in the capability-discovery milestone.
- No vendor capability map, arbitrary crawling/scraping, Workspace mutation, scheduler or execution authority introduced.

Status: **PASS — AC-3 locally validated; Batch 25.7.x implementation remains open pending the remaining readiness/acceptance gates.**

## 2026-09-29 — Phase 25 Reconciliation Batch R1 — Generic Project Production Composition

- Branch: `phase25-reconciliation-2026-09-29`.
- Local focused validation: **50/50 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- R1 reconciles generic Project orchestration with the provider-runtime baseline while retaining `ProjectExecutionLoop` as the sole Project execution authority and ActionProtocol → ActionValidator → ActionExecutor as the Workspace mutation boundary.
- Validation covered generic intent, planning, materialization, routing, execution composition, production execution application/recovery, TaskRunner composition and R1 authority-reconciliation tests.
- Developer-machine validation is the acceptance evidence; GitHub Actions is not used as acceptance evidence.
- Final working-tree cleanup remains pending removal of test-generated request artifacts before the documentation-closure commit.

Status: **PASS — R1 locally validated; documentation closure in progress.**

## 2026-09-29 — Phase 25.6 — Domain Admission Independence

- Status: **PASS — CLOSED — LOCALLY VALIDATED**
- Evidence: 54 tests passed; compileall PASS; diff checks PASS; clean tree.
- Scope: removed domain-specific recognizer dependency from generic Project production admission.
- Canonical path: Phase25IntentResolutionBoundary → ProviderProjectPlanningAdapter.

## 2026-09-29 — Phase 25 Batch 25.5: Generic Project Execution Composition

- Developer-machine validation: **91/91 PASS**.
- `python -m compileall agent tests`: PASS.
- `git diff --check`: PASS.
- `git diff main...HEAD --check`: PASS.
- Working tree: clean.
- Validation: `docs/history/PHASE25_BATCH25_5_VALIDATION_2026-09-29.md`.
- Status: **PASS — Batch 25.5 validated locally; implementation/documentation ready for merge.**

## 2026-09-29 — Phase 25 Batch 25.4 — Capability / Modality-aware Task Routing — PASS

- Branch: `phase25-batch25-4-capability-modality-routing`.
- Validated implementation/test head: `e235b8e539ed62b5e532393d8f268f597989ed8f`.
- Local focused + relevant routing/provider/Project execution validation: **91/91 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- `git status --short`: **clean**.
- Acceptance covers capability matching, modality matching, availability/rate-limit handling, bounded compatible failover, deterministic assignment/audit evidence, exact identity continuity and routing/execution separation.
- No second routing authority, scheduler, executor, ProjectExecutionLoop, ActionExecutor path or Workspace mutation authority introduced.
- Validation was performed locally on the developer machine; GitHub Actions is not acceptance evidence.
- History: `docs/history/PHASE25_BATCH25_4_VALIDATION_2026-09-29.md`.
- **Status: PASS — Batch 25.4 CLOSED.**

## 2026-09-29 — Phase 25.2 Reconciliation / Batch 25.3 Definition

- Repository reconciliation confirmed Batch 25.2 is implemented through the combined 25.2A + 25.2B slices.
- PR #264 (25.2A) and PR #265 (25.2B) are merged to main.
- 25.2A local evidence: 48/48 PASS; compileall PASS; diff checks PASS; clean working tree.
- 25.2B local evidence: 50/50 PASS; compileall PASS; diff checks PASS; clean working tree.
- No new local test run was claimed by this documentation-only reconciliation; the evidence above is the developer-machine evidence already recorded in the canonical batch validation documents.
- Batch 25.3 Issue #266 and definition were created with a bounded durable materialization/control-plane scope.
- Batch 25.3 acceptance remains pending implementation and developer-machine validation.

Status: **RECONCILED — Batch 25.3 READY TO START**

## 2026-09-29 — Phase 25 Batch 25.1B — Live Admission Closure

- Branch: `phase25-batch25-1b-live-admission-closure`.
## 2026-09-29 — Phase 25 Reconciliation R1 — Baseline Regression Correction & ExecutionEngine Provider/NLU Routing

- Scope: bounded regression cleanup discovered during Phase 25 reconciliation.
- Corrected the ExecutionEngine semantic/NLU routing so provider selection does not implicitly force an already-resolved executable semantic intent through `ProviderBridge.execute()`.
- Preserved the canonical execution boundary: Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace.
- Updated Phase 21 async test fixtures to use the canonical `evaluate_async()` contract.
- Updated Phase 23 production acceptance fixtures to explicitly select `LegacyProjectExecutionCompatibilityAdapter` where those tests exercise legacy execution compatibility.
- Updated RequestWorker engine-failure expectation to match the canonical response contract including `status=failed`.

Local validation evidence:
- ExecutionEngine regression suite: **36/36 PASS**.
- Full backend baseline: **1499/1499 PASS; 4 skipped**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- Generated test request artifacts were removed/restored after validation.
- Working tree contains only the five intended source/test modifications.

Architecture/contract status:
- No new execution authority introduced.
- No new Provider mutation authority introduced.
- No new ProjectExecutionLoop introduced.
- No new Workspace mutation boundary introduced.
- No ADR or protocol change required; implementation now conforms to the existing Provider trust boundary and canonical Action execution contract.

Validated implementation commit: `3ec956c936139d27d9962a1e18b183190702af7a`.

Status: **PASS — regression correction validated locally; implementation commit recorded.**

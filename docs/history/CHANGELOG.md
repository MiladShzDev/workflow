## 2026-10-02 — Phase 25.7.0.18 — Extractor profile persistence fix

- Fixed the Backend v2 interaction-profile validator to accept and preserve both legacy `behavioral` and new `extractor_behavioral` discovery markers.
- Added a regression test for PATCH persistence and GET read-back of an extractor-native profile.
- Trigger: real Desktop smoke returned `Exception: Failed to update provider definition` while persisting calibration.
- Backend local validation and the follow-up Desktop E2E are **pending**; no pass is claimed. PR #289 remains Draft.
---
## 2026-10-02 — Phase 25.7.0.18 — Extractor calibration compatibility

- Restored backward compatibility for version-2 interaction profiles using either `behavioral` or `extractor_behavioral` discovery markers; the new extractor remains the source of newly generated profiles.
- Added a focused test for extractor-native calibration while preserving regression coverage for existing behavioral profiles.
- Developer-machine validation at head `76278e9583bd7933714154be0077c26d2d8470cf`: `flutter analyze` PASS; focused `webview_bridge_service_machine_response_test.dart` PASS; full `flutter test` PASS.
- Real arbitrary-provider Desktop smoke and repository-root `git diff --check` remain pending. PR #289 remains Draft until real smoke acceptance.

Status: **LOCAL DESKTOP VALIDATION PASS — REAL DESKTOP SMOKE PENDING**
---

## 2026-10-01 — Phase 25.7.0.13 Provider Capability Profile Lifecycle Initialization

- Fixed the dynamic Provider lifecycle gap where capability discovery could run before a new Web Provider runtime was connected and leave a durable empty profile without a later retry.
- Enabled immediate durable profile initialization, non-blocking bounded discovery scheduling, authenticated runtime re-triggering, and empty-retry preservation of the last valid profile.
- Issue: #283.
- Focused developer-machine validation: **16/16 PASS**; `python -m compileall agent tests`: **PASS**.
- Initial diff-check failure was isolated to two trailing-whitespace lines in the historical Phase 25.7 validation record; corrected in `9a183ce358b9ef44ce78f97d89e6cdc970a7987f`.
- Final `git diff --check` / `git diff main...HEAD --check`: **PASS** after documentation cleanup.
- Batch #283 is documentation-closed.

---

## 2026-10-01 — Future Phase Registry: Cross-Platform + UI/UX

- Reserved **Phase 26 — Cross-Platform Product Architecture & macOS/Windows Parity** as the project-wide cross-platform audit/implementation phase.
- Reserved **Phase 27 — Product UI/UX Excellence & Visual Experience**, consolidating the previously defined Phase 19 / Phase 21 UI/UX workstream.
- Activation order is Phase 25 closure → Phase 26 → Phase 27.
- Neither reserved phase changes the active Phase 25 acceptance gate.
- Phase definitions are recorded in docs/roadmap/PHASE26_CROSS_PLATFORM_PRODUCT_ARCHITECTURE.md and docs/roadmap/PHASE27_UI_UX_PRODUCT_EXCELLENCE.md.

## 2026-10-01 — Phase 25.7.x — Real Desktop Capability Discovery Accepted

- Closed the bounded real Desktop capability-discovery acceptance after a developer-machine macOS E2E.
- Generic composer discovery succeeded without provider-specific selectors.
- Evidence-ranked submit discovery rejected an arbitrary nearby control and selected the semantic send control at score 60 via `discovered-submit-control`.
- Provider response observation reached the actual capability probe JSON at 3/3 stability and emitted the completion event.
- Persisted Claude capability evidence contains **14** evidence records; a subsequent profile read returned the same non-empty profile.
- Root cause resolved for the acceptance path: Provider WebViews now preserve a real 1280×900 responsive viewport while remaining off-canvas and non-interactive.
- Local Desktop validation: **192/192 tests PASS; flutter analyze PASS; diff checks PASS**.
- This does not close the separate full Project E2E acceptance in Issue #277.

## 2026-10-01 — Phase 25.7.0.6 — Behavioral Submit Discovery Implemented

- Reworked Desktop WebView submit discovery so the final generic control is selected from DOM behavior: form association, composer proximity, disabled→enabled transition, actionable control shape and generic submit semantics.
- Provider/vendor names, provider-specific selectors and icon identities are not used by the submit resolver.
- Existing safe fallback order remains: native submit → discovered nearby/actionable control → enabled-after-input transition → form submit → Enter key.
- Submit and response observation remain in the same WebViewBridgeService.send() lifecycle; successful dispatch is followed by submit-result verification and stable response observation.
- Real developer-machine Desktop E2E has not been executed in this environment; that evidence remains the acceptance gate.

## 2026-09-30 — Phase 25.7.x: Capability Discovery & Routing Readiness — AC-3 Validated

- Implemented and locally validated the bounded `TrustedOfficialMetadataAdapter` for explicit Provider identity/domain-bound official metadata.
- `CapabilityDiscovery` and production `AgentContainer` now use the adapter as a trusted, bounded evidence ingress before controlled runtime probing.
- Local validation: **51/51 PASS** across discovery, provider-definition lifecycle, persistence, dynamic routing/runtime, routing integration and production execution application.
- `python -m compileall agent tests`, `git diff --check` and `git diff main...HEAD --check`: **PASS**.
- Fixed the provider-definition API composition regression in `ccefe8166ddf9eae821c39e9d0a8172af90c2014` so API-owned provider definitions are passed directly into discovery without an implicit second-registry lookup.
- Pre-existing/runtime-generated request artifacts, provider data and unrelated Desktop changes remain outside this milestone.
- Batch 25.7.x remains open for the remaining routing-readiness gate; Batch 25.7 Real Desktop E2E and Phase 25 remain OPEN.

## 2026-09-29 — Phase 25.7: Real Desktop E2E & Product Acceptance — Started

- Defined Issue #277 and the real developer-machine Desktop acceptance boundary.
- Required an unprefixed generic PROJECT request to traverse intent resolution, provider planning, durable materialization, routing, the existing ProjectExecutionLoop, canonical Action mutation, Workspace and verification.
- Defined exact local evidence requirements and preserved the rule that Phase 26 remains undefined until Phase 25 closes.

## 2026-09-29 — Phase 25.6: Domain-specific Admission Dependency Removed — Closed

- Removed the Flutter/Android Studio/counter recognizer from generic Project production admission.
- Preserved explicit legacy project/mission compatibility and provider-backed generic semantic admission.
- Local validation: 54 tests passed; compileall, diff checks and clean tree passed.

## 2026-09-29 — Phase 25 Batch 25.5: Generic Project Execution Composition — Closed

- Added `GenericProjectExecutionComposition` as the bounded durable generic Project → existing `ProjectExecutionLoop` composition seam.
- Preserved exact Project/Workspace/Plan identity and explicit `ProjectExecutableOperationBinding` admission.
- Reused existing Task routing, execution-state, verification, recovery, replan and revision authorities.
- Added focused acceptance coverage for successful execution, terminal re-entry protection, identity mismatch and missing durable Project.
- Local validation: **91/91 PASS; compileall PASS; diff checks PASS; clean working tree**.
- Validation history: `docs/history/PHASE25_BATCH25_5_VALIDATION_2026-09-29.md`.
- Batch 25.5 is **CLOSED — LOCALLY VALIDATED**; Batch 25.6 is next.

## 2026-09-29 — Phase 25.4: Capability / Modality-aware Task Routing — Closed

- Closed Batch 25.4 after developer-machine validation.
- PR #269 adds the generic Project-plan-to-existing-routing composition seam without introducing a second routing authority.
- Existing `TaskRouter`, `ProviderRoutingCoordinator`, `ProviderHealthTracker`, `ProviderQuotaTracker` and `ProjectTaskCapabilityRoutingBoundary` remain authoritative.
- Local validation: **91/91 PASS; compileall PASS; git diff checks PASS; working tree clean**.
- Validation record: `docs/history/PHASE25_BATCH25_4_VALIDATION_2026-09-29.md`.
- Batch 25.5 — Generic Project Execution Composition — is the next bounded Phase 25 slice.

## 2026-09-29 — Phase 25.3: Generic Project Materialization — Closed

- Closed Batch 25.3 after developer-machine validation.
- PR #268 merged to `main` at `85167d3c4d75349aab1bae76fa51d70fd5d25c45`.
- Added canonical Project control-plane materialization through existing `ProjectManager` persistence.
- Added exact identity preservation, idempotent retry, conflict-safe rejection and durable reload/reconstruction.
- Focused validation: **5/5 PASS**; Project lifecycle/preparation/restart-resume regressions: **36/36 PASS**; compileall and diff checks PASS; working tree clean.
- Validation record: `docs/history/PHASE25_BATCH25_3_VALIDATION_2026-09-29.md`.
- Batch 25.4 is the next bounded slice: Capability / Modality-aware Task Routing Integration (Issue #269).

## 2026-09-29 — Phase 25.2 Reconciliation / Batch 25.3 Definition

- Reconciled Phase 25.2 closure after merging provider-backed planning slices 25.2A and 25.2B.
- Confirmed PR #264 and PR #265 are merged to main.
- Defined Batch 25.3 — Generic Project Materialization & Durable Control Plane under Issue #266.
- Established the Batch 25.3 boundary and acceptance requirements without changing implementation authority.

## 2026-09-29 — Phase 25 Batch 25.1A: Canonical Five-Class Intent Resolution — Local Validation PASS

- Implemented the bounded Phase 25 five-class intent boundary: PROJECT / TASK / CHAT / QUESTION / AMBIGUOUS.
- Added provider `intent_class` / evidence normalization and fail-closed confidence handling at the Phase 25 admission boundary.
- Removed the legacy Flutter/Android Studio/counter recognizer as a prerequisite for generic unprefixed Project admission.
- Preserved explicit `project:` / `mission:` compatibility and existing downstream authorities.
- Added focused Batch 25.1A acceptance coverage.
- Developer-machine validation on `c2cfe9594bd412e0bce7d38d5a6b2c59751d010a`: **20/20 PASS; compileall PASS; git diff checks PASS; clean working tree**.
- Validation evidence: `docs/history/PHASE25_BATCH25_1A_VALIDATION_2026-09-29.md`.
- Batch 25.1 remains open until its canonical closure evidence is finalized; Phase 25 remains open.

## 2026-09-29 — Phase 25 Final Acceptance Audit — BLOCKED

## 2026-09-29 — Phase 25 Reconciliation R1 — Regression Correction Validated

- Corrected ExecutionEngine routing so explicit Provider selection may participate in semantic/NLU interpretation without implicitly routing an already-resolved executable intent through ProviderBridge execution.
- Preserved canonical ActionProtocol → ActionValidator → ActionExecutor → Workspace mutation flow.
- Synchronized affected legacy/async test fixtures with the current production contracts.
- Local validation: **36/36 ExecutionEngine regression tests PASS; 1499/1499 full backend tests PASS; 4 skipped; compileall PASS; diff checks PASS**.
- Phase 25 remains **OPEN** pending the required real unprefixed Desktop PROJECT E2E acceptance of Batch 25.7.

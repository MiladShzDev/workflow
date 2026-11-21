# Native Inference — End-to-End Delivery Plan

**Status:** Design baseline; implementation and release gates remain open.  
**Owner of final product acceptance:** developer, through the packaged Desktop UI.

## Product outcome

The supported MyAgent path must let a user install the Desktop application, open a Local AI / Runtime & Models screen, and have the app detect host capabilities, present compatible runtime/model choices, request approval for exact artifacts, acquire and verify them, validate real inference, and enable the existing provider route. The user must not need to manually install llama.cpp, find GGUF files, edit environment variables, or use a terminal for the supported product path.

This is a target, not a claim about current implementation. Current source has separate primitives for inspection/planning, a llama.cpp CLI adapter, signed runtime-manifest verification, bounded downloads, and consent-gated staging/activation. They are not yet a complete UI-connected lifecycle.

## Ownership and boundaries

- **Flutter Desktop:** status/setup UI, explicit candidate review and consent, progress, cancellation, retry, actionable errors.
- **Backend supervisor:** a macOS source implementation exists in desktop/lib/services/backend_supervisor.dart, desktop/lib/main.dart, and desktop/macos/Runner/AppDelegate.swift; it performs health/readiness checks, launches the packaged backend, resolves the macOS Application Support root, and injects MYAGENT_APP_STATE_ROOT / MYAGENT_MANAGED_RUNTIME_ROOT. Local tests, packaged lifecycle validation, UI behavior on startup failure, and Windows support remain unaccepted/open.
- **FastAPI:** validates trusted manifests and candidates, manages replay state, plans resources, stages/activates runtime, health-checks, manages model lifecycle and inference, emits stable error codes.
- **Release configuration:** owns trust roots, trust-domain ID, manifest endpoint/allowlist, artifact provenance and signing. Do not invent production keys or endpoints.
- **Model catalog:** separate from runtime package catalog. It must include immutable model identity/revision, format/compatibility, size/digest, license/attribution, provenance and resource guidance. Runtime trust does not automatically authenticate model metadata.
- **Agent Core / Provider Router:** remains the only path for inference output. Model output is untrusted and cannot bypass ActionProtocol, ActionValidator or ActionExecutor.
- **Application state:** private platform-specific support directory. No guessed home/temp/current-directory fallback.

## User journey and state machine

1. App starts backend through the supervisor and performs local capability detection only. Startup must not fetch manifests, download/install artifacts, implicitly provision replay state or load a model.
2. Setup UI shows OS/CPU, RAM/storage where measurable, evidence-backed accelerator facts, runtime/model status and a stable unavailable reason.
3. User initiates an availability check. Fetching is bounded HTTPS with redirect refusal. Signature, freshness, anti-replay, schema, platform, size, digest and ambiguity policy must pass before any candidate is shown.
4. UI displays exact candidate identity/version/target, size, digest identity, license, provenance and resource estimate.
5. User explicitly approves or declines that exact candidate. Consent binds to an immutable fingerprint; changed candidate data invalidates approval. Decline must cause no download.
6. Download is bounded, finite-timeout, no-redirect, size-limited and cancellable. Verify digest and all package policies.
7. Stage in a private versioned directory. Reject traversal, escaping links, special files, duplicate/conflicting entries and archive expansion beyond limits. Health-check before activation; preserve the last-known-good version and update the active pointer atomically where supported.
8. Model setup uses a separate trusted catalog and the same explicit consent/integrity/storage/license policies.
9. Run a bounded real-model smoke generation, report the actual outcome, and release resources. Failed validation must not activate a broken candidate.
10. Only after runtime/model health succeeds may inference be enabled through existing provider routing.
11. Updates use the same candidate-bound consent. Decline, offline failure, invalid signature, digest mismatch, cancellation or health-check failure leaves the previous working version intact.
12. Model deletion, runtime deactivation, unused-version cleanup and app-state reset are distinct confirmed operations; never delete Workspace content.

Canonical operation states: `UNCONFIGURED → CHECKING → CANDIDATE_READY → AWAITING_CONSENT → DOWNLOADING → VERIFYING → STAGING → HEALTH_CHECKING → ACTIVE`. Terminal outcomes include `DECLINED`, `CANCELLED` and stable failure codes. Startup is read-only for acquisition and replay-state provisioning.

## API contracts to implement

These are design labels, not existing route claims. Reconcile with existing FastAPI conventions before implementation.

- Read-only status: host profile, runtime/model identity, capability and stable unavailable reason.
- User-triggered availability check: verified candidate metadata/fingerprint, no download side effect.
- Candidate approval/start: exact candidate fingerprint plus explicit approval; backend revalidates identity and trust before downloading.
- Operation status: bounded progress, phase, stable error code, non-sensitive diagnostics.
- Idempotent cancellation with one terminal result and safe activation semantics.
- Typed runtime activate/deactivate, model inspect/load/unload and generation/cancellation operations.
- Diagnostics export uses allowlisted metadata only; no prompts, generated content, secrets or raw paths by default.

Loopback access alone is not proof of consent. Privileged endpoints must validate candidate identity and reject stale/replayed operations.

## Security and release gates

- Release-managed Ed25519 roots and reviewed key rotation/revocation; reviewed endpoint and exact lowercase host allowlist.
- Durable anti-replay state beneath a verified private app-support root, owned by one backend process and provisioned only inside an approved manifest workflow.
- Candidate fingerprint includes security-relevant identity, version, target, URL, size, digest, license-metadata identity and manifest sequence.
- Independent runtime/model download bounds, finite timeouts, redirect refusal, cancellation and bounded disk/memory.
- Path-contained extraction, safe symlink handling, staging permissions, executable health check and rollback.
- Resource planner reserves OS/application headroom; estimates are labelled advisory until measured.
- No silent install/update/replacement, including after the user declines.
- No model output can grant action-execution authority.
- Telemetry excludes prompts, outputs, credentials and raw paths by default.

## Delivery batches and exit criteria

### A — Contracts
Reconcile ADR-057/058/059, Native Inference contract and current phase. Define supervisor/root handoff, schemas, error taxonomy, operation identity/cancellation, candidate fingerprint, model catalog and UI states. Release-controlled values remain an explicit deployment gate.

### B — Desktop backend supervisor (macOS SOURCE PRESENT; VALIDATION/PORTABILITY OPEN)
The macOS implementation exists: Dart checks health and polls readiness; AppDelegate starts the packaged backend and passes the macOS Application Support root through environment variables. Do not mark this batch accepted yet. Locally test readiness timeout, occupied port, unrelated HTTP 200 service, early child exit, duplicate starts, safe/unsafe support roots, graceful shutdown and the packaged-app path. The Dart startup currently continues into UI initialization even if the supervisor result is not ready; decide and test the intended degraded-startup UX. No Windows supervisor has been established.

### C — Trusted manifest orchestration (V2 TRUSTED REVIEW WIRED; VALIDATION OPEN)
The signed catalog-check route now detects schema v2 and routes it through `TrustedRuntimeManifestV2Loader`, which verifies the detached signature, freshness, durable replay sequence, and v2 package contract before exposing target-matched review candidates. Candidate fingerprints cover the v2 package identity and security-relevant metadata. V2 candidates remain explicitly non-installable because the v2 installer/dependency activation path is not wired. Schema v1 retains its existing trusted loader path. Release configuration and replay checkpoint remain externally provisioned and fail-closed.
Local validation is still required for invalid signature, expiry, replay, wrong/ambiguous target, network failure, API route behavior, and regressions. This source change does not accept Native Inference or enable downloads/installation.

### D — Setup and consent UI
Add Local AI / Runtime & Models UI: status, candidates, exact consent, progress, cancel, retry and errors. Test decline, stale fingerprint, candidate changes and operation failures.

### E — Runtime acquisition/rollback
Wire downloader and updater; test digest/size failure, malicious archives, cancellation, health failure, atomic activation and preservation of old runtime.

### F — Model catalog/lifecycle
Implement separately trusted model metadata, license/provenance display, compatible selection, storage planning, safe download, bounded metadata inspection, load/unload and resource cleanup.

### G — Provider integration
Connect validated model lifecycle through existing provider routing with correlation, streaming, timeout, cancellation, context limits, memory pressure and terminal-once semantics. Real GGUF generation must not require Ollama or bypass Agent Core/action validation.

### H — macOS packaging and acceptance
Build reproducible app/DMG with supervisor/bootstrap assets. Validate first install, offline behavior, decline, cancellation, upgrade, rollback and removal. Record model identity/quantization, load time, TTFT, tokens/sec, peak memory, stability and environment. Windows remains separately required by the existing contract.

## Validation policy

Each batch includes focused and failure-path tests. Local developer commands/results are recorded verbatim in `docs/history/VALIDATION_LOG.md`; unexecuted tests are never called PASS. GitHub Actions is supplemental, not a substitute for local validation. The developer's UI acceptance is reserved until the app is packaged and engineering gates are complete.

## Current blockers

Source audit correction (2026-11-21): the macOS AppDelegate now reads the release-owned `runtime-acquisition-config.json` from the signed app bundle and passes it only when the bounded resource reader accepts it; the checked-in resource remains `{}` and is intentionally rejected. The AppDelegate also passes `MYAGENT_APP_VERSION` from `CFBundleShortVersionString`; the Backend does not fall back to its placeholder FastAPI version. The authenticated candidate-bound consent API and Desktop Approve/Decline/Defer UI are implemented in UMRMP Batch 04, but candidate review fails closed until non-empty release-reviewed trust configuration and an existing canonical replay checkpoint are supplied. Do not inherit arbitrary user environment values or invent production keys/endpoints to bypass these gates.

Remaining blockers are local/packaged validation, Windows lifecycle support, production trust-root/endpoint values, approved release artifacts/catalog, v2 downloader/installer/activation/health-check/rollback integration, model catalog/lifecycle and complete provider-routed real inference. These are engineering/release gates, not reasons to ask the user to manually install a model. Until resolved, acquisition stays disabled and Native Inference/Phase 25.7 remain OPEN / NOT ACCEPTED.


## Batch I — Local AI readiness screen (source implemented; validation pending)

The Settings route now surfaces the existing read-only native-inference status endpoint, including runtime resolution, system facts, and the explicit generation/acquisition flags. The Dart service validates the response shape and reports transport/HTTP errors; focused tests cover valid, failed, and malformed responses. This is observability only, not runtime/model provisioning. No download/install controls are exposed until the production trust root, signed runtime release catalog, consent binding, model catalog, and activation/rollback workflow are implemented. Flutter tests and analysis have not been run by the assistant. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.


## Batch D — Candidate review surface (source implemented; validation pending)

The Local AI setup screen now renders the candidate identity returned by the explicit signed-catalog check: runtime ID/version, OS/architecture/backend/ABI, package size, minimum app version, package SHA-256 and candidate fingerprint. The Flutter service rejects malformed catalog sequence/digest and incomplete candidate identity before the UI displays it. This is a review surface only; it does not imply consent and exposes no download/install action.

**Remaining before candidate-bound consent:** runtime package schema must include reviewed license/provenance metadata; the backend must accept explicit consent only after re-fetching and re-verifying the manifest and matching the exact current candidate fingerprint; then consent must be consumed by a configured downloader/updater lifecycle with health-check and rollback. Do not persist a free-standing consent token that can outlive or drift from candidate identity. No tests/analyzer/build were run by the assistant for this change. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


## Batch E — Signed license/provenance metadata (source implemented; validation pending)

The runtime package parser now recognizes optional `license_id`, `source_url`, `provenance_url`, and `source_revision` fields from the signed manifest. Metadata URLs are constrained to safe HTTPS URLs; the backend includes the fields in the canonical candidate identity so a change invalidates the fingerprint. Candidates with legacy/missing metadata remain visible for discovery but are flagged as not review-ready. Flutter shows the signed metadata and explicitly identifies missing fields.

This is a prerequisite for informed consent, not consent itself. It does not verify the substantive accuracy of a license/provenance claim or authorize download/install. Batch 04 now implements the candidate-bound review/consent API and Desktop UI; the next bounded slice is the v2 installer integration that consumes approval once, checks the exact previously installed version, revalidates the current signed candidate and then applies the approved download/extraction/health-check/activation/rollback policy. It remains blocked until the application-owned replay-state path, reviewed production trust/endpoint configuration and executable health-check policy are established. Local validation remains pending. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


## Batch J — Candidate-bound consent value contract (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Added immutable `RuntimeCandidateConsentRequest` generated only from a trusted manifest and a package with complete review metadata.
- The fingerprint canonicalization matches the runtime-catalog API candidate identity, including manifest sequence/digest and signed license/provenance fields.
- Updated the updater callback to require a matching `RuntimeCandidateConsent`; wrong-candidate decisions fail before download, and explicit decline leaves the install root untouched.
- Added/updated focused regression cases for approval, decline, mismatched fingerprint and incomplete metadata. Tests have not been run by the assistant.
- **Still blocked:** Flutter approval/decline dialog and API integration; fresh manifest revalidation immediately before update; release-owned trust root/endpoint; app-state/replay-state owner wiring; reviewed executable path and health-check policy. No acquisition was enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

Next slice: inspect and integrate the application-owned replay-state lifecycle with the actual backend launch environment only after the real development/packaged launcher contract is confirmed; do not create fallback paths or provision state during startup. In parallel, keep consent UI blocked until an update endpoint can re-fetch and revalidate the exact candidate before consuming the approval.


## Batch K — Post-consent candidate revalidation guard (SOURCE IMPLEMENTED; VALIDATION PENDING)

- `RuntimeUpdateCoordinator.update` now requires `refresh_trusted_manifest` and calls it after approval but before downloading.
- The refreshed manifest must still contain a candidate with the same fingerprint. Refresh failure, disappearance, incomplete metadata, or changed manifest/candidate identity fails closed before download.
- The refreshed package object is used for the download rather than the pre-consent package object.
- Regression tests cover changed manifest and failed refresh; tests have not been run by the assistant.
- **Still blocked:** wire the callback to the actual release-configured fetcher/loader/replay store, connect Flutter consent to an update operation, establish production trust config and app-state lifecycle, and validate real executable health checks. No acquisition enabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-11-21 — UMRMP Batch 04 consent implementation status

The candidate-bound consent contract now has a concrete authenticated UMRMP v2 API and Desktop UI. Review sessions are server-owned, short-lived and single-decision; the Backend re-fetches/re-verifies the signed manifest and compares the full candidate review, including the active installed-version baseline, before recording Approve/Decline/Defer. Approvals expire after 15 minutes and can be consumed once for the exact candidate and prior installed version. Updates require a separate confirmation dialog. This is consent-only: no v2 download/install/activation/health-check/rollback path is connected.

The macOS AppDelegate passes the signed bundle's `CFBundleShortVersionString` as `MYAGENT_APP_VERSION` and passes only the validated bundled acquisition config. The checked-in config remains `{}`; the canonical replay checkpoint is not provisioned by this batch. Therefore real candidate review still fails closed. Backend/Flutter/Xcode local validation and production release trust review remain pending. Native Inference / Phase 25.7 stay OPEN / NOT ACCEPTED.

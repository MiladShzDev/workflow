## 2026-12-07 — stable-diffusion.cpp managed macOS release installation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runtime-scoped review endpoint accepts runtime_id=stable-diffusion.cpp and asks the server-owned RuntimeConsentCandidateProvider for the official leejet/stable-diffusion.cpp GitHub Release candidate. Desktop supplies no release URL, asset name, version or digest. Only one exact installable candidate for darwin/arm64/cpu/macos-arm64 is presented. The upstream macOS release binary is universal arm64/x86_64. The release workflow omits the stable-diffusion.cpp SD_METAL option, while GGML may still enable its generic Metal backend by default on Apple; actual Metal execution is not yet verified, so the review is conservatively bound to a CPU target. Approval is one-time and candidate-bound; Backend re-resolves the release and installed-version baseline before consuming consent and downloading. After archive validation, the installer performs the bounded shell-free health/capability probe and atomically registers and activates the exact Runtime. The review exposes upstream_release_metadata_only; a publisher SHA-256 is verified only when GitHub supplies one, and no MYAGENT signed-manifest or publisher-identity claim is made.

For `direct_upstream_pypi` Diffusers reviews, `approval_ready` requires a fresh, successful capability response from the app-bundled OfflineRuntimeClient. The response must have schema version 1, staging and Worker readiness true, execution enabled, exact status `worker_verified_debug_execution_enabled`, and the full bounded diagnostics proving successful Worker response, effective App Sandbox + inheritance, `network_client_enabled=false`, and managed CPython ready. The review's `xpc_execution_available` field defaults to false and is set only by the trusted Backend provider after this probe.

The provider rechecks the same capability immediately before consuming the one-time consent decision and starting installation. Missing helper, Release/Profile response, stale or malformed response, signature/peer failure, or any failed diagnostic rejects approval without consuming the decision. The user's explicit consent, exact candidate/wheel inventory binding, one-time decision semantics and update-baseline checks are unchanged.

This replaces the former unconditional Backend constant gate with a runtime capability handshake; it does not weaken the release gate. The XPC Service compiles execution support only under Swift `DEBUG`; Release/Profile always reports execution disabled. No environment variable, caller-controlled field or arbitrary command can enable it. Target-Mac validation remains pending.

---

## 2026-12-04 — Backend Consent and Desktop Install remain fail-closed pending XPC acceptance

The native XPC Service still reports `execution_enabled=false`. Backend now mirrors that state with `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED = False`: a Diffusers Direct Upstream PyPI review may be shown, but `approval_ready=false` / `installable=false`, and the approval API rejects approval before consuming the one-time decision. Desktop displays the explicit reason and keeps the Install Diffusers control disabled. This prevents a user-facing Install action from consuming consent and then failing at the native hard gate.

Do not flip the Backend constant or Swift `workerExecutionEnabled` independently. Both may be enabled only after live signed Helper/Worker XPC execution, effective sandbox inheritance, network denial, workspace confinement, and real macOS installation/recovery acceptance pass.

Backend gate and regression: `0881530987aaf1020239310291a60b52982b9fdb`. Desktop gate and widget regression: `fa59ed8a4c1ef40d6334c5f5344c35cadd825795`. Local validation pending.

---

## 2026-12-04 — Diffusers Direct PyPI consent now hands off through signed XPC Worker (LOCAL VALIDATION PENDING)

For `runtime_id=diffusers`, the existing server-owned `direct_upstream_pypi` review remains the acquisition source. The review binds the host target, CPython 3.14, pinned root distributions, complete dependency closure, exact wheel filenames/versions/sizes/SHA-256 values, wheelhouse fingerprint and installed-version baseline. Desktop submits only the server-issued review ID and the user's one-time decision.

After approval, Backend re-resolves the candidate and downloads the wheelhouse from official PyPI. The XPC transfer request is checked against the exact reviewed wheel inventory before the fixed Worker sequence executes; mismatched copied bytes are discarded and never reach package execution. The returned Runtime-output manifest is independently validated and copied into Installer-owned staging. Publication uses the existing atomic Registry transaction and records `source_kind=direct_upstream_pypi`, `upstream_source=https://pypi.org`, wheelhouse fingerprint and CPython version. The Runtime remains inactive.

PyPI release metadata SHA-256 verifies byte consistency but does not independently authenticate the publisher. Responses must retain `publisher_identity_verified=false` and `signed_candidate_bound=false`. The Worker execution gates remain disabled until live signed macOS confinement/network-denial and real installation acceptance pass.

Source: `e5a6fdbdffe756d7f3cee66f428980105027481b`; regression tests: `9fdb48c31d0dedba3c5da466ad5f5fd65ba1f294`. Local validation pending.

---

## 2026-11-29 — llama.cpp Direct Upstream Release consent and install (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runtime-scoped review endpoint now returns a `direct_upstream_release` candidate for `llama.cpp-cli` on the exact `darwin/arm64/cpu/macos-arm64` target. Backend resolves one unambiguous archive from the official `ggml-org/llama.cpp` GitHub Release and binds consent to repository, release tag, asset name/URL/size, publisher-declared SHA-256 when present, and a deterministic review fingerprint. Desktop submits only the server-issued review ID and decision; no package metadata is accepted from the client.

Approval re-resolves the latest official release and exact asset before consuming the one-time approval. A changed tag, asset, target or installed-version baseline requires a fresh review. After approval, the Backend downloads the archive from GitHub using the existing bounded HTTPS/redirect policy, checks exact size and local SHA-256, and compares GitHub's publisher-declared SHA-256 when one is provided.

The native archive installer is a separate source-specific strategy, not the PyPI wheelhouse installer. It safely extracts only regular files/directories, rejects traversal, duplicate paths, links and special files, enforces member/unpacked-byte limits, requires one executable `llama-cli`, and publishes an inactive `direct_upstream_release` Registry record through the managed install lock, private staging, publication marker, atomic rename and Registry transaction/recovery path. It does not activate the Runtime, execute the CLI, run readiness or perform inference.

Trust is reported as `upstream_release_metadata_only`. If GitHub supplies no publisher digest, the computed local SHA-256 is integrity evidence only; publisher identity and signed-candidate binding are not claimed. No synthetic Manifest v2 sequence/digest is created.

Implementation commits: `f3deb3a1`, `824fe5d2`, `27b1602d`, `ab0d14f2`, `1aec15fe`. Focused local validation is pending; see [Validation Log](../history/VALIDATION_LOG.md).

---

## 2026-12-05 — Diffusers Debug consent capability contract (SOURCE COMMITTED; VALIDATION PENDING)


## 2026-11-29 — Runtime-scoped llama.cpp card review (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop Bundled inference engines card may request a Runtime-scoped review with `POST /api/v1/native-inference/runtime-consent/review?runtime_id=llama.cpp-cli` and no model selector. This uses the existing server-owned `list_reviews()` candidate source and does not accept package metadata from Desktop. Desktop prefers exactly one installable `direct_upstream_release` candidate for `darwin/arm64/cpu/macos-arm64`, falling back to the existing signed candidate only when no direct release candidate is available, before presenting its consent controls. Approval continues through the existing one-time decision, fresh manifest/replay/candidate revalidation, durable install operation, generic signed archive downloader/installer and inactive Registry publication.

This path removes the unnecessary requirement for a model task merely to install the engine. It does not infer a model task, claim model compatibility or imply activation/readiness. The checked-in release acquisition configuration remains fail-closed; absent release-owned trust/replay inputs or a signed llama.cpp artifact, the review returns unavailable/no candidate and no download starts.

## 2026-11-28 — MLX-LM Direct Upstream consent identity (FOCUSED LOCAL VALIDATION PASS; LIVE INSTALL PENDING)

The existing `direct_upstream_pypi` consent path admits the exact MLX-LM identity in addition to OpenVINO. MLX-LM review is restricted to Runtime ID `mlx-lm`, target `darwin/arm64/metal`, CPython and the exact reviewed wheelhouse fingerprint/Python version. The provider re-resolves current PyPI metadata and revalidates the wheelhouse before approval; stale candidate identity requires a new review. The user-facing Install action is the explicit one-time consent and starts the existing durable Runtime install operation.

The candidate and installed record retain Direct Upstream provenance. PyPI release metadata digests are not represented as a publisher signature: no Manifest sequence/digest or synthetic archive digest is fabricated, and `publisher_identity_verified=false` / `signed_candidate_bound=false` remain explicit. Installation uses the existing managed installer strategy and publishes an inactive Runtime record. Decline/defer remain non-installing decisions.

Focused local validation at `3204ff1d8ab43659ed7b82484f85dc309a815aa0`: 116 Backend tests passed, targeted Ruff passed, compileall and root diff-check completed without diagnostics. Live acquisition/installation, activation, readiness and inference remain separate gates. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Diffusers Direct Upstream PyPI consent identity (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The existing `direct_upstream_pypi` identity now admits Diffusers in addition to OpenVINO and MLX-LM. Diffusers is restricted to `darwin/arm64/cpu/macos-arm64`, macOS 15+, CPython 3.11–3.14, and the pinned roots `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, and `accelerate==1.16.0`. The identity binds the complete resolved wheelhouse fingerprint, exact package versions/digests and installed-version baseline.

The standalone Diffusers card resolves the official PyPI dependency closure without downloading. The Install decision is the explicit one-time consent. Backend re-resolves the exact metadata, consumes approval, downloads the exact wheels from `files.pythonhosted.org`, verifies byte size and SHA-256 against PyPI release metadata, and then invokes the existing durable Runtime install operation. Download progress and cancellation are propagated through the operation. No client-provided URL, digest, size, path or command is trusted.

PyPI metadata digests are not publisher signatures. The candidate and installed Registry record retain `publisher_identity_verified=false` and `signed_candidate_bound=false`; no Manifest sequence/digest or synthetic archive digest is fabricated. Installation is offline after download, checks the full package inventory and `pip check`, performs the bounded Diffusers/MPS smoke, and publishes an inactive Runtime record. Decline/defer do not download or install. Failure after approval consumption requires a fresh review/approval.

This path installs the Diffusers Python engine only. It does not activate the Runtime, download model weights, claim adapter readiness or enable macOS/MPS video inference. Local validation and live acquisition/installation evidence remain pending.
---

## 2026-11-28 — Direct Upstream PyPI OpenVINO consent and install contract (FOCUSED SOURCE VALIDATION PASS)

The consent API supports two distinct candidate identities:
- `signed_manifest_v2`: the existing signed Manifest v2 identity and trust/replay checks remain unchanged.
- `direct_upstream_pypi`: runtime-scoped identity bound to `https://pypi.org`, an exact admitted host target, CPython version, candidate fingerprint and wheelhouse fingerprint. Current identities are OpenVINO on macOS arm64/CPU, MLX-LM on macOS arm64/Metal, and Diffusers on macOS arm64/Metal (macOS 15+). Manifest sequence/digest are null; no synthetic signed-manifest fields are accepted.

For Direct Upstream review, Backend freshly resolves the three OpenVINO root distributions and their bounded dependency closure from PyPI, revalidates the already-acquired wheelhouse and returns exact per-wheel project/version/filename/URL/size/SHA-256 metadata. These digests retain their source meaning: they are PyPI release metadata values, not a MYAGENT signature or publisher-identity proof. The user-facing Install/Update action is the explicit consent; Backend binds it to the short-lived review and exact installed-version baseline, re-resolves PyPI and the wheelhouse before consuming the one-time approval, and starts the existing durable install operation. No second confirmation step is introduced.

The existing installer creates a managed CPython venv and installs the exact wheel paths offline with `--no-index --no-deps`, then runs `pip check` and an import/version probe. It publishes one inactive Registry record with the three root distribution versions and Direct Upstream provenance. Failure after approval consumption requires a fresh review/approval. Decline/defer never install. The client supplies no wheel URLs, hashes, sizes, paths or commands.

The installed record is not active or ready. This path does not run the Adapter health/readiness probe, activate the Runtime, or perform inference. Signed-manifest trust/replay behavior and the static discovery catalog are unchanged. Focused source validation passed on `4ae295713ed7db2616f207d05777fa68a8cf7ece`; see `docs/history/VALIDATION_LOG.md`. A real package installation smoke remains pending.

---

## 2026-11-24 — T5 source-aware exact candidate review (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing authenticated `POST /api/v1/native-inference/runtime-consent/review` endpoint now supports the canonical source selector (`model_id`, `source_kind`, optional `revision`, optional `artifact_id`, optional `task`) in addition to the backward-compatible legacy managed-model selector. Source-aware review delegates to the existing T3 compatibility API implementation, then intersects only installable + adapter-backed candidate identities with current trust-verified signed-catalog review records. The exact source identity is echoed to Desktop and checked before a review is presented.

The API still returns only a short-lived server-owned review ID and signed candidate metadata; decision requests contain only that ID, action and explicit update approval. The server-side review session retains the exact model source selector and task. At decision time Backend re-runs compatibility against that selector and requires the same signed Manifest sequence/digest and installable, adapter-backed candidate tuple before re-fetching/re-verifying the signed manifest and consuming one-time consent. Source drift or lost compatibility returns `review_required` without consuming consent. No client package URL, digest, size, path, target, command or executable is accepted. This change does not weaken the existing fail-closed release trust/replay requirements and does not claim that the default release configuration currently exposes a real installable candidate.

See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`. Developer-local validation is pending.

---


## UMRMP Batch 05 implementation update — SOURCE COMMITTED; LOCAL VALIDATION PENDING

The authenticated `POST /decisions` endpoint now automatically starts installation after an `approve` decision. The Backend consumes the exact one-time approval only after a fresh signed Manifest v2 fetch/replay verification, exact candidate fingerprint resolution and installed-version-baseline check. Decline/Defer never invoke acquisition.

- `backend/agent/inference/runtime_v2_downloader.py`: bounded allowlisted HTTPS transport, exact Range/Content-Range validation, candidate-bound private partial sidecar, resumable interruption/cancellation, exact size/SHA-256 verification and atomic artifact publication.
- `backend/agent/inference/runtime_manifest_v2_installer.py`: exact candidate re-resolution, required dependency closure acquisition in dependency-first order, independent artifact hash verification, secure staged extraction and atomic inactive inventory publication.
- `backend/agent/inference/runtime_manifest_v2_update.py`: ZIP/TAR.GZ extraction now enforces cumulative expanded-byte limits while streaming each file.
- `backend/agent/inference/runtime_registry.py`: `register_many` publishes a complete inactive dependency closure in one atomic registry replacement.
- `backend/agent/inference/runtime_consent_provider.py` and `backend/api/runtime_consent.py`: fresh approval consumption and automatic install orchestration.
- Desktop service/screen now accept and report the installed-but-inactive result. The request timeout is bounded at 30 minutes.
- Tests added/updated: `test_runtime_v2_downloader.py`, `test_runtime_manifest_v2_installer.py`, `test_runtime_registry.py`, `test_runtime_consent_api.py`, and Desktop Native Inference service tests.

Batch 05 deliberately does not write the active pointer, set registry records active, execute entrypoints or perform health checks. Those belong to Batch 06. Production candidate discovery/acquisition remains fail-closed while the packaged trust config is empty or the replay checkpoint is absent. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.

**Local Backend/Desktop tests, compileall, Ruff, Dart formatter/analyzer and macOS Runner validation have not yet been run for Batch 05. Status: SOURCE IMPLEMENTED / VALIDATION PENDING.**

## Desktop consumer status — 2026-10-25 (VALIDATION PENDING)

The Flutter Native Inference service and screen now consume the operation API: start returns an opaque ID, the screen polls the status endpoint for stage/counters, and a user action invokes the cancellation endpoint. Service-level tests cover these requests. Flutter test/analyzer execution remains pending. The UI reports cancellation as requested until the backend reaches a terminal state; a completed activation remains authoritative when cancellation races with the activation commit.

---

# Runtime install consent API contract

**Status: PARTIALLY IMPLEMENTED — signed Manifest v2 flow remains trust/replay-gated; OpenVINO Direct Upstream install strategy is source-implemented and focused-local validated, with activation/readiness still separate**

This contract defines the next safe integration boundary between the verified runtime catalog, an explicit user decision, and the runtime updater. It does not authorize runtime acquisition and does not provision release trust material.

## Security invariants

1. Catalog review and runtime installation are separate operations. A verified signature is not consent.
2. The client must submit the exact identity shown to the user: manifest sequence, manifest SHA-256, candidate fingerprint, runtime ID, and an explicit boolean decision.
3. The backend must not trust client-supplied URLs, digests, package sizes, platform fields, or install paths. These are re-derived from a freshly fetched and verified manifest.
4. Before any download or filesystem mutation, the backend must:
   - load the release-owned trust configuration;
   - open the application-owned durable replay checkpoint using `RuntimeManifestReplayStateOwner`;
   - fetch and verify the current signed manifest, freshness, replay policy, allowed hosts, and package contract;
   - select the exact current host-compatible candidate;
   - recompute its canonical fingerprint using the same versioned canonicalization contract as catalog review;
   - require exact equality with the submitted manifest sequence, digest, candidate fingerprint, runtime ID, and version;
   - reject candidates whose signed license/provenance review metadata is incomplete;
   - reject candidates for which the selected installer schema/lifecycle is not implemented.
5. Missing configuration, missing replay state, signature/freshness/replay failure, candidate drift, unsupported schema, incomplete review metadata, or unavailable health-check policy must fail closed before download.
6. User decline must cause no download and no install-root/staging creation.
7. Approval must be a request-scoped decision, not a persistent blanket authorization. No automatic startup installation is introduced.
8. Model-artifact consent (including the Hugging Face download endpoint) is a different contract and must never be reused for runtime installation.
9. Batch 05 may report `installed` only after every package in the exact required dependency closure has passed artifact size/SHA-256 verification, secure extraction and atomic inactive-registry publication. This does not mean activated or inference-ready. A later activation response may report success only after Batch 06 health-check and atomic activation.
10. Runtime acquisition remains disabled until packaged lifecycle tests cover install, activation, failed health check, preservation of the previous active runtime, and rollback. The in-process operation lifecycle does not satisfy durable cross-restart recovery.

## Proposed HTTP boundary

### Request

`POST /api/v1/native-inference/runtime/install`

The synchronous compatibility endpoint exists at `POST /api/v1/native-inference/runtime/install`. The independent operation API is implemented at `POST /api/v1/native-inference/runtime/install/operations`, `GET /api/v1/native-inference/runtime/install/operations/{operation_id}`, and `POST /api/v1/native-inference/runtime/install/operations/{operation_id}/cancel`. The current API request identity is still the four-field development contract; it does not yet implement all manifest-sequence and manifest-digest fields described above.

The JSON request must contain exactly these fields:

- `manifest_sequence`: positive integer; booleans are invalid.
- `manifest_sha256`: 64 lowercase hexadecimal characters.
- `runtime_id`: non-empty bounded string.
- `version`: non-empty bounded string.
- `candidate_fingerprint`: 64 lowercase hexadecimal characters.
- `approved`: a JSON boolean; integers such as `1` are invalid.

The request must reject unknown fields and malformed identities. It must not accept a package URL, digest, size, install path, executable path, health-check command, or trust-store override from the client.

### Decline

A valid, identity-bound `approved: false` decision returns a non-installation result. It must not call the downloader, create the install root, or invoke the health check.

### Approval

An approval is only permission to attempt the exact reviewed candidate. The backend re-fetches and re-verifies the manifest after approval, then rechecks all identity fields before passing trusted metadata to an installer explicitly supported for that schema. Any identity mismatch returns a conflict/review-required response without downloading.

### Response semantics

Responses must distinguish at least:

- `declined`: explicit refusal; no download/install side effects.
- `review_required`: candidate or manifest identity changed; user must review again.
- `unavailable`: release trust, replay state, installer policy, or required configuration is unavailable.
- `rejected`: malformed request or candidate fails policy.
- `installed`: Batch 05 package closure is fully downloaded, digest-verified, securely extracted and atomically registered as inactive.
- `activated`: reserved for Batch 06 after executable health check and atomic active-pointer/registry transition.

Do not expose local filesystem paths, trust-store contents, or detailed signature-verifier internals in API error responses. Emit stable error codes and server-side diagnostic logs.

## Independent operation lifecycle

- Starting an operation returns HTTP 202 with an opaque UUID `operation_id`; clients poll the GET endpoint for stage and bounded counters.
- Explicit cancellation sets a cooperative cancellation event. The updater observes it at checkpoints, including immediately before active-pointer commit. If activation has already committed, the completed activation result wins the cancellation race.
- The operation manager permits only one non-terminal install per backend process. Status is retained in process memory and is recoverable across client disconnects, but **not across backend process restarts**. Durable cross-restart recovery is not implemented.
- Progress responses contain only operation identity, public stage/counters, stable error codes and a filtered activation result; local executable paths and exception diagnostics are not returned by operation polling.
- The old synchronous endpoint remains for compatibility and retains its request-disconnect cancellation behavior. New clients should use the operation endpoints.
- The operation lifecycle has focused regression tests in `backend/tests/test_runtime_install_operations.py` and API gate tests in `backend/tests/test_native_inference_api.py`. They have not yet been run in this change environment.

## Implementation sequence and current status

1. [x] Strict typed candidate-bound request/decision models and focused tests. Desktop sends only a server-issued review ID, action and strict update flag; package identity is never client-authored.
2. [x] Backend review/consent service re-fetches and verifies the signed manifest, resolves the candidate and revalidates the complete review before recording the decision. It deliberately does **not** invoke the updater in Batch 04.
3. [ ] Keep v2 candidates non-installable until Batch 05+ maps archive, entrypoint, dependency, resource, health-check and rollback contracts into the v2 installer lifecycle. The v1 updater must not silently accept a v2 package.
4. [x] Register authenticated review/decision routes that fail closed when release config, signed-bundle app version or existing replay checkpoint is unavailable. They never provision trust keys or replay state.
5. [x] Add Flutter request/response types and candidate-specific Approve/Decline/Defer UI. Server-owned review sessions are single-decision; pending UI submissions are disabled and candidate changes require a fresh review.
6. [ ] Run focused Backend/Flutter/Xcode validation, then packaged end-to-end tests for install, activation, failure, rollback and real inference. Local validation is pending; packaged acquisition remains blocked by the empty release config and absent replay checkpoint.
7. [x] Update project context, domain contracts, ADR, validation log and changelog. Validation log remains PENDING until user-provided local command output is reviewed.

## Current blockers after UMRMP Batch 04 source implementation

- The authenticated UMRMP v2 review/consent API and Desktop UI are implemented, but real candidate discovery remains unavailable while the signed app-bundle acquisition config is `{}`.
- The provider requires `MYAGENT_APP_VERSION` from the signed Desktop bundle and an already-provisioned canonical replay checkpoint; this batch does not provision either.
- Manifest v2 remains disconnected from an accepted v2 downloader/installer/activation lifecycle. Approval is consent-only and cannot trigger acquisition.
- Production release trust provisioning, replay-state lifecycle ownership and an executable health-check/rollback policy remain release/integration gates.
- Native Inference / Phase 25.7 remains **OPEN / NOT ACCEPTED** until local validation and packaged end-to-end acceptance are complete.


## Implementation progress — canonical v1 identity helper

Implemented the first prerequisite only: `backend/agent/inference/runtime_candidate_identity.py` now owns the v1 candidate identity field set and deterministic SHA-256 canonicalization. The v1 review-only catalog response and `RuntimeCandidateConsentRequest.from_trusted_manifest` both call this helper. `backend/tests/test_runtime_update.py` now includes regression tests asserting the helper fingerprint equals the consent request fingerprint and malformed manifest identities are rejected. The v2 candidate identity remains separate because its signed package contract has different fields and lifecycle semantics. The new tests have not been executed in this environment; do not treat this change as validated until the focused unittest and compile checks pass. No install API, consent UI, or runtime acquisition was added.


## Implementation progress — strict wire request model (2026-10-25)

Added `backend/agent/inference/runtime_install_request.py` with a Pydantic v2 request model that rejects unknown fields, uses strict integer/boolean types, requires a positive manifest sequence, bounds runtime/version strings, and validates lowercase 64-character SHA-256 values for the manifest and candidate fingerprint. Added `backend/tests/test_runtime_install_request.py` for valid input, unknown fields, bool-as-int, non-positive sequence, int-as-bool, malformed digests, and invalid identity strings.

This is validation of the request envelope only. The model is deliberately not wired to an HTTP install endpoint: a typed request cannot make an unsafe acquisition path safe. The production trust configuration is still empty, and the live orchestration must still own fresh signature/freshness/replay checks, exact candidate matching, supported installer selection, health check, activation and rollback. Tests have not been executed in the developer's local environment by this change; run `python -m unittest tests.test_runtime_install_request -v` from `backend/`, then the focused runtime suite and `python -m compileall -q api agent/inference tests`.


## UMRMP Batch 04 — candidate review and user consent API (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The current source implements a review/consent-only API, distinct from any install endpoint:

- `POST /api/v1/native-inference/runtime-consent/review` obtains candidates from the release-owned `RuntimeConsentCandidateProvider`, which re-fetches the configured manifest, opens only the already-provisioned replay checkpoint, verifies signature/freshness/replay, resolves the v2 catalog for the exact host target and returns only candidates with complete signed review metadata.
- `POST /api/v1/native-inference/runtime-consent/decisions` accepts exactly `review_id`, `action` (`approve|decline|defer`) and strict `explicit_update_approval`. It requires an authenticated local Desktop client. It does not accept client-supplied package metadata or candidate identity fields.
- Review IDs are random server-owned sessions, expire after 15 minutes, are bounded in memory and are atomically consumed by the first decision request. A second decision using the same review ID is rejected.
- Before recording any decision, the provider re-fetches and re-verifies the signed manifest and resolves the current candidate again. Candidate removal, fingerprint change, manifest change or incomplete review metadata returns `review_required`; it cannot persist an approval.
- Decisions are persisted in a private atomic journal under the existing app-state root. Approval has a 15-minute TTL and an exact-identity, one-time consumption API for a later installer batch. Decline and Defer are non-approval decisions. No decision is a blanket or startup authorization.
- An update is identified from the active `ManagedRuntimeRegistry` record for the exact runtime/target. Approving it requires a separate Desktop confirmation dialog and strict `explicit_update_approval=true`. The exact previous installed version is persisted with the decision; later consumption must match it, so a local version change invalidates the approval.
- The Desktop Native Inference screen displays signed source, revision, provenance, license, dependencies, package/manifest digests, exact target and candidate fingerprint. It offers Approve, Decline and Defer; pending submissions are disabled.

**Important source/release correction:** the current `backend/api/native_inference.py` does not register the historical `/runtime-catalog/check` route referenced in older audit text. Batch 04 registers the new authenticated UMRMP v2 review/consent router in `backend/main.py`; it does not restore retired legacy catalog/install routes. The provider is configured lazily at startup but performs no network or filesystem operation until a user explicitly requests review.

**Still fail-closed:** the checked-in macOS acquisition resource remains `{}`; the provider also requires `MYAGENT_APP_VERSION` from the signed app bundle (not FastAPI's placeholder version), production trust roots/endpoint and the existing replay checkpoint are not provisioned by this batch. Therefore real candidate review currently returns an unavailable response until release-owned trust configuration and replay state exist. The decision journal may create only its own private `runtime-security` directory after an explicit decision; it never creates an install/staging root. Approval responses explicitly report `download_started=false`, `install_started=false` and `activation_started=false`. The v2 installer, download, activation, health check and rollback remain outside Batch 04.

Focused Backend and Flutter validation is pending; no PASS is claimed. Exact commands are recorded as PENDING in `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 07/08 operation and model-handoff integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The current source supersedes the older synchronous-response description above:

- POST /api/v1/native-inference/runtime-consent/decisions returns HTTP **202** for approve, with an opaque operation_id and operation_started=true. The initial response keeps download_started=false and install_started=false because accepting an operation is not proof that artifact acquisition has begun; progress/status is authoritative. Decline/Defer remain immediate non-installing decisions.
- GET /api/v1/native-inference/runtime-consent/operations returns the latest durable operation for Desktop recovery. GET .../operations/{operation_id} returns one operation. POST .../operations/{operation_id}/cancel records a cooperative cancellation request.
- The production RuntimeInstallOperationManager persists operation identity, state, stage, counters, sanitized result and cancellation intent in SQLite under the private app-state root. It prevents overlapping non-terminal installs across cooperating Backend workers. On Backend restart, non-terminal operations are marked RUNTIME_INSTALL_INTERRUPTED_BY_RESTART; the manager does **not** resume an interrupted network transfer or installer automatically.
- The operation runner passes progress and cancellation callbacks through RuntimeConsentCandidateProvider.install_approved() to RuntimeManifestV2Installer. Public stages include validating, downloading, staging, installing, and complete. An installed result means the verified dependency closure is atomically registered **inactive**. It is not an activation or generation-ready result. If the installer has committed the inactive registry publication, a later cancellation request cannot rewrite that committed success.
- Flutter receives the operation ID, polls status, restores the latest operation after screen/app navigation, displays package progress, and exposes cancellation. A failed/cancelled operation can be retried only through a fresh candidate review and fresh one-time consent; old approvals are not reused.
- POST /api/v1/native-inference/models/runtime-compatibility accepts only a managed model_id and an explicit task. The Backend resolves the model path from its own managed inventory; the client cannot submit a filesystem path. POST /api/v1/native-inference/runtime-consent/review?model_id=...&task=... narrows the reviewed candidates to exact signed compatibility identities.
- Runtime Manifest v2 packages may now carry an optional model_compatibility object (formats, architectures, tasks, capabilities). The profile is covered by the manifest signature and candidate fingerprint. The unsigned manifest draft tool accepts explicit repeated --model-format, --model-architecture, and --model-task arguments and derives only the corresponding stable format/task capability IDs. These values must be supported by reviewed runtime evidence; the tool does not assert them automatically.
- A candidate is installable only when review provenance is complete and every package in its dependency closure has a signed probe_policy. A model-compatible profile without complete health/capability probes may report compatibility, but it produces no install CTA and cannot pass the production consent provider. The manifest draft tool accepts --health-argument and --capability-argument (plus bounded timeout/environment options); a model profile without both probe commands is rejected.
- Missing profile metadata, unsupported model inspection, incomplete signed review metadata, trust configuration, replay state, or candidate mismatch yields no installable model-specific candidate. The Desktop Install CTA remains disabled. The checked-in macOS acquisition config is still {}; this integration does not provision trust roots, signed manifests, replay state or artifacts.

Focused Backend/Flutter validation has not been run in this environment. Do not mark this integration accepted until the local commands in docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md pass and the developer supplies the output. Packaged signed-artifact install/activation/rollback and real inference acceptance remain separate gates.


## 2026-11-27 — ADR-123 Phase II Batch 3: Desktop engine-card integration

The Bundled inference engine catalog remains discovery metadata and retains `install_supported=false` for all 30 source identities. Desktop may enable a card's Install affordance only from the current model-scoped compatibility response when the exact mapped `runtime_id` has both `installable=true` and `inference_adapter_available=true`. The click submits no package metadata; it starts the existing authenticated candidate review with the exact current model/source selector and filters the server-issued review sessions to that card's exact Runtime ID.

Consent remains review-session scoped and one-time. Approve is still subject to fresh signed-manifest/replay/candidate/source revalidation and the separate update confirmation where applicable. It starts the existing durable RuntimeInstallOperation; progress, cancellation and recovery use the existing operation endpoints. Successful installation publishes the verified dependency closure inactive. Activation and model readiness are not implied.

The static catalog, source search results, unsigned metadata, downloaded upstream archives and adapter declarations are not install authorization. With the checked-in acquisition configuration empty or the durable replay checkpoint/release trust inputs absent, candidate review remains unavailable and every card stays non-installable. This Batch 3 UI integration does not provision production trust or artifacts and does not relax any API invariant.


## Offline bundle Consent binding — Batch 3 (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The local authenticated Backend exposes:

- POST /api/v1/native-inference/runtime-consent/diffusers-offline-bundle-review
- JSON body: archive_path (strict local path string) and archive_sha256 (lowercase 64-character SHA-256).

The path is accepted only by the local Desktop-authenticated API. Backend does not trust client-supplied package inventory, bundle fingerprint or candidate fingerprint. It copies the selected archive into the private app-state Diffusers offline bundle store, verifies the exact source bytes against the supplied detached SHA-256, and runs the existing strict offline archive verifier before creating the review session.

The returned candidate uses source_kind=offline_bundle and binds bundle_fingerprint, archive_sha256, archive_size_bytes, python_version, target and candidate_fingerprint. Trust is bundle_integrity_verified_only; publisher_identity_verified=false and signed_candidate_bound=false. The response reports approval_ready=false and installable=false. An approve decision is rejected with DIFFUSERS_OFFLINE_SECURITY_REVIEW_REQUIRED until wheel security review is approved and the execution-isolation gate is available; decline/defer remain available. Bundle integrity is not a security approval or proof that host isolation preflight is available.

At decision time, the provider resolves the exact stored digest-addressed archive again. A missing, replaced or changed archive produces review_required and cannot reuse the previous review. Before install, the provider repeats archive verification and installed-version baseline comparison, then consumes the one-time approval for the exact identity. The existing durable install operation invokes the managed offline installer and checks that the returned inactive Registry record carries the exact bundle fingerprint, archive SHA-256/size and Python version. No download is started for this offline source.

Desktop file selection/presentation is intentionally outside this Batch 3 API addition and remains Batch 4. Local validation is pending; target-host Seatbelt SIGABRT still blocks real installation.

## 2026-12-06 — Desktop client for Diffusers offline bundle review

The Desktop integration uses the existing local-authenticated endpoint:

- `POST /api/v1/native-inference/runtime-consent/diffusers-offline-bundle-review`
- Request body contains the selected staged `archive_path` and SHA-256 computed over that exact staged file.
- The client accepts exactly one response candidate only when it is `source_kind=offline_bundle`, targets CPython 3.14 on macOS arm64/Metal, and binds the returned archive digest and size to the local bytes.
- The response must remain fail-closed: `trust_status=bundle_integrity_verified_only`, `security_review_status=not_approved`, `execution_isolation_status=preflight_required`, `approval_ready=false`, and `installable=false`. Any response claiming install authority is rejected.
- The Desktop UI does not approve or install this candidate. Wheel security approval and the deny-network execution-isolation preflight remain separate mandatory gates.

Desktop source commit: `3ca8b59cb230687f280453c154ce2c02a0031e2f`. Local validation pending.

## 2026-12-07 — Diffusers consent binds local Backend execution

The Direct Upstream PyPI Diffusers review now exposes backend_readiness_code, not an XPC Worker capability diagnostic. approval_ready requires the trusted Backend provider to establish that its local CPython interpreter matches the reviewed wheelhouse target. The approval flow re-resolves the exact PyPI candidate and installed-version baseline, consumes the one-time decision, downloads and byte-verifies the reviewed wheelhouse, then invokes the local Backend managed installer.

No XPC helper, Worker capability probe, App Group transfer or Worker sandbox/network entitlement is required for this source strategy. This is an explicit execution-boundary change, not a caller-controlled bypass: the readiness field is generated by Backend and is not accepted from Desktop as installation authority. Existing candidate fingerprint, package inventory, one-time consent, cancellation and Registry publication semantics remain unchanged. PyPI release metadata hashes do not authenticate the publisher. The offline-bundle source remains separate.


## 2026-12-19 — ComfyUI direct acquisition operation API (SOURCE COMMITTED; VALIDATION PENDING)

The local-authenticated ComfyUI direct acquisition endpoint now follows the durable operation pattern:

- `POST /api/v1/native-inference/runtime-consent/comfyui-direct-upstream-acquire` starts acquisition and returns HTTP 202 with `operation_id` and the initial operation snapshot.
- `GET /api/v1/native-inference/runtime-consent/operations/{operation_id}` is the authoritative progress source.
- `POST /api/v1/native-inference/runtime-consent/operations/{operation_id}/cancel` requests cooperative cancellation.
- `GET /api/v1/native-inference/runtime-consent/comfyui-direct-upstream-acquire/{operation_id}/result` is available only after successful completion. It derives the expected bundle path from the managed storage root and recorded upstream revision, verifies regular-file/non-symlink status, bounded exact size and SHA-256, then returns the path to the authenticated local Desktop.

The operation snapshot stores only bounded stage/counter fields and safe bundle identity metadata; it does not expose local paths. Source transfer progress is byte-based and has a determinate percentage only when Content-Length is present and valid. pip dependency transfer remains indeterminate because the current pip subprocess output does not provide a trustworthy total byte count. The API does not fabricate a whole-acquisition percentage.

The operation reuses the existing SQLite-backed manager's global single-active-install policy and restart recovery semantics. A Backend restart does not resume the transfer. Source commits: e9265b1dae4741dc29221c37c7cb7752403b724e through 51b2463c4179c0c2314ec14eaefb24e1abc03f07. Local tests/static checks are pending; no PASS is claimed.

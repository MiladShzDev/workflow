## 2026-10-25 — Consent-gated runtime API and Desktop flow (VALIDATION PENDING)

The development path now connects the signed v2 catalog to an explicit install API and Desktop confirmation. The signed package schema accepts optional license identifier, HTTPS upstream source, immutable 40/64-character source revision, and HTTPS provenance URL; a candidate is installable only when all required packages provide complete review metadata and pass resource preflight. The API verifies the closure fingerprint, revalidates the signed manifest after consent, rejects redirects, enforces exact package size/SHA-256, stages and health-checks the closure, atomically activates, and refreshes the in-memory inference registry. Aggregate download is capped at 512 MiB because the coordinator currently buffers artifacts in memory. Packaged trust configuration remains empty. Progress/cancellation and local test/E2E validation remain open; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime v2 activation pointer connected to inference bootstrap (IMPLEMENTED; VALIDATION PENDING)

The v2 installer now records each package's manifest-defined entrypoint in `active-runtime.json`. `RuntimeRegistry` resolves the active package and entrypoint from that pointer with containment, symlink, executable, size, and schema checks, while retaining compatibility with the legacy `active-runtime.txt` pointer. Runtime bootstrap falls back to the launcher's `MYAGENT_APP_STATE_ROOT/runtimes` location without creating directories or performing network activity. Regression tests cover pointer resolution, traversal rejection, symlink rejection, and startup non-provisioning.

This closes the pointer-format mismatch between the v2 installer and inference registry; it does not wire the installer API/UI or enable acquisition. Local tests have not been run in this environment. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Product invariant — self-managed dependencies (2026-10-24)

**Normative requirement:** A MYAGENT user must not be required to open a terminal, install Homebrew/another package manager, or separately download/install an application dependency to use a supported in-app capability. MYAGENT owns the dependency lifecycle through its Desktop UI and trusted backend: discover/check compatibility, explain the exact candidate and license, preflight disk/RAM, obtain explicit consent, download with bounded transfer, verify trusted provenance and exact size/digest, stage safely, health-check, atomically activate, and retain rollback capability. Progress, cancellation, and deterministic failure/retry states must be exposed in the UI.

This applies to llama.cpp and its complete runtime dependency closure, and separately to model artifacts. A model is data and must never be treated as executable runtime code. The app must create its own private model/runtime storage through an explicit, permission-restricted setup operation; requiring the user to pre-create `MYAGENT_MODEL_STORE_ROOT` is not an acceptable end-user setup flow. Do not modify global PATH or install into system directories.

The lifecycle is explicit and user-initiated, not an implicit startup side effect. Missing or invalid release-owned trust configuration, an incomplete signed dependency closure, failed verification, insufficient resources, or an unhealthy candidate must fail closed. Do not replace these gates with an unpinned download, a checksum fetched from the same untrusted artifact source, guessed endpoints/keys, or a terminal-based workaround.

**Current gap:** the GGUF prompt path still requires `MYAGENT_LLAMA_CPP_EXECUTABLE` or a pre-existing managed runtime, and HF download requires an existing configured model-store directory. The runtime catalog is review-only, the packaged acquisition config remains `{}`, and schema-v2 is not yet integrated into the trusted loader/catalog. Therefore in-app dependency installation is a required but currently incomplete capability; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md`.

---

## 2026-10-24 — Catalog installability gate (validation pending)

The catalog-check response now labels candidates non-installable while schema v1 lacks dependency closure, archive format, executable entrypoint, and resource requirements. The endpoint is explicitly review-only; installation remains disabled. Focused API tests were updated but have not been run locally.

---

# Runtime and Model Dependency Lifecycle Contract

**Status:** Batch A contract draft; implementation and local validation open  
**Related:** ADR-061, ADR-060, `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`

## Runtime dependency closure

A signed runtime candidate must identify immutable version/candidate identity, OS, architecture, backend, ABI, package URL, exact size and SHA-256, archive format, executable entrypoint, minimum app version, license, source URL, immutable source revision and provenance. Every required shared library, helper and resource must be included in the verified package or separately pinned with equivalent metadata and an explicit dependency edge. Missing or ambiguous dependencies make a candidate non-installable. CPU remains the baseline; accelerators are separate candidates.

The current manifest schema has identity and review metadata but does not yet encode a complete dependency graph, archive format, executable entrypoint or minimum resource requirements. These schema gaps must be closed before production installation.

## Managed storage and lifecycle

- Runtime/model files stay under platform-specific application-owned data roots; never write to system directories or mutate global PATH.
- Root selection is absolute, existing, non-symlink and validated before use. Provisioning a missing root is a separate explicit operation with restrictive permissions.
- Runtime versions are immutable staged directories; activation is atomic. Keep the last known-good version for rollback.
- Models use separate managed storage and trust lifecycle. A model artifact is data, never executable runtime code.
- Startup may report status but must not provision trust/replay state or implicitly download, install or activate anything.

## Resource preflight

Before consent/download, calculate disk requirements from the exact reviewed dependency closure: download bytes + maximum unpacked bytes + safety reserve. Compare available RAM against a reviewed model/runtime minimum. Unknown requirements must not be treated as readiness. Preflight is read-only, creates no directories and performs no network requests; any failure blocks the operation with deterministic reason codes.

`RuntimeResourcePreflight` checks an existing managed root and caller-supplied disk/RAM requirements. It is not wired to an endpoint/UI and does not infer model requirements.

## Explicit operation lifecycle

1. Fetch and verify a signed catalog.
2. Show the exact runtime candidate, full dependency closure, target, license/provenance, download/unpacked size and model requirements.
3. Obtain explicit consent bound to the candidate fingerprint and dependency closure.
4. Refresh and verify the manifest after consent; reject any candidate/closure change.
5. Repeat resource preflight immediately before transfer.
6. Perform bounded HTTPS transfer with timeout/cancellation and redirect rejection; verify size and digest.
7. Extract into private staging with traversal, symlink, special-file, entry-count and unpacked-size limits.
8. Verify all dependencies, run bounded health checks, and atomically activate.
9. Retain known-good versions and report activation/rollback outcomes.
10. Handle models separately: explicit consent, immutable source revision, bounded download, digest verification and validation before load.

## Failure codes

At minimum: `unsafe_managed_root`, `managed_root_or_disk_usage_unavailable`, `insufficient_disk_space`, `insufficient_memory`, `runtime_candidate_changed_after_consent`, `runtime_dependency_missing`, `runtime_health_check_failed`, `runtime_activation_failed`, `rollback_failed`, `model_revision_unpinned`, `model_digest_mismatch`, `model_load_failed`.

## Batch A exit criteria

- Dependency closure, managed storage, model separation, preflight, consent and failure states are documented.
- Preflight unit tests cover success, insufficient disk/RAM, unsafe roots and invalid requirements.
- No endpoint or UI invokes preflight yet; no download or installation is enabled.
- Record validation in `docs/history/VALIDATION_LOG.md` only after actual local execution.


## Schema-v2 parser slice (2026-10-24; validation pending)

backend/agent/inference/runtime_manifest_contract.py adds an additive, pure schema-v2 parser. It describes exact SemVer versions, release identity, target dimensions, bounded ZIP/tar.gz metadata, SHA-256, relative typed entrypoint, byte/RAM requirements, exact dependency edges, capability requirements, duplicate/cycle checks, and bounded duplicate-key-rejecting JSON decoding. The parser returns frozen typed dataclasses and performs no I/O.

This parser is not yet connected to RuntimeManifestSignatureVerifier, TrustedRuntimePackageManifestLoader, or the catalog endpoint. Schema v1 remains the only trusted-loader path; candidates remain non-installable. Archive extraction policy is declared but no extractor is enabled. Focused tests were added but have not been executed locally. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

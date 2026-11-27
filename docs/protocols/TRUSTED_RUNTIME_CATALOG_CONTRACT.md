# Trusted Runtime Catalog & Package Resolution Contract

**Status:** Source implemented and focused local validation passed on `main` (95 tests; targeted Ruff, compileall and diff checks). This contract does not enable production runtime acquisition.

## 1. Purpose and boundary

`TrustedRuntimeCatalogResolver` converts an already verified Runtime Manifest v2 into deterministic, exact-target runtime candidates and required dependency closures. It is a pure Backend domain service. It does not fetch a manifest, establish trust, persist replay state, download packages, request consent, install, activate, health-check, or execute a runtime.

The only accepted manifest input is `TrustedRuntimeManifestV2`, produced by `TrustedRuntimeManifestV2Loader`. Structural parsing without detached Ed25519 signature verification, freshness checks and durable anti-replay acceptance is insufficient.

## 2. Candidate selection

Resolution requires:
- exact target tuple: OS, architecture, backend and ABI;
- explicit application semantic version;
- explicit, duplicate-free capability tuple.

A package is eligible only when its signed target matches exactly, the application version satisfies its minimum version, and every required capability is supplied. No target or capability is inferred from release names, filenames, or upstream APIs.

Every result is pinned to the exact signed package version. No latest-version selection, range resolution, implicit upgrade, or fallback is performed.

## 3. Dependency closure

For each eligible root package, resolve required dependencies by exact runtime ID, semantic version and target. Return dependency-first order and include the root package last.

Optional dependencies are not part of the required closure. Every required dependency must also independently satisfy the exact target, minimum application version and required capability set. Missing dependencies, version mismatches, incompatible dependency requirements, duplicate identities, ambiguous roots, and cycles reject that candidate. A rejected candidate is represented by a stable reason code; no partial closure is returned.

## 4. Candidate fingerprint

Fingerprint schema v1 is SHA-256 over canonical UTF-8 JSON (sorted keys, compact separators, ASCII escaping). The identity binds:
- manifest sequence and exact signed payload SHA-256;
- every package in dependency-first closure;
- runtime ID, exact version, release ID and full target;
- minimum application version and artifact URL;
- archive format, exact byte sizes, SHA-256, entry limit and symlink policy;
- entrypoint path and kind;
- resource requirements;
- dependency edges and required capabilities;
- license identifier, source URL, immutable source revision, provenance URL and metadata-completeness state.

Changing any bound value changes the fingerprint. The fingerprint is an identity commitment, not a substitute for signature verification, digest verification, or consent.

## 5. License and provenance metadata

The four signed review fields are `license_id`, `source_url`, `source_revision`, and `provenance_url`. URL safety and schema constraints are enforced by the v2 manifest parser. `review_metadata_complete` is true only when all four are present for every package in the closure.

Presence does not prove the substantive accuracy of a license or provenance assertion. Incomplete metadata remains visible as a non-review-ready candidate; it must not be treated as approval-ready.

## 6. Failure behavior

Invalid trust wrapper, target, application version, or capability input fails the resolution call. A package with an invalid dependency closure is omitted from candidates and returned in rejections with a stable reason code. Resolution has no filesystem, network, process, or persistent-state side effects.

## 7. Explicit non-goals

No production trust roots, endpoint, allowed hosts, replay checkpoint provisioning, install consent UI, acquisition API wiring, downloader, installer, activation, rollback, or model-runtime dispatch is configured or enabled by this contract. Existing acquisition gates remain fail-closed.

## 2026-11-22 — Signed model compatibility profile extension (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Runtime Manifest v2 package records may optionally include:

- model_compatibility.formats: non-empty subset of gguf, safetensors, onnx.
- model_compatibility.architectures: non-empty exact architecture identifiers; no wildcard or alias is inferred.
- model_compatibility.tasks: non-empty subset of the explicit model task IDs.
- model_compatibility.capabilities: must include every model.format.<format> and model.task.<task> capability implied by the declared lists.

This object is part of the signed manifest payload and canonical candidate fingerprint. A package without the field remains a valid general Runtime candidate where the rest of its contract permits, but it cannot be offered as a model-specific install candidate by the compatibility handoff. The manifest draft generator accepts explicit operator declarations and does not infer architecture/task support from a runtime name or executable. Release owners must populate these claims only from reviewed, reproducible runtime evidence and then sign the manifest with the existing release-owned signing process. Production installability additionally requires a signed probe_policy for every package in the dependency closure; the consent provider filters candidates without complete health/capability probes before review or download.

This extension does not change trust roots, allowed hosts, replay state, package artifacts, health probes, or activation policy. Local validation is pending.


## 2026-11-27 — Batch 2: signed catalog and artifact admission contract

Runtime Manifest v2 is the canonical signed install catalog: one signed payload may contain multiple exact Runtime/Version/Target package records. The unsigned runtime_source_catalog.json and the 30-entry discovery catalog remain discovery metadata only and must never authorize acquisition. Each package record binds the exact Runtime ID, SemVer, release ID, OS/architecture/backend/ABI tuple, immutable HTTPS artifact URL, archive format, measured byte counts, SHA-256, safe relative entrypoint, resource bounds, exact dependency edges, capabilities, license, immutable source revision and provenance URL. Production install review additionally requires a signed health/capability probe policy and, for model-specific review, a signed model-compatibility profile.

The v2 parser now admits Linux targets and Linux CUDA alongside existing Darwin/Windows targets. CUDA is rejected on Darwin; Metal remains Darwin-only. This is target-schema support, not a claim that any Linux artifact has been built or approved. The generic installer still accepts only ZIP/TAR.GZ and cannot provision Python wheels, installers, container images or arbitrary scripts.

**Release status remains blocked:** no production private signing key, approved artifact host/endpoint, real target-specific archives, signed release payload, bundled public trust configuration or provisioned production replay checkpoint is present in this repository. Do not generate a production signature with a test key, add private keys to Git, or mark any Runtime installable from discovery metadata. Production candidates remain fail-closed until a release owner supplies and reviews those external inputs.

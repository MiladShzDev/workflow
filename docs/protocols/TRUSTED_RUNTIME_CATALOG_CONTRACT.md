# Trusted Runtime Catalog & Package Resolution Contract

**Status:** Source implemented on `main`; developer-local validation pending. This contract does not enable runtime acquisition.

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

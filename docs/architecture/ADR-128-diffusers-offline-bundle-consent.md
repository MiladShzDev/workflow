# ADR-128 — Source-specific Consent and private intake for Diffusers offline bundles

**Date:** 2026-12-01  
**Status:** Accepted for Batch 3 implementation by explicit project request; source and regression code committed; local validation pending; real installation blocked  
**Related:** ADR-117, ADR-120, ADR-123; Diffusers macOS Offline Installation Implementation Plan

## Context

The Diffusers offline release bundle is a transferred ZIP with a manifest fingerprint, detached archive digest, exact wheel inventory and a fixed macOS arm64 / Metal / CPython 3.14 target. The existing Direct Upstream PyPI candidate is bound to PyPI release metadata and a wheelhouse identity; it cannot represent a transferred archive without conflating two different acquisition and trust models.

The managed offline installer and Runtime Registry already have an offline_bundle source kind, but Runtime Consent previously had no source-specific identity or review/install path for that archive. ADR-117 prohibits client paths and package metadata in the model-source selector flow. The offline bundle import described here is a distinct local file-intake operation, not a model-source selector, model compatibility claim or remote acquisition endpoint.

The bundle's current evidence is integrity-only. Publisher identity and signed-candidate binding are false; manual wheel review is pending; no wheel is security-approved; and the macOS Seatbelt preflight fails with SIGABRT. Archive integrity must not authorize package execution.

## Decision

1. Represent the transferred bundle as a distinct Runtime Consent source kind, offline_bundle. Never reuse or synthesize the direct_upstream_pypi candidate identity.
2. Expose a dedicated authenticated local Desktop API for explicit offline archive intake. It accepts only a selected local archive path and a lowercase detached SHA-256. The path is an intake handle only; it is not persisted as candidate identity or returned as a download URL. Backend copies the selected bytes into private app-state storage under a content-addressed filename and independently verifies the archive.
3. Bind the durable Consent identity to the exact bundle fingerprint, archive SHA-256, archive size, candidate fingerprint, target and CPython version. Persist and deserialize this identity using a source-specific exact schema; all other source kinds reject offline bundle fields.
4. Resolve the current review from the digest-addressed stored archive at decision time. Re-verify the same archive and the installed-version baseline immediately before consuming any one-time approval. A changed/missing archive or changed baseline requires a new review.
5. Route an eligible approved candidate only through the existing RuntimeManifestV2Installer.install_diffusers_offline_bundle lifecycle. Do not create a parallel installer, Registry, activation controller or inference path. The API must verify the resulting inactive Registry record against the exact consented bundle provenance.
6. Keep approval fail-closed until the required wheel-by-wheel human security review is approved and the supported deny-network execution-isolation preflight is available. The current review reports approval_ready=false and installable=false; approve is rejected with DIFFUSERS_OFFLINE_SECURITY_REVIEW_REQUIRED. Decline/defer remain available.
7. Never fall back to unsandboxed package execution. Bundle digest/fingerprint verification does not prove publisher identity, signature, malware safety, license approval or installability.

## Rationale

A source-specific identity prevents an archive from being substituted while reusing a PyPI review or an old approval. Private content-addressed storage gives the Backend a stable local object to re-verify without trusting a mutable external path after review. Revalidation at decision and install boundaries closes the time-of-check/time-of-use gap. Reusing the existing managed installer preserves the Runtime lifecycle and Registry transaction boundary.

The local path exception is deliberately narrow: it applies only to explicit import of a transferred offline ZIP through the authenticated local Desktop API. It does not relax ADR-117's no-client-path rule for model-source selection, does not accept client-supplied package inventory/target claims, and does not enable arbitrary URLs or remote download.

## Consequences

- Runtime Consent identity, durable serialization, provider review/resolve/install dispatch, local API response and Registry publication validation now have an offline_bundle-specific branch.
- Bundle storage is private and digest-addressed under the application state root. Existing digest entries are not overwritten; the newly selected source bytes are still hashed before an existing entry is reused. Persistent storage is bounded to four published archives, 2 GiB aggregate bytes and eight total store entries, including interrupted temporary entries.
- The review response explicitly reports integrity-only trust, publisher_identity_verified=false, signed_candidate_bound=false, security_review_status=not_approved, execution_isolation_status=preflight_required, approval_ready=false and installable=false.
- The installer path is wired but cannot currently consume an approval because the security gate is intentionally closed. A future security-review workflow must provide trusted, exact-bundle review evidence before this gate can be lifted.
- Desktop file-picker/selection and presentation integration remains Batch 4. This ADR does not claim a completed end-user UI flow.
- Local pytest, Ruff, compileall and diff-check for this Consent/store/API slice are pending. The known target-host Seatbelt SIGABRT remains an installation blocker. No real package execution, installation, Registry publication, Runtime activation or inference is accepted.

## Implementation anchors

- Private store: 72cf2d7567e63ad624bae4aec0ed013238e99f41, capacity hardening 0c5abdbea269252e5c519bfff90516d2bf389f16 private-mode enforcement 75022ea7b7f436c1b59ac7d95a92b207e2c4515a and inventory-pattern correction 778177542c75b26b2cc46340080dff3d95c24fc9
- Consent workflow: 406979015c316c065d81f131670f15602d9dd94a, 7378e613667f65335740d8ad4e362c8dc9e6036e and 9fe67c350c5c562d456e8492fcf1b125fa87ee04
- Provider: 0a6910f2396b8bd04fffbe66bed47886be99cf1a
- API: f261193a8641fdaa6c05eb325ca76dd0f7915bf3 and installability derivation 735ae8093253284b930fe2c4ed9bf997009f8e72
- Regression suites: 1bdd38941ced058a9e5e1a8e340952030ab59c0d and capacity regression e32f07b7193dd7a3c73aac8f3a4f3a39fb05be18; workflow 99b83e6d31f72f1e257aafd50d48ed12a5e039cd; provider 07a9c384fb8e3a5ea4f1a14a1b30ff727d3def3b and 1d78d426bff777fc3e7e2ac8ba9827f573f96e7b; API 7fe1509b8e8454f50c3becd5ecd5ef0cabdb3f03

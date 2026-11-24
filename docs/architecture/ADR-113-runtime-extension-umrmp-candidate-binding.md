# ADR-113 — Bind signed Runtime Extension plans to UMRMP v2 candidates

**Status:** Accepted — source implementation committed; developer-local validation pending  
**Date:** 2026-11-24

## Context

Runtime Extension Descriptor v1 and the existing UMRMP Runtime Manifest v2 are distinct signed contracts. Descriptor v1 expresses publisher identity, source artifact claims, target requirements, dependencies and an installer vocabulary. Manifest v2 carries additional install-critical fields that Descriptor v1 does not define, including archive extraction limits, unpacked size, entrypoint, resource limits, application-version policy, required capabilities and signed health/capability probe policy.

The UMRMP v2 loader accepts only an exact detached-signed Manifest payload and applies freshness and durable anti-replay checks. The catalog resolver then creates exact candidates and dependency closures. The existing consent workflow and installer consume those candidates.

Synthesizing a Manifest v2 document from a Descriptor would require inventing missing security-sensitive fields and a signature that the Extension publisher does not possess. It would bypass the release-owned Manifest trust boundary.

## Decision

Do not synthesize or sign a Manifest from Descriptor data. Instead, bind the publisher-verified Descriptor dependency plan to one exact candidate from the independently trust-verified current Manifest v2 catalog.

The binding requires:
- every submitted descriptor to pass exact-byte Ed25519 verification, active key/publisher binding and descriptor revocation checks;
- every descriptor source kind/origin and any connector-pinned repository to be admitted by an app-owned registered source connector;
- host requirements and dependency closure to resolve against measured local host facts;
- exact root runtime ID/version and target agreement with the signed catalog candidate;
- exact source-repository, artifact URL, SHA-256, byte size and supported archive media-type agreement for every required package in the dependency closure;
- exact dependency metadata agreement between each Descriptor and its signed Manifest package;
- the supported `archive-installer.v1` operation sequence only;
- complete signed review metadata and a signed probe policy for every package.

The resulting review is stored in the existing short-lived server-side Runtime Consent session. The existing candidate-bound decision endpoint performs fresh signed-manifest/replay/candidate revalidation. Approval continues through the existing durable one-time decision, install-operation manager, resumable downloader and `RuntimeManifestV2Installer`, publishing packages inactive. No install, activation or execution occurs during review.

## Consequences

- Descriptor signatures and Manifest signatures remain separate trust decisions; the bridge proves package identity/metadata agreement, not that both trust roots represent the same legal publisher.
- Missing Manifest v2 fields are supplied only by the signed Manifest. Missing or contradictory fields reject the bridge.
- A descriptor with unsupported installer operations cannot enter the existing archive installer.
- The current llama.cpp connector does not provide signed Descriptor envelopes and the checked-in Release trust configuration is empty. Therefore the new endpoint is not currently usable with live upstream discovery; this is intentional fail-closed behavior.
- The existing generic UMRMP review/decision/install flow is reused; no second installer or parallel consent store is introduced.

## Validation

Focused Backend Ruff, unittest and compileall are pending developer-local execution. Exact commands are recorded in `docs/history/VALIDATION_LOG.md`.

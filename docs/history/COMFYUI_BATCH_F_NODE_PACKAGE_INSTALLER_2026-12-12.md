# Batch F — UMRP-consented ComfyUI node package acquisition and immutable publication

**Architecture:** ADR-144 — Universal Video Model-Family Driver Architecture
**Branch:** `main`
**Status:** PACKAGE INSTALLER FOCUSED VALIDATION PASS; UMRP API INTEGRATION VALIDATION PENDING (2026-12-12)

## Delivered

- The pre-install Runtime/node-set binding now produces a normal `RuntimeConsentReview` identity whose candidate fingerprint is the composite binding fingerprint. The one-time decision therefore covers the exact signed Runtime candidate and exact recursive node-package plan together.
- Review details expose each package ID/version/fingerprint, immutable Git source revision, license, provenance, file count and byte count. The current catalog is re-resolved before a review is accepted.
- `ComfyUINodePackageSetInstaller` consumes the existing `RuntimeConsentDecisionStore` approval exactly once before acquisition. It rejects stale review/binding data and does not create another consent journal.
- Acquisition is restricted to exact GitHub repository URLs and immutable 40/64-character source revisions. Each manifest file is fetched individually from `raw.githubusercontent.com`; redirects, non-200 responses, size drift and SHA-256 mismatch fail closed. No archive extraction is used.
- Files are staged in a private directory and published as immutable package-ID directories with atomic per-package renames under a cross-process file lock. Existing directories are reused only after the package verifier confirms their exact catalog closure. A retry can safely continue after a process interruption without overwriting an installed package.
- The final published dependency closure is re-measured by `ComfyUINodePackageVerifier` and compared with the pre-consented plan and Runtime/node-set binding.

## Security boundary

This increment only acquires and publishes inert files. It does not import Python, execute Custom Nodes, run prestartup scripts, start ComfyUI, activate a Runtime, or claim OS isolation. The existing macOS Helper/XPC isolation gate remains mandatory before any Python Custom Node execution. Runtime installation and node-package publication remain separate identities; no fake Runtime Registry records are created.

## Validation

The package installer/UMRP binding source slice passed developer-local validation on `56b83a6fe60d67bf57373846543ab105108912b5` (122 tests, Ruff clean, compileall and diff-check clean). The subsequent UMRP API/service integration and its new regression tests are committed separately; validation of that newer source is pending. No Custom Node execution or production image/video Driver support is claimed.

## UMRP API/operation integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend now exposes the ComfyUI node-package review API and dispatches approved inert package publication through the existing Runtime consent and durable operation authorities. The review endpoint accepts only a Runtime version and root package IDs; all candidate/catalog metadata is server-owned. A pre-startup registration hook is available, but no production node catalog records are registered by default, so the route remains fail-closed. API/service regression tests are committed; focused local validation is pending. No Custom Node execution, Helper/XPC isolation or production image/video Driver support is claimed.

## 2026-12-12 — Batch F ComfyUI node package acquisition/publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the existing UMRP one-use consent binding for an exact ComfyUI Runtime plus node-package closure and a package installer that acquires immutable GitHub source files by pinned revision, checks each declared size/SHA-256, atomically publishes inert package directories under a cross-process lock, and re-verifies the complete closure. No Custom Node Python is imported or executed; process isolation and Driver/API integration remain pending. Local validation is pending.


undefined

## 2026-12-12 — Batch F ComfyUI UMRP API/operation integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the ComfyUI node-package review endpoint under the existing Runtime Consent API. The request supplies only an exact Runtime version and app-catalog root package IDs; candidate, recursive package plan, source provenance and review details are resolved by Backend-owned authorities. Review context is retained server-side, decision-time revalidation re-resolves the signed ComfyUI Runtime candidate and exact node catalog plan, and approval starts the existing durable `RuntimeInstallOperationManager`. The runner invokes the inert package installer, which consumes the existing one-use `RuntimeConsentDecisionStore` approval. The app exposes `register_comfyui_node_admission_catalog()` for a release-owned immutable catalog before startup. No production catalog records are registered by default, so the endpoint remains fail-closed until such a catalog is supplied. This integration does not execute Custom Nodes or enable image/video Drivers. New service/API tests are committed; developer-local validation is pending.

# Unified Model Runtime Management & Provisioning Contract (UMRMP)

**Status:** Batch 01 and Batch 02 source committed and developer-validated within their documented focused automated scopes. Batch 02: 20 focused tests and 46 adjacent regression tests PASS; compileall and Ruff PASS. Runtime acquisition remains governed by the existing consent contract and must remain fail-closed.

## Purpose

Define one Backend-owned lifecycle for runtimes required by local model capabilities. The contract separates runtime executable packages from model artifacts and separates installed-runtime inventory from inference-time executable resolution.

## Architectural boundaries

- **Managed Runtime Inventory:** durable metadata for exact installed runtime versions and target identities. It does not download, install, inspect executable bytes, or execute a runtime.
- **Runtime Resolver:** the existing `RuntimeRegistry` in `backend/agent/inference/runtime.py`; it resolves an already-configured executable for inference. It is not the durable inventory.
- **Runtime Catalog and Trust:** the existing signed-manifest loader and catalog review boundary. Untrusted catalog data is never an install source.
- **Consent and Acquisition:** `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; exact candidate-bound consent is required for each acquisition attempt.
- **Model Lifecycle:** model artifacts remain independently managed data. Runtime registration does not import, mutate, select, or activate a model.

## Canonical runtime identity

An installed runtime record is uniquely identified by:

`runtime_id + version + (os_name, architecture, backend, abi)`

The record additionally binds the exact package SHA-256, signed manifest sequence and digest, and candidate fingerprint used for review. Package directory and executable entrypoint are stored only as safe relative paths beneath the managed runtime root. Absolute filesystem paths, download URLs, credentials, and user-supplied install paths are not registry fields.

## Lifecycle ownership

The target lifecycle is:

`inspect model → resolve required runtime → review trusted candidate → obtain request-scoped consent → acquire and verify package → install and health-check → register installed runtime → activate exact runtime → verify inference capability`

No stage may infer completion from an earlier stage. In particular:
- Catalog presence is not installation.
- A registry record is not executable health.
- Installed is not active.
- Runtime activation is not proof that a particular model/task is compatible.
- Model download consent is not runtime installation consent.

Startup must not initiate network access, provision registry state, download, or install runtimes.

## Batch plan

1. **Batch 01 — Runtime Registry & Data Model:** define immutable runtime identity/record types and a private durable inventory; preserve the existing inference resolver unchanged.
2. **Batch 02 — Model Inspection & Compatibility Resolution:** map model format/task requirements to explicit runtime capabilities without claiming compatibility from metadata alone.
3. **Batch 03 — Trusted Runtime Catalog & Package Resolution:** resolve exact host-compatible package candidates from verified manifests and dependency closures.
4. **Batch 04 — User Consent & Approval Workflow:** bind each approval/decline to the exact reviewed manifest and candidate identity.
5. **Batch 05 — Runtime Downloader & Secure Installer:** bounded retrieval, digest verification, safe staging and package publication.
6. **Batch 06 — Runtime Activation, Health Check & Rollback:** atomically activate a verified installation and preserve the prior working runtime on failure.
7. **Batch 07 — Runtime Operation Lifecycle & Recovery:** expose durable progress, cancellation, restart recovery and deterministic terminal states.
8. **Batch 08 — Model Runtime Integration & End-to-End Acceptance:** connect model workflows to the shared runtime lifecycle and validate packaged end-to-end behavior.

Batches are sequential. A later batch must not bypass the contracts and acceptance gates of an earlier batch.

## Batch 02 implementation boundary

Implemented source:
- `backend/agent/inference/model_runtime_compatibility.py`: engine-neutral `ModelRuntimeInspector`, immutable capability requirements, declarative runtime capability profiles, exact-target `RuntimeCompatibilityResolver`, and explicit unsupported/result states.
- `backend/tests/test_model_runtime_compatibility.py`: focused inspection, unsupported-state, capability and platform/ABI matching tests.
- `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`: normative inspection and compatibility contract.

The initial inspector consumes only the existing approved-root GGUF parser. It requires an explicit task; task is never inferred from architecture or filenames. Safetensors and ONNX remain recognized-but-unsupported because no bounded metadata parser is integrated for them. Runtime profiles are injected declarative inputs; no runtime-specific adapter/catalog is selected or claimed compatible by default.

Matching requires exact OS, architecture, backend and ABI equality, plus format, architecture, task and every required capability. The resolver returns all matching profiles and rejection reason codes; it does not select a runtime version, inspect installed inventory, activate, or execute anything. No API, Desktop, startup, inference dispatch or acquisition wiring is included.

Focused developer-local validation is pending; see `docs/history/VALIDATION_LOG.md`.

## Batch 01 implementation boundary

Implemented source:
- `backend/agent/inference/runtime_registry.py`: immutable `RuntimeRecord` and `ManagedRuntimeRegistry`.
- `backend/tests/test_runtime_registry.py`: focused contract tests.

The registry:
- requires an already-existing absolute application state root and does not create it;
- persists schema-versioned JSON atomically with private file permissions;
- rejects symlinked registry/root paths, malformed or duplicate JSON keys, duplicate identities, unsafe relative paths and invalid digests;
- allows multiple installed versions for one runtime/target but at most one metadata record marked active for that runtime/target;
- binds installed package and manifest identities without storing model paths or arbitrary absolute executable paths;
- does not invoke the existing resolver, updater, downloader, health check, activation pointer, API or Desktop UI.

The existing inference-time `RuntimeRegistry` remains unchanged and continues to resolve only an already-configured executable. No runtime acquisition is enabled by Batch 01.

## Acceptance gates

Batch 01 is source-complete only when its focused tests, compile check and Ruff check pass locally. The following remain outside Batch 01 acceptance: real runtime installation, active-pointer synchronization, health-check execution, model compatibility, inference, Desktop consent UX and packaged application behavior.

Runtime acquisition remains disabled until all consent, trust, installer, activation, rollback and packaged lifecycle gates in the existing contracts are satisfied.

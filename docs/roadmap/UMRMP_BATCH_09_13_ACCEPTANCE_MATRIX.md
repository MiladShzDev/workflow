## 2026-11-23 — Normalize imported package and loose-folder inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The separate `GET /models/local-packages` inventory now uses schema version 2. Verified imported package entries and discovered loose model folders expose stable discovery and inspection state without claiming format compatibility or inference readiness. Loose-folder traversal now enforces a maximum depth of 32, a 20,000-file bound and a 2 TiB aggregate-size bound; symlink directories are excluded and existing package marker/file digest-size/path checks remain in force. The API remains read-only and does not mutate user model files.

Regression coverage was added for a digest-verified imported package and an unverified loose folder. This source change is part of Batch 09; local Backend validation remains pending.
# UMRMP Batches 09–13 — Acceptance Matrix

**Source baseline:** `main` after the 2026-11-23 implementation commits.  
**Validation status:** source committed; developer-local validation pending.  
**Operational E2E status:** blocked until a real signed, host-targeted runtime package is configured and accepted.

## Current evidence-backed vertical

| Model format | Inspection | Runtime adapter | Task | Managed package acquisition | Operational inference |
|---|---|---|---|---|---|
| GGUF | Bounded GGUF metadata parser | `llama.cpp-cli` | `text_generation` | No installable signed candidate is configured in the current repository state | Existing opt-in real-model smoke test exercises download and generation with a separately configured executable |
| Safetensors | Bounded header and adjacent config architecture inspection | None | Task remains explicit; no adapter | Not installable through current managed runtime catalog | Not supported for managed inference |
| ONNX | Recognized inventory format; no ONNX graph inspector registered | None | Unresolved unless trusted source metadata supplies it | Not installable | Not supported |
| Other package formats | Preserved as unknown/unsupported when represented by a verified package manifest; arbitrary files are not promoted to models | None unless an app-owned adapter is registered | Explicit metadata only | Not installable without a signed package | Not supported |

## Required validation suites

Run from `backend/`:

```bash
.venv/bin/python -m unittest \
  tests.test_native_inference_api \
  tests.test_model_runtime_compatibility \
  tests.test_runtime_consent_provider \
  tests.test_runtime_inference_adapters \
  tests.test_native_inference_batch09_13_acceptance \
  tests.test_runtime_consent_api \
  tests.test_runtime_install_operations \
  tests.test_runtime_activation_api \
  tests.test_runtime_activation_controller \
  tests.test_native_inference_real_model_e2e -v
```

The real-model test is opt-in and requires its documented immutable Hugging Face model coordinates plus an executable configured through `MYAGENT_LLAMA_CPP_EXECUTABLE`. It proves real model generation through that executable; it does **not** prove managed runtime installation or activation.

Run from `desktop/`:

```bash
flutter test \
  test/discovery_runtime_section_test.dart \
  test/native_inference_tuning_settings_test.dart \
  test/native_inference_service_test.dart

flutter analyze \
  lib/screens/native_inference_screen.dart \
  lib/screens/discovery_runtime_section.dart \
  lib/services/native_inference_service.dart
```

## Batch-specific acceptance mapping

- **09 — Inventory:** `test_native_inference_api` verifies versioned managed-model and local-package inventories, safe symlink exclusion, bounded loose-folder traversal, Safetensors header/config inspection, and explicit ONNX unsupported status. Package-manifest discovery remains constrained to validated package completion markers and contained paths.
- **10 — Recommendations:** `test_runtime_consent_provider` verifies a compatible candidate without a signed probe policy remains visible with an explicit installability reason. Desktop widget tests verify per-candidate install gating.
- **11 — Adapter/lifecycle:** `test_runtime_inference_adapters` and this matrix test verify only the explicitly registered GGUF/text-generation adapter is dispatchable. Existing consent, operation, activation, recovery and rollback suites cover lifecycle contracts.
- **12 — Desktop workflow:** Discovery Runtime consumes candidate-specific compatibility/installability/adapter facts; a non-installable compatible candidate remains visible and cannot start installation.
- **13 — End-to-end:** existing real-model smoke and lifecycle tests are component evidence, not proof of a single managed download → signed install → activate → health → exact-model inference chain.

## Explicit blockers — do not infer completion

- `desktop/macos/Runner/runtime-acquisition-config.json` is currently `{}`.
- `backend/agent/inference/runtime_source_catalog.json` is discovery-only; upstream release assets are not signed install authorization.
- No additional engine vertical (Safetensors, ONNX, speech, image/video) has a registered managed inference adapter and complete signed package lifecycle evidence.
- The opt-in real-model smoke test uses a separately configured executable; it does not establish managed runtime acquisition.
- Full Batch 13 acceptance remains open until a real signed immutable artifact, trust/replay inputs, dependency closure, probe policy and host-specific local E2E evidence are supplied.

No test result is marked PASS in this document. Record developer-local command output in `docs/history/VALIDATION_LOG.md` after execution.

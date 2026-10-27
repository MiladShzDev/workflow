# Audit: Retiring Runtime Catalog and Installer for Bundled macOS Engines

**Date:** 2026-10-27  
**Scope:** Read-only audit for the ADR-066 macOS Apple Silicon bundled-engine direction.  
**Audited base:** main at 19147d822c796eb54b7516deca74ef749b677eee.  
**Status:** AUDIT COMPLETE; IMPLEMENTATION NOT STARTED; LOCAL VALIDATION NOT RUN.

## Objective

Remove inference-engine discovery, runtime-catalog checks, runtime-engine downloads/installations, and source-build fallback from the macOS app path. Keep model-weight acquisition and local model inventory as separate workflows. Do not remove execution components required by the current GGUF adapter until a verified bundled-engine replacement exists.

## 1. Backend routes and registration

| File | Finding | Recommended disposition |
|---|---|---|
| backend/main.py | Imports api.runtime_setup.router as runtime_setup_router and includes it in the app. | Remove import and registration when source-build fallback endpoints and their tests are retired. |
| backend/api/runtime_setup.py | Defines GET /api/v1/native-inference/runtime-setup/diagnostics, POST /api/v1/native-inference/runtime/build-tools/install, and POST /api/v1/native-inference/runtime/build/source. | Retire the router and module after Desktop consumers and regression tests are migrated/removed. These are source-build/tool-install features, not the bundled-engine runtime contract. |
| backend/api/native_inference.py | Still defines GET /runtime-catalog/official-sources, POST /runtime-catalog/check, POST /runtime/install, POST /runtime/install/operations, GET /runtime/install/operations/latest, GET /runtime/install/operations/{operation_id}, POST /runtime/install/operations/{operation_id}/cancel, and POST /runtime/security/setup. Installer/download helper logic also remains. | Remove engine catalog/install/security-provisioning endpoints and only helpers/imports used exclusively by them. Preserve unrelated model APIs. |
| backend/api/native_inference.py | Also provides /models, /ollama/models, /hugging-face/catalog/*, /models/recommendations, /ollama/catalog/search, /hugging-face/review, /hugging-face/download, /ollama/pull, /ollama/generate, and /gguf/generate. | Do not delete model catalog/download/pull APIs as part of engine-catalog retirement. They manage model artifacts or delegate model ownership to Ollama, not inference-engine binaries. Re-evaluate /gguf/generate only as part of replacing the current llama.cpp adapter with a verified bundled adapter. |

## 2. Runtime modules and execution dependencies

The current backend/agent/inference tree includes these legacy acquisition/trust modules:
- official_runtime_catalog.py
- runtime_downloader.py
- runtime_install_operations.py
- runtime_install_request.py
- runtime_manifest_contract.py
- runtime_manifest_fetcher.py
- runtime_manifest_loader.py
- runtime_manifest_signatures.py
- runtime_manifest_trust.py
- runtime_manifest_v2_dependencies.py
- runtime_manifest_v2_loader.py
- runtime_manifest_v2_update.py
- runtime_candidate_identity.py
- runtime_consent.py
- runtime_packages.py
- runtime_resource_preflight.py
- runtime_update.py

Do not delete the entire family in one step. The execution boundary also includes runtime_bootstrap.py and runtime.py, and the current native inference path uses RuntimeRegistry. Retain execution/adapter components until the bundled-engine adapter replaces them and real local inference passes.

The module inventory does not prove every file is exclusively installer code. Before deletion, inspect all imports and references across application code, tests, CLI/release scripts, packaging, and documentation.

## 3. Desktop residual code

| File | Finding | Recommended disposition |
|---|---|---|
| desktop/lib/services/runtime_setup_service.dart | Contains HTTP clients for diagnostics, official source discovery, build-tools installation, and source builds. | Remove after checking remaining imports and tests. |
| desktop/lib/screens/runtime_setup_fallback_section.dart | Dedicated UI for the source-build fallback remains in the repository. | Remove if no longer mounted/referenced; verify imports and widget tests. |
| desktop/lib/screens/native_inference_screen.dart | Still contains runtime-catalog state fields/methods and legacy UI methods, including catalog refresh and official-runtime-source sections. It also contains separate model-catalog and model-download flows. | Remove engine-catalog/source-discovery/install state, methods, and widgets. Preserve model catalog and model-weight UI. Inspect final widget composition to determine whether legacy widgets are mounted or dead code. |
| desktop/lib/services/native_inference_service.dart | Still exposes checkRuntimeCatalog() and validates signed runtime-catalog responses alongside model operations. | Remove runtime-catalog client and related tests; retain model inventory, model download/pull, and inference methods required by bundled integration. |

## 4. Tests to classify before cleanup

At minimum, inspect:
- backend/tests/test_runtime_setup.py
- backend/tests/test_official_runtime_catalog.py
- backend/tests/test_official_runtime_discovery_api.py
- backend/tests/test_runtime_catalog_check_api.py
- backend/tests/test_runtime_install_operations.py
- backend/tests/test_runtime_release.py
- backend/tests/test_verify_runtime_release.py
- backend/tests/test_native_inference_api.py
- backend/tests/test_native_inference_download_api.py
- backend/tests/test_native_inference_real_model_e2e.py
- backend/tests/test_gguf_inference.py
- backend/tests/test_llama_cpp_adapter.py
- desktop/test/native_inference_service_test.dart
- Native Inference screen/widget tests under desktop/test/screens/.

The first group focuses on the legacy runtime acquisition/trust lifecycle. Other tests may cover shared status, model artifacts, or execution and must not be deleted wholesale. Verify each test's imports and assertions before deciding its disposition.

## 5. Must-retain boundaries

1. Model weights are not engine runtimes. Preserve Hugging Face model metadata/review/download paths and their explicit consent, pinned revision, and digest validation.
2. Ollama owns Ollama model storage. Preserve local Ollama discovery, explicit pull, and generation flows unless a separate product decision changes them.
3. Current inference is not yet backed by bundled binaries. Do not remove the only working adapter/registry path before a bundle-aware replacement exists; readiness and generation must remain fail-closed for the bundled-engine path.
4. Inventory metadata is not packaging evidence. Keep readiness flags false until bundle paths, arm64/dependency checks, signature/digest verification, and engine-specific smoke tests are evidenced.
5. ADR-066 targets macOS Apple Silicon. If other OS targets remain supported, removal/gating must be platform-aware.

## 6. Recommended implementation order

1. Add a bundle-aware local engine inventory/adapter boundary and regression tests; do not rely on PATH or remote discovery.
2. Remove the legacy runtime-catalog/source-discovery UI and RuntimeSetupService; verify the screen no longer references those controls.
3. Remove the runtime_setup router from backend/main.py and retire backend/api/runtime_setup.py plus focused tests after reference checks.
4. Remove runtime catalog/install/security endpoints from backend/api/native_inference.py and the now-exclusive downloader/manifest/install modules only after a repository-wide reference check.
5. Preserve model acquisition and Ollama endpoints; update model/runtime storage status if the obsolete managed runtime directory is no longer required.
6. Run focused Backend tests and Flutter analyzer/tests locally; then package and smoke-test on Apple Silicon. CI-only evidence is not local validation.
7. After implementation validation, update docs/00_PROJECT_CONTEXT.md, docs/history/VALIDATION_LOG.md, docs/history/CHANGELOG.md, and MYAGENT_PROJECT_CONTEXT_UPDATED.md. This audit does not claim any test pass.

## Validation evidence and limits

- Inspected repository contents for main, backend/api/native_inference.py, backend/api/runtime_setup.py, Desktop service/screen files, backend test listings, and the ADR-066 bundled-engine protocol.
- This was a remote source audit only. No local checkout, git status, test command, Flutter analyzer, macOS build, signature check, or Apple Silicon inference smoke test was executed.
- Status: AUDIT COMPLETE / IMPLEMENTATION OPEN / LOCAL VALIDATION NOT RUN.

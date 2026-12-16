# Runtime Engine Acquisition Retirement — Audit and Implementation Record

**Date:** 2026-10-27  
**Branch:** `main`  
**Scope:** Retire the active engine runtime catalog/install and source-build fallback paths; preserve model acquisition and local execution boundaries.  
**Status:** Source changes committed; local validation blocked/not run.

## Implemented

- Removed `runtime_setup_router` registration from `backend/main.py`.
- Deleted `backend/api/runtime_setup.py` and its dedicated API tests.
- Removed runtime engine catalog discovery/check, runtime install/operation recovery/cancel, and runtime security setup endpoints from `backend/api/native_inference.py`.
- Removed the runtime-only HTTP artifact downloader and target-rejection helpers from that API module.
- Removed Desktop runtime catalog/source links, install progress/cancellation/recovery, and security-state UI from `desktop/lib/screens/native_inference_screen.dart`.
- Removed matching runtime acquisition methods from `desktop/lib/services/native_inference_service.dart`.
- Deleted `desktop/lib/services/runtime_setup_service.dart` and `desktop/lib/screens/runtime_setup_fallback_section.dart`.
- Removed API tests that asserted retired endpoints and Desktop tests that depended on removed methods. Added regression assertions that the legacy routes are absent.
- Updated status metadata to report `bundled_engine_only`, `application_bundle`, and `BUNDLED_RUNTIME_NOT_VERIFIED`; an external executable is not reported as a verified bundled engine.
- Preserved model catalog/search/review/download APIs, Ollama discovery/pull/generation, managed model inventory, and fail-closed inference readiness.

## Explicitly not done

- Legacy internal runtime manifest/installer/release modules and some unit tests remain. They require a separate reference audit before deletion because some may still support release preparation or shared trust contracts.
- No engine binaries or build phases were added. No engine is claimed to be bundled, signed, notarized, or smoke-tested.
- The UI and Backend route removal is source-level only; the current execution adapter has not been replaced with verified bundle-aware adapters.

## Validation evidence

- GitHub Contents inspection confirmed the active source files no longer contain the retired route paths and Desktop client method names. The route-retirement regression tests were added but **not executed**.
- Attempted local checkout command: `git clone --depth 1 https://github.com/MiladShzDev/workflow.git /tmp/workflow-validation`.
- Result: **FAIL / ENVIRONMENT BLOCKED** — `Could not resolve host: github.com`.
- Not run: Backend unit tests, Python compile checks, `git diff --check`, Flutter analyzer/tests, macOS build/signing, Apple Silicon architecture checks, and engine-specific inference/transcription smoke tests.
- Acceptance status: **SOURCE CHANGES RECORDED; VALIDATION NOT RUN; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.**

## Main-branch commits

- `48a311459f8c9bcff3c1d3a825b16611f44510ba` — unregister runtime setup router.
- `97b8a9854595ed9f873dd2bee6eec3ac134bb7cf` — remove runtime catalog/install/security routes.
- `2ff6a51a4a91bc5a322acf45ad34471c1ebdcda6` — remove legacy runtime acquisition UI.
- `df8b1bf7e2cd48b17c7b8ae2ebf89e66d81c549b` — remove Desktop runtime acquisition client methods.
- `89279c4b3642d40e3d5974185b1d8b06eb3fefde` — remove runtime artifact downloader helpers.
- Additional test/deletion/docs commits are recorded in `docs/history/VALIDATION_LOG.md`.

## Follow-up contract/UI corrections on main

- `27670a7fc01f922f7516299673ef3295c716c3f4`, `3fc0b4b1b8bb48c87bd120c9869656777b23fd69`, `9f822b957f5cbd8a63a17e523b27e769acefe6c2`, `9b47753c07812ef50ca0238042ee01e1cf4152d7`: status reports bundled-only distribution and keeps readiness false until the bundled runtime is verified.
- `ea01533550574c8bf017145e96be887fce4c24bf`, `aeedcb9e991f4558fdde0dc64e6f5ea3d05a685e`: remove tests for the retired runtime downloader and preserve test fixture imports.
- `aa1e2cb605b868ca845e5cfb4c65a3f4f10557ab`, `65f8cdedfe338d2a146a9f8168088b9a83c4ee06`, `51108ad529f7e411e862f06a11fc9844ebcf8e72`: clarify no-acquisition service/startup contract and make managed-storage UI model-only.
- Implementation checkpoint before this documentation-only follow-up: `51108ad529f7e411e862f06a11fc9844ebcf8e72`.

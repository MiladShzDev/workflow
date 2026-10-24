# Local validation evidence — Runtime Manifest v2 catalog review — 2026-10-24

**Source:** developer-provided terminal output in the project conversation.

**Commands reported from `backend/`:**
- `python -m unittest tests.test_runtime_manifest_v2_loader tests.test_runtime_manifest_signatures tests.test_runtime_manifest_contract tests.test_native_inference_api` — **44 tests passed**.
- `python -m compileall agent tests` — completed; no compile errors shown.
- `git diff --check` — completed; no errors shown.
- `python -m unittest discover -s tests` — **Ran 1877 tests in 7.670s; OK (skipped=5)**.

**Evidence limits:** output contains expected diagnostic/error-path logging from tests, including mocked exceptions and resource warnings. The suite ended with OK. This is developer-reported local evidence, not an independently executed test run by the assistant. It does not prove packaged Desktop E2E, Runtime download/install, model artifact download, model loading, or real generation.

**Acceptance status:** source-level trusted v2 catalog review has local backend regression evidence. Runtime v2 installation/activation and Native Inference remain **OPEN / NOT ACCEPTED**.

## Follow-up validation — model artifact downloader — 2026-10-24

**Source:** developer-provided terminal output in the project conversation, after commit `6d80984275af97340fee3eaceb634413b6bafc24` fixed a macOS canonical temporary-path expectation in the API test.

**Commands reported from `backend/`:**
- `python -m unittest tests.test_model_artifact_downloader tests.test_native_inference_download_api tests.test_hugging_face_review tests.test_native_inference_api` — **23 tests passed**.
- `python -m compileall agent tests` — completed; no compile errors shown.
- `git diff --check` — completed; no errors shown.
- `python -m unittest discover -s tests` — **Ran 1887 tests in 7.161s; OK (skipped=5)**.

**Evidence limits:** developer-reported local results, not independently executed by the assistant. This validates backend tests and syntax only; it does not demonstrate the actual Hugging Face network download, UI integration, cancellation, packaged Desktop E2E, model loading, or real inference. The download API must still bind the requested artifact digest and identity to fresh, reviewed source metadata before the downloader is considered safe for end-user use.

**Acceptance status:** downloader implementation has passing local backend regression evidence. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.

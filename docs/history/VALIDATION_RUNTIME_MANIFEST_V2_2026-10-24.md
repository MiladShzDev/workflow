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

## Follow-up validation — source-metadata-bound model download — 2026-10-24

**Source:** developer-provided terminal output from local validation in `backend/`, after commits `622082ff28bb94ca9ddefdcfd2283771ae9316bd` and `6449093225265b030779a7ec462d9e02614d08c2`.

**Commands reported:**
- `python -m unittest tests.test_native_inference_download_api tests.test_model_artifact_downloader tests.test_hugging_face_review tests.test_native_inference_api` — **25 tests passed**.
- `python -m compileall agent tests` — completed; no compile errors shown.
- `git diff --check` — completed; no errors shown.
- `python -m unittest discover -s tests` — **Ran 1889 tests in 7.502s; OK (skipped=5)**.

**Evidence limits:** results were reported by the developer and not independently executed by the assistant. These tests do not demonstrate a real network artifact download, Flutter UI integration, cancellation, packaged Desktop E2E, model loading, or generation.

**Acceptance status:** source-metadata binding has passing local backend regression evidence. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Follow-up validation — atomic no-overwrite artifact publication — 2026-10-24

**Source:** developer-provided terminal output in the project conversation, after commits `6ae041c596c0fc2d322de34d63d577f545e63041`, `077d67a7d09bb4af26a7e6fe78980c20d0ac8505`, and `65742c920cf97b65cb14b17d74f7f7368cdad3af`.

**Commands reported from `backend/`:**
- `python -m unittest tests.test_model_artifact_downloader` — **6 tests passed**.
- `python -m unittest tests.test_native_inference_download_api tests.test_model_artifact_downloader tests.test_hugging_face_review tests.test_native_inference_api` — **26 tests passed**.
- `python -m compileall agent tests` — completed; no compile errors shown.
- `git diff --check` — completed; no errors shown.
- `python -m unittest discover -s tests` — **Ran 1890 tests in 7.473s; OK (skipped=5)**.

**Change under test:** artifact publication now uses an atomic hard-link creation rather than `os.replace()`, so a destination created concurrently is not overwritten. The regression test verifies that the concurrent destination contents survive and the partial file is cleaned up.

**Evidence limits:** developer-reported local results, not independently executed by the assistant. This evidence validates backend regression tests and syntax only; it does not demonstrate a real Hugging Face download, Flutter UI integration, cancellation, packaged Desktop E2E, model loading, or generation.

**Acceptance status:** atomic no-overwrite publication has passing local backend regression evidence. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Live Hugging Face download smoke-test harness — 2026-10-24

Added `backend/scripts/smoke_test_hugging_face_download.py` (commit `a22846218ffafeaedbecf3251f40f48849757019`) as an **opt-in, not-yet-executed** live integration check. It resolves the current Hub commit SHA, reviews the exact selected file at that immutable revision, requires a Hub-provided SHA-256, downloads with a 16 MiB test cap, verifies the digest, never loads or executes the artifact, and removes the temporary directory on exit. It requires explicit environment consent `MYAGENT_HF_LIVE_DOWNLOAD_CONSENT=YES`; repository and filename can be overridden with environment variables.

**Status:** harness source added; no claim of live network success or local syntax/test validation for this new script. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Live smoke-test fail-closed diagnosis and harness correction — 2026-10-24

The developer's first opt-in live run stopped before downloading because the metadata response did not contain a usable file SHA-256. Review found that the Hub metadata request did not ask for blob/file metadata; Hugging Face documents that file LFS metadata is only populated when file metadata is requested. The review URL now requests `?blobs=true`, and its unit test asserts this query parameter (commits `e59a1ff0031dfbc63bba7b9d19499770b52f0644`, `1d10fa2870ecaa00f00389fe7efb56f28843a294`).

The smoke-test default target is now `mradermacher/Tiny-LLM-GGUF` / `Tiny-LLM.Q2_K.gguf`, a publicly listed small Xet-backed GGUF file (commit `c27ff257d64a17ff0aac99db4d1851900277c6be`). The harness remains capped at 16 MiB and requires the same explicit consent environment variable.

**Status:** fix and test source committed; local regression tests and the live network smoke test have not yet been rerun. Do not treat the download path as live-validated until the developer supplies successful output. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Second live smoke-test failure — LFS digest field compatibility — 2026-10-24

The developer reran the focused suite (19 tests passed) and the live smoke test still failed closed because the review response did not yield a usable SHA-256. The review parser previously read only `lfs.oid`; it now also accepts the explicit `lfs.sha256` field when it is a valid 64-hex digest, while deliberately refusing to treat `xetHash` as a SHA-256 content digest. A regression test covers the `lfs.sha256` representation.

Commits: `9440ad3fc491307574f6bb6ee1f676274b428793` and `b1416059a973d2763cfb572011ee352afe896667`.

**Validation status:** source committed; tests and live smoke test must be rerun by the developer. The previous 19-test result predates this change. If the live run still lacks a digest, next step is to inspect a redacted metadata shape locally (field names and types only, no tokens/URLs with credentials), not to bypass digest verification. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Live download stopped at redirect-host policy — 2026-10-24

Developer-reported focused tests passed (20 tests), but the opt-in live smoke test failed closed with `download_redirect_host_rejected`. This means the request reached a redirect whose destination hostname is not in the downloader's explicit HTTPS allowlist; no artifact was published. The downloader now reports only the rejected hostname (never the full URL or potentially signed query string) to make the next diagnosis evidence-based, and the regression test asserts that diagnostic behavior.

Commits: `303f4056b367a9417550c1e7e5ce5bccb446afab` and `d8b7588ce16e4927ab65d7d24d45b4d1c5cb4893`.

**Next validation:** rerun the focused downloader/review/API tests, then rerun the opted-in smoke test and share the hostname-only error. Do not broaden the redirect allowlist until the actual hostname is identified and verified as an official Hugging Face download/CDN domain. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Verified redirect hostname: Hugging Face CDN — 2026-10-24

The latest developer smoke-test output identified the redirect destination as `us.aws.cdn.hf.co`. The downloader now allows HTTPS redirects to the `cdn.hf.co` subdomain namespace, while retaining HTTPS-only, no-credentials, port 443/default, no-fragment, bounded-redirect, size-limit, immutable revision, and SHA-256 checks. A regression test exercises the exact observed hostname and digest-verified response.

Commits: `fdc616274b435a69d7fef2b88c8a1d0603a841dc` and `881a41c999798b633efd59aba25992046076406a`.

**Validation status:** source committed, but the new test and live smoke test have not yet been run. Re-run focused tests and the opt-in smoke test before considering the network download path validated. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Successful live Hugging Face artifact download — 2026-10-24

**Source:** developer-provided terminal output after commits `fdc616274b435a69d7fef2b88c8a1d0603a841dc` and `881a41c999798b633efd59aba25992046076406a`.

**Commands reported from `backend/`:**
- `python -m unittest tests.test_hugging_face_review tests.test_model_artifact_downloader tests.test_native_inference_download_api` — **21 tests passed**.
- `MYAGENT_HF_LIVE_DOWNLOAD_CONSENT=YES python -m scripts.smoke_test_hugging_face_download` — **successful**.

**Live result:** repo `mradermacher/Tiny-LLM-GGUF`, immutable revision `0572b4a71be82815d9d8c6f3901149db680fab79`, file `Tiny-LLM.Q2_K.gguf`, downloaded size **11,079,680 bytes**, SHA-256 `0fe8c04e876d7f775f5f71e0db389f523923fd23160d5dd9d809fe99ac945f8f`; `digest_matches_review_metadata=true`, status `downloaded_and_digest_verified`, temporary artifact removed on exit. The output explicitly reports `generation_enabled=false` and `model_loaded=false`.

**Evidence limits:** this is a successful live download plus digest comparison for this specific public artifact. It does not validate Flutter UI integration, progress/cancellation, persistent model-store UX, model loading, inference/generation, packaged Desktop E2E, runtime installation/activation, or Windows parity.

**Next implementation scope:** connect the existing consent-gated download operation to the Native Inference UI with clear review/consent and status/error feedback, while keeping model loading and generation disabled. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.


## Native Inference UI integration — reviewed artifact download — 2026-10-24

After the successful live smoke test, the desktop Native Inference service now exposes explicit methods to review a pinned Hugging Face artifact and request its download with the reviewed SHA-256 plus explicit consent. The screen now has fields for repository ID, immutable commit SHA, and exact filename; it displays digest/license/source/provenance, requires a separate consent checkbox, reports errors/status, and explicitly keeps model loading and generation disabled. The service rejects malformed review identity/digest and any download response that does not report digest verification with loading/generation/installation disabled.

Commits: `c727e2be75892df73ff7bfb0565d696022cb351b`, `acdc872238596c6bad7f158cec69def9e1016e3c`, and `9dd95660a0ec5dd98bcc386d2a58f77d0f010b26`.

**Validation status:** Flutter code and service tests are committed but have not yet been run locally. Run `flutter test test/native_inference_service_test.dart` from `desktop/`, then `flutter analyze` and the desktop test suite. This UI integration does not add progress/cancellation, persistent model lifecycle, model loading, inference/generation, or runtime installation. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.

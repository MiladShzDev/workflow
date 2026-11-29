## 2026-11-29 — Installed Runtime inventory restart recovery (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

A restart-state defect was traced to Desktop using the optional fail-closed Runtime Activation status endpoint as the source of Installed labels. The durable ManagedRuntimeRegistry is independent of activation trust/probe composition. A read-only authenticated inventory endpoint now exposes runtime IDs/versions directly from that registry, and Desktop reloads it on screen startup. Activation remains separate and fail-closed. Backend/Flutter regression tests are committed. Inventory failures now render as unavailable rather than not-installed and suppress Install until a successful read. Local validation and a live restart check are pending. See `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — llama.cpp official archive symlink compatibility (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The developer verified the exact `b12846` macOS arm64 archive against the GitHub-published SHA-256. Its 18 symlink entries are relative dylib version aliases, not hard links or special files. The TAR extractor now permits only safe in-root relative symlink chains that resolve to an archive-contained regular file and materializes each alias as an independent regular file in private staging. Escaping/missing/cyclic targets, symlink-parent traversal, hard links, special files and ZIP symlinks remain rejected; expanded-size accounting includes materialized copies. Source commit: `a048dae5`; tests: `8f24ff84` plus symlink-parent regression. Local focused pytest/Ruff/compileall/diff-check and a fresh managed installation remain pending; no Runtime installation, activation or inference success is claimed.

## 2026-11-29 — llama.cpp diagnostic test isolation correction

The first local validation of safe install-error propagation found one failing regression test because it reused a single approval fixture for a success invocation and then a second failure invocation. The second invocation correctly stopped at candidate revalidation (`RUNTIME_CANDIDATE_CHANGED_AFTER_APPROVAL`) before reaching the mocked installer failure. The test was split into independent success and failure fixtures, and the reported Ruff import-order/nested-context findings were addressed. Test commits: `747fea93`, `1e6b1a8a`. Rerun focused pytest and Ruff locally; validation is still pending.

## 2026-11-29 — llama.cpp installation failure diagnostics

The latest failed operation returned `completed=0/total=1`. The native installer emits one-unit checkpoints at the start of archive extraction and publication, but the operation manager stores terminal stage as `failed`; this record cannot distinguish those two failure points. The generic `RUNTIME_INSTALL_FAILED` was caused by provider-level normalization that discarded safe nested installer reason codes. The provider now preserves only allowlisted code-shaped reasons from a bounded exception chain, and the operation manager persists a validated `operation_error_code` without exposing exception text or paths. Regression tests were added. Source commits: `e09949d6`, `f7065e01`; test commits: `311bcd81`, `f37e4a4c`. Local validation and a fresh live install are pending; no installation is confirmed.

## 2026-11-29 — Stale llama.cpp failure no longer restored as current card activity

Desktop startup recovery now restores only non-terminal runtime install operations. A durable `failed`/`cancelled` result from a previous session is no longer displayed as a current installation before a new Install action; completed results refresh the installed-runtime registry state without stale progress UI. Current-session operation failures remain visible. Backend history is retained. Source commit: `b7896055`. Focused Flutter validation is pending; see [Validation Log](history/VALIDATION_LOG.md).

## 2026-11-29 — llama.cpp post-download failure root cause

A developer live run downloaded the full 16,960,956-byte llama.cpp release asset, then failed with generic `RUNTIME_INSTALL_FAILED`. Source inspection identified a progress-contract mismatch: the native archive installer reports `extracting` and `publishing`, but the durable runtime operation manager's allowlist omitted both. This caused `invalid_runtime_progress_event` at the first extraction checkpoint, before archive extraction. The allowlist now includes both stages and a regression test covers them. Commits: `a772ba26`, `54ba7874`. Await developer test results and a fresh install attempt; do not claim installed status until the operation completes and registry verification succeeds.

## 2026-11-29 — llama.cpp release metadata size limit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The GitHub release-list JSON response ceiling was raised from 2,000,000 bytes to 16 MiB after the 30-release lookup exceeded the former limit. The response remains streamed and strictly bounded; archive download and extraction protections are unchanged. Regression tests cover a 3 MiB valid response and rejection above 16 MiB. Local validation and live release review remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp upstream review diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The llama.cpp direct-review provider previously hid upstream acquisition errors behind `LLAMA_CPP_DIRECT_UPSTREAM_REVIEW_UNAVAILABLE`. It now preserves safe upstream reason codes, and the GitHub release resolver classifies HTTP rate limits/access denial, missing endpoints, timeouts, network errors and invalid release payloads. Regression tests were added. Local validation of this batch and a live release review remain pending; no installation success is claimed. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-29 — llama.cpp card review failure visibility

The runtime-scoped review now preserves safe prerequisite failure codes instead of silently returning no direct candidate when managed storage or the measured macOS arm64/Metal target is unavailable. The consent API carries those sanitized codes to Desktop, and the standalone card displays errors even when no model runtime is focused. The developer's 57 focused pytest passes were recorded before this diagnostic patch; post-patch validation and a live release review remain pending. No download/install success is claimed. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## llama.cpp Direct Upstream native install implementation — 2026-11-29 (LOCAL VALIDATION PENDING)

The Backend now has a source-specific `direct_upstream_release` path for `llama.cpp-cli` on `darwin/arm64/metal/macos-arm64`: official GitHub Release review, exact asset-bound one-time consent, post-approval release/target/baseline revalidation, bounded download, safe TAR.GZ/ZIP extraction, and inactive managed Runtime Registry publication. Archive acceptance requires one executable arm64 Mach-O `llama-cli`, rejects non-arm64 Mach-O payloads, and records the exact asset URL/size in Registry provenance. This is a native archive strategy and does not reuse MLX-LM's PyPI wheelhouse installer. A GitHub publisher-declared SHA-256 is reported as verified only when present and matching; this does not independently establish publisher identity. A locally computed digest alone is integrity evidence, not publisher authentication. No Manifest v2 identity is fabricated.

Desktop candidate review now describes this trust boundary. The standalone llama.cpp engine-card review prefers the exact direct GitHub Release candidate and falls back to the existing signed candidate; the direct-release Install action uses the same server-issued review/one-time consent flow. The implementation and focused regression tests are committed directly to `main`; developer-local pytest, Ruff, compileall and diff-check remain pending. The Runtime is not activated and no readiness, model loading or inference is claimed. See [Runtime Install Consent Contract](protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md), [Runtime Package Installation Contract](protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md), [Changelog](history/CHANGELOG.md) and [Validation Log](history/VALIDATION_LOG.md).

## Validation update — 2026-11-29

Repository-root validation now confirms both `backend/scripts` and `backend/tests` exist, Python compileall completes without errors, and `git diff --check` emits no diagnostics. The exact chained command reached `VALIDATION_OK`. See [Validation Log](history/VALIDATION_LOG.md). This does not imply completion of native macOS build, Mach-O audit, CLI smoke, signed release trust, managed installation, activation/readiness, or inference checks.

## llama.cpp compileall/diff-check command correction — 2026-11-29

The latest attempt was run at repository root but used `scripts` and `tests` rather than `backend/scripts` and `backend/tests`; the subsequent `git -C .. diff --check` also ran outside the repository. Neither check is validated. From repository root, first assert both backend directories exist, then run compileall with backend-relative paths and plain `git diff --check`. Focused 21-test and Ruff results remain PASS. See [Validation Log](history/VALIDATION_LOG.md).

## llama.cpp compileall path correction — 2026-11-29

A follow-up compileall command was run from inside `backend/` using root-relative `backend/scripts` and `backend/tests` paths, so Python reported both directories missing. The trailing `VALIDATION_OK` echo is not evidence of successful compilation. Rerun from `backend/` using `python -m compileall -q scripts tests`, followed by `git -C .. diff --check`. Focused 21-test and Ruff results remain PASS; compileall remains pending. See [Validation Log](history/VALIDATION_LOG.md).

## Latest llama.cpp audit test validation — 2026-11-29

Developer-reported local validation after syncing `main` to `a360e9d714335a08a3b6e4086892759aa18e7376`: 21 focused pytest tests passed and targeted Ruff reported `All checks passed!`. Pytest emitted one AnyIO deprecation warning. The compileall command used a nonexistent root-level `scripts` path and must be rerun using `backend/scripts` and `backend/tests`; `git diff --check` emitted no diagnostics, but its exit status was not captured independently. Focused test and lint gates are PASS; compileall remains pending. Native build, package portability, signed release trust, managed installation, activation/readiness and inference remain unverified. See [Validation Log](history/VALIDATION_LOG.md).

## Latest llama.cpp release-evidence audit update — 2026-11-29

The independent llama.cpp archive audit now emits schema v2 and records the exact recursive Git submodule status after rejecting uninitialized/mismatched/conflicted states. Regression tests cover both accepted evidence reporting and fail-closed rejection. The native macOS release runbook's escaped code fences and shell line continuations were corrected and target instructions consolidated.

Source commits: `860631d5`, `611fd69c`, `9b5f0563`, `c1edf3a9`. Developer-local tests, Ruff, compileall and diff-check are **PENDING**. This remains local release evidence only; it does not establish source-to-binary linkage, upstream provenance, signed trust, managed install, activation/readiness or inference. See [Runtime Packaging Audit](protocols/RUNTIME_PACKAGING_AUDIT.md), [Runtime Release Runbook](protocols/RUNTIME_RELEASE_RUNBOOK.md) and [Validation Log](history/VALIDATION_LOG.md).

## Latest llama.cpp builder validation — 2026-11-29

Developer-local post-fix validation passed: 19 focused Backend tests, Ruff (`All checks passed!`), compileall and root `git diff --check`. The tested source includes the builder/test lint corrections committed as `d6677b58`, `03abcd43` and `c9d0d75c`. This closes the focused unit/lint/static-compilation gate only. A native Apple Silicon build, report review, archive/Mach-O audit, CLI smoke test, signed Manifest/trust/replay readiness, managed installation, activation/readiness and inference remain unverified.

## Latest llama.cpp builder validation update — 2026-11-29

The developer ran the focused Backend suite on `3257ebf0`: all 19 tests passed. Ruff then reported 9 diagnostics across the builder and its tests. Corrections were committed on `main` in `d6677b58`, `03abcd43` and `c9d0d75c`. The 19 tests and Ruff must be rerun against the corrected source; compileall and `git diff --check` have no confirmed post-fix result. This does not establish a native macOS build, Mach-O audit, CLI smoke test, signed manifest/trust/replay readiness, managed installation, activation/readiness or inference.

## Latest llama.cpp release engineering update — 2026-11-29

The native llama.cpp Builder now verifies the effective CMakeCache against the requested Release/Ninja/backend/build-feature configuration and records a SHA-256 digest of the complete cache, CMake version, selected compiler/generator values and exact recursive submodule status. It supports a separate private-mode JSON report via `--report-output`, without overwriting an existing file. The macOS runbook now persists this report and explicitly runs the Mach-O portability audit.

Source and regression tests are committed on `main`; developer-local validation is **PENDING**. The report is unsigned local evidence and does not prove source-to-binary linkage, reproducibility, upstream provenance or Runtime trust. The signed Manifest v2, trust/replay configuration, managed installation, activation/readiness and GGUF inference gates remain open. See [Runtime Release Runbook](protocols/RUNTIME_RELEASE_RUNBOOK.md), [Runtime Packaging Audit](protocols/RUNTIME_PACKAGING_AUDIT.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## Latest llama.cpp audit update — 2026-11-29

The automated macOS Mach-O dependency/RPATH audit and regression tests are now committed on `main`. Developer-local validation of the audit implementation is pending. This change does not provision a signed release, trust root or replay checkpoint and does not enable managed llama.cpp installation. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.

## Latest validation update — 2026-11-29

The Downloaded Models → System & Inference Engines handoff and focused engine-card UI slice is locally validated on the developer's macOS checkout at `dd7faf660`: 17 focused Flutter tests passed and targeted `flutter analyze` reported no issues. Evidence and exact commands are recorded in `docs/history/VALIDATION_LOG.md`.

This is not operational acceptance of llama.cpp. A trusted signed candidate and release trust/replay configuration are still required; installation, activation/readiness and GGUF inference are not established.

## 2026-11-29 — Downloaded Models engine handoff (MERGED TO MAIN; FOCUSED TESTS PASS; ANALYZER RERUN PENDING)

The Desktop source now resolves a unique engine from an exact model format, displays the installed engine identity, and routes **Install engine** to the corresponding Bundled inference engine card with automatic scroll and orange focus styling. The llama.cpp card uses the existing Runtime-ID-only signed Manifest v2 review route; it still requires a genuine signed macOS arm64/Metal candidate and configured trust/replay state. Those release inputs are not provisioned, so no successful llama.cpp download/install is claimed. Merged through PR #348 at `4b1a6bdbd41b5a60baa1d6cab89afe2c182f1b28`. Developer-reported focused widget/catalog tests passed 17/17. The reported analyzer info diagnostic was fixed on `main` in `848fd006e7ec349592b6bc47660fe46b4d73734e`; analyzer rerun, formatting and diff-check remain pending. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-29 — Engine-card candidate action layout correction (SOURCE FIX COMMITTED; LOCAL RERUN PENDING)

A developer-local focused Flutter run passed 137 tests but exposed a 4 px vertical RenderFlex overflow in the OpenVINO candidate decision area. The existing non-MLX Decline/Defer/Install verified candidate actions were made more compact without changing their callbacks or consent semantics. MLX-LM's one-click consent/install path remains unchanged. Source commit: `77bd64a8f3bf8738ccd752c94d45c101b45c7fea`. Targeted analyzer output contained 86 info-level diagnostics and no warning/error diagnostics; analyzer is not clean. Both focused Flutter suites, formatting and root diff-check must be rerun before accepting this UI batch. See [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-29 — MLX-LM engine-card widget-test fixture correction (LOCAL RERUN PENDING)

A developer-reported focused Flutter run exposed a compile-time issue in the new MLX-LM candidate fixture ('a' * 64 inside a const list). The fixture was corrected in 577ad75abe5231d44f758a78a515dc4fd216687d; no production behavior changed. The focused Flutter tests and analyzer must be rerun before this UI batch can be marked validated. See docs/history/VALIDATION_LOG.md.

---

## 2026-11-28 — MLX-LM wheelhouse acquisition timeout diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing MLX-LM acquisition deadline remains 300 seconds. Timeout errors now include bounded package/byte/elapsed progress diagnostics in the API, without exposing URLs or response bodies. A regression covers timeout diagnostics and private staging cleanup. Local validation is pending; live acquisition and later installation/activation/inference gates remain unverified. Details: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM Simple Index response bound focused validation PASS (LIVE PYPI REVIEW PENDING)

The dependency PEP 691 Simple Index has a dedicated 16 MiB response ceiling; pinned root-release and dependency version-release metadata remain capped at 8 MiB. Developer-reported local macOS validation on synchronized `main` at `064bad418` passed 30 focused Backend resolver/API tests, targeted Ruff and compileall; repository-root `git diff --check` and `git show --check --oneline HEAD` completed without diagnostics. This closes focused source validation only. Live PyPI review/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness and inference remain unverified. See [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-28 — MLX-LM Simple Index failure context diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

A developer rerun surfaced `MLX_LM_PYPI_SIMPLE_INDEX_METADATA_SIZE_LIMIT`, confirming that a dependency PEP 691 index exceeds the 8 MiB cap. The resolver/API/Desktop path now carries the canonical dependency project and observed/declared response size plus the configured limit, without returning URLs or response bodies. Developer-reported macOS validation at `1423e12d0cf236f78ac31a663be6c7075737439c`: 28 Backend resolver/API tests passed, targeted Ruff and compileall passed, 124 focused Flutter service tests passed, and repository-root `git diff --check` completed without diagnostics. A fresh live PyPI review is still required to identify the exact oversized dependency. The 8 MiB cap and all resource bounds are unchanged. Successful acquisition, managed installation, Runtime activation/readiness and inference remain unverified. See [Runtime Package Installation Contract](protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-28 — MLX-LM PyPI metadata size diagnostics focused validation PASS (LIVE REVIEW PENDING)

Stage-specific metadata-size diagnostics are implemented for the pinned root release, dependency PEP 691 Simple Index and dependency version-release metadata. Developer-reported macOS validation at source HEAD `650d9b973fe1aefe0b3e122eceb08cb078c66ea` passed all 8 focused Backend contract tests; targeted Ruff passed; targeted compileall and `git diff --check` (from `backend/`) completed without diagnostics. This closes focused source validation only. A live PyPI review remains necessary to identify the oversized response stage; acquisition, managed installation, Runtime activation/readiness and inference remain unverified. The 8 MiB metadata cap and existing resource bounds are unchanged. See [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-28 — MLX-LM PyPI invalid release-key handling (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

The MLX-LM recursive PyPI resolver now parses dependency constraints separately from release candidates. A release mapping key that is not a valid PEP 440 version is skipped as an unusable candidate; malformed dependency constraints still fail closed with `mlx_lm_pypi_dependency_constraint_invalid`. The resolver regression fixture now includes a legacy invalid release key alongside a valid compatible release. Candidate ordering, prerelease exclusion, dependency constraints, metadata/request/package bounds, wheel selection and the existing installer/trust boundaries are unchanged.

Implementation commit: `bcfc0189e83990677452e11585c483e5b3ab7a54`.
Regression test commit: `b379884dcf67787bdfb12d4ecfc7019b4b3d6f4e`.

Local macOS validation has not been run in this environment. The focused unittest, Ruff, compileall and diff-check commands remain pending; this correction is not marked validation-PASS. Live PyPI resolution/acquisition, managed installation, Runtime activation/readiness and model-backed inference remain separate acceptance gates.

---

## 2026-11-28 — MLX-LM Runtime-1 provisioning source validation PASS (operational smoke pending)

The MLX-LM provisioning slice is implemented on `main` for the exact `darwin/arm64/metal` target with CPython 3.14 support. It adds bounded recursive PyPI dependency resolution, an immutable wheelhouse contract, streamed wheel acquisition with per-wheel size/SHA-256 verification against PyPI release metadata, a candidate bound to the exact wheelhouse, the existing one-time consent/review workflow, and a source-specific strategy inside the existing `RuntimeManifestV2Installer`. Installation uses a managed virtual environment and exact wheel paths offline (`--no-index --no-deps --only-binary=:all:`), then publishes the MLX-LM package inventory as an inactive Runtime record through the existing registry transaction/recovery path. No parallel installer or fabricated Manifest v2 identity is introduced.

Trust remains accurately scoped: `source_kind=direct_upstream_pypi`, PyPI release metadata is the digest reference, `publisher_identity_verified=false`, and `signed_candidate_bound=false`. The implementation does not claim publisher authentication or a MYAGENT signature. It does not activate the Runtime, run Adapter readiness, load a model or perform inference.

Developer-reported local Backend validation on synchronized `main` at `3204ff1d8ab43659ed7b82484f85dc309a815aa0`:
- Focused Runtime/consent/installer suite: **116 tests passed, 0 failures, 0 errors**.
- Targeted Ruff over the 15 MLX-LM, consent, installer, API and test files: **All checks passed!**.
- `python -m compileall -q agent api tests`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

The earlier Desktop-focused run on the implementation revision passed **134 Flutter tests**; targeted `flutter analyze` reported 86 info-level diagnostics and no warning/error diagnostics. The final backend-only fixture corrections did not change Desktop files. This is focused source validation, not live provisioning acceptance. Actual PyPI wheelhouse acquisition, managed installation on the target Mac, Registry inspection, activation/readiness and model-backed inference remain separate gates. See [ADR-123](architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md), [Runtime Package Installation Contract](protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md), [Runtime Install Consent Contract](protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md), [Runtime Roadmap](roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-28 — Bundled inference engine card-scoped install workflow (Batch UI-1 CLOSED)

The standalone OpenVINO review action has been removed from the Native Inference screen. Candidate review and the existing consent/install-operation workflow are initiated and presented within the corresponding Bundled inference engine card. Operation progress, package progress, cancellation and errors are associated with the matching Runtime card. The Backend's existing single-active-operation constraint remains unchanged; this is not parallel installation support.

Developer-reported local macOS validation on source HEAD `a724d3ed4282d63d0491c01903262b7197c91631`: 9 focused Flutter widget tests passed, targeted Flutter analyze reported no issues, and root `git diff --check` completed without diagnostics. Runtime activation, Adapter readiness and inference are not part of this batch. The seven additional Runtime provisioning paths remain separate work and are not made installable by this UI change. See [Desktop Local AI Setup](desktop/LOCAL_AI_SETUP_SCREEN.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-28 — OpenVINO wheelhouse acquisition deadline adjustment

The complete OpenVINO wheelhouse download deadline is 300 seconds (formerly 120) after the measured large-wheel transfer exceeded the old global window. The existing 30-second per-request HTTP timeout, host/redirect/proxy restrictions, exact size/SHA-256 verification, resource bounds, private staging and atomic publication remain unchanged. Developer-reported focused validation on `ff448e17208141fd7f15047cc68163dd5295c746` passed: 36 tests, targeted Ruff, compileall and `git diff --check`. The real acquisition retry is still pending; Batch 4B remains OPEN and no successful installation, activation, readiness or inference is claimed. See [Validation Log](history/VALIDATION_LOG.md), [ADR-123](architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md) and [Runtime Discovery Contract](protocols/RUNTIME_DISCOVERY_CONTRACT.md).

---

## 2026-11-28 — OpenVINO recursive PyPI metadata bound validated

The OpenVINO recursive PyPI resolver's per-response metadata ceiling is 8 MiB (previously 2 MiB). This accommodates the observed NumPy project index response of 3,785,289 bytes while retaining declared-length and cumulative streamed-byte enforcement. The change is limited to `OpenVinoPyPiReleaseResolver`; other PyPI consumers and wheel/acquisition bounds are unchanged.

Developer-reported macOS validation after pulling `main` at source HEAD `849947e58d6bb4f54eae0f1e32237f074be88209`: 42/42 focused Backend tests passed across the OpenVINO resolver, wheelhouse contract and Runtime Discovery API; targeted Ruff passed; targeted compileall and `git diff --check` completed without diagnostics. Regression coverage accepts metadata above 2 MiB and rejects metadata above 8 MiB. See `docs/history/VALIDATION_LOG.md`.

This closes only the focused source-validation gate for the metadata bound. A live PyPI review/acquisition and real installation smoke remain unverified. Batch 4B remains OPEN; installation, Adapter health/readiness, activation and model-backed inference acceptance are not implied.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B5 CLOSED (focused source validation PASS; Batch 4B remains OPEN)

OpenVINO Direct Upstream installation is now implemented inside the existing `RuntimeManifestV2Installer`. The path re-resolves PyPI metadata, revalidates the exact wheelhouse, creates a managed CPython venv, installs the wheel closure offline without dependency resolution, checks dependencies and installed versions, and atomically registers one inactive Runtime record with all distribution versions and Direct Upstream provenance. The existing consent decision and durable operation manager own approval, progress and cancellation; Desktop refreshes inventory after completion.

The Direct Upstream identity remains separate from signed Manifest v2 and does not fabricate manifest or archive digest fields. PyPI metadata consistency is not publisher identity verification. The installer does not activate the Runtime or perform the Adapter health/readiness probe; no real machine installation smoke or model inference is claimed.

Developer-reported local validation on source HEAD `4ae295713ed7db2616f207d05777fa68a8cf7ece`: 153/153 focused Backend tests passed, focused Ruff passed, compileall and root diff/show checks completed without diagnostics, 121/121 focused Flutter tests passed, and targeted Flutter analyze reported 86 info-level diagnostics with no warning/error diagnostics. Dart formatting was explicitly waived. Generated `backend/data` test artifacts were cleaned and the developer confirmed an empty Working Tree. See `docs/history/VALIDATION_LOG.md`.

Batch 4B5 focused source validation is closed. Batch 4B remains open for real package installation smoke, Adapter health/readiness, activation and model-backed inference.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B4 CLOSED (focused source validation PASS; Batch 4B remains OPEN)

Direct Upstream PyPI consent identity and review are integrated through the existing consent workflow. The identity binds source kind, upstream source, Python version and wheelhouse fingerprint without fabricating a signed-manifest sequence/digest. The provider re-resolves current PyPI metadata and revalidates the wheelhouse before review; API review exposes exact per-wheel metadata. Desktop parses the multi-wheel review response.

Developer-reported validation on source HEAD `a0e4c25a8aca10903887d8b813e62626049d8bd2`: 108/108 Backend tests passed, targeted Ruff passed, targeted compileall completed without diagnostics, and 121/121 focused Flutter tests passed. Targeted Flutter analyze reported 85 info-level lint diagnostics (no warning/error diagnostics shown); Dart formatting was explicitly waived. Root diff/show checks completed without diagnostics. See `docs/history/VALIDATION_LOG.md`.

Direct Upstream remains **not installable**: the existing manifest-only installer rejects it and approval remains fail-closed. No managed venv, wheel installation, Runtime registration, activation or inference is claimed. Batch 4B4 focused source validation is closed; Batch 4B remains open. Next is bounded integration with the existing operation manager and installer strategy, without a parallel installer.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B2: OpenVINO PyPI update check (FOCUSED LOCAL VALIDATION PASS; BATCH 4B2 CLOSED)

The authenticated read-only OpenVINO update endpoint is implemented for macOS arm64 CPU. It checks stable releases of `openvino`, `openvino-genai` and `openvino-tokenizers` against official PyPI JSON metadata, compares installed versions only from managed Runtime Registry records using PEP 440, and reports unknown when installed identity is absent or ambiguous. Release dates are informational. The endpoint performs no download, install, activation or Runtime mutation and adds no signing/replay mechanism.

Developer-reported local validation on `main` at `bac33b13676172af68aaea579adefa2e1b821f46`: 42/42 focused tests passed; targeted Ruff, compileall, root `git diff --check` and `git show --check` passed. Batch 4B2 focused source validation is closed. Batch 4B overall remains open: publisher trust, genuine signed-candidate binding, managed environment, installation, activation and inference are not established. Production installability remains blocked on release-owned trust/replay inputs. See `docs/history/VALIDATION_LOG.md`, [ADR-123](architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md) and [Runtime Discovery Contract](protocols/RUNTIME_DISCOVERY_CONTRACT.md).

---
## 2026-11-27 — ADR-123 Phase II Batch 4B1 CLOSED (focused local validation PASS)

Developer-reported local validation passed at `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`: 46/46 focused Backend tests, targeted Ruff, compileall, `git diff --check` and `git show --check`. OpenVINO wheelhouse acquisition now verifies actual downloaded bytes against PyPI release metadata after explicit consent and fresh fingerprint review. This remains metadata-only integrity, not publisher authentication or MYAGENT signed-candidate authorization. No managed venv, installation, Runtime registration, activation or inference is claimed. Batch 4B1 is closed; broader Batch 4B and production installability remain blocked on genuine release-owned signed candidate and trust/replay inputs. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B1: OpenVINO wheelhouse acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The exact reviewed OpenVINO wheelhouse can now be downloaded through a new authenticated, consent-gated API. The Backend re-resolves the metadata and requires the same wheelhouse fingerprint, then checks HTTPS origin, no redirects, exact byte size, SHA-256 of every downloaded wheel, per-wheel/aggregate limits and a total deadline. Downloads use private staging and are published only after the complete set verifies.

This is not publisher authentication or install authorization: the digest is compared to PyPI release metadata, `trust_status=pypi_release_metadata_only` remains, and `publisher_identity_verified=false` / `signed_candidate_bound=false` / `installable=false` remain explicit. No managed Python environment or package installation is created. Batch 4B1 source implementation is committed; local validation is pending. Signed-candidate binding and isolated offline installation remain blocked on genuine release-owned trust/replay inputs. See [ADR-123](architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md) and [Runtime Discovery Contract](protocols/RUNTIME_DISCOVERY_CONTRACT.md).

---## 2026-11-27 — ADR-123 Phase II Batch 4A: bounded recursive OpenVINO wheelhouse resolver (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

The PyPI resolver expands the pinned OpenVINO/GenAI/Tokenizers roots into a bounded active transitive dependency graph for CPython 3.11–3.14 on macOS arm64. It evaluates target markers and version constraints, selects compatible non-yanked binary wheels for the measured CPython implementation, enforces per-wheel Python constraints, rejects direct references/extras and ambiguous or missing candidates, and validates the completed graph with the immutable wheelhouse contract. Package count, 512 total metadata requests, candidate count, metadata response, wheel/aggregate byte and 120-second dependency-resolution limits are enforced. The resolver does not backtrack; any later constraint conflict fails closed.

Developer-reported local validation on source HEAD `f3a0e5d068024cc0eafaa140d6b05024382ed847` passed: 38/38 focused Backend tests, targeted Ruff (`All checks passed!`), targeted compileall, `git diff --check` and `git show --check`. Batch 4A focused source validation is closed. The result remains metadata-only and `installable=false`: no wheel bytes are downloaded or verified, no publisher trust or signed-candidate binding is established, and no managed Python environment or Runtime installation is created. Batch 4B is separate. See [Runtime Discovery Contract](protocols/RUNTIME_DISCOVERY_CONTRACT.md) and [ADR-123](architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).
## 2026-11-27 — ADR-123 Phase II Batch 3: Install Workflow Integration (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

Bundled inference engine cards now connect to the existing model-scoped signed-candidate review and one-time consent workflow. Install is enabled only for a card's exact mapped Runtime ID when the current model/host compatibility result reports both `installable=true` and `inference_adapter_available=true`. The card preserves the selected model/source/revision/artifact/task context and filters consent reviews to that exact Runtime ID.

Approval reuses the existing durable RuntimeInstallOperation API and installer path. Desktop polls and restores operation status, displays stage/package progress, supports cooperative cancellation and refreshes the installed inactive inventory after success. The static 30-entry discovery catalog remains non-authoritative; all entries retain `install_supported=false`. No production trust material, replay checkpoint, signed artifact or Runtime installability is added. Developer-reported macOS validation passed: 126 focused Flutter tests, targeted Flutter analyze with no issues, and the focused Backend consent/operation suites (33 tests, reported earlier). This closes focused source validation only; production acquisition remains fail-closed.

---

## 2026-11-27 — ADR-123 Phase II Batch 2: Signed Catalog & Manifest (SOURCE VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

The existing Runtime Manifest v2 is the canonical signed multi-runtime install catalog; discovery metadata remains non-authoritative. The Manifest v2 parser now supports Linux targets and Linux CUDA while keeping Metal Darwin-only and rejecting CUDA on Darwin. Focused regression tests cover Linux CPU/CUDA and backend/OS mismatches. Existing Ed25519 verification, release trust store, replay protection, candidate resolver, artifact digest/size binding and signing tools remain the canonical path; no parallel catalog or installer was introduced.

Production signing/acquisition remains fail-closed: real target-specific archives and their measured metadata, production signing key, approved manifest/artifact endpoint, bundled public trust configuration and production replay checkpoint have not been supplied. ZIP/TAR.GZ remain the only generic installer formats. Developer-reported macOS validation passed: 95/95 focused tests, targeted Ruff, compileall, `git diff --check` and `git show --check` on source HEAD `0a962e63815754006030b5f3567fcfd36320fbf5`. This closes focused source validation only; no production artifact, signature, installation or activation is claimed.

---
## 2026-11-27 — ADR-123 Phase II: Runtime Installability Audit (SOURCE DOCUMENTED; LOCAL VALIDATION PENDING)

Phase II is active at Batch 1. The canonical audit is [RUNTIME_INSTALLABILITY_AUDIT.md](roadmap/RUNTIME_INSTALLABILITY_AUDIT.md), covering all 30 catalog identities, official upstream repositories, currently declared Adapter host tuples, distribution families, known runtime dependencies and installability gaps. Adapter target and install target are explicitly separate; no Runtime is claimed installable/active/ready by this audit.

The existing Signed Manifest v2 installer remains install-only and publishes inactive records. It accepts the current ZIP/TAR.GZ package closure; Python wheels and native installers require dedicated, bounded provisioning strategies. Ollama Windows x86_64 acquisition and OpenVINO wheel metadata review are partial paths only. Production acquisition remains fail-closed until release-owned trust configuration and replay checkpoint are provisioned. Local validation and actual install/activation/model inference are pending.

---

## 2026-11-27 — Runtime adapter inventory after BentoML and Ray (SOURCE HARDENED; LOCAL REVALIDATION PENDING)

The 30-entry registry contains 28 source-specific drivers and two fail-closed declarations. BentoML and Ray each support only local TorchScript text embeddings (`pytorch` + `embeddings`) on Linux x86_64 CPU through fixed MYAGENT-owned service/actor code. BentoML binds its generated Service to loopback; Ray starts a new loopback-only local cluster with one CPU and a 100 MiB object store. Both require an already-approved local model and an existing app-managed Python environment. They do not accept user Service/Actor/Worker code, remote endpoints/clusters, generic text generation, or perform provisioning.

The first developer-local run reported 54 tests (52 passed, two model-preflight errors), three Ruff findings (two `TRY004`, one `I001`), and successful compileall/diff-check. The errors came from rejecting macOS's canonical `/var` → `/private/var` alias. Both adapters now permit only that exact system alias while continuing to reject arbitrary symlinked parents; malformed JSON object types raise `TypeError`; the registry test import is normalized. Two symlink-parent regressions were added. Re-run of the focused tests, Ruff, compileall and root diff-check is pending; no post-fix PASS is claimed. Remediation commits: BentoML adapter `9d3702a361ebfefa35860f9b5f22437b156dba59` / `d96f79b6a9ee84cd0078dfbc7d5abb19911f2325`, Ray adapter `779e13294f1662a493fc62f145ca3e995bb645ff` / `47da2ef61482320b3d4797141e5af3566dd87c69`, BentoML tests `10123aad1c4a813d8a2825719142e4569a6587f0` / `44d29acd415bcc27f7b9fa9cef58f3c3c96937d7`, Ray tests `ae3573e85aaed9489ac9c320ab1c22d4741b3296` / `14763b47579f36d419d420081b38373381357a52`, and registry import `3b385bb9218b8b36cf709b125fd252a2ef0460ec`. Real Linux model smoke and API/Desktop dispatch remain unverified.

SpeechBrain and ESPnet remain deferred because their current model/configuration paths can perform dynamic imports or model-class execution. See ADR-123, the Native Inference Engine Contract and the bundled adapter roadmap.

## 2026-11-27 — Triton ONNX embeddings adapter (SOURCE IMPLEMENTED; VALIDATION PENDING)

The 30-entry registry now has 28 implemented source-specific drivers and 2 fail-closed declarations. Triton is restricted to a local ONNX BERT-style embeddings graph on Linux x86_64 CPU. The adapter creates its own single-model repository, starts Triton with `--model-control-mode=none`, uses only the built-in ONNX Runtime backend, and binds the HTTP API to loopback, validates tensor names/types/ranks and performs bounded masked mean pooling. It does not accept user Triton repositories/configs, Python/custom backends, external endpoints, GPU or generic text generation. Model provenance remains the responsibility of the upstream trusted-artifact gate. Focused tests, Ruff, compileall, diff-check and real model-backed Triton smoke are pending. SpeechBrain and ESPnet remain fail-closed pending safe fixed model/configuration contracts.

## 2026-11-27 — TensorRT static-engine CUDA image-classification adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered a narrow TensorRT adapter for a prebuilt local `model.plan` plus explicit preprocessing manifest. It supports only one static image input and one static output on Linux x86_64 CUDA. Dynamic shapes, multi-I/O graphs, custom plugin loading, engine building and generic text generation/object detection are unsupported. TensorRT plans are executable artifacts; only plans approved by the app's trusted model-artifact path may be passed to the adapter. The adapter does not independently verify provenance/signatures. Developer-reported macOS source validation passed: 48 focused adapter/registry tests, targeted Ruff, targeted compileall and root `git diff --check`. API/Desktop dispatch integration and real CUDA model smoke remain pending.

The registry now has 28 implemented drivers and 2 fail-closed declarations across 30 catalog identities. ComfyUI supports only local `.safetensors` text-to-image on Linux x86_64 CUDA through a fixed sequence of built-in core nodes; caller workflows and external custom nodes are not loaded. The child process is isolated, offline, serialized, deadline/output bounded and cancellation-safe. Generic `generate()` fails closed; the task-specific method is `generate_image()`. SpeechBrain and ESPnet remain fail-closed with runtime-specific reasons and no supported host/task/format declarations; BentoML and Ray have fixed app-owned TorchScript embeddings paths on Linux x86_64 CPU. ComfyUI local validation and model-backed CUDA smoke are pending.

Official API basis: https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/python-api-docs.html.

---

## 2026-11-27 — NeMo Speech local CPU ASR adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added and registered `NemoSpeechManagedInferenceAdapter` for local NeMo `.nemo` ASR checkpoints on `linux/x86_64/generic/cpu`. The narrow contract accepts one local 16 kHz mono PCM WAV file and one local NeMo archive containing `model_config.yaml` and `model_weights.ckpt`; it uses the documented `ASRModel.restore_from(..., map_location='cpu')` and `model.transcribe(audio=[...], batch_size=1)` path. CUDA is disabled in the isolated child environment, and execution is offline, serialized, deadline/output bounded and process-group cancellation-safe. Archive members are inspected without extraction and unsafe paths, links, special files, excessive file counts and expanded size are rejected. Generic text generation, TTS, speaker recognition, GPU, other hosts, model downloads and dependency installation are not supported. Registry inventory: 23 implemented drivers and 7 deferred declarations across 30 catalog identities. Local unittest, Ruff, compileall and diff-check are pending; real model-backed Linux ASR and operational acceptance remain unverified.

Official API basis: https://docs.nvidia.com/nemo/speech/nightly/asr/inference.html and https://docs.nvidia.com/nemo/speech/nightly/core/api.html.

Follow-up commits: NeMo catalog format `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`; registry metadata and import-order corrections `acbf920097901b927dcd8b68fec50d19f258b4a2`, `aa35330a4ea5e6ec7758fff5e09996e044177467`; regression assertions and dispatch coverage `00b9fc4b6acd24b5d639f5b3207ea8e997f625f3`, `d039764d187890a21b5b0ef6641574049b9cf1ad`, `8df4ad76e9441196664167a857ec247c04137a37`; source hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8`, `de74dff450d68fe7cd0552cbd6f3e18f3d03377e`, `c1cd2f3e6689ac202bcaccaec8795f3495e664ae`, `20648774b0077220029129a587eac7f92ec9ca88`.

## 2026-11-27 — PaddlePaddle combined-model image-classification adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `PaddlePaddleManagedInferenceAdapter` for the official Paddle Inference combined-model layout on `linux/x86_64/generic/cpu`. The supported slice is deliberately narrow: local `inference.pdmodel` + `inference.pdiparams` plus `myagent-paddle-inference.json`, with an explicit image input/output name, NCHW dimensions, RGB/BGR preprocessing, mean/std/scale, output activation and optional labels. It uses the documented `paddle.inference.Config` / `create_predictor` / tensor-handle flow, leaves GPU disabled, applies a bounded CPU thread count and returns finite top-k classification scores. Model traversal, symlinks, file count/aggregate size, manifest schema, image bytes/pixel count, output size, deadline and concurrency are bounded; the child process is offline, isolated and cancellation-safe. Generic text generation, detection, training, GPU, macOS/Windows and arbitrary Paddle dynamic-graph loading remain unsupported and fail closed. No package/model acquisition or installation is performed. Registry inventory is now 22 implemented drivers and 8 deferred declarations across the unchanged 30 catalog identities. Developer-reported validation: 34/34 focused tests PASS, compileall PASS and git diff --check PASS. Initial Ruff reported SIM113, corrected with enumerate() in commit 5a158a6ff11792b555ad49f213167fdacbe23057; targeted Ruff rerun passed. Developer-reported final validation: 34/34 focused tests passed, Ruff passed, compileall passed and git diff --check passed. Real Linux CPU model-backed classification, model/preprocessing compatibility, dependency availability, Desktop integration and operational acceptance remain unverified.

Official API basis: https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/Config/ModelConfig.html, https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/create_predictor.html and https://paddle-inference-docs.readthedocs.io/en/master/quick_start/python_demo.html.

Source commits: adapter `f9f6b65928e81d6c8074ebe62015124bcbdc3c7b`, registry `184f1c7b33d3a1ebdb797f9d3f8305f56f84cf6f`, tests `0ba2129c83fb30fecf42d132ecc178ecd3c37803`, source hardening `44dc7d9ab2e35a92886dadadedcb982a073632e3` and `af13adf3dfc8c1a95dc0916a5b05d8554ea80904`, catalog regression `aeae7a13a9bcb777e76acc334386711e22c9ea15`.

## 2026-11-27 — PaddleNLP embeddings adapter (FOCUSED SOURCE VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered a narrow PaddleNLP adapter for local `paddle` model artifacts and `embeddings` on Linux x86_64 CPU. It uses PaddleNLP AutoModel/AutoTokenizer local-directory loading, requires `model_config.json`, `model_state.pdparams`, tokenizer config and a local vocabulary asset, forces CPU and mean-pools the attention-masked rank-3 hidden state. Model traversal, symlinks, aggregate bytes, prompt, vector size, subprocess output, deadline and concurrency are bounded; execution is offline and cancellation-safe. Generation-only controls fail closed. The 30-entry registry now has 21 implemented drivers and 9 deferred declarations. Developer-reported macOS focused validation passed: 30/30 bundled-adapter tests, targeted Ruff and targeted compileall. Repository diff-check was not reported; real Linux model-backed embedding, dependency availability, model/tokenizer compatibility, vector quality, Desktop integration and operational acceptance remain unverified. No package/model/runtime is downloaded or installed. See the adapter roadmap and validation log.
## 2026-11-27 — MediaPipe TextEmbedder TFLite CPU adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a source-specific MediaPipe TextEmbedder adapter for local TFLite text embeddings on macOS arm64 CPU. It requires an existing app-managed Python venv with MediaPipe Tasks and a local root-level `model.tflite` artifact (or a selected `.tflite` file). The adapter explicitly selects MediaPipe's CPU delegate, calls the documented `TextEmbedder.create_from_options()` / `embed()` API, returns the first floating-point embedding, validates the TFLite FlatBuffer identifier and finite bounded output, runs offline, serializes inference, and bounds prompt/model/output/deadline. It rejects non-default generation-only controls rather than implying that token/thread/context options apply to embeddings. The declared target is only `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, image/audio, object detection or generic TFLite execution is claimed. Health checks verify imports and CPU delegate availability, not model readiness. The registry then had 17 implemented drivers and 13 fail-closed declarations across the unchanged 30-entry catalog. Developer-reported focused local validation passed: 35/35 adapter/registry tests, targeted Ruff, compileall and root diff-check. Model metadata/tokenizer compatibility and real embedding quality still require a model-backed smoke test. No package, model or Runtime is downloaded or installed.

Official API basis: https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python, https://developers.google.com/edge/api/mediapipe/python/mp/tasks/text/TextEmbedder and https://developers.google.com/edge/api/mediapipe/python/mp/tasks/BaseOptions. MediaPipe's Python Tasks setup guide lists macOS Apple Silicon support and Python 3.9–3.14: https://developers.google.com/edge/mediapipe/solutions/setup_python.

Inventory after MediaPipe registration: 17 implemented drivers and 13 fail-closed declarations in the unchanged 30-entry catalog.

## 2026-11-27 — ONNX Runtime CPU embeddings adapter (FOCUSED LOCAL VALIDATION PASS)

The native inference registry composes a dedicated ONNX Runtime adapter for local BERT-style `onnx` embeddings on Linux x86_64 CPU. It requires an app-managed venv with ONNX Runtime, NumPy and Tokenizers and local graph/tokenizer/config artifacts. It validates the narrow input/output tensor contract, performs attention-mask mean pooling, runs offline, bounds resource use and cleans up its owned process on cancellation/deadline. Developer-reported macOS validation passed 38/38 focused tests, targeted Ruff, compileall and root diff-check against revision `77f5471feab6457177ce7e5df3623bf0bae96db3`. Real Linux model-backed embedding smoke and embedding quality remain unverified. No provisioning or installation is performed.

Source commit: `d38232de27c0e2c840e4e1e9041d3f87c58e83c9`; adapter tests: `d399612ed7e86c2edb3a26b4a0c7af031d1e1555`; registry composition: `38fbdf59f23a74338a99eb5646fbf7775771cad1`; registry regression tests: `21da10764d3162d7dff282a872201a0251d607cb`. Main tip before this documentation sync: `abccf3cc5bea8b330498365ac9f3408127d1d76f`.

## 2026-11-27 — ExecuTorch focused validation PASS

Developer-reported macOS validation against corrected main passed: 37/37 focused unittest cases, targeted Ruff (`All checks passed!`) and targeted compileall (no diagnostics). This closes focused unit/regression, lint and syntax validation only. Real Linux x86_64 CPU model-backed generation and operational acceptance remain unverified. Evidence and exact commands: docs/history/VALIDATION_LOG.md.

---

The initial Ruff findings (import ordering and loop-variable binding) were corrected on main in commit 673cd96ae523368887ec3bd724088f7a1e137e8d. The corrected source has since passed developer-reported focused validation: 37/37 unittest cases, targeted Ruff and targeted compileall. Real Linux x86_64 CPU model-backed generation and operational acceptance remain unverified. Details: docs/history/VALIDATION_LOG.md.

---

Added and registered an ExecuTorch text-generation adapter for local `.pte` models on Linux x86_64 CPU. It uses the upstream experimental Python LLM Runner bindings from an existing app-managed venv, requires exactly one root-level tokenizer, runs offline, and bounds prompt/output/deadline with process cleanup. The registry remains at 30 catalog identities: 15 implemented drivers and 15 fail-closed declarations. Focused Backend tests, Ruff and compileall passed on developer-reported macOS validation; real model-backed generation, `.pte` delegate/operator compatibility, Runtime provisioning, Desktop integration and operational acceptance remain unverified. No package/model/Runtime was downloaded or installed. See `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed focused test follow-up (FOCUSED LOCAL VALIDATION PASS)

The developer's first post-syntax-fix run reported 28/37 tests passing, seven errors and two failures. Corrections on `main`: seven subprocess mocks now patch the inherited Transformers module where `asyncio.create_subprocess_exec` is defined; missing-executable health status is checked before host support; registry deferred count is corrected to 16 (14 implemented + 16 deferred = 30). Commits: `53e99a8a9518b499ac127e94754e21ca70727bb4`, `f60354ce1beefd8a70fb31bc14dfc3a059e5dece`, `b7e4a12a6d17a05698e6e2fd01e3745c4fa77f34`. Developer-local rerun passed: 37/37 focused unittest tests, targeted Ruff and targeted compileall. Actual Linux CUDA model-backed inference remains unverified. Exact commands and supplied evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed test syntax correction (LOCAL VALIDATION PENDING)

Corrected the DeepSpeed adapter test helper to use a valid `contextlib.contextmanager` and replaced all six invalid starred context-manager entries. The host simulation behavior is preserved. Source commit: `c9eaabfaf25490cdfe68ef9816b0f04964ff1a23`. Developer-local unittest, Ruff and compileall rerun is pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed Phase-I CUDA adapter (LOCAL VALIDATION PENDING)

Added and registered a DeepSpeed source-specific adapter for local Safetensors text generation on Linux x86_64 CUDA. Scope is one GPU and GPT-2/GPT-Neo/GPT-J architectures using documented DeepSpeed inference kernel injection; model artifacts are local and remote model code/network lookup are disabled. The adapter reuses the existing app-managed venv and bounded subprocess lifecycle, with CUDA health probing that does not claim model readiness. The 30-entry catalog identity set is unchanged; DeepSpeed format metadata now includes Safetensors. Fourteen drivers are implemented and 16 declarations remain fail-closed. Focused developer-local unittest, Ruff and compileall validation is pending; real CUDA model-backed generation remains unverified. No package/model/Runtime was installed or downloaded. See docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — TensorRT-LLM Phase-I offline CUDA adapter (FOCUSED LOCAL VALIDATION PASS)

Added and registered `TensorRtLlmManagedRuntimeInferenceAdapter` for local safetensors text generation on Linux x86_64 CUDA. It uses the current TensorRT-LLM Python `LLM` / `SamplingParams` API with the PyTorch backend, because the upstream 1.2 release removed the legacy TensorRT execution backend. The driver requires an app-managed Python venv and root-level `config.json`, `tokenizer.json`, and either one `model.safetensors` file or a validated sharded safetensors index. It pins model/tokenizer paths locally, sets `trust_remote_code=False`, forces offline Hugging Face behavior, disables TensorRT-LLM usage telemetry, caps prompt length at 8192 tokens and requires prompt plus requested output to fit the model context window; generation/output/deadline/concurrency remain bounded and terminates the owned process group on timeout/cancellation. Health probing checks package imports and CUDA availability only; it does not claim model readiness. No package installation, model download, engine build, HTTP serving or Runtime provisioning is included. No CPU, macOS, Windows, ARM or non-CUDA target is claimed. The Backend declaration and Desktop catalog format metadata now both expose `safetensors` rather than the removed legacy `tensorrt` checkpoint format; the 30 catalog identities and UI layout remain unchanged. Developer-reported focused local validation PASS on macOS: 39/39 adapter and registry unittest cases passed, targeted Ruff reported All checks passed!, and targeted compileall completed without diagnostics. This validates unit/regression, lint and syntax only; real Linux x86_64 CUDA model-backed generation and operational acceptance remain unverified. Upstream API references: https://nvidia.github.io/TensorRT-LLM/llm-api/ and https://nvidia.github.io/TensorRT-LLM/examples/llm_inference.html; release migration: https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/release-notes.md.

## 2026-11-27 — SGLang Phase-I adapter source update (FOCUSED LOCAL VALIDATION PASS)

A source-specific SGLang offline generation adapter is implemented and registered directly on main. It is limited to local safetensors text generation on Linux x86_64 CUDA, requires an app-managed Python venv and local config/tokenizer/weight artifacts, runs the documented offline Engine API with remote model code disabled, and bounds GPU memory, generation, output and process lifecycle. Health probing verifies the SGLang/PyTorch/CUDA environment without asserting model readiness. Adapter and registry tests are authored. The initial developer-local run exposed one stale deferred-count assertion and one Ruff import-order issue; both were corrected. Follow-up local validation PASS: 31/31 focused unittest cases, targeted Ruff clean, and targeted compileall clean; the timeout-test warning did not recur. Real model-backed Linux x86_64 CUDA inference remains unverified. Inventory is thirteen implemented drivers and 17 fail-closed declarations. No package, model or Runtime was downloaded or installed. Details: docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — vLLM Phase-I adapter source update (LOCAL VALIDATION PENDING)

A source-specific vLLM offline generation adapter is implemented and registered directly on main. It is limited to local safetensors text generation on Linux x86_64 CUDA, requires an app-managed Python venv and local model artifacts, runs offline with remote model code disabled, and bounds GPU memory, generation, output and process lifecycle. Health probing verifies the vLLM/PyTorch/CUDA environment without asserting model readiness; timeout failures map to the shared deadline taxonomy, and an explicitly empty CUDA_VISIBLE_DEVICES mask is preserved. Adapter and registry tests are authored; local unittest, Ruff and compileall are pending. Inventory is eleven implemented drivers and 19 fail-closed declarations. No package, model or Runtime was downloaded or installed. See docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

Transformers adapter follow-up: the environment probe checks Accelerate, required by low_cpu_mem_usage=True. Developer-local focused validation PASS: 25/25 adapter/registry tests, targeted Ruff clean, compileall clean. Real model inference and operational acceptance remain unverified. See docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Transformers Phase-I adapter source update (FOCUSED LOCAL VALIDATION PASS)

A source-specific Transformers causal-LM adapter is implemented and registered directly on main. It is deliberately limited to local safetensors text-generation models on Linux x86_64 CPU. It requires an app-managed Python venv, local config/tokenizer artifacts and either one root-level safetensors file or a validated sharded index; loading is offline with remote model code disabled. Adapter and registry regressions passed developer-local validation: 25/25 tests, Ruff clean and compileall clean. Inventory is ten implemented drivers and 20 fail-closed declarations. No package, Runtime or model was downloaded or installed. See docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — MLC-LLM focused Backend validation PASS

Developer-local macOS evidence: 23/23 focused adapter/registry unittest cases passed with zero skips; targeted Ruff returned All checks passed!; targeted compileall completed without diagnostics. This closes focused source/registry validation only. Real MLC model-backed generation, model readiness, Runtime provisioning, Desktop integration and operational acceptance remain open. The inventory remains nine implemented drivers and 21 fail-closed declarations at the time of that batch. See docs/history/VALIDATION_LOG.md.

## 2026-11-27 — MLC-LLM focused Backend validation PASS

Developer-local macOS evidence: 23/23 focused adapter/registry unittest cases passed with zero skips; targeted Ruff returned `All checks passed!`; targeted compileall completed without diagnostics. This closes focused source/registry validation only. Real MLC model-backed generation, model readiness, Runtime provisioning, Desktop integration and operational acceptance remain open. The inventory remains nine implemented drivers and 21 fail-closed declarations. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — MLC-LLM Phase-I adapter source update (LOCAL VALIDATION PENDING)

The MLC-LLM source-specific text-generation adapter is implemented and registered directly on `main`. It is limited to precompiled local MLC model directories on Linux x86_64 CPU, requires an app-managed Python venv plus `mlc-chat-config.json` and one root-level `.so` model library, and calls the documented `MLCEngine` API with the library explicitly supplied. No model compilation, Runtime/package installation or model download is performed. Inventory is nine implemented drivers and 21 fail-closed declarations. Focused tests are authored; local unittest, Ruff and compileall are pending. See `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Piper adapter focused validation PASS

Developer-local evidence: 20/20 focused unittest cases passed, targeted Ruff clean, targeted compileall completed without diagnostics. This closes focused source/registry validation only; real Piper model synthesis, model readiness, provisioning, Desktop integration and operational acceptance remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Piper Phase-I adapter implementation update

The Piper source-specific TTS adapter is committed directly on `main` and registered in the shared 30-engine Backend registry. It supports only local ONNX voice artifacts, `text_to_speech`, and Linux x86_64 CPU; it invokes the already-present Piper CLI with bounded input/output/deadline and cancellation cleanup. No Runtime or voice acquisition/provisioning is included. Inventory at that point: eight implemented drivers and 22 fail-closed declarations. Focused tests are authored; developer-local unittest, Ruff and compileall are pending, so no validation PASS is claimed. Phase I remains in progress.

## 2026-11-27 — Faster-Whisper focused Backend validation PASS

Developer-local macOS validation on the updated `main` checkout: the focused Faster-Whisper + bundled-registry unittest command ran 20 tests (19 passed, one opt-in pre-provisioned real-model smoke skipped); targeted Ruff returned `All checks passed!`. This supersedes the earlier pending-validation note for this driver. Real model transcription/readiness, Runtime provisioning, Desktop integration and operational acceptance remain open. No download or installation was performed. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Phase I implementation status (ADR-123)

### Branch update — faster-whisper CPU driver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The `faster-whisper` source-specific ASR driver was added and registered directly on `main` for `ctranslate2` models on `darwin/arm64/macos-arm64/cpu`. It requires an app-managed Python venv and an already-present local CTranslate2 model directory, runs the upstream `WhisperModel` API with `local_files_only=True`, bounds model/audio/output/deadline and serializes execution. The child process uses an offline environment and is reaped on timeout/cancellation. The 30-entry catalog remains unchanged. This implementation brought the Phase-I count to seven implemented drivers and 23 deferred declarations at that point; the source and focused regression tests were committed directly on `main`. Developer-local focused unittest and Ruff validation subsequently passed; the optional real-model smoke remains unverified and skipped because pre-provisioned artifact paths were unavailable. No Runtime or model was downloaded or installed.



**Active focus: Phase I — Adapter Implementation.** The shared registry/lifecycle contract is present. Nine source-specific inference drivers are registered: `llama.cpp-cli`, `ollama`, `whisper.cpp`, `faster-whisper`, `mlx-lm`, `openvino`, `onnxruntime-genai`, `piper` and `mlc-llm`. The other 21 catalog identities remain fail-closed declarations. Their descriptors now separate adapter implementation from installation: `adapter_state=deferred`, `deferred_reason=source_specific_inference_driver_not_implemented`, compatibility `execution_state=adapter_not_implemented`, and stable failure `ADAPTER_NOT_IMPLEMENTED`.

**Phase II — Runtime Acquisition & Installation** is separate and deferred. It owns official-source resolution, consent, provenance/artifact verification, dependency closure, managed provisioning/installation, activation, rollback and recovery. Existing acquisition code is preserved and is not invoked from Phase-I adapters.

The 30-entry Desktop catalog, cards and UI are unchanged. Adapter implementation, installability, installed state, activation, runtime health, model readiness and verified generation remain independent. Registry admission now rejects non-boolean implementation states, malformed/duplicate capability declarations, and deferred entries that claim executable support; focused regression tests were added. Local validation for this hardening change is pending because a local checkout could not be obtained in this environment; no PASS is claimed. Phase I is **in progress**, not complete. Local validation for the ONNX Runtime GenAI driver and its registry tests is pending; no test PASS is claimed.

Governing decision: `docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md`.
ONNX Runtime GenAI model preflight now requires root-level model artifacts and valid object-shaped configuration/tokenizer JSON, bounded to 4 MiB/64 MiB before parsing. Regression tests cover nested-only artifacts, malformed metadata and oversized configuration. Source commits: `2ef0b6dd42d38352f2fdf9d7a3c6e46131b2dcb4`, `1158baf44196ce6c4814af7f824cbe12dac2c342`, `e83fae4c2f6eb9f26ec9d45d845d9dbab2c5130c`; test commits: `5368e55c0190d068fa6493ed6f98b31eb2aefe00`, `3c785347c1be722e6f7a6cf33f0424218d95a751`, `6bb85e5c80f207816669e1a245c2b016c46f2f6a`. Local validation remains pending; no PASS is claimed.

---

## 2026-11-27 — OpenVINO PyPI wheel metadata review validation PASS (PROVISIONING PENDING)

The pinned OpenVINO PyPI release resolver and authenticated read-only review endpoint have developer-local focused Backend evidence on main commit `35c6ef354d3de17f9ddc1ff777577f70e4d23947`: **27/27 tests passed**, targeted Ruff reported `All checks passed!`, and targeted compileall completed without diagnostics. This validates metadata resolution and API behavior only; wheel-byte verification, full dependency closure, package installation, managed environment provisioning, Runtime activation, Desktop integration and real inference remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Batch 2 MLX-LM driver source slice (LOCAL VALIDATION PENDING)

A source-specific `mlx-lm` text-generation driver is now registered. It is restricted to macOS arm64/Metal and an app-managed Python virtual environment, runs offline through a fixed Python entrypoint, and enforces bounded inputs/output/deadline, model file-count/size and process cleanup, and serializes generation to one in-flight process. Focused tests were added but have not been run locally. Isolated package provisioning, real model generation, Desktop installation and operational acceptance remain open. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`.

---

## 2026-11-26 — Batch 2 direct-upstream release review: focused Backend validation PASS

The release-review/acquisition API slice has developer-local focused Backend evidence: **34/34 tests passed**, targeted compileall completed without diagnostics, and final targeted Ruff reported `All checks passed!`. Three import-order-only corrections were committed on `main` (`ca17f9af`, `737176b8`, `50b921a9`); the test/compileall runs preceded these non-behavioral corrections. This is a focused Backend validation PASS, not complete Batch 2 acceptance. Desktop validation and real Runtime installation, activation, probes and inference remain open. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Provenance validation update

Developer-local report: all 8 focused provenance unit tests passed; compileall and diff-check completed without diagnostics. Ruff identified two style findings (import ordering and quoted forward annotation), corrected on `main` in commit `11680b517632000fcbe882ac8b894ec180f5d348`. A post-fix rerun remains pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Direct-upstream Runtime provenance model (SOURCE COMMITTED; 8 UNIT TESTS PASS; RUFF RECHECK PENDING)

A typed, frozen provenance record now binds exact official GitHub release metadata and the downloaded artifact digest. Publisher-declared digest matches are distinguished from locally computed-only digests. The record is explicitly metadata-only and non-installable; it is not a signed Manifest v2 candidate or Registry record. Eight focused unit tests passed; compileall and diff-check produced no diagnostics. Ruff's two reported findings were corrected, with final Ruff rerun pending. The provenance factory independently verifies the downloaded file's regular-file type, exact byte size and SHA-256 before accepting its typed record; it remains non-installable.

See ADR-122, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, the official Runtime adapter roadmap and validation log.

---

## 2026-11-26 — Ollama official release acquisition source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

The existing official-upstream acquirer now has a narrowly scoped Ollama Windows x86_64 path for the exact standalone ollama-windows-amd64.zip asset. Install scripts, the interactive EXE, GPU variants, macOS packages and Windows ARM64 fail closed. The code reuses bounded download and publisher/local digest verification; it does not install or activate the Runtime and does not add a Desktop acquisition action. Developer-local Backend validation is pending; no operational smoke is claimed. Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70, b103a1e97ad3117964874180fed8d3825cec547c, 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting). Full scope: docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md; validation: docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — Desktop Whisper acquisition repair: focused local validation PASS

Developer-reported macOS validation on `main` checkout `9961baa16c8bad854c80de38cdb3a9423d64fbe0`: the focused Flutter suite passed **127/127**; targeted `flutter analyze` completed with **83 info-level findings** and no warning/error diagnostics in the supplied output (remaining findings are in `native_inference_service.dart` and `native_inference_service_test.dart`); repository-root `git diff --check` completed without diagnostics. Dart formatting was not checked. This confirms the previous parser/duplicate-declaration failure in `native_inference_screen.dart` is no longer reported. This is focused source validation only; real Runtime installation/activation and Whisper audio transcription remain open. Exact commands and scope: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Desktop Whisper acquisition source repair (SOURCE COMMITTED; REVALIDATION PENDING)

Developer-local testing on the pre-repair source checkout reported 127/127 focused Flutter tests passing, but `flutter analyze` exposed a malformed raw regular-expression literal and duplicate package-task method declarations in `native_inference_screen.dart`. The screen's syntax was repaired in source commit `e2162577033065eef5a5330d1821ad313f596dbe`. The one-file verified GGML chooser and dedicated Whisper task handoff are now represented once in the screen implementation. Do not treat the earlier passing tests as validation of this repair; formatting, focused tests, analyzer and `git diff --check` are pending rerun.

---

## 2026-11-26 — Managed Whisper model acquisition handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Hugging Face catalog and Desktop now support acquisition of a managed whisper.cpp model: exact official repository and ASR metadata gate, root-level GGML artifact list with source digest/size, explicit one-file selection, existing `whisper_cpp` package-task handoff, and refresh of the Managed Whisper inventory after successful digest-verified completion. The existing pinned revision, metadata review, consent, downloader and model store are reused.

Source HEAD: `93d42ccc77d5f1a57e532ca792827157e17a3ad8`. Backend/Dart formatting, tests and analyzer for this slice are pending. The prior 128/128 Desktop test and clean analyzer report applies to checkout `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`, before this acquisition change. Real Runtime installation/activation and model-backed transcription remain separate acceptance gates. Evidence/commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Managed Runtime candidate review UI: developer-local validation PASS

Focused macOS Desktop validation on checkout `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`: **128/128 Flutter tests passed**, targeted analyzer reported **No issues found** (4 items), and `git diff --check` produced no diagnostics. A standalone Dart format check was not reported. Actual signed Runtime installation/activation and model-backed transcription remain unvalidated/open; the Whisper acquisition source handoff is now committed and awaits its own local validation.

See `docs/history/VALIDATION_LOG.md` for commands and evidence.

---

## 2026-11-26 — Managed Runtime candidate review UI reconnection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Native Inference screen again exposes the existing signed Runtime candidate review action for a selected model only after compatibility reports `installable=true`; review/install status and errors are visible. Existing explicit candidate approval, verified installation tracking and separate activation boundaries are unchanged. Inert tuning state and the reported analyzer cleanup items were corrected in source. Local Dart formatting, focused Flutter tests and targeted analyzer are pending; no PASS is claimed.

Source commits: `954c962a6f9e595c7993887c1ada5603a326e9b6`, `6b3c69aed6596e9a18e60b22c30212311195199a`.

---

## 2026-11-26 — Whisper multipart test transport correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The transcription service correctly sends an `http.MultipartRequest` through `Client.send()`. The test previously used `MockClient`, whose handler receives a flattened `http.Request` after streaming, so asserting the original multipart type was invalid. Replaced that test transport with a focused `BaseClient` capture that inspects the multipart request before serialization while returning the expected streamed API response. Commit: `1b7e5db97d4a65d61ef037c2510e2de8b14cf369`. Local Flutter rerun remains pending; no PASS is claimed.

---

## 2026-11-26 — Whisper Desktop validation fixes (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the audio picker to use the `file_picker` v12 single-file API (`FilePicker.pickFile()`), matching the pinned dependency and existing Desktop usage.
- Initialized the native local-backend authentication channel in the Whisper service tests and asserted the bearer header for both inventory and multipart transcription requests.
- Developer-local validation reported two service-test failures caused by missing test authentication setup and one analyzer error from the removed `FilePicker.platform` API. The source fixes are committed; the focused rerun is still required. Existing analyzer warnings/info outside these fixes are not claimed resolved.
- Source commits: `5668d778db8f76ef557cebb31b94e41bd332295b`, `4c1399d0b74ec3dc4542ef6e66769e16b4399b90`, `642171bef2b3041cfcf15dfa6a1cd49c003867b5`.

---

## 2026-11-26 — Managed whisper.cpp Desktop ASR workflow (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop Native Inference now has a dedicated Whisper ASR section backed by the existing authenticated Backend API and NativeInferenceService: verified model inventory refresh, explicit model/audio selection, exact active-Runtime gating, transcription dispatch and transcript/error rendering. It reuses existing UMRP Runtime activation and introduces no parallel installer or model store. At the time of this entry, the panel used only already-managed models; the later 2026-11-26 acquisition handoff entry supersedes that limitation with explicit verified GGML artifact selection and managed download.

Scope is the Desktop interaction layer only. Flutter format, focused widget tests, analyzer and real model-backed transcription smoke require developer-local validation. The Runtime's currently declared host remains macOS 15+ arm64 CPU.

---

## 2026-11-26 — Whisper source metadata normalization fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Hugging Face metadata review canonicalizes pipeline_tag hyphens to underscores. The whisper_cpp package gate and inventory now require automatic_speech_recognition, matching the actual review contract. Source commits: 2750d25184b71c16a892bc7cf4365f7e0430f33c, 3f0a9f01655537f69da6ca36e3dce5ece64a7a87, b2b97fd573137f99bbdcb35bec10fa24bbda6691. Local validation remains pending.

---

## 2026-11-26 — whisper.cpp request-level resource serialization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed ASR API now serializes model hashing, temporary audio staging and Runtime dispatch through an app-owned one-slot semaphore, closes the upload and releases the slot on all paths. Commits: db0eea5db8cbfc567605cfde0cfdc5bfc0e5eb50 and 484bd1e366d9809050dc7f6cb5e2801840ca808a. Latest source commit: 484bd1e366d9809050dc7f6cb5e2801840ca808a. Backend and Desktop local validation remains pending.

---

## 2026-11-26 — whisper.cpp concurrency bound (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The source-specific driver now serializes ASR to one in-flight subprocess per adapter instance, preventing concurrent Whisper model loads from exhausting memory. A focused concurrency regression was added. Source commits: a3d03439d7688cefba7722bb2e2b133c9cd69efe, a4b29e9a4e7bceb8d7e66d6a0752aaaee01a970c, 9c0c9ac7fbbbee9e203ba8bc2e421a8da2f03010. Latest source commit: 9c0c9ac7fbbbee9e203ba8bc2e421a8da2f03010. Local Backend/Desktop validation remains pending.

---

## 2026-11-26 — whisper.cpp host-floor enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed ASR route now enforces the build-lock minimum host of macOS 15+ arm64 before reading the Whisper model inventory or dispatching. The unsupported-host regression was added in commit a1aa7253eba9f8f15d09c023c85b6c2adf45de1a; API gate commit 429347f0ff2105bad94de0770d7d5c7b947def76. Latest source commit for this slice: a1aa7253eba9f8f15d09c023c85b6c2adf45de1a. Backend and Desktop local validation remains pending.

---

## 2026-11-26 — whisper.cpp Desktop client source sync (LOCAL VALIDATION PENDING)

Desktop NativeInferenceService now has authenticated model-inventory and multipart transcription methods. The first insertion was found corrupted during source review and was repaired in commit e08248b3411a19db2c1fa75bafb13c4d86b992ea before finalizing this slice. Follow-up source hardening includes no-follow model hashing/private audio staging (026a6b7f8e7cf8665ba2e4fdadbd45e5178c4b56) and official quantized model filename support (0c164c827f7d7a502d9c6993c871054000e3a6dc, 6f9d45537afb763ba6920d56cad06a2ca90aa5fd). The current implementation head for this slice is e08248b3411a19db2c1fa75bafb13c4d86b992ea. Backend and Desktop local validation remains pending; see docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — whisper.cpp managed ASR API and model lifecycle slice (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend now accepts only a source-pinned whisper_cpp model package from ggerganov/whisper.cpp, inventories completed digest-verified models, and exposes authenticated multipart transcription through the exact active whisper.cpp Runtime and its execution lease. Audio staging is temporary and bounded; model SHA-256 is rechecked before execution. Desktop NativeInferenceService now has Whisper model-inventory/transcription methods, and python-multipart is pinned in Backend requirements.

Implementation commits: b1e2bb3fbbf76c5a33e66a17947239aa79775d64, b1408791abbe9904404733e496f974ef5d3a1176, 07a4e119e8875a29e2d653127ed2a018c08f97a0, 05f830b007fcb90d228b85221365d2a2ae636a84, 68c762d1b3bdc9fca0d5ffc807cdcc45dffdf416, 9b890403edecd32ad737b92893b3dc6b49da8b2d, 47a32cca713f03f62e5ffcfa12f85b34baaf98bd, e466e33cff7eb08010ad870e53ce5b697792aeba, 7db33511f72638fd4451f442e4118af9a28639cb, 49cdc8a1f23abd4ce2587850f96087b1ae9e35d1, 19aa70c4b3fec4d45f225c1c4e3c6cc7713076e7, 23ed88f4c353959ab2ca5d62e4b56aaf1b92eccd, ffac0c89431bafd1262c8f139cb36d6fe6ad82e6.

Validation has not yet been executed locally for this slice. New focused tests, Ruff, compileall, Dart format/analyze and git diff --check are pending. Real signed Runtime installation/activation, actual model acquisition and transcription smoke remain separate gates. The Native Inference screen workflow is not yet complete. See docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — whisper.cpp source-driver validation

Developer-local macOS evidence on `main` through `7724182081005258b47ae250e35e8a5eb6674d95`: 28 focused unit tests and targeted Ruff passed; targeted compileall and root diff-check passed in the preceding run. Source-driver validation is closed. Operational Batch 2 acceptance remains open pending authenticated ASR dispatch, managed model lifecycle, Runtime installation/activation and real transcription smoke. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — whisper.cpp adapter local validation update

Developer-local macOS report: 28 focused tests passed; compileall and root diff-check passed. Ruff reported one `RUF012` issue, corrected on `main` at `79cab3b8585fe791d7e279deae827eae6baf0d77`. Post-fix Ruff and focused test rerun are pending. Authenticated ASR route, model/install lifecycle and real transcription smoke remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 started: whisper.cpp ASR driver source slice

A source-specific whisper.cpp adapter is committed in the existing registry. It implements bounded CLI-backed ASR using the pinned upstream source and declares only macOS 15+ arm64 CPU. Registry dispatch remains fail-closed until authenticated ASR API/audio staging/model inventory/active lease integration is complete. Local validation and real runtime smoke are pending. See `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`, `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Current implementation state: Batch 1 native adapter lifecycle contract

**Implementation source commit series:** `613761db1d110cc8acb8321d8b0eed54d502ee7c` (core contract), `88d821619f91f579c7dacb0b46cab88a9e275099`, `3091f5608fa48db0c470ef0f91634691c9556acb`, `61c2721d585644b3eca2c261e027fa6e5552d5d0`, `039922d2393932f9238a41d75188e920e59a066c`, `afeb01fedf709bc866da2d71860f15c206dad288`, `c6d85a7d37098df86848c75488ae51a1d1a41789` on `main`.

The Batch 1 shared lifecycle contract is source-committed: common adapter health/readiness types and registry probes, model-readiness separation, stable failure taxonomy and reason-preserving resolution, bounded deadlines, cancellation propagation, and llama.cpp/Ollama health probes. Managed generic inference supports request deadlines up to 1800 seconds; managed Ollama is bounded to 600 seconds by its existing inference client.

**Validation:** developer-local macOS focused validation PASS against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`: 129 unittest tests, targeted Ruff, compileall and root `git diff --check` all passed. Real installed-runtime smoke and Windows execution remain separate gates. Do not treat GitHub Actions as acceptance evidence.

See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`, and the newest entry in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Ollama managed native driver focused validation PASS

The focused Backend validation was run locally by the developer on macOS against `main` HEAD `54592f873d87860024fbe0daa540486ca74eacf2`: **156/156 unittest tests passed**, targeted Ruff passed, targeted compileall passed and repository-root `git diff --check` passed. The exact commands and scope limits are recorded in `docs/history/VALIDATION_LOG.md`. Real Ollama acquisition/installation, signed activation/recovery provisioning, model availability and live inference smoke remain open; Windows execution is not validated.

---

**Previous locally validated source baseline:** `main` at `54592f873d87860024fbe0daa540486ca74eacf2`. The Ollama managed native driver and its focused source-level regression suite have passed developer-local macOS validation; real runtime installation/activation and live inference smoke remain pending.

## 2026-11-26 — Current implementation: Ollama managed native driver

## 2026-11-26 — Batch 2 first target: managed native Ollama driver (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

The existing managed adapter registry composes a source-specific `ollama` driver alongside `llama.cpp-cli`; the focused driver and integration regression suite is locally validated on macOS (156 tests, Ruff, compileall and diff-check PASS). The driver starts only the exact executable returned by the trusted active Runtime controller using fixed argv (`ollama serve`), a filtered environment, a dynamically selected loopback port and a bounded `/api/version` readiness probe. It owns the process group through Backend shutdown, bounds concurrent generation to two requests, and uses the existing local request cancellation path.

The new authenticated `POST /api/v1/native-inference/ollama/generate-managed` route requires the exact active Runtime ID `ollama`, an execution lease and an exact host-target match. The release composition selects its primary Runtime before startup with trusted `MYAGENT_PRIMARY_RUNTIME_ID=ollama`; the default remains `llama.cpp-cli`. Model identity is an Ollama model tag, not a filesystem path. The driver checks the local `/api/tags` inventory before generation, rejects cloud tags, and never invokes model pull. Only text generation is supported in this slice; vision and embeddings remain deferred.

Host gates follow official upstream documentation: macOS 14+ arm64 (CPU/Metal) or x86_64 (CPU), and Windows 10 22H2+ x86_64 (CPU). Metal is declared only for macOS arm64; CUDA, Vulkan and other GPU backends are not declared. Official references: https://github.com/ollama/ollama/blob/main/docs/macos.mdx and https://github.com/ollama/ollama/blob/main/docs/windows.mdx.

Runtime acquisition, model download, installation, activation/recovery provisioning and real inference smoke remain separate gates. This source batch does not download or install any executable, package, model or dependency. Developer-local focused source validation passed on `54592f873d87860024fbe0daa540486ca74eacf2`; this does not validate a real Ollama installation or live inference smoke.

---

## 2026-11-26 — Deferred adapter declarations remain non-executable

The remaining 25 non-llama.cpp registry entries expose only declared format/task metadata; supported format/task sets remain empty, supports() returns false, and generation resolution excludes them with ADAPTER_NOT_IMPLEMENTED. Source-specific drivers also exist for whisper.cpp, MLX-LM and OpenVINO alongside llama.cpp-cli and Ollama. Adapter implementation state is separate from installation; no install or readiness claim is inferred.

## 2026-11-26 — 29 bundled project adapter declarations committed (LOCAL VALIDATION PENDING)

The existing managed adapter registry contains all 30 catalog identities: five source-specific drivers (llama.cpp-cli, Ollama, whisper.cpp, MLX-LM and OpenVINO) and 25 deferred declarations. Deferred declarations are non-executable and fail closed with ADAPTER_NOT_IMPLEMENTED. The adapter descriptor now reports adapter_state and deferred_reason independently of Runtime installation. No Runtime executable, library, dependency or model is downloaded or installed by Phase I. The 30-driver goal remains incomplete.

Source commits: d5e9ba8, 188f458, 707e90e, 24a4d5a, d67dd64, bd45929. See ADR-121, Native Inference Engine Contract, Bundled Adapter Roadmap and Validation Log.

---

## 2026-11-26 — Native adapter host-target registry slice locally validated

Developer-provided macOS validation on `main` HEAD `0b2fba0029d6740e90ecb94fac80696aa58199b1`: focused adapter tests **10/10 PASS**, targeted Ruff **PASS**, targeted compileall **PASS**, and root `git diff --check` **PASS**. This closes validation for the exact host-target registry slice only. Batch 1 remains open for health/readiness, structured failure taxonomy and bounded cancellation/lifecycle integration. No additional runtime or Windows support is claimed.

---
## 2026-11-26 — Batch 1 native adapter host-target registry foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing managed inference adapter registry now supports explicit exact host target declarations `(OS, architecture, ABI, backend)`, validated at trusted registration and exposed in adapter descriptors. `resolve_for_host()` requires an exact runtime/model-format/task/host match and fails closed when no host matrix is declared. Existing `resolve()` and llama.cpp registration remain unchanged. No additional runtime or new Windows/macOS support is claimed. Developer-local tests and static checks remain pending. See ADR-121, the Native Inference Engine Contract and the bundled adapter roadmap.

Source commits: `f70f28dae37e8afe7862c4aa13641b4b9bc9cc44`, `4110678c6e0cde3492c77264ee20a5636c0d039d`, `647036b3c10246712e1003b25108db585c2da025`.

---
## 2026-11-26 — ADR-121: native adapters for 30 bundled inference projects (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

Accepted the Windows + macOS native-local execution architecture for the 30-entry Bundled inference engines catalog. The catalog is project identity metadata, not runtime support evidence. The existing managed adapter registry remains canonical; only `llama.cpp-cli` is currently registered. Each adapter must declare verified host targets, formats/tasks, local execution lifecycle, health, bounds and cancellation. Platform support is per-runtime and fail-closed. See ADR-120, the Native Inference Engine Contract and `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`. No additional adapter or platform support is claimed.

Source documentation commits: ADR `628f849de106f515b44a90cf0cffbb36d136586b`; Architecture Decisions `641490d275f5998e99c4560165578a3875fa12d8`; Native Inference contract `285c3ad7f0e4d02f8307f1e3a3e5ee99ae62b034`; roadmap pending commit.

---
## 2026-11-26 — Signed Runtime Extensions Desktop panel removed

The standalone Desktop Signed Runtime Extensions package-review, capability-grant and revocation panel is removed. The dedicated widget file and its screen import/invocation are deleted. The separate UMRPM Runtime candidate review and installation-approval UI remains in place. Backend Extension trust/consent services, APIs, state persistence and contracts are unchanged.

Focused developer-local evidence: `managed_runtime_inference_section_test.dart` passed 3/3; root `git diff --check` emitted no diagnostics. Targeted analyzer reported 3 warnings (two unused Runtime consent state fields and the unreferenced `_reviewRuntimeCandidates` method) and 3 info-level lints; analyzer is not recorded as PASS.

Source commits: `e9315f11f35733a663b09a8a2c562be7bcba3192` (screen), `7c81315f480b116e89f56c1c2019169174c58f22` (widget deletion and resulting main HEAD).

## 2026-11-26 — Bundled Runtime catalog validation passed

Developer-provided local macOS evidence for source HEAD `380c7b180081291222d4891b03cabfc8c735517d`:
- `flutter test test/services/runtime_engine_catalog_test.dart test/bundled_inference_engines_section_test.dart`: **PASS**, all 6 tests.
- `flutter analyze lib/services/runtime_engine_catalog.dart lib/screens/bundled_inference_engines_section.dart test/services/runtime_engine_catalog_test.dart test/bundled_inference_engines_section_test.dart`: **PASS**, no issues found.
- `git diff --check`: **PASS**, no diagnostics.
- Dart formatting was not shown in the submitted terminal output; it remains unverified.

This supersedes the pending local-validation status for the Runtime catalog loading/widget-test correction. No claim is made about unrelated analyzer findings in `native_inference_screen.dart` or broader project suites.

## 2026-11-26 — Bundled Runtime catalog testability correction

The 30-engine catalog parser/asset loader is extracted into `desktop/lib/services/runtime_engine_catalog.dart`. The Bundled engines widget accepts the production loader by default and an injectable loader for deterministic widget tests. The test suite loads the actual packaged asset once and reuses the validated catalog; a focused service test verifies the real asset and malformed-input rejection. This is a testability/layering correction only; Installed state, disabled Install behavior and managed Runtime lifecycle are unchanged. Source commits: `b2a1566418dc642d6c6502469ed2c29186ff9f2f`, `d5054f377c884fd3c7406d404eec963dc8c84fc3`, `4b1427a6639bfe222163857293b0b6140698c4cf`, `f4c2b040e2431d4c90c6e555f0bbd5e7f3409a37`. Local validation pending.

## 2026-11-26 — Bundled Runtime widget-test synchronization correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The Bundled inference engines widget tests no longer use `pumpAndSettle()` while the section displays its indeterminate loading indicator. A bounded test helper waits for the fixed catalog GridView to appear before assertions. This is test-only; production UI behavior is unchanged. Developer-reported pre-fix results were 1 passed / 3 timed out; post-fix local Flutter validation is pending. Source commit: `90d9519541d3f05634d6a7bf8ebbd121bfe42941`. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-26 — Fixed 30-engine Bundled inference catalog (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop's Bundled inference engines section now renders all 30 official upstream Runtime identities from an app-owned static asset. Installed state is based on exact managed Registry runtime IDs; only `llama.cpp-cli` is currently mapped to the llama.cpp card. Other engines remain Not installed. An Install button is shown but disabled for each unsupported engine until a source-specific adapter is connected to the existing consent, Installer, Registry and activation lifecycle. The llama.cpp acquisition endpoint remains download-only and is not treated as installation.

The Discovery Runtime UI widget and search handoff were removed from Desktop. The model compatibility workflow and Backend discovery API/contract remain intact. No Backend installer, parallel Registry or lifecycle was added.

Source commits: `4028fc8142b964946345e52a85500ce32b1c099b`, `8172a3a9614dd7452f872dea33ea74efc47e82b0`, `7eb2a092da506869dc3d86e0165194194735c85c`, `e428d3f9639697f6d06b02c2fa4aa10c74d22f4a`, `b84d11c31ec55598022aaa07135652b6f774ae06`, `c5795cc1636c608e9a1690a94768b0f46227ed7a`, `d9b77dc2c53393987c6b5d9df98ed75f25a7e498`, `712667cd66a73cbe2a20e0ba77d9509517564177`.

**Validation: PENDING on developer macOS.** Required commands are recorded in `docs/history/VALIDATION_LOG.md`; no Flutter test/analyzer/format or local diff-check PASS is claimed.

## 2026-11-25 — Runtime Discovery catalog expanded to 30 engines (LOCAL VALIDATION PENDING)

The existing official upstream Runtime catalog and model-scoped Discovery Runtime grid now cover 30 curated project identities. The API defaults to and permits 30 results, and Desktop requests the full catalog. The 30 records span language, general ML, ONNX, diffusion/image/video, speech, edge/mobile, serving and distributed inference. This is discovery-only: repository allowlisting does not verify release artifacts or establish host compatibility/installability/readiness. Only llama.cpp retains its existing registered direct-acquisition adapter; the other 29 remain discovery-only. Backend/Desktop local validation is pending. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, ADR-118, Changelog and Validation Log.

## 2026-11-25 — Official Runtime Discovery engines displayed as cards (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing model-scoped Discovery Runtime UI now renders all source-verified official upstream Runtime results in a responsive card grid styled after Bundled inference engines. The app-owned discovery catalog currently contains nine official project identities: llama.cpp, Ollama, MLX-LM, MLC LLM, whisper.cpp, vLLM, OpenVINO, TensorRT-LLM and SGLang. Unverified community results and Runtime Extension descriptors remain separate and are not presented as official. Only the existing llama.cpp result retains its explicitly consent-gated acquisition action; this UI change does not make other engines installable or alter Backend discovery, trust, compatibility or lifecycle contracts.

Developer-local Desktop formatting, widget tests, analyzer and root diff-check are pending. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-25 — ADR-119 slice 1: typed durable model-adapter binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing Runtime Extension state store now persists a separate typed model-adapter binding scoped to exact active Runtime candidate identity including `candidate_fingerprint`, exact signed Extension identity, immutable ZIP package digest, ABI, model format and task. New bindings require active Runtime state, matching signed declaration and durable `inference.model_adapter` consent. Existing schema-v1 state migrates in memory to schema v2 while preserving protocol bindings. Focused regression tests are committed; developer-local validation is pending. No API binding endpoint, execution lease, WASM prepare/finalize or managed generation integration is implemented. See ADR-119, the Runtime Extension Host Contract and Validation Log.

## 2026-11-25 — ADR-119 whitespace recheck PASS; implementation inspection next

The developer fast-forwarded local `main` to `356625a84c74299582609a13c8b7204466f83a34` and confirmed `git diff --check 33d17882d276788a6653a43cd51c6e2f957c25c1..HEAD` completed without diagnostics. Unrelated modified/untracked local data under `backend/data/` and `data/` remains preserved. This closes the ADR documentation whitespace check only; typed model-adapter binding, lifecycle-safe dispatch and managed generation integration remain unimplemented. See `docs/history/VALIDATION_LOG.md` and ADR-119.

## 2026-11-25 — Runtime Extension model-adapter execution design (ADR-119 ACCEPTED; IMPLEMENTATION PENDING)

The next Runtime Extension slice is now specified: `inference.model_adapter` is a constrained two-phase WASM pre/post-processing adapter around an existing trusted app-owned Runtime inference driver. It does not execute engines, access model files or choose executable/Runtime identity. Prepare/finalize use the existing no-import Wasmtime ABI in separate fresh instances; the host owns model paths, driver execution, exact active Runtime candidate identity (including `candidate_fingerprint`), consent/revocation checks and lifecycle synchronization. Typed model-adapter binding and `generate-managed` integration are not implemented yet. See ADR-119 and `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`.

## 2026-11-25 — Runtime Extension model-adapter declaration and consent

The signed Extension Manifest v1 can now optionally declare `inference.model_adapter` using ABI `myagent-model-adapter/1` and bounded supported-format/task lists. Backend verifies the declaration as part of the exact signed manifest; Desktop presents it for explicit package-scoped consent. Existing v1 manifests remain compatible. The declaration, consent and first typed durable binding primitive are source-implemented; package-store-backed binding API, lifecycle lease, managed adapter registration and execution through `generate-managed` remain the next implementation milestones. Developer-reported focused macOS validation: Backend Ruff PASS, 61 pytest tests PASS, compileall PASS, Desktop service tests 115/115 PASS and root diff-check PASS; targeted analyzer reported 73 info-level findings (exit status not captured). See ADR-111, `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`, `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-25 — Runtime Extension immutable package store (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

After explicit approval of `inference.custom_protocol`, the exact signed Extension ZIP is stored once in a private, bounded, immutable SHA-256 content-addressed store under the Application State Root. Review and decline do not persist bytes. Binding and dispatch accept either the existing `package_base64` form or the stored `package_sha256` digest. Every use reloads and hashes the object, then rechecks current durable consent/revocation and re-admits the publisher signature, manifest and WASM module digest. The standard managed GGUF inference route and WASM isolation boundary are unchanged.

Store bounds: 65 MiB per archive, 128 objects, 256 MiB total; POSIX directories/files are 0700/0600. Objects are immutable and no retention/deletion policy is inferred. Source commits: `00d85dd184375a0c813d993c3f7acc32c2567f47`, `8dde1b158ecc03ad5083a4ea99d664d77ab975f3`, `9218c3d852d3e6b4bc0cceafe1026f3e55601970`. Developer-reported macOS validation: Ruff PASS, 49 focused tests PASS (0.89s), compileall PASS. Initial `git diff --check` found an extra blank line at EOF; that whitespace-only issue is corrected in a follow-up commit and requires a final diff-check rerun. See ADR-114 and `docs/protocols/RUNTIME_EXTENSION_PACKAGE_STORE_CONTRACT.md`.
## 2026-11-25 — Debug local Backend Runtime trust handoff (SOURCE COMMITTED; MAC VALIDATION PENDING)

The local launcher previously started Uvicorn without binding the selected app bundle version and without consuming the documented external Development acquisition-config path. It now reads `CFBundleShortVersionString` from the exact selected `desktop.app`, and optionally accepts `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH` through the existing Batch 06 bounded loader. The loader requires an external, regular, non-symlink file, strict bounded JSON, a valid acquisition schema and a `myagent-debug-*` Trust Domain; the config must also remain outside the selected app bundle. The launcher sets `MYAGENT_RUNTIME_DEBUG_MODE=1` and passes only the validated public trust document. With no explicit path, it clears inherited acquisition/debug variables and remains fail-closed. It never creates replay state or generates trust keys.

Source commits: loader `ff789263129ef6ad3ee0989eff0ed61feaa30403`; regression `c99af93cd0b1b6ade8177a728746889866cd7d42`; launcher `34369773dfe869ceb4326f650fe927963d402a0b`; shell escaping correction `572a39093ec1520b40d8cf932ffa412dfdbe8535`; final launcher correction `71c8261fb4be5f4962796cba091d50040d44280b`.

**Validation status: PENDING on developer macOS.** No config, key, manifest, artifact, replay checkpoint, installation, activation or inference was created by this source change. T6 remains OPEN. The developer must supply a real Development public trust config and keep its matching private signing key outside the repository/app bundle, then explicitly provision the sequence-zero replay checkpoint using the existing harness. See the Native Inference Runtime Checklist.

## 2026-11-25 — native macOS arm64/Metal llama.cpp archive created; audit pending

Developer-reported native build and install succeeded: AppleClang 21.0.0.21000401, arm64/Metal, **331/331** Ninja steps, all enabled Tools installed. Builder created `/private/tmp/myagent-llama-v1.0.0-darwin-arm64-metal/runtime-all-tools-v2.tar.gz` (77 entries, 22,490,805 bytes; unpacked 66,528,009 bytes), entrypoint `bin/llama-cli`, reported SHA-256 `fccead52c56ee345ef37e345bcfb9ba63b77bc98ca231a53e8a3568ebc81e958`. This is build/archive evidence only. Independent audit, separate SHA-256 capture, extraction and CLI smoke remain pending; no source-to-binary linkage, upstream provenance, runtime trust or release approval is claimed. T6 remains operationally OPEN.

---

## 2026-11-25 — llama.cpp builder focused tests PASS; native build pending

The developer reports `python -m unittest tests.test_build_llama_cpp_runtime` completed successfully on macOS: **5 tests passed**. This validates the focused unit tests, not the native CMake build or archive. The next step is a fresh macOS arm64/Metal build using new build/output paths, followed by independent archive audit, SHA-256 capture and CLI smoke checks. T6 remains operationally OPEN; acquisition remains fail-closed.

---

## 2026-11-25 — macOS temporary-path assertion portability fix (LOCAL REVALIDATION PENDING)

The developer's focused test run after the all-tools build correction reported 4 passed and 1 failed. The sole failure compared a temporary directory path as a raw string: macOS reports its canonical location under `/private/var`, while the temporary-directory API initially returned `/var`. The test now compares resolved `Path` values. Test commit: `416e1f46ef579a44c564fc0c1858bac41b3dd459`.

The latest test has not yet been rerun. No native build/archive/audit PASS is claimed; T6 remains operationally OPEN and acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp enabled-tools install dependency correction (LOCAL VALIDATION PENDING)

The developer's second macOS arm64/Metal build passed the 5 focused builder tests and all 277 Ninja steps, but install failed because the full enabled Tools tree also installs helper libraries such as `libllama-batched-bench-impl.dylib`. Building only `llama-cli` and `llama-server` was insufficient. The builder now builds all default targets in the configured tree (Tests/Examples off, Tools/Server on) before CMake install; the test asserts the build is unrestricted and the report declares its scope. Runbook and Validation Log are updated.

Commits: builder `44428518e5c04c73d265f2316e9e77c0e216ecec`; test `3f2d22a6709f0718d6255ccf95cef33f826b7d6e`; runbook `9caf7dd13350d07e1c3c1940b18b313c0c9dc2b8`; validation `13ecfbb4b1d8e291ca3e55041929bb4b633b978a`.

**Status:** latest local unit test and native build are pending. No archive, digest, audit or CLI smoke PASS is claimed. T6 remains operationally OPEN; acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp native build install correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The native macOS arm64/Metal evaluation build compiled and linked all 277 Ninja steps on the previous builder revision, but CMake install failed because examples were enabled while only `llama-cli` and `llama-server` had been built. The builder now sets `LLAMA_BUILD_EXAMPLES=OFF` and `LLAMA_BUILD_TOOLS=ON`; a regression test asserts both configure flags and report values. The Runtime Release Runbook directs the operator to use a fresh build directory and output path after the failed partial build.

Commits: builder `62e528d8bc8c5ae5ac4163c678ebfcbd334345f6`, test `fa897cc4e31f70aacaf373090620868ab5e90748`, runbook `9bf17e066926e4a7c4b8d0bab7b530cc100952ba`. Validation-log evidence is in `docs/history/VALIDATION_LOG.md`.

**Status:** focused Backend test and fresh native macOS rebuild/audit are pending. No archive, SHA-256, audit or CLI smoke PASS is claimed. T6 operational acceptance remains OPEN; acquisition remains fail-closed.

---

## 2026-11-24 — T5 Desktop native-only discovery regression correction (LOCAL REVALIDATION PENDING)

The developer's focused Desktop run passed all 115 Native Inference service tests. The Discovery widget suite had two failures because tests still expected the obsolete “Install unavailable” literal, while the cards now render source-specific discovery-only explanations. The targeted analyzer output showed 82 info-level findings and no warning/error diagnostics; its exit code was not captured. The UI no longer emits stale Homebrew/package-manager wording for discovery records and explicitly states that catalog metadata does not authorize installation. Widget tests now assert the rendered discovery-only reasons and the absence of an Extension install action. Commits: UI `b05619909d0a3db58d67b91f8287868bf6f23296`; tests `9be3dbd3893f0862a81e8d59a320ae4ce5d99924`. Re-run both focused Flutter tests, targeted analyzer and root `git diff --check` on latest `main` before recording PASS.

---

### Runtime catalog validation correction (2026-11-24)

Developer ran the focused Backend suite: 19 tests passed; `compileall` passed. Ruff reported one TRY004 issue at `backend/agent/inference/runtime_discovery.py:43`; it was corrected to `TypeError` in commit `ddb8bd2087abab8ef81092ec7fc8c55ad6e9878a`. Post-fix local Ruff and regression validation remain pending.

## 2026-11-24 — Native-only Runtime catalog integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

MYAGENT Runtime Discovery now loads its nine exact official upstream Runtime project identities from the versioned `backend/agent/inference/runtime_discovery_catalog.json` rather than a Python hardcoded tuple. The existing authenticated, model-scoped Desktop discovery API remains the integration boundary; bounded public GitHub search continues to return unverified community sources separately. Homebrew formula discovery and the Runtime Discovery Homebrew installation endpoint were removed. The catalog policy is native host packages only: no Docker/container engine or external package manager is invoked. Exact GitHub Release metadata remains read-only and is not installation authorization. ADR-118 and the Runtime Discovery contract record the decision. Local Backend/Desktop validation is pending; no download or real install is claimed. Source snapshot: `e40fe356c61f3f48ab6982773663d7700b7d4ac7`. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, `docs/architecture/ADR-118-native-runtime-catalog.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T5 Real installable Candidate binding (BACKEND VALIDATION PASS; OVERALL T5 OPEN)

T5 source now connects the exact Downloaded Models source selector to the current signed UMRP v2 candidate review path and rechecks that selector plus exact signed Manifest/candidate identity at approval time (ADR-117). The Backend reuses the T3 inventory resolver, approved-root inspector, signed compatibility profiles and measured host target; it creates a review session only when the exact signed Manifest sequence/digest plus runtime/version/target/candidate-fingerprint tuple matches a current signed catalog review and both installability and registered inference-adapter gates are true. Desktop forwards and verifies source kind/model/revision/artifact/task and binds approval to that complete selector. The existing one-time consent, fresh signed-manifest/replay/candidate revalidation and UMRP installer remain authoritative.

Ollama daemon-owned payloads remain outside managed UMRP installation. Homebrew remains system-managed. Extension discovery remains non-installable until real publisher-signed descriptor envelopes and release-owned descriptor trust are available; no trust material or signatures are fabricated. Installation remains inactive and does not imply activation or readiness.

**Desktop source recovery:** commit `ecff22273300576949a79b8ad6e0e88b2bcaeb25` restored the Native Inference service from the clean T4 baseline and reapplied T5 source-scoped candidate review. Structural source inspection is clean (one service class, no duplicate static method declarations); developer-local focused Flutter tests passed 125/125; targeted analyzer showed 83 info-level lints with no error/warning diagnostics in the supplied output; root `git diff --check` passed. Formatting was intentionally omitted. Analyzer exit code was not captured. The latest T5 code/test correction is `5a38ebf6e2d4c702cc18c5a6c4bbb3d41ba9f283` (earlier implementation commit `aad23fc4f4466d924ad672e0fa90ede2c33c7708`), and ADR-117 is `5620a3726fad8bacada3547ad364c745caf9082d`. Developer-local Backend focused validation on source HEAD `28982dbde` is now PASS: Ruff clean, 127 focused unit tests passed, and targeted compileall completed without diagnostics. Overall T5 remains OPEN / NOT ACCEPTED pending Desktop Flutter tests/analyzer, root `git diff --check`, and genuine signed Release candidate evidence; current acquisition/trust inputs remain fail-closed. No real installation, activation or readiness is claimed. See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T4 Unified Discovery (FOCUSED DESKTOP VALIDATION PASS)

T4 Unified Discovery source is committed on `main`, including the follow-up UI wording correction at `44a77db7b6783ed914f5f6caced080b5f3c38064`. Developer-reported local validation passed: Discovery widget tests **10/10**, Native Inference service tests **112/112**, targeted analyzer **78 info / 0 warnings / 0 errors**, and repository-root `git diff --check` with no diagnostics. Formatter-only local changes were reverted; no formatter change remains in the Desktop source.

**Status:** T4 is accepted within the focused Desktop Unified Discovery scope. Legacy and Runtime Extension records remain represented in the shared discovery flow; provenance, trust and host compatibility remain distinct, and Extension discovery does not authorize installation. This is not full application/E2E or managed Runtime install/activation/readiness/inference acceptance. The next Local AI Setup task is T5 — Real installable Candidate binding. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

---

## 2026-11-24 — T4 Discovery UI follow-up (SOURCE COMMITTED; REVALIDATION PENDING)

Developer-local validation exposed two Discovery widget assertion mismatches: legacy-only results expected the upstream-specific heading, and the Extension card expected canonical UMRMP wording. The UI now selects “Upstream Runtime results” for legacy-only records and “Unified Runtime results” when Extension records are present; the Extension explanation uses “signed UMRMP candidate binding”. Follow-up commit: `44a77db7b6783ed914f5f6caced080b5f3c38064`.

The preceding local run reported Native Inference service tests **112/112 passed**, Discovery widget tests **2 failures**, and targeted analyzer **78 info / 0 warnings / 0 errors**. These results predate the follow-up source commit. Re-run formatter, both focused tests, targeted analyzer and root `git diff --check`; T4 remains OPEN until the new source is validated. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T4 Unified Discovery Desktop rendering repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop unified Runtime result-card block contained 22 literal escaped-newline sequences inside Dart expressions, causing the reported parser cascade and secondary type diagnostics. The block is repaired and formatted in `desktop/lib/screens/discovery_runtime_section.dart`. The shared list retains Legacy and Runtime Extension provenance; Extension trust/compatibility remain distinct and Extension discovery records remain non-installable. Existing service/widget regressions cover merge behavior, Legacy fallback when Extension discovery is unavailable, and Extension provenance/non-installability.

Commits: `9d1fc062b21cae4f09c88d6d268ad63d79a8d637`, `c86d2dd26bad9c9303ab7efc6f15290af372d206`. Developer-local Dart format, focused Flutter tests, analyzer and diff-check are pending; no T4 PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

---


---

## 2026-11-24 — T3 Compatibility-backed Runtime Recommendation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

T3 source changes are committed on `main`: model compatibility requests now preserve exact Hugging Face/Ollama/local-file source identity and resolve it against Unified Model Inventory; managed artifacts are inspected through the approved-root bounded inspector; runtime profiles come only from the current verified signed Manifest v2 catalog and are matched against the measured host target. The API exposes `compatible`, `incompatible`, `unknown`, and `requirements_incomplete`. Ollama daemon-owned models remain `unknown` for UMRP managed-runtime recommendation. Adapter availability, installability, installation, activation and readiness remain separate. Desktop sends source identity and displays the recommendation outcome while keeping install review gated on an exact installable signed candidate.

**T3 implementation source snapshot:** `main` at `ae455d57797b9e9f052ff8de774a7ef3ff74f310` before the documentation-only sync; this is not a validation PASS. The focused developer-local validation suite is recorded as pending in `docs/history/VALIDATION_LOG.md`.

**Status:** implementation committed; developer-local Backend Ruff/unit/compileall and Desktop format/Flutter tests/analyzer/diff-check remain pending. No T3 validation PASS is claimed. See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, and `docs/history/VALIDATION_LOG.md`. T4 remains next after T3 local validation passes.

---

## 2026-11-24 — T2 source-aware model handoff validation PASS

Developer-local validation on `cb3f35e0384deabe881092f539fd168e27b3eb2d`: Desktop formatting passed; `native_inference_service_test.dart` passed **109/109**; targeted analyzer reported **83 info-level findings and zero errors/warnings**; Backend Ruff passed; focused Runtime Discovery + Model Inventory tests passed **30/30**; targeted compileall and both `git diff --check` invocations completed without diagnostics.

**Status:** T2 — Downloaded Models → Runtime Discovery source-aware handoff is accepted for the scoped Hugging Face/Ollama/Local File entry flow. T3 — Compatibility-backed Runtime Recommendation is the next task. This does not establish compatibility, installability, trust, installation, activation, readiness or end-to-end inference. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`.

---

## 2026-11-24 — T2 Desktop validation findings and targeted fixes (VALIDATION STILL OPEN)

Developer-reported local evidence on the pre-follow-up Desktop revision:
- Focused `flutter test test/native_inference_service_test.dart`: **109/109 PASS**.
- Formatter dry-run reported two files needing formatting: `native_inference_service.dart` and `native_inference_service_test.dart`; `--output=none` did not rewrite them.
- Targeted analyzer found two errors: undefined `_searchController` in `native_inference_screen.dart` and obsolete `FilePicker.platform` in `runtime_extension_consent_section.dart`. Other findings were info-level lints.
- `git diff --check 0ce3db915148d4c7ba2896e7e21cb17910ea4b37..HEAD` returned without diagnostics.

Corrections committed on `main`: `0acf2679c193b1bd8a99e1039bd39d928d4e16ee` removes the reference to the child-owned search controller and refreshes discovery with an empty query; `e3705aaa15834a65bdcdf71e841da37b223d88d6` migrates the Extension picker to the v12 single-file API. The 109 tests ran before these changes and must be rerun. Backend T2 validation is also pending. T2 remains OPEN; T3 is blocked.

---

## 2026-11-24 — Repair Desktop Native Inference service for Local AI Setup T2 (SOURCE COMMITTED; DESKTOP VALIDATION PENDING)

The healthy historical service baseline is commit `67fd1792452106a8abf9e1ab9c0177cb677a24f3` (3,691 lines with unique method declarations). The later Runtime Extension consent insertion corrupted the service with a truncated regular expression and duplicated method blocks. The pre-repair `main` version had 6,649 lines and duplicate declarations.

Restored the service from that baseline and reapplied the source-aware Runtime Discovery client contract: required `source_kind`, optional exact `revision` (up to 71 characters for Ollama SHA-256), `artifact_id` and canonical `task`, with response identity validation. Reconstructed the Runtime Extension consent methods required by the current Desktop screen and regression suite.

Commits:
- `d69438cb4a16edd9b8ab4dc14bc7f1254b008646` — service restoration and source-aware T2 client.
- `5fdea0e7dad1a533ea7358a4c9b7402126ca6eab`; formatting follow-up: `bce28a91013a25ef9735a73c720e33048abce0bd` — two source-aware Desktop regression tests.

Repository inspection found one declaration per service method and no unresolved `NativeInferenceService` references in the affected screens and focused test file. Seven source-aware Runtime Discovery cases and six Runtime Extension consent cases are present. No Flutter command has been executed by the assistant.

**Status:** T2 remains OPEN pending developer-local Desktop test, analyzer, formatter and diff validation. T3 remains blocked until T2 passes.

---

## 2026-11-24 — PRIORITY BATCH REGISTERED: Local AI Setup — Model-to-Runtime Integration Audit & Completion

**Priority:** Current Local AI Setup integration priority. Track: [GitHub issue #339](https://github.com/MiladShzDev/workflow/issues/339).

**Execution order (do not reorder without an evidence-based dependency reason):**
1. **T1 — Unified Model Inventory Contract:** audit and define one source-aware inventory contract for Hugging Face and Ollama; include stable model/source identity, revision, format, architecture, task, artifact references and inspection/validation state. Include models present only in the Ollama daemon. Unknown metadata remains unknown.
2. **T2 — Install engine entry flow:** preserve model ID, source kind and task from Downloaded Models into Runtime Discovery for both providers; handle stale model references, unavailable Ollama daemon and incomplete metadata.
3. **T3 — Compatibility-backed Runtime Recommendation:** derive recommendations from inspected model requirements and measured host capabilities; expose compatible, incompatible, unknown and requirements-incomplete outcomes.
4. **T4 — Unified Discovery:** converge Legacy Runtime Discovery and Runtime Extension Discovery into one Desktop-consumable flow without erasing provenance, trust or installability distinctions.
5. **T5 — Real installable Candidate binding:** map discovery results only to exact, trust-verified candidates with immutable artifacts, target and dependency closure; use signed Manifest v2, explicit consent and UMRP for installation.
6. **T6 — Managed Runtime → Native Adapter → Inference:** connect install, Registry publication, activation, health/readiness and the matching native inference adapter; keep Installed, Active and Ready distinct.
7. **T7 — End-to-End acceptance:** validate Hugging Face and Ollama from model acquisition/discovery through real inference, including preinstalled Runtime, incompatible Runtime, untrusted candidate and install/activation/readiness failure cases.

**Acceptance:** both model sources must reach actual inference through the managed lifecycle; search visibility or Homebrew system installation alone is not acceptance. Discovery, trust, compatibility, installability, installation, activation and readiness remain separate states. No fabricated signing keys, signatures, manifests or artifact digests.

**Execution discipline:** repository/context and contract audit precedes implementation; each task receives focused regression tests; final acceptance requires local validation evidence. After validated milestones, sync domain docs, validation log, changelog, project context and this root index. Do not expand Connector/Adapter catalog work unless the integration audit proves it necessary.

**Current status:** T1–T4 are accepted within their documented focused scopes based on developer-reported local validation. T5 — Real installable Candidate binding is source-implemented on `main`; its focused Backend validation slice is PASS (Ruff, 127 unit tests, targeted compileall) on source HEAD `28982dbde`. Overall T5 remains OPEN: Desktop Flutter tests/analyzer and root `git diff --check` are pending, and genuine signed Release candidate evidence is not currently available because checked-in acquisition/release trust inputs remain fail-closed. Extension discovery has no publisher signature envelope, and Ollama daemon payloads remain outside managed UMRP. Do not proceed to T6 acceptance until the remaining T5 gates are satisfied.

---

## 2026-11-24 — Host Collector / Runtime Extension Discovery integration (LOCAL VALIDATION PENDING)

Source now composes the existing SystemProfiler with HostCapabilityInventory mapping and the Descriptor requirement/dependency resolver through authenticated `GET /api/v1/runtime-extensions/discovery`. The app owns an explicit source connector registry and pre-startup registration hook. Results remain unverified and non-installable; no source connectors are registered by default. Focused Backend Ruff/tests/compileall are pending. Official source connectors, descriptor publisher signature trust, Manifest v2 installation mapping, real Release trust inputs and full Desktop/inference E2E remain open.

---

## 2026-11-24 — Runtime Extension resolution Batch 2 focused validation PASS

Developer-reported local validation on the corrected main revision: targeted Ruff passed; `tests.test_runtime_extension_resolution` passed **13/13**; targeted `compileall -q` completed without diagnostics. The import-order correction is verified. This closes only the focused pure-mapper lint/unit/compile gate. Live host collector and API/composition wiring, production connectors, trusted descriptor admission, Manifest v2 mapping, managed lifecycle, inference and Desktop integration remain open.


## 2026-11-24 — Runtime Extension host-inventory mapping foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a pure mapping boundary from measured `SystemProfile` values into `HostCapabilityInventory`. It normalizes OS/architecture aliases and reports measured RAM, storage and GPU memory in bytes/GiB while requiring explicit ABI and accelerator/backend inputs. It deliberately does not infer hardware capabilities or claim to be a live host collector. Regression tests cover measured-value mapping and unsupported architecture rejection.

Source commits: `f1a29a75d3325d0fff950906f9fa919947424039`, `a073f457ada1b8a0ba137f9f4c6cc5ec1714e877`, `7988caa4f60607482f193aac197bf3ebb57d5766`.

Local Ruff, focused unittest and compileall are pending. Exact commands are in `docs/history/VALIDATION_LOG.md`. The live host collector/API wiring, trusted descriptor catalog, executable install-plan mapping and signed Manifest v2 integration remain open.

---

## 2026-11-24 — Runtime Extension release/API focused Backend validation PASS

Developer-local validation on source commit `fe39ca8a4e07ff4be13a699eb82b47a45e46d932` is now confirmed: targeted Ruff reports `All checks passed!`; the focused Runtime Extension release/API/runtime/host/Wasmtime suite passes **57/57**; targeted `compileall` completes without diagnostics. This closes the previously pending focused Backend validation gate for the import/lint correction only. Full Backend/Desktop validation and real signed Extension install/activation/inference acceptance remain separate gates. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension release/API lint correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

The two reported Backend lint findings have been corrected without changing runtime behavior: `Mapping` is imported from `collections.abc`, and the Runtime Extension API test imports are Ruff/isort-formatted. Developer-provided validation on the pre-correction source reported 57/57 focused tests passing and targeted compileall completing without diagnostics, while Ruff reported UP035 and I001. Those test/compile results do not validate the corrected HEAD. Developer-local Ruff, focused unittest and compileall revalidation is pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension durable authorization and dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Batch 3 source now includes:
- Durable Extension consent decisions, permanent Extension revocation tombstones and exact-package capability revocation tombstones in Application State Root.
- Capability grants bound to exact Extension ID, version, publisher, signing-key ID and module SHA-256.
- Persistent Extension-to-Runtime bindings referencing exact installed Runtime ID/version/target and protocol ID.
- Protocol dispatch through the existing Managed Runtime Registry and the app-owned inference adapter registry; the exact Runtime must be active and the signed Extension manifest/module are re-verified before sandbox invocation.
- Bounded state schema, duplicate-key/unknown-field rejection, cross-process lock, private atomic writes and fsync.

This is a source-only milestone (source commits 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24 and 05fc6cadf5f876a7b6a6a9481ac33927a65acac7). Developer-local Ruff/tests/compileall are pending. The dispatcher still requires explicit application composition; no HTTP consent endpoint, automatic FastAPI startup wiring, descriptor-to-Manifest-v2 mapping or full Batch 3 acceptance is claimed. See ADR-111, the Runtime Extension Host contract and the Universal Runtime Extension roadmap.



## 2026-11-24 — Approved next official Runtime targets

The next four Runtime implementation targets are Ollama (`ollama/ollama`), whisper.cpp (`ggml-org/whisper.cpp`), OpenVINO (`openvinotoolkit/openvino`) and MLX-LM (`ml-explore/mlx-lm`). Exact upstream identities were already present in the read-only Runtime Discovery allowlist; this approval defines implementation priority, not install authorization.

The source-specific adapters must converge on the existing signed UMRMP Manifest v2, consent, dependency closure, inactive Registry, activation, signed probe, rollback and recovery path. Each Runtime needs a real inference adapter with explicit model formats/tasks. MLX-LM requires an isolated pinned Python environment and Apple-Silicon/macOS target policy; whisper.cpp needs ASR-specific readiness; OpenVINO requires a concrete model/device plugin path; Ollama requires its complete service/native payload lifecycle. Homebrew system installs do not count as managed UMRMP installs.

Detailed gates: `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`. No signed manifests, release trust roots, replay checkpoints, package artifacts or signed probes are fabricated. Production managed installation remains blocked until real release-owned trust inputs are provisioned.
## 2026-11-24 — First official Runtime source installer (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Universal Runtime Discovery flow now includes a first source-specific installation path for macOS Homebrew core:
- Exact app-owned runtime IDs: `homebrew:llama.cpp`, `homebrew:ollama`, `homebrew:whisper-cpp`, `homebrew:openvino`.
- Backend revalidates formula name, tap, stable version and enabled/deprecated state through the official Homebrew Formula API.
- Desktop presents an explicit installation confirmation and calls the authenticated local Backend endpoint. The Backend invokes the bounded Homebrew executable with a fixed argument vector; no client-supplied URL, formula, filesystem path or command is accepted.
- Homebrew handles its own package integrity and dependency installation.

This is a **system-managed installation**, not a UMRMP-managed Runtime. The result is deliberately not registered in the managed Runtime Registry and is not marked active, model-compatible or inference-ready. Homebrew must already be installed. Windows/Linux, direct GitHub Release adapters, managed Runtime registration/activation, and additional Runtime sources remain open.

Source commits: `8df3f98968b829a167783bb5eace4a3e0ccd5559`, `f7795b42783975d8e41ef5a8fb9af0f2fa5713a8`, `0163ec4a50dd4891117e0a18b5cdfa704b7d3e71`, `99668aecbd0c670a33cea6a424b9a2c89362dd38`, `8ddead648b353c6a4e648648f151405e07986601`.

**Validation:** developer-local Backend tests, Ruff, compileall, Flutter tests and targeted analyzer are pending. No local PASS or real installation/activation/inference acceptance is claimed.

## 2026-11-24 — Existing UMRMP install path: Debug configuration handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Repository audit confirmed that the existing model-scoped review, explicit consent, durable install operation, Runtime Manifest v2 downloader/installer, inactive Registry publication, activation, signed probes and rollback are already connected. The missing Debug integration was the trust-config handoff: macOS Runner previously read only the bundled resource, which is intentionally `{}`.

Source changes reuse that same path:
- macOS Debug may read an explicit external `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH`; the bounded reader rejects symlinks, non-regular/oversized files, app-bundle-contained files and trust domains without the `myagent-debug-` prefix.
- Release behavior remains bundle-resource-only and never inherits a caller-supplied trust config.
- Backend Debug mode independently enforces the Development Trust Domain. The approved install path now reuses the same canonical acquisition-context initializer as review/activation.
- Native Inference status reports whether the validated config and pre-existing replay checkpoint are available, without fetching a manifest or mutating state.

Setup and local commands are recorded in `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`. This change does not supply a signing key, signed manifest, artifact hosting, dependency closure or signed probe policy. It does not claim that an actual Runtime can yet be installed until those real Development release inputs are available.

**Validation:** pending developer-local Runner XCTest, Backend focused tests/Ruff/compileall and Desktop focused tests/analyzer. No runtime installation, activation, readiness or inference PASS is claimed.

## 2026-11-23 — Universal Runtime Discovery Desktop focused validation PASS

Developer-reported local validation on commit `88b83f02b3615fb0e0b69ffe679a5e985430b0e6`:
- Command: `flutter test test/native_inference_service_test.dart test/discovery_runtime_section_test.dart` — **108 tests passed; no failures**.
- Command: `flutter analyze lib/screens/native_inference_screen.dart lib/services/native_inference_service.dart lib/screens/discovery_runtime_section.dart` — **62 info-level diagnostics; no warning or error diagnostics**.
- The preceding 106-pass/2-fail run was corrected by making the widget test scroll the install button into view and by asserting the two intentional Ollama project/vendor labels.
- Dart formatting is not a gate for this batch.

Status: **Focused Desktop Runtime Discovery validation PASS** for the commands and files above. This is not full-app validation and does not establish signed Runtime installation, activation, model readiness, or end-to-end inference acceptance; those gates remain OPEN.



### Universal Runtime Discovery Ruff whitespace correction (2026-11-24)

Developer-provided Ruff `--select I --diff` output identified the remaining I001 cause precisely: one excess blank line after the third-party `httpx` import. The source now removes only that blank line. Focused tests previously passed 10/10; Ruff recheck after this correction is pending.


### Universal Runtime Discovery Ruff import-order follow-up (2026-11-24)

Developer-reported focused Backend tests passed 10/10. Ruff continued to report two I001 import-order findings after the first attempted fix; the exact ordering has now been corrected (standard-library `import` statements before `from` statements). Final Ruff recheck is pending.


### Universal Runtime Discovery lint correction (2026-11-24)

Developer reported focused Backend tests passed 10/10 and compileall completed without diagnostics. Ruff initially failed with two I001 findings and one SIM117 finding. The three exact findings have been corrected in source; re-run focused tests and Ruff after pulling the correction. Final lint PASS is pending. No Desktop validation or Runtime installation acceptance is claimed.
## 2026-11-23 — Universal Runtime Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

A new authenticated, read-only Runtime Discovery path is connected to Downloaded Models. The Backend revalidates the handed-off model ID against the managed model inventory and returns bounded model context (format, inspected architecture when available, trusted task metadata when available, source kind and size). Runtime discovery is not blocked when the model task is unknown; compatibility assessment remains unavailable until task metadata is reliable.

Current upstream sources:
- GitHub public repository search, with exact upstream repository allowlisting for recognized projects. Public community repositories remain visible but are explicitly marked unverified.
- Homebrew Formula API for the currently allowlisted inference formulae: llama.cpp, Ollama, whisper.cpp and OpenVINO, including stable formula version and package metadata.
- Hugging Face Hub and Ollama Library remain model-catalog sources, not general Runtime binary catalogs. They are not misrepresented as Runtime registries.

Security boundary: all upstream discovery records are non-installable. Discovery does not download or execute binaries and does not create a trusted Runtime candidate. Installation still requires an app-owned installer adapter, exact signed immutable package/dependency closure, signed probe policy, trust/replay validation and explicit consent. GitHub public search rate limits and partial source availability are surfaced as source status.

Source commits: 3cf5c62e9ec1cfea5fca7b22b826b11067452857, df66d014e801f8d1a5b0e43d4baec2540d07aa52, b2354141192d13a7308fb981c4d52b1531077636, 8e9af615873784c3e0e4098af648a2bc1d49eaf2, b050b114c3558d48e69568bedaa4e560781cd7c5, 752fef8f7e96070151948e771cf05d5f1f9d0c89, a6506bdb78eb96175f6f38b12fcfaca0c3971959, 100deb60ca36ebc4507859db9ff06962b869fd1b, b35c3ef74f562d6f7faaddd9f5e013499ac0648d, 2fbf81570b92510a57024190166d2b714fb0fd95, 0937dc1919f309e5ea5e5a73fc21f0dfd58ecc4b, 32dcbb4f05452239d3e8ae251337b53db17449b0, 6f07386889ab34a5048758906ec70f8435885649, 93c3264fcac70a637d9a150d4b6c72aa81a510a6, a0a9124d117d849e5efb5f09aa7cc1f3540866db, d49e5d72f4412e95a1f0d8058026182cc2ba47e7, a5700b15d1b3fb9a69c456ec8dfbd4b4ff6ab75f, 65e09e797a648c84ce5620f4266e990b0aac1a7c, da27508ca308ffd7f40b02c53de33a53410938a6, 87a596277e6d8dfe6176fb2f5f4aa2bbbc78e473, 3773651c746ff8e9dd041c921328221d7491c9d9, 3c7daf69c4dea1a415572c0459c052dc786d9a3f, b15fff4d1941f0ce2169ee24e4869eb487793252. a3d6f9794cc5919f19a3a432897d4581a158acbb.

**Validation:** local Backend and Desktop validation pending. This batch does not implement generic installation adapters for every discovered Runtime and does not close UMRMP managed install/activation/inference acceptance. See docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md.

---

## 2026-11-23 — Independent Runtime Storage focused validation correction

Developer-reported first focused run on the preceding source HEAD:
- Backend focused unittest command: **FAIL** — 52 tests, 25 errors and 3 failures.
- Main common cause for 25 installer errors: Runtime Manifest v2 installer compared the lexical parent path with its resolved parent, rejecting macOS temporary paths exposed through the `/var` alias.
- Other failures: packaged executable precedence over explicit executable was not preserved; the new legacy-pointer fallback regression fixture wrote literal backslash-n characters instead of line terminators; the application-state symlink error was normalized to the wrong public error code.
- Ruff on the listed eight Backend files: **FAIL**, 6 findings (UP037, BLE001, two I001, two SIM rules).

Corrective source commit: `58e6597a711f5ab947b53ce4a4a56425aa581c59`.
Changes: canonicalize existing root ancestors while retaining final-component symlink/type checks; restore bundled executable precedence with managed Runtime fallback; catch only the typed storage configuration error; preserve the specific application-state symlink error; correct the fallback fixture; and resolve all six reported Ruff findings.

**Revalidation is pending.** The original failing command and Ruff command must be rerun on the new HEAD. No PASS is claimed. macOS sandbox access to an external Runtime volume and actual signed Runtime installation remain separate acceptance gates.

## 2026-11-23 — Runtime root bootstrap and validation fixture follow-up

Follow-up source commits:
- `99299ae91dfd64c7f6cacad6ed2398769038d696` — packaged Runtime bootstrap retains the independently configured managed Runtime root as fallback while preserving bundled-executable precedence; Runtime-root environment overrides now fail closed instead of silently ignoring UI configuration.
- `51c7f3b1f83a9f3e4d32d7648f9dbf31de68bb3d` — isolates storage API test configuration from the developer's real per-user storage settings and covers the Runtime-root environment override.

These are source/test changes only. Developer-local Backend and Desktop validation remain pending. Packaged macOS access to an external Runtime volume still requires a real sandbox acceptance check; no permission grant is inferred from path configuration.

## 2026-11-23 — Independent Model and Runtime Storage roots (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed inference now resolves Application State, Model Storage and Runtime Storage as separate roots. Optional `model_root` and `runtime_root` values are persisted in the existing per-user storage configuration; absent values retain the previous `app_state_root/models` and `app_state_root/runtimes` defaults. Registry, replay, consent and transaction metadata remain under Application State Root. Runtime installation/recovery accepts a Runtime root independent of that state root.

Desktop now exposes Model Storage on its existing destination and Runtime Storage under System & Inference Engines. Path updates change configuration only; no existing data is moved or deleted. Debug and Release use the same configured Runtime root rather than a fixed packaged-launcher override.

Source commits: `a93ffe01d60da382c6e4bde6a5fabe9843f71ffc`, `31e5698c91d62a316606c8fe60edaf1b5a3ad109`, `7b4c8f5c9900f4c306f6766a716ed21791c000b9`.

**Validation:** pending developer-local Backend and Desktop commands recorded in `docs/history/VALIDATION_LOG.md`. macOS sandboxed external-volume access and real signed Runtime installation remain unverified; UMRMP Batch 13 remains OPEN.

## 2026-11-23 — Normalize imported package and loose-folder inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The separate `GET /models/local-packages` inventory now uses schema version 2. Verified imported package entries and discovered loose model folders expose stable discovery and inspection state without claiming format compatibility or inference readiness. Loose-folder traversal now enforces a maximum depth of 32, a 20,000-file bound and a 2 TiB aggregate-size bound; symlink directories are excluded and existing package marker/file digest-size/path checks remain in force. The API remains read-only and does not mutate user model files.

Regression coverage was added for a digest-verified imported package and an unverified loose folder. This source change is part of Batch 09; local Backend validation remains pending.
## 2026-11-23 — UMRMP Batches 09–13 source implementation update

UI Preview approval was explicitly provided by the developer. The source implementation slices for Batches 09–12 and the Batch 13 acceptance matrix are now committed on `main`. Developer-local validation has **not** yet been run against this revision.

Implemented source changes:
- Batch 09: the managed model inventory now uses a versioned schema envelope and normalizes identity, discovery and inspection status. Top-level Safetensors artifacts receive bounded header/config architecture inspection. ONNX artifacts are visible with an explicit `FORMAT_INSPECTOR_NOT_REGISTERED` outcome; verified package manifests preserve ONNX as unsupported rather than selecting it as a runnable primary artifact. Arbitrary files and symlinks are not promoted to model entries.
- Batch 10: signed-catalog candidates that satisfy model/host capability matching remain visible even when signed review metadata, dependency closure or probe policy is missing. Installability is a separate per-candidate fact with reason codes.
- Batch 11: the app-owned adapter registry exposes typed descriptors for the actual dispatch capabilities. The only registered managed inference vertical remains `llama.cpp-cli` / GGUF / `text_generation`; no new runtime adapter or artifact was fabricated.
- Batch 12: Desktop consumes the generic model inventory API contract, renders compatible-but-not-installable candidates, and gates Install per candidate on its own installability and adapter facts. Installed, Active and Ready are populated from exact lifecycle identity evidence rather than inferred from compatibility.
- Batch 13: a source-level acceptance matrix and real-host validation runbook were added. Existing opt-in real-model and lifecycle suites remain the evidence path for actual execution and managed installation.

Source commits:
- `8f46904387eb560b755cc816cee0511a3554059e` — generic Safetensors/ONNX inventory discovery.
- `bd65a053069a47ada90bcbf953fb84c84d8bc628` — retain compatible non-installable candidates.
- `6029363df7a19e2e333e336dd017dddd3f5ae763` — candidate-specific installability and Desktop status rendering.
- `8c6cc8a3b2e734d3e9e4df6fd8df2ac9a3d6a659` — typed adapter capability descriptors.
- `2dbf88dcdad254c49911710262539a4ed82d0f20` — generic Desktop inventory service and candidate workflow.
- `6051db67ff7cffdb5e8ec0f009eebfa318d9cc55`, `69f0514c911fb4a935e0a6da92df8cd073b53ec6`, `a19d7c7a5d5447a9dccde8dd65d2b1c2eaf15645` — inventory and compatibility regression tests.
- `04ea8bf80e300c39b464aa5baef95061b9366585`, `194c3582c3269337e0d488c4d4b2ad69aee01f70` — normalized inspection states and precise package blockers.
- `35cc2848c7106b302876454f04e80a9662e78248`, `779cba01fd9eba0706814cf9b8cbb56946598ce3` — acceptance matrix and exact managed lifecycle-state reporting.

Operational limitations remain explicit:
- `desktop/macos/Runner/runtime-acquisition-config.json` is `{}`.
- The official llama.cpp source catalog is discovery-only and does not authorize installation.
- No signed immutable, host-targeted install candidate with verified dependency closure and probe policy is currently configured.
- Safetensors has metadata inspection but no managed inference adapter; ONNX has no registered graph inspector or adapter.
- The existing real-model smoke test exercises download and generation with a separately configured llama.cpp executable; it does not prove the managed signed install → activation → model-specific readiness chain.

**Validation:** pending developer-local execution. No tests, formatter, analyzer, real install, activation or model inference result is claimed for this implementation revision. Batch 13 remains open until the managed-runtime acceptance path is exercised with a real signed package on the target host.
 
---

## 2026-11-23 — Remove redundant Runtime model selector; use Downloaded Models handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The redundant **Select a model** card, downloaded-model dropdown and manually editable task field have been removed from **System & Inference Engines**. Model context now enters this page only through the model-specific **Install inference engine** action in **Downloaded Models**; that handoff preserves the model ID and trusted task metadata and immediately checks compatibility when the task is known. Discovery Runtime no longer offers a second model-selection workflow. If the page is opened without a model context, it shows a concise empty state and an **Open Downloaded Models** action. If task metadata is missing, discovery remains unavailable with an explicit reason; the UI does not ask the user to invent or manually type a task.

The page flow is now ordered: **Discovery Runtime → Review & approve installation** (only after exact candidates are returned) → installed-runtime activation/status and **Bundled Inference Engines**. Installation progress remains operation-backed. No Backend API, trust, consent, install, activation, rollback or inference semantics changed.

Source commits:
- `2898fe7d4862d981493f83692f6374d6d133f1c6` — remove model/task selector and retain Downloaded Models handoff.
- `89a512a4a11d07d79ddcb5bb63de9733961e1ceb` — add Discovery Runtime empty state and navigation action.
- `1cddfc8d6885eaad55ea2fab9f1227cd8e6ae755` — add empty-state widget regression.
- `2856118ffc6edf7d5d39ad90c6494161ec68549c` — preserve local-import handoff and automatically check compatibility when trusted task metadata exists.
- `4214b2313606ce32e197d580762ca8d525527739` — cover missing task metadata and keep compatibility discovery disabled without it.


Local-import handoff is also preserved: when exactly one imported model is identified, its model identity is carried into Discovery Runtime and compatibility is checked automatically only when the imported metadata contains a task.

**Validation:** no local Dart formatting, Flutter tests, analyzer or manual UI verification has been run for these commits. Previous local test results predate this revision and do not validate it. Developer-local validation and visual review are pending; Batches 09–13 remain blocked pending explicit UI approval.

---

## 2026-11-23 — Consolidated System & Inference Engines installation UX (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Discovery Runtime is now the sole primary entry point for finding and installing a model-compatible inference engine. The model/task selector provides context only; exact signed-candidate review and approval appear as the next step after Install. The duplicate Runtime Management review controls and External Runtime Review heading/action were removed. Installed-runtime activation/rollback and bundled engine inventory remain lifecycle/status surfaces. No Backend semantics changed. Source commits: `dbccccdee78e9a353982dc0ee9d0b5d1bfca84ca`, `24a0912372dcb12bc6b9efd833c117753ca310e9`, `7362e28295d16369f70681cd8ec1492476c82ae4`. Desktop local validation and visual review are pending. See [Local AI Setup screen](desktop/LOCAL_AI_SETUP_SCREEN.md).

---

## 2026-11-23 — Local AI Setup page separation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Local AI Setup now has separate **Hardware & Model Tuning** and **System & Inference Engines** destinations. The former contains hardware specifications and hardware tuning controls only. The latter contains Runtime status and management, model compatibility/review, installation, activation/rollback, and Bundled Inference Engines. Model Storage, Discovery Models and Downloaded Models remain separate. Download/import Runtime handoffs target System & Inference Engines. Source commits: `47faa5ada8d4383982164ed95622c0df8a0f1aa9`, `c393636f3890034a531e3e4cebb7d992730f2188`. Local formatter, focused Flutter tests, analyzer and manual UI validation are pending. This does not establish runtime installation readiness or close UMRMP Batch 06/07/08. Details: [Local AI Setup screen](desktop/LOCAL_AI_SETUP_SCREEN.md).

---

The Debug acceptance CLI bootstraps the `backend/` import root for direct path invocation. The validated-config snapshot correction is now locally validated: 35 focused tests passed (0.76s), compileall completed without reported errors, Ruff passed and `git diff --check` was clean. Source/test commits: `0a818003c260dd5e22c1ca5f56037bd860d72716`, `394666a27a201e426e0da9c5086ef78c01aaca2e`. Real Development trust/replay provisioning and installed-artifact lifecycle acceptance remain pending; Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 06 Debug acceptance scope (ADR-106)

Batch 06 remains OPEN, but its acceptance target is now the actual developer Debug Backend rather than a built Desktop Release bundle. The six UMRMP outputs remain unchanged: Health Check, Capability Probe, Atomic Activation, Active Runtime Pointer, Rollback and Runtime Recovery. Closure requires a Development Trust Domain, signed real Runtime artifacts and probe policies, explicit sequence-zero replay provisioning, actual installed-closure activation/rollback, and fresh-Backend-process recovery with local validation evidence. No verifier or lifecycle safety check is bypassed. See ADR-106 and [Native Inference Runtime Checklist](roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md).

A separate developer harness is now present at `backend/scripts/runtime_batch06_debug_acceptance.py`; it validates an external `myagent-debug-*` trust configuration, provisions replay only after explicit confirmation, composes the existing Runtime activation/probe path, verifies exact rollback, and checks recovery by entering the real Backend lifespan in a fresh Python process. Its source/tests are committed but local validation and real artifact execution are pending. Release preflight remains unchanged. Usage and required commands are in the [Native Inference Runtime Checklist](roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md).
Production macOS hard per-process memory isolation remains unsupported under ADR-104 and is a separate Production release/security blocker; Debug acceptance does not imply a sandbox or Production readiness. Windows-native Job Object acceptance remains deferred. ADR-066 bundled-engine inference readiness is separate from UMRMP Batch 06; model-to-Runtime integration and Text/Image/Video E2E belong to Batch 08.

---

## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance compileall re-validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- After the three Ruff-driven corrections recorded immediately below, the developer reran the targeted compile check from `backend/`:
  ```sh
  .venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
  ```
- The command completed and returned to the shell prompt with no output or reported error. Record as **compileall PASS** for the nine listed source/test paths on the developer's macOS environment.
- Combined focused evidence remains: **31 passed, 5 skipped, 4 subtests passed** across the two pytest runs; targeted Ruff PASS; `git diff --check` completed without reported errors; this post-correction compileall PASS.
- This does not convert the five skipped tests into Windows-native evidence and does not establish production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance focused validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- Corrected the Ruff import-order issue in `backend/scripts/runtime_batch06_acceptance.py`, replaced explicit stdout/stderr PIPE capture with `capture_output=True` in the codesign preflight subprocess call while retaining `stdin=DEVNULL`, timeout and error handling, and removed an unused local binding in the acceptance regression.
- Code commits on `main`: `f4991e082f2daf74155640a2f096cae7c09638ae`, `387ec12603aeecdcc9cfbd9ea861a4a809600634`, `860af8592c6e798ca1a5a8b3030d8a89777377c3`.
- Developer-reported local commands from `backend/`:
  - `.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py` — **17 passed in 0.17s**.
  - `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **14 passed, 5 skipped, 4 subtests passed in 2.14s**.
  - Targeted `.venv/bin/ruff check ...` over the nine affected source/test paths — **All checks passed!**
  - `git diff --check` — completed with no reported errors.
- Aggregate evidence: **31 passed, 5 skipped, 4 subtests passed** across the two pytest commands; Ruff and diff checks passed. The five skipped tests are not Windows-native acceptance evidence.
- This is focused local validation only. It does not establish Windows-native Job Object behavior, production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**
- `compileall` was not rerun after these three Ruff corrections; do not infer a post-correction compileall result from the earlier run.

---

## 2026-11-22 — Batch 06 release startup composition integration (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Gap addressed:** Runtime activation composition previously depended on an external release launcher calling configure_release_runtime_activation() before Backend lifespan. The ordinary lifespan path did not compose a controller, so startup recovery remained not_configured even when release-owned trust/replay inputs were present.

**Implementation:** RuntimeConsentCandidateProvider.activation_target() now resolves the exact local host target using the same SystemProfiler/Metal capability logic as signed catalog resolution. It first requires the validated app-state storage, release acquisition configuration and an already-existing replay checkpoint; it does not fetch a manifest, create trust/replay state or provision directories. Backend lifespan now attempts release composition before setting the lifecycle-started guard, then runs the existing fail-closed startup recovery before serving requests. Missing/invalid release inputs leave the controller unset, mark activation recovery failed and keep lifecycle APIs unavailable without preventing unrelated Backend startup. A controller injected by a release launcher remains supported.

**Source/test commits on main:** bc960d11834b94e1df109ee4bf0bdc649a28cae9; 549952ed007fee15ede0deefe4620bb91f3bd5bb; ccc0ddc0a8972822a90637cd78b4c436b7c44cb0; 53186e71acf0d1507fd2d8b0bf09e3e359318b69; 5a5835a15e8d37912a156311f6084fdb997d5eb1; 13e411fb7575d892118d91ac74a315f86ce63f8d; 2fc20b0a66b7de4f6ff29b00490e277e3a9894f0.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_activation*.py tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_main_lifespan.py
- .venv/bin/python -m compileall -q main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
- .venv/bin/ruff check main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py

**Developer-reported local validation from `backend/`:** pytest **92 passed, 22 subtests passed in 3.57s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!**. Corrections after that run: `d52a6f6ef30528c8170b7d3c4c188b15a83b3d7a` and `4dccb6892955c91fef1dd413c51d1ac3bbf6b8f7`.

**Status:** Focused macOS startup-composition integration validation PASS. This does not provision or validate production trust anchors, signed probe policy, replay checkpoint, Windows-native Job Objects, packaged restart/recovery, or actual inference. Batch 06 remains OPEN pending those external acceptance gates. Full commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## Batch 06 progress — Runtime Probe timeout validation (2026-11-22)

The runner's direct timeout boundary now rejects non-finite and unrepresentable timeout values using its stable execution error, and uses the normalized finite value consistently for platform dispatch and timeout calculations. Developer-reported focused macOS validation passed: 14 tests, 5 skipped, 4 subtests; targeted compileall and Ruff passed. This is not Windows-native acceptance or production Runtime acceptance. Batch 06 remains OPEN. Exact commands and evidence: [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-22 — Batch 06 signed Probe argument policy validation (PARTIAL PASS; Ruff rerun pending)

Developer-reported callback tests passed (**18 passed, 11 subtests passed in 3.36s**) and targeted compileall completed without reported errors. Ruff found one test import-order issue, fixed in commit `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`; final Ruff confirmation is pending. This is focused macOS evidence only. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 signed probe argument validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`RuntimeProbePolicy` now enforces argument count, per-argument and aggregate UTF-8 byte limits, and rejects NUL/invalid UTF-8 at construction. This duplicates the runner's final pre-execution checks intentionally, so malformed signed policy cannot exist as a valid typed policy object. Source: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; regressions: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`. Local validation is pending; the previous 17-test callback run predates this change. See `docs/history/VALIDATION_LOG.md`. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Runtime Probe callback validation update (FOCUSED LOCAL PASS — macOS; DEVELOPER-REPORTED)

The developer reran `tests/test_runtime_probe_callbacks.py` from `backend/`: **17 passed, 6 subtests passed in 2.64s**. Targeted `compileall` completed without reported errors and targeted Ruff returned `All checks passed!`. This supersedes the previous 14-test callback-suite result. Scope is limited to the callback resolver suite on macOS; Windows-native acceptance, signed release trust/probe provisioning, packaged Runtime lifecycle and actual inference remain open. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

### Batch 06 — Runtime Probe nested package-path symlink rejection (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- Runtime Probe callback resolution now rejects symlinks in every component from the canonical managed Runtime Root through both nested package_directory and entrypoint paths. This closes the case where an intermediate parent of a nested package directory was symlinked while the final package directory itself was not.
- Added a regression covering that nested package-parent redirect.
- Source: 006a2f42fbb403e43408824feb829b795eb42551; test: 0457e632ee53a258b14cc15838ad353b6f543761.
- Developer-reported focused macOS validation: 14 passed, 2 subtests passed; targeted compileall and Ruff passed. Concurrent path-replacement races, Windows-native acceptance, signed release inputs, packaged Runtime lifecycle and real inference remain open.

### Batch 06 — reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Runtime Activation now rejects symlinks at every component from the managed Runtime Root to the selected package entrypoint, including intermediate directories that resolve back inside the Runtime Root.
- Runtime Probe callbacks independently apply the same component-wise check before associating an executable with an installed Registry record.
- Added regressions for an internal symlinked `bin` directory in both Activation and probe-callback resolution.
- Developer-reported focused macOS validation: **37 passed, 2 subtests passed in 3.04s** across Activation and probe-callback suites; targeted compileall completed without reported errors and Ruff returned `All checks passed!`. Exact commands: `docs/history/VALIDATION_LOG.md`.
- This does not close concurrent path-replacement races or the external-writer boundary; Windows-native acceptance, signed release bootstrap, packaged Runtime lifecycle and real inference remain open. Batch 06 remains open.

### Batch 06 — bounded Runtime Probe process-tree cleanup (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- POSIX supervision now terminates the process group immediately after primary-process exit, including descendants that keep inherited output pipes open; a regression test covers the case.
- Windows Job Object supervision is source-implemented (suspended creation, assignment before resume, kill-on-close and descendant cleanup), but native Windows acceptance remains pending.
- Developer-reported macOS validation: 13 passed, 5 skipped; targeted compileall completed without reported errors and Ruff passed. The five skipped tests are not Windows-native acceptance evidence. This does not provide aggregate process-tree quotas, an OS sandbox, release-owned signed probe policies, production trust/replay inputs, packaged lifecycle acceptance or real inference.

### Batch 06 — atomic activation-closure Registry synchronization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Runtime activation and recovery now reconcile all active flags for a selected dependency closure through one atomic Registry publication instead of multiple per-record writes.
- The Registry validates exact installed-record metadata, rejects missing/drifted identities, and supports scoped activation/deactivation plus one-write full deactivation.
- Focused Registry and activation integration regressions were added. Developer-reported focused macOS validation is recorded: 45 passed, 11 subtests passed; targeted compileall and Ruff passed. This evidence covers only the Registry/Activation slice; exact commands are in `docs/history/VALIDATION_LOG.md`.
- This does not combine active-pointer and Registry files into one atomic transaction. Release Bootstrap, concrete signed release inputs, actual Runtime binaries, Windows-native acceptance and real inference remain open; Batch 06 is not complete.

### Batch 06 — POSIX package-tree durability before publication (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- Installer re-walks the extracted staging tree without following links, fsyncs regular files and directories bottom-up on POSIX, then fsyncs both sides of the staging-to-final rename before registry publication.
- Post-rename directory-fsync failure preserves the final package and ownership marker for next explicit-install reconciliation.
- Source: `7d559b985166fe12a65114da5237715f16f7019c`; tests: `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`; ADR-103.
- Developer-reported focused local validation: **62 tests + 11 subtests passed** across installer, registry and activation; targeted compileall, Ruff and `git diff --check` passed. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.
- Windows package-tree durability, universal power-loss acceptance, production release inputs and full Batch 06 remain open.

### Batch 06 — durable registry publication and ambiguous installer commit recovery (FOCUSED LOCAL VALIDATION PASS — macOS)

- POSIX registry publication now fsyncs the application-state directory after atomic replacement.
- A post-replace fsync failure triggers exact-payload comparison and an attempt to restore the previous registry bytes (or remove the newly created registry); failed recovery raises a stable ambiguous-commit error.
- Installer preserves package directories and ownership markers when registry recovery is ambiguous, allowing the next explicit install to reconcile them against surviving registry state.
- Source: `f2b82cf5a144b505cc2ee42e14de586a1a50f6ad`, `a4886e40875a0e5bf81d4880542e33caa28c9d74`, `ab29cc14791c073617476d9deff8ee6ff9a9652b`; tests: `919a71760242460eaadb9f94d53fb36560fc82cd`, `a9369f33c17711d78a31d063e9583168a95d6c66`.
- Developer-reported focused macOS validation PASS: the newer combined installer/registry/activation run passed **62 pytest tests + 11 subtests**, targeted compileall, Ruff (`All checks passed!`) and `git diff --check`; this supersedes the earlier 59-test report. Activation recovery's directory-fsync regression correction is test commit `eb8a41a149b38982ec06f2718058fcc3f6c57bc2`. This does not establish package-tree power-loss durability or Windows behavior. See ADR-102 and `docs/history/VALIDATION_LOG.md`.

### Batch 06 — Darwin Runtime Probe resource-limit correction (FOCUSED LOCAL VALIDATION PASS — macOS)

- Developer-reported focused tests exposed that macOS rejects the bootstrap's RLIMIT_AS update, preventing probe startup. The correction applies CPU-time limits on Darwin and address-space limits only on non-Darwin POSIX; inherited lower limits are preserved. Windows Job Object enforcement is unchanged.
- **Focused macOS local validation PASS:** 12 passed, 5 skipped in 2.56s; targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`. The five skips are not PASS evidence and Windows-native Job Object integration remains pending a Windows host.
- **No hard per-process memory cap is implemented for macOS in this slice.** This remains an explicit platform gap. See ADR-101 and docs/history/VALIDATION_LOG.md.

### Batch 06 — per-process Runtime Probe CPU and platform-qualified memory ceilings (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- Added per-process CPU-time and platform-qualified memory ceilings to the bounded Runtime Probe runner. CPU budget is min(30 seconds, ceil(signed probe timeout)); the 512 MiB memory limit applies on Windows and non-Darwin POSIX, not on macOS.
- POSIX applies RLIMIT_CPU and (except on Darwin) RLIMIT_AS in a trusted standard-library bootstrap before execve. Windows configures Job Object per-process CPU-time and committed-memory limits before resuming the suspended process.
- POSIX virtual address-space and Windows committed-memory are different native accounting metrics. These are per-process limits, not aggregate process-tree quotas or an OS sandbox.
- Developer-reported corrected macOS validation: `tests/test_runtime_probe_runner.py` and `tests/test_runtime_probe_windows.py` — **12 passed, 5 skipped**; targeted compileall and Ruff passed. The five skips include Windows-native tests and are not PASS evidence. See `docs/history/VALIDATION_LOG.md`.
- Windows-native Job Object acceptance, a hard macOS per-process memory cap, aggregate process-tree isolation, packaged runtime acceptance, release policy provisioning and real inference routing remain open.

### Batch 06 — preclaimed runtime staging ownership recovery (FOCUSED LOCAL VALIDATION PASS)

- Installer creates and fsyncs an exclusive ownership sidecar before creating each cryptographically unique private staging directory.
- On the next explicit install, recovery inspects at most 8,192 direct children and removes either an exact marked abandoned directory or a valid marker-only claim left by a crash before directory creation; marker size is checked before reading. Unknown/unmarked entries, malformed markers and symlinks are preserved.
- Added simulated-crash and ordinary mkdir-failure regressions. Developer-reported focused validation passed: **96 tests + 15 subtests**, targeted compileall and Ruff passed; see `docs/history/VALIDATION_LOG.md`.
- This closes the former staging-directory/adjacent-marker process-crash interval for the tested installer flow. Power-loss durability, arbitrary external writers, real managed inference routing, release trust/probe provisioning and packaged production acceptance remain open. Batch 06 is not complete.

### Batch 06 — interrupted installer publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

- New final package directories carry a private canonical RuntimeRecord ownership marker across the staging-to-final rename.
- On the next explicit install, recovery checks marked directories against the registry under the installer lock followed by the runtime transaction lock: exact committed records are retained and markers cleared; unregistered owned orphans are removed; conflicting registry references fail closed. Recovery is bounded to 8,192 direct-child entries and marker files up to 4 KiB.
- Unknown/malformed markers, symlinks and unmarked entries are preserved. No startup sweep or active-state change is introduced.
- Crash-window regression tests cover interruption before registry publication, after registry publication, post-commit activation, and unknown markers.
- User-reported focused local validation: **92 pytest tests + 15 subtests passed in 1.90s**, targeted compileall completed without errors, and Ruff returned **All checks passed!**. Final test-only Ruff correction: e0364bebad5917fddfccadc8ce0011773cda5eb4. Exact commands: docs/history/VALIDATION_LOG.md.
- The former staging directory/adjacent-marker creation interval is addressed by the newer preclaimed-staging source slice at the top of this context; its local validation is pending. Power-loss durability, external writers, real inference routing and packaged production acceptance remain open. Batch 06 is not complete.

### Batch 06 — ownership-marked abandoned staging recovery (FOCUSED LOCAL VALIDATION PASS)

- The installer creates an adjacent ownership sidecar for each extraction staging directory. On the next explicit install, under the installer lifecycle lock, only direct-child staging directories with the exact MYAGENT marker are removed.
- Unmarked/unknown entries and symlinks are preserved; normal cleanup removes the owned marker.
- Developer-reported post-correction local validation passed: **87 pytest tests + 15 subtests**, targeted compileall clean, and Ruff `All checks passed!`. Exact commands: docs/history/VALIDATION_LOG.md.
- At the time of this earlier staging-recovery slice, the marker-creation crash window and crash after final-directory rename before registry publication remained open. The marker-creation gap is superseded by the newer preclaimed-staging slice above; final-directory reconciliation is separately recorded. No startup sweep or inference-routing change is introduced; Batch 06 and packaged acceptance remain incomplete.
- Source commits: installer 8652401ac531a0c5f6967992aa4d40db90844505 / bc10b1fd45819d8b9e3628fd18fb9532726381b5; recovery enumeration hardening f32da05c2e84e732e094581efa9da6208046353a; tests 7c74bc5d4249708b3fd8a602f1d5e60744990f94 / d6b6f848e03ae4894fb70dc55ed9129de9a3cd84.

### Batch 06 — completed startup recovery prerequisite for lifecycle API (FOCUSED LOCAL VALIDATION PASS)

- Runtime activation status, activate and rollback now require an injected controller plus a successful startup recovery result: `active`, `rolled_back` or `deactivated`.
- Missing or nonterminal recovery state is fail-closed with HTTP 503, including `not_configured` and `not_run`.
- Backend app state initializes the recovery status explicitly; regression tests cover all lifecycle endpoints.
- Backup snapshot schema validation is exact-type checked in recovery, explicit rollback and rollback-availability reporting; boolean schema versions are rejected.
- Developer-reported focused local validation passed (2026-11-21): **49 pytest tests + 7 subtests**, targeted compileall clean and Ruff `All checks passed!`. This validates the five runtime activation/recovery Backend suites only; Batch 06 and packaged production acceptance remain open. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`.

### Batch 06 — Windows runtime probe process supervision (MACOS FOCUSED VALIDATION PASS; WINDOWS-NATIVE ACCEPTANCE DEFERRED)

- Added a Windows Job Object execution path without changing the existing POSIX process-group path. Preserve the Windows-specific source and tests; do not remove them or infer production acceptance.
- Windows probes start suspended, are assigned to a kill-on-close Job Object before resume, inherit only explicit standard handles, and use bounded stdout/stderr reader threads. Remaining descendants are terminated after the primary process exits.
- Added dispatch regression and Windows-only integration tests for success, timeout, output overflow and descendant cleanup.
- Developer-reported macOS validation: Ruff clean, **10 passed / 4 skipped**, targeted compileall successful. The four Windows-native integration tests remain unexecuted without a Windows host. This is not an OS sandbox and does not add CPU/memory quotas. See ADR-098, UMRMP contract and docs/history/VALIDATION_LOG.md.
- Windows compatibility is deferred until the complete macOS product scope is implemented and accepted. A dedicated, numbered Windows phase will be defined only after a fresh repository/architecture audit; see docs/roadmap/ROADMAP.md.

### Batch 06 — managed runtime startup recovery gate (FOCUSED LOCAL VALIDATION PASS)

- FastAPI lifespan delegates recovery to a focused startup orchestrator; synchronous controller recovery executes off the event loop.
- Only `active`, `rolled_back` and `deactivated` are accepted as successful results. Missing method, exceptions and invalid results set a fail-closed error consumed by the lifecycle API gate.
- No release controller is explicitly reported as `not_configured`; it does not imply managed runtime readiness.
- Added startup lifecycle and API fail-closed regressions. User-reported local validation passed after the B023 fix: targeted Ruff `All checks passed!`; focused pytest `44 passed, 3 subtests passed in 0.74s`. Targeted compileall was not rerun in this follow-up. This is a focused slice only; see `docs/history/VALIDATION_LOG.md`.

### Batch 06 — fail-closed runtime recovery snapshot handling (FOCUSED LOCAL VALIDATION PASS)

- Recovery validates backup schema and previous runtime health before rollback.
- Invalid backup state now deactivates registry flags; failure to repair a symlinked/unsafe active pointer also clears registry active flags before propagating the error.
- Added regressions for corrupt backup JSON, unsupported schema, unhealthy previous runtime and symlinked active pointer.
- User-reported focused local validation passed (2026-11-21): 37 pytest tests in 0.74s across activation/controller/composition/API, targeted compileall clean, Ruff `All checks passed!`. This does not establish full Batch 06 acceptance; see `docs/history/VALIDATION_LOG.md`.

### Batch 06 — signed-manifest runtime probe policy integration (FOCUSED LOCAL VALIDATION PASS)

- Runtime Manifest v2 packages may carry an optional signed `probe_policy` with bounded health/capability argument vectors, timeout and allowlisted environment.
- Candidate fingerprints include the signed policy when present and preserve the previous fingerprint shape when absent.
- The provider resolves policies only against exact installed artifact identity and a trust-verified dependency closure. The callback resolver re-queries the provider on every health/capability resolution; only the provider may reuse its bounded, unexpired verified-manifest cache with matching sequence/digest. The stale policy-object cache regression slice is source-committed and has focused developer-reported local validation: 31 tests + 2 subtests passed, targeted compileall clean and Ruff clean; this does not establish full Batch 06 acceptance.
- Activation composition now builds the probe callbacks from this signed policy path; Desktop/HTTP cannot provide command arguments or environment. Missing policy fails closed.
- Added contract, fingerprint, provider, policy resolver and composition regression tests. User-reported local validation passed: 104 tests, 38 subtests, targeted compileall and Ruff All checks passed!; see `docs/history/VALIDATION_LOG.md`.
- See ADR-100, UMRMP contract and `docs/history/VALIDATION_LOG.md`. Concrete signed release policy values, Windows-native validation, packaged trust/replay and real inference routing remain open; Windows supervisor source is committed but its validation is pending.

### Batch 06 — bounded runtime probe process runner (FOCUSED LOCAL VALIDATION PASS)

- Added the POSIX shell-free runner baseline with package-root executable containment, explicit environment allowlist, bounded argv/environment, timeout <=30s, stdout/stderr <=64 KiB each while streaming, and concurrency <=2.
- Timeout/output overflow triggers process-group termination. Runtime-specific command policy and capability interpretation remain release-owned; no default llama.cpp flags are guessed.
- Developer-reported focused validation passed 2026-11-21: 9 tests, targeted compileall, and targeted Ruff. This validates only the runner slice. Windows-native process-tree acceptance, OS sandboxing/resource quotas, release-policy integration, packaged acceptance and inference routing remain open.
- See ADR-098 and `docs/history/VALIDATION_LOG.md`.

### Batch 06 — installer and activation publication serialization (FOCUSED LOCAL VALIDATION PASS)

- Focused local validation passed: **73 tests, 11 subtests**, targeted compileall without errors, and targeted Ruff (All checks passed!).
- The dedicated installer lock covers download/extraction/staging; the shared activation/registry transaction lock covers final immutable package publication and registry commit only.
- Lock guarantees apply to cooperating MYAGENT processes. External writers and final-directory/registry commit recovery remain outside scope; marked abandoned extraction staging is handled by the focused recovery slice above.
- Exact commands and final test-only correction commit 46d598eccc07e65c35dce16acd2ed59613e72dca: docs/history/VALIDATION_LOG.md.

### Batch 06 — cross-process installer publication serialization (FOCUSED LOCAL VALIDATION PASS)

- Added a separate `.managed-runtime-install.lock` to serialize cooperating installer processes over download, resumable archive/sidecar and staging operations.
- The installer acquires the shared `.managed-runtime.lock` only during final immutable package-directory publication, registry reconciliation/publication and failure cleanup. Activation is not blocked during network download or extraction.
- Added process-level lock-domain tests, recursive installer-lock rejection, and installer lock-boundary/commit-serialization regressions. Progress callbacks remain outside the transaction lock. Both lock files are advisory; external writers are not serialized. Ownership-marked abandoned extraction staging is recovered by the focused slice above; final-directory/registry commit crash recovery remains open.
- Source commits and exact local validation commands are in `docs/history/VALIDATION_LOG.md`. Final focused validation passed: 73 tests, 11 subtests, targeted compileall and Ruff. Full commands/evidence are in `docs/history/VALIDATION_LOG.md`.

### Batch 06 — cross-process activation transaction lock (FOCUSED LOCAL VALIDATION PASS)

- ManagedRuntimeRegistry mutations and RuntimeActivationManager activation/rollback/recovery now share an application-state-root advisory file lock. Controller status uses the same lock for a transaction-consistent snapshot.
- The lock serializes cooperating Backend processes and threads; it rejects unsafe lock-file types and does not create the lock file during read-only registry operations.
- Added spawned-process lock exclusion and registry lock lifecycle regression tests.
- Developer-reported focused validation passed: **68 pytest tests and 11 subtests**, targeted compileall without errors, and Ruff **All checks passed!** The lock is advisory and does not constrain external writers that bypass the MYAGENT registry code.
- Source commits and exact commands: `docs/history/VALIDATION_LOG.md`.

### Batch 06 — capability evidence bounds (FOCUSED LOCAL VALIDATION PASS)

- Activation rejects malformed or oversized capability probe evidence (maximum 64 identifiers, matching signed-manifest identifier grammar) before active-pointer publication.
- User-reported focused validation: **60 passed, 11 subtests passed**, targeted compileall completed without errors and targeted Ruff returned **All checks passed!**
- Concrete release-owned health/capability probes, timeout/process isolation, packaged activation and model-backed inference remain open.
- Source commits: `924d2768e997c9eb84c79de333bea302abbc2c2a`, `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`, `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.


- Activation now rejects malformed or oversized capability probe evidence (maximum 64 identifiers, matching signed-manifest identifier grammar) before active-pointer publication.
- Concrete release-owned health/capability probes, timeout/process isolation, packaged activation and model-backed inference remain open.
- Source commits: `924d2768e997c9eb84c79de333bea302abbc2c2a`, `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`, `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`. Local validation pending; see Validation Log.


## UMRMP Batch 06 — explicit release activation composition hook (FOCUSED LOCAL VALIDATION PASS)

- Added runtime_activation_composition.py and configure_release_runtime_activation() in main.py to compose the existing trusted candidate provider, exact installed closure resolver, activation manager and controller.
- Composition opens only the existing replay checkpoint and uses one shared ManagedRuntimeRegistry; it performs no manifest fetch or provisioning.
- Release bootstrap must inject the exact host target and bounded non-shell health/capability callbacks before lifespan startup. Normal startup remains fail-closed with no controller configured. Late configuration/replacement is rejected.
- ADR-066 app-bundle inference isolation remains unchanged. User-reported focused Backend validation passed: **56 tests + 11 subtests**, targeted compileall without reported errors, and targeted Ruff (`All checks passed!`). See docs/history/VALIDATION_LOG.md.

## UMRMP Batch 06 — activation trusted-candidate lookup bridge (2026-11-21; FOCUSED LOCAL VALIDATION PASS)

- `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` now provides the exact current candidate to the activation closure resolver through the existing signed-manifest and replay-checkpoint verification path.
- The adapter fails closed on missing release configuration/checkpoint or absent exact candidate and does not provision replay state.
- The controller remains unset during ordinary startup. A release composition hook now exists, but release-owned bounded non-shell health/capability probes and packaged trust/replay provisioning remain required. App Bundle inference routing remains protected by ADR-066.
- User-reported focused validation: 41 tests + 11 subtests passed; targeted compileall completed without errors; targeted Ruff returned `All checks passed!` after commit `94b71f6d467f47605714cba8261576949adb6946`.
- Release composition validation subsequently passed: **56 tests + 11 subtests**, targeted compileall without reported errors, and targeted Ruff (`All checks passed!`). See the latest Batch 06 entry in `docs/history/VALIDATION_LOG.md`.
- Source commits: `6ca496acbac1372afe73b11d0a28d58e56709c5f`, Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`, import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`, `aeecc99ac672b871b0bc94ed966ea357a1d27140`. Release composition focused validation passed; see `docs/history/VALIDATION_LOG.md`.

---

## UMRMP Batch 06 — managed activation and bundled inference isolation (2026-11-21)

A focused source regression now protects ADR-066: when the macOS app-bundle path is configured, the inference registry selects only the bundled llama.cpp executable even if explicit or managed runtime overrides point elsewhere. The unbundled development composition retains managed active-pointer resolution. This does not connect the managed activation controller to packaged inference routing or prove real model generation. Source commit `0ee61b8483141d9cf392975e79b3f1b9a41f5d70`; user-reported focused pytest (8 passed), compileall and Ruff all passed. See `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.
## 2026-11-21 — UMRMP Batch 06: Activation Controller Concurrency Hardening (FOCUSED LOCAL VALIDATION PASS)

- Serialized controller status, activation, rollback and recovery. Status reads inventory, active identity, rollback availability and recovery state under the manager transaction lock to avoid mixed snapshots during activation commits/recovery.
- Added a threaded lock-boundary regression.
- User-reported validation: **30 tests + 11 subtests passed**, targeted compileall completed without errors and targeted Ruff returned **All checks passed!**
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `13563d285c1a8a9ba65c71b885ecc1c574c29481`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- Release-owned candidate lookup/probes, trust/replay provisioning, packaged acceptance and real inference remain open.

- Serialized controller status, activation, rollback and recovery operations. Status reads inventory, active identity, rollback availability and recovery state under the manager transaction lock to avoid mixed snapshots during activation commits/recovery.
- Added a threaded lock-boundary regression.
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- Focused pytest, compileall and Ruff validation are pending; no PASS is claimed. Release-owned candidate lookup/probes and packaged inference acceptance remain open.

## 2026-11-21 — UMRMP Batch 06: Runtime Activation, Health Check, Rollback & Recovery (CORE AND API/DESKTOP INTEGRATION FOCUSED VALIDATION PASS)

- Added registry-backed activation manager with health/capability probe callbacks, atomic active pointer, durable last-known-good snapshot, rollback and pointer/registry recovery. Core local validation previously passed: 35 tests + 11 subtests, compileall and Ruff.
- Added authenticated activation status/activate/rollback API, conditional Startup Recovery hook, installed-runtime inventory, Desktop service calls and explicit confirmation controls. User-reported focused validation: Backend 44 tests + 11 subtests, compileall and Ruff; Desktop 89 tests and scoped analyzer with 39 info-only lints and no warnings/errors.
- Added `InstalledRuntimeClosureResolver` and `RuntimeActivationController` to map trusted candidate closures to exact installed records and compose them with activation/rollback/recovery. Required capabilities come from signed package metadata. User-reported controller validation: 29 tests + 11 subtests, targeted compileall and targeted Ruff PASS (`All checks passed!`); the import-order correction is committed in `d0eb00d3050f5eb58fbc40500dc7c434851802d0`.
- The controller remains unset by default because release-owned trusted-candidate lookup and reviewed bounded non-shell probes are not configured. Batch 05 trust/replay provisioning, packaged platform acceptance and real inference smoke tests remain open.
- Contract: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; ADR-097; evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-21 — UMRMP Batch 05: Runtime Downloader & Secure Installer (FOCUSED AUTOMATED VALIDATION PASS; PACKAGED ACCEPTANCE PENDING)

- Implemented candidate-bound resumable HTTPS downloads, exact size/SHA-256 verification, secure bounded ZIP/TAR.GZ extraction, dependency-first installation, immutable version directories and atomic inactive registry publication.
- Authenticated Approve revalidates signed manifest/replay/candidate state and consumes one-time approval before installation; Decline/Defer remain non-installing. Desktop strictly handles installed-but-inactive results.
- User-reported local validation: Backend **52/52 tests PASS**, Ruff PASS and compileall PASS; Desktop focused tests **85/85 PASS**. `flutter analyze --no-fatal-infos` completed with **0 errors, 0 warnings and 96 info-level lints**. Dart formatter validation was not run.
- Focused local automated implementation scope is validated. Packaged acquisition remains pending release-owned trust configuration and replay checkpoint provisioning. Runtime activation, health-check, rollback, model loading and inference enablement remain Batch 06 scope.
- Contract: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; package details: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`; API: `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; ADR-096; evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-21 — UMRMP Batch 04: User Consent & Approval Workflow (CLOSED; ANALYZER DEBT ACCEPTED)

- Implemented candidate-bound Approve/Decline/Defer decisions through authenticated review/decision APIs and an explicit Desktop review flow, including separate update approval.
- Review sessions and approvals are short-lived; approval consumption is one-time and bound to the exact verified candidate and installed-version baseline. Candidate drift fails closed.
- User-reported local validation: Backend **142/142 tests PASS**, compileall PASS, Ruff PASS; Desktop service tests **83/83 PASS**, formatter verification **0 changed files**, macOS Runner **10/10 PASS**.
- Scoped Flutter analyzer exited 1 with **2 unused-field warnings** and **49 info lints**. This known analyzer debt is accepted for Batch 04 and is not represented as analyzer PASS.
- Consent only: no runtime download/install/activation/health-check/rollback is enabled. Packaged candidate review remains fail-closed until release trust configuration and the existing replay checkpoint are provisioned. See ADR-095, the UMRMP contract and Validation Log.

## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog & Package Resolution (VALIDATED)

- Added a read-only `TrustedRuntimeCatalogResolver` that accepts only signature/freshness/replay-verified Manifest v2 objects.
- Filters by exact OS/architecture/backend/ABI, app version and explicit capabilities; pins exact package versions and resolves required dependencies in dependency-first order; every dependency must also satisfy app-version and capability requirements.
- Candidate fingerprint binds signed manifest identity and all package security metadata, including digest/size, entrypoint, resources, dependencies, license and provenance. Incomplete metadata is not review-ready.
- Dependency failures are explicit and fail closed. No API/Desktop/startup/download/install/activation/inference wiring is added.
- See ADR-094 and `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`. User-reported local validation: 44/44 focused tests PASS, compileall PASS and Ruff PASS. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — UMRMP Batch 02: Model Inspection & Runtime Compatibility (VALIDATED)

- Added engine-neutral Backend inspection and compatibility contracts. GGUF is inspected through the existing approved-root bounded parser; task requirements must be explicit. Safetensors/ONNX remain unsupported pending bounded parsers.
- Exact OS/architecture/backend/ABI, format, model architecture, task and capability requirements are checked against declarative runtime profiles. Resolver returns candidate sets/rejection reasons and does not select, install, activate or execute a runtime.
- No catalog/trust/acquisition/API/Desktop/Provider integration. See ADR-093 and `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`.
- User-reported local validation: **20/20 focused tests PASS**, **46/46 adjacent regression tests PASS**, compileall PASS and Ruff PASS. Batch 02 focused automated scope is **VALIDATED**; exact commands are in `docs/history/VALIDATION_LOG.md`.



## 2026-11-20 — UMRMP Batch 01: Managed Runtime Registry & Data Model (SOURCE COMMITTED; LOCAL VALIDATION PASS)

- Added a typed, persistent inventory of installed runtime versions, separate from the existing inference-time executable resolver. Runtime identity includes OS, architecture, backend and ABI and is bound to package/manifest/candidate digests.
- The inventory is non-provisioning and metadata-only: it stores safe relative package/entrypoint paths, enforces one active metadata record per runtime/target, and does not download, install, execute or alter the active runtime pointer.
- No startup, inference, API or Desktop wiring is included. Runtime acquisition remains governed by the existing consent/trust blockers.
- See ADR-092, `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md` and `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`.
- User-reported local validation: **14/14 focused tests PASS**, compileall PASS and Ruff PASS (`All checks passed!`). Packaged-runtime and end-to-end acquisition acceptance remain outside Batch 01. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Inline Chat message editing and regeneration (FOCUSED AUTOMATED VALIDATION PASS)

- Copy is available under user and assistant text. User messages can be edited in place using an inline editor, without using the Composer.
- Sending an edit atomically removes the selected message and all later transcript turns, then re-submits the edited prompt through the existing model-routing path so the response is regenerated from the retained prefix.
- Backend store tests 8/8; Desktop focused tests 74/74; formatter check PASS. Analyzer has seven info-level lints only, no errors or warnings. Manual macOS acceptance remains pending.
- Attachment-backed messages and Computer Use-linked transcript ranges are guarded; separate asset and Computer Use persistence is not deleted. See the conversation lifecycle contract and validation log.


- Copy is available under user and assistant text. User messages can be edited in place using an inline editor, without using the Composer.
- Sending an edit atomically removes the selected message and all later transcript turns, then re-submits the edited prompt through the existing model-routing path so the response is regenerated from the retained prefix.
- Attachment-backed messages and Computer Use-linked transcript ranges are guarded; separate asset and Computer Use persistence is not deleted. Validation is pending; see the conversation lifecycle contract and validation log.

## 2026-11-20 — Source-less image-edit handoff guard (VALIDATION PENDING)

- Reject edit handoff without a valid source image and show clear source-image guidance. Commit: 2e3a265dc1af89e5b8c0f0e4a73c676b99a4287d. Validation pending.

## 2026-11-20 — Image handoff prompt wiring and fixture correction (VALIDATION PENDING)

- Attached the handoff instruction to the ordinary local text-model inference request, not Computer Use. Fixed strict-envelope test fixtures to use actual line breaks. Commits: 2a6069f884edc8c8745b12a5eef4832df3dbb649 and 4262d83abf60b83a465407668cee569c0f7680ab. Flutter validation remains pending.

## 2026-11-20 — Image-generation intent routing and bounded text-model handoff (FOCUSED AUTOMATED VALIDATION PASS)

- Recognize Persian image delivery requests such as «یک تصویر ... به من بده» as direct image-generation intent.
- Add a strict local text-model handoff for missed intents: accept only an allowed generate/edit envelope with exact original-prompt equality, then use the exact image model already selected by the user. Suppress the intermediate text answer and retain one user turn.
- No model substitution, cloud fallback, fan-out or retry; Computer Use and text-file flows are excluded; edit requires a valid source image.
- Fresh isolated-worktree validation: formatter check **PASS** (0 changed files); policy tests **14/14 PASS**; related Chat model-router, Composer and Native Inference tests **98/98 PASS**; scoped analyzer **PASS** (`No issues found!`).
- Real local-model marker compliance and end-to-end image generation/edit handoff remain pending. See docs/protocols/MULTIMODAL_CHAT_CONTRACT.md Section 3.3.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (FOCUSED AUTOMATED VALIDATION PASS)

- Fresh isolated-worktree formatter verification passed (0 changed files); conversation timeline Widget tests passed **22/22**.
- Scoped analyzer reports no errors or warnings, with three info-level interpolation style lints.
- Manual macOS visual acceptance of RTL/LTR placement and responsive behavior remains pending. See `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — RTL/LTR source syntax repair (REVALIDATION PENDING)

- Corrected literal escaped newline sequences in the conversation direction declarations in `desktop/lib/widgets/conversation_timeline.dart`.
- Repair commit: `292808883c168438f541fd8bd25feefd3a704750`.
- Formatter, focused Widget tests and analyzer must be rerun from latest main before acceptance.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (SOURCE COMMITTED; VALIDATION PENDING)

- Chat direction is inferred from user-authored message script and applied consistently to all turns, text, user image attachments and generated images; the image-generation placeholder stays centered.
- Persian RTL and English LTR regression tests added. Formatter, focused tests and analyzer remain pending.

## 2026-11-20 — Particle animation formatting and focused tests (PASS)

- Both Dart files formatted; formatter verification reports **0 changed files**.
- Focused Widget suite passed **20/20** after formatting.
- Analyzer has no errors/warnings; three info-level style lints remain.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Particle animation focused validation (PARTIAL PASS)

- Fresh isolated worktree: focused Widget suite passed **20/20**; analyzer found no errors/warnings and three info-level style lints.
- Formatter check still reports two Dart files require formatting. Formatting and post-format revalidation remain pending.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Image particle alignment test correction (REVALIDATION PENDING)

- User validation exposed a one-logical-pixel mismatch in the test expectation for the final image's left alignment (actual offset 13, expected 12). Corrected the regression assertion; production layout was not changed.
- Test correction commit: `e5d7248ddbfe1a4790e5c2a4658d19b90dfbd45f`. Focused tests must be rerun; no PASS is claimed yet.

## 2026-11-20 — Particle animation compile repair (REVALIDATION PENDING)

- User validation caught an orphaned fragment from the previous glass-light painter and a missing `PointMode` import in the particle painter.
- Repaired source in commit `91337a9ba74818b6eeb1e2074b7fc3a23fea4a03`. Formatting, widget tests, analyzer and macOS visual acceptance must be rerun before claiming success.

## 2026-11-20 — Image-generation particle morph animation and centered loading frame

- Replaced the prior drifting-light placeholder with a 2,000-particle morph animation modeled on the supplied HTML reference (sphere, torus, wave sheet, trefoil; 3D rotation, perspective and spectral color shift).
- Loading state is centered horizontally in the conversation pane. The completed generated image returns to the left-aligned transcript position. Both frames use the same 1:1 geometry with a 380 logical-pixel maximum width.
- Save-on-hover and Backend asset lifecycle are unchanged. Source/test commits are recorded in `docs/history/CHANGELOG.md`; formatting, focused Flutter tests, analyzer and macOS visual/performance acceptance are pending.

## 2026-11-20 — Lazy Chat conversation persistence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- Follow-up type-safety correction: explicitly reject a null create response before reading/binding its conversation map. Desktop commit: `b4f0b927892ce08e74a50f691737fb450c176208`.


- Startup and New Chat now create only an ephemeral in-memory draft; the Backend conversation is created after the first valid submitted operation. Selecting an attachment alone does not persist a History item.
- Backend History listing excludes empty records while retaining existing files. Local Desktop/Backend validation and macOS lifecycle verification are pending. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md`, ADR-091 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Attachment/prompt adjacency test correction (RERUN PENDING)

- Flutter widget validation exposed an overly strict test geometry condition: adjacent attachment and prompt bounds can touch at the same coordinate. Updated the regression checks from strict `<` to `<=`; attachment containment inside the black prompt input surface is still checked.
- Developer-reported formatter and scoped analyzer passed; focused widget tests require rerun after commit `f9eeff66157ff67bec05741dd5d87be52a3bd0f8`. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Place selected attachments inside the prompt input surface (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Pending image previews and non-image filename chips now render inside the black prompt-input surface, above the still-editable prompt TextField; they no longer appear in the surrounding glass Composer frame.
- Regression coverage verifies both attachment types are inside the input surface and above the TextField, while preserving existing prompt text. Source commit: `bdfa0d60603027bbd3e6cc410f62bcd114f33a2c`; test commit: `7e8694657d92e41495b4f5b5d8f13b5339aa707c`.
- Focused local Flutter test, formatter and analyzer validation are pending; see `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Generated Chat image presentation and Save As (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generated/edit result images render directly in the Chat timeline without the assistant message bubble or the “Image generated. Save it to keep it in your local image library” instruction.
- The Save icon is an overlay at the image's upper-right corner, hidden until pointer hover. It opens the native save dialog and exports the original PNG/JPEG/WebP bytes to the user-selected path. Cancelling the dialog leaves the transient asset unchanged; no filesystem path is written into Chat history.
- This is a file export, not an implicit save into the managed Chat image library. The existing backend asset ownership/retention contract is unchanged.
- Source commits: desktop/lib/main.dart 754e0cb093adc56a3de2e74d28a81ba96e55d3d0 and callback cleanup ee830566e9eb06c770326d85e955ec11aef8382b; desktop/lib/widgets/conversation_timeline.dart 7eb6d2116e5d7415387bbc27c3bf199f5563715e, key correction 867d25d55dd6fbd51470c0252971b1bf01722bdc, FilePicker API correction f7926da0b566982b762ffdb211bc2d74d5423067 and legacy diagnostic visibility correction c1890a450513154d594c7bc0c3d8f9f8f45c7bff and small-preview hover hit-area correction b6ca4a590a605fc005ac32d28830cf76959a4bb2; timeline regression test 008fa63d60e3ee62dfba8baa691f213f65106607 and legacy-message fixture correction 23d7433373f756e4d3000ad3fff12532492a5954.
- Validation: PENDING. From desktop/, run flutter test test/widgets/conversation_timeline_test.dart, dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart, and flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart. Then verify on macOS that hover reveals the icon and Save As writes the image to the chosen location.

---

## 2026-11-20 — MLX image-generation RAM admission threshold removed (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Removed the fixed 8 GiB available-RAM gate from MLX-Gen activation, generation and editing. Available RAM remains diagnostic telemetry only.
- Retained Apple Silicon/Metal, pinned runtime/model integrity, capability, concurrency, dimensions, timeout, cancellation and cleanup controls. Runtime OOM remains possible on memory-constrained devices.
- Source commit: d5430797e8fff15d0519b0be16d491326a1ef9dc. Contract: 52141da4b9a2502536a7b60ff30e46ee5efc7e08. Local Backend validation and real generation are pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — Image-generation prompt intent precedence (FOCUSED VALIDATION PASS)

- Fixed a Chat routing regression where `make a car picture` was classified as image editing due to an overly broad `make ... picture` edit pattern.
- Noun-qualified generation prompts now take precedence over prior conversation images; explicit edit instructions and contextual edits remain supported.
- Developer-local validation: policy suite **12/12 PASS**, combined Chat/model routing/Provider panel/native inference suite **110/110 PASS**, scoped analyzer **No issues found!**.
- Source commits: `a42a3b7bc0559be463ef69027c9fe2d203fda125`, `dcc80397b6697b4ce191055f22e6bb4878c9b396`. Real MLX-Gen/FLUX runtime acceptance remains pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Chat image-edit routing and source-image continuity (FOCUSED VALIDATION PASS)

- Named-object color-change prompts are classified as image-edit intent. When a follow-up prompt omits a new attachment/source selection, Chat can use the latest preceding user message with valid image bytes as the edit source.
- Focused Desktop validation: image policy **11/11 PASS**; combined Chat policy/model routing/Provider panel/native inference suite **109/109 PASS**; scoped analyzer for the changed Chat files: **No issues found!**
- This validates intent classification and dispatch regression only. Real MLX-Gen/FLUX activation, actual image editing and persistent asset lifecycle remain pending. Details: `docs/history/VALIDATION_LOG.md` and `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`.

---

## 2026-11-20 — Final Image Provider inventory binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Image Provider execution and Chat inventory require exact runtime/model fingerprint agreement and VERIFIED capability-registry evidence. Disabled verified Providers are hidden from executable Chat selection and blocked at Generate/Edit execution time.
- Active Providers exposes typed MLX-Gen status and dedicated enable/disable/remove actions. Provider metadata removal does not delete model artifacts or Chat assets.
- Desktop service, Provider panel and Chat Image specialty regression tests have been added. Local Backend/Flutter validation is pending; no PASS is claimed.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Active Providers now has a dedicated typed lifecycle for MLX-Gen image models, separate from generic ProviderFactory and generic HTTP/Ollama Providers.
- Backend persists only exact model/runtime identity, pinned repository revision and runtime/model fingerprints. Add requires a matching downloaded artifact and activation; new Providers start disabled. Enable requires VERIFIED capability evidence for the same fingerprint pair. Disable/remove never mutate model artifacts.
- Chat Add Model exposes Provider status in the independent Image Generation specialty. Text, Vision and Image Generation assignments remain independent; removing the Chat chip does not disable the Active Provider.
- Existing MLX-Gen Generate/Edit and ChatAssetManager paths remain the execution and asset-ownership boundary.
- Architecture: ADR-090; contracts: `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`, `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`.
- Implementation is committed on `main`; focused Backend/Flutter validation is pending. Real Apple Silicon runtime and asset lifecycle acceptance remain pending. No PASS is claimed.
- Validation commands and expected coverage: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — FLUX.2 Klein Diffusers folder discovery correction (FOCUSED BACKEND VALIDATION PASS; RUNTIME PENDING)

- The managed image-folder inventory recognizes the FLUX.2 Klein Diffusers structure: `model_index.json` declaring `Flux2KleinPipeline`, `transformer/config.json` declaring `Flux2Transformer2DModel`, and non-empty safetensors weights. The existing root-`config.json` layout remains supported; unknown Diffusers class pairs are rejected.
- A follow-up correction removed the premature root-`config.json` precondition. Source commit: `720b07e656ab848091826c7c7c6b7bc61b3a2116`.
- Developer-local focused Backend tests passed **24/24**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!** Evidence is recorded in `docs/history/VALIDATION_LOG.md`.
- Discovery remains read-only and does not enable generation. The MLX-Gen 0.38.0 capability probe remains the runtime admission gate; actual inventory response from the running Backend, activation, generation/editing and asset lifecycle remain unverified.

---

## 2026-11-19 — Unified local-model validation follow-up (corrections committed; rerun pending)

- Developer-reported initial focused Backend suite: 85/86 tests passed; the single failure was a macOS lexical path comparison (/var vs /private/var). The regression now compares canonical resolved paths.
- Fixed the new reconciliation module's import separator and removed the obsolete standalone image-model section from Downloaded Models.
- Correction commits: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7, 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6, a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53.
- The focused Flutter test passed 10/10 before the final cleanup. Ruff and formatter remain failing from the supplied run; post-correction validation is pending. Real FLUX runtime activation/generation/editing remains unverified. See docs/history/VALIDATION_LOG.md.

## 2026-11-19 — Chat Add Model image-inventory refresh regression PASS

- Add Model now refreshes the downloaded local image-generation inventory before opening the picker, avoiding a stale image-model list.
- Developer-local focused Widget suite passed **12/12 tests** on `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`; the regression verifies that a refreshed FLUX-like folder model is visible under Image generation & editing.
- This is a focused UI/inventory handoff PASS only. Actual FLUX folder discovery by the running Backend, MLX-Gen capability activation, generation/editing and asset lifecycle remain unverified. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Focused Chat model/provider Flutter regression PASS

- Developer-local four-target Flutter suite passed **93/93 tests** on `7e1791e6787eae9843f3aa75110c55ba76a46b29`: Agent Home Provider selection, ChatModelRouter, Vision Provider picker and NativeInferenceService.
- This closes the focused Chat/provider regression gate only. Scoped analyzer reported 27 info-level lints with no errors/warnings; Dart formatter check reported six files needing formatting. Full Desktop suite, macOS build/visual QA and real MLX-Gen/FLUX activation, generation/editing and asset lifecycle remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Local image-folder Backend regression validation PASS

- Developer-local focused Backend validation passed on `main`: 22/22 tests across `test_local_image_folder`, `test_image_generation_mlx` and `test_image_generation_api`; targeted `compileall` completed without errors and targeted Ruff returned `All checks passed!`.
- This closes the focused Backend regression gate only. Flutter tests/format/analyzer, managed MLX-Gen capability probe, real FLUX activation/generation/editing and asset lifecycle acceptance remain pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Manually managed MLX image-folder activation (SOURCE COMMITTED; VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now lists eligible direct-child model folders copied into managed model storage, alongside completed Hugging Face image packages.
- Backend validates the folder identity under the canonical model root, a JSON-object `config.json`, non-empty safetensors weights and a pinned MLX-Gen text-to-image capability probe. Generate and Edit revalidate inventory fingerprints; existing Hugging Face activation is unchanged.
- Discovery and activation are read-only. This is MLX-Gen-compatible folder support, not universal runtime support for arbitrary formats. GGUF Chat Provider admission remains separate.
- ADR-089 and domain contracts: `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.
- Source implementation and regression commits are listed in `docs/history/VALIDATION_LOG.md`. Local validation and real Apple Silicon FLUX activation/generation/editing remain pending.

## 2026-11-19 — Manually copied model-folder discovery (SOURCE COMMITTED; VALIDATION PENDING)

- The managed local-model inventory now returns direct child folders under the configured model root separately from digest-verified imported packages. Downloaded Models displays them as **Folder detected · runtime not verified**, with a refresh control.
- Discovery is read-only: it does not import, hash, move, modify, activate or enable generation. Symlinks are not followed; scans are capped at 20,000 regular files. See ADR-088 and `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`.
- Source commits: Backend/API `11ffc6ee21d20eb1158695a4271aeeec20334b4d`; Desktop `f99fc8406e37608080001906e9387dfe45f9a9b7` and `572f9d7ac1ece9526f652d734d65757eae782fbb`; focused regressions `76a5a8f239347f5a20ad4d641106a7f6e09b490e` and `1802b6bd9f950056154885eff90cf99e12ac4ca5`.
- Developer-local validation and actual FLUX folder visibility are pending; no PASS is claimed.

---

## 2026-11-19 — Local model ZIP diagnostics expanded (SOURCE COMMITTED; VALIDATION PENDING)

- Desktop ZIP preflight now uses non-quiet `unzip -t` and surfaces stdout/stderr, exit code and archive size on failure. Failed archives remain blocked before Backend upload.
- Source commit: `00eb51aa9d0bbe704fa06e21d277a601469ddc03`. Local validation and real FLUX folder import remain pending.

---

## 2026-11-19 — Local model ZIP diagnostic validation

- Developer-local validation: Backend focused package tests **8 passed**; targeted Python `compileall` completed cleanly; Desktop focused native-inference and macOS permission tests **78 passed**.
- Scoped Flutter analyzer: **0 errors, 0 warnings, 2 info-level lints** in `native_inference_screen.dart`. These are informational, not analyzer errors.
- ZIP diagnostics implementation and regression are locally validated at focused-test level. Actual import of the user's external-volume FLUX folder, source-preservation check, inventory verification and runtime activation remain unverified. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-19 — Local model ZIP diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The macOS folder-import path now integrity-tests each generated ZIP with `/usr/bin/unzip -tqq` before upload, preventing locally corrupt archives from consuming the Backend upload/extraction path.
- Backend error mapping distinguishes invalid ZIP input from corruption discovered after ZIP recognition. Regression coverage was added for a corrupted compressed payload.
- Commits: Desktop `611613e6f9cba8464e6495f8768704b63d6370ee`; Backend `db652ff4dc2004b95abf5b51cd4398031b3d6710`; test `111cbec174e93ee0ed87611cfde842bbb71e6b1e`. Local tests/formatting/analyzer and actual FLUX import remain pending; no PASS is claimed.

---

## 2026-11-19 — Bound macOS sandbox access for local model import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the generic local-model staging boundary: Desktop now obtains a short-lived security-scoped grant from a native macOS folder panel for the exact configured managed model root before creating the temporary ZIP. The scope remains active through `ditto`, Backend upload and temporary archive cleanup, then is released; outstanding grants are released on app termination.
- App Sandbox remains enabled. Debug and Release declare user-selected read/write access; no Full Disk Access or persistent bookmark is introduced. Backend import validation and package/runtime contracts are unchanged.
- Implementation commits: `029b58e45f78aa83078c23d944e671bbd8847c0c`, `74986939dceefb2a2fcd7a427eba19946bcda345`, `ed36a4391599ba3d8f441be25391ddabdad551e7`, `8d7b0d6eb6443322e52cd9ccf7112ad7322ac8d3`, `551780692c35a4728bfe171a61030a681af09447`, `57dd5d172faf6ab241bf9a4a834fea97fe97dadf`; regression commits: `d76f69a3199140bfc15c230ebc269916a6e1af3c`, `789c68e8c5ab80219fcb37caa570d3daaffe1784`, `3b3527a851812889de8e92c2bbcb8445d79f2515`, `3c56b95d9429bcf39471a380b7ff563f14a6d280`, `6aa108d0bfb36952dd01e78e5f5add7ef61dff0a`, `1ff4079e63536a640bc78a16b5493157fd6f08a6`.
- Flutter/macOS build, focused tests, analyzer/formatter and actual external-volume import have not yet been run locally. No end-to-end import PASS is claimed. Details: ADR-087, Desktop local AI setup contract and local model lifecycle protocol.

## 2026-11-19 — Generic local model import focused validation (PARTIAL PASS)

- Backend focused importer/API suite: **7 passed**; targeted Python compileall completed without errors (developer-reported).
- Desktop focused native-inference service suite: **72 passed**. Scoped analyzer has **0 errors and 0 warnings**, with 29 info-level lints (developer-reported).
- Formatter dry-run still flags three Dart files; Backend Ruff reports 24 findings. Neither check is marked PASS.
- Picker API correction: `4f15ee09f7737eee9eec3550e88341654a0b9afa`. Backend path canonicalization correction: `3cd73baee8fc93a42776594cd043b1ae8740d1f1`.
- macOS visual QA and actual local file/folder import remain pending. Generic packages are storage-imported, not universally runtime-enabled. See the local model lifecycle protocol, Desktop setup contract and Validation Log.
## 2026-11-19 — Generic local model import in Downloaded Models (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- **Load model from this computer** moved from Model Storage to Downloaded Models and now accepts a local model file or directory, packaged and streamed to managed storage without moving/deleting the source.
- Backend stores generic packages under `models/local-packages/<content-derived-id>/`, validates ZIP paths/types/size bounds, hashes every file and publishes a completion marker last. Generic packages remain non-runnable by default.
- Nested GGUF artifacts are exposed as Chat candidates only after GGUF parser inspection. Other formats require a compatible runtime adapter before execution.
- Source implementation and focused Backend tests are committed on `main`; developer-local Backend/Flutter validation, formatter/analyzer and macOS visual QA are pending. See `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md` and `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.

---
## 2026-11-19 — Selected Chat model-chip spacing refinement

- Increased the gap above the selected-model rail by 6 logical pixels (top padding 8 → 14 px); the rail remains below/outside the glass Composer frame.
- Added a focused geometry assertion for the 14 px minimum gap. Local formatter, focused test, scoped analyzer and macOS visual QA are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Chat model chip hover regression compile correction

- Replaced unavailable `WidgetTester.sendMouseMove` calls with a mouse `TestGesture`; changed the hover close icon to `MyAgentTokens.textSecondary` after specialty neon styling was removed.
- Source: `7cdb6678ace52e1d42476bc74ceda104c45cba57`; test: `9b0846fdc08f1cd0ab383499366b287536407420`. Local validation pending.

## 2026-11-19 — Selected Chat model chip visual refinement

- Selected-model chips now use a 12 px corner radius, the same `MyAgentTokens.glassFrame` fill as the Composer, a neutral glass border and secondary text for the task-role label. Specialty neon and chip shadows are removed; the hover-only remove overlay is unchanged.
- Implementation: `8e47220f2f0e8291d18e54f4780c67102ef9bf34`; Widget regression: `59d614d59787b8a5d9707cf6816f8a0015af8423`.
- Local formatter, focused test, scoped analyzer and macOS visual QA pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Selected Chat model chip presentation

- Selected-model Composer chips show no specialty icon; model name and task-role/specialty text remain. The remove action is still a hover-only upper-right overlay.
- Implementation: `1d3371e1b63b1c7b6e195e78d319b4b1cfe53433`; regression test: `1793e928eb3cca5e41e7b3edb2de2f5c6a9e2f51`.
- Local focused test, formatter, analyzer and macOS visual QA are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Show Chat model-chip close action only on hover
- Source commit: `8b2e9b54459e0e38df4133f52c6ad834cd8d3cd6`; regression test commit: `650f200f077175dea94baf8a7280a4be8454f76c`.

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Place selected Chat model chips below the glass Composer frame

- Moved the selected-model rail to a sibling immediately below the glass Composer frame. Chips remain wrapped, specialty-coloured, accessible and removable.
- Prompt input, operational controls, attachment/source previews, Provider assignment and exact task-role dispatch remain unchanged.
- Widget regression updated; local formatter, focused test, scoped analyzer and macOS visual QA are pending. No PASS is claimed; see `docs/history/VALIDATION_LOG.md`.
## 2026-11-18 — Remove task-selection guidance beneath the Chat prompt

- Removed the redundant sentence `Select one model per task type to keep routing unambiguous.` from the Chat Composer, including its conditional empty-selection presentation. The black prompt inset, selected-model chips, Add Model action, explicit task-role assignment and routing behavior are unchanged.
- Updated the focused Agent Home Provider-selector Widget regression to require that the sentence is absent.
- Source commit: `3be3bdbfb6a770934bc2e801324c56e7ad54075c`; test commit: `b1c6ffaca66da7c1f23acf8bd6cbe5aaa553d363`.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Enable semantics tree for Chat chip accessibility test (LOCAL REVALIDATION PENDING)

- Developer-reported rerun failed at the accessible-label finder after the previous text assertion was corrected. The production `ChatModelChip` already declares an explicit `Semantics` label; the test had not enabled Flutter's semantics tree.
- Enabled semantics in the focused Widget test and registered handle disposal, retaining the accessibility assertion. Test-only commit: `a5cabfba572d2b56d35e7a00c965a78b8a6e4af0`. Local formatter, focused test and analyzer rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Vision selected-model chip Widget assertion correction (LOCAL REVALIDATION PENDING)

- Developer-reported focused Flutter test failed because a global `Image understanding` text finder matched three widgets. Replaced the ambiguous count assertion with keyed `ChatModelChip` field assertions for the selected Vision Provider; production UI and routing are unchanged.
- Test-only commit: `54eb52a183d9a93c4826fad81326af583ae65b3d`. Local formatter, focused test and scoped analyzer rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Repair Desktop Chat source corruption (LOCAL VALIDATION PENDING)

- Repaired duplicated widget declarations and malformed regular expressions in `desktop/lib/main.dart` by restoring the last known-good source snapshot and reapplying the intended concise GGUF model-label helper.
- GGUF display names now use the configured main-model path and normalize names such as `Gemma 3 4B`; routing remains unchanged. Local Flutter validation remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Concise selected Chat model chips (LOCAL VALIDATION PENDING)

- Selected-model chips show a normalized model name and its assigned specialty only. GGUF labels use the configured main-model filename where available; repository identifiers, quantization/instruction tags, artifact/projector filenames and generic selected/availability text are omitted.
- Provider identity, task-role assignments and dispatch are unchanged. Focused Widget coverage is committed; local formatter, test, analyzer and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat Composer glass-frame guidance removal (LOCAL VALIDATION PENDING)

- Removed the sentence “Text, image understanding and image creation use their assigned models.” from the glass Composer frame. Selected model chips, role labels and routing behavior are unchanged; the no-selection guidance remains available when no model is assigned.
- Updated the focused Provider-selector Widget regression to assert the sentence is absent. Local Flutter validation, formatter/analyzer and macOS visual QA remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat specialty picker scroll target correction (LOCAL REVALIDATION PENDING)

- Developer-reported rerun exposed that the active Provider-results `ListView` lacked the `chat-model-picker-list` key used by the Widget test to scroll to Vision candidates. Added the stable key to the Provider specialty list; no runtime selection/routing behavior changed.
- Source commit: `8b254b28ad372e622e870238b5349b846c5143c3`. Focused local rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat specialty multi-capability test follow-up (LOCAL REVALIDATION PENDING)

- Latest developer test run exposed a stale assertion expecting a multi-capability Provider to appear twice in one specialty page. The redesigned picker mounts only the active specialty; test now navigates Text → Coding → Text and asserts the Provider in each page.
- Test-only commit: `7c43932a7e50781dce7b1f8f6f7ad2e45860ae85`. No Production behavior changed. Rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Add Model image-selection Widget test follow-up (LOCAL REVALIDATION PENDING)

- Developer-reported focused Flutter run found two test-only issues: an ambiguous specialty-label finder and an unbounded `pumpAndSettle()` timeout.
- Corrected the finder to target the sidebar subtree and changed the image-selection test to bounded transition pumps. No production behavior changed.
- Test commits: `11c4d42c3bc6e14db917d7c36ffb6ff86d52701b`, `ee64cf639b52eca6135b28566cb84f65318f77df`. Rerun pending; details in `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat image-generation model selection moved into Add Model (LOCAL VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now lists downloaded local image-generation models and selects the exact model revision for the active conversation.
- Removed the image-model dropdown and No image model hint from the Composer. Generate/Edit remains gated on explicit selection; Image understanding remains a separate Vision Provider assignment.
- Added focused Widget regression coverage. Source/test commit SHAs, commands and pending local validation: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat Composer action-row placement (LOCAL VALIDATION PENDING)

- The complete Chat operational control row now sits inside the black prompt inset beneath the text field; selected-model chips and attachment/source metadata remain outside it in the glass frame.
- Existing callbacks, model routing and task lifecycle are unchanged. A compact-width Widget regression was added; Flutter test, formatter, analyzer and macOS visual QA are pending.
- Exact scope and validation status: `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`, `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md`, `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF text inference invocation fix (LOCAL VALIDATION PENDING)

- Root cause of the reported `LLAMA_CPP_EXIT_1`: the Backend passed `--no-conversation`, which the bundled llama.cpp build `b11669-620d2225c` rejects. Direct execution of the same Gemma GGUF with `--single-turn` succeeded and exited 0.
- Backend source now uses `--single-turn`; a focused regression assertion was updated. Local Backend tests and Chat E2E rerun remain pending. Details: `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Specialty sidebar first local validation (FAIL; fixes committed, rerun pending)

- Developer-reported focused Flutter run on `72ea61451` failed in the Provider specialty Widget test due to ListTile ink-effect assertions and a duplicate text finder matching both the sidebar label and results heading.
- Fixed the candidate row Material surface and scoped the Widget finder to the sidebar. Simplified the shared sidebar separator callback.
- Follow-up commits: `0ba48d633a41e10ec0790dce5006a3746b56865c`, `959d6373ee88a81d05ed20947e7743da678ab038`, `2519e7c9d4977ea5ba9133d05e8cee7c1582ad51`.
- Formatter dry-run passed after local formatting (0 changed). The first scoped analyzer run reported three infos; the Provider-panel curly-brace findings still require fresh verification.
- **Post-fix tests, analyzer and macOS visual QA remain pending.** See `docs/history/VALIDATION_LOG.md`; no PASS is claimed.

## 2026-11-18 — Specialty picker redesign (LOCAL VALIDATION PENDING)

- Replaced the horizontal specialty TabBars in Chat model selection and Settings → Providers → Add Local AI Providers with a shared vertical sidebar styled from the MYAGENT design-system tokens.
- Both dialogs now use a wider responsive layout (up to 1040 logical pixels) with a fixed specialty rail and an independently scrollable model-results pane. Candidate counts, specialty filtering, search, task-role assignment and manual GGUF selection are retained.
- Widget tests now cover sidebar switching, specialty isolation, removal of TabBar and the widened dialogs. Source/test commit SHAs and validation scope: `docs/history/VALIDATION_LOG.md`.
- **Local Flutter tests, formatter, analyzer and macOS visual acceptance are pending.** The earlier TabBar test PASS does not validate this redesign.

## 2026-11-18 — Provider specialty TabBar focused validation PASS

- Developer-reported local test on pulled revision `9b6cfdb4d`: `flutter test test/screens/provider_panel_dynamic_test.dart` passed **9/9**.
- Scoped Dart formatter check passed after formatting the test file; final formatter run reported **0 changed**.
- Scoped analyzer for `lib/screens/provider_panel.dart` and `test/screens/provider_panel_dynamic_test.dart` reported **No issues found**.
- This closes the focused Provider-panel Widget, formatter and analyzer gates only; full Desktop suite, visual QA and real local inference remain separate. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty test lazy-list correction

- Developer-reported Provider Widget rerun failed because the Dolphin3 Text row was outside the `ListView` viewport and therefore not mounted for immediate finder lookup. This is separate from the earlier inactive-TabBarView issue.
- Test-only correction: scroll the Text list to Dolphin3 before asserting, and scope Vision scrolling to the Vision list. Commit `de1f5efa40dab29bc30e1d7cc316a917cf3473f5`. Focused local test, formatter and analyzer are pending; see Validation Log.

## 2026-11-18 — Provider specialty test placement re-reviewed

- Re-fetched the committed Widget test after the first correction and found the Text assertion block was still absent before the tab switch. Corrected the source; both Text assertions now execute while Text is the active `TabBarView` page.
- Latest test commit: `fb92614cf10ab8d33cd81bd1acb111eb25e9c3ad`. Focused local rerun, formatter and analyzer remain pending. See Validation Log.

## 2026-11-18 — Provider specialty test assertion placement correction

- Developer-reported rerun on `041fb508c` failed because Text candidate keys were still asserted after switching to Vision. The previous follow-up changed the comment but not the assertion placement.
- Corrected test-only commit: `6d47c7d630b88aee15bf4a39d3b70b6d399189f5`; Text rows are now checked before the tab switch. Focused rerun, formatter and analyzer are pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty Widget active-page assertion follow-up

- Developer-reported rerun confirmed the Vision tab can now be opened, but the test incorrectly expected Text candidate rows to remain mounted in the inactive `TabBarView` page. Moved Text assertions before the tab switch; Vision assertions remain after the switch.
- Test-only commit: `aadf08077d8f66c63a43f3b83cf9d543c8797abf`. Provider-panel rerun, formatter and analyzer pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider specialty-tab test follow-up

- Developer-reported focused local results on pulled `main` revision `53a9d504f`: ProviderDefinitionService **19 tests PASS**, Chat model router **6 tests PASS**; Provider-panel specialty grouping test **FAIL** because the test tapped the horizontally off-screen Vision tab.
- Updated the Widget test to scroll the Vision tab into view before tapping. Provider-panel rerun, formatter and analyzer remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider service parse and Chat specialty viewport fixes

## 2026-11-18 — ProviderDefinitionService parse correction follow-up

- Removed the remaining duplicate method block that was still located after the class closing brace. The earlier cleanup was incomplete; the developer-reported test output demonstrated that static methods were still parsed at top level.
- Source fix: b8cdb70d6d0aff9ba754c7cd6fd398adff8e17d3. Local focused revalidation, formatting and analyzer remain pending. See `docs/history/VALIDATION_LOG.md`.


- Corrected a malformed duplicate fragment after the ProviderDefinitionService class terminator, which caused Dart compilation to fail.
- Made Chat specialty-tab pages vertically scrollable after the focused Widget test reported a 7 px RenderFlex overflow.
- Fixes are committed on `main`; local Flutter revalidation, formatting, analyzer and macOS visual QA are pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF projector pairing requires same model family

- Fixed a cross-family pairing defect in Add Local AI Providers: package membership alone no longer attaches an mmproj to a main GGUF. The main model and projector filenames must identify the same family; adjacent fallback follows the same rule.
- Added regression coverage for Dolphin3 and Qwen3.8 artifacts sharing one package association. Local Flutter validation and formatter/analyzer remain pending. Evidence: docs/history/VALIDATION_LOG.md.

## 2026-11-18 — Settings local Provider picker grouped by specialty

- Settings → Providers → Add Local AI Providers now shares Chat's canonical specialty taxonomy and model grouping, with search.
- GGUF main-model weights and their compatible `mmproj` are presented as one Provider family; the projector is not a standalone Provider choice. Text and Vision specialty rows reflect the Provider's declared capabilities.
- Implementation and Widget regression are committed on `feature/provider-specialty-grouped-local-picker`; local Flutter validation, formatter/analyzer and macOS visual QA remain pending.
- Details: `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`; evidence status: `docs/history/VALIDATION_LOG.md`.

- The Add Local AI Providers dialog now reinforces that projector pairing is scoped to its compatible GGUF main model and does not couple the Chat roles; a Widget regression covers this copy. Local validation remains pending.

## 2026-11-18 — Chat Provider role independence clarified in UI

- The Add models to Chat dialog now explicitly explains that Text and Image understanding are independent Provider assignments and may use different model families.
- GGUF compatibility pairing remains local to a Vision Provider's own main model plus its compatible `mmproj`; it does not couple the Text and Vision roles.
- Added a focused Widget regression for the guidance. Local Flutter test/analyzer/formatter and macOS visual QA are pending; no PASS is claimed.

## 2026-11-18 — GGUF focused Desktop and Backend validation PASS

- Developer-reported focused Flutter validation passed **103 tests** on `main` revision `0b8b48dc2`; the five Provider, artifact-policy, inference-service and Chat-router targets all loaded and passed.
- Developer-reported focused Backend validation passed **15 tests** on pulled `main` revision `aff3945b3`: `tests/test_gguf_vision_inference.py` plus `NativeInferenceGGUFVisionApiTests`. One non-failing AnyIO `PytestRemovedIn10Warning` was emitted.
- These results close the reported focused Desktop/Backend regression suites only. Full suites, analyzer/formatter, real GGUF image inference, packaged runtime verification and macOS visual QA remain open. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF request-scope focused Flutter validation PASS

- Developer-reported local macOS run after pulling `main` revision `0b8b48dc2`: the focused Provider panel, Provider definition, GGUF artifact policy, native inference service and Chat model router test targets all passed (**103 tests**).
- This confirms the `mmprojPath` compile regression is resolved for the tested suite. Backend revalidation, full Desktop suite, analyzer/formatter, real image inference and visual QA are not implied. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF request scope compile correction (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

- Removed an out-of-scope `mmprojPath` reference from text-only GGUF request construction; Vision requests retain the selected `mmproj_path`.
- User-reported Flutter run on the preceding revision failed at Dart compilation. Revalidation after the correction is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Independent Chat Vision Provider and explicit projector selection (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Chat `text` and `vision` roles remain independent: the text Provider can be Gemma while the vision Provider uses a different main GGUF and its own selected `mmproj_path`.
- Multiple projectors in a package are independently selectable when one or more main GGUF candidates are inventoried; if multiple main models exist, Desktop asks the user to select the compatible one. Each projector/model pair creates a distinct Provider; Desktop preserves the exact projector path and passes it through Chat dispatch. Backend validates that exact package-scoped file and does not silently substitute another projector.
- Legacy Providers without an explicit projector retain conservative unique-projector discovery. Projectors remain auxiliary files, never standalone Providers.
- Added regression coverage across Provider creation/listing, picker selection, Chat request payload and Backend projector resolution. Local revalidation is pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Provider picker unified scroll surface (SOURCE COMMITTED; VALIDATION PENDING)

- The Add Local AI Providers dialog now places Ollama models, managed Vision projectors, downloaded GGUF models and manual GGUF selection in one scrollable list. Its Widget regression scrolls to off-screen projector rows before asserting and selecting them. Focused Flutter revalidation remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Managed mmproj selection in Provider settings (SOURCE COMMITTED; VALIDATION PENDING)

- Settings → Providers → Add Local AI Providers now presents discovered `mmproj` files in a dedicated Vision projectors section. Only a projector that is the unique adjacent sidecar for exactly one main GGUF is selectable; selection creates the main model Provider and stores the projector separately in `configuration.mmproj_path`. Unpaired/ambiguous projectors are visible but disabled, and projectors are never standalone Providers.
- Desktop GGUF artifact classification now recognizes `mmproj` anywhere in the basename, matching Backend recursive inventory behavior, including non-delimited names such as `visionmmprojf16.gguf`.
- Added focused Widget regression coverage. Local Flutter tests, analyzer, formatter and macOS visual QA remain pending; no PASS is claimed. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Managed GGUF projector inventory validation

- The focused Backend `ManagedGGUFModelInventoryTests` suite passed locally on macOS: **3 passed, 1 AnyIO pytest deprecation warning**. Evidence is developer-reported and recorded in `docs/history/VALIDATION_LOG.md`.
- Scope is limited to the managed GGUF inventory test class; full Backend validation and Desktop/Flutter validation and visual QA are not implied.

## 2026-11-18 — Projector inventory test portability follow-up

- Developer's first local run of `ManagedGGUFModelInventoryTests`: **2 passed, 1 failed** because the test compared a macOS-resolved artifact path with an unresolved temporary root. The test now resolves both paths before calling `relative_to`; production behavior is unchanged.
- Test-only correction: `f18f1c43bbe0d8ed3b141cd1c631423afbd17f0b`. Focused local revalidation is pending; the batch remains unvalidated.

## 2026-11-17 — Local AI Setup downloaded projector visibility (SOURCE COMMITTED; VALIDATION PENDING)


## 2026-11-17 — Discover all managed mmproj sidecars

- Backend projector inventory now scans the managed model directory recursively instead of relying on completed package manifests. Loose root-level files, nested files, and projectors in incomplete/unmanifested package folders are included when their regular `.gguf` filename identifies `mmproj`/`projector`.
- Completed manifests provide optional parent-model associations only. Projectors remain separate, non-runnable inventory items; symlinks and paths outside the managed root remain excluded.
- Added regression coverage for root-level, nested, unmanifested/incomplete and non-delimited `mmproj` filenames. Local backend test execution is pending; no PASS is claimed.

- Completed GGUF package inventory now exposes verified `mmproj` sidecars separately from runnable main models. Downloaded Models displays each sidecar as an informational Vision projector card associated with the model(s) in its package.
- Projector cards are explicitly non-runnable and have no Add to chat action. Main GGUF inventory and Provider/Vision sidecar contracts remain unchanged.
- Backend and Desktop regression source is committed; local tests/analyzer/formatter and macOS visual QA remain pending. See `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Picker test compilation follow-up (REVALIDATION PENDING)

## 2026-11-17 — Picker test compilation follow-up (REVALIDATION PENDING)

- Third local focused-suite attempt failed to compile the picker test due to a duplicate `pickerList` declaration in one scope. Reused the existing finder; test-only commit: `7fc62797aea67b29910312860a2935757afe5092`.
- Pull and rerun the focused suite before treating this batch as validated.

## 2026-11-17 — Model-picker speech-section test follow-up (REVALIDATION PENDING)

## 2026-11-17 — Model-picker speech-section test follow-up (REVALIDATION PENDING)

- The second developer-run focused suite again reported 43 passes and one failure, this time because a fixed drag did not reveal the lazy-list Speech to text entry in the reopened picker.
- Updated the test to use `scrollUntilVisible` for the speech entries; test-only commit: `e6aef3be82b0367be388dc83bc7f9324a2dfc9d2`. Rerun locally before validation is considered complete.

## 2026-11-17 — Task-role picker test follow-up (LOCAL REVALIDATION PENDING)

## 2026-11-17 — Task-role picker test follow-up (LOCAL REVALIDATION PENDING)

- The first developer-run focused suite after the task-role/image Composer changes reported 43 passing tests and one picker Widget-test failure. The failing test attempted to locate a Vision row before scrolling the lazy specialty list.
- Updated the test to scroll before locating the row; test-only commit: `7eb2a085f9808f8822b5b5b112fa0ab9f9e0cd25`. Rerun the focused suite locally before treating this as validated. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Task-role routing final review refinements (SOURCE COMMITTED; VALIDATION PENDING)

- Provider refresh now prunes task-role assignments against the actual executable text/vision router, including local-only vision and GGUF projector requirements. Conversation switches reset role assignments and selected image/source state.
- The selected Provider set is derived from the task-role map; Composer chips expose assigned role labels, and image generation is enabled only while its exact selected model remains in the downloaded inventory.
- Latest source commit: `0026412658cd661ad03e717ec8bf041753076f80`. Latest router test: `1e31a7a55fdcce3bfac59e37fbba456a63c907c7`; latest selection/router widget commit: `46a9a8146c1876a3d02aba056ae7d7322964de83`; latest image Composer test: `a26b5d0db20f2db372a508e2df78a12ccdac5cb1`. Local validation and formatter execution remain pending; see Validation Log.

## 2026-11-17 — ADR-085 task-role Chat routing and image generation controls (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Ordinary Chat now stores explicit `text` and `vision` task-role Provider assignments instead of one globally active Provider. One exact Provider is assigned per role; the same Provider may fill both. Text and image attachments route to their matching roles without fan-out.
- The ordinary Chat Composer now exposes the existing exact local image-generation model inventory and Generate/Edit actions, plus saved-image reuse and progress/source controls. This is the existing local Native Inference + Chat Asset path, not a text Provider route.
- Source, task-router regression and Composer-control tests are committed on `main`. Local Flutter tests/analyzer and macOS visual QA are pending; no PASS is claimed. The two Provider-panel files still require actual Dart formatter execution. See `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`, `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Provider panel analyzer/formatter feedback (CLEANUP PENDING)

- Developer-reported scoped analyzer output: 22 diagnostics (4 warnings, 18 infos; no errors shown), including unused declarations in `lib/main.dart`. The targeted formatter dry run reports that `provider_panel.dart` and `provider_panel_dynamic_test.dart` need formatting.
- These checks are not clean; no formatter PASS is claimed. The previously recorded 28/28 focused regression suite remains the latest test evidence. Follow-up cleanup and local reruns are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Provider panel GGUF Widget test fixture follow-up (REVALIDATION PENDING)

- Corrected the GGUF sidecar Provider-panel Widget fixture to avoid asynchronous filesystem operations inside the `testWidgets` FakeAsync zone and to use bounded frame pumps.
- Test-only commit: `26752f79ea58dce86fa97a478d385f0975125801`. No Production behavior changed. The developer's interrupted run is recorded as incomplete; the suspected cause is not yet confirmed.
- Re-run the isolated Provider-panel test and the four-file focused suite. See `docs/history/VALIDATION_LOG.md`; no PASS is claimed.
## 2026-11-17 — Chat vision test feedback follow-up (TEST FIXES COMMITTED; REVALIDATION PENDING)

- Corrected two brittle test expectations found by the developer's first local focused run: isolate the no-projector GGUF registration test from machine-specific adjacent files, and scope the Vision label assertion to the selected-model rail.
- Test commits: `20d7d49305dde57e2b6fa221d71c81a9353cd157`, `be77a7768aeddbb540fca063296903d489f764e1`. No implementation behavior changed. Local rerun remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Chat vision capability and separate GGUF projector presentation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Removed the Local Image Mode Composer toggle. Image understanding is enabled by selecting a local GGUF Provider with a unique adjacent `mmproj`; the existing image attachment path dispatches through the verified GGUF vision endpoint. Image generation remains separate from ordinary Chat model selection.
- The main GGUF and projector remain distinct (`model_path` and `mmproj_path`). Provider management and the `+ Add Model` picker display the projector separately, and the picker lists the main model under Vision only when the sidecar is present.
- Selected model chips now render below the dark prompt input, within the surrounding glass Composer frame.
- Source and regression tests are committed on `main` through `b1ec31287e595784da947760a88bdea1be81f7d7`; local Flutter formatter/tests/analyzer and macOS visual QA are pending. See `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`, `docs/protocols/CHAT_ATTACHMENT_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — ADR-085 multi-specialty test assertion follow-up

- The picker intentionally lists a multi-capability Provider in each matching specialty. Updated the Widget assertion accordingly after the developer run exposed the overly strict one-match expectation.
- Source/test commit: `16db089089432ed512adc3e3f6f77759c8f24683`; local revalidation pending.

## 2026-11-17 — ADR-085 picker test synchronization follow-up

- Corrected the specialty-picker Widget test to use bounded frame pumping rather than `pumpAndSettle()`, which timed out in the developer's first focused run.
- Test correction: `e81ae923ef2e00911bac0f63f49c88a2a4fc51f4`. Local rerun is pending; no test PASS is claimed.

## 2026-11-17 — ADR-085 Composer UX final source update

- Composer now clarifies that one model must be activated for the next message and exposes active chip semantics/tooltips. Latest source/test commit: `a09a535bd17c5ed3f4fd6d240e28ed4d2af389d1`.
- Local formatter, focused Flutter tests, analyzer and macOS visual QA remain pending.

## 2026-11-17 — ADR-085 final source review update

- Code-execution-only Providers are visible but cannot be selected for ordinary Chat dispatch. Vision and coding selection require the corresponding declared capability plus an existing text-chat path.
- Latest source/test revision: `501ff6f236a7083894ead827ec8c7dedaa202f98`; validation/design documentation sync: `4a37a33b920768419a19c9a8e8c0364c8e58be2e`.
- Local Flutter validation and macOS visual QA remain pending.

## 2026-11-17 — ADR-085 Chat picker source review update

- Desktop implementation is committed through `01eb3abf142f1e09c7029f15f53e38b3c7899e9b`; Provider taxonomy and design status synchronization is committed through `38a31a10860d6b2ea430b980b63073ec5aad1511`.
- Opening the picker refreshes enabled Providers; model selection remains explicit and single-target. Unsupported specialties are visible but disabled.
- Focused Flutter validation and macOS visual QA remain pending.

## 2026-11-17 — ADR-085 Chat model picker implementation

- The ordinary Chat Composer now has a source implementation for `+ Add Model`, capability-grouped specialty sections and specialty-coloured model chips.
- Selection is conversation-scoped and manual; exactly one active Provider is dispatched per message. Unsupported modalities remain unavailable. Local Flutter validation and macOS visual QA are pending.
- Contract: `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`; design: `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`.

## 2026-11-17 — ADR-085 Chat model selection contract

- Ordinary Chat model selection is moving from a single Provider dropdown to a capability-grouped `+ Add Model` picker and specialty-coloured selected-model chips.
- Multiple models may be present in one conversation, but exactly one explicitly active Provider is dispatched per message. Grouping uses canonical capability IDs; declared capabilities do not establish executable support.
- Unsupported modalities remain visible/unavailable until typed adapters and evidence exist. Contract: `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`; Desktop design: `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`. Implementation and local validation status are tracked in the roadmap and Validation Log.

## 2026-11-17 — Local GGUF Provider registration UX

- Downloaded GGUF model cards now expose **Add to chat** instead of the inert **Select** action. Registration creates an enabled local Provider definition using the exact managed model path and reports progress, duplicate/already-added state, success or failure.
- Settings → Providers and the Downloaded Models action share the same GGUF registration helper, preventing drift in Provider IDs, endpoint, request body and capabilities. Auxiliary projector sidecars and relative paths are rejected.
- Focused Flutter service/widget validation is pending; model execution and runtime readiness are not implied by Provider registration.

## 2026-11-17 — Targeted image-chat formatter gate passed

- Developer-confirmed targeted `dart format --output=none --set-exit-if-changed` on the 11 image-chat-related Dart paths: **Formatted 11 files (0 changed)** after pulling `main` to `25cf70c74`.
- The feature-scoped formatter gate is PASS; repository-wide formatting remains open and no unrelated files were formatted.
- Next validation step: review a fresh full Desktop analyzer output and scope any fixes to relevant findings. Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and complete device/end-to-end evidence.

## 2026-11-17 — Desktop image-chat formatter scope review

- Reviewed all 11 Dart paths in the existing image-chat formatter batch; their current `main` blobs are identical to formatter commit `94cf3cf13`. The prior developer-reported targeted formatter check was 11 files, 0 changes.
- `desktop/lib/main.dart` has only the four analyzer-fix edits since that formatter commit and was not part of the targeted 11-file batch. No further feature formatting patch is justified.
- The broad 118-file dry-run reported 101 files would change but did not modify files; repository-wide formatting remains open and unrelated files are not mass-formatted.
- No source files were changed in this review. Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and complete device/end-to-end evidence. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 6 Desktop post-fix revalidation update (focused PASS; device acceptance pending)

- Developer-reported `flutter analyze --no-pub` after pulling main: **110 info diagnostics, zero warnings and zero errors**. The previous three warnings are resolved; remaining informational lints are not treated as a clean analyzer result.
- Developer-reported focused Flutter image-chat/native-inference/Timeline suite: **102/102 PASS**.
- Earlier full Flutter suite remains developer-reported **603/603 PASS**; it was not rerun in this update. Formatter evidence remains scoped to the 11 targeted Dart files.
- Exact commands, tested revision and evidence provenance are recorded in `docs/history/VALIDATION_LOG.md`.
- **Batch 6 remains OPEN / NOT ACCEPTED.** Real Apple Silicon MLX execution, exact capability evidence, RAM/latency, visual quality, stability, offline/network isolation, cancellation/process cleanup and the complete ordinary-Chat text/vision/generation/edit/save/reload flow remain pending. See `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.

## 2026-11-17 — Batch 6 software validation update (Backend PASS; device acceptance pending)

- Developer-reported Backend focused Ruff 0.17.5 check across 11 image-generation, capability, asset and lifecycle files: **All checks passed!**
- Developer-reported full Backend suite: **3,233 tests passed; 11 skipped; no failures/errors** (`14.990s`).
- Developer-reported `python -m compileall -q agent api core tests`: **PASS**, no output/errors.
- Desktop developer-reported focused Flutter tests: **102/102 PASS**; full `flutter test`: **603/603 PASS**. The latest supplied analyzer output reported **114 diagnostics** (3 warnings, 111 infos; no errors in the supplied output). The 11 targeted Dart files passed the formatter check. Fixes for the three analyzer warnings are committed and await local revalidation; remaining analyzer infos and device acceptance remain open.
- Validation evidence and exact Backend commands are recorded in `docs/history/VALIDATION_LOG.md`.
- **Batch 6 remains OPEN / NOT ACCEPTED.** Real Apple Silicon MLX model execution, exact capability evidence, RAM/latency, visual quality, stability, offline/network isolation, cancellation/process cleanup and the complete ordinary-Chat text/vision/generation/edit/save/reload flow remain pending. See `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.

## 2026-11-17 — Batch 5 Unified Chat image integration (FOCUSED VALIDATION PASSED; ACCEPTANCE PENDING)

- Added a local image-mode surface to the ordinary Chat composer. The user must explicitly select one downloaded image model; no image model is auto-selected or substituted.
- Added explicit Generate/Edit task choices plus a visible Auto capability mode. Auto mode infers generation when no source image exists and source editing when an attached or saved image exists; edit/variation choice is bounded to the exact selected model's reported modes.
- Added same-conversation generated-image rendering, opaque transcript asset markers, explicit save, saved-image library listing and reuse as a later source.
- Added stage-level progress, request-scoped HTTP cancellation, Backend disconnect monitoring that cancels the exact adapter task, diagnostic error reporting and partial-success reporting if generation finishes but preview loading fails.
- Computer Use remains isolated and text-only. Existing text and image-understanding provider paths were not changed.
- Added Desktop tests: `desktop/test/chat_image_asset_service_test.dart`, `desktop/test/unified_image_chat_controls_test.dart` and `desktop/test/chat_image_task_policy_test.dart`; extended `backend/tests/test_image_generation_api.py` with disconnect-cancellation regressions.
- Main implementation commits: `42bf9666dff03cd0eaa91ed20052d4938cbd31cc`, `65ffb2449d5b6be0cad10e384646588940035822`, `d5735a22b7816ba2014d7eefae22adaae3d677fe`, `c7c7270e2b80046d2855f1b59dd9232cb1489cc6`, `67439d2d16f241e7a38807fecc05ff8e2a10afc2`, `074ae4318e128020089a355445824a6cfc79d616`, `2e0597aca3b1c9ae44b2dc45d9596e5d6558c366`, `44cc71cb3d6b8952a4127adcdd1033c4ef1817c2`, `3969040464d37be64e47b9e84fd5e6f542b1a441`, `d909d0503e4e6635c2d8edc35aa19d4d60bcec07`, `96e4809f8d5bffad6ec6aef5880d1bb586d73491`, `a4addfc41a5dcf98a93fda08b4eda915810d05ed`, `6adfcd81208f82c39f3c63fbb6725446353020e9`, `fb0c63db02d15627cfa82025d998642028948ffa`, `9b8467b32f91cfc969498d7c603ffdffd1f1ea47`, `f19c47e5d1d0ea40eb60425239883d4d031c96ff`, `c633c566c0b6bcc82c0a3ddb741a47ae090f33ab`, `b830b22a2259a6a0f6010afaa90c0a064c1101cf`, `bb1ae83457e95fc778026c6a1b6e80cff8f25305`, `ff483465a2748e4cf04a4ac3d910c2b592bf2612`, `8d11054707c14c7171eea7d37dc2c9b2281534fe`, `e24cad2b862bb94e0a724084c72cb43d3724230c`, `5ab3fe6b586f9348b814cd1d1fc82ec989efb466`, `af55b3dfee0d8e6c64b8d9c94c3d8a7eeae6b8f7`, `55a722aeec8045e47568bed23b13aa2fb3b5c9f4`, `b46724172afee4fd787186f51a11d958d153b640`, `218768e0daea92a79106ef5f579f535a3d262214`, `e2aa6c4580a43e53050abde1fed5341175bb240b`, `d305726c7a92c614f3b2d4b65993e18f8dcb0cbe`, `cad9a1d176d2691095b51eeb248e54c7f630759f`, `11f9ff1d3e328728545174dd15c57349e29f7595`, `3b59a7d2c81e5e8561b09d5ecb96112038b32238`, `5012d0c0f5a438d00424ed7732b454e98dd50f66`, `2a74d9fe40842164cc492d5c8fd234d284fa1c75`, `92e91e1d10a1f526d3532d766d039d445dc5a92f`, `e1df3f675a1544a66fd3536fa4ed00d421798612`, `d6a95aec83f6677704756da60f0f74e5d075f904`, `67492f60ada5bcdae1fe2928697170e6e3e78b68`.
- Architecture/contract/roadmap updates: `1bca48051d6b75552d8cc2bdfc6eeefe435a080e`, `de170bcbe80addb569cf2ca3930055fa573dff7c`, `1872596faa5290034bcd9dee51d636eeabf28594`, `cc6c13fda799823ff7ee42d6f0dbea489b36c48e`.
- Developer-reported focused validation: Backend **53/53** image/capability/asset tests, targeted compileall and Ruff passed; Desktop focused tests **84/84** passed. Flutter analyze reported 115 diagnostics (no errors reported), so this is not a clean analyzer pass. Final formatter/full-suite and full-range diff checks remain pending. End-to-end, real-model and packaged acceptance remain deferred to Batch 6.
## 2026-11-17 — Batch 4 local validation update

- Developer-reported focused Backend Ruff 0.17.5 check: **PASS**, all six targeted implementation/test files, zero findings (after 8c4af93fd97a5de9ab52a0dd1cd04993dc87d5d1).
- Previously reported focused Backend tests: **51/51 PASS**; focused Desktop service tests: **71/71 PASS**; targeted Backend compileall: PASS.
- Batch 4 remains **not accepted**: actual Apple Silicon image-to-image/inpainting, visual quality, explicit save/reload, cancellation/timeout, memory-pressure and offline behavior still require target-device validation. See docs/history/VALIDATION_LOG.md and docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md.

## 2026-11-17 — Batch 4 Ruff findings addressed in source; local rerun pending

- Developer installed Ruff 0.17.5 in the Backend virtual environment and ran the six-file focused lint command. The first run reported **24 findings** (13 auto-fixable), including import formatting, unnecessary UTF-8 encode arguments, deprecated asyncio timeout alias use, broad capability-resolution exception handling, intentional `ValueError` type-contract checks and a nested test context manager.
- Reviewed and updated the affected Backend adapter, capability registry, image-generation API and adapter test on `main`. Capability-resolution paths now catch `CapabilityResolutionError` rather than blind `Exception`; validation APIs retain their established `ValueError` contract with explicit `TRY004` suppressions.
- Source commits: `92454a0d039bd12f5d5aae179e7bca43e6ee5360`, `9f1b765c3148716c08c48f58a54b0a96bc6160e1`, `de2e77f1e222e33627cf1b9553ea7dfe4162370f`, `3e645f0d36faef67e53210830d4c7dcbc69d5c9b`.
- Developer-reported `git diff --check` completed without output. Ruff has **not yet been rerun** against these corrections; no lint PASS is claimed. Focused unit tests and compileall must also be rerun after pulling the new commits.
- The local `git status` output contains runtime/request data and a local Xcode scheme modification; none of these are part of the source commits. The Desktop Dart formatter diff remains unreviewed because the supplied diff command used paths relative to `backend/` instead of `../desktop/`.
- **Status:** Ruff correction committed; local lint/test revalidation pending; Batch 4 remains not accepted.

## 2026-11-17 — Batch 4 compile and Desktop service tests (developer-reported)

- Targeted Backend `compileall` completed without errors.
- Desktop `flutter test test/native_inference_service_test.dart`: **71/71 passed**.
- Ruff remains unrun because the executable is unavailable. Dart format changed two local files; review their diffs before committing to `main`.
- Batch 4 remains not accepted pending Ruff, diff review/check and real Apple Silicon image-editing/inpainting QA.

## 2026-11-17 — Batch 4 focused Backend image-editing tests passed (developer-reported)

- The five focused Backend unittest modules for MLX-Gen image generation/editing, image-edit API, multimodal capability registry and Chat assets now pass: **51/51**.
- Duplicate empty capability-profile registration was corrected on `main` in commit `342f8e6a2a768bdc50cbc7ac7c519bcb15ec9957`.
- Batch 4 remains **not accepted**: compile/static checks, Flutter/Desktop tests, real Apple Silicon image-to-image and inpainting, visual QA and save/reload checks remain pending.
- See `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 3 Local AI Setup image model UI source committed (LOCAL VALIDATION PENDING)

- The visible Local AI Setup screen now includes Hugging Face text-to-image discovery, pinned MLX package file review/download, downloaded image-model inventory and exact revision activation.
- The implementation reuses the existing package task/downloader and managed model store. Activation remains `declared`; only a successful real generation can verify capability.
- Backend and Desktop regression source has been added, but local execution/formatting and real Apple Silicon runtime validation remain pending. Unified Chat generation controls and end-to-end asset save remain open.
- See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 2 Image Asset Management focused Backend validation passed

- Developer pulled through `638558906ec72f9387af027c6f849601a1210cdd` and reran the three focused Backend unittest modules: **51/51 passed**.
- Targeted `compileall` and the full-range `git diff --check` from the developer's command output also completed without errors.
- Local Git reports `main...origin/main`; pre-existing runtime data and Xcode scheme modifications remain local and were not included in commits.
- **Batch 2 focused Backend validation: PASS (developer-reported).** This does not imply Desktop/UI or full end-to-end acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 2 empty-inventory follow-up committed; local revalidation pending

- Developer-reported rerun after the macOS path correction: 49/50 focused tests passed. The remaining error occurred because `list_saved()` treated a valid app-state root with no `assets/` child as a storage configuration failure.
- Follow-up: inventory now validates the app-state root and returns an empty list when the assets child is not yet created; it does not create the directory. Added a regression for the no-create behavior.
- Commits: `25a8154df4f2eaf6d216ccb7d6a39a7d3e8e2dc2`, `eec6750147a137089473cb89cf9d6f01ab7f468f`.
- Batch 2 remains **not accepted** pending a fresh local rerun of the focused tests, compileall and full-range diff-check. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Batch 2 macOS storage-root correction committed; revalidation pending

- Developer-reported first focused run: 49 tests, 39 passed and 10 failed/errored. Failures shared an over-strict resolved-path comparison that rejected valid macOS paths with symlinked ancestors.
- Corrected `ChatAssetManager` to reject a symlink at the configured app-state root while allowing a legitimate canonicalized parent path; added a regression test. Fix commits: `d02ed72b85fc25bd466500c31abb775bc80ebd3e`, `3809cddd752def84f8d709892c1f918c2604f54f`.
- Batch 2 remains **not accepted** until the developer reruns the focused suite, compileall and full-range diff-check. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Multimodal Chat Batch 2 Asset Management source committed (local validation pending)

- Added the dedicated Backend `ChatAssetManager` and authenticated local API, isolated from Computer Use's `VisualEvidenceStore`.
- Transient JPEG/PNG/WebP assets use opaque IDs bound to exact request/conversation identity, one-frame bounded Pillow decoding using shared 4 MiB / 8192-axis / 4,194,304-pixel limits, 64-entry / 16 MiB aggregate memory limits and 15-minute TTL.
- User inputs and generated results remain transient by default. Only internally marked generated outputs can be persisted, and only after explicit authenticated Desktop save; durable output uses a private app-state directory, atomic publication, SHA-256 integrity and 256-entry / 512 MiB quotas. Saved assets remain until explicit deletion.
- Added source lineage, request-scoped `clear_request` wired into AgentContainer terminal cleanup, symlink/traversal protection, partial-write/staging cleanup, local list/metadata/content/save/delete endpoints and app expiry/shutdown cleanup.
- Existing GGUF/Ollama inference requests still use their legacy Base64 payloads; Flutter integration and generation/editing runtimes are not part of this batch. Computer Use remains text-only.- Main source commits: manager `085247255d33bd964100d67c28d123b6bf0f2216`, API `29270417812142767e7c79bffbaa8dbf62400b65`, AgentContainer terminal cleanup `3bac137fa5002b2bc5314e5245265af6a342bcc0`; regression tests `a07b5df7d56e578e5f6325e9dfdd91b8acf84056`, `e655bb13dac10cb39e763cc3dbee2aecbb12eafe`, `f377be3425a99eee5605c957cc0967292940941a`.
- Focused manager/API/lifecycle tests are committed but developer-local tests, compileall and diff-check are pending; no PASS is claimed. See ADR-084, `docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md`, `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Multimodal Chat Batch 1 focused validation and whitespace check confirmed

- Accepted ADR-083: local-only execution, manual exact model/runtime selection and highest-quality target; remote execution, automatic routing, substitution and fallback are prohibited.
- Added Backend typed capability evidence/profile/selection contracts and a deterministic registry. Only verified capability evidence for the exact selected local model/runtime and immutable artifact fingerprints can be admitted.
- Existing Local GGUF/Ollama text and image-understanding paths are retained. No accepted local image-generation or image-editing runtime was found in the reviewed source; both remain unavailable.
- Added `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md` and `docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md`. Batch 2 Asset Management source/tests are now committed with developer-local validation pending; generation/editing engines and unified Chat orchestration remain future batches.
- Developer-reported local Backend validation: `python -m unittest tests.test_multimodal_capabilities -v` — **11/11 passed**; targeted `python -m compileall -q agent/inference/multimodal_capabilities.py tests/test_multimodal_capabilities.py` completed without error; and `git diff --check 570a090178ac0b71d5e8eb7a9ffe057c27e9b6d0..HEAD` exited with no output (**PASS**). This closes only the focused Batch 1 contract/tests and whitespace checks; it does not close or accept Native Inference / Phase 25.7. Batch 2 Asset Management source/tests are now committed but local validation and inference/UI integration remain pending; image generation/editing engines and E2E remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Gemma 3 Debug image request confirmed; CLI/UI presentation fixes committed (LOCAL RERUN PENDING)

- Developer-reported macOS Debug build completed and launched with the fresh Xcode 27.2 candidate. The app bundle contains `llama-cli`, `llama-server`, `llama-gguf`, `whisper-cli`, and candidate/staged payload metadata.
- Developer-reported `codesign --verify --strict --verbose=2` passed for the Debug `.app` and bundled `llama-server`; nested engine binaries were also validated as part of the app verification.
- Developer reports that Gemma 3 4B accurately described the attached white `M` image and answered a follow-up question in the same chat. This is a positive functional image/text smoke-test report; it does not by itself prove Metal/CoreML acceleration.
- Fixed the text CLI adapter to request `--no-conversation` and normalize terminal framing/role labels rather than surfacing startup/help output as a chat answer. Added a transient rounded-square image preview with hover-to-remove in the composer and a larger rounded-square image in the current sent user bubble. Image bytes remain excluded from persisted history.
- Backend and Flutter regression tests were added. Their local execution, Dart formatting/analyzer, and manual Debug rerun remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — macOS 27.2 candidate toolchain recorded; GGUF vision Debug build pending

- Developer-reported environment: Xcode 27.2 (27B52), macOS SDK 27.2, CMake 3.31.6, Ninja 1.12.1, Git 2.54.0, Python 3.14.6 and LLVM 19.1.7.
- Updated the isolated candidate lock only; canonical engine baseline remains unchanged. The candidate build must still be produced with `llama-server` inside the candidate payload.
- Existing local candidate directories were reported to lack `llama-server`; the old Debug app payload is also incomplete and must be rebuilt from a clean Debug output after candidate verification.
- No candidate build, Debug app build, signing or real image inference is yet validated. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — GGUF Vision app-staging guard Backend regression validated

- Developer-reported local command from `backend/`: `pytest -q tests/test_bundled_runtime.py` — **9 passed in 0.06s**.
- This closes the focused Backend regression gate for the Xcode completeness guard and flat manifest path contract. It does not validate a macOS app build, code signing, staged runtime inventory, or real Gemma image inference; those remain pending.
- See `docs/history/VALIDATION_LOG.md` for the exact command and evidence.

## 2026-11-16 — GGUF Vision app-staging guard corrected (BACKEND REGRESSION PASS; PLATFORM VALIDATION PENDING)

- Confirmed the Hugging Face package lifecycle already downloads the main GGUF and mmproj into one revision-scoped package directory; the model inventory intentionally displays only the main GGUF.
- Fixed the Xcode `Stage Inference Engine Candidates` completeness guard: an existing payload is no longer accepted as complete unless the executable `llama-server` is present alongside the other llama.cpp/Whisper executables and metadata. This closes the silent text-only packaging path caused by a missing optional vision binary.
- Aligned the source engine manifest's `bundle_path`, `output_paths`, and `expected_macho_paths` with the flat paths actually staged and verified by Backend; added regression coverage for this path contract.
- Existing incomplete `.app` bundles must be rebuilt cleanly because staging does not overwrite existing payloads. The focused Backend regression now passes; macOS build/signing and real Gemma image inference remain pending.

## 2026-11-16 — GGUF vision validation confirmed

Developer-reported local validation is now PASS: focused GGUF vision tests 8/8; targeted Backend suite 87/87 in 1.873 seconds; documented compileall command completed successfully. Scope is limited to those tests and compile targets. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — GGUF vision canonical path assertion follow-up

- Corrected the remaining macOS test assertion to compare resolved Path values for both the main GGUF model and mmproj process arguments. Runtime code is unchanged.
- Test commit: eed97653f8330e46f5eb5b86590ca66e0e783589.
- Focused vision test and full 87-test Backend suite rerun are pending locally; no PASS is claimed. See docs/history/VALIDATION_LOG.md.

## 2026-11-16 — Local GGUF vision source and regression correction checkpoint

- Added an isolated image-understanding path for ordinary local GGUF chat using a verified optional `llama-server`, main GGUF and adjacent mmproj; text inference remains on `llama-cli`.
- The first developer-reported Backend suite ran 87 tests and exposed five test failures. Test fixtures and Keychain isolation were corrected in commits `c0810416bedaf236eec27429fe4ef85af8684779`, `610298a0a5d8067e9d8b7375a4e480a2b6026f2f`, `e3aa31bf0c45d8299e13d46687a7fe12c9293225`, and `00a3b2db8781eb99c7f2efd65002a9bcc8e8696a`.
- Local rerun, Flutter validation, macOS app rebuild/signing and real-image Gemma smoke test remain pending. This is not an accepted image-understanding milestone. See `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-16 — Hugging Face gated review browser handoff

## 2026-11-16 — GGUF projector sidecar inventory correction

- The managed GGUF inventory and Desktop chat Provider selection now distinguish standalone model weights from auxiliary `mmproj`/`projector` sidecars.
- Source/test commits: Backend/helper: `fcd270e7663754ec610b47265e4decb3c08a7a36`, `3ce2d012ff1f366a447f8db971cad53709e0af4e`, `6efd66e9d47a00be127b1825fb820a911651f0f2`; Backend regressions: `6d91428957ca7fe9f7b9430974c4215661349929`, `5795f064b364b5b2899845640958c63a27f2a45f`; Desktop policy/UI: `fd78975fe7bd965b7adf12b50cef4e7a69684277`, `964176cd88ba51cc566830836867d282cad45381`, `0d8961378f8059f5f35e72a2027b790e23697385`, `c102e00c023aa619b6412a88a3eeede83d298ad3`, `eac9029172d61975c7b595cbfb48cd1f739b4768`, `d2809eb1745ecf660cbb1eb8c7b8015cc176d4e4`.
- Existing projector Provider definitions are preserved but hidden from chat selection; the sidecar file remains on disk. Backend generation rejects standalone projector use.
- Backend/Flutter regressions are committed; local validation and real Gemma generation remain pending. See `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, and `docs/history/VALIDATION_LOG.md`.


- Gated model licence/access review now opens in the system browser instead of an embedded WebView. The browser profile used for OAuth can therefore be reused, and embedded WebView scrolling is no longer part of this flow.
- OAuth token remains exclusively in Backend's OS-native SecretStore and is never injected into the browser page. After the user completes the gated access step, MYAGENT checks permission through the existing authenticated package path.
- Source commit: `267ef3c156bd8b5dae21ef6115b381eab493625f`.
- Local formatting, focused Flutter tests/analyzer, and live gated-flow validation remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md` and `docs/history/VALIDATION_LOG.md`.

## Hugging Face OAuth diagnostic repair — 2026-11-16

A malformed diagnostic source edit caused a Dart compilation failure. The Desktop service file has been restored from the last known-good snapshot and the redacted character-class diagnostic reapplied in a bounded edit. Corrected source commit: `8ea3bdc0a0790628e1cee7604e5acc170772f8db`. Local format and focused Flutter test validation remain pending.

## 2026-11-16 — Hugging Face OAuth invalid-character diagnostics (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- A 573-character HTTP-200 access token with the expected prefix passes the updated length bound but still fails the current URL-safe character allowlist.
- Desktop now emits only counts for disallowed ASCII punctuation, whitespace and non-ASCII code points; token characters and values remain redacted.
- Source/test commits: `ab473725c4cef5b534b02fcd487450e09ae0364e`, `1567e40e2d7740af8700f47849a832da1713aa09`. Local Dart format check, Flutter test and live OAuth confirmation remain pending.

## 2026-11-16 — Hugging Face OAuth 573-character token compatibility (FOCUSED TESTS PASS; FORMAT CHECK + LIVE OAUTH PENDING)

- Developer-reported Backend focused suites: **69 passed, 20 subtests passed in 1.51s**.
- Developer-reported Desktop `flutter test test/native_inference_service_test.dart`: **58 passed**.
- Dart formatter clean-check and live Connect Hugging Face confirmation remain pending. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Hugging Face OAuth HTTP-200 response diagnostics (VALIDATION PENDING)

- Desktop now reports redacted response-shape metadata when OAuth returns HTTP 200 without a valid access token; no response values or credentials are exposed.
- Added regressions for missing access-token fields and malformed-token secrecy.
- Source/test commits: 82695721d50845686e639f5a424ee72819df6820, 02e034dbf4ab675153a877649059ec122ec15a03.
- Local validation and live token-exchange root-cause confirmation remain pending. See docs/history/VALIDATION_LOG.md.

## 2026-11-16 — Hugging Face OAuth token-exchange diagnostics (VALIDATION PENDING)

- Desktop reports a bounded upstream OAuth error code and HTTP status when token exchange fails; raw error descriptions and token material remain hidden.
- Added regressions for `invalid_client` and malformed HTTP 200 responses. Hugging Face OAuth app must be public (Client Secret removed); Desktop uses PKCE without a shipped secret.
- Source/test commits: `90a123848f055dc7ebc1bf2d9ac3fa90748a1ed1`, `3a1f367198846aa0ba5f539ec28da37d5bd21734`. Local validation pending; live OAuth remains unverified.



## 2026-11-15 — ADR-080 CU-A Task Evidence recovery journal hardening validated

- Evidence Store recovery now reads transaction journals through bounded no-follow regular-file access; FIFO, symlink and oversized-journal regressions are covered.
- Developer-reported focused Backend validation: **58 passed, 14 subtests passed in 0.30s** across Evidence Store, postcondition capture, verifier and finalizer suites.
- Focused local validation only. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain open. CU-A PARTIAL; CU-B BLOCKED.
## 2026-11-15 — ADR-080 CU-A postcondition capture exception hardening (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Adapter/native observer and Evidence Store ordinary unexpected exceptions now fail closed to explicit unverified results with no evidence IDs.
- Added regression coverage for unexpected adapter and persistence exceptions.
- Developer-reported focused Backend validation: **49 passed, 14 subtests passed in 0.32s** across evidence store, postcondition capture, verifier and finalizer suites; targeted `compileall` for the three affected modules completed without reported errors.
- This is focused local validation only. Live macOS/TCC responsible-process attribution and final ADR-080 E2E remain open. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store read serialization validation

- Developer-reported focused Backend validation: **47 tests passed, 14 subtests passed in 0.32s** across Evidence Store, postcondition capture, verifier and finalizer tests.
- Targeted `compileall` for the Evidence Store and capture modules completed without reported errors.
- The run includes the concurrent reader/publication regression. Evidence is developer-reported, not assistant-executed.
- Scope is focused unit/regression validation only. CU-A PARTIAL; CU-B BLOCKED; final ADR-080 E2E gate remains deferred.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store reader serialization (VALIDATION PENDING)

- Evidence reads now acquire the same lock as batch publication and recovery so concurrent readers cannot observe intermediate batch state.
- A threaded regression covers a read concurrent with paused batch publication.
- Source/test commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Local validation pending; previous 46-test focused PASS predates this change. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A evidence batch rollback recovery validation

- Developer-reported focused Backend validation: **46 tests passed, 14 subtests passed in 0.24s** across Task evidence Store, postcondition capture, verifier and finalizer modules.
- The corresponding `compileall` command for the evidence Store and capture modules completed without reported errors.
- This includes the regression for preserving the durable recovery journal when an immediate rollback attempt fails. Evidence is developer-reported, not assistant-executed.
- Scope is focused unit/regression validation only; live macOS/TCC attribution and final ADR-080 E2E acceptance remain outstanding. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding

- Corrected Task completion evidence capture to use the trusted read-only Swift Accessibility helper instead of the osascript / System Events process query. The helper requires Accessibility trust, resolves the exact bundle ID, reads the AX application role, and for application_focused cross-checks NSWorkspace.frontmostApplication with the target application's AX focused window. It does not activate or focus the target.
- Capture now emits a versioned schema_version=1 observation and binds PID and launch-date-derived process-instance identity, re-resolves the bundle ID after observation, and fails closed if the process instance changes. The independent Task verifier requires the exact process-instance field in the persisted evidence.
- The public evidence provenance remains macos.accessibility / ui.accessibility, now aligned with the actual capture mechanism. Operation-level System Events paths are unchanged.
- Source commits: Swift helper a6da902751c849a812267c8c412552dc6436ec1e, Python observer 3a80209b97a8d287f6da51c607f61b519980c6bf, adapter d1bb727f36f0b23781d1d313e69396a176504890 and strict validation 1c233de5fd6ff2a5196072292c117e7c89e5def1, evidence capture/verifier b2d60900a40b6ce7af9f40ce9de9e32a2fb94f80 and 17d504c4ea7ee65be6d66fbb57aedb5297831799; regression commits are recorded in the Validation Log.
- Local validation pending: focused Backend pytest modules, Swift helper type-check and compileall must be run on the developer Mac. No test/build PASS is claimed. Live helper TCC responsible-process attribution and Desktop/macOS E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.
## 2026-11-15 — CU-A local validation update

- Developer-reported Desktop tests: TaskService **36 passed**; native inference **53 passed**.
- Final formatter invocation: five files, **0 changed**, after an initial format operation. Tests preceded the final formatting pass; no post-format test rerun is claimed.
- CU-A remains PARTIAL pending broader acceptance evidence; CU-B remains BLOCKED.

## 2026-11-15 — CU-A Desktop terminal prompt cleanup follow-up

- Desktop now closes the race between cancellation and an already-terminal parent Request: exact prompt cleanup after cancellation refusal requires a Backend status lookup confirming the same Request is terminal. No cleanup occurs on unknown or live state.
- Commits: `abb54002d8f920d03b9800a2eefa511211401c0e` and `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`. Local validation pending; CU-A PARTIAL, CU-B BLOCKED.

## 2026-11-15 — Desktop local cancellation cleanup fence (SOURCE COMMITTED; VALIDATION PENDING)

- Found four Local Computer Use failure/rejection paths that cancel the parent Task while leaving its retained prompt entry in the Desktop registry. These paths could consume bounded capacity even after Backend cancellation succeeded.
- Added `_cancelTaskAndReleaseComputerUsePrompt`: it removes only the exact Request prompt and only when `TaskService.cancelTask` confirms cancellation. If Backend cancellation fails, the context is retained; Operation-level cancellation remains separate and does not clear the parent Session prompt.
- Updated the four local admission/disclosure failure paths to use this helper. The explicit user cancellation path retains its existing confirmed-cancellation cleanup.
- Source commit: `600e3930effc0a43252dc28274ca9fb3662975d3`.
- The previously reported 53-test Flutter PASS predates this follow-up source change. Re-run focused Flutter tests and the clean Dart formatter check after formatting. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop prompt-registry capacity fence: focused Flutter validation (DEVELOPER-REPORTED PASS)

- Developer ran from `desktop/`: `flutter test test/native_inference_service_test.dart` → **53 tests passed** (`00:01 +53: All tests passed!`).
- Developer then ran `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. The formatter reported that all three files were formatted/changed (`Formatted 3 files (3 changed)`). Because the command modified files, this is **not yet a clean format-check PASS**; rerun the same command after formatting and confirm it reports zero changed files.
- Evidence is developer-reported from the local macOS checkout; no assistant-side execution or checkout SHA is claimed. Flutter focused test PASS is recorded; formatter clean-check remains pending.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop active Session prompt-capacity fence (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Replaced FIFO eviction in `ComputerUseRequestPromptRegistry` with fail-closed capacity admission. A full 32-entry registry refuses a new prompt while preserving every existing active Request context; updating an existing Request remains allowed.
- Both Local and API Provider entry points check capacity before persisting/starting the new Task. The user receives a clear message to finish or cancel an active Session before starting another.
- Regression coverage now proves capacity rejection does not evict active prompts, a slot becomes reusable after exact Request cleanup, existing-entry refresh remains supported, and invalid bounds/context are rejected.
- Source commits: `79e06ffcdbf504d8655490f0b0f47903e5a9cff3`, `f115236cae28f3f7230da474268c5a8b8d114840`; test commit: `32825c7ff757065e036310e649904ea97b0c8bca`.
- **Local validation pending:** from `desktop/`, run `flutter test test/native_inference_service_test.dart`, then `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. No PASS is claimed. This is a Desktop context-retention reliability fix only; Backend lifecycle authority is unchanged. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop prompt-context lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Local and API Provider Session continuation prompts now share a bounded 32-entry registry; confirmed parent Task cancellation removes its exact entry. Operation cancellation retains parent Session context.
- Three focused Flutter regressions were added. Local Flutter test/formatter evidence is pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- Focused Backend tests run by the developer: **71 passed, 12 subtests passed in 0.62s**.
- The result validates the Request/Session immutable identity fence at preparation, commit and durable Session persistence boundaries. It does not establish full CU-A acceptance or live macOS/TCC/E2E behavior.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Backend completion preparation and final commit now revalidate the exact immutable Request/Session identity bindings, including Conversation, Provider, Model and Provider fingerprint. The durable SessionStore repeats this check under the Request completion guard.
- Regression tests cover identity drift before capture, after preparation, and at persistence. Local validation is pending; CU-A remains PARTIAL and CU-B remains BLOCKED.
- Source commits: 980727c187605d8a46215ee979e6fc1526da82d5, f095976f552f579cc80acf2710787ebc3a8a387f; tests: 5b408e182c850eae26f6346225dfa4cf8ba64975.

---

## 2026-11-15 — Accessibility title-only regression fixture correction (LOCAL VALIDATION PENDING)

- Follow-up test-only commit on `main`: `fafccdc4b3125d499ab9e35b36a6786320c1c34c`.
- Replaced the incorrectly escaped literal backslash-n fixture with two actual newline-separated title lines. Production observer and Swift helper are unchanged.
- The developer-reported pre-correction focused run had 1 failure, 16 passes and 1 skip. Retest and Swift type-check are pending; no PASS is claimed.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — VS Code/Electron title-only AX result fails closed

- Source/test commit directly on `main`: `210d0306eede59daca9a76e958a69b4d1cb603ec`.

- A successful `AXChildren` traversal that yields only the focused-window title/native chrome is no longer surfaced as `status=complete` UI-text evidence. The Backend now downgrades that result to `unsupported` and clears text/elements while retaining the exact window/process identity.
- Added a regression for the observed `myagent`-only tree and a guard that the Swift observer never writes `AXManualAccessibility` or any other target-app AX attribute.
- This is deliberately read-only. Electron documents that its Chromium accessibility tree may be disabled until assistive technology is detected or accessibility is manually enabled; the manual `AXManualAccessibility` path is a write and is excluded from this request. See https://www.electronjs.org/docs/latest/tutorial/accessibility.
- **Validation pending:** run from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py` and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. No local test, Swift type-check, or live VS Code extraction PASS is claimed. A complete VS Code editor-text result remains unproven; CU-A remains PARTIAL and CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 macOS Runner Swift compile correction (LOCAL RETEST PENDING)

- Developer-reported `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` failed during Swift module emission: calling the `@MainActor` registry's initializer from AppDelegate's synchronous stored-property initializer is not allowed.
- Corrective source commit: `39ccbfe3821d41d11b2a6f60490eca660ac66ac3`. The registry type is no longer globally actor-isolated; its only call sites remain inside the Runner's explicit `Task { @MainActor ... }` capture/cancellation handlers and the main-actor XCTest. This keeps access serialized on the main actor while allowing AppDelegate property initialization.
- **Not yet validated:** macOS Runner XCTest/build after the correction, Debug Runner launch, and live TCC attribution. Do not treat the prior failed build as a test result or claim a Swift PASS.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local formatter changes and all runtime artifacts.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation hardening

- Source commit: `c7b1a2721a0323e34cb491e37e98f3a9b7b9bd28`; regression-test refinement: `21b45f99c4e7067fba646ae87e18108800df59e0`.
- The macOS Runner now retains an Operation's visual-capture task reservation after cancellation is requested. The reservation is released only by the capture Task's completion defer, after any awaited ScreenCaptureKit call unwinds.
- The Swift XCTest now awaits the cancelled Task and verifies the reservation remains present before Task exit and is released by its defer afterward.
- Local macOS Runner XCTest, Debug Runner compilation/launch and live TCC attribution remain pending. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Latest developer-reported Flutter test result remains **47 passed** at checkout `1c18c528d30c556f5a761c3316b10a17e59d8454`; it predates these native commits and does not validate Swift Runner code.

---

## Latest ADR-080 implementation checkpoint — 2026-11-14

- Backend completion-endpoint regression and full Backend suite were developer-validated at `ca618128e7eed3e8c611794236d420c579ea6e77`: **3,083 passed, 11 skipped, 522 subtests passed**.
- Desktop native inference Flutter tests were developer-validated at `1c18c528d30c556f5a761c3316b10a17e59d8454`: **47 passed**. The subsequent formatter reported two files changed locally; those local edits must be preserved and reconciled, not overwritten.
- Latest native source batch on `main`: macOS Runner capture cancellation retains the exact Operation reservation until the native Task exits; a Swift XCTest regression was added. Local XCTest and Debug Runner validation are pending.
- Overall ADR-080 remains **CU-A PARTIAL / CU-B BLOCKED**. Backend/Flutter unit-test success does not establish live macOS TCC attribution or Desktop E2E.
- See [Current Phase](docs/roadmap/CURRENT_PHASE.md), [Implementation State](docs/implementation/IMPLEMENTATION_STATE.md), [macOS TCC Acceptance](docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md), [Validation Log](docs/history/VALIDATION_LOG.md) and [Changelog](docs/history/CHANGELOG.md).

---

## 2026-11-14 — Latest validated ADR-080 checkpoint

- **Checkout:** `ca618128e7eed3e8c611794236d420c579ea6e77` on `main`.
- **Backend validation (developer-reported, local Mac):** focused completion-endpoint regression **1 passed**; `backend/tests/test_computer_use_approval_api.py` **48 passed, 2 subtests passed**; full `pytest -q backend/tests` **3,083 passed, 11 skipped, 522 subtests passed, zero failures**.
- The latest change corrected a stale API regression test to model a valid awaiting Request and exact Session, and to assert fail-closed behavior when Backend postcondition Evidence is unavailable. No production code changed in that correction.
- **Scope boundary:** this is Backend test-suite evidence, not live macOS/TCC, packaged-app attribution, Desktop/macOS E2E, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED until CU-A acceptance.
- Canonical detail: [Implementation state](docs/implementation/IMPLEMENTATION_STATE.md), [Current phase](docs/roadmap/CURRENT_PHASE.md), [Validation log](docs/history/VALIDATION_LOG.md), [Changelog](docs/history/CHANGELOG.md).

---

## 2026-11-14 — ADR-080 CU-A terminal Request reconciliation must not emit Provider feedback (SOURCE + REGRESSION TEST COMMITTED; VALIDATION PENDING)

- Corrected `reconcile_terminal_operation_session` so terminal parent Requests, cancelled Sessions, and elapsed Session deadlines can durably reconcile an Operation fence without constructing or persisting a Provider feedback projection. Feedback is built only while the parent Request and Session remain eligible to continue.
- This preserves strict digest/evidence requirements for resumable Provider feedback; it does not weaken `operation_feedback.py` or synthesize missing Operation digests for legacy/minimal terminal records.
- Regression: `test_rejected_request_waits_for_unknown_operation_reconciliation` now asserts the `Reconciled` event contains no feedback before the parent rejection is applied.
- **Prior full-suite evidence (developer-reported, exact checkout `93a9253fbc73d6262d4103bb3dff43383d5f51f9`):** `pytest -q backend/tests` reported **3,078 passed, 11 skipped, 522 subtests passed, 1 failed**. The single failure was this lifecycle regression; traceback showed `build_operation_feedback` rejected the legacy/minimal fixture because `operation_digest` was absent.
- **Validation pending after correction:** `pytest -q backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_session_store.py`, followed by `pytest -q backend/tests`. The assistant did not execute these tests. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A durable verified Operation feedback handoff (FOCUSED LOCAL REGRESSION VALIDATION PASS; DEVELOPER-REPORTED)

- Added a bounded, versioned, digest-bound feedback projection for terminal Operations. It carries exact Session/Request/Conversation/Provider/Model/Operation identity, including Provider and policy fingerprints, independently verified Action outcomes, verified success/failure conditions and opaque evidence references only.
- Wired the projection into durable `OperationVerified` / `Reconciled` Session events and validates it during event replay. Legacy events without the optional feedback field remain readable.
- Added focused unit and terminal-verification integration regressions. No raw UI text, screenshots, prompts, Provider output or evidence contents are included.
- Provider adapter delivery and generic replanning remain unimplemented. No Tool dispatch or execution capability is enabled.
- **Focused validation (developer-reported, local Mac):** exact checkout `2713b4f10f2d1a6579aa7166250dc0a819fe423d` on `main`; the developer confirmed this SHA with `git rev-parse HEAD` after fast-forward synchronization. Command: `pytest -q backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_session_store.py` — **44 passed in 0.48s**.
- Evidence provenance: terminal output and checkout SHA supplied by the developer; the assistant did not execute the tests. This is focused regression evidence for these three modules only. `backend/tests/test_computer_use_task_session_lifecycle.py` and the full `pytest -q backend/tests` suite were not run for this validation. CU-A remains PARTIAL; CU-B remains BLOCKED.

---
## 2026-11-14 — ADR-080 CU-B-03 Provider Tool Capability Negotiation (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Added `backend/agent/computer_use/provider_tool_capabilities.py`: immutable trusted adapter capability profile bound to exact Provider ID, Model ID and Provider fingerprint; strict parsing of untrusted Provider capability declarations; deterministic negotiation against both the trusted adapter upper bound and the closed Tool Schema Registry.
- Provider claims can only narrow the trusted tool set. Unknown tools are classified unsupported; per-Tool schema version mismatches are not advertised; trusted profile/registry disagreement fails closed. A destination mismatch is rejected.
- Generic Provider task-specialty `CapabilityProfile` and the existing local `TrustedCapabilityRegistry` are not treated as Provider Tool execution authority. Negotiated output is a read-only advertisement result and exposes no dispatch, execute or authorize operation.
- Added `backend/tests/test_provider_tool_capabilities.py` for intersection, provider-forged/unknown capabilities, omitted tools, schema mismatch, empty registry/profile, exact destination binding and constructor/parser hardening.
- Source/test commits: `b70ef98494969836990f6743a7e995f356c19b8a`, `3ccb43a5bf12aa2ff8e0abc44a48e801b4168946`.
- **Validation (developer-reported, local Mac):** checkout `59d83f4c69f4a2a679db726dfbf2c8931a23884b`; `git rev-parse HEAD` and `git rev-parse origin/main` matched. Command: `pytest -q backend/tests/test_provider_tool_capabilities.py backend/tests/test_provider_tool_registry.py backend/tests/test_provider_tool_contract.py` — **38 passed, 60 subtests passed in 0.11s**. The assistant did not execute the tests. This is focused regression evidence only; the full Backend suite and live macOS/TCC/Provider/dispatch/E2E were not run. Provider adapters, live Provider handshake, Tool dispatch, OS/Workspace execution and E2E are not included. CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-B-02 trusted Provider Tool Schema Registry (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Added `backend/agent/computer_use/provider_tool_registry.py`: immutable trusted Tool definitions, closed registry construction, deterministic Tool enumeration, exact Tool-name resolution, bounded strict JSON-schema subset validation, and defensive Provider-facing schema projections.
- Registry definitions can only be supplied by trusted Backend composition. Unregistered Tool names fail closed. The default registry is empty; no contract Tool is advertised or enabled until its complete schema is explicitly reviewed and registered.
- Added `backend/tests/test_provider_tool_registry.py` covering closed registration, malformed/duplicate definitions, schema/type/bounds enforcement, unknown properties, defensive copies and the non-execution boundary.
- Source/test commit chain: `e41ebc57bba270b195ea24c7a5d9044f4a1510a1`, `b208dd840631d4e588386d02732754b80e0b1d7f`, `e94723ed6edb13ef8d84b04f504d014364888ad8`, `49ab032619a210e733fe64c2424102b0f5d92e1e`, `6abb428c2abc9c3b4d47863cb69bae41e6b3ddd4`, `872f01bb6a010475aec95090d843ec046eaadcc1`, `be502ad160b5f9f558a08bf70a9e9e95330aafe2`, `b9cc838a2a2402a613dfae61cdd5b56ad9ef67ed`.
- No Capability Negotiation, Provider adapter, Tool dispatch, OS execution, Workspace access, Action catalogue expansion or production Tool enablement is included. Capability profile evidence is not treated as execution authorization.
- **Validation (developer-reported, local Mac):** exact checkout `aad78d626621f5c853193541644db710c104d26f`; immediately before validation, `git rev-parse HEAD` and `git rev-parse origin/main` both returned this SHA. Command: `pytest -q backend/tests/test_provider_tool_registry.py` — **13 passed, 15 subtests passed in 0.09s**. The assistant did not execute the tests. This is focused Registry regression evidence only; the full Backend suite, live macOS/TCC, Provider adapter/dispatch and end-to-end acceptance were not run. CU-A remains PARTIAL; CU-B remains BLOCKED pending subsequent interface batches and acceptance.

---

## 2026-11-14 — ADR-080 CU-A durable Provider interaction correlation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `active_provider_interaction_id` to newly created Session snapshots and bound ProviderInteractionStarted/Completed plus ToolCallAdmitted/Completed/Rejected events to the exact active iteration and Provider interaction. A single Provider interaction may be active per iteration; interaction completion is rejected while a Tool Call remains active; an iteration cannot complete while either remains active.
- Existing Session snapshots and event ledgers without the new optional field retain legacy replay compatibility. Legacy Tool Call event payloads remain readable only on those legacy snapshots; new snapshots require explicit iteration and Provider-interaction correlation.
- Source: `backend/agent/computer_use/session_domain.py`. Tests: `backend/tests/test_session_provider_interaction_correlation.py` plus updated Tool Call lifecycle coverage in `backend/tests/test_computer_use_session_store.py`.
- Source commit chain: `1c355764ec785f45cc1dcdda52650d789ed9d924`, `96c1897a2f55a654718971b9ef56cfbb37198fe5`, `0796634c48250f3bd79c68f724888b95983a49c5`; test commits: `acbd0ebf4f387567b6f4d9ad256a00fe24c3f4ae`, `a7fa33493144718f95bb36b62b05fb9ff0bcce3c`, `7419d801f52364f515cb0fe077223e10e1180ab8`.
- Focused local validation command (repository root): `pytest -q backend/tests/test_session_provider_interaction_correlation.py backend/tests/test_computer_use_session_store.py`.
- No Provider adapter, Tool registry, capability negotiation, dispatch, OS execution or Workspace access is added. ProviderToolCall/Result envelope validation remains a separate primitive.
- **Validation (developer-reported, local Mac):** checkout `1b69ae772be8904e37626f1ee0cfe324d1ce0710`; command `pytest -q backend/tests/test_session_provider_interaction_correlation.py backend/tests/test_computer_use_session_store.py`; result **24 passed in 0.20s**. Assistant did not execute the tests. This validates the focused Session/Provider Interaction correlation scope only; no full Backend suite or live macOS/TCC/Desktop E2E claim. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-14 — ADR-080 CU-B Provider Tool envelope primitives (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added versioned immutable Provider Tool Call/Result envelopes with exact field validation, opaque identity correlation, bounded canonical JSON, typed result statuses and explicit non-replayable unknown-outcome semantics.
- Source: `backend/agent/computer_use/provider_tool_contract.py`; regression tests: `backend/tests/test_provider_tool_contract.py`.
- Source commits: `f726528b2f9977cbd1ef5aca50e9f3afa8717cfa`, `b95947514493009b6f03b5bc418dd981fbf25a99`; test commit: `7d76cfc63ad7ac4c8826420ea33b2aa759b8abe7`.
- Local validation is pending. No Tool registry, capability negotiation, Provider dispatch, OS execution or Workspace access is added. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A active Task rejection transition (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Explicit parent Task rejection is now allowed from `running` and `awaiting_computer_use`; `rejected` is terminal. The regression covers both active states and terminal callback invocation. Operation-level approval rejection remains operation-scoped; uncertain native Operations remain fenced.
- Exact developer-confirmed local checkout: `c84f1c092ce86a9b303749e13bc3185a1c822e0a` on `main`.
- Focused Computer Use/Request State suite: **131 passed, 9 subtests passed in 1.41s**.
- Full `pytest -q backend/tests`: **3,027 passed, 11 skipped, 462 subtests passed in 16.36s**, zero failures.
- Evidence is developer-reported local Mac terminal output; the assistant did not execute the tests. Full commands and provenance are recorded in `docs/history/VALIDATION_LOG.md`.
- **Backend regression batch: PASS.** This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A parent Request terminal approval invalidation (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- The terminal Request cleanup path invalidates unconsumed legacy approval proposals and Operations in `awaiting_user_approval` or `approved` before Session terminal reconciliation. Operations in `executing`, `unknown` or other dispatched/uncertain states remain fenced and are not cancelled or replayed.
- Approval cleanup failure defers Session terminal reconciliation for retry. Late approval-store registration replays terminal cleanup for Requests already terminal during startup recovery.
- Exact developer-confirmed local checkout: `c32b0aa6db33c50976b92c383e91ab380e0f60b4` on `main`. Immediately before validation, the developer confirmed `git rev-parse HEAD` and `git rev-parse origin/main` both returned this SHA.
- Focused command:
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- Focused result: **122 passed, 7 subtests passed in 1.32s**.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result: **3,026 passed, 11 skipped, 460 subtests passed in 16.13s**; zero failures.
- Evidence provenance: developer-supplied local Mac terminal output. The assistant did not execute these tests. Local uncommitted Desktop edits and Backend/data runtime artifacts were present but were not included in the reported test commands; they were preserved.
- **Approval-invalidation Backend regression batch: PASS** at the exact checkout above. This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

- Wired the durable Computer Use approval store into AgentContainer terminal lifecycle. When a Computer Use parent Request becomes terminal, unconsumed legacy proposals and Operations in `awaiting_user_approval` or `approved` are invalidated before terminal Session reconciliation.
- The cleanup path deliberately leaves `executing`, `unknown` and other dispatched/uncertain Operation states untouched. Their native side-effect reconciliation fence remains authoritative; no cancellation path claims rollback or replays an Action.
- If durable approval cleanup fails, Session terminal reconciliation is deferred and the existing RequestStateManager terminal-cleanup retry path retries the callback. Registering the approval store also replays terminal callbacks after AgentContainer's earlier startup recovery, so already-terminal Requests cannot retain stale pending approvals.
- Regression coverage: approval-store cancellation affects only pending/approved Operations; AgentContainer invokes both legacy and Operation approval cleanup before Session reconciliation; cleanup failure prevents Session terminalization; late store registration retries durable terminal cleanup.
- Source/test commits: `8d6fe39d7bd8d1d1bf4005fa3b2bfd4ee8a1c87f`, `5fdf57fc466222fbac87c8641dff81148120b592`, `cd552153fc333c0b733a4c65b702f593f0d67110`, `d762fc5ee67e9461b61f58aa69a6862344d4b3c6`, `e7dbcedb6f4a220821d71ab43ad55eddf511d30f`, `60faebd357e167d965dceea0b207b174b7332577`.
- Focused local validation (repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- If focused validation passes, run `pytest -q backend/tests`.
- **Validation:** not yet run on the developer Mac; no PASS is claimed. Live macOS/TCC and Desktop E2E remain separate gates. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-14 — ADR-080 Request rejection terminal outcome (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

در چرخه‌ی durable Task Session، Request والد با status=`rejected` به `SessionRejected` نگاشت می‌شود و با `SessionFailed` اشتباه گرفته نمی‌شود. رد یک Operation از مسیر `ApprovalDecided(decision=rejected)` فقط همان Operation را می‌بندد و Session را برای replanning در وضعیت `ACTIVE` نگه می‌دارد. اگر Operation در حال اجرا یا دارای outcome نامعلوم باشد، Session تا reconciliation مستقل در `RECONCILIATION_REQUIRED` باقی می‌ماند.

توسعه‌دهنده خروجی تست محلی را گزارش کرده است: تست‌های متمرکز **۴۹ passed در ۰٫۵۵ ثانیه** و کل Backend **۳٬۰۲۲ passed، ۱۱ skipped و ۴۶۰ subtests در ۱۶٫۶۳ ثانیه**، بدون failure. توسعه‌دهنده سپس با اجرای `git rev-parse HEAD` تأیید کرد checkout تست‌شده دقیقاً `222bf328cef1487a983531319b0b55eb0aa9bdfa` روی `main` بوده است. این PASS فقط Backend regression این batch را پوشش می‌دهد؛ live macOS/TCC و Desktop/macOS E2E همچنان اعتبارسنجی نشده‌اند. CU-A همچنان PARTIAL و CU-B همچنان BLOCKED است. جزئیات در `docs/history/VALIDATION_LOG.md` ثبت شده است.

## 2026-11-14 — ADR-080 macOS Focus and Request terminal-cleanup regression correction validated

The developer confirmed local checkout `94c1a20d3ace853d06c24c667f494a683b0f5b31` on `main`. Focused regressions for macOS application-process binding, macOS Computer Use verification and Request terminal cleanup passed **32 tests and 4 subtests**. The full Backend suite passed **3,019 tests, 460 subtests**, with **11 skipped** and zero failures (16.02s). The results are developer-reported local Mac output; provenance and exact commands are in `docs/history/VALIDATION_LOG.md`.

This validates the correction slice and full Backend pytest suite at the stated checkout only. Live macOS/TCC, packaged-app responsible-process attribution and Desktop/macOS E2E remain unvalidated. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 macOS Focus and Request completion regression correction (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Fixed the macOS Focus AppleScript process identity NameError using the established `name` identity property; unique process and PID-stability safeguards remain intact.
- Aligned the Request cleanup test with the required trusted Task completion callbacks and added explicit fail-closed coverage when no finalizer is configured.
- Source/test commits: `c3190069580e79b4998f6fcac0a2fdb76163a60f`, `e53cc38bf1f27baf5fed78ccdd6ff793f1961598`.
- Local validation is pending. Run the focused three-module regression command recorded in `docs/history/VALIDATION_LOG.md`, then the full Backend suite. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native Task evidence capture and preterminal completion finalizer (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

Backend now captures each declared Task postcondition through the trusted local `MacOSComputerAdapter.capture_task_postcondition` path and persists the observation with exact Request/Session/Conversation/Task/Manifest binding. The independent Task verifier checks exact coverage, source identity, observation schema, positive PID and freshness. The immutable attestation also binds the exact Session revision at verification; any intervening Session mutation makes the attestation stale and prevents completion. TaskCompletionFinalizer persists the verified result before SessionStore's dedicated CAS `SessionCompleted` event.

RequestWorker offloads observation capture and Task verification to a worker thread. RequestStateManager prepares evidence outside the cancellation/admission lock so cancellation can win during native observation, then commits the Session event under that lock before persisting the parent Request as completed. SessionStore uses the same atomic Request guard and rejects inactive Requests or in-flight execution admission. Startup Request recovery retries commit-only from an already persisted attestation before failing an interrupted active Request; it never performs fresh OS capture during recovery. If capture or verification fails, the parent Request does not become completed. The client completion endpoint remains reject-only and cannot assert success.

This is source implementation plus regression tests only.

Latest local validation attempt on checkout `2eb8ad663010b2468f670fddeb51a16ccde3ad81` reported 3 failures, 80 passes and 14 subtests across the focused ADR-080 modules. Corrections now fail closed on a missing/invalid Session revision and explicitly downgrade RequestWorker completion when Task evidence preparation fails. Source/test commits: `48f13fb86d06b127c51f174bb4118d41e6ece863`, `fa00fba38cb20960364984070fb89351a723ad1a`, `2dc661f8a1753ece4f4a8806afdb6088b2fbb790`, `cb61f2c5a98277767cd45b8395c564eb109ce0ee`. Corrected code has not yet been validated on the developer Mac; do not treat the prior 2,982-test full-backend PASS as validation of these later changes.

Latest lifecycle hardening: RequestStateManager performs capture/verification outside its cancellation lock and commits SessionCompleted under the same lock as parent Request completion; startup recovery replays only persisted attestations. SessionCompleted event replay now reloads the immutable attestation and verifies its exact Session revision, Manifest coverage, payload and digest-bound idempotency key. The attestation ledger is bounded to 10,000 records. Latest source/test SHAs include `092d7821835c1549a1b4962cbd4c2e188c18aeb5`, `520a4505c1c486a6b380ab4ee5415fc9e0d6c085`, `e668201d4ce484c954674f34ff1b5eb0af7064a`, `da34262d2d9240c03a021de813d83205500d5db1`, `08f87502d7e4f1036371a38f0075f2e02c50d200`, `1865fb6d6fc7442a43143102aa406b7ad3628b88`, `9c4bea06669de4799009f1406d4fb8af23097447`, `bc1dae5139298a6fb19e8d0a6d21bb76cb74db28`, `7b2a09345f76d76a7c31c0a950bc439998cadde4`, `1eb802fd015f37747cc1c1d8b50b3f438f6eb6cf` and `acd30af557fce0ba92572aa1bf750321885c7518`, `cac64607d54a0f33c5e121881f310583f70816a4`. Local Mac validation is pending; live macOS/TCC responsible-process attribution, cryptographic source authenticity and Desktop/macOS E2E are not claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. Contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`. Implementation and exact test commands: `docs/implementation/IMPLEMENTATION_STATE.md`, `docs/roadmap/CURRENT_PHASE.md` and `docs/history/VALIDATION_LOG.md`.

Latest relevant source/test commits: `2370cb4482791cc319a576a8eb49ac955d1574dd`, `c6364544630bc40dcfd73aaaf196a84576a9e033`, `a61449112488691995dce1f23cca657d497e76e9`, `5530099b8f4b9a1c1349236ffd89c73001c7ab58`, `70c609f772cf08c1ad6847d0041a7f49f1bb1e3b`, `c36216b5f27894d9ebaa4585da5df32ec2e358c5`, `2a4c7b92490b68f702215321203cdb2ac63ba963`, `8550a11bef823440d3143137137d3d2abd8eea42`, `fbbb87b70854ec6f3ae5550dda1e23f4c89f0a5a`, `0c0be507083e2d0f1170d5ce28f169b04a1f3c67`, `752beefcd5d476638e406c37ebb72653bb9f03b6`, `1e7cf2e58a4b8d8202764136cb88d933613dc806`, `34477e7f01b5f3ba0f73b325340b32b1268fe35d`, `9927cefc98b9dcf136d4093bb169008353466023`, `bdd4542d38ce4aaedc5ae42621780c7779e45d78`, `a373a8fd85b2cf0d3da262b2e1e6813c9de59dd8`, `9c30d191f003ec49a8482da24284ffcc35a829b3`, `f6dfddf046c883d09bfa5bf21ed8c39b43438e5a`, `881075e51f8bee192628468d49957797cd58168b`, `fba5b955c190d91b80a15ed9242373787623c383` and `3e7a9b8f7d2199ccae51218dceff059dbd6258ab`., `092d7821835c1549a1b4962cbd4c2e188c18aeb5`, `520a4505c1c486a6b380ab4ee5415fc9e0d6c085`, `e668201d4ce484c954674f34ff1b5eb0af7064a4`, `da34262d2d9240c03a021de813d83205500d5db1`, `08f87502d7e4f1036371a38f0075f2e02c50d200`, `93a80627507dbf6d8dac588855225e14c621c1d4`, `9c4bea06669de4799009f1406d4fb8af23097447`, `fba5b955c190d91b80a15ed9242373787623c383`, `9c30d191f003ec49a8482da24284ffcc35a829b3`, `f6dfddf046c883d09bfa5bf21ed8c39b43438e5a`, `881075e51f8bee192628468d49957797cd58168b`, `50cf7111a3b984f50a05a17abb920a8b65457763`, `1865fb6d6fc7442a43143102aa406b7ad3628b88`, `76d1706c54001dacdcf9c72c3cef206b62156f52`, `0b35790e66831f8918365895dfb6a7a1257fb626`, `2f45c9732013fc58378768a1e100b66c611763a5`, `2eb790bf3d904ce2cc9cdf6dbaa8388e02dd63c1`.

---

---

## 2026-11-14 — ADR-080 Task evidence/verifier primitives committed; local validation pending

The Backend now composes a durable Task evidence store and independent Manifest-driven postcondition verifier. This is a source-level increment only: local tests have not yet run on this checkout; native macOS evidence capture is not connected; the verifier emits a candidate, not a durable completion attestation. `SessionCompleted` remains fail-closed. CU-A remains PARTIAL and CU-B BLOCKED. Implementation details and required validation: `docs/implementation/IMPLEMENTATION_STATE.md` and `docs/roadmap/CURRENT_PHASE.md`.

Latest implementation commit: `29ac91bf39c2d32337885b8ad0a68636f099d4d6`; documentation synchronization commits follow it.

---

## 2026-11-14 — ADR-080 CU-A immutable Task Postcondition Manifest (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added a versioned Backend canonicalizer for Task postconditions. The manifest binds the normalized original Task text SHA-256 to a closed, bounded set of user-declared application state postconditions (application_running, application_focused). Backend—not the caller or Provider—assigns the verifier (macos.operation_state.v1) and evidence source (macos.accessibility).
- Task API accepts optional computer_use_postconditions; unsupported fields, condition kinds, duplicate entries and invalid targets fail closed before Request creation. Omitted criteria persist as verification_status=unverifiable; they cannot complete a Session.
- RequestState and durable Session snapshot/event ledger persist the manifest. Session validation recomputes its canonical digest, and Request-to-Session idempotent create/recovery rejects manifest drift. Local Desktop disclosure-created Sessions bind the Request's manifest (or a correctly Task-digested unverifiable manifest for legacy local registrations).
- Added regression coverage for canonical manifest persistence, unsupported condition rejection, absent criteria fail-closed status and immutable Request/Session binding. No Task-level verifier or completion attestation is claimed in this increment.
- Durable Session validation remains backward-compatible with pre-Manifest snapshots and event ledgers; legacy Sessions remain readable/recoverable but do not gain completion eligibility. New Request/Session idempotency rejects a changed Manifest.
- SessionCompleted now rejects evidence-reference-only payloads. The transition stays closed until a Backend-owned Task verifier/finalizer can provide and persist a trusted completion attestation.
- Follow-up source/test commits: af9423b4e8dc3e4c080d303f9e588f719aa03388, dd9c9257c3bccd532b1e96e8acbac83ac43be07d, d340de8eae4f03ef553a167e34b0afa032ed3e95, a13d3989f096497634ee0178a8a724e338c48a02, e910a1731fc36930d63644ba6e35a130c0938035, ba730fc369aa65c71b58fe97ebf43e6cc936e4ad.
- Source commits: 8a5ffb22e55be12f4d54d2624ab145611733a789, 55cba4ae63166367308e019ba849d6607838eda8, f3aa06763cd7a8b89d4d9629ad1bb9c60dda487a, 9827fdaf9b017a4ad193664077aa4200e75a84ab, b3bbc7260257be12f703feb29f6f221817133782, 3ffdbd506001ebfc152f3be2afcf7a2a68e8b6bb, 4b7018e9ed6c65edf7689a775ca82b6c80ea9537, 472db700a280bdc6852f8f8f65938cc6fa22c857, 14b7df786ab9fabf5e3f6419e40e72057d2077f9.
- **Validation:** pending local execution; no PASS is claimed. Required focused command: pytest -q backend/tests/test_task_runner_computer_use_session_admission.py backend/tests/test_computer_use_session_store.py backend/tests/test_computer_use_approval_api.py backend/tests/test_computer_use_operation_terminal_verification.py. If focused tests pass, run pytest -q backend/tests.
- **Status:** Manifest admission/persistence is source-implemented; CU-A remains PARTIAL and CU-B remains BLOCKED. Independent Task postcondition verification, durable completion attestation, dedicated non-success terminal transitions and Desktop/macOS E2E remain open. Preserve local Desktop changes and backend/data / data/ runtime artifacts.

---
## 2026-11-14 — ADR-080 Desktop trusted-completion boundary validated

Developer-reported validation on local checkout `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`: `flutter test test/native_inference_service_test.dart` returned **46 passed**; `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` reported **3 files, 0 changed**. Backend focused approval/Operation API tests returned **71 passed, 8 subtests** and full `backend/tests` returned **2,959 passed, 11 skipped, 451 subtests** in developer-supplied terminal output; exact Backend test checkout SHA was not included. The initial Desktop run's one prompt wording failure was corrected by commit `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`. Local edits in `desktop/lib/main.dart`, `desktop/test/native_inference_service_test.dart`, and generated `backend/data/` / `data/` artifacts were preserved and remain uncommitted. CU-A remains PARTIAL; CU-B remains BLOCKED. Backend-owned completion attestation, independent Task postcondition verification, dedicated non-success terminal transitions and Desktop/macOS E2E remain open. Full provenance: `history/VALIDATION_LOG.md`.

---

## 2026-11-14 — ADR-080 CU-A immutable Request/Session recovery identity fence validated

The durable RequestState and Session must retain and match the complete admission identity before terminal reconciliation. The Backend now checks Request ID, Conversation ID, Provider ID, Computer Use Provider ID, Model ID, Provider fingerprint and Computer Use opt-in; read-only Operation recovery additionally checks Session Request ID and current policy fingerprint. Mismatches fail closed before verifier invocation or Session mutation.

Developer-confirmed checkout: `43e0d6cf8374b4bc819451879121d2718c13d54d`. Focused regression suite: **134 passed, 11 subtests passed**. Full `pytest -q backend/tests`: **2,959 passed, 11 skipped, 451 subtests passed**. Exact commands, commit provenance and acceptance limits are recorded in `docs/history/VALIDATION_LOG.md`. This is Backend regression evidence only—not live macOS/TCC or Desktop E2E acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. Existing local `backend/data/` and `data/` artifacts were preserved.

Source/test commits: 2323f6ed258e3ca894f54feb3af16f47c12118e8, 30aa17edd8500518e1a2018175c5a2506eaf54c2, f2d81391ab2104cdb86d5fb2c2402b22a7f1d3f6, aad9cdd00c410cb634ac2a26202b5ba96d46cc03, 623c5bedcfcbfc0df4c04903954bce5cc5cc26bb, 43e0d6cf8374b4bc819451879121d2718c13d54d. The following documentation-only synchronization is not tested.

---

## 2026-11-14 — ADR-080 CU-A Operation terminal recovery and Session reconciliation (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Existing Operation terminal verification now resumes from a narrowly marked unknown/verifying state after Action-level reconciliation. Every Action must remain independently succeeded and backed by exact durable Evidence.
- Recovery validates the durable Session active Operation and immutable Request/Conversation/Provider/Model bindings. It does not replay native Actions and permits read-only verification after the Operation deadline.
- After durable Operation success/failure, Session state is advanced with revision/CAS using OperationVerified or Reconciled; a terminal parent Request is then applied. Crash replay repairs the Operation/Session cross-store gap.
- Regression coverage includes terminal Request recovery, verifier retry, binding mismatch, verified Operation failure and cross-store crash repair.
- Source and test commits: see implementation/IMPLEMENTATION_STATE.md. Developer-reported validation on exact checkout `0ff03dce9b5206be18b155bc399b255073fe5d68`: focused regressions **129 passed, 11 subtests passed**; full Backend suite **2,954 passed, 11 skipped, 451 subtests passed**. CU-A remains PARTIAL and CU-B remains blocked; exact commands and provenance are in `history/VALIDATION_LOG.md`.

## 2026-11-13 — ADR-080 CU-A Action-level reconciliation validation PASS (DEVELOPER-REPORTED)

- Focused Backend tests: **68 passed, 6 subtests passed in 0.80s**.
- Full `backend/tests`: **2,945 passed, 11 skipped, 451 subtests passed in 16.65s**, zero failures.
- Action-level Launch/Focus unknown-outcome reconciliation is validated. Conflicting terminal outcome rewrites remain rejected; identical outcome/Evidence replay is idempotent.
- Whole-Operation goal verification and Session finalization remain open. CU-A remains PARTIAL; CU-B remains blocked. Full evidence: `history/VALIDATION_LOG.md`.

## 2026-11-13 — ADR-080 CU-A Action reconciliation increment (LOCAL VALIDATION PENDING)

- Added a durable single-use dispatch marker and a read-only recovery path for unknown dispatched Launch/Focus Actions. Reconciliation never replays an Action and persists exact verifier Evidence.
- Unknown Action without a dispatch marker and unsupported Action types remain fenced. A successful Action reconciliation does not imply Operation or Session completion; whole-Operation verification and Session finalization remain open.
- Authenticated local endpoint: /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/reconcile.
- Source/test commits and boundaries: see implementation/IMPLEMENTATION_STATE.md and roadmap/CURRENT_PHASE.md.
- CU-A remains PARTIAL; local validation of this increment is pending. CU-B is blocked.

# Computer Use — Current Project Context (2026-11-13)

- Current architecture decision: [ADR-080](03_ARCHITECTURE_DECISIONS.md#adr-080--task-level-computer-use-session-and-unified-provider-tool-contract).
- Sole normative Computer Use contract: [COMPUTER_USE_SESSION_CONTRACT.md](protocols/COMPUTER_USE_SESSION_CONTRACT.md).
- Comprehensive implementation inventory: [COMPUTER_USE_ARCHITECTURE.md](computer-use/COMPUTER_USE_ARCHITECTURE.md).
- ADR-076 and ADR-079 are historical records, not current contract authorities.
- Session domain/state machine, durable snapshot/event store, Task API/TaskRunner admission, Request lifecycle recovery and Operation-to-Session terminal reconciliation exist in source; generic Provider Tool Interface and feedback/replanning remain unimplemented. CU-A is partial.
- The existing `/api/v1/computer-use/sessions` endpoint registers a Request-bound bootstrap state; it is not a durable Task Session.
- The default durable Operation Action catalogue currently enables Launch and Focus only.
- Live TCC, API/Local image delivery and full Desktop E2E remain separate acceptance gates.



## 2026-11-13 — ADR-079 Batch 2 Local Ollama Vision final image-egress revalidation

- Source commit `08dfb483dc2b967d2f68e4d6922775a544041af2` adds Local Ollama Operation/request/deadline/consent/evidence validation before visual evidence access and a mandatory final revalidation callback after model Vision-capability discovery, immediately before the image-bearing generation request. Image inference without the callback fails closed.
- Test-only correction commit: `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`.
- Developer-reported local validation on exact checkout `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`: `pytest -q backend/tests/test_native_inference_api.py` — **45 passed, 18 subtests**; `pytest -q backend/tests/test_ollama_inference.py` — **7 passed, 3 subtests**.
- Focused Backend PASS only. Live Ollama image delivery, macOS Screen Recording TCC/capture, remote API image disclosure, Desktop/macOS E2E and overall ADR-079 acceptance remain open. ADR-079 remains in progress; no production Action is enabled.
- Exact commands, provenance and acceptance boundaries: `docs/history/VALIDATION_LOG.md`. Preserve all local `backend/data/` runtime artifacts. This documentation-only synchronization is not tested.

## 2026-11-13 — ADR-079 API Vision deadline and cancellation fences (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Source implementation commits: `3c2e38e780b528d776475879b71c8a941e3595ca` adds fail-closed Operation deadline validation, RequestState revalidation before evidence access and immediately before remote image disclosure, and durable Operation identity/status/deadline revalidation before the typed API Vision adapter. Test commit: `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1` adds expired-deadline, cancellation-race and exact-destination success regressions.
- The earlier active-RequestState guard remains in force: only `awaiting_computer_use` requests bound to the exact Operation/provider/model may proceed. Invalid or expired Operation deadlines are rejected before Provider lookup or evidence access. Cancellation or a changed/terminal Operation detected during preparation is rejected before image egress.
- Developer-run command from repository root: `pytest -q backend/tests/test_computer_use_operation_api.py`.
- Result supplied by the developer: **20 passed, 6 subtests passed in 0.49s**; zero failures.
- Evidence provenance: terminal output and `git status --short --branch` were supplied by the developer. The branch reported `main...origin/main` with no ahead/behind marker; the output did not include `git rev-parse HEAD`, so the exact local checkout SHA at test time is not independently proven. Remote `main` was verified at `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1`.
- Acceptance boundary: PASS for the named Backend API test module only. This does not establish full Backend/Desktop regression, live API image delivery/privacy, Local-model vision delivery, live Debug macOS/TCC attribution, native UI effects or end-to-end observe/act/verify acceptance. ADR-079 remains in progress; no production Action is enabled by this increment.
- No `backend/data/` files were changed. Preserve the developer's local runtime artifacts.
---

## 2026-11-12 — ProcessManager cancellation tombstone capacity focused validation

- Source commit: `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1`; bounded the per-manager cancellation tombstone registry at 4,096 entries while preserving TTL expiry and all unexpired cancellation state.
- Active request IDs reserve tombstone capacity. Capacity exhaustion rejects new inactive tombstones fail-closed; RequestWorker/RequestStateManager do not falsely transition a request to cancelled when latch admission fails. No process-wide execution gate was added.
- Developer-reported focused validation on the exact source commit: ProcessManager **19 passed in 1.28s**; RequestWorker and RequestState persistence **28 passed in 1.54s**. Exact commands and provenance: `docs/history/VALIDATION_LOG.md`.
- This is 47 focused Backend tests only. Live Quartz/CGEvent, TCC attribution, live macOS cancellation/deadline, packaged-app behavior, Desktop/macOS E2E and overall ADR-076 Batch 7 acceptance remain open. The default durable Action catalogue remains Launch/Focus only.
- Documentation-only synchronization; this docs commit is not tested. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 cancellation/deadline fencing focused validation

- Request cancellation now latches synchronously against helper spawn, records a bounded request-scoped tombstone to close the cancellation/spawn race, and terminates an active request-owned helper. Durable Operation Action cancellation is accepted while retaining the Action fence; duplicate RequestWorker latching and cancelled Operation scope release are prevented.
- Operation execution rechecks durable request/Operation state and deadline after target revalidation. The native helper receives the exact Operation deadline and checks it immediately before native event posting.
- Source commits: `f837fa1196049880d31cdda0a8aa2a2ff098f094`; regression correction `87093266442336c7de321c90e35d01cd0c3f80d3`.
- Developer-reported local validation on exact checkout `87093266442336c7de321c90e35d01cd0c3f80d3`: **95 passed, 7 subtests passed in 2.94s** across five focused Backend modules. Full command and evidence boundaries: `docs/history/VALIDATION_LOG.md`.
- This is focused unit/regression evidence, not proof of live Quartz/CGEvent delivery, real TCC attribution, live macOS cancellation/deadline, packaged-app behavior or Desktop/macOS E2E. Default durable catalogue remains Launch/Focus only; CLICK/PRESS_KEY/TYPE_TEXT remain disabled. **Batch 7 remains open.**
- Documentation-only synchronization; no tests or other validation were run for this docs update. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 candidate Action descriptor contracts (FOCUSED BACKEND VALIDATION PASS)

- Backend candidate descriptors, semantic intent guards and Desktop canonical effect/postcondition mappings were added for bounded `CLICK`, Tab-only `PRESS_KEY` and `TYPE_TEXT`.
- Developer-reported local validation on source checkout `40d0b63d0cc4367bab2956f9ce30560b7d2bf753`: **45 passed, 27 subtests passed in 0.22s** across the Action descriptor builder, catalogue and Operation admission suites. Exact command and provenance: `docs/history/VALIDATION_LOG.md`.
- Candidate metadata does **not** activate these Actions. The production default catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain unavailable until each complete runtime, target, policy/capability, cancellation and independent-verifier contract is accepted.
- Live Quartz/CGEvent, TCC attribution, live cancellation/deadline, packaged-app and Desktop/macOS E2E acceptance remain open. Batch 7 is incomplete. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 Desktop interaction orchestration (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Validated source checkout: `941af91b8e88fb0af905e3669a4f532befb06ace` on `main`. The developer fetched and fast-forward checked out this exact HEAD before running the focused Flutter tests.
- Developer-run command from `desktop/`: `flutter test test/native_inference_service_test.dart test/services/computer_use_operation_runner_test.dart`.
- Result: **60 tests passed**; Flutter reported `All tests passed!`.
- Covered Desktop scope: bounded semantic target-resolution prompt construction and strict response parsing; AX observation sanitization; Local-provider/model identity binding; Operation Runner support for semantic CLICK, Tab-only PRESS_KEY and sole-action TYPE_TEXT; target/action parameter binding against Backend admission receipts; fail-closed behavior for malformed, changed or mismatched target data.
- Evidence provenance: command and terminal output were supplied by the developer from the local Mac. The assistant did not execute tests. No test duration was included in the supplied output.
- Acceptance boundary: this is focused Desktop unit-test evidence only. The Backend durable Action catalogue remains closed to CLICK, PRESS_KEY and TYPE_TEXT (Launch/Focus remain the only enabled entries); therefore this Desktop integration seam does not itself make those Actions executable. Live Quartz/CGEvent effects, macOS TCC attribution, live cancellation/deadline, packaged-app behavior and full Desktop/macOS E2E remain unvalidated. Batch 7 remains incomplete.
- No formatter, analyzer, compile, build, smoke test or additional validation was run. This evidence does not imply full-suite acceptance. Preserve all local `backend/data/` artifacts.

---

## 2026-11-11 — ADR-076 Batch 7 observation freshness fixture regression validated

- Developer-confirmed checkout: `aed10774ec2d7b452f13fe397c06dba400b12d97`.
- From `backend/`, `pytest -q tests/test_computer_use_adapter_hardening.py tests/test_macos_computer_use_adapter.py` — **64 passed, 3 subtests passed in 0.11s**.
- The test fixture now uses a current UTC observation timestamp; the Production 30-second freshness guard was not changed. Detailed evidence and limits: `docs/history/VALIDATION_LOG.md`.
- This is focused validation of two Backend modules only. Live Quartz/CGEvent, TCC attribution, cancellation/deadline, Desktop/macOS E2E and full Batch 7 acceptance remain open. The default durable Action catalogue remains closed to new Actions.

---

## 2026-11-11 — ADR-076 Batch 7 semantic checkbox CLICK / Tab verifier validation

- Semantic CLICK is restricted to AXCheckBox and requires an independently verified boolean state transition. PRESS_KEY is restricted to Tab on a freshly revalidated focused semantic control and requires independently verified movement to another focused control.
- Developer-reported focused local validation passed across six Backend modules: **104 passed, 1 skipped, 7 subtests passed**. Exact commands and limitations: `docs/history/VALIDATION_LOG.md`.
- Tested checkout SHA was not present in the terminal output and is not inferred. Live Quartz/CGEvent, macOS TCC, cancellation/deadline and Desktop E2E remain open. The default durable Action catalogue remains closed.

---

## 2026-11-11 — ADR-076 Batch 7 TYPE_TEXT Operation integration and independent verifier (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Trusted approved text is now composed from the Operation-owned payload binding. Resolution checks exact Operation/request/conversation identity and digest, active admitted TYPE_TEXT Action ledger entry, executing Operation state, and the narrow TYPE_TEXT-only scope/effect/count envelope.
- The authenticated approval content-preview endpoint exposes the exact text for local review before approval. Desktop blocks approval when a content-bound Operation cannot present and verify that preview; metadata alone is not treated as visible approval content.
- Native TYPE_TEXT dispatch is integrated with the durable Action execution path and returns a target identity locator without plaintext. Independent verification uses the trusted approved-text digest/byte length, a fresh request-owned baseline observation, sensitive-target rejection, exact process/window/element identity and fresh AX read-back. If the value pre-existed, verification remains UNVERIFIED. Evidence stores hashes/lengths only.
- Source commits include `c13f0df9fd30107c0ea1ce4b50f710fe8cfef949`, `404cb7d379f6ee40de98fc64d113256f726111e0`, `1268512bc085a876dce114c9d00f53d57e09e84a`, `4aa13ef478aa0ba7869c88b603004c5757660d37`, `f70d2094671645258bd0d24c775ae1f3d60745e9`, `7789dd975781b14c8efc584413fd6c163dcf1aa6`, `a78c0e9776211385ad3d9f12097c83d3dc473cc3`, `6222b76ed06bb32a7bc2ad0ccd350bafe680b108`, `20c7c97b295a79bcee0cd22e444e583d1b8ed402`, `9795a597853da5765afd9f2fbb403db7ab7df25b`, `e50d561132094958f73e129aa0c01b447c0de052`, `c9a91af75f8f0742c8f6b27434af4051cc186005`, `494e2dc90ed8c000fb48a8285f1bdb26eb37829b`, `1880eeea202b3d4536f781b5e275c60b981af0a1`, `89c49614e8b3795c31667a12ba5d39e5fde1a145`, `d7a7dc68dae6dc0039d1c894da9d1368c9250897`, `e7a4786089dcca0205887ad7fa22990bddbed69e`, and correction `03938a6250bba3aaeac5cead0d58f1a39aab6201`.
- Developer-reported focused local Backend validation: **47/47 passed** across four modules; exact command and limitations are in `docs/history/VALIDATION_LOG.md`. The supplied terminal output did not include the tested checkout SHA.
- CLICK/PRESS_KEY independent verifiers and complete execution paths remain open. No Action catalogue expansion or live Quartz/TCC/UI E2E acceptance is claimed. Preserve `backend/data/`.

---

## 2026-11-12 — Batch 7 native TYPE_TEXT primitive source slice (VALIDATION PENDING)

- Added bounded semantic Unicode event support to the existing fixed-purpose Swift/Quartz helper and Python adapter. Target is revalidated for process/window/element identity, focused editable text role, secure control and sensitive metadata markers; helper receipts remain `dispatched_unverified`.
- Added a fail-closed trusted approved-text resolver seam: absent resolver or text mismatch rejects before native dispatch. Production binding to immutable Operation digest/content is not yet composed.
- No Durable Operation/ActionExecutor integration, catalogue expansion or independent Action verifier has been added. CLICK, PRESS_KEY and TYPE_TEXT remain unavailable in the production Operation catalogue. Source validation is pending; no tests or validation commands were run. Preserve `backend/data/`.

## 2026-11-12 — ADR-076 Batch 7 scope accepted

- Batch 7 is explicitly scoped by ADR-076 Amendment D to integrate and validate CLICK, PRESS_KEY and TYPE_TEXT through the existing immutable Operation path, with independent action-specific verification and live macOS/TCC E2E.
- TYPE_TEXT is approved only for exact, bounded, non-sensitive text visible in and bound to the approved Operation. Credentials, passwords, OTPs, tokens, recovery/payment/security-sensitive values and secure/ambiguous fields remain prohibited. No clipboard/pasteboard fallback.
- No Action is enabled until its full trusted runtime and verifier contract is complete. Existing approval, target freshness, Backend authority, TCC, local-only visual evidence, cancellation, fencing and no-replay invariants remain mandatory.
- Scope is accepted; implementation has not started. See ADR-076 Amendment D. Preserve backend/data/.

## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Source and direct/regression test implementation is committed on `main`: `88a248d252ce9366f16dcd7178b2b178dbff56e6` and hardening follow-up `e636babb4d8192730db8a0b7403769b8ecd01abe`; scope was recorded in `928cbe67843a4bfc63014f53f22a8edb188d9f99`.
- Backend catalogue metadata now declares trusted prior-Action dependencies. Durable Operation admission checks those prerequisites atomically: when Launch is in the approved Action scope, Focus requires a previously succeeded, independently verified Launch ledger entry with evidence. Focus-only Operations remain supported.
- Compound launch-and-focus intent is recognized only when the latest User turn explicitly requests both actions for the same application; launch-only intent does not imply Focus.
- The existing Desktop runner remains the sequential coordinator. No new Action type, API route, approval surface, mutable Operation scope, retry/replan, native-input/TCC capability or `backend/data/` change was introduced.
- Developer-reported local focused validation on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`: Backend **131 passed, 48 subtests passed**; Flutter **32 tests passed**. Exact commands and acceptance boundaries are recorded in `docs/history/VALIDATION_LOG.md`.
- Status: Batch 6 source, tests and focused local validation complete. This is not full-suite, live macOS/TCC, native-dispatch or end-to-end Computer Use acceptance; those remain Batch 7 gates. Preserve `backend/data/`.
## 2026-11-12 — Computer Use contract authority and implementation workflow

- **Only open normative Computer Use contract:** ADR-076, in `docs/03_ARCHITECTURE_DECISIONS.md`. Other Computer Use contract documents have been closed/retired or are historical explanatory/acceptance records; none may independently define runtime behavior.
- ADR-076 Amendment C is the controlling Batch workflow: complete every code and direct/regression test-source change in the whole Batch before running tests; run no tests/format/analyze/compile/build commands during coding; after implementation, run only essential local tests on the developer's Mac, one step at a time. The developer executes each command and returns its output before the next step is issued.
- Batch 2 source and direct/regression test changes are implemented. Developer-reported focused local validation passed: 40/40 Backend tests and 35/35 Flutter tests (75/75 total) on checkout `f4c46f7d3166ac2d9004d595fb61b41c7aa65926`. Live macOS ScreenCaptureKit/TCC and end-to-end acceptance remain open.
- Security invariants remain unchanged: Backend authority, one approval per immutable Operation, per-Action validation/admission/fencing, request-scoped controls, no process-wide Execution Gate, local-only Visual Evidence, no automatic replay of unknown side effects, and preservation of `backend/data/`.

---

## 2026-11-11 — Native GGUF local inference smoke acceptance (MACOS DEBUG; DEVELOPER-REPORTED PASS)

- On Apple M4 / macOS arm64, the bundled llama.cpp executable passed its bundle verifier and generated text from `dolphin3-ollama.gguf` both through standalone CLI and direct Backend API.
- Direct `POST /api/v1/native-inference/gguf/generate` returned HTTP 200 with `status=completed`, `model_loaded=true`, and a non-empty response. The subsequent status reported `verified_for_generation=true` and `ready_for_generation=true`.
- This closes only the tested Debug-bundle GGUF runtime/API smoke slice. Automated suites, full Desktop UI E2E, Release distribution signing/notarization, Windows, all-engine support and overall Native Inference / Phase 25.7 acceptance remain open.
- Evidence, exact model/runtime identity, observed device and limitations: `docs/history/VALIDATION_LOG.md`. Runtime packaging contract: `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md`.

---

## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime (SOURCE IMPLEMENTED; FOCUSED LOCAL TEST VALIDATION PASS; LIVE macOS/TCC AND E2E OPEN)

- The controlling Batch 2 is **Accessibility + local Visual Capture with separate explicit consent and independent lifecycles**, as specified in ADR-076.
- Existing AX implementation is reused: `MacOSAccessibilityObserver`, the trusted Swift helper, ADR-078 global inventory and request-scoped `ObservationSnapshotRegistry`.
- Source implements the Backend-bound separate default-off consent flow, independent AX/visual lifecycle and bounded local visual-evidence store. The Operation Boolean `local_capture_allowed` remains request metadata only; text Evidence MIME validation remains unchanged.
- Prior macOS process-identity hardening and its developer-reported 34/34 focused tests are reclassified as separate maintenance work, not Batch 2 acceptance.
- Visual capture requires Backend-verified per-Operation Desktop consent and Screen Recording TCC for the actual capture client. AX Accessibility TCC is independent. Image bytes remain local and excluded from Provider inference/context, conversation history, logs and telemetry.
## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime (FOCUSED LOCAL TEST VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `f4c46f7d3166ac2d9004d595fb61b41c7aa65926` (the developer confirmed this HEAD before running the focused suites; both test commands ran in that checkout).
- **Backend command** (from `backend/`):
  ```bash
  python -m unittest \
    tests.test_computer_use_visual_evidence_store \
    tests.test_computer_use_dual_observation_runtime \
    tests.test_computer_use_operation_store \
    tests.test_computer_use_operation_api \
    tests.test_task_api_cancellation \
    -v
  ```
  **40 tests PASS**, 0 failures/errors; reported runtime `0.090s`, final result `OK`.
- **Flutter command** (from `desktop/`):
  ```bash
  flutter test \
    test/computer_use_operation_service_test.dart \
    test/services/computer_use_operation_runner_test.dart \
    test/services/macos_visual_capture_service_test.dart \
    test/widgets/conversation_timeline_test.dart
  ```
  **35 tests PASS**; Flutter output: `+35: All tests passed!`.
- **Combined focused result:** **75/75 tests PASS** across the five Backend modules and four Flutter suites. The initial Backend invocation used `backend.tests.*` while already inside `backend/` and failed module import; the corrected `tests.*` invocation above ran the actual tests successfully.
- **Coverage represented:** bounded/in-memory Visual Evidence storage and PNG validation; independent AX/visual modality lifecycle, deadline and cancellation; Backend-bound explicit consent/digest checks; API result isolation and image-byte non-disclosure; cancellation cleanup; Desktop consent/runner/transport/native-channel contract and timeline regressions.
- **Evidence provenance:** commands and outputs were supplied by the developer from the local Mac terminal. The assistant did not execute these local tests.
- **Acceptance boundary:** focused local test validation PASS only. No full Backend/Flutter suite, formatter, analyzer, compile/build, live ScreenCaptureKit capture, actual responsible-client Screen Recording TCC attribution, or end-to-end Computer Use run is evidenced here. **Live macOS/TCC and E2E acceptance remain OPEN.**
- **Safety:** no `backend/data/` artifacts were cleaned, reset, staged or modified by this documentation update; no runtime source or test source was changed.
- Native macOS/TCC and end-to-end acceptance remain open. Preserve `backend/data/`; no global Execution Gate or Action catalogue expansion.

---

## 2026-11-12 — ADR-076 implementation governance and Desktop runner correction

- ADR-076 Amendment B now requires a bounded-batch workflow: complete all code, integration and direct/regression tests for a Batch before its primary validation run. Avoid repeated full-suite runs after individual code edits.
- After a failure, fix the relevant boundary and rerun the failing tests plus necessary regressions. Validation PASS requires actual developer-run local evidence.
- Work directly on main with latest-SHA compare-and-swap updates; no Worktrees; preserve backend/data/.
- Desktop runner correction commit: a7aad8722a0fc348fed73e42fb95dba8d96033aa. Invalid admission responses before Execute are no longer reported as possible side effects; regression source added.
- **Developer-reported focused local validation PASS:** four Flutter suites passed **70/70 tests** on checkout HEAD `5ab37f64f3555e4203ba5ae2d026b1a17d58e754`; analyzer reported 27 info notices, zero errors/warnings; `git diff --check` completed without errors. Five Desktop files were formatted before tests. Native macOS/TCC and end-to-end acceptance remain open.
- No Action catalogue expansion, native input/screenshot path, or process-wide Execution Gate was introduced.

---

## 2026-11-10 — ADR-076 Amendment A Backend focused validation PASS (DEVELOPER-REPORTED)

- Tested checkout: `4f7556ce670be8b5089a7445302b4c63eeee73d5` (`main`, matching `origin/main`).
- Six focused Backend modules covering execution use case, Operation Action execution, terminal verification, Operation API, approval API and AgentContainer composition — **108/108 tests PASS**.
- `python -m compileall -q agent api core tests main.py` completed without reported errors.
- `git show --check --oneline HEAD` completed without reported whitespace errors.
- The shell was already in `backend/`; the extra `cd backend` failed harmlessly, and tests/compileall continued from the correct directory.
- This is focused regression evidence only. Full Backend suite, Desktop Action runner validation, macOS/TCC and end-to-end acceptance remain separate and open. No `backend/data/` changes were reported.

---

## 2026-11-10 — ADR-076 Desktop Action lifecycle orchestration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Source implementation commit: `ffaacc9a055292985c05818dbe8a02daf14e0b41`.
- The Desktop emits one Operation proposal only for goals fully expressible by the Backend's current `LAUNCH_APPLICATION` / `FOCUS_APPLICATION` descriptor catalogue. Other effects remain on the legacy Action proposal path.
- The Operation card displays the Backend-canonical intent and immutable scope. One explicit approval authorizes the bounded Operation; there are no per-Action approval controls.
- After approval, the Desktop runner reads the canonical Backend envelope and supports exactly one application target, no workspace paths/content bindings, and no visual-capture flags. If both Actions are in scope, launch runs before focus.
- Each Action is admitted with a stable Operation-scoped idempotency key and executed only by the Backend-issued durable Action ID. A dependent Action is submitted only after the prior Action reports verified success. Independent Operation terminal verification runs after the complete Action sequence.
- Safe continuation is exposed only when the durable Action ledger is an empty approved plan or a verified-success prefix. An admitted/unknown Action is never replayed automatically. The Continue control resumes an already-approved Operation and does not create another approval.
- Backend remains authoritative for descriptor construction, intent/policy checks, request fencing, dispatch, evidence and final verification. Legacy Action proposal cards remain intact for effects outside the current Operation catalogue.
- The previous approval-surface baseline has developer-reported focused validation of **62/62 tests** at `313b9ac7b9da62713bd3506cbf3361970e54ba3d` (43 inference/parser + 11 timeline + 8 Operation transport). The new runner and its widget changes have focused regression source added; **local formatting, tests and analyzer are pending**. No PASS is claimed for this new slice.
- **Safety:** no Backend source, Action catalogue, `backend/data/`, process-wide Execution Gate, native input or screenshot path was changed or introduced.

---


## 2026-11-10 — ADR-076 Desktop Operation lifecycle transport validation PASS

The authenticated Desktop Operation lifecycle transport passed its focused 8/8 Flutter tests and targeted analyzer on source baseline `b2eb69e7199f56bf505dce32eb1f5b8a6d3572d4`. The Operation card/single-approval surface was subsequently developer-validated with 62/62 focused parser, timeline and transport tests on `313b9ac7b9da62713bd3506cbf3361970e54ba3d`. The newer Desktop Action orchestration source is implemented but its local validation is pending. Native macOS/TCC and end-to-end acceptance remain open. Backend remains authoritative; no process-wide Execution Gate is permitted.

---

## 2026-11-12 — ADR-076 Desktop Operation lifecycle transport (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added authenticated Desktop Operation lifecycle transport in `desktop/lib/services/computer_use_operation_service.dart`: create, conversation-scoped list/read, approve/reject, constituent Action admission, execution by durable Action ID, and independent terminal finalization.
- The service uses the existing local Desktop bearer authentication, forwards Backend-generated approval/digest identities unchanged, validates bounded identifiers and response envelopes, and never constructs trusted descriptors or dispatches native input itself.
- Added eight mocked HTTP Flutter tests covering each lifecycle route, authentication, conversation scoping, malformed inputs, Backend-declared failures and malformed list responses.
- Desktop Operation card and single approval surface are wired and developer-validated on the later 62/62 focused baseline. The newer Action admission/execution/finalization orchestration is now source implemented in `computer_use_operation_runner.dart`; local Flutter test/format/analyzer validation for that runner remains pending.

- The service is transport-only: Backend remains authoritative for Operation canonicalization, digest/approval identity, Action descriptor construction, durable admission, execution and independent terminal verification.
- No UI migration or macOS runtime acceptance is claimed. Preserve `backend/data/` and do not reintroduce a process-wide Execution Gate.

---

## 2026-11-10 — ADR-076 Batch 1: Operation deadline and restart lifecycle (SOURCE IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS)

- Operation Action execution now checks the immutable Operation deadline before dispatch, rechecks immediately at the native side-effect boundary, and clamps the Action timeout to the remaining whole-second budget.
- If the deadline has elapsed before dispatch, the admitted Action is durably closed as not dispatched, the Operation becomes expired, and the exact request Action/Operation fences are released only after the durable transition. Persistence uncertainty retains the fence; no retry or dispatch is attempted.
- FastAPI startup now recovers durable Operation records first and then fails interrupted persisted request lifecycles, preventing an admitted Computer Use request from remaining indefinitely in awaiting state after restart.
- Added focused regressions for expired-deadline no-dispatch behavior, Computer Use request recovery, and startup recovery ordering.
- Developer-reported local validation on source commit `0f5130ca9c56ea458b8fa69a20589849aadd5b48`: six focused Backend modules, **49/49 tests PASS**; compileall and diff-check completed without reported errors. This is not a full Backend-suite or live macOS acceptance claim. Preserve `backend/data/`.

---

## 2026-11-11 — Separate user-facing apps from background/helper processes (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Implementation commit: `27071d69946bc362991da3fc5f5fefebd6f50446`.

- The diagnostic now classifies macOS processes into user-facing regular applications, accessory background applications and prohibited helper processes; WebKit subprocess bundle IDs and Dart .snapshot workers are explicitly treated as helpers.
- Internal helper/local response schema bumped to v3 with separate applications, background_applications, and helper_processes collections and category counts. Records are grouped by Bundle ID where available; no PID or executable path is returned.
- AX window enumeration is performed only for user-facing applications. Helper/background AX absence or failure does not truncate the main application inventory. The canonical Product Computer Use Action remains projected to public schema v1 and consumes only user-facing applications.
- Updated Backend validation, Desktop validation/UI, focused regression fixtures, ADR-078 Amendment C and diagnostic contract. No Execution Gate, TCC, Action catalogue, Product Evidence, Provider boundary or backend/data/ changes.
- Source has been committed; local Backend/Swift/Flutter validation and a fresh live macOS diagnostic remain pending. Product Chat E2E remains open.

---

## 2026-11-11 — Per-application Accessibility diagnostic status (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Developer-reported live diagnostic: 43 applications, 4 window titles, `status=truncated`; aggregate causes included inaccessible AX window metadata and incomplete application identity.
- Added internal helper / local diagnostic schema v2 with per-application `accessibility_status`: `available`, `no_windows`, `hidden`, `windows_unavailable`, or `identity_unavailable`. Identity-incomplete entries retain a safe app name and nullable bundle ID.
- Backend observer/service and Desktop client/UI validate and display the status; the diagnostic digest includes the new fields. The canonical Product Computer Use Action is explicitly projected to its existing public schema and excludes diagnostic statuses and process identifiers.
- No raw AX errors, retry, activation/input, screenshot/OCR/System Events/CoreGraphics fallback, Provider egress, persistence, Product Evidence expansion, Action catalogue, Execution Gate, TCC or `backend/data/` changes.
- Focused regression tests added; local execution, formatting, analysis and a fresh live diagnostic are pending. Product Chat E2E remains open.

---

## 2026-11-11 — Running-application diagnostic truncation observability (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Live developer report: 36 applications, 3 window titles, `status=truncated`. The previous helper emitted only the status and did not identify the cause; the count ceilings (100 applications / 100 titles) were not reached by the returned payload.
- Source audit identified the helper's truncation branches: global deadline, application/window count ceilings, missing application identity, non-`noValue` AXWindows errors, and the 60 KiB JSON ceiling. The live result alone cannot distinguish which branch fired.
- Added a closed, bounded `truncation_reasons` vocabulary to the Swift helper, strict Python/Backend validation and diagnostic digest, and Desktop display labels. AX messaging timeouts now use the remaining global deadline before each relevant AX query.
- No screenshots, OCR, AppleScript/System Events, CoreGraphics fallback, app activation/input, provider egress, persistence, Product Evidence, Action catalogue, Execution Gate, or `backend/data/` changes.
- New focused tests are authored but not yet locally run. Live re-run is required to establish the actual cause on this Mac.

## 2026-11-10 — ADR-078 Amendment A diagnostic source implemented (VALIDATION PENDING)

- Added dedicated Backend service/route for local-only running-application diagnostic and registered it in FastAPI.
- Added Desktop service and Settings screen. User starts it explicitly; results remain view-memory-only and are labelled diagnostic-only.
- Added focused Backend/Flutter tests, not yet run locally.
- Execution Gate remains default-off; no Action/Operation catalogue changes, Provider egress, inventory persistence or `backend/data/` changes.
- Local tests, Flutter analysis/format, live macOS inventory and helper-process TCC attribution remain pending. Product Chat E2E remains open.

---

## 2026-11-10 — ADR-078 Amendment A accepted (diagnostic implementation pending)

- Accepted a dedicated local-Desktop-authenticated read-only inventory diagnostic contract: `POST /api/v1/computer-use/diagnostics/running-applications`.
- The diagnostic is not a Computer Use Action and must not invoke the execution use case/engine, approval or Operation stores, or TrustedCapabilityRegistry.
- Fixed scope: empty request, Backend-owned maximum 10-second timeout, generated diagnostic ID, one concurrent request, cooldown, bounded text-only response and diagnostic-only SHA-256 checksum.
- No Provider egress, inventory persistence or inventory-bearing logs. Execution Gate remains default-off; Product Chat E2E remains open.
- Architecture/docs only in this step. API, service, Desktop UI and tests are not yet implemented. See the diagnostic contract and ADR-078 Amendment A.

---

## 2026-11-10 — ADR-078 global AX inventory local validation (BACKEND PASS; LIVE ACCEPTANCE OPEN)

- Developer-reported validation on Backend checkout `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`: macOS adapter **52/52 PASS**; full Backend suite **2,666 tests, 0 failures, 11 skipped**; `compileall -q .` and `git show --check` reported no errors.
- Swift helper type-check **3/3 PASS**. Desktop Accessibility focused test **9/9 PASS**; Flutter analyze has **17 info-level lints**.
- In-app MyAgent Runner permission status: Accessibility Granted; Screen Recording Granted; Automation confirmed because System Events responded.
- Live global inventory output/evidence and ADR-073 E2E acceptance remain OPEN. Execution Gate default-off; preserve `backend/data/`. See Validation Log, Implementation State and the running-application discovery contract.
- Safe-validation review found no supported independent product-path invocation while the process gate is default-off. Direct Swift-helper execution is diagnostic only and cannot prove Backend request/approval/evidence binding. Do not bypass the gate; a narrowly scoped approved validation design is required before live acceptance.

---

## 2026-11-10 — Backend global macOS AX inventory batch (HISTORICAL STATUS; SUPERSEDED BY LOCAL VALIDATION PASS)
- Added a separate target-free `observe_running_applications` action for explicit global application/window-title inventory requests. The existing `OBSERVE_UI_TEXT` target-specific intent guard is unchanged.
- macOS discovery uses NSWorkspace + AXUIElement through the trusted helper, with 100-app / 100-window bounds, timeout, truncated/unavailable outcomes, and request-bound digest evidence.
- Added focused regression tests. At the time of this entry, local execution was pending; the subsequent developer-reported validation PASS is recorded in the latest entry above and Validation Log. See ADR-078 and [Global Running-Application Discovery Contract](protocols/COMPUTER_USE_RUNNING_APPLICATIONS_DISCOVERY.md).
- This Backend source batch does not close ADR-073 live Debug TCC or E2E acceptance. Execution Gate remains default-off; preserve `backend/data/`.

---

## 2026-11-10 — B1B Backend suite PASS; next gate is local macOS/TCC acceptance

- Tested source commit: `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Developer-reported full Backend discovery from `backend/`: **2,649 tests, 0 failures, 11 skipped, 12.605 seconds**.
- B1B authenticated Operation Action lifecycle API is implemented. The full Backend unit-test gate is PASS; this is not macOS/TCC or end-to-end product acceptance.
- Next acceptance boundary: Batch 2H / ADR-073 local Debug macOS acceptance. Follow `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md` and capture actual Accessibility/Automation responsible-process evidence, harmless approved application-control results, text-only observation, and lifecycle/fail-closed behavior.
- Execution Gate remains default-off; preserve `backend/data/`; do not add screenshot fallback or Provider media disclosure.

---

## 2026-11-10 — Full Backend suite PASS; platform acceptance remains open

- Current `main` HEAD: `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Developer-reported local full Backend discovery: `python -m unittest discover -s tests -v` from `backend/` — **2,649 tests, 0 failures, 11 skipped, 12.605 seconds**.
- The preceding full-suite failure was isolated to the mapping-order test comparing distinct generated Operation IDs. The test now holds that ID constant; production identity generation and digest binding are unchanged.
- Full Backend unit-test validation is PASS. Formatter, packaged macOS/TCC and live OS action acceptance remain open. Execution Gate stays default-off; preserve `backend/data/`.

---

## 2026-11-10 — B1B authenticated Operation Action lifecycle API (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- Added local-Desktop-authenticated routes for constituent Action admission, execution and Operation terminal verification:
  - `POST /api/v1/computer-use/operations/{operation_id}/actions`
  - `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/execute`
  - `POST /api/v1/computer-use/operations/{operation_id}/finalize`
- Admission accepts only the Action name and parameters plus the exact Operation/request/approval identity and idempotency key. The API constructs the fixed Backend-owned Computer Use Action envelope (30-second timeout; non-destructive flags false); the trusted descriptor builder and atomic RequestStateManager admission coordinator remain authoritative.
- Execution consumes only the durable admitted Action ID and exact identity tuple through the existing OperationActionExecutionUseCase. Finalization delegates to the independent OperationTerminalVerificationUseCase.
- The process execution gate is checked before Action admission/execution; a disabled gate creates no durable Action claim. Every route inherits the router's local Desktop bearer authentication. No Provider-facing route or caller-supplied descriptor/attestation was added.
- Scope remains exactly `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; no Action allowlist expansion, OS input dispatch, TCC change or `backend/data/` modification.
- Added `backend/tests/test_computer_use_operation_api.py` for fixed Action envelope construction, gate-off admission, exact identity handoff, finalization handoff and local-client authentication.
- **Developer-reported local validation:** at tested source commit `15cde220e7151eaacbdb51f9e2ef8fee6374fc50`, the Operation API suite passed **7/7**. Related regression suites passed **99/99** on immediate predecessor `f64467d28c27489d1c9567c7e805e63c624d434b`; those 99 tests were not run on the API commit itself. On `15cde220`, `python -m compileall -q agent core tests` completed without reported errors and root `git diff 965187bd3834cecb51b5f85fc914beffd1ddc2ed..HEAD --check` was clean.
- Full Backend suite, formatter, packaged macOS/TCC acceptance and live OS action acceptance remain unreported. This is focused validation only; no end-to-end product acceptance is implied. Preserve local `backend/data/`; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-10 — Operation Terminal Verification and Atomic Finalization (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- Implementation commit: `5b326d5b8f94b4f4608145ea04bd18787af94a23` on `main`.

- B1B post-fix developer-reported local validation at commit 965187bd3834cecb51b5f85fc914beffd1ddc2ed: OperationEvidenceStore 5/5 PASS; integration selection 74/74 PASS; five earlier Action execution/admission failures rerun individually 5/5 PASS (included in the 74). This is 79 distinct tests / 84 executions. Exact shell command strings were not supplied; full suite, compileall, formatter and diff-check were not reported.
- Added an internal terminal-verification service that revalidates every durable Action evidence record, atomically enters verifying to block further Action admission, and independently verifies the exact approved Operation success conditions using read-only local application-state evidence.
- Operation-scope evidence is persisted before terminal state. Verified success and verified failure are atomically persisted; verifier/persistence/cancellation uncertainty becomes unknown. Request scope is released only after durable terminal persistence, with the short terminal write serialized against request cancellation.
- Current verifier scope: one approved application target; application_running and application_focused only. Internal AgentContainer factory defaults disabled.
- No HTTP route, Provider surface, Action allowlist expansion, OS input dispatch, execution-gate enablement or backend/data/ change.
- Developer-reported local validation: terminal verification 9/9, Action admission 7/7 and AgentContainer composition 15/15 passed at `9bbe087f8e4e0502b2e6ec0d914f60cf901f6ac3`; compileall completed without reported errors. After pulling `f64467d28c27489d1c9567c7e805e63c624d434b`, Operation store passed 16/16 and diff-check was clean. The intervening commit changed only the test fixture and documentation whitespace. Full Backend, formatter and live macOS/TCC acceptance remain open. Status: FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN.
- Next source-backed gap: authenticated local-Desktop API integration for Action admission/execution and Operation finalization. Existing trusted builder, admission coordinator, executor and terminal verifier are internal only. Keep execution default-off, preserve local-client authentication and the two-Action allowlist, and add no Provider-facing route.
- Contract: docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md; evidence: docs/backend/COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md; handoff: docs/implementation/IMPLEMENTATION_STATE.md.

---

## 2026-11-09 — B1B failure-path corrections (SOURCE UPDATED; LOCAL RETEST PENDING)

- Corrected the Operation Action executor's evidence-reader invocation to honor the trusted reader's keyword-only `request_id` and `content_ref` contract. Previously the positional call raised `TypeError`, which was caught as an evidence-persistence failure and incorrectly downgraded verified success/failure outcomes to `unknown`.
- Corrected Request Fence persistence-failure handling in the admission coordinator: unwrap the nested durable ledger `entry` returned by the RequestStateManager claim callback before reading `action_id` and `action_digest`; transition that exact durable Action claim to `unknown`.
- Existing focused tests already exercise both contracts: the execution fixture exposes a keyword-only `read_evidence`, and the admission failure test asserts Operation and Action ledger statuses become `unknown`. Test expectations were not weakened or changed.
- Developer-reported pre-fix local validation: Evidence Store 5/5 passed; integration selection 69/74 passed with five failures; all five failures reproduced individually. Source review identified the two implementation defects above.
- **Post-fix local validation: PENDING.** No local test, compile, formatter, runtime, diff-check or macOS/OS action was run by the assistant. Do not claim a post-fix PASS until the developer runs the focused and integration suites.
- Execution Gate remains default-off. No HTTP route, capability expansion, OS dispatch or `backend/data/` change.

---

## 2026-11-09 — B1B Durable Operation Evidence Store (SOURCE UPDATED; VALIDATION PENDING)

- Added persistent, immutable Operation-scoped evidence records with exact Operation/request/conversation/Action/digest bindings and read-time SHA-256 verification.
- Final storage hardening: Action name, approved-parameter digest, postcondition match and dispatch timestamp are durable; storage is bounded to 10,000 records / 256 MiB and rejects symlinked roots/records. Latest production-source hardening commit: 4e239293d97534bfb53cafb347ba3b776c3c8fb2; latest focused-test commit: d5459b529b861190718a0087281631469f8f8b68.
- The trusted Action executor persists verified evidence before writing a verified Action ledger outcome; evidence failures become unknown. Operation-scope evidence storage is available for the future terminal verifier, but no terminal verifier is composed yet.
- Contract: backend/COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md. Decision: ADR-077.
- Tests added but NOT RUN; compile/formatter/runtime/diff-check NOT RUN. No PASS claim. Execution Gate remains default-off; no HTTP route, OS action or backend/data/ change.
- Next: Operation Terminal Verification Service and atomic finalization orchestration, after validation authorization.

**Follow-up commits:** `a5e005c7821c2ba5997d5b9a5f909ec9cb7e5b9f` moves terminal ledger replay ahead of active-fence validation so completed/failed/unknown Action retries are read-only and never redispatch; `254d26ad2f333cf7da5e555db9139e5a9424429c` adds its regression case. The Operation protocol and Backend execution lifecycle contracts now document this replay rule. Validation remains NOT RUN.

## 2026-11-09 — B1B trusted Operation Action executor and independent outcome verification (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-OPERATION-ACTION-EXECUTION-01  
**Base:** `main` / `55ada8955da6308fe0f60708830551c4fead7144`  
**Source commits:**
- `1133cb87142ea830b6b9d6ef632bddfe5d29c031` — trusted macOS application-state evidence verifier.
- `3e174a50ab0a784e256d67bdd00deb2ed740d63a` — Operation Action executor and independent outcome verification flow.
- `22bf8df5df72d51d6bb7b5aa72214d3bc0b00894` — AgentContainer composition factory.
- `794db213edec98ea302463d44ede7ceb08c26139` — opaque evidence target identity for application names containing spaces.
- `9006852fb6c8c11d3487eb785c7ae1cceac199e7` — retain cancellation fence on unexpected executor unwind.
- `2fd6e48301691c8173e172ef39d89066d1ab984f`, `207a3f509908be3a246af0653f4e4925b0c94479`, `0fa7d72eb435bae45f9ad968c35baff6269089d8`, `fa3c03915b04bc2cd478c0adbeb9df05b2822678`, `fd28e3a110aa3cdd77aa366afc9c4e8e0204fa99` — focused execution, verifier and composition regression tests.

**Files added:**
- `backend/agent/computer_use/operation_action_execution.py`
- `backend/tests/test_computer_use_operation_action_execution.py`

**Files modified:**
- `backend/agent/computer_use/macos_adapter.py`
- `backend/core/agent_container.py`
- `backend/tests/test_macos_computer_use_verification.py`
- `backend/tests/test_agent_container_computer_use_composition.py`

**Implemented boundary:** the internal Operation Action executor requires an existing admitted ledger entry and the exact persisted request/Operation/Action fence. It re-derives the descriptor from the durable Operation and request-owned latest User intent, compares the full canonical descriptor to the stored ledger entry, then dispatches exactly one canonical `ActionRequest` through `ActionExecutor` → `ComputerUseEngine` → the registered adapter. A bounded single-slot execution coordinator is used; Action timeout is fixed at 30 seconds for this initial application-only slice.

After dispatch, the macOS adapter independently re-queries System Events for the exact application state and stores a bounded request-owned evidence envelope in `TrustedCapabilityRegistry`. `ActionOutcomeVerificationService` checks the exact request/action/target/parameter-digest/postcondition binding, trusted read-only capability registration, evidence digest, completeness, provenance and freshness. Only then can the ledger receive verified `succeeded` or `failed`; absent/invalid evidence becomes `unknown`.

The exact Action request fence is released only after the terminal ledger write succeeds. A confirmed failed/unknown Operation releases its Operation scope after the action fence is safely released. If ActionExecutor unexpectedly raises, the ledger is marked `unknown` but the request cancellation fence is retained because worker/OS termination cannot be established. If outcome persistence or fence release fails, the remaining fence is retained. A successful Action leaves the parent Operation in `executing`; Operation-level success attestation is a separate pending step.

**Deliberate non-exposure:** no HTTP route was added and no API/client can invoke this executor in this batch. AgentContainer exposes only a trusted composition factory; its gate defaults to `false`. No invocation or OS Action was performed during this source update. The macOS verifier supports only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; other Action types remain unmapped/denied for Operation execution.

**Validation:** NOT RUN under the standing project instruction. No test, compile, formatter, runtime, diff-check or OS execution command was run. No PASS/FAIL claim is made. Regression tests were added for gate-off behavior, exact fence binding, verified success, confirmed postcondition miss, unavailable verifier and unexpected executor exception/fence retention, plus macOS evidence capture and container composition.  
**Status:** B1B PARTIAL — INTERNAL ACTION EXECUTOR + ACTION-LEVEL OUTCOME VERIFIER SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP admission/execution API, Operation-level terminal verifier/attestation orchestration, cancellation/restart race validation, and live macOS/TCC acceptance remain open. Execution Gate remains default-off and requires explicit local macOS opt-in; `RUN_PROCESS`, `CLOSE_APPLICATION` and `READ_SCREEN` remain unavailable; `backend/data/` untouched.

---

## 2026-11-09 — B1B atomic Operation Action admission coordinator (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-ATOMIC-ACTION-ADMISSION-01  
**Base:** `main` / `087e05cedd85330ad6fcf64a1cdfb57ae2e8f233`  
**Source commits:**
- `0138980a149e327a58e50b640c682e042625baa5` — internal admission coordinator.
- `ed51f0254e86139838a54615dba3eb704febdd6c` — permit the next sequential Action while the Operation remains `executing`.
- `9dd7ca6ec3eff29dcc2f1d1503ff8505d2300a23` — terminal idempotent replay does not acquire a new request fence.
- `8b58199bbbad21658b8e50b8c6acceed472fb5c1`, `7980458e48ced35b6525958e13f39699b256e4f0`, `b9d01622811957a75f49a7f06045f521252fbfaa` — focused regression tests.

**Files added:**
- `backend/agent/computer_use/operation_action_admission.py`
- `backend/tests/test_computer_use_operation_action_admission.py`

**Files modified:**
- `backend/agent/computer_use/action_descriptor_builder.py`
- `backend/agent/core/request_state.py`
- `backend/tests/test_computer_use_action_descriptor_builder.py`
- `backend/tests/test_request_state_persistence.py`

**Implemented boundary:** the internal coordinator strictly canonicalizes the incoming Action through ActionProtocol, loads the durable Operation, verifies approval/request/conversation identity, derives the descriptor using the trusted builder, and persists the Action ledger claim inside `RequestStateManager.run_if_operation_action_active`. The manager persists the matching Operation/Action fence under the same lock that serializes request cancellation. A request-fence persistence failure converts the already-durable Action claim to `unknown`; it is never returned as executable work. A terminal idempotent replay is read-only and does not reacquire a fence. The builder now permits an approved Operation or an `executing` Operation for a subsequent Action; the durable ledger still enforces that the preceding Action has a verified `succeeded` outcome.

**Deliberate non-exposure:** no HTTP endpoint was added. The admitted Action fence must remain held until a trusted executor produces an independently verified terminal outcome and releases the exact Action token. Exposing a route before that consumer exists would create a durable in-flight claim with no safe completion path. The next integration slice is the trusted executor/outcome-verifier consumer; only after it can reliably close or mark unknown each claim should the authenticated HTTP admission route be exposed.

**Validation:** NOT RUN. The project handoff's standing instruction continues to prohibit running the local test suite in this stage; no compile, formatter, runtime or diff-check command was executed. No PASS/FAIL claim is made. Source and test files were inspected through repository reads only.  
**Status:** B1B PARTIAL — ATOMIC ADMISSION SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP admission endpoint, executor/outcome-verifier integration, trusted terminal Operation attestation orchestration and race/API validation remain open. Execution Gate unchanged/default-off; denied Action types remain denied; `backend/data/` untouched.

---

## 2026-11-09 — B1B trusted Action descriptor builder (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-TRUSTED-DESCRIPTOR-BUILDER-01  
**Base:** `main` / `68e156f4895ac5ff51f35c6f9ad91a864e65f9a5`  
**Source commits:** `1ea70eb50c7f6d99ab4657f58aec5d13c6d34baf` (builder); `ab8b007b5f82ad7114edb54071c7d2d68f5c997c` (tests).  
**Files added:**
- `backend/agent/computer_use/action_descriptor_builder.py`
- `backend/tests/test_computer_use_action_descriptor_builder.py`

**Implemented boundary:** the internal builder accepts canonical `ActionRequest` output and trusted Backend Operation/request context. It re-normalizes through `ActionProtocol.normalize_many_strict`; accepts only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; checks approved Operation status, Operation digest, current effective policy fingerprint, effective policy/adapter action allowlist, request/conversation/provider/model identity, active Computer Use request state, existing explicit latest-user-intent guard, exact approved action/effect/application target scope and the exact canonical postcondition identifier. Descriptor target references are deterministic opaque hashes bound to Operation ID, Action type and the exact approved application name. Content binding is null for these two Actions; preconditions and postconditions are Backend-derived.

**Fail-closed limits:** unknown/unmapped Actions, Provider-injected descriptor metadata, extra nested parameters, missing canonical success condition, policy drift, identity mismatch, unapproved Operation and intent/scope mismatch are rejected. This builder does not persist the Action, acquire the RequestStateManager admission fence, expose an HTTP endpoint, dispatch OS input or produce a postcondition attestation. The caller must obtain the Operation record from the trusted store, resolve the conversation identity from Backend state, and later serialize builder + durable admission under the existing request cancellation/admission lock. Existing execution gate remains unchanged/default-off; `RUN_PROCESS`, `CLOSE_APPLICATION` and `READ_SCREEN` remain unavailable.

**Validation:** NOT RUN under the standing user instruction. No test, compile, formatter, runtime or diff-check command was executed; no PASS claim. Static source review only.  
**Status:** B1B PARTIAL — BUILDER SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP Action admission, request-scope admission-fence integration, executor/outcome integration and end-to-end/race validation remain open.

---

## 2026-11-09 — Computer Use B1A source update (COMMITTED; VALIDATION PENDING)

- B1A adds the Operation domain model, isolated durable record namespace under the existing approval-store root, exact approval binding, expiry and startup recovery-to-unknown. Source commit: `8da64e15d4d3f645aa009292b4e6df9b84c44c83`; continuity/durability follow-up: `fa3cfeaed1429f24089ae78021566da9e34aac35`.
- Legacy per-Action approval remains intact. Focused tests are added but NOT RUN. No runtime execution capability or Provider media path is enabled.

---

> **Computer Use implementation handoff:** the authoritative batch register, invariants, baseline, validation status and exact next step are maintained in [docs/implementation/IMPLEMENTATION_STATE.md](implementation/IMPLEMENTATION_STATE.md). Re-read it and re-fetch Project Rules + `main` HEAD before every continuation.

## 2026-11-09 — Permissions layout widget-test harness correction (SOURCE UPDATED; LOCAL RETEST PENDING)

- The first local widget-test run failed because the test restored debugDefaultTargetPlatformOverride too late for Flutter binding invariant checks. The test now resets it in a try/finally block inside the test body.
- The separate permission-service suite was developer-reported as 9/9 passing; analyzer reported 17 info-level findings. The corrected layout test still requires a local rerun.

---

## 2026-11-09 — Computer Use Permissions short-window layout correction (SOURCE UPDATED; LOCAL RETEST PENDING)

- The Computer Use Permissions screen now uses vertical scrolling so its permission controls remain reachable in shorter desktop windows; a dedicated widget regression covers a 900×600 logical-pixel viewport.
- This fixes the developer-reported 159-pixel RenderFlex overflow without changing TCC semantics or enabling screenshot capture, Provider media transport, or Computer Use execution.
- Post-fix local Flutter test/analyzer and live Debug resize/scroll verification are pending. Batch 2A TCC attribution and Batch 2B remain open.

---

## 2026-11-09 — Computer Use Batch 2A: Screen Recording TCC bridge (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added passive Screen Recording TCC status inspection inside the actual MyAgent Runner process using CoreGraphics, plus an explicit user-triggered permission request in Computer Use Permissions settings.
- Accessibility, Screen Recording and Automation grants remain separate. Screen Recording TCC alone does not authorize a particular screenshot or a ComputerUseOperation.
- No ScreenCaptureKit capture, image evidence storage/transport, Provider media path, new Action or execution-gate change was introduced. Batch 2 remains IN PROGRESS pending Batch 2B and local macOS Debug acceptance.

---

## 2026-11-09 — Computer Use Batch 1: Operation-level authorization and versioned contracts (ACCEPTED DESIGN; RUNTIME NOT STARTED)

- ADR-076 accepts one Human-in-the-Loop approval per bounded `ComputerUseOperation`; multiple in-scope Actions proceed without repeated task-approval prompts. A new independent goal or material scope/effect/content/target change requires a new approval.
- Added v1 Operation/approval/Action-admission and Observation/Target/Visual-Consent contracts, including lifecycle, trust, failure recovery, compatibility and macOS TCC matrix.
- Accessibility remains the preferred semantic observation source. Local screenshot capture is future opt-in only with Operation consent and Screen Recording TCC. Remote Provider visual disclosure remains prohibited by ADR-073; no screenshot transport is authorized.
- Existing per-Action runtime approval remains active until implementation and local validation. Execution Gate remains default-off; no OS input, screenshot capture or new Action was enabled.

---

## 2026-11-09 — Computer Use Batch 0 execution-gate containment (FOCUSED LOCAL VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

- ADR-073's accepted default-off execution requirement now controls; the conflicting ADR-075 gate-removal amendment is superseded for the gate only.
- Runtime execution defaults off on all platforms. A strict exact-value local process opt-in (`MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true`) is accepted only on macOS and cannot be set through Provider/API input.
- The use case default is disabled and API status reflects the composed gate. TCC and all request/Action safety controls remain separate; `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied.
- Developer-reported local validation after pull to `2c5c41d6f5badeda556d9d177ad4dc4c47e13e60`: 70 focused tests OK; `compileall` and `git diff --check` clean with the opt-in unset.
- Direct macOS process-gate probe passed (developer-reported): unset is disabled, exact lowercase `true` enables only on macOS, and noncanonical values fail closed. TCC attribution, real UI dispatch and ADR-073 E2E acceptance remain open; no product-level execution acceptance is claimed.

---

## 2026-11-09 — Computer Use operation-level approval design (DESIGN ONLY)

- The redesign proposal now defines one user approval per bounded ComputerUseOperation, rather than one approval per Action or one for the entire session.- Necessary in-scope Actions (e.g. creating a Python file and writing its approved content) proceed under the same immutable Operation approval without repeated prompts. Each Action still undergoes validation, target revalidation and execution controls.
- A new independent goal or material change to target, workspace scope, content, permitted effects or risk requires a new Operation approval. Clarification, cancellation, policy denial, unknown outcomes and OS TCC prompts are handled separately.
- This is a design clarification only. No runtime approval behavior or source code changed; ADR-073 remains authoritative pending formal acceptance.

---

## 2026-11-09 — Computer Use dual-modality redesign proposal (DESIGN ONLY)

- A repository-grounded redesign proposal is recorded at [docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md](computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md).
- Proposed direction: Accessibility + explicitly consented visual observation, unified evidence provenance, ranked target resolution, CGEvent native input, capability-gated Actions and a bounded session orchestrator with one user approval per bounded Operation; constituent Actions inherit only that Operation's immutable scope.
- The proposal is NOT an accepted ADR. ADR-073's text-only/no-media boundary remains authoritative until a formal decision is accepted. No screenshot path, Action, input helper or runtime behavior was implemented.
- The proposal identified the ADR-073 default-off vs macOS default-on execution-gate conflict; Batch 0 has restored the default-off gate and local validation is pending.
- Design-only review completed against the current source/contracts; local runtime validation is not applicable and no implementation PASS is claimed.

---

## 2026-11-09 — OBSERVE_UI_TEXT approval-focus correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Fixed the macOS Accessibility observer so read-only text observation can inspect the exact target application's own unique AXFocusedWindow while MyAgent is frontmost for proposal approval. The observer does not activate the target application and revalidates process/focused-window identity after traversal.
- CLICK/TYPE_TEXT frontmost checks, request-owned observation binding, immediate target revalidation, one-action/one-approval semantics and all execution/security gates are unchanged.
- Added observer regression coverage and synchronized the UI observation contract and macOS acceptance runbook. Local Backend tests, Swift type-check and real macOS background-target smoke remain pending; no PASS is claimed.

---

## 2026-11-09 — Remove global Computer Use execution opt-in (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` environment-variable requirement. Computer Use execution is now enabled by default on macOS; non-macOS platforms remain unsupported by this macOS execution composition.
- Changed `ComputerUseExecutionUseCase` to default to enabled when constructed without an explicit override. The API composition uses the platform capability result and no longer depends on an environment flag.
- This removes the global feature-off switch only. macOS TCC permissions, per-action approval, immutable proposal digest, request/provider/model identity, intent binding, ActionProtocol, ActionValidator, live UI target revalidation and outcome handling remain in force.
- Updated regression tests to assert macOS default-on behavior and that environment values cannot silently turn it off. Local tests, compileall and live macOS TextEdit E2E remain pending; no PASS is claimed.

---

## 2026-11-09 — Computer Use adapter test-fixture correction (SOURCE UPDATED; LOCAL RETEST PENDING)

- The developer-reported focused adapter run exposed four legacy unit-test fixtures that did not register/request a valid observation binding and therefore stopped at the production fail-closed target guard.
- Updated only those four test fixtures to inject trusted text-target metadata at the adapter/input boundary. Production target validation and security controls remain unchanged.
- Local adapter/focused Backend retest remains pending. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset; preserve local backend/data/.

---

## 2026-11-09 — Computer Use launch idempotency and focused text-target binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Backend approval persistence now rejects a second active/completed `launch_application` proposal for the same request; a retry remains possible only after a definitive rejected/expired/cancelled/failed terminal proposal. This prevents the model from reopening the same app repeatedly within one request.
- Accessibility target binding still prefers a unique `AXIdentifier`. For `TYPE_TEXT` only, a complete request-owned observation may bind a unique focused/editable `AXTextField`/`AXTextArea` by its exact focused-window AX tree path when macOS exposes no AXIdentifier.
- The same process instance, focused window, element path, role, label, focus and editability are revalidated immediately before dispatch, including in the native Unicode helper. `CLICK` remains AXIdentifier-only; ambiguous/stale targets fail closed.
- Each action remains a separate approval. No approval bypass, arbitrary shortcut, shell execution or execution-gate change was introduced. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.
- Focused Backend regression tests were added for path binding/revalidation and duplicate launch suppression. Local Backend validation and live macOS TextEdit E2E acceptance are pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-09 — Local Chat canonical Computer Use output contract (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Desktop now uses a testable canonical Computer Use prompt contract from NativeInferenceService rather than an inline generic action placeholder.
- The model prompt explicitly lists supported canonical action strings and exact schemas for app launch, UI observation and observation-bound interactions. open_application and other invented aliases are explicitly prohibited; launch_application uses parameters.application (application name), while observe_ui_text uses parameters.application_id (trusted bundle ID).
- A Flutter regression test covers the canonical prompt contract. Local validation pending; no PASS is claimed. Execution remains disabled.

---

## 2026-11-09 — Computer Use execution-status projection correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- The full Backend run at developer-reported checkout `a12f0bfc0c243566d4f3486c12d41ce39f1a797e` had 1 error among 2,548 tests: a test expected `execution_id` in the general public approval record even though that field is intentionally hidden there.
- Added a scoped `get_execution_status()` projection and routed the authenticated execution-status endpoint through it. Generic proposal reads remain free of execution claim IDs. Added store/API regression tests.
- Source tip: `5b7cc9caa938024ec67a4e1dc4ac547199635c3b`; local revalidation pending. Preserve local runtime data and keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---
## 2026-11-09 — Computer Use admission fixture follow-up (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- The developer-reported focused Backend run found five `CONFLICT` results because test Request fixtures were not in the required `awaiting_computer_use` lifecycle state. The strict production admission contract remains unchanged.
- Updated only the execution-use-case test fixtures; commit `ddd41dc40a6cc743fdf2d9841e238d7a50633aef`. Backend local revalidation pending. Flutter focused tests were developer-reported 39/39 passing; analyzer reported 17 info-level lints; Backend compileall succeeded.
- Preserve local runtime data and TCC changes. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-09 — ADR-075 Chat multi-step integration correction (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Implemented a resumable Local Computer Use request lifecycle: each model turn returns to `awaiting_computer_use`; a later inference step can resume the same immutable request identity and original user-intent prompt while carrying bounded, explicitly untrusted observation context.
- Execution admission is now an in-flight fence released only after a durable safe terminal result. Ambiguous/timeout executions remain fenced. Session completion is atomic against action admission and cancels all unconsumed proposals.
- `OBSERVE_UI_TEXT` results are returned to Flutter only when application/request/process identity and the registered macOS Accessibility evidence envelope match and the exact captured bytes pass SHA-256 verification. Observation content remains untrusted data, never instructions.
- `TYPE_TEXT` dispatch remains unverified; Flutter requests a fresh observation rather than replaying text input. Every subsequent Action remains a separate proposal with its own digest and independent user approval.
- Flutter now feeds action/observation results into the same Local model conversation, supports explicit bounded completion responses, and keeps raw observation context out of the visible/persisted chat transcript. Execution status now accepts the explicit `unverified` state; the approval store exposes opaque execution identity for status inspection.
- Source/test tip SHA: `fa36f0aa79fa5f42394b2f9777741a64001948cb` on `main`. Added Backend and Flutter regression coverage for sequential admission, resumable request lifecycle, observation evidence validation, session completion and unverified result handling. **No tests, formatter, analyzer, compileall or diff-check were run in this environment. LOCAL VALIDATION PENDING.**
- No execution gate was enabled. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset; packaged macOS TCC attribution and live TextEdit E2E acceptance remain open. Preserve local `backend/data/` artifacts and unrelated developer changes.
- Batch acceptance commands and evidence requirements: `docs/history/VALIDATION_LOG.md`; protocol: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-08 — Chat intent / observation binding correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause found in the Chat integration: the model prompt previously instructed `type_text` with only `target_application` and `text`, while Backend admission requires a request-owned fresh UI observation binding (`observation_ref`, app/window/element identity and process identity). Such proposals were correctly denied as `ui_observation_binding_missing_expired_or_ambiguous`.
- The prompt now requires launch-first sequencing for compound launch-and-interact requests and forbids fabricated UI binding data. Backend intent binding now recognizes explicit Persian/English compound launch requests and permits `observe_ui_text` as a read-only prerequisite only for an explicitly named app in a supported direct/compound interaction request; the existing bundle allowlist and rejection of model-selected window IDs remain.
- Flutter now preserves Backend `reason` / `message` in proposal rejection errors instead of showing only the generic status. Regression tests were added for compound intent, observation prerequisite binding and surfaced denial reason.
- This is a targeted integration correction, not a rewrite of ADR-075 batches. It does not implement the complete Chat multi-step feedback loop, prove live macOS behavior, or enable OS execution. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset. Local focused tests, Flutter tests, formatting, analyzer and macOS E2E validation are pending; no PASS is claimed.

## 2026-11-08 — macOS Debug TCC identity and Accessibility request (IMPLEMENTED; LOCAL VALIDATION PENDING)

- Canonical macOS Debug Bundle ID: `dev.miladshz.myagent`; RunnerTests ID aligned.
- Runner code-sign identity is configurable through `MYAGENT_MACOS_SIGNING_IDENTITY`; default ad-hoc `-` keeps local Debug independent of Developer ID. Ad-hoc CDHash identity is not guaranteed stable across changed builds; persistent local signing identity is needed for stronger TCC continuity.
- Settings → Computer Use Permissions now calls the native Accessibility trust check and requests the macOS prompt only after explicit user interaction. Consent remains controlled by macOS.
- Existing App Sandbox and Apple Events declarations retained; no Accessibility entitlement or broad filesystem permission added. Automation TCC is not yet requested/accepted by this UI.
- Flutter tests, analyzer, formatter, actual Debug launch and live TCC attribution remain pending local developer validation. See `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md` and `docs/history/VALIDATION_LOG.md`.
- Execution gate remains unset; do not enable Computer Use execution.

---

## 2026-11-07 — ADR-075 Batch 2F generic local application integration (IMPLEMENTED; LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Added a generic read-only `LocalApplicationIntegrationAdapter` / `LocalApplicationBridgeClient` facade for trusted app-specific structured APIs. Fixed schema-v1 operations: application state, open documents, active document and document metadata; per-app capability negotiation and exact application/request/version binding.
- The exact adapter is registered by AgentContainer and reuses the existing capability/evidence registry. No bridge is configured or auto-loaded by default; unsupported apps fail closed. Evidence is bounded to 256 KiB, request-owned, digest-verified and untrusted.
- No app-specific IPC client, UI scraping, application mutation, process/terminal execution, Action/approval/dispatch change or execution-gate change. Contract: `docs/protocols/COMPUTER_USE_LOCAL_APPLICATION_INTEGRATION_ADAPTER.md`.
- Developer-reported validation at exact HEAD `ec9c3c7e106c7cdeb6e1f3d3f87aedd0a3c874fa`: focused suite 49 tests OK; full Backend suite 2,510 tests OK (11 skipped); compileall completed and diff-check was clean. Details: `docs/history/VALIDATION_LOG.md`. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`.

---

## 2026-11-07 — ADR-075 Batch 2E generic IDE integration framework (IMPLEMENTED; LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Source/test commits: `629f323ca15ce8da58c5e11e343db5de001b6344` (adapter, fake bridge tests and protocol), `9b46c371f1ed72456e7c0f3ed9ca7c3adcd080f9` (trusted AgentContainer registration), `9709b819370d953cf3d38371cfb4e9387f1f79c6` (package exports), `ccdcb4abf7c076b764d873147529f2128b9432c1` (composition regression), `235c6c2c1411cea5d72184fc75c9ae82d91df7bf` / `d9d276eba3deadc00e86e149c9445c9ab1543144` / `7b52342363a213829ef39b6fd83e62df9806731d` (identity/schema hardening and tests).
- Generic Bridge architecture, strict schema-v1 discovery/collection, trusted facade registration, bounded evidence, untrusted classification and protocol/ADR updates are committed directly to `main`. No vendor bridge is installed; actual IDE-specific runtime integration remains a future extension/client deliverable.
- Developer-reported local validation at exact checkout `c5cf202b2c97a965e40fe30daf38290c5ea9a2cb`: focused suite 50 tests OK; full Backend suite 2,500 tests OK (11 skipped); compileall and diff-check clean. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 Batch 1C CLOSED: UI Observation Binding and Dispatch-time Freshness

- Batch 1C implementation and focused acceptance criteria are complete: request-owned Accessibility snapshot/target binding, exact app/window/process/element identity, canonical approval-digest binding, and pre-dispatch plus trusted-adapter freshness revalidation for CLICK/TYPE_TEXT.
- Developer-reported local validation: six focused Backend modules **150 tests, 0 failures/errors**; `python -m compileall agent api tests`, scoped/current `git diff --check`, and Swift Accessibility observer type-check succeeded.
- The separately enabled live TextEdit Accessibility observation smoke passed **14/14 tests**, including the real text-only observation test; no image/screenshot payload or UI action dispatch occurred.
- Explicit limitations: a narrow OS-level TOCTOU interval remains; TYPE_TEXT has no verified postcondition without a separate approved read-back. This smoke does not establish click/type action success, packaged-app TCC identity or ADR-073 E2E acceptance.
- Batch 1C is closed. ADR-075 overall remains PARTIAL / IN PROGRESS; ADR-073 acceptance remains OPEN. All Computer Use execution gates remain disabled.
- Contract: `docs/protocols/COMPUTER_USE_UI_OBSERVATION_BINDING.md`; evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 Batch 1B Evidence Envelope (FOCUSED LOCAL VALIDATION PASS)

- Added immutable schema-v1 `EvidenceEnvelope` for normalized provenance across local Accessibility, Workspace/filesystem, process/terminal, IDE and local-application evidence.
- Contract fields bind request, source adapter/category, target, locator, source timestamp, opaque content reference/digest, text MIME, completeness and trust class. All referenced content remains untrusted.
- This is a metadata contract only. It does not integrate the existing UI snapshot registry, recompute content digests, attest adapters, bind approval digests, revalidate freshness, route adapters or dispatch Actions.
- Existing `ComputerUseDataEnvelope` remains the separate payload-transfer contract. No Browser evidence source or execution-gate change was introduced.
- Developer-reported local validation from `backend/`: **93/93 focused tests passed**; `python -m compileall agent api tests` and `git diff --check` completed cleanly. This closes the requested focused Python validation only; live macOS/TCC, Swift type-check, App Build and ADR-073 acceptance remain unverified. Keep all Computer Use execution gates disabled.
- Contract: `docs/protocols/COMPUTER_USE_EVIDENCE_CONTRACT.md`.

---

## 2026-11-05 — ADR-075 Batch 1A capability/result contracts (FOCUSED LOCAL VALIDATION PASS)

- Added shared local-adapter capability declarations (`CapabilityDescriptor`, `CapabilityAccessMode`, `ComputerUseCapabilityAdapter`) and typed result outcomes (`CapabilityResult`, `CapabilityResultStatus`).
- Adapter capability Protocol is declarative only; it has no execution/dispatch method. Existing ActionProtocol, Validator, Executor and approval path remain canonical.
- Added focused contract tests and package exports. Registry/routing, shared Evidence Envelope, lifecycle/cancellation and policy integration are not part of Batch 1A.
- Developer-reported local validation from `backend/`: **64/64 focused tests passed**; `python -m compileall agent api tests` and `git diff --check` completed cleanly. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence scope.
- No Browser adapter, new action allowlist, live macOS operation or runtime execution capability was added. Web Search remains the sole web-information subsystem; all Computer Use execution gates remain disabled.

---

## 2026-11-05 — ADR-075 local Computer Use architecture boundary (DESIGN RECORDED; IMPLEMENTATION PENDING)

- Computer Use is defined as the local macOS operating-system and installed-application control/evidence layer for Providers, using specialized UI Accessibility, workspace/filesystem, process/terminal, IDE and local-application adapters behind shared intent, policy, approval, lifecycle and verification contracts.
- Browser control, website interaction, DOM/accessibility extraction and web research are explicitly OUT OF SCOPE; the separate Web Search subsystem owns all website information retrieval. No Browser Provider/adapter is included in ADR-075.
- OBSERVE_UI_TEXT remains one focused-window macOS Accessibility source, not a universal data API. A common provenance-bearing evidence envelope and deterministic capability routing are architectural requirements, not claims of completed implementation.
- This is documentation-only. No runtime adapter, action allowlist, screen-capture path or execution gate changed. Local validation and ADR-073 Debug/TCC acceptance remain separate and pending. See ADR-075, System Architecture and Computer Use contracts.

---

## 2026-11-05 — ADR-075 observation snapshot registry foundation (LOCAL VALIDATION PENDING)

- Added a bounded, request-scoped in-memory registry for validated UI observation snapshots, with opaque references, exact app/window binding, 30-second default expiry, capacity bound and owner-scoped cleanup.
- Stored data is minimized to element metadata; full observation text is not retained. Registry unit tests are committed but not yet run locally.
- This is a foundation only: OBSERVE_UI_TEXT wiring, request lifecycle cleanup integration, proposal/approval binding, pre-dispatch revalidation, CLICK and TYPE_TEXT implementation remain open. Keep Computer Use execution gates disabled.
- Details: ADR-075 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 slice B source implementation (LOCAL VALIDATION PENDING)

- Backend proposal admission now binds `FOCUS_APPLICATION` and `OBSERVE_UI_TEXT` to explicit latest-User-turn intent and exact application identity; rejected proposals are not persisted.
- Observation accepts only recognized bundle IDs in this slice and rejects model-supplied window selectors without trusted observation evidence.
- Resolver/API regression tests added. Local macOS validation pending; immutable intent-binding digest/pre-dispatch revalidation and ADR-073 OS acceptance remain open. Execution gates remain disabled.

---

## 2026-11-05 — Computer Use action-specific intent validation design (ADR-075 PROPOSED)

- Repository review confirms ADR-074 binds LAUNCH_APPLICATION only. The effective macOS Chat allowlist additionally admits FOCUS_APPLICATION, OBSERVE_UI_TEXT, CLICK, TYPE_TEXT, PRESS_KEY and IMPORT_PAYLOAD; structural validation does not prove semantic intent for these Actions.
- ADR-075 proposes deterministic per-Action binding to the latest registered User turn, exact target/parameters, fresh UI evidence, immutable approval evidence and independent postcondition verification.
- CLOSE_APPLICATION and RUN_PROCESS remain excluded by policy; READ_SCREEN remains retired. No execution policy or feature gate changed.
- This is a design-only milestone. Implementation, local regression validation and ADR-073 Debug/TCC acceptance remain open.

---

## 2026-11-06 — Computer Use launch intent binding (FOCUSED LOCAL VALIDATION PASS; ADR-073 ACCEPTANCE OPEN)

- Backend proposal admission binds `launch_application` targets to the latest explicit User turn registered with the request. Persian Calculator aliases map to Calculator; mismatched or unresolved targets are rejected before proposal persistence.
- Desktop model instructions prohibit example/default application substitution. Developer-reported focused local validation at source tip `1b378b4bc1eb75af7754a984f0e0e784aa4152fd`: **29/29 resolver and approval API tests passed**; `python -m compileall agent api tests` completed without errors.
- The first focused run exposed an `UnboundLocalError`; the lookup was corrected to use validated proposal parameters in commit `4c3c111406302c4301bf5abdc45a4ec2c6497514`, then the focused suites passed. Evidence and provenance: `docs/history/VALIDATION_LOG.md` and `docs/history/ADR-074_FOCUSED_VALIDATION_2026-11-06.md`.
- Scope is launch-target semantic binding only; non-launch Computer Use actions still need action-specific intent checks. Execution gates remain disabled; live macOS/TCC and ADR-073 end-to-end acceptance remain open.
- Details: ADR-074 in `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-05 — ADR-073 focused-window observer correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- The macOS `OBSERVE_UI_TEXT` helper now selects only the unique focused window of the frontmost target app, validates explicit window selectors against that focus, and rechecks focus after reading.
- Ambiguous/missing window identity and focus drift fail closed; the Python boundary rejects successful observations without a focused-window identity.
- Added regression coverage. Local Python/Swift validation and real Debug TCC/read-back acceptance are pending. Each observation remains a separate approved Action; execution gates stay disabled.
- Details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-073 focused macOS validation revalidated (DEVELOPER-REPORTED PASS; OS ACCEPTANCE OPEN)

- At source tip `15b379e6412d9b04178a12d61993a9ca6ac7cad5`, focused Backend validation reported **50 tests passed, 3 opt-in real-smoke skips, 0 failures**.
- `python -m compileall agent tests` completed cleanly; `swiftc -typecheck agent/computer_use/macos_unicode_input.swift` returned the explicit `SWIFT_TYPECHECK_PASS` marker.
- This validates the focused Python regressions and Swift helper type-check only. Real TextEdit insertion/read-back, Debug TCC/helper identity and ADR-073 E2E acceptance remain open. Keep Computer Use execution gates disabled.
- Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-073 macOS local validation failure and source correction (SOURCE UPDATED; REVALIDATION PENDING)

- Developer-reported macOS run at source tip `515c6b6b7cffb5affaaadd287d49149d88f391b5`: the focused Backend command ran 50 tests with 1 failure and 3 opt-in real-smoke skips. `python -m compileall agent tests` completed successfully.
- The failure was a stale assertion in `test_type_text_uses_managed_layout_independent_unicode_helper`: it still expected `helper_completed`, contradicting the intentional `dispatch_unverified` result. The regression now asserts the unverified status and its helper method instead.
- `swiftc -typecheck agent/computer_use/macos_unicode_input.swift` rejected a conditional cast to `AXUIElement` because the cast is always successful for this Core Foundation type. The helper now checks `CFGetTypeID` against `AXUIElementGetTypeID()` before the explicit `unsafeBitCast`.
- These are source corrections only; the updated Python tests and Swift helper have NOT yet been rerun. Real TextEdit insertion/read-back, TCC acceptance and ADR-073 remain open. Keep all Computer Use execution gates disabled and do not retry any prior unknown action.

---

## 2026-11-05 — ADR-073 macOS type_text focus preflight and truthful outcome (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source review found the Unicode helper validated only that TextEdit was the unique frontmost process. It did not require a focused editable control, so a frontmost app with no open/focused document could accept no visible text while the helper still returned a PID/UTF-16 receipt.
- The Swift helper now fails before posting events unless Accessibility permission is present and the target app exposes a focused, settable AXTextArea or AXTextField. This prevents sending text into an app with no confirmed editable insertion target.
- A helper receipt still cannot prove that the document contains the requested text. type_text therefore returns an unverified result, which the existing one-time execution lifecycle persists as unknown; it must not be shown as a successful insertion. Read-back requires a separate, explicitly proposed and approved OBSERVE_UI_TEXT action.
- Updated focused adapter regressions and the opt-in real macOS smoke expectation. No retry/replay behavior or execution gate was enabled. Local Python/Swift/macOS Debug validation is pending; ADR-073 remains NOT ACCEPTED.
- Validation required on macOS: cd backend && python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_computer_use_verification tests.test_macos_unicode_input_real_smoke -v; python -m compileall agent tests; then a controlled Debug-only focused-document test with a separate approved OBSERVE_UI_TEXT proposal. Do not enable the execution gate until TCC and this acceptance pass.

---

## 2026-11-05 — ADR-073 Debug macOS manifest validation (DEVELOPER-REPORTED PASS)

- Developer-reported: `cd desktop && flutter test test/macos_permission_manifest_test.dart` — **1/1 PASS**.
- This validates the source permission manifest only. Live Debug runtime TCC, helper responsible-process identity and OS Action acceptance remain pending.
- Computer Use macOS acceptance is Debug-only via `cd desktop && flutter run -d macos`; Release/package build is out of scope. Execution gate stays disabled.

---

## 2026-11-05 — ADR-073 macOS TCC entitlement alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Debug/Profile and Release declare the sandboxed Apple Events automation entitlement; Debug temporary exception removed. Flutter manifest regression added for both configurations.
- macOS acceptance remains blocked on a stable owned bundle identifier and Developer ID signing identity, signed-bundle verification, Accessibility/Automation TCC grants, and real disposable-target end-to-end verification. Current bundle ID is `com.example.desktop`; do not treat ad-hoc signing as stable TCC identity.
- No local/macOS validation has been run for this source update. Keep execution opt-in unset. Runbook: `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.

---

## 2026-11-04 — ADR-073 Batch 6 focused Flutter validation (PARTIAL)

- Developer-reported `dart format lib/main.dart` completed.
- `flutter analyze`: 25 info-level lints, 0 warnings, 0 errors; no clean-analyzer claim.
- Focused Flutter tests: native inference service **30/30 PASS**, Computer Use ingress service **5/5 PASS**.
- The previous blocking file-picker API errors are resolved. This is focused validation only; full suites, packaged macOS/TCC and live Ollama E2E remain outstanding. Batch 6 is not accepted.
- Exact evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Batch 6 Chat text-file ingress (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Main Chat Composer supports explicit TXT/Markdown/JSON/CSV selection for Computer Use with Local Ollama only; selected files are capped at 64 KiB and validated as UTF-8 without NUL.
- Upload follows exact local session registration and uses authenticated request-bound ingress. Durable disclosure binds request, conversation, provider, model, payload reference and digest.
- Blocking review UI displays filename, destination model, MIME, byte length and SHA-256. Reject/dismiss aborts the turn. Only explicit approval sends disclosure ID+digest to the same Local Ollama request.
- Backend one-time release verifies identity and adds bounded file content as untrusted reference text. No media path is restored; GGUF and remote/WebView Providers remain unsupported.
- Regression source added for Backend release and Flutter request binding. Local tests, formatting, analyzer, full suites, packaged macOS/TCC and real Ollama E2E are NOT RUN. No PASS is claimed.
- Source tip: `51630ae807bc217b628f2a55336f115cd4983692`; details in `docs/history/VALIDATION_LOG.md`. Keep both feature gates disabled.

---

## 2026-11-04 — ADR-073 Batch 5 text-only ingress retirement (TARGETED BACKEND VALIDATION PASS)

- Validated source tip on `main`: `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`.
- Batch 5 removes screenshot/window capture routes and capture-service composition, deletes obsolete screen-capture/observation modules and stale exports, and removes `READ_SCREEN` from adapter/policy support. The legacy enum identifier remains for compatibility but is rejected fail-closed.
- Desktop Computer Use ingress has been narrowed to session registration and bounded UTF-8 text-file upload. The text upload service is not yet connected to a main-chat file-picker UI. Text disclosure review APIs remain for the supported text-ingress contract.
- Developer-reported local focused Backend evidence: **100 passed, 2 skipped, 0 failures/errors** across disclosure API (6), text file ingress API (8), macOS adapter (40), real smoke (1 skipped), AgentContainer composition (9), text contract (20), Accessibility observer (5 passed / 1 skipped), and IDE workflow composition (12). `python -m compileall agent api tests` and `git diff --check` completed cleanly.
- Commits: `28227e5cffe2679452234bb1ccce02086a34352b`, `43c18f4161c3d14ed1f1fc76f2a40567e6f8173d`, `43ea281654ff0e9794d6f8707b61e742151f51b4`, `b5b13c830ea8e7e177a7d7f2e63ea76f634a86ad`, `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`.
- This is targeted Backend validation only, not full ADR-073/product acceptance. Full Backend/Flutter validation, packaged macOS build/TCC, end-to-end Chat proposal/approval/execution/verification, and wiring the text-file service into the Chat UI remain open. Keep `enabled=False` and `execution_enabled=False`. Exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Batch 4 Accessibility text observation (TARGETED BACKEND VALIDATION PASS)

- Source tip on `main`: `8412ed6123179f089fc40056df8748861482e6e2`.
- Developer-reported focused macOS Backend validation: text contract 20/20; Accessibility observer 5 passed / 1 opt-in skipped (separate opt-in TextEdit smoke reported 6/6); macOS adapter 41/41; AgentContainer composition 9/9; IDE workflow composition 12/12. `compileall agent tests` and `git diff --check` completed cleanly.
- Batch 4 adds read-only macOS Accessibility text extraction, bounded textual observation, secure text-field value exclusion and the `OBSERVE_UI_TEXT` action. Legacy image-valued `READ_SCREEN` now fails closed without screen capture.
- This is targeted Backend validation, not full ADR-073 or product acceptance. Flutter, full Backend, packaged macOS/TCC and end-to-end approval/execution acceptance remain open. Keep `enabled=False` and `execution_enabled=False`.
- Exact commands and scope: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Computer Use envelopes, payload storage and durable disclosure metadata now accept only `text/plain`, `text/markdown`, `application/json`, and `text/csv`. Payload bytes must be UTF-8; NUL is rejected; JSON payloads must parse as strict JSON.
- macOS payload import/proposal validation uses the same textual MIME allowlist. Legacy screenshot capture fails before observer access; authenticated file ingress stages bounded UTF-8 text files only and rejects media uploads before body streaming.
- Request ownership, exact Provider/model destination binding, digest integrity, TTL, quota and explicit disclosure approval remain enforced.
- Local validation is pending. Accessibility/OCR observation, full removal of legacy capture/disclosure API surface and Flutter image-ingress cleanup remain. Keep both Computer Use feature gates disabled.

---

## 2026-11-04 — ADR-073 Batch 2 Local Ollama inference boundary (TARGETED BACKEND CHECKS PASS)

- Developer-reported local evidence against `main` at source commit `175a2c286bbbc2a4e2ffec6ea051cf82a957faa2`: 65/65 focused API/Ollama/Computer Use tests passed; `python -m compileall agent api tests` completed without reported errors; `git diff --check` produced no reported whitespace errors.
- Batch 2 is PASS for these targeted Backend checks only. Exact command and scope exclusions are in `docs/history/VALIDATION_LOG.md`.
- Formatter, full Backend suite, Flutter validation, macOS build/TCC, live Ollama and end-to-end Computer Use acceptance remain outstanding.
- This does not complete ADR-073. Capture/disclosure APIs outside the Local Ollama generate path, other screenshot/image paths, payload-store MIME restrictions, Accessibility/OCR text observation and other Provider migrations remain. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 2 Local Ollama inference boundary source migration (TARGETED BACKEND CHECKS PASS)
- Source commits on `main`: `b311e51c122c09b694270a909dcfb150a3959473` and follow-up preservation fix `48f75c0057410b29c2d528356dcb4898c2a06381`.

- Direct-main source update removes image-byte/Base64 support from `OllamaInferenceService.generate` and removes the Local Ollama API's approved image-disclosure release into inference.
- The Local Ollama generate API now rejects legacy disclosure references and media-shaped request keys; its correlated Computer Use result remains untrusted text with proposal/execution unavailable.
- Regression tests were updated to guard rejection before request registration/inference. Local targeted tests, compile and diff checks now pass; formatter and broader acceptance checks remain pending. See `docs/history/VALIDATION_LOG.md`.
- This is only the Local Ollama inference boundary slice. Other disclosure/capture and screenshot/image paths, payload-store MIME restrictions, Accessibility/OCR text observation and other Provider API migration remain. Keep Computer Use disabled.

---

## 2026-11-04 — ADR-073 Batch 1 targeted validation passed; runtime migration remains incomplete

- Latest source fix commit: `556e15885498344c025086105f772e8b5b1b5de5` (preceded by `5294630ab271e2c7a309954e49f2440d4b7e85e8)); implementation is on `main`.
- The text-only boundary validator now rejects media-shaped keys including generic Base64 fields and media MIME values in `mime_type`/`content_type`, while allowing text MIME metadata.
- **Developer-reported local evidence:** 24/24 targeted Computer Use contract tests passed; `python -m compileall agent tests` completed without errors; `git diff --check` completed with no reported whitespace errors. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.
- This is a targeted Batch 1 source-slice PASS, not full ADR-073 completion. Accessibility/OCR observation adapter, `OBSERVE_UI_TEXT` execution action, inference/API wire contract, payload/MIME transport migration, UI allowlist alignment and removal of legacy image/screenshot/Ollama paths remain.
- Computer Use remains disabled: `enabled=False`, `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 1 text-boundary source scaffold landed on main (LOCAL VALIDATION PENDING)

- Direct-main commit: `943f12c0214432307bae1bc462893630a75e42a4`.
- Added `backend/agent/computer_use/text_contract.py`: bounded JSON/UTF-8 structural validation and version-1 request/result DTOs for future textual UI observations.
- Applied structural text-only validation to `ComputerUseRequest.parameters` and `ComputerUseResult.data`; `ComputerUsePolicy` now rejects legacy image-valued `READ_SCREEN`, even if allowlisted.
- Added focused contract regression source. This is only a preparatory source slice: no Accessibility/OCR adapter or `OBSERVE_UI_TEXT` execution action exists; inference API/wire schemas, MIME allowlisting, payload-store transport migration and removal of existing screenshot/image/Ollama paths are not implemented.
- Local Backend tests, compile checks, formatter and `git diff --check` have NOT been run. No PASS is claimed. Overall ADR-073 runtime compliance is NOT achieved; keep `enabled=False` and `execution_enabled=False`.
- PR #334 was closed as merged after the commit was fast-forwarded directly to `main`; the temporary branch ref still requires deletion.

---

## 2026-11-04 — Computer Use architecture migrated to text-only target (DOCUMENTATION UPDATED; SOURCE MIGRATION PENDING)

- ADR-073 establishes the text-only model ↔ Computer Use boundary and supersedes ADR-072's multimodal/binary transfer scope. Computer Use is limited to local OS/application control using textual commands and bounded textual/structured-text observations.
- Existing ActionProtocol/Validator/Executor/Registry, ComputerUseEngine, trusted adapter, app/window discovery, approval/digest, Desktop authentication, request/provider/model binding, execution coordinator, cancellation/timeout and Flutter approval/status UI are designated for reuse; this is not a greenfield rewrite.
- Required source work: remove screenshot/image-file ingress and Ollama image delivery; replace image-valued READ_SCREEN with actual local Accessibility/OCR text observation; restrict any retained payload transfer to supported UTF-8 text MIME types; align action/API/UI allowlists; define bounded shell-free process policy; revise macOS permission acceptance.
- The source still contains image capture/disclosure/Ollama image paths and image-valued screen observation. Runtime compliance is NOT achieved. Keep `enabled=False` and `execution_enabled=False`.
- Updated: `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-073), `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, and `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.
- Documentation-only change. No source implementation, automated test, macOS build, TCC acceptance or local validation was performed. See changelog; no PASS is claimed.

---

## 2026-11-03 — Debug macOS Computer Use TCC readiness source update (VALIDATION PENDING)

- Source inspection identified the current System Events Apple Events dependency and missing Debug/Profile sandbox declaration / Info.plist usage description.
- Added Debug/Profile-only System Events Apple Events permission declaration, the shared usage description, a manifest regression test and a local macOS acceptance runbook.
- No local Flutter, macOS build, TCC or live Ollama validation has been run for this update. Release entitlements remain unchanged pending distribution-target review.
- Details and exact source commits: `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md` and `docs/history/VALIDATION_LOG.md`. Computer Use remains disabled.

## 2026-11-03 — TaskService prompt-log privacy regression fixed and Flutter-validated

- Task rejection diagnostics no longer include Backend `message` text, preventing user prompt disclosure through logs; status-only rejection metadata is retained.
- Implementation commit: `34ea14b73fdf257a5c0783d3919bcb06eac9f246`.
- Developer-reported local validation: focused TaskService tests PASS and full Flutter suite **454/454 PASS**. This is Flutter test evidence only; fresh analyzer/build and Backend validation are not implied. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-03 — CU-BD-04 regression fixes (LOCAL VALIDATION PENDING)

- Updated the GGUF Computer Use API regression expectation to assert the persisted `model_id="quantized-model.gguf"` passed to request registration.
- Migrated Desktop image import from the removed `FilePicker.platform`/legacy result API to `FilePicker.pickFile()` and `PlatformFile.readAsBytes()`, with length and byte-count bounds retained.
- Source commits: `ada54b530dff86bda45c6a71aa9bbefc529c399c`, `89ff02874c2b04dd6af65c3a058c26019c2db136`.
- Local Backend tests, Flutter tests/analyzer, formatting and diff checks have not been run by this agent; validation remains pending. No PASS is claimed.

---

## 2026-11-03 — CU-BD-04 approved image delivery to selected Local Ollama model (LOCAL VALIDATION PENDING)

- Added a Local Desktop-authenticated Computer Use session-admission route. It registers the exact request, conversation, prompt, Provider ID and model ID before capture; the subsequent Local Ollama request must match that same created request identity.
- Local Ollama generation now accepts up to four disclosure references (opaque disclosure ID + immutable digest). Before generation, Backend verifies every record is approved and matches the exact request/conversation/Provider/model; only PNG/JPEG disclosures are accepted, with a 10 MiB per-image and 20 MiB aggregate bound.
- The trusted disclosure service claims each approved record once, revalidates the stored payload envelope and integrity, and supplies bytes only to the selected Local Ollama adapter. Ollama receives base64 image content through its native images field; ordinary text-only calls retain the original request shape. No payload bytes are returned to Desktop or the API response.
- GGUF and remote/WebView Providers do not yet accept these attachments; unsupported request fields remain rejected. This is not a general multimodal Provider abstraction.
- Added regression source for model-bound registration, exact approved release, wrong/pending disclosure rejection, Ollama image encoding and size limits, and pre-capture session admission. No tests, compile checks, live Ollama calls or macOS TCC checks were run for this batch.
- Source commits: ad6679cfffcd66d2fc8f0047556f4687a0076742, f8199d27aeed53d102f2c0c01faba37e291b99da, 7dbd824751b14d7b4c45bcfd416a7fdd04d8f9bc, 51591a11356fdeb908b60b7724221c04eea4882b, 7e1eba7454a8af4d5c5a823e1b9acb9306a8268a, fb9d4cf1e2de2c32e67a72e6ca99f47f4765a539, e606f358e7ddfc1707227c164c86b807b1eee21f, fc54eb6c002b5db5fd351a334e3b49158664de5d, b0d57395033b1089776fcd53ca612aa0cb36da40.

---

## 2026-11-03 — CU-BD-04 selected-window capture source (LOCAL VALIDATION PENDING)

- Replaced synthetic macOS window IDs with current CoreGraphics window numbers obtained from a bounded Swift/CoreGraphics enumeration filtered by the selected application process ID. Window titles remain display metadata; capture authority is the numeric window ID.
- Added MacOSScreenObserver.capture_window_png_base64(), which invokes screencapture with the numeric -l window ID, argument-vector execution, bounded timeout/size, PNG signature validation and temporary-file cleanup. The existing full-display observation API remains available and unchanged in intent.
- Added ComputerUseCaptureService to re-discover the selected window immediately before capture, reject stale/foreign window IDs, capture only that window, validate PNG bytes and stage them in the request-scoped payload store as COMPUTER_TO_AGENT for the exact canonical Provider/model destination.
- Added authenticated Local Desktop discovery/capture routes: GET /api/v1/computer-use/capture/applications, GET /capture/windows and POST /capture/window. The capture route returns only opaque payload metadata and explicitly indicates that disclosure approval is required; it never returns image bytes. Request cancellation is rechecked after capture and newly staged bytes are removed if the request became terminal.
- Capture retries are idempotent per request/idempotency key within the process lifetime; key reuse with a different source or destination is rejected. Payload references remain bounded by the payload-store TTL.
- Added focused regression source for current-window binding, stale window rejection, PNG validation, capture idempotency, API metadata-only response, CoreGraphics window IDs and observer argument safety. No tests, compile checks or live macOS TCC checks were run for this batch.
- Scope still open: user-selected file import, Flutter/Desktop capture UI, remote Provider authoritative model registration and selected-Provider attachment delivery. The internal one-time disclosure release service is not yet connected to Provider request construction. Feature gates remain disabled.
- Source commits: 4cae3415fc09d73c6984c00b6305ce2332885087, 50421a52110727318983bc9c0caa556eb836c800, 952a10c8fa109f2e9a21a46f17eaf4db95311c7c, 46b561a5323d05dfcf0070a528b03df9386d0dc9, e1c858d67d5747b865f5e2734d97bda384b3e2c9, 3817c1cde61c1d78d30061c47552c18a640cfa72, f535ece93c43facd5cf8f4ee661df92e07d4e560.

---

## 2026-11-03 — CU-BD-04 durable disclosure review and one-time release source (LOCAL VALIDATION PENDING)

- Added a dedicated ComputerUseDisclosureStore, separate from Action approval records. Disclosure records bind request, conversation, exact Provider/model, opaque payload reference, source label, MIME type, byte length, SHA-256, sensitivity and expiry into an immutable digest.
- Added authenticated Local Desktop API routes to create a disclosure review record from an already-staged trusted payload and to approve/reject it. The API checks request/conversation ownership, active Computer Use request state, persisted Provider/model identity, ingress direction and exact canonical payload destination. It returns metadata only, never payload bytes.
- Added ComputerUseDisclosureService.release(): it durably claims an approved disclosure before reading payload bytes, revalidates envelope metadata and uses read_for_provider() for exact request/Provider/model and integrity enforcement. Claiming is at-most-once; interrupted releases recover as unknown and are never replayed.
- AgentContainer now owns the disclosure store/service, cancels pending/approved disclosures on request termination, and recovers interrupted releases at Backend startup. The service is rebound to the current payload store after lifecycle restart.
- Added store, service, API and AgentContainer regression source. No tests, compile checks or live macOS capture checks were run for this batch.
- Scope boundary: this batch implements the durable approval/release boundary only. Trusted app/window/file capture and attachment delivery into the selected Provider request are still outstanding; remote Provider model identity is not yet registered. No endpoint exposes released bytes to Desktop, and all Computer Use feature gates remain disabled.
- Source commits: c40b03a461f5893be5f81ed84311e8053715aad6, 0ab4965761ccf60732e23211ce7d415b664786de, 96fea0651eb96f8ed4cc40e995313fd62ad6de64.

---

## 2026-11-03 — CU-BD-04 inbound payload destination binding source added (LOCAL VALIDATION PENDING)

- Direct-main commit: `e733d5a65d2450b0fdfb044f917b6454df59abfc`.
- Added exact request + Provider + model + direction enforcement to payload disclosure reads, with digest/length revalidation and regression tests.
- This closes only a storage authorization gap. Full capture, disclosure approval/release, and selected-provider delivery are not yet implemented. Keep Computer Use disabled.
- Validation commands and evidence status: `docs/history/VALIDATION_LOG.md`.## 2026-11-03 — CU-BD-03B cross-process temp recovery source added (VALIDATION PENDING)

- Payload store and macOS staged transfer now use stable application-owned temp roots, locked per-process run directories and conservative TTL-based orphan recovery. Active owners, symlinks, unknown files and unexpired staged application copies are preserved; AgentContainer retains prior indexes when close fails and refuses unsafe replacement.
- Added recovery regression tests; this source update has not yet been locally validated. Required focused/full Backend, Workspace, compile/diff and real Preview checks are listed in `docs/history/VALIDATION_LOG.md`.
- CU-BD-03B remains not accepted; packaged-app/TCC acceptance is still open. Computer Use flags remain disabled.

---

## 2026-11-03 — Workspace Regression locally revalidated (USER-REPORTED PASS)

- Developer-reported local macOS Backend run of the nine prescribed Workspace Regression modules: **60 passed, 2 subtests passed, 0 failures** in 0.42s.
- Workspace Regression gate: **PASS** for the tested scope. The result is user-supplied local evidence, not an independently executed test run in this documentation environment.
- This closes the Workspace Regression gate only; it does not establish overall CU-BD-03B/product acceptance. Keep Computer Use flags enabled=False and execution_enabled=False.
- Exact command and scope limitations: docs/history/VALIDATION_LOG.md.

---

## 2026-11-03 — CU-BD-03B request-terminal cleanup local validation (USER-REPORTED PASS)

- Developer-reported local macOS Backend validation: six focused modules **55/55 PASS**; full Backend suite **2,281 tests, 10 skipped, zero failures/errors**.
- `python -m compileall agent api tests` completed without errors; `git diff --check` returned no errors.
- Opt-in Preview smoke passed **1/1**. The developer's visual confirmation of the checkerboard rendering/no error dialog is recorded in the preceding Preview validation entry.
- The two PermissionError traces were intentional cleanup-failure injection; both corresponding tests passed.
- Evidence is supplied terminal output, not independently rerun here. The full-suite command invocation was not present in the supplied excerpt.
- The landed RequestStateManager/AgentContainer terminal cleanup implementation is locally regression-validated. Workspace regression and broader CU-BD-03B/product acceptance remain separate gates. Computer Use flags remain disabled.
- Implementation commit: `78bece7e9942a9bd58f22334098dece2548616b1`. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-03 — CU-BD-03B request-terminal payload cleanup landed directly on main (LOCAL VALIDATION PENDING)

- Implementation and regression tests are committed directly to `main` at `78bece7e9942a9bd58f22334098dece2548616b1`; no new branch or PR was used for this landing.
- `RequestStateManager` invokes the injected cleanup callback only after durable terminal transitions for opted-in Computer Use requests. AgentContainer binds the callback to source-payload cleanup; callback failures are logged and retried by the existing periodic sweep.
- Source payload bytes are removed at Request terminal. Staged target-application copies remain until the 300-second TTL because `open -a` does not prove asynchronous application consumption has finished. Unlink failures retain in-process records for retry; expired source payload references fail closed.
- Payload indexes and temporary roots are process-local; crash-time orphan discovery across process restarts remains outside this batch. Computer Use flags remain `enabled=False` and `execution_enabled=False`.
- Local validation of this landed revision is pending. The developer's preceding run (before this commit existed on `main`) reported 43 passing tests plus one missing-module import error; `compileall` and `git diff --check` were clean. Those results do not validate this implementation. Rerun the focused suite after pulling this commit, then full Backend discovery and the opt-in Preview smoke.
- Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-03 — CU-BD-03B live Preview dispatch smoke (USER-REPORTED PASS; VISUAL ACCEPTANCE CLOSED)

- Developer-reported macOS smoke command `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` passed **1/1**. Preview reported the staged PNG in its open-document list and staged bytes matched the generated fixture.
- Developer subsequently confirmed that Preview visibly rendered the red-and-blue checkerboard and reported no import/error dialog. This closes the human visual-confirmation sub-gate for that smoke.
- Combined focused automated evidence is 57/57 unit/integration tests plus 1/1 live Preview dispatch smoke. This is not full Backend/Workspace acceptance.
- CU-BD-03B remains **PARTIALLY VALIDATED / NOT ACCEPTED** remaining contract/lifecycle gates. Details: `docs/history/VALIDATION_LOG.md`.
- Computer Use flags remain `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — CU-BD-03B lifecycle hardening + live Preview smoke source (SOURCE UPDATED; LOCAL/macOS VALIDATION PENDING)

- Added request-scoped cleanup methods to the trusted payload store and macOS staged-transfer manager. Cleanup for one request does not remove another request's files.
- AgentContainer now exposes TTL cleanup and a shutdown method. Shutdown terminates managed child processes first, then closes the staged-transfer manager and payload store; a subsequent app lifespan recreates the stores and rebinds the adapter.
- FastAPI lifespan now runs a 30-second expiry sweep and closes the AgentContainer resources during shutdown. The configured payload/transfer TTL remains 300 seconds; expiration is swept on the next interval.
- Added lifecycle regression source for request isolation and container cleanup, plus opt-in `tests.test_macos_payload_transfer_real_smoke`. The macOS smoke opens a generated PNG in Preview, checks Preview's document list, and requires a human visual confirmation of rendered content/no error dialog.
- **NOT RUN in this environment:** focused tests, compileall, full Backend suite, `git diff --check`, or live Preview smoke. Do not treat the source test as live macOS evidence. Exact command: `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` from `backend/`.
- Important scope: TTL expiry is automatically swept; explicit `cleanup_request(request_id)` is exposed for request-terminal integration but is not yet wired to every RequestStateManager terminal transition. Computer Use execution flags remain disabled.

---

## 2026-11-03 — CU-BD-03B canonical Action runtime integration (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added the `IMPORT_PAYLOAD` Computer Use Action and wired it through the existing approval digest, authenticated proposal validation, one-time execution claim, ActionExecutor, ComputerUseEngine and injected MacOSComputerAdapter.
- AgentContainer now composes a trusted request-scoped payload store and MacOSPayloadTransfer using the existing ProcessManager. Request identity is taken from ProcessManager's execution context; the cancellation API now recognizes this managed operation.
- Exact proposal fields bind opaque payload reference, SHA-256, MIME type and target application. A successful `open -a` dispatch is reported as **unknown/unverified**, never as confirmed application acceptance.
- Added a canonical approval-to-adapter integration test and cancellation-route coverage. These tests, compileall, full Backend regression and live macOS application import have NOT RUN after this integration.
- API execution remains disabled (`enabled=False`); Computer Use feature flags remain unchanged.

---

## 2026-11-03 — CU-BD-03B controlled macOS file/image handoff (SOURCE ADDED; VALIDATION PENDING)

- Added `backend/agent/computer_use/macos_payload_transfer.py`, a private staged-file handoff helper for already-approved request-scoped payloads. It validates direction, destination application, digest, MIME allowlist and exact bytes before dispatching `open -a` through ProcessManager. Results are `dispatched_unverified` or `unknown`; no UI-effect success is inferred.
- Added focused unit-test source; tests, compileall, full Backend regression and live macOS application import have NOT RUN. The helper is not yet wired into the canonical Action/approval runtime, so CU-BD-03B remains incomplete.
- Computer Use remains disabled (`enabled=False`, `execution_enabled=False`).

---

## 2026-11-03 — CU-BD-03A Swift Unicode API correction (LOCAL VALIDATION PASS)

- The Unicode helper now uses the Swift instance method `CGEvent.keyboardSetUnicodeString(stringLength:unicodeString:)`, replacing the obsolete C-style API reported by the macOS 27.2 SDK compiler.
- A focused source-regression test was added. Developer-reported local validation passed: 52 focused regression tests and all 3 opt-in live macOS Unicode smoke tests, including actual TextEdit insertion. `compileall` completed without reported errors and `git diff --check` reported no errors; see `docs/history/VALIDATION_LOG.md`.
- CU-BD-03A local validation is complete for this test scope. `enabled=False` and `execution_enabled=False` remain unchanged.

---

## 2026-11-02 — ADR-072: Bidirectional Computer Use contract recorded (IMPLEMENTATION PENDING)

- Computer Use is one bidirectional capability: Computer → Agent/selected Provider ingress and Agent/selected Provider → Computer egress. Data capture/transfer is an internal Computer Use domain, not a separate product capability.
- Canonical contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; decision: ADR-072 in `docs/03_ARCHITECTURE_DECISIONS.md`.
- Extend the current approval/digest, ActionProtocol/ActionExecutor, ComputerUseEngine, discovery/observation, macOS adapter, ProcessManager and Workspace boundaries. Existing code is retained; no rewrite is authorized.
- Implementation sequence: CU-BD-02 typed envelope/payload store; CU-BD-03 outbound transfer; CU-BD-04 inbound capture to selected Provider; CU-BD-05 capability negotiation; CU-BD-06 verification/acceptance.
- Known gap: macOS TYPE_TEXT currently uses layout-dependent System Events keystroke and does not satisfy arbitrary Unicode fidelity.
- This is a documentation/architecture milestone only. No bidirectional transfer implementation or local validation is claimed. Keep `enabled=False` and `execution_enabled=False`.
- Code baseline reviewed: `5415d9c29d54834d292687af98a3bd0792514ab0`.

---

## 2026-11-02 — Explicit macOS input target binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- \`CLICK\`, \`TYPE_TEXT\` and \`PRESS_KEY\` proposals now require an exact \`target_application\` process name. The macOS helper resolves exactly one matching System Events application process, checks that it is frontmost, sends the event through that process object, and returns the resolved PID.
- Missing, ambiguous, non-frontmost, malformed or unconfirmed target identity fails closed before the Action is reported successful. The approved proposal digest binds the target process name.
- Result status remains \`helper_completed\`: target-process precondition/PID confirmation is not proof that the intended UI effect occurred. No hidden screenshot or OCR verification is added.
- Focused Backend tests, compileall and controlled live TextEdit verification have **NOT RUN** for this source update. Keep \`enabled=False\` and \`execution_enabled=False\` unchanged.

---

## 2026-11-02 — CU-04C live macOS Debug, managed process lifecycle and Workspace regression (USER-REPORTED LOCAL PASS; FULL ACCEPTANCE OPEN)

- Latest developer-reported local validation adds real macOS Debug adapter evidence: Calculator launch/focus/close returned verified process state; READ_SCREEN returned a valid PNG; ProcessManager cancellation and timeout probes cleaned up all child processes; focused regression passed 39/39; Workspace regression passed 53 tests plus 2 subtests.
- Terminal-context Screen Recording and System Events probes succeeded. These results do not prove TCC permission for the Flutter app identity or packaged Release, and permission-denied behavior has not yet been exercised.
- Click/type/key resulting UI effects are not independently verified; the keyboard helper reports helper completion only. Packaged Release and end-to-end OS execution acceptance remain open.
- Evidence is developer-reported local output. Detailed scope and commands/results: `docs/history/VALIDATION_LOG.md`; CU-04C checklist: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.
- API composition remains `enabled=False`; `execution_enabled=False` remains unchanged. Computer Use OS Action execution is not enabled or accepted.

---

## 2026-11-02 — CU-04C focused Backend validation checkpoint (USER-REPORTED PASS; MACOS RUNTIME PENDING)

- The developer reports 73/73 focused Backend tests PASS across `test_macos_computer_use_verification`, `test_process_manager`, `test_macos_computer_use_adapter`, `test_computer_use_execution_use_case`, and `test_computer_use_approval_api`.
- `python -m compileall agent api tests` also completed successfully.
- These results validate the reported local unit/regression batch only. Live macOS Debug/TCC behavior, real OS helper actions, permission-denied/timeout scenarios and Workspace non-regression remain open.
- API composition remains `enabled=False`; `execution_enabled=False` remains unchanged. No OS Action execution is accepted or enabled.

## 2026-11-02 — Whisper fallback candidate build, preflight and transcription exercised (USER-REPORTED PASS; ACCEPTANCE PENDING)

- On the developer's Apple M4, the macOS 27.2 candidate build completed for pinned llama.cpp and whisper.cpp sources, producing three arm64 candidate binaries. Developer-reported preflight passed metadata/SHA-256 checks, architecture and dynamic-linkage audits, and both CLI startup checks.
- A model-backed Whisper transcription of the pinned 11-second JFK sample using `ggml-tiny.bin` succeeded. Runtime output identified the Apple M4 Metal backend; reported total time was 587.47 ms.
- The separate `ggml-tiny-encoder.mlmodelc` Core ML model failed to load. The configured ggml fallback continued and produced the expected transcription. This validates fallback operation and the tested Metal path, **not Core ML acceleration**.
- Evidence is developer-supplied terminal output. Candidate remains **not accepted**: llama.cpp model-backed generation, app staging, final bundle signature verification, Developer ID signing, notarization and product readiness are not established. No readiness flags or app payload were changed.
- Detailed commands, output scope and limitations: `docs/history/VALIDATION_LOG.md`. Build/profile design: `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md` and `desktop/macos/InferenceEngines/README.md`.

## 2026-11-01 — Whisper Core ML fallback build-profile correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Implementation commit on `main`: `6d0436c197ecf22c2e77eb51241c310e584a607f`.

- The pinned whisper.cpp source requires a separate `ggml-*-encoder.mlmodelc` when Core ML is compiled in unless `WHISPER_COREML_ALLOW_FALLBACK` is defined. The macOS candidate build profile now enables that fallback while preserving `WHISPER_COREML=ON` and `GGML_METAL=ON`.
- Candidate metadata records exact build profiles; candidate verification and staging fail closed when profile metadata is absent or mismatched. This prevents reusing the earlier candidate built with fallback disabled.
- This change permits the ggml Metal/CPU path when the optional Core ML encoder is missing; it does not package an encoder or prove Core ML acceleration. Real transcription and Metal execution remain local validation gates. No readiness flags were changed.
- Implementation location: `main` (direct commit; branch/PR workflow is not used). local macOS build, preflight, staging and model-backed smoke test pending.

## 2026-11-01 — Batch 2 Cancellation UI Integration (FOCUSED LOCAL TESTS PASS; FULL ACCEPTANCE PENDING)

- Desktop now tracks the active request ID for Local Ollama/GGUF generation as well as Task API-backed provider requests. The Cancel control is disabled until the Local user turn is persisted and the request ID is available; a progress state prevents duplicate cancellation submissions.
- Local generation sends its opaque `request_id` even when Computer Use is disabled. Backend registers the request in the existing RequestStateManager, transitions it through queued/running/completed/failed/cancelled, and reuses the existing `POST /api/v1/task/{request_id}/cancel` endpoint.
- Added a request-scoped Local inference coroutine registry. Task cancellation signals the matching active handler. GGUF cancellation kills and awaits the exact `llama.cpp` child; Ollama cancellation closes the in-flight HTTP request and does not claim rollback of daemon-side computation.
- Late Local inference responses/errors are ignored in Desktop after Backend-confirmed cancellation. Cancellation is not reported as successful unless the same request ID is confirmed in cancelled state.
- Developer-reported focused validation: Backend **41/41 PASS** plus `python -m compileall agent api tests`; Flutter **63/63 PASS** across the three cancellation-related targets. This does not establish full-suite or device-level acceptance.
- A follow-up analyzer cleanup updated async BuildContext guards, removed dead inference UI code, migrated deprecated opacity/state APIs, and applied a null-aware map entry. These source changes have NOT yet been revalidated locally; the previous 34-finding analyzer output must be rerun.
- Canonical Desktop lifecycle and current evidence: `docs/desktop/LOCAL_INFERENCE_CANCELLATION.md` and `docs/history/VALIDATION_LOG.md`. Current source tip: `7d228c63d0fffbc9c1f42058434282cc5b93017c`. Two mocked GGUF child cleanup regression tests have since been added; they are not yet run. Full suites, macOS Debug/Release, real Ollama/GGUF cancellation, and Workspace regression remain pending. Computer Use proposal approval remains review-only and OS Action execution remains disabled.

## 2026-11-01 — CU-04D READ_SCREEN cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Screen capture now uses the injected request-scoped ProcessManager and the authenticated active-execution cancellation route supports READ_SCREEN. Cancellation is reported only through the managed helper result; image temp-file cleanup remains guaranteed.
- Observer, adapter and API regression tests were added. Local validation pending. Execute API remains disabled; no real macOS Screen Recording permission/E2E validation is claimed.

## 2026-11-01 — CU-04C validation update

- The authenticated managed-process cancellation API and ProcessManager changes passed the developer-reported focused local regression: 103/103 tests across 11 Backend modules, plus successful `compileall` (see Validation Log).
- Full Backend suite, Flutter, real macOS Accessibility/OS Action, READ_SCREEN cancellation and packaged acceptance remain unvalidated. Execute API remains disabled.

## 2026-11-01 — CU-04C active helper cancellation API (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added an authenticated cancellation route for a proposal currently in `executing` state. It verifies request/conversation ownership, request-level opt-in and the durable admission fence before delegating to ComputerUseEngine cancellation.
- Cancellation is currently supported only for managed macOS helper actions (launch/focus/click/type/press-key). Screen observation remains explicitly unsupported by this route.
- API reports confirmed helper termination separately from unconfirmed cancellation and always preserves an `unknown` outcome until the original worker persists its result; no claim is made that side effects were rolled back.
- ProcessManager avoids stale cancellation markers when no child process is active. New API/ProcessManager tests are pending local validation.
- Execute API remains `enabled=False`; OS Action execution remains disabled.

## 2026-11-01 — CU-04C request-scoped macOS process cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Canonical Action dispatch now carries the owning request ID into a scoped ProcessManager context.
- MacOSComputerAdapter delegates cancellation to its injected ProcessManager; managed AppleScript/application helpers and Workspace-rooted RUN_PROCESS can be terminated by exact parent request ID where a tracked child process exists.
- Process termination is reported as confirmed only after the child process is observed stopped. Uncertain Action outcomes remain `unknown` and are not replayed.
- Added focused tests; local Backend validation is pending. This does not yet add an end-to-end API cancellation route, READ_SCREEN cancellation or post-action verification.
- Execute API remains disabled (`enabled=False`); real OS Action execution remains disabled.

## 2026-11-01 — CU-04C admission and recovery validation update

- Added atomic admission/cancellation race, admission-fence persistence failure and restart/no-replay regression coverage.
- Latest developer-reported focused validation: 84/84 tests PASS across nine Computer Use Backend modules; `python -m compileall agent api tests` completed without reported errors.
- Evidence and scope are recorded in `docs/history/VALIDATION_LOG.md`.
- This is focused Backend validation only. Adapter-level active OS operation cancellation, post-action verification, Flutter integration and full product acceptance remain open.
- Execute API composition remains `enabled=False`; real OS Action execution remains disabled.

## 2026-11-01 — Deferred TaskRunner request identity fencing (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Fixed deferred semantic admission to reuse the original persisted request rather than attempting a duplicate RequestStateManager.create() with the same ID.
- Generic requests now enter the persisted `queued` state before background NLU starts. This aligns API acknowledgement with stored lifecycle state and allows cancellation during semantic admission; `created` requests are not cancellable, matching the lifecycle contract.
- Deferred continuation verifies request ID, provider, original prompt and computer_use_enabled against persisted state. After NLU it rechecks the same request is still queued; cancellation prevents execution submission and project initialization.
- Queued requests may terminate as intelligence_proposed, planning_review_required, clarify or rejected after semantic admission. Added regression tests for request reuse, identity mismatch and cancellation during NLU.
- Local Backend tests and compile checks have NOT yet been run; no PASS is claimed.

## 2026-11-01 — Batch C composition and policy alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- AgentContainer now injects the existing ProcessManager and WorkspaceManager into MacOSComputerAdapter, so its optional RUN_PROCESS implementation is backed by the Workspace-rooted TerminalProcessBoundary rather than an unconfigured adapter.
- The Chat Computer Use policy allowlist now contains only the six currently permitted non-destructive actions. CLOSE_APPLICATION remains destructive and RUN_PROCESS remains policy-disabled; adapter implementation/capability alone does not grant authority.
- Added focused composition/policy tests covering dependency identity and fail-closed policy decisions. Tests and compileall have NOT been run locally. API execution remains `enabled=False`.

## 2026-11-01 — Batch B implementation update (LOCAL VALIDATION PENDING)

- Local Ollama/GGUF Computer Use requests are bound to RequestStateManager after exact conversation ownership validation; registration is idempotent and fail-closed on identity conflicts/cancellation.
- Request creation is serialized with the Computer Use admission lock; initial Local requests can be cancelled.
- Backend Execute response now matches Flutter's strict fail-closed DTO by including `execution_enabled=false`.
- Focused Backend tests were added but have not been run locally. API execution remains disabled.
- Contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; validation: `docs/history/VALIDATION_LOG.md`.

## 2026-11-01 — Computer Use current status (documentation reconciliation)

- Full repository audit: `docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md`.
- Workspace/IDE Computer Use Phase 11/17 is an existing implementation; do not rebuild its discovery, observation, guarded input, process-boundary or workflow primitives.
- Chat proposal/approval, one-time claim/recovery, typed one-Action use case, AgentContainer composition and authenticated Execute/Status routes exist in Source.
- The API composes the execution use case with `enabled=False`; OS Action execution remains disabled. Route/use-case presence is not activation.
- Batch B source now registers Local Ollama/GGUF request identity in RequestStateManager and aligns the Execute response DTO with Flutter; local validation is pending. Remaining integration gates: Provider/WebView proposal extraction, AgentContainer capability/dependency parity, execution UI, adapter-level cancellation and post-action verification.
- This status is based on static Source/documentation review; no tests were run for this documentation batch.
- Older dated entries retained below are historical snapshots as of their own dates; they are not the current Computer Use status where they conflict with this 2026-11-01 update.

## 2026-10-31 — CU-04C first Backend execution slice added (LOCAL VALIDATION PENDING)

**Historical 2026-10-31 implementation snapshot (superseded):** At that point the typed use case had not yet been wired and no Execute endpoint existed. Current 2026-11-01 status is recorded above: AgentContainer composition and authenticated Execute/Status routes now exist, but API composition remains disabled with enabled=False. Local Chat RequestState identity and remaining runtime acceptance gates remain open.
- Canonical contract and implementation boundaries: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; CU-04C checklist: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.

## 2026-10-31 — CU-04B authentication validated; CU-04C execution runtime design started

- CU-04B source is implemented and local Debug validation is **USER-REPORTED PASS**: Backend focused suites 54/54 + 14/14, Flutter auth test 2/2, Python compileall, macOS Debug build, unauthenticated auth-check 401 and Flutter-authenticated readiness 200. `flutter analyze` still reports 35 issues; packaged Release credential flow is not validated. Full evidence: `docs/history/VALIDATION_LOG.md`.
- Debug Backend launch must retain both `MYAGENT_APP_BUNDLE_PATH` (Debug app bundle discovery) and `MYAGENT_LOCAL_CLIENT_TOKEN` (256-bit local caller credential). They serve different purposes.
- CU-04C is now **DESIGN ONLY**. Repository review found the approval claim/finish/recovery state machine and the ComputerUseEngine/ActionExecutor boundaries, but no connected execution use case or execute endpoint. OS Action execution remains disabled.
- Canonical CU-04C design: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; roadmap: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.
- Hard constraints: one approved proposal authorizes exactly one Action; reconstruct execution input server-side; claim before side effects; route through ActionExecutor → ComputerUseEngine → trusted adapter; never replay an unknown outcome; do not reuse multi-step workflow orchestration; preserve single-process store constraint until storage is made cross-process safe.

## 2026-10-31 — CU-04B local Desktop authentication (IMPLEMENTED; LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Added a Backend dependency for the Computer Use proposal API requiring a 256-bit Bearer token from `MYAGENT_LOCAL_CLIENT_TOKEN`; missing server configuration fails with 503 and missing/incorrect credentials fail with 401 using constant-time comparison.
- Packaged macOS AppDelegate provisions a fresh per-launch cryptographic token and shares it only with its child Backend and owning Flutter engine over the private MethodChannel. Debug mode requires the same exported token in both manually started processes.
- Flutter obtains and validates the token before Backend readiness checks; readiness now includes an authenticated `/api/v1/computer-use/auth-check` call. Computer Use proposal list/create/decision calls attach the token.
- Scope is intentionally limited to Computer Use proposal APIs, not every Backend route. Token possession does not defend against a compromised same-user process. No OS execution endpoint was added; OS Action execution remains disabled.
- Local Backend tests, Flutter tests/analyzer, macOS build and manual Debug/packaged credential checks are pending. No PASS is claimed.

## 2026-10-31 — CU-03 cancellation-bound unconsumed approval invalidation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Unconsumed proposals (`pending_approval` and `approved`) belonging to a cancelled Chat request are now transitioned to `cancelled` in the durable approval store. The transition is request-scoped and idempotent; rejected, expired and unrelated proposals are preserved.
- Task cancellation, cancelled-task status polling and startup reconciliation invoke the invalidation path. Proposal admission also rejects late submissions for a Task-backed request already marked cancelled. A post-persistence recheck closes the cancellation/admission race. This slice covers Task API-backed Chat; Local Ollama/GGUF generation cancellation remains a separate open integration. The approval decision API independently refuses late approval when the owning request is already cancelled.
- Store/API regression tests were added but have not been run locally. See `docs/history/VALIDATION_LOG.md`; do not treat this source update as validated. Provider/WebView proposal extraction, full local caller/session authorization, execution-time approval consumption and broader execution reconciliation remain open. OS Action execution remains disabled.

## 2026-10-31 — CU-03 local validation update (USER-REPORTED)

- After pulling the proposal response-status correction, the focused Backend approval/store/macOS suite passed **37/37**; the related Computer Use/Action regression suite passed **14/14** in the preceding local run; `python -m compileall agent api` completed without reported errors.
- Desktop `conversation_timeline_test.dart` passed **5/5**. The command targeting `test/services/native_inference_service_test.dart` could not load because that file does not exist; equivalent test coverage must be inventoried before deciding whether a new test is needed.
- Earlier supplied Flutter evidence remains: full suite **432/432 PASS** and analyzer **61 issues** (2 warnings, remaining info diagnostics); those broader checks were not rerun in this update.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`. CU-03 is not fully accepted: Provider/WebView extraction, stronger caller/session authorization, cancellation/reconciliation, execution-time approval consumption and manual macOS checks remain open. OS Action execution remains disabled.

## 2026-10-31 — CU-03 proposal admission response correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- The proposal-create endpoint now emits HTTP 201 only when a proposal is persisted. Fail-closed non-admission outcomes such as `computer_use_disabled` return HTTP 200, matching the existing API regression contract and avoiding a false resource-created status.
- Developer-reported pre-fix Backend evidence: the focused approval/store/macOS suite had 36/37 tests pass; the disabled-mode status assertion failed (201 received, 200 expected). The related 14-test Computer Use/Action regression suite passed and `compileall` completed.
- Source fix and documentation are committed on `main`; the focused Backend suite must be rerun locally. No post-fix PASS is claimed. OS Action execution remains disabled.

## 2026-10-31 — CU-03 proposal validation hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Proposal admission now passes through strict `ActionProtocol.normalize_many_strict` and a side-effect-free `ComputerUseEngine.validate_proposal_request` boundary.
- The macOS adapter validates the exact parameter keys and value bounds for click coordinates, text input, key allowlist, application names and read-screen requests before a proposal can be stored. The existing execution path is unchanged; proposal-only validation is a separate adapter hook.
- Destructive classification is trusted by the Backend (`close_application` is classified destructive and remains denied by the current policy); it is no longer accepted from model output. No arbitrary process/shell proposal is accepted by the current policy.
- Added macOS proposal-validation regression tests. Backend/Flutter tests, formatters, analyzers and manual macOS validation remain NOT RUN. No PASS is claimed.

## 2026-10-31 — CU-03 Chat proposal review path (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Local Ollama/GGUF Chat now asks the selected model for a single structured Computer Use proposal when the per-turn toggle is enabled. Plain-text responses remain ordinary Chat responses; malformed JSON/proposals fail closed.
- Local Chat persists the user turn with its request identity so the Backend can bind a proposal to the exact conversation/request. Flutter loads durable proposals when a conversation is reopened and renders independent Approve/Reject controls per Action.
- Backend canonicalizes proposals through `ActionProtocol.normalize_many_strict`, checks the configured Computer Use policy and adapter capability without side effects, and persists the exact action digest. Decision requests include conversation identity and digest.
- **Approval remains review-only:** the UI explicitly states that no OS action will run. There is no execution API, no automatic execution after approval, and no approved-action consumer. Provider-backed/WebView proposal extraction is not yet connected. Parameter-specific adapter validation and stronger local-client/session authentication remain open.
- Added Backend API/store tests and Flutter timeline tests. Backend/Flutter formatting, analyzers, tests and macOS manual validation were NOT RUN here. No PASS is claimed.

## 2026-10-31 — CU-03 approval lifecycle backend foundation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Implementation details: `docs/backend/COMPUTER_USE_APPROVAL_LIFECYCLE.md` and `docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md`.
- Added a durable, atomic JSON-backed per-Action approval store with versioned SHA-256 binding over request/conversation/provider/model/action/parameters/timeout/destructive flag.
- Added proposal create/list and explicit approve/reject API routes. Proposal creation is tied to a request already present in the specified conversation, requires `computer_use_enabled=true`, and validates the action against the configured Computer Use policy and adapter capability before persisting it.
- Added idempotent proposal creation by request-scoped idempotency key, idempotent same-decision retries, conflicting-decision rejection, digest mismatch rejection, expiry, and persistence across Backend restart.
- Exposed side-effect-free `ComputerUseEngine.validate_request()` and reused it from execution so proposal admission and execution share policy/capability validation.
- **Safety boundary:** CU-03 approval records a decision only. No execute endpoint was added; approved records do not trigger OS interaction. Provider-output proposal extraction, parameter-specific adapter validation, Flutter proposal cards/decision UI, execution-time approval consumption, and full identity/authentication hardening remain outstanding before CU-03 can be accepted or OS Action execution enabled.
- Added focused approval-store unit tests. Tests were not run in this environment; developer must run the local commands recorded below. No PASS is claimed.

## 2026-10-31 — CU-02 GGUF Chat E2E (USER-REPORTED PASS)

- Selected model: `dolphin3-ollama.gguf` from the managed model store.
- Developer ran the macOS Debug app with the local Backend and reported the following Chat-path requests: conversation creation/message persistence returned HTTP 200; `POST /api/v1/native-inference/gguf/generate` returned HTTP 200; the assistant message append returned HTTP 200.
- Developer then queried `GET /api/v1/native-inference/status`; returned `runtime.verified_for_generation=true` and `runtime.ready_for_generation=true`.
- Developer confirmed the exact response `CU02_GGUF_E2E_OK` appeared in the Chat UI and remained present after reopening the conversation.
- **Result:** real model-backed GGUF Chat generation, UI display, and conversation persistence are USER-REPORTED PASS. This is manual end-to-end evidence supplied in the project conversation; it was not independently executed in this documentation environment.
- **Boundary:** this result covers text generation and Chat persistence only. No proposal parsing, approval lifecycle, OS Action execution, or Workspace execution was exercised or enabled. Keep OS Action execution disabled.
- Local checkout at time of evidence: branch `main`, HEAD `7511273886c8bc4f280c134288f0bc635dc1b253`, tracking `origin/main`. Working tree also contained modified request-state test fixtures and untracked `backend/data/conversations/` and `backend/data/providers.json`; these runtime/test data files were left untouched and excluded from documentation changes.

## 2026-10-31 — CU-02 Local model envelope verification and GGUF identity audit

- Confirmed the GGUF adapter returns `model_id = model.name` and the absolute `model_path`; the API envelope uses `Path(model_path).name`.
- Confirmed Flutter validates GGUF `computer_use.model_id` against the selected path basename (`split(Platform.pathSeparator).last`). These values match for the supported local path representation; no production mismatch was present, so no runtime behavior change was required.
- Added Backend API regression coverage for Ollama and GGUF version-1 envelopes, provider/conversation/request correlation, strict boolean validation, required/bounded identities, disabled-mode metadata rejection, GGUF basename identity, and fail-closed runtime verification.
- Computer Use output remains explicitly untrusted: `proposal_available=false` and `execution_enabled=false`. No semantic proposal parsing, approval, Action execution, or OS interaction is enabled by CU-02.
- Validation evidence supplied by the developer on 2026-10-31: Flutter focused NativeInferenceService tests 23/23 PASS; full Flutter suite 430/430 PASS; Backend native inference suite 27/27 PASS; request identity/persistence suite 12/12 PASS. `flutter analyze` reported 34 info/warning issues and no errors in the supplied output.
- These test results predate the newly added Backend CU-02 regression cases and therefore do not validate those additions. Re-run the focused Backend module after this commit. GGUF/Ollama model-backed E2E and verified bundled-runtime generation remain NOT RUN; GGUF still fails closed unless bundled runtime verification succeeds.
- Source baseline: `94d884835f04f41169699d4fd0e0bed799de9f3b`. New test source and documentation are committed separately; no test execution is claimed for the new revision.

## 2026-10-31 — Computer Use Chat workstream baseline

- Product decisions are fixed: Local execution, Selected provider/model only, and Every Action requires separate explicit approval.
- The canonical design, request/proposal/approval contract, security requirements, CU-00…CU-05 plan, acceptance gates and local test-command baseline are recorded in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; ADR-069 records the architecture decision.
- Status: CU-00 documentation baseline only. Source inventory remains partial; implementation NOT STARTED; local validation NOT RUN.
- Next: complete repository/test inventory, then CU-01 Chat request and Composer wiring. Do not start autonomous or batch execution before per-action approval enforcement exists.

---

## 2026-10-31 — Restore immediate Chat history refresh (SOURCE UPDATED; VALIDATION PENDING)

- Chat history now stores a growable copy of the loaded conversations. This prevents the successful delete handler from throwing while removing an item from the page-level list, before it can update the open dialog's list.
- Source commit: `191ad57ea516b1d687f520d664fe9575cdbf2a5d`.
- Local formatting, focused tests, analyzer, and macOS visual/behavioral verification remain pending; no PASS is claimed.

## 2026-10-31 — Fix chat deletion list mutation (SOURCE UPDATED; VALIDATION PENDING)

- Fixed the runtime exception reported after deleting a chat: `getConversations()` intentionally returns a fixed-length list, and the UI had assigned it directly to mutable state before calling `removeWhere`.
- The home screen now copies loaded conversations into a growable list before storing them. This allows the successful deletion path to update both the page state and the open Chat history dialog.
- Fix commit: `9f2147cdbade70c975b4dce311878712b79748dd`.
- Local Dart formatting, chat deletion flow, focused tests, analyzer, and desktop visual QA remain pending. No PASS is claimed.

## 2026-10-31 — Delete conversations from Chat history (SOURCE UPDATED; VALIDATION PENDING)

- Added a per-conversation delete control to the home screen's Chat history dialog, with an explicit permanent-deletion confirmation and immediate removal from the visible list after the backend confirms success.
- The active conversation cannot be deleted while its response is running. Deleting an idle active conversation clears its transcript and starts a fresh chat.
- Reused the existing backend `DELETE /api/v1/conversations/{conversation_id}` endpoint and durable ConversationStore deletion; no backend contract or storage migration was needed.
- Added TaskService tests for successful DELETE requests, empty IDs, and API rejection.
- Desktop source commit: `b7509e33e44842f608a77d3d1e7dcdc7a1bb7873`; service commit: `15208791aeeb599c97114055e443640fa6829762`; test commit: `871c4a8ac59ad9cf9dd65f7b542638d47e8a3194`.
- Local Dart formatting, TaskService tests, focused chat widget tests, analyzer, and desktop visual QA remain pending. No PASS is claimed.

## 2026-10-31 — Keep the chat scrollbar clear of user messages (SOURCE UPDATED; VALIDATION PENDING)

- Moved the timeline's internal spacing into the scrollable list and reserved a 26 px right-side content gutter. The scrollbar can sit at the conversation panel's edge while right-aligned user bubbles stop before its track instead of appearing underneath it.
- Added a widget regression test for the right gutter and user-message boundary. Message alignment, transcript scrolling, and backend behavior are unchanged.
- Source commit: `d4a1c34f3baf28b10a8564abf2084724756fa054`; test commit: `3270b7d75915bb350ef1d38476c9528d74e04472`.
- Local Dart formatting, focused Flutter test, analyzer, and desktop visual verification remain pending; no PASS is claimed.

## 2026-10-31 — Minimal three-dot assistant loading indicator (SOURCE UPDATED; VALIDATION PENDING)

- Removed the loading bubble/card surface, border, glow, padding, and circular progress ring. While the assistant is responding, the transcript now shows only three small animated blue-accent dots, left-aligned at the assistant response position.
- The three-dot indicator also appears before the first transcript message. Task polling, cancellation, backend lifecycle, and transcript placement are unchanged.
- Source commit: `36c774b8e0c221c0397c561ae1807288574fe509`; regression test commit: `9cebe99487d9a72e6ae7569351349ef0e1ff1808`.
- Local formatting, focused Flutter test, analyzer, and desktop visual verification remain pending; no PASS is claimed.

## 2026-10-31 — Remove sender labels from chat bubbles

- User and assistant message bubbles no longer display `You` or `MyAgent` captions; alignment, styling, message content, persistence, and role semantics are unchanged.
- Regression test added for hidden sender captions and visible message bodies. Source: `9c128394dc9184d7f20ccdb3c5ff0259d54b8d9c`; test: `e872ef973bee4482991a2aed099ef38af7d7aca2`.
- Local formatting, focused Flutter test, analyzer, and visual QA are pending.

## 2026-10-31 — Animated welcome-to-conversation layout (SOURCE UPDATED; VALIDATION PENDING)

- On the first valid send or when opening a saved conversation, the centered welcome state transitions to an expanded conversation pane; the Orb and greeting fade/slide upward.
- The transcript occupies the main available height and scrolls independently. The black composer is anchored at the bottom; New Chat restores the centered welcome state.
- Provider selection/routing, backend task lifecycle, and message persistence are unchanged.
- Source commits: `f453a4b62ee7a4d63943d0186bc54fd9a674f6a8`, `b92368cae943274abcfb55aa7101bbd20f3c7987`, `3653aab3ba079ffdbe68e8b4722836543275b737`, `ab4e33114b16dbbf9ad8513dd2608b79b483d2e5`, `7c3d0884e74adbefc4add0d476f82f6f11153aab`, `bcc2ad4b576e48736922561d52a36dd94d7044d0`; regression test: `540e27278575d242d5eb8ac3d468dc66afe39d83`.
- Dart format, Flutter tests/analyzer, macOS build, and visual QA are pending.

## 2026-10-31 — Model selector placement and padding update (SOURCE UPDATED; VALIDATION PENDING)

- Selector is placed beside Computer Use in the left composer control cluster; Voice and Send remain grouped at the right. The left cluster wraps on narrow widths.
- Trigger remains borderless and now uses 4 logical pixels of padding on every side; label-to-chevron spacing is 4 px.
- Regression test checks all-side padding and 8 px spacing after Computer Use. Provider selection/routing is unchanged.
- Commits: source `d7e6cdc06d020851c941a4cdebcfebc300e5e242`; test `ef0c76245f6606816bf7ab448035ce02b83ff481`.
- NOT RUN: Dart format, focused/full Flutter tests, analyzer, macOS build, and manual visual QA.

## 2026-10-31 — Repair chat composer syntax and selector spacing (SOURCE REPAIRED; VALIDATION PENDING)

- Repaired malformed Dart syntax in the composer layout after the developer's focused Flutter test reported unmatched delimiters and a stray `;,`.
- The selector trigger remains borderless and sits 8 logical pixels from the Voice icon. Provider selection/routing is unchanged; regression assertions cover both visual requirements.
- Repair commit: `5b978b515e77592c8e85d2c92ab7411cd756f855`. Dart formatting, Flutter tests/analyzer, macOS build, and visual QA remain pending.

## 2026-10-31 — Borderless model selector aligned with trailing icon controls (SOURCE UPDATED; VALIDATION PENDING)

- Removed the outline from the model-selector trigger while retaining its sidebar-tinted fill and accent text/icon.
- Moved the selector from the left toggle cluster to the trailing control group, directly before the Voice icon with an 8 px gap in wide and compact layouts. The flexible spacer now sits before the selector rather than between the selector and right-side icons.
- Provider IDs, selection callback, popup menu styling, and routing are unchanged. Regression assertions check the trigger has no border and selector-to-Voice spacing is 8 px.
- Commits: source `eca9427d78d45ad2bc3e68368220d5ef0a859c25`, compact alignment `13f9d0621328d97f0fd5611a060ce61954cdae50`, regression test `7214372d4d8502f749f602e39d8e02c1cffd7396`.
- Local Dart formatting, focused/full Flutter tests, analyzer, macOS build, and manual visual verification remain pending.

## 2026-10-31 — Match chat model selector to sidebar active colors (SOURCE UPDATED; VALIDATION PENDING)

- The selected model label, selected menu item, chevron, and popup outline now use the shared sidebar accent token MyAgentTokens.primaryBright (#3DB1EA); the previous neon turquoise was removed.
- The trigger background and outline match the sidebar selected-button treatment: MyAgentTokens.primary at 22% opacity and MyAgentTokens.primaryBright at 80% opacity.
- Widget regression assertions cover label/icon color, fill, and border. Provider IDs and routing remain unchanged.
- Source commit: 0aa3c798360a58082cfe5af76d19c54474547585; test commits: d744eb872fa59994df0a96c5cf9bb4d633d53556, ceb282f3e6705c6a62e3239430df0e2b3d5e93fe.
- Dart formatting, focused/full Flutter tests, analyzer, macOS build, and visual verification remain pending.

## 2026-10-31 — Chat model selector compact neon styling (SOURCE UPDATED; VALIDATION PENDING)

- Moved the dropdown chevron beside the selected model name, styled the selected label neon turquoise (#39F5E9), and changed the menu to a rounded portrait popup card (190–220 px wide, 240–360 px high).
- Provider IDs, selection callback, and routing remain unchanged. Widget regression assertions cover color and menu geometry/shape.
- Source commits: main selector `8e52202d661de3f3b07788ed464332ffe3f733b2`, portrait sizing `5074cbda77c59d038ea65cee227012f1af2ceedc`; test commits `32f008f4e5b03bfd29a07c832da7c5f7201674ae`, `032700c768e4ec99b8fb05e3a4944283176f7018`.
- Dart format, focused/full Flutter tests, analyzer, macOS build, and desktop visual verification remain pending.

## 2026-10-31 — Strip hyphenated provider suffixes from chat model labels (SOURCE UPDATED; VALIDATION PENDING)

- Developer-reported focused widget test exposed that the display-name normalizer did not remove hyphenated provider metadata such as `-ollama` and `-ollama-library`.
- Updated `_providerModelLabel` to repeatedly remove known provider/library prefixes, suffixes (including hyphenated Ollama/Hugging Face/Model Library forms), and model artifact extensions. Provider IDs and routing values remain unchanged.
- Existing regression assertions cover `dolphin3-ollama → dolphin3` and `Ollama Library · llama-3.2-ollama-library → llama-3.2`.
- Source commit: `d70929713ea62b5c454d7658ccb33cbddbca167e`. Developer-reported analyzer had no errors; focused widget test failed before this fix. Re-run formatter, analyzer, focused/full tests, macOS build and visual check before acceptance.


## 2026-10-30 — Discovery unified model filters (SOURCE UPDATED; VALIDATION PENDING)

- Replaced the separate recommendation toolbar button with a unified filter menu beside catalog Search.
- Available filters: Device match, Popular, Most downloaded, and task specialty; All models clears the active filter. Device match reuses the existing recommendation endpoint; popularity/download sorting and specialty filtering apply to the current result set.
- Regression tests added for specialty filtering and both sort modes. Flutter formatting, tests, analyzer, and macOS visual verification remain pending.
- Implementation commits: helper `ab17380772d1f10b8c6f581eb9144edb2ff40d7c`, UI `8537b0785c06debc3b604bc6d0c12e6a617d6982`, tests `22c6b1d58383946976bd6aab3a207dfaf75d3064`.

---

## 2026-10-30 — Discovery model task chip visual differentiation (SOURCE UPDATED; VALIDATION PENDING)

- Discovery model cards now render the model-purpose label in a compact category-colored chip above the description. The chip uses a subtle accent-tinted fill/border and near-white softened text.
- Color mapping is presentation-only; task classification and unknown-task behavior remain unchanged. Regression tests cover Image generation, Text generation, text contrast tint, and neutral fallback.
- Source commits: `de5fc76449a00145ba4ae9e21eb617e6f73fbcc0`, `77714adddf362fb19c6e8a467286bf821bb1c74c`; test commit: `9902297332792a5a8d23f4214d043e65643ac352`.
- Local Flutter validation and macOS visual verification are pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-30 — Full backend unittest discovery (DEVELOPER-REPORTED PASS)

- Developer ran the full backend unittest discovery suite from `backend/`.
- Result: **2,110 tests passed; 6 skipped; 0 failures** (`Ran 2110 tests in 10.223s`, `OK (skipped=6)`).
- The output was supplied by the developer and was not independently executed in this environment. Skipped tests are not counted as passes.
- This confirms the complete discovered backend unittest suite for the tested local checkout; it does not establish Flutter/Desktop validation, macOS build success, live provider behavior beyond test coverage, or end-to-end model download/generation acceptance.
- Detailed evidence: `docs/history/VALIDATION_BACKEND_FULL_2026-10-30.md`.

---

## 2026-10-30 — Ollama README section-boundary parser fix (FOCUSED VALIDATION PASS; DEVELOPER-REPORTED)

- Corrected README section capture so the next top-level heading is excluded from model description text; nested `h3` subsections remain eligible README content.
- Existing model-catalog regression test now passes in the developer's local run. Reported result: 35/35 model-catalog tests passed; `compileall` and `git diff --check HEAD~5..HEAD` completed without errors.
- Backend source commit: `57bf5a4ea760a3b6ddf3ed4798bc3564689ab918`.
- Validation evidence is developer-reported and has not been independently reproduced here. This is focused backend validation, not full application acceptance. See `docs/history/VALIDATION_LOG.md`.

---


- Corrected README section capture so the next top-level heading is excluded from model description text; nested `h3` subsections remain eligible README content.
- Existing model-catalog regression test covers the reported description contamination and independent split-node size extraction.
- Backend source commit: `57bf5a4ea760a3b6ddf3ed4798bc3564689ab918`.
- Local tests, compileall and diff checks remain pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-30 — Discovery card task, popularity and publisher trust (SOURCE UPDATED; VALIDATION PENDING)

- Discovery cards replace the provider/library label above the description with a model-purpose label derived from Hugging Face task metadata or available Ollama model metadata; insufficient evidence is shown as Task unspecified.
- Download and Like counts are sourced from the Hugging Face API or the public Ollama model page. Missing counts are shown as unavailable.
- A gold verified icon is driven by explicit curated publisher/model-family allowlists; it is not represented as provider cryptographic verification.
- Backend, Flutter, regression-test source, Local AI protocol, Desktop documentation, changelog and validation log have been updated. Local test/format/analyzer/build and live UI verification remain pending.
- Implementation commits are listed in docs/history/CHANGELOG.md; latest source update in this slice: 67c6f1538f8c87980edb554fe02264128260f678.
- Validation log records this slice as PENDING; latest validation-log update: ff7a22496812db98f217e8a868a0cf99cc2137cc.

---

## 2026-10-30 — Expand Discovery model imagery and cyberpunk fallback (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery now checks the publisher's `cardData.thumbnail` first, then reads the public model README and extracts the first declared HTML image, Open Graph image, or Markdown image (including relative paths).
- Ollama model pages now support model-scoped `img`, `og:image`, and `twitter:image` declarations, while preserving the exact model asset-path restriction.
- Discovery cards without a working upstream image now render a custom neural-core/circuit cyberpunk illustration with deterministic per-model accent variation instead of a large initial. This artwork is a fallback, not represented as publisher artwork.
- Regression coverage added for model-card HTML metadata and relative image paths; thumbnail-search tests isolate the README enrichment request.
- Local Python tests, Dart formatting, Flutter analyzer/tests, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.
- Source commits on `main`: backend extraction `76608f821f5408a965e5beee5035b9e4905d93f8`, parser hardening `9f82baeaab03a8bb3741495a4ffb23860938f863`, tests `08e9aa3f94fac30c6f44ab829b411f87d8d79c9d`, Discovery artwork `84fba1188ced8a8ea5dae917f2a5da2acf3918c4`.

---

## 2026-10-30 — Display real model catalog thumbnails (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery now passes through a model card's documented `thumbnail` metadata as `thumbnail_url`, accepting HTTPS URLs only.
- Ollama Discovery now reads each result's public model page with bounded concurrency and extracts only images hosted under that model's own `/assets/library/{model}/` path. Missing or unavailable upstream images are omitted; they are not replaced with a shared fake model image.
- Desktop cards render upstream thumbnails when available. The no-image/error fallback is now a model-specific monogram instead of the same cyberpunk illustration for every card.
- Added regression tests for valid/invalid Hugging Face thumbnail URLs, model-scoped Ollama image extraction, and image enrichment.
- Local Python tests/compileall, Dart formatting, Flutter analyzer/tests, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.
- Implementation commits on `main`: backend `b9e82c1c38d64a375155297a12350133c48dd426`, desktop `851113499881f53c20890ad55c59f291814ad349`, regression tests `c179f617be9aeb18698286bab5b9ebfaa2dff29d`.

---

- Backend image metadata contract: `docs/backend/MODEL_CATALOG_IMAGE_METADATA.md`.

## 2026-10-30 — Keep Discovery pagination controls fixed and icon-only (SOURCE UPDATED; VALIDATION PENDING)

- Reserved a stable results viewport sized for the eight-card page at the active responsive column count. The centered page-navigation loader occupies that viewport, keeping the pagination controls at the same vertical position rather than moving directly below the loader.
- Previous/Next controls are always rendered in Discovery mode, including when there are no results, and use chevron icons only. Their enabled state follows the current page and next-page availability; the page number remains visible.
- Source code commit on `main`: `6d59b83289e02efeefc12ba5a272ad3e5c6edd0b`.
- Local Dart formatting, Flutter tests/analyzer, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Discovery pagination loading feedback (SOURCE UPDATED; VALIDATION PENDING)

- Discovery Previous/Next navigation now displays a centered loader in the results area while fetching a page; the Search action keeps its search icon and never shows a spinner. Other model detail/download indicators are unaffected.
- Source commit: `28e5e6ac109c3f5304cffc75adc19b77b525ad0a`. Local Flutter validation and desktop visual verification remain pending.

---

## 2026-10-30 — Discovery catalog pagination source update (VALIDATION PENDING)

- Hugging Face Discovery now uses the Hub's next-link cursor and a Flutter cursor stack; Ollama Discovery requests upstream result pages and fills UI pages across upstream page boundaries.
- Backend/Flutter regression test source and the Local AI Setup protocol/desktop docs were updated. Source commit on `main`: `d1c62e62b8eb2a06d3c1172ef43f1cce4b8fe939`.
- Local Python/Flutter validation and live upstream pagination checks have not been run. Native Inference acceptance remains PARTIAL / NOT ACCEPTED.

---

## Latest validation update — 2026-10-30 (FORMAT / TEST / MACOS DEBUG BUILD PASS; ANALYZER INFOS REMAIN)

- Developer reports 78 of 81 files formatted; the follow-up `dart format --output=none --set-exit-if-changed lib test` check reported 0 changed files.
- `flutter analyze`: 63 info-level diagnostics, no errors or warnings. Analysis is not free of infos.
- `flutter test`: 407 tests passed (`00:09 +407: All tests passed!`).
- `flutter build macos --debug`: succeeded; artifact reported at `build/macos/Build/Products/Debug/desktop.app`.
- Evidence is developer-reported, not independently reproduced. Real package lifecycle/recovery and in-app generation remain unverified. Native Inference remains PARTIAL / NOT ACCEPTED.

---

## Latest validation update — 2026-10-30 (DEVELOPER-REPORTED FLUTTER PASS; FULL ACCEPTANCE PENDING)

- Developer reports `flutter analyze` completed without errors or warnings; 14 info-level style diagnostics remain.
- Developer reports full `flutter test` completed with **407 tests passed** (`00:08 +407: All tests passed!`).
- Evidence is developer-reported and applies to the local checkout at test time; not independently reproduced here.
- `dart format --output=none --set-exit-if-changed lib test` and `flutter build macos --debug` were not included in the supplied output. Target macOS runtime/model lifecycle evidence is also still required. Native Inference remains PARTIAL / NOT ACCEPTED.

---

## Latest implementation update — 2026-10-30 (SOURCE UPDATED; VALIDATION PENDING)

- Developer confirmed the structural repair removed all analyzer `error` diagnostics: the subsequent run reported 31 infos/warnings and no errors.
- Follow-up cleanup removed the unused catalog helper, migrated deprecated dropdown initial values and test channel mocks, and corrected interpolation/null/style diagnostics in touched files.
- Commits: `1a06bc308d435eb4a79ef5b7e4765f02e8ce85a2`, `19be81338f5016973b2b6c96c576c4546f37ea5c`, `10091411e8604785267ddb1cc376e7fd88c44358`, `6d9f38979da5c9deb6bf61e971bed240f7b9f163`.
- The 31-diagnostic report predates these cleanup commits. Post-cleanup format/analyzer/tests and macOS build are not verified. Status remains PARTIAL / NOT ACCEPTED.

---

## Latest implementation update — 2026-10-30 (SOURCE UPDATED; ANALYZER RETEST REQUIRED)

- Corrected a confirmed truncation in `NativeInferenceScreen.build()`: restored the required runtime readiness/acquisition arguments and closed the `_pageContent` invocation plus enclosing widget tree before the package task lifecycle methods.
- This restores the intended class/member boundaries for `_startHuggingFaceModelPackage`, `_pollHuggingFaceModelPackage`, `_stopHuggingFaceModelPackage`, and the separate `_CyberpunkModelArtworkPainter` class.
- Source commit: `d36a2087e1425491976b00b27dc3b8a0bb8c8d54`.
- The developer's 70-issue analyzer output is pre-fix evidence. No post-fix Dart formatting, analyzer, tests, or macOS build have been run. Status remains PARTIAL / NOT ACCEPTED pending retest.

---

## Latest implementation update — 2026-10-30 (SOURCE UPDATED; VALIDATION PENDING)

- Repaired malformed Flutter source structure in the Hugging Face package-download integration: package-task service operations and screen lifecycle handlers are now placed inside their owning classes.
- Restored catalog search service access and added guarded task-status polling that preserves the last known task snapshot on transient request failures.
- Source commits: `9abc1d2b8c7312aeadca79d16c1ab052e883dab0`, `965798a208ed69dff8fa678636462b08813e6fde`.
- Flutter format/analyze/tests and macOS Debug build have not been run here. Status remains PARTIAL / NOT ACCEPTED.

---

## Latest implementation update — 2026-10-29 (SOURCE UPDATED; VALIDATION PENDING)

- Local AI Setup is grouped into the three required top-level sections.
- Model cards and client-side pagination (maximum 20 cards/page) now cover managed GGUF inventory, installed Ollama inventory, discovery search results and advisory recommendations. Compatibility is Unknown unless explicit metadata establishes a result.
- Managed storage location editing now calls the backend's validated storage-path API and verifies that the response says files were not moved. Service regression tests were added.
- Local Dart/Flutter tests, analyzer, formatting, backend tests, `git diff --check`, and macOS Debug build have not been run by the assistant. Contract remains PARTIAL / NOT ACCEPTED pending local validation and remaining card download, compatibility, import and lifecycle requirements.

---

## Latest validation update — 2026-10-29

- Real GGUF generation through the backend API is developer-verified: HTTP success, `status=completed`, `model_loaded=true`, response `MYAGENT_NATIVE_OK`.
- A subsequent status request against the same running backend reports `runtime.verified_for_generation=true` and `runtime.ready_for_generation=true`; bundled runtime integrity checks are true and runtime acquisition remains disabled.
- Remaining acceptance gap: generate a prompt through the actual Flutter Debug Desktop UI and capture the result. Phase 25.7 is still OPEN / NOT ACCEPTED pending that end-to-end UI evidence.

---

## 2026-10-29 — GGUF API generation and response parser validated (DESKTOP STATUS/UI PENDING)

- Developer-reported local focused tests passed 7/7. `compileall` and `git diff --check` completed without reported errors.
- Real API request returned HTTP 200, `status=completed`, `model_loaded=true`, `generation_enabled=true`; `response` was exactly `MYAGENT_NATIVE_OK` with CLI banner/prompt/timing removed.
- Backend real-model generation is verified. Status endpoint readiness and Flutter Desktop UI generation are not yet evidenced. Phase 25.7 remains OPEN / NOT ACCEPTED.

---## 2026-10-29 — GGUF API real generation observed; response cleanup added (REVALIDATION PENDING)

- Developer reported the focused GGUF adapter suite passed 5/5, `compileall` and `git diff --check` completed without reported errors, and the real generation API returned HTTP 200 with `status=completed` and non-empty generated text.
- The observed API response contained CLI banner/prompt/timing noise. A stdout parser and regression tests have been committed to return only the generated answer when the known interactive CLI markers are present.
- Parser and added regression tests still require local validation. App/UI generation and native-inference status verification remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-29 — Remove unsupported llama-cli flag after direct runtime smoke test (SOURCE UPDATED; API E2E PENDING)

- Developer's direct invocation of the bundled Debug CLI against the imported GGUF model exited 0 and generated `MYAGENT_NATIVE_OK` with `--simple-io` and stdin from `/dev/null`.
- Bundled build `b11669-620d2225c` rejects `--no-conversation`. Removed this unsupported flag from the adapter and changed its regression assertion; retained `stdin=asyncio.subprocess.DEVNULL`.
- Commits on main: source `17e39fa9510b5598848c07f6b23c14aca5f4f1b0`; test `0d0f9e8df6b66dda1608be9fed8bafe0e9ce3125`.
- Local unit tests and generation through the Debug app's backend remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-29 — Prevent GGUF CLI from blocking on interactive stdin (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- A developer-local generation request timed out after 300 seconds with no HTTP response; process sampling showed llama-cli blocked in interactive input handling rather than emitting a response.
- GGUFInferenceService now launches with --no-conversation and stdin=asyncio.subprocess.DEVNULL; regression assertions cover both. Source commit 737a3da28a31d2ee00cdc29d7aa89b3bbe555662; test commit a01a23d15aa6576b5a0527ea66ba597fe7c31d70.
- Local focused tests and real-model generation remain unverified by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED pending actual generation evidence.

---
## 2026-10-29 — Fix local GGUF import temporary suffix (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Root cause identified from the source and observed `422 INVALID_GGUF_FILE`: the importer wrote its temporary file with suffix `.partial`, while `GGUFMetadataParser.parse()` requires a `.gguf` suffix. The same blob passed the parser when inspected directly under its original blob path.
- Changed the temporary suffix to `.partial.gguf`; final destination naming, bounded streaming, metadata validation, atomic no-overwrite publication, and source-file preservation are unchanged.
- Added a regression assertion to `backend/tests/test_native_inference_storage_api.py` verifying that the parser receives a temporary path whose final suffix is `.gguf`.
- Validation has **not** been run by the assistant because the repository checkout and runtime are not available in this execution environment. Required local command: `cd backend && python -m unittest tests.test_native_inference_storage_api -v`, followed by `python -m compileall -q api agent/inference tests` and `git diff --check`. Do not mark PASS until actual output is reviewed.
- Phase 25.7 remains **OPEN / NOT ACCEPTED**. Import success would not by itself prove real in-app generation.

---

## 2026-10-29 — Batch A: developer diff review (TRIAGE COMPLETED; LOCAL DATA PRESERVED)

- Reviewed the developer-supplied local diffs. Three files under `backend/data/requests/` show persisted request records transitioned to `failed` with reason `Execution interrupted by process restart`; because these are runtime-state files and no test-fixture ownership was established, do not commit or reset them as part of Batch A.
- The 18 untracked files under `backend/data/conversations/` are local conversation records. Their contents were not inspected or uploaded; preserve them as local user/runtime data and keep them out of commits.
- `desktop/analysis_options.yaml` adds exclusions for `build/**` and `macos/**`. Do not retain this change merely to suppress diagnostics; the supplied analyzer output had 19 info-level findings, and no evidence established that these exclusions are needed. It remains local pending the developer's intent.
- `desktop/pubspec.yaml` on remote `main` already declares `flutter_html`, `html`, `markdown`, and `url_launcher`; the local lockfile additions and `url_launcher_macos` generated registrant entry are consistent with resolving/registering declared dependencies. They are generated/local dependency state and should be regenerated/validated with Flutter tooling rather than hand-edited or selectively committed without checking the full local diff.
- No user working-tree files were reset, overwritten, or committed. Batch A's review/triage is complete, but local dependency regeneration and validation remain developer-side tasks. The previously reported 20 focused Flutter tests and 19 analyzer infos remain developer-reported evidence; no backend tests, macOS build, or real-model inference were run. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Batch A: focused validation and working-tree triage (PARTIAL; local diff review pending)

- Developer-reported on checkout `e86cf64c8c5775ba34dae0ad7880537d0c9b0af9`: `flutter test test/native_inference_service_test.dart` completed with `00:01 +20: All tests passed!`. The current `main` source tree is based on that code commit; the newer `629378237ec62e5d661d96f919889ebce5fd4ad8` commit only records validation documentation.
- Developer-reported `flutter analyze` completed with 19 info-level diagnostics and no errors shown in the supplied output. Analysis is not clean; style/deprecation infos remain.
- Developer-reported `git diff --check HEAD~4..HEAD` emitted no output. This is recorded as reported evidence for that range, not as an independently executed check.
- The reported working tree contains local modifications to `backend/data/requests/request-state-persistence-failure-cancel.json`, `backend/data/requests/request-state-persistence-failure-response.json`, `backend/data/requests/request-transition-test.json`, `desktop/analysis_options.yaml`, `desktop/macos/Flutter/GeneratedPluginRegistrant.swift`, and `desktop/pubspec.lock`, plus untracked `backend/data/conversations/`. Their local diffs are not visible through the remote repository view. They were not reset, overwritten, or included in this documentation commit; the untracked data is to be preserved pending review.
- Batch A is **PARTIAL**, not PASS: the local dirty diffs still need review from the developer checkout before deciding whether any changes are test artifacts, generated files, dependency updates, or intentional edits. No backend test suite, macOS build, or real-model generation evidence was supplied. Phase 25.7 remains **OPEN / NOT ACCEPTED**.

## 2026-10-28 — Developer-reported Flutter validation on prior main revision (EVIDENCE RECORDED; LATEST COMMIT RETEST REQUIRED)

- Developer reported `flutter test test/native_inference_service_test.dart` passed with `00:01 +20: All tests passed!` after pulling `51aac67a`.
- Developer-reported `flutter analyze` completed with 19 info-level issues, including interpolation/style suggestions, flow-control braces, string escapes, deprecated mock-handler usage, and string composition preferences. Analyzer is not clean; this output does not itself establish a compile failure.
- The attempted `cd desktop` failed because the shell was already in the `desktop` directory; the subsequent relative Flutter commands ran from that existing directory.
- No visible output was provided for `git diff --check HEAD~4..HEAD`, so its result is not recorded as passed.
- This evidence is for the checkout at `51aac67a`, not the later runtime-warning fix `e86cf64c8c5775ba34dae0ad7880537d0c9b0af9`. Retest the latest `main` before attributing validation to that commit. macOS real-model generation was not demonstrated. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Correct Local AI Setup runtime warning (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Fixed the Setup status warning so it no longer says the bundled runtime is unverified after integrity verification has succeeded. Before a successful non-empty generation, the warning now distinguishes “Runtime integrity verified; generation not yet proven” from “Bundled runtime not yet verified”.
- The prompt gate remains based on the backend's `runtime.supported` integrity-verification signal; the readiness label remains based on `runtime.ready_for_generation`. Runtime acquisition stays controlled by the backend response and fail-closed policy.
- Validation in this environment: repository source/contract inspection only. Flutter tests, analyzer, backend tests, macOS build, and real-model generation were not run. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Fix first-generation UI gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Local AI Setup now derives bundled-runtime integrity and generation readiness from backend status instead of hardcoding both as false. The first prompt is enabled after integrity verification, while successful non-empty generation remains a separate readiness signal; this removes the circular gate that otherwise prevents the first generation attempt.
- After a successful prompt, Desktop refreshes backend status so the readiness label reflects the backend's recorded generation verification. Device engine status now reflects integrity verification rather than requiring a prior generation.
- Source commits: `d7c3589b2e739ee4f30048770d88ea641fc7f353`, `a8a3a71e2d8786d281f00f1993162c3bc177dc99`. Flutter tests/analyzer and target-macOS inference have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Fix first-generation UI gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Local AI Setup now derives bundled-runtime integrity and generation readiness from the backend status contract instead of hardcoding both as false.
- The first prompt is enabled when the bundled runtime has passed integrity verification; successful non-empty generation remains a separate readiness signal, avoiding the circular gate where the first generation could never be attempted.
- Runtime acquisition visibility follows the backend status payload. Source commit: `d7c3589b2e739ee4f30048770d88ea641fc7f353`.
- Flutter tests/analyzer and target-macOS inference have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Download task retention race fix (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Fixed bounded-history pruning so the task that has just transitioned to a terminal state is protected from immediate eviction. This avoids losing the task ID from status history when the retention limit is reached.
- Added a regression test simulating a newly completed task at the retention boundary.
- Local backend tests, compileall, Flutter tests/analyzer and `git diff --check` have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Desktop download progress and cancellation UI (VALIDATION PENDING)

- The Hugging Face download control now uses backend task start/status/cancel endpoints, displays backend-derived byte progress in a circular indicator with a Stop action, and refreshes inventory after verified completion.
- Flutter service regression tests added. Local validation pending; the task manager is in-memory only and no real-model inference is established.
- Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-28 — Cancellable model-download backend task lifecycle (VALIDATION PENDING)

- Added process-local, bounded Hugging Face download tasks with byte-based progress, cancellation and task-state inspection endpoints. Added regression test source.
- Backend task lifecycle and API regression test sources are updated; local validation pending. Flutter still uses the legacy synchronous download action, so progress-ring/Stop UI integration remains the next slice.
- Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-28 — Backend lifecycle جداگانه در macOS Debug (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- در Debug، Flutter دیگر backend را از طریق MethodChannel راه‌اندازی نمی‌کند؛ supervisor فقط منتظر health معتبر از backend اجراشدهٔ دستی می‌ماند.
- backend سالم محلی با `status=ok` و `service=myagent-agent` حتی اگر `app_bundle_path=null` داشته باشد برای چرخهٔ توسعه پذیرفته می‌شود. Release همچنان هویت backend بسته‌بندی‌شده را کنترل می‌کند.
- خطای نبود backend اکنون دستور اجرای دستی Uvicorn را نشان می‌دهد. تست Flutter و build/integration محلی macOS هنوز اجرا نشده‌اند.
- Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---

## 2026-10-28 — رفع مانع کشف Python در macOS Debug (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- locator پیش‌تر backend/.venv/bin/python را فقط در صورت non-symlink بودن می‌پذیرفت. این با ساختار معمول Python virtualenv که bin/python می‌تواند symlink باشد ناسازگار بود و به development_backend_not_found منجر می‌شد.
- اکنون symlink برای interpreter مجاز است، اما مقصد resolve‌شده باید فایل عادی و executable باشد. backend/main.py همچنان باید فایل عادی غیر-symlink باشد؛ هیچ fallback به backend بسته‌بندی‌شده اضافه نشده است.
- Commit: 08bd5a0ed2e66edc0866caef432d547abd98742e.
- فقط سورس GitHub بازبینی/به‌روزرسانی شده است؛ تست Swift، build macOS، readiness و inference هنوز اجرا نشده‌اند. Phase 25.7: OPEN / NOT ACCEPTED.

---

## 2026-10-28 — اصلاح کشف candidate محلی در Debug macOS (SOURCE UPDATED; MAC VALIDATION REQUIRED)

- علت محتمل از مسیرهای build مشخص شد: Xcode به‌طور پیش‌فرض فقط `build/macos-arm64-inference-artifacts/candidate` را بررسی می‌کرد، درحالی‌که خروجی محلی گزارش‌شده در پوشهٔ versioned با الگوی `build/macos-arm64-inference-artifacts-candidate-*/candidate` قرار دارد.
- در buildهای Debug، اگر مسیر پیش‌فرض وجود نداشته باشد، Xcode اکنون فقط وقتی دقیقاً یک candidate دارای `candidate-build-metadata.json` پیدا کند، آن را انتخاب می‌کند. اگر چند candidate باشد، انتخاب خودکار انجام نمی‌شود و باید `MYAGENT_ENGINE_CANDIDATE_ROOT` صریح تنظیم شود.
- Release همچنان auto-discovery ندارد و fail-closed باقی می‌ماند. اعتبارسنجی metadata/hash و مرحلهٔ staging موجود بدون تغییر اجرا می‌شوند؛ readiness یا موفقیت inference فعال/ادعا نشده است.
- Validation: تغییر سورس روی GitHub ثبت شد؛ اجرای Xcode build، staging، امضا و تست مدل روی Mac در این محیط انجام نشده است.
- Status: SOURCE UPDATED; LOCAL MAC VALIDATION REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.
- Commit: `427b763055829545e0bbfa7b66d22f4482559233`.

---

## 2026-10-28 — بهبود تشخیص خطای اتصال Desktop به Backend (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- خطاهای بارگذاری Provider و Conversation اکنون متن exception واقعی را در debug log ثبت می‌کنند، نه فقط نوع exception؛ این کار برای تشخیص خطاهای Socket/HTTP در محیط macOS لازم است.
- خطای HTTP در فهرست Provider Definition اکنون جزئیات امن پاسخ سرور یا status code را گزارش می‌کند.
- تست رگرسیون برای پاسخ HTTP 503 از Provider Definition API اضافه شد.
- این تغییرات ابزار تشخیص خطا را بهبود می‌دهند؛ علت ریشه‌ای خطای اتصال در macOS هنوز با شواهد محلی تأیید نشده است. تست Flutter، اجرای اپ، رفع RUNTIME_NOT_INSTALLED، بسته‌بندی runtime و آزمون واقعی مدل در این محیط اجرا نشده‌اند.
- وضعیت: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED.
- Source commits: `213e6ab94a474ff2a2a574e08725d0a55a80730e`, `6785b02062d1fbb17e9b3c74099a039e16c6116b`, `60015dc7ae1417fa50bb49e849e718ed7d292f48`, `33a63428cc168daa8e9620468ba14b4c083f1a7e`.

---

## 2026-10-28 — اصلاح مسیر staging برای Code Signing macOS (SOURCE UPDATED; LOCAL BUILD REQUIRED)

- خروجی مک نشان داد `whisper.cpp` به‌صورت یک پوشهٔ غیر-bundle داخل `Contents/Frameworks/InferenceEngines/` stage شده و Xcode در Code Signing خطای `bundle format unrecognized` داده است.
- مقصد باینری‌های stageشده به فایل‌های مستقیم `llama-cli`، `llama-gguf` و `whisper-cli` تغییر کرد؛ مسیر verifier، runtime bootstrap و شرط build phase با مقصد جدید هماهنگ شدند. ساختار candidate ورودی تغییر نکرده و readiness همچنان fail-closed است.
- تست رگرسیون مسیر app bundle اضافه/به‌روز شد. تست‌ها، build و codesign واقعی روی مک هنوز اجرا نشده‌اند.
- وضعیت: SOURCE UPDATED; MACOS RETEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — GGUF runtime verification test failures triaged (FIXES COMMITTED; RETEST REQUIRED)

- Developer-reported local result for the focused pytest run: 33 passed, 4 failed. Two failures were stale API test setup (missing `app.state.native_runtime_registry`); two were verifier-test issues around digest-vs-size failure classification and lipo mock matching.
- Corrected verifier behavior to report a real hash mismatch before reporting a separate size mismatch; corrected API tests to configure the registry; made the lipo mock path matching robust and included the verifier reason code in assertion failures.
- Fix commits: `eeba45752f125f347987320490d82d2cef4908cc`, `e4220a1c41337241a0510e9db31e6f50e67a0702`, `bdf3cc00ea67181c725bbbcd95319c1c01da9606`, `bd06caa904a394ae83fbd128543acc0df23e719a`.
- The fixes have NOT been run locally by the assistant or developer yet. Re-run the same focused pytest command and compileall on the Mac. No real model inference, Xcode build, app signing, or readiness acceptance is established by this test correction.
- Status: SOURCE UPDATED; RETEST REQUIRED; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Bundle-to-GGUF prompt path wired; target-Mac validation required

- Added a macOS-only verifier for the staged llama.cpp payload: app-bundle path, pinned source revision metadata, inventory path/size/SHA-256, nested and outer code signatures, symlink/path containment, and arm64 architecture.
- Xcode now stages available candidates before signing the outer app; nested executables are signed first. Debug builds without a candidate remain buildable but Native Inference stays disabled; Release builds fail closed if no candidate payload exists.
- Backend resolves only the executable inside the app bundle when launched by Desktop, verifies it before generation, invokes the no-shell GGUF service only after verification, and records generation verification only after a non-empty response.
- Added focused API and bundle-verifier regression tests. No local Python tests, Xcode build, signature verification, or model-backed generation were run in this environment. Current candidates include llama.cpp and whisper.cpp only; ONNX Runtime/MLC LLM and the all-engine release gate remain open. A production Developer ID Team ID trust pin/notarization is not provisioned by this change.
- Status: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; no real inference success is claimed until target-Mac checks pass.

---

## 2026-10-27 — Backend startup and OpenAPI warning fixes (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Replaced deprecated `@app.on_event("startup")` with FastAPI's lifespan context while preserving recovered Task transcript reconciliation before requests are served.
- Removed the duplicate `POST /api/v1/native-inference/ollama/pull` handler; retained the first handler's explicit storage-boundary response and tested error mapping.
- Added regression coverage for duplicate HTTP method/path pairs and the app lifespan startup reconciliation. Removed one redundant GGUF fail-closed test; the dedicated generation-gate test remains.
- User-reported validation of the previous commit: 29 passed, 3 warnings. This change is not yet locally validated; rerun the focused tests and then the broader Backend suite.
- GGUF generation remains blocked with `BUNDLED_RUNTIME_NOT_VERIFIED`; no engine readiness or inference success is claimed.

---

## 2026-10-27 — GGUF API regression tests aligned with fail-closed bundle gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Replaced stale mocked-success expectations with assertions that GGUF generation returns HTTP 503 / `BUNDLED_RUNTIME_NOT_VERIFIED` until bundle provenance and runtime acceptance are implemented; the inference service must not be invoked.
- Updated the retired-route regression test to inspect `app.openapi()["paths"]`, avoiding assumptions that every FastAPI internal route wrapper has a `.path` attribute.
- User-reported baseline before this change: focused Backend suite had 26 passed / 3 failed under FastAPI 0.141.1, Starlette 1.6.0 and pytest 9.1.1. The changed tests have NOT been run against this commit by the assistant.
- No inference readiness or generation behavior was enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; run the focused Backend tests on the target checkout.

---


## 2026-10-27 — اسکریپت stage برای payload موتورهای macOS اضافه شد (validation باز)

- `stage-cmake-candidates-into-app.sh` می‌تواند candidateهای موجود llama.cpp و whisper.cpp را پس از بررسی hash/size داخل یک `.app` تازه کپی کند و inventory جدیدی با readiness خاموش بسازد.
- این تغییر به‌تنهایی build phase خودکار Xcode، امضا/Notarization یا مسیر generation در Backend را تکمیل نمی‌کند. ONNX Runtime و MLC LLM در candidate موجود نیستند.
- اسکریپت روی مک اجرا نشده است؛ generation غیرفعال و Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---

## 2026-10-27 — llama.cpp و whisper.cpp candidate build موفق؛ preflight مرحلهٔ بعد

- طبق log ارائه‌شده توسط توسعه‌دهنده، buildهای llama.cpp (408/408) و whisper.cpp (143/143) تکمیل شده و سه executable مورد انتظار arm64 تولید شده‌اند.
- اسکریپت read-only جدید `desktop/macos/InferenceEngines/scripts/verify-cmake-candidates.sh` برای تأیید مجدد hash/size، معماری، linkage آشکار Homebrew و startup/help دو CLI اضافه شد.
- توسعه‌دهنده preflight را روی مک اجرا کرد: بررسی hash/size سه artifact، معماری arm64 و linkage آشکار Homebrew موفق بود؛ هر دو CLI با `--help` اجرا شدند. این بررسی smoke test مدل واقعی یا اثبات Metal/CoreML نیست. ONNX Runtime و MLC LLM هنوز build نشده‌اند.
- manifest و readiness تغییر نکرده‌اند؛ همهٔ موتورها `not_packaged` و Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED هستند.

---

## 2026-10-27 — اصلاح پیکربندی ساخت llama.cpp (اعتبارسنجی محلی باز)

- خطای linker در candidate شناسایی شد: LLAMA_BUILD_APP=ON همراه LLAMA_BUILD_SERVER=OFF باعث شد unified app به target تعریف‌نشدهٔ llama-server-impl لینک شود.
- اسکریپت candidate اکنون server tools را فعال، unified app را غیرفعال و OpenSSL را برای جلوگیری از وابستگی candidate به کتابخانه‌های Homebrew غیرفعال می‌کند.
- build directory قبلی حفظ شده است؛ rebuild باید با artifact root جدید انجام شود. build، audit وابستگی‌ها و smoke test هنوز باید روی مک اجرا شوند.
- همهٔ موتورهای bundled همچنان not_packaged و Phase 25.7 همچنان OPEN / NOT ACCEPTED هستند.

---

## 2026-10-27 — کاندیدای toolchain macOS 27 (validation باز)

- lock مستقل `desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json` برای نسخه‌های گزارش‌شدهٔ مک اضافه شد؛ `build-lock.json` پذیرفته‌شده تغییر نکرده است.
- `MYAGENT_ENGINE_BUILD_LOCK` امکان انتخاب صریح candidate برای ارزیابی، کنترل نسخه‌ها و ساخت llama.cpp/whisper.cpp را فراهم می‌کند؛ پیش‌فرض همچنان baseline اصلی است.
- validation محلی و build اجرا نشده‌اند؛ سازگاری Python 3.14/MLC اثبات نشده است. همهٔ موتورها `not_packaged` و Phase 25.7 همچنان OPEN / NOT ACCEPTED هستند.

---

## 2026-10-27 — آماده‌سازی ابزارهای build قفل‌شده (validation باز)

- bootstrap محلی CMake/Ninja/LLVM با SHA-256 ثابت به repository اضافه شد.
- نصب/تأیید Xcode، SDK، Git و Python و اجرای واقعی اسکریپت همچنان باقی است؛ موتورهای native build نشده‌اند و `not_packaged` باقی می‌مانند.

---

## 2026-10-27 — ممیزی سورس ساخت موتورهای macOS ARM64 (validation باز)

- فایل‌های ساخت در commitهای قفل‌شدهٔ چهار موتور بررسی شدند و موانع ONNX CoreML، whisper CoreML و قفل‌گذاری وابستگی‌های MLC ثبت شدند.
- سند تخصصی: `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md`.
- build/test محلی اجرا نشده؛ همهٔ موتورهای native همچنان `not_packaged` و Phase 25.7 OPEN / NOT ACCEPTED باقی می‌ماند.

---

## 2026-10-27 — Versioned ARM64 engine source bootstrap added (local validation open)

- Added a repository-owned source preparation workflow driven by immutable commits in `desktop/macos/InferenceEngines/build-lock.json`.
- Added guarded recursive source/submodule checkout and a strict local toolchain gate; these are build-time developer tools, not runtime app dependencies.
- This stage prepares pinned source only. It does not compile or package engines, and no local Mac validation has been run.
- Canonical instructions: `desktop/macos/InferenceEngines/README.md`; protocol and release acceptance remain in `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md`.
- Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; all engines remain `not_packaged`.

---

## 2026-10-27 — Fixed engine packaging contract recorded (build validation open)

- Source versions, immutable commit SHAs and upstream licenses are recorded for llama.cpp, ONNX Runtime/CoreML, MLC LLM and whisper.cpp.
- Added candidate toolchain/source lock and manifest fields for arm64 build flags, dependency/submodule locking, final .app paths, SHA-256, code-signing, SBOM and smoke-test acceptance.
- MLC model generation requires a separately pinned model compatibility profile and matching compiled library/config/tokenizer/weights; no profile is selected.
- Static source-side JSON/pin/fail-closed checks passed. Local tests, actual builds, signing and Apple Silicon smoke tests remain NOT RUN. All engines remain `not_packaged`; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.
- Canonical details: `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md`; pins: `desktop/macos/InferenceEngines/build-lock.json`; inventory: `desktop/assets/inference_engines/bundled_engines_manifest.json`.

---

## 2026-10-27 — Runtime engine acquisition paths retired (validation blocked)

- Active Backend routes for runtime engine catalog/install/security setup and source-build fallback are removed; Desktop runtime catalog/install/recovery/cancellation/security-state UI and client methods are removed.
- Model weights and their explicit-consent review/download flow, Ollama model lifecycle, managed model inventory, and fail-closed inference readiness remain.
- Legacy internal runtime acquisition modules and historical test/protocol artifacts remain for a later reference-audited cleanup; no engine binaries are proven bundled.
- Source inspection through GitHub confirms the named active routes/methods are absent. Local validation could not run because the environment cannot resolve github.com to clone a checkout. Backend tests, compile checks, Flutter tests/analyzer, macOS packaging/signing and Apple Silicon smoke tests remain NOT RUN.
- Status: source updated; validation blocked; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-27 — Fail-closed runtime readiness update


- Native Inference now separates “executable configured” from “runtime ready”; signature, exact artifact digest and real-generation evidence flags remain false until there is independent proof. Desktop can attempt a prompt but does not label the runtime ready.
- The source-build fallback clones the fixed official llama.cpp repository at an explicitly supplied immutable commit when no configured checkout is provided, verifies the clean exact revision, and leaves the archive untrusted/uninstallable.
- Automatic CMake/Ninja installation is consent-gated and currently macOS + preinstalled Homebrew only; Apple Command Line Tools and Windows setup are not silently installed. Validation is pending; see the protocol and validation log.

## 2026-10-27 — Runtime setup fallback source implementation


- Added Desktop-visible runtime setup diagnostics and official llama.cpp release-asset discovery, while preserving the rule that upstream candidates are never installable without the signed Runtime Manifest v2 flow.
- Added consent-gated macOS Homebrew installation of CMake/Ninja and an immutable-commit source-build fallback. Build output remains an untrusted candidate and cannot activate or claim readiness.
- Source changes are committed; local Backend/Flutter tests and analyzer are pending. Production trust configuration, Windows automatic toolchain setup, and real GGUF generation E2E remain blockers. See `docs/protocols/RUNTIME_SETUP_FALLBACK.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-27 — Runtime release candidate verification gate (VALIDATION PENDING)

Added an offline verifier and focused tests for the staged public trust config, signed manifest, manifest contract, review metadata, and local artifact digests. This is a release-preparation gate only: no production trust inputs were added, no artifacts were published, and runtime acquisition remains fail-closed. Run local focused tests before treating this implementation as validated; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---
## 2026-10-26 — CPU model reporting in runtime profile (VALIDATION PENDING)

Native Inference now displays the OS/runtime-reported CPU model string when available, CPU architecture, RAM, accelerator identity/memory, and app-volume storage. Capability gating remains conservative and local validation is pending.

---

## 2026-10-26 — Runtime list restricted to app-supported packages (VALIDATION PENDING)

Only packages matching the exact host target and passing resource, capability, dependency, metadata, entrypoint and current-adapter checks are shown as compatible. Other signed entries carry explicit rejection reasons. Local validation remains pending; the empty release trust config still blocks real candidate discovery and installation.

---

## 2026-10-26 — Runtime catalog unavailable-state explanation (VALIDATION PENDING)

Native Inference now provides a user-readable explanation when the trusted release catalog cannot be loaded; it does not infer compatible packages from the four official source links. Local validation remains pending and runtime acquisition remains fail-closed.

---

## 2026-10-26 — CPU/GPU capability checks remain conservative (VALIDATION PENDING)

- Required runtime capabilities not explicitly proven by the device profile are rejected instead of guessed available; GPU identity does not itself prove a usable Metal/CUDA/Vulkan backend.
- Target and resource rejection reason codes are rendered in Native Inference. Local Backend/Flutter validation remains pending and release acquisition remains fail-closed.

---

## 2026-10-26 — Host-aware runtime compatibility and exclusion reasons (VALIDATION PENDING)

- Runtime catalog responses separate exact-target/resource-compatible signed packages from rejected manifest entries and include explicit reason codes for OS, CPU architecture, backend, ABI, RAM and storage mismatches.
- Native Inference shows the measured host target, RAM, accelerator facts and storage, and renders reasons for excluded signed-manifest packages.
- Local Backend and Flutter validation is pending. The packaged runtime acquisition config remains empty/fail-closed; no actual release packages can be listed until trusted signed release metadata is provisioned. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Official runtime source discovery catalog (VALIDATION PENDING)

- Native Inference now lists official project/documentation references for llama.cpp, ONNX Runtime, MLC LLM, and whisper.cpp.
- The entries are discovery-only links; whisper.cpp is separated as speech-to-text. No runtime package is approved or installed by this catalog, and the signed runtime-manifest trust boundary remains unchanged.
- Local Flutter analyzer and tests remain pending; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Independent model source and storage lifecycles (VALIDATION PENDING)

- Confirmed the intended three-way separation: llama.cpp runtime packages under the managed runtime root; direct Hugging Face GGUF downloads under the MYAGENT managed model root; Ollama pulls stored and managed by the local Ollama daemon.
- Added an explicit `POST /api/v1/native-inference/ollama/pull` endpoint with consent checks and storage-owner metadata, plus API regression tests. Local test execution is pending.
- Added ADR-064 and `docs/protocols/MODEL_SOURCE_LIFECYCLES.md`.
- Desktop UI integration, real Ollama acquisition, source isolation tests, and inference E2E remain open. Runtime acquisition stays fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime install preflight hardening (VALIDATION PENDING)

- Runtime-install operation startup now validates the parsed release acquisition config, managed runtime directory, and existing trust-domain replay checkpoint before queuing an operation.
- Added a regression test asserting that the bundled empty `{}` config returns 503 / `RUNTIME_INSTALL_CONFIGURATION_INVALID` without persisting an operation.
- Commits: `0b9bd1db7bfb8eb7afebd1d50b3f5911b7430491`, `534e9dc9832132ea57dc3de559279fb2e01dd2b3`, `bd6539943ef67734b1a7dabea14bde570b95260f`.
- Validation is pending; the assistant did not run backend tests. Production release config/artifacts remain unavailable, so acquisition stays fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Latest Flutter validation (DEVELOPER-REPORTED)

- Latest supplied `flutter analyze --no-pub` result: **23 info-level findings** remain; analyzer is not clean. They comprise four embedded-JavaScript escape lints, two string-composition lints in `webview_bridge_service_test.dart`, and 17 string-composition/adjacent-string lints in `webview_bridge_service_semantic_extraction_test.dart`.
- Latest supplied `flutter test` result: **414/414 passed**.
- The terminal also contains `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false`; their relationship to the Flutter test run is not established by the excerpt.
- This evidence was supplied by the developer; the assistant did not execute the commands. Embedded JavaScript escaping remains unchanged.

---

## 2026-10-26 — WebView semantic test interpolation cleanup (VALIDATION PENDING)

- Applied a bounded style-only cleanup to 43 `data: ` string-concatenation expressions in `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`.
- Validation after this change is pending. The last developer-reported results predate it: 95 info-level analyzer findings and 414/414 Flutter tests passed. No claim is made that the current tree has been analyzed or tested.
- Embedded-JavaScript escaping was not changed.

---

## 2026-10-26 — Latest Flutter lint status (VALIDATION PENDING)

- Developer-reported `flutter analyze --no-pub`: **95 info-level findings** remain, down from 96 and the initial 115. The supplied diagnostics are info-level lints; analysis is not clean.
- Developer-reported `flutter test`: all **414 tests passed**. The same excerpt also reports `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false`; that application-level rejection is not explained by the test pass and needs separate investigation if it is unexpected.
- After the supplied checks, simple interpolation cleanups were committed in three test files. These latest edits still require analyzer and test reruns. Four embedded-JavaScript escape diagnostics and many string-composition lints remain.
- Evidence was supplied by the developer; the assistant did not execute local commands.

---

## 2026-10-26 — Flutter lint progress

- Developer-reported `flutter analyze --no-pub`: 96 info-level findings remain, down from 100 and the original 115. `flutter test` passed all 414 tests.
- A subsequent `??=` style cleanup in the WebView bridge service is not yet validated; rerun both commands from `desktop/`.

---

## 2026-10-26 — Follow-up Dart lint cleanup (VALIDATION PENDING)

- Applied three additional style-only interpolation edits in the WebView bridge service and rich response renderer.
- The latest available local evidence predates these edits: 100 analyzer info findings and 414/414 Flutter tests passed. Rerun both commands before marking this follow-up validated.

---

## 2026-10-26 — Dart lint cleanup status (DEVELOPER-REPORTED VALIDATION)

- The first limited batch of behavior-preserving interpolation cleanups was locally validated by the developer.
- `flutter analyze --no-pub`: 100 info-level findings remain, down from 115. Analyzer is not clean; no errors or warnings were shown in the supplied output.
- `flutter test`: all 414 tests passed. These results were supplied by the developer; the assistant did not execute the commands.

---

## 2026-10-26 — Flutter analyzer findings (DEVELOPER-REPORTED)

- `flutter analyze` completed and reported **115 info-level lint/style diagnostics**; the supplied output showed no errors or warnings.
- Flutter tests remain developer-reported PASS (**414/414**). Analyzer status is not clean until informational findings are resolved or intentionally accepted.
- Evidence is developer-supplied; the assistant did not independently execute the command. No lint cleanup was performed in this documentation update.

---

## 2026-10-26 — macOS 15 deployment target and local validation (DEVELOPER-REPORTED PASS)

- Developer-provided `xcodebuild -showBuildSettings` output reports `MACOSX_DEPLOYMENT_TARGET = 15.0`.
- Developer-provided `xcodebuild test` output reports `** TEST SUCCEEDED **` without a temporary deployment-target override.
- Developer-provided Flutter output reports **414/414 tests passed**.
- Evidence is developer-supplied, not assistant-executed. The supplied output does not include `flutter analyze` or inspection of the built app's `LSMinimumSystemVersion`.
- Runtime acquisition remains fail-closed pending reviewed production trust inputs.

---

## 2026-10-26 — macOS runtime config XCTest validation (DEVELOPER-REPORTED PASS)

- Developer-provided Xcode output reports **12/12 RunnerTests passed**, including the new JSON-root and maximum-size boundary cases. The command used `MACOSX_DEPLOYMENT_TARGET=12.0` as a temporary override; the project's permanent 10.15 target remains unchanged.
- Developer-provided Flutter output reports **414/414 tests passed**.
- Evidence is developer-supplied, not assistant-executed. Local generated changes to `desktop/analysis_options.yaml` and `desktop/macos/Flutter/GeneratedPluginRegistrant.swift` remain uncommitted and outside this documentation commit.
- Runtime acquisition remains fail-closed pending reviewed production trust inputs.

---

## 2026-10-26 — Startup reconciliation for all terminal Task states (DEVELOPER-REPORTED PASS)

- **Developer-supplied local output:** `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed **12/12 tests** in 0.744s; unittest reported `OK`.
- The passing suite includes `test_startup_reconciles_completed_task_without_client_polling` and the real Backend subprocess startup/recovery regression.
- `python -m compileall -q api/task.py main.py tests/test_conversation_terminal_persistence.py tests.test_api_task_recovery` and `git diff --check` returned to the shell without reported errors.
- **Evidence boundary:** this is developer-reported local validation; the assistant did not execute the commands. It validates this focused regression batch only, not full Project/Task lifecycle acceptance.
- **Status:** terminal transcript startup reconciliation regression PASS. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---

## 2026-10-26 — Startup transcript reconciliation validation result

Developer-supplied local output confirms the restart/transcript and Task recovery suites passed 11/11 tests in 0.744s. Targeted compileall and diff check returned without reported errors. The assistant did not independently execute the commands. This is focused backend regression validation only; , Project/Task lifecycle acceptance remains OPEN, and Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E. See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

---## 2026-10-26 — Project-plan projection repair and six-module regression suite locally validated

Developer-provided macOS output confirms the focused admission suite passed 7/7 tests and the six-module Project/Task regression suite passed 34/34 tests in 0.832s. Targeted `compileall` and `git diff --check` returned without reported errors. The tests cover atomic repair of a corrupt canonical `project-plan.json` projection and symlink rejection without touching the target. Evidence was supplied by the developer; the assistant did not independently execute the commands. This is focused backend validation only: Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E. See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

---
## 2026-10-26 — Task transcript cross-endpoint idempotency regression (VALIDATION PENDING)

The durable Task recovery test now exercises two terminal status reads followed by a cancellation retry against the same recovered request, using the real temporary ConversationStore. It asserts terminal cancellation is rejected and only one assistant turn is persisted. Test commit: ae2f8ad47c922c50e2dd0cd5abfd41c2c7af9890. Local validation is pending; and lifecycle acceptance remains OPEN.

---

## 2026-10-26 — Terminal Task cancellation transcript reconciliation (DEVELOPER-REPORTED PASS)

The already-terminal branch of `POST /api/v1/task/{request_id}/cancel` now invokes the existing idempotent conversation-turn persistence helper before returning. This preserves the rule that terminal Tasks are not cancelled twice while covering clients that retry cancellation after process recovery instead of reading status. A regression assertion was added. Developer-reported local validation passed 11/11 focused tests; `compileall` and `git diff --check` returned without errors. Evidence was not independently executed by the assistant. and full Project/Task lifecycle acceptance remains OPEN. See `docs/protocols/REQUEST_LIFECYCLE.md`, `docs/history/VALIDATION_LOG.md`, and the implementation checklist.

---

## 2026-10-26 — Full backend subprocess restart regression locally validated

Developer-provided local output confirms the focused command `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed **11/11 tests** in 0.737s, including `test_backend_restart_recovers_task_and_transcript_in_subprocess`, which imports the real FastAPI app in a fresh OS process and verifies Task and transcript recovery. The documented `compileall` command and `git diff --check` also returned without errors. This is developer-reported evidence, not assistant-executed validation. Focused validation: PASS; and Task/conversation lifecycle acceptance remains OPEN. Test commit: `68626c8e0f1be987433d5881afcb69e40feb5e0c`. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-26 — Subprocess restart recovery regression locally validated

Developer-provided local output confirms the focused unittest modules passed **10/10 tests**, including a regression that persists request state in one Python process, recovers it in a second, and verifies idempotency in a third. The specified `compileall` and `git diff --check` commands completed without reported errors. This is developer-reported evidence, not independently executed by the assistant. The test does not launch the full FastAPI backend or prove transcript persistence across an actual backend restart. Focused request recovery status: PASS; and Task/conversation lifecycle acceptance remains OPEN. Test commit: `fa032899979af01f8f2f53ebe82973b57a8e9d65`. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-26 — Local validation passed for Task restart/transcript regression

Developer-provided local output confirms `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed 9/9 tests; `compileall` and `git diff --check` completed without reported errors. This is developer-reported evidence. The test reconstructs managers over durable temporary stores and does not exercise an actual OS subprocess kill/relaunch. Focused regression status: PASS; and Task/conversation lifecycle acceptance remains OPEN. Test commit: `2c2d7dc9f7c86241bc301215e40a60ff819964b8`.

---

## 2026-10-26 — Task restart recovery and transcript persistence regression (VALIDATION PENDING)

Source review confirmed that startup reconstructs persisted request states and marks interrupted queued/running requests failed. Conversation transcripts are stored separately, and terminal assistant turns are currently persisted when the Task status or cancellation route is accessed. Added a regression that reconstructs managers over durable temporary stores, verifies queued-task recovery, and checks that repeated status reads create only one assistant transcript turn. Commit: `2c2d7dc9f7c86241bc301215e40a60ff819964b8`. Local validation remains pending; this is not a real subprocess restart test. and Task/conversation lifecycle acceptance remains OPEN.

---

## 2026-10-26 — Focused Project/Task validation evidence

Developer-provided local output confirms the admission suite passed 5/5 and the focused Project/Task suite passed 29/29, including the existing-plan projection reconciliation regression. `compileall` and `git diff --check` returned without reported errors. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence limits. This is focused regression evidence only; process-restart recovery and clean-machine end-to-end lifecycle acceptance remain open. .

---
## 2026-10-26 — Existing-plan projection retry/reconciliation coverage

A regression now covers failure when an existing durable project plan is retried while its Workspace projection is incomplete. It verifies that prior admitted state is preserved, the existing reconciliation method restores the plan files from Control Plane state, and a later retry remains idempotent. Test commit: `3bc5b498a30f2bf1184de1fa56dc14f625307be4`. The new test still needs local execution; Project/Task lifecycle acceptance remains OPEN and . See the validation log and implementation checklist.

---

## 2026-10-26 — Project admission failure-path coverage

A regression test now injects failure in workspace plan-file projection after Control Plane persistence and verifies compensation of newly admitted project/workspace state. Test commit: `d779670abb9dab64f6317ac504f3ce20b3835ed0`. The test has not yet been run locally; Project/Task lifecycle acceptance remains OPEN and . See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

---

## 2026-10-26 — Project/Task admission source audit (VALIDATION PENDING)

Source inspection confirms validated project plans enter the dedicated `ProjectCreationAdmissionBoundary`, materialize durable control-plane/workspace plan state, and stop at `planning_review_required`; the Provider API does not enqueue these plans to the ordinary worker. Task status/cancel routes also perform terminal conversation persistence. This is source-level evidence only: local tests, persistence failure/retry behavior, process-restart recovery and full Project/Task integration remain unvalidated. . See `docs/history/PROJECT_TASK_REGRESSION_LOG.md`, and `docs/history/VALIDATION_LOG.md`.

---

## Expired manifest signing test fixture correction — 2026-10-25 (RETEST REQUIRED)

The expiry test had `issued_at == now` and `expires_at < now`, which violates the validity-window invariant. The fixture now places issuance two seconds and expiry one second before the fixed test clock, exercising the actual expired-manifest path. Test-only change; production verification logic is unchanged. Commit: `06ad93c98dd1f23548b74f3a07e6aefb3dff186c`. Developer-reported focused result before this second fixture correction was 12/13, while the companion suite passed 48/48. Post-fix validation remains required.

---

## Runtime signing test fixture correction — 2026-10-25 (RETEST REQUIRED)

The signing CLI tests used a 16-character source revision that violates the manifest contract's immutable revision shape. The fixture now uses a 40-character lowercase hexadecimal value (commit `4d65c9212764ce83eb31285bc666daa931e0e764`). Developer-reported companion signature/contract/fetcher tests passed 48/48; the first combined tool suite had 11 passes and 2 failures before the fixture correction. Post-fix focused rerun remains required. This is test data only and does not establish source provenance or enable runtime acquisition.

---

## Runtime packaging audit tooling — 2026-10-25 (VALIDATION PENDING)

A release-side audit CLI now requires an exact llama.cpp Git revision, an official upstream origin, a clean checkout, and a locally inspected archive. Its JSON report measures source checkout and archive metadata but explicitly does not claim source-to-artifact linkage or provenance. Focused tests are added but not locally executed by the assistant. Runtime acquisition remains disabled until real reviewed artifacts and release-owned trust configuration are available. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-25 — Runtime manifest signing tool (VALIDATION PENDING)

Added a release-operator CLI that validates a v2 runtime manifest against the existing schema and HTTPS artifact-host allowlist, signs the exact payload bytes with an operator-provided Ed25519 PEM key, self-verifies signature/freshness, and writes the transport envelope atomically. It does not generate keys or configure production trust. Added focused tests; they have not been run by the assistant. Production acquisition remains disabled until the reviewed public key, endpoint, allowlisted hosts, and actual llama.cpp artifacts are provisioned. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`.

---

## 2026-10-25 — Debug/package runtime trust-config parity (VALIDATION PENDING)

The macOS debug backend launch now reads the bounded app-bundled runtime acquisition config in the same way as packaged builds, without inheriting trust settings from the shell. This makes the reviewed configuration path consistent for development and packaged integration testing. The bundled config is still empty; no runtime acquisition is enabled and no install-to-inference E2E is claimed. Local macOS validation remains pending. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`.

---

## 2026-10-25 — Automatic device discovery and storage-aware model fit (VALIDATION PENDING)

Native Inference now automatically requests device-aware Hugging Face GGUF recommendations and probes the local Ollama daemon after the host status scan. The setup UI reports app-volume free space, recommends an available local engine based on the GGUF runtime/Ollama probes, lists installed Ollama models, and refreshes that inventory after a model pull. Backend model recommendations account for estimated RAM and storage requirements when free storage is measurable. Regression coverage was added; local tests/analyzer have not yet been run by the assistant.

This integration does not remove the release trust blocker: `desktop/macos/Runner/runtime-acquisition-config.json` remains empty and runtime acquisition stays fail-closed. Ollama pulls still require an already-running Ollama daemon. A clean-machine dependency install → model download → real inference run remains unproven. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-25 — Ollama model pull action (VALIDATION PENDING; RUNTIME INSTALL OPEN)

Native Inference now has a consent-gated UI/API path to request model downloads from an already-running local Ollama service. The focused backend test module is committed but has not been executed locally. This is not an app-managed Ollama installation and does not resolve the `llama.cpp` runtime acquisition blocker; packaged acquisition configuration remains empty and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Desktop runtime operation recovery (VALIDATION PENDING)

A latest-operation read endpoint now lets Desktop recover the most recent persisted runtime-install status after app relaunch. The screen restores active progress or renders terminal status; it does not resume installation after a crash. Focused backend/Flutter tests have been added but have not been executed by the assistant. Acquisition configuration remains empty and fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## Cross-worker runtime cancellation — 2026-10-25 (VALIDATION PENDING)

The runtime operation manager now polls the shared SQLite cancellation intent at cooperative checkpoints, so a cancel request handled by a different backend worker can be observed by the active installer. A two-manager regression test was added; local execution remains required. This is cancellation signaling, not full crash recovery. The acquisition configuration remains intentionally empty and fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## Runtime operation status persistence and managed storage — 2026-10-25 (VALIDATION PENDING)

Runtime-install operation status, progress, terminal result/error, timestamps, and cancellation intent are now persisted in SQLite under the configured private app-state root. On backend startup, stale active records are marked failed rather than resumed from incomplete installer state. Missing or unsafe durable storage fails closed. Focused recovery tests are committed but backend validation has not been run locally. The managed-storage safety tests remain validation-pending as previously recorded. Runtime acquisition stays fail-closed; multi-worker cancellation, full crash recovery, trusted release configuration, clean-machine E2E, and Phase 25.7 acceptance remain open. See ADR-063 and docs/history/VALIDATION_LOG.md.

## Backend full-suite regression repair — 2026-10-25

Four test-harness/fixture issues were corrected: `unittest.main()` now runs only when `test_native_inference_api.py` is executed directly, the accelerator-unknown test mocks the optional hardware probe for cross-platform determinism, the GPU probe test expects the bounded 1.5-second timeout, and the digest mismatch fixture uses wrong bytes with the correct expected length. Source/test commits: `329df2f76bb1bebe4323f20dae787b9295de9eae`, `43b1ab2427ee910f677d5af92366cae6ca3f2867`, `2b6edb0a870d643e4c58ed6f60cd9ce50ef19374`, `278e1dba315f2c15c6e4cb1b8061ed8bbc01fee9`. Local validation is pending; do not claim the full suite passes until the developer reruns it. Runtime acquisition stays disabled and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-25 — Focused runtime manifest/catalog tests pass (USER-REPORTED PASS)

The developer reran the four focused backend test modules and reported 52/52 tests passing. This does not prove real runtime acquisition, installation, activation, model generation, or Phase 25.7 end-to-end acceptance. Runtime acquisition remains disabled until approved trust configuration is provided; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Schema-v2 runtime catalog response fix (RETEST REQUIRED)

The schema-v2 catalog endpoint used `candidates_v2` without initializing it, causing a `NameError` that was converted into HTTP 503. Initialized the result list before projecting verified packages. Developer retest is required; no PASS is claimed. Candidate installation remains gated and packaged trust configuration remains empty. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime catalog regression fixture correction (RETEST REQUIRED)

Corrected two stale schema fixtures in `backend/tests/test_runtime_catalog_check_api.py`: legacy identity now uses the production `RuntimePackage` type, and the schema-v2 fixture supplies the review metadata used by the catalog projection and asserts current non-installable reason codes. Focused local backend retest is pending; no PASS is claimed. Packaged trust configuration remains empty and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Explicit runtime security-state setup added (VALIDATION PENDING)

The Desktop now offers a user-confirmed action to provision the private sequence-zero runtime anti-replay checkpoint after valid trusted acquisition config is supplied. Existing checkpoints are never overwritten, and corrupt/partial state fails closed. Runtime catalog review and install remain explicit actions. The bundled config stays empty. Tests are committed but not run; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Development runtime acquisition API/UI slice (VALIDATION PENDING)

Added explicit consent-bound runtime installation API and Desktop UI for trusted schema-v2 candidates. Catalog installability now requires a resolvable dependency closure, signed license/source/immutable revision/provenance metadata, and available RAM/disk; install revalidates the manifest after consent, verifies package sizes/digests, safely stages and health-checks packages, atomically activates, and refreshes the inference registry. Aggregate download is capped at 512 MiB while the installer buffers closure bytes. Tests are committed but not run here. Packaged config remains empty; progress/cancellation and real runtime-to-model generation E2E remain open. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — v2 activation pointer connected to inference registry (VALIDATION PENDING)

The v2 installer now writes package entrypoint metadata into its atomic activation pointer. RuntimeRegistry reads and validates that pointer, and runtime bootstrap resolves the app-managed `runtimes/` directory from `MYAGENT_APP_STATE_ROOT` without startup side effects. Legacy `active-runtime.txt` remains supported. Focused regression tests were added; they have not been run locally. Runtime installer API/UI wiring, trusted development configuration, and real download-to-generation E2E remain open. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — v2 runtime install lifecycle primitive (VALIDATION PENDING; DISABLED)

Added an injectable installer coordinator for trusted v2 manifests: required dependency closure, candidate-bound consent, fresh trust/replay verification after consent, full-closure artifact size/digest verification, safe ZIP/TAR.GZ extraction, per-entrypoint health checks, staged immutable versions, and one atomic active pointer update. Five focused tests were added but not run. Production trust/network/API wiring, resource reservation, platform health checks and packaged E2E remain open; acquisition config stays `{}` and runtime acquisition remains disabled. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime Manifest v2 dependency-closure planning (VALIDATION PENDING)

A pure resolver and six unit tests now cover deterministic dependency-first planning for schema-v2 runtime packages, including exact dependency versions, target identity, missing dependencies, ambiguity, and cycles. The resolver is not yet integrated into download/stage/install/activation; it does not change runtime acquisition flags. Tests were not run by the assistant. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Local provider main-chat integration (VALIDATION PENDING)

Fixed a code-level disconnect in Provider Panel: local providers were gated on WebView readiness and did not render the main prompt composer. Local GGUF and Ollama providers now route prompts through the native inference service; a widget regression test covers the local GGUF composer. Flutter validation has not been run by the assistant. This enables the UI path only when a compatible local runtime/model is already available; it does not solve secure in-app Runtime installation. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Backend API/runtime validation evidence (USER-REPORTED PASS; REAL E2E SKIPPED)

The developer reports 12/12 Native Inference API tests, 7/7 runtime install request tests, and 21/21 runtime updater tests passed; `compileall` and `git diff --check` reported no errors. The opt-in real-model E2E test was skipped because `MYAGENT_RUN_REAL_MODEL_E2E=1` was not set, so no real download or generation is proven. Evidence is user-provided terminal output, not assistant-executed validation. Runtime acquisition remains disabled; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Real model download-to-generation E2E gate added (VALIDATION PENDING)

An opt-in backend E2E test now covers the real pinned Hugging Face GGUF download, SHA-256 verification, and local generation through an already-configured llama.cpp executable. It is disabled by default and never installs a runtime. See `backend/tests/test_native_inference_real_model_e2e.py`, `docs/protocols/LOCAL_GGUF_INFERENCE.md`, and `docs/history/VALIDATION_LOG.md`. The test has not been run by the assistant; real download/generation is still unverified. Runtime acquisition remains disabled because release-owned trust configuration and the complete install/activation/rollback lifecycle are not accepted. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime Manifest v2 catalog regression added

An API regression test now asserts that v2 catalog responses retain dependency and rollback-reserve metadata but remain explicitly non-installable and review-only. The trusted loader is mocked in this test; real signature verification and installation remain separate gates. Test commit: `2c67072f74a4c2f9e38044bd624762bebac532a7`. Local validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime integrity tests reported passing

Developer-reported local validation passed: 15 focused runtime-update tests and 73 combined Runtime/Manifest tests; compileall and `git diff --check` showed no errors. Evidence is user-provided, not assistant-executed. Runtime acquisition integration and real-model end-to-end validation remain open; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime version tree integrity hardening

Existing runtime reuse now compares directory entries as well as regular-file SHA-256 digests, so unexpected empty directories cause a fail-closed mismatch. A focused regression test was added. Source commit: `4144225307f9e4d08d30924ecd53e7f771081eec`; test commit: `bc4ac55c77628166943f507781603dda3ddf4441`. Local validation is pending; runtime acquisition remains unwired and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — In-app model download storage prerequisite guard (VALIDATION PENDING)

The Native Inference screen now disables model artifact downloads until the managed model directory is reported ready, and directs the user to the explicit private-storage setup action. This improves the existing model-download flow only; it does not install the llama.cpp runtime. Source commit: `d29f0f3e12a8f23610eac093da3f5357a48d0460`. Local Flutter validation is pending. Runtime acquisition/install/activation and real-model inference remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local AI provider empty-state guidance (VALIDATION PENDING)

The main chat composer now shows recovery guidance when provider loading completes with no enabled providers. A widget regression was added; local focused/full Flutter tests, analyzer and diff check remain pending. Implementation/test commits: `f69e013b8453b9ba0d1c7db3443a5ab5f0784d0d`, `8457d8201bec19b715986413319c75f56b90d924`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local AI provider label consistency (USER-REPORTED TEST PASS; ANALYZER HAS DIAGNOSTICS)

Four user-facing labels in the Desktop Local AI provider flow were standardized to `Add Local AI Providers`. Implementation commits on `main`: `ce7ae5eaf226c8ad355863a77d5efce908b432c8` and `02a1708ff3f85b25b508d5fcfe50116fd2296178`. The developer reports the focused provider-selector test passed and full `flutter test` passed all 395 tests. `flutter analyze` reports 116 issues, mostly informational lint diagnostics, including one warning (`unused_shown_name` at `test/screens/agent_shell_navigation_test.dart:8:41`); analyzer is not clean. These are user-reported local results, not commands executed by the assistant. See `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

---

## Latest Backend validation — full suite passes (USER-REPORTED, 2026-10-24)

The developer reports from `backend/`: `python -m unittest discover -s tests -v` ran 1,913 tests in 8.381s and returned `OK (skipped=5)` (1,908 executed passes, 5 skips, zero failures/errors). `python -m compileall -q api agent/inference tests` and `git diff --check` also completed without errors shown. This is user-reported local evidence. The opt-in real-runtime smoke test was skipped in the prior focused adapter run; real llama.cpp/GGUF generation remains unverified. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## Latest Backend regression — llama.cpp output-overflow termination (FOCUSED TESTS PASS; FULL SUITE PENDING, 2026-10-24)

The developer reports `python -m unittest tests.test_llama_cpp_adapter -v` completed successfully: 7 tests ran, 1 skipped (opt-in real-runtime smoke test requiring explicit local executable, GGUF and RAM variables). This is focused fake-runtime test evidence only; full Backend suite and real-model generation remain unverified. Source commit: `7bc98d1e09872740f7c894ff9591d8197557ba2a`; test commit: `2574644281c1ff6bc6500a7cc7c018340e2aa5d8`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## Latest Backend regression — llama.cpp output-overflow termination (RETEST PENDING, 2026-10-24)

The developer reported that the capture-limit test still timed out while normal stdout now passes. The adapter now polls the overflow signal during process supervision and terminates the child when the bounded capture limit is exceeded; the regression fixture keeps the child alive after emitting excess output. Source commit: `7bc98d1e09872740f7c894ff9591d8197557ba2a`; test commit: `2574644281c1ff6bc6500a7cc7c018340e2aa5d8`. Local focused/full validation is pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## Latest Backend regression — llama.cpp pipe-reader SIGPIPE (RETEST PENDING, 2026-10-24)

The developer reported two adapter test failures with exit status -13. Inspection found the previous pipe-reader line was swallowed by a malformed newline embedded in a comment, causing the reader thread to close the child pipe without draining it. Replaced the read operation with `stream.read1()`. Commit: `c6d0f111af2e2f847deb48f8b439cfcc136c2380`. Focused and full local validation are still pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## Latest Backend regression — llama.cpp bounded output capture (RETEST PENDING, 2026-10-24)

The user-reported full suite had one failure in `test_rejects_output_larger_than_capture_limit`: a timeout occurred before the expected capture-limit error. The adapter now drains pipe bytes with `os.read()`, and the test fixture no longer depends on `/usr/bin/head`. Commits: `49de9476cd29b0f17b4806f7086a05c4e0c160dd`, `4728b4eb29e9dc4ee8cc84a2b9b8daeaf4168236`. Local focused/full Backend validation remains pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## Latest backend validation follow-up — 2026-10-24

The user-reported full Backend suite exposed five failures in `tests.test_native_inference_download_api` caused by stale test storage setup after migration to app-managed storage. Test fixtures now target `MYAGENT_APP_STATE_ROOT`, provision the temporary `models/` directory, and cover distinct missing-configuration vs. unready-store errors. Fix is committed; local validation is pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Provider selector widget test animation fix (VALIDATION PENDING)

The user-reported focused Flutter run now compiles and reaches the new composer selector test, but fails because `pumpAndSettle()` times out. Source inspection confirms `MyAgentOrb` owns an `AnimationController.repeat()`, so the home widget tree intentionally never settles. Updated the widget test to advance the finite dropdown transition with explicit pumps rather than waiting for all animations to stop. This is a test-harness correction; no production behavior changed. Local rerun is pending; do not treat the selector test or full suite as passing. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local AI provider compile fix (RETEST PENDING)

Fixed the Local provider selection compile error in `desktop/lib/screens/provider_panel.dart`. `selectProvider()` now assigns the local provider details widget to `currentView` with `setState` and exits normally. Commit: `caa2f4e4c3208f723a2f132ea72253039865855f`. User's pre-fix Flutter tests and analyzer identified this compile error; post-fix validation remains pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — Managed storage Desktop service tests and launcher audit (VALIDATION PENDING)

Added service-level Flutter regressions for managed storage status/setup and failure-code propagation. The macOS launcher passes `MYAGENT_APP_STATE_ROOT`; a Windows launcher/root handoff is still unverified and must not be replaced with a guessed path. Tests are committed but not run by the assistant. Runtime installer, activation/rollback, trusted acquisition configuration, real model generation and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — App-managed storage slice committed (VALIDATION PENDING)

The Native Inference screen now has an explicit setup action for private per-user `runtimes/` and `models/` directories; the backend exposes read-only status and explicit storage setup, and verified HF downloads use the managed model directory. Focused tests are committed but have not been run here. This is **storage provisioning only**, not Runtime installation: the trusted catalog remains review-only, release acquisition config remains `{}`, and runtime download/extraction/health-check/atomic activation/rollback are still OPEN. See [App-Managed Dependency Setup Contract](docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md) and [Validation Log](docs/history/VALIDATION_LOG.md). Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local GGUF prompt path added (VALIDATION PENDING)

Added an explicit Desktop GGUF file picker and prompt UI, backend `POST /api/v1/native-inference/gguf/generate`, and a no-shell `llama.cpp` CLI adapter using the already-configured executable. A successfully verified Hugging Face download is now selected automatically in the same GGUF runner. The model store must already exist and be configured through `MYAGENT_MODEL_STORE_ROOT`; `MYAGENT_LLAMA_CPP_EXECUTABLE` (or a validated managed runtime) must identify an installed compatible CLI. This implementation starts a CLI process per prompt and does not keep the model resident.

New/updated tests are committed but have **not** been run locally. Real-model loading/generation is not yet proven. This development path does not enable runtime acquisition/install/activation or close Provider Router, packaged E2E, production trust/replay-state, or Phase 25.7 gates. Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**. Contract: `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

---

## 2026-10-24 — Phase 25.7 readiness audit (NOT READY / NOT ACCEPTED)

The developer reports both focused Desktop race tests and the complete `flutter test` suite pass. The exact evidence and attribution are recorded in `docs/history/VALIDATION_LOG.md`. Readiness review: `docs/roadmap/PHASE_25_7_READINESS_AUDIT.md`.

**Blocking gates:** `desktop/macos/Runner/runtime-acquisition-config.json` remains exactly `{}`; release-owned trust configuration and approved replay-state provisioning are not available; ADR-062 schema-v2 parser is not integrated into verifier/loader/catalog and its tests remain unvalidated; packaged runtime acquisition, installation/rollback, real model load/generation, and Provider Router integration are not accepted. Keep acquisition, installation, activation, model loading and generation disabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

**Next:** complete the reviewed release trust + replay-state contract, then integrate schema v2 across verifier, loader, catalog and compatibility tests; run focused and full backend validation locally before any runtime lifecycle is enabled.

---

## 2026-10-24 — Runtime regression test fixtures locally validated

The developer reports the complete backend suite passed (**1873 tests; 5 skipped**) after the runtime regression test fixture fixes in commit `b815eb3db86af5851f76339c1665cdae44c1d7ec`. `compileall` and `git diff --check` showed no errors. The tests were run on a local working tree with other unrelated/generated changes present; this is not a pristine-checkout validation. See `docs/history/VALIDATION_LOG.md`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; runtime acquisition and activation remain disabled.

---

## 2026-10-24 — Additive Runtime Manifest Contract v2 parser (validation pending)

An isolated schema-v2 parser and focused tests now describe dependency closure, archive bounds, typed relative entrypoint, resource requirements, strict SemVer and compatibility checks. This is a proposed contract slice only: the signed verifier/loader/catalog still use schema v1, tests have not been run locally, and catalog candidates remain non-installable. Trust configuration remains {} and acquisition stays fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime catalog installability gate (validation pending)

The signed-catalog review response now marks candidates non-installable while schema v1 lacks dependency-closure, archive-format, executable-entrypoint, and resource-requirement fields. Catalog review remains read-only and installation disabled. Focused API regression tests were updated but not run locally. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime lifecycle Batch A (validation pending)

Added a read-only disk/RAM preflight helper and focused unit tests, plus `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md`. The helper requires an existing absolute non-symlink managed root and explicit byte/RAM requirements; it does not create directories or access the network. It is not connected to UI/API. Local test execution remains pending. Runtime acquisition, install, activation, model loading and generation remain disabled.

---

## 2026-10-24 — macOS channel fix and partial local validation

The developer reports that `flutter run -d macos` now builds `desktop.app` and starts a Dart VM Service after channel registration was moved to the `FlutterViewController` engine messenger. The command also printed `Failed to foreground app; open returned 1`, so visible-window smoke validation remains unconfirmed. The focused backend API suite passed locally: **7 passed in 0.19s**. macOS RunnerTests and packaged-resource inspection remain pending. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — Runtime acquisition handoff follow-up (VALIDATION PENDING)

The macOS bundle reader now bounds the actual read to 64 KiB + 1 byte, and backend API regression tests cover missing and invalid acquisition configuration. Test sources are committed but unexecuted. The bundled configuration remains an intentionally rejected empty object; no production trust values are fabricated. macOS test/build, backend tests, packaged app inspection, and release trust/replay-state review remain open. Runtime acquisition and generation remain disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — macOS Runtime acquisition-config handoff (VALIDATION PENDING)

The macOS launcher now reads a bounded strict-UTF-8 configuration resource from the app bundle and passes it explicitly to the backend only when basic file/JSON checks pass. Xcode includes the resource and reader; the checked-in empty-object placeholder is rejected, so no production trust values are supplied. Seven XCTest cases are added but unrun. macOS tests/build, packaged bundle verification, backend configuration tests, release trust artifact review and replay-state provisioning review remain open. Runtime acquisition and model generation remain disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See ADR-060 and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

## 2026-10-24 — Runtime acquisition configuration delivery (DESIGN ONLY)

ADR-060 now defines the intended release-owned configuration handoff for runtime catalog checks. Implementation is not present: the macOS launcher still omits `MYAGENT_RUNTIME_ACQUISITION_CONFIG`, and no reviewed bundle resource or packaging inclusion rule has been established. Catalog checks must fail closed. No production trust values may be fabricated; acquisition, installation, activation, model loading and generation remain disabled. No local tests or packaged-app validation were run in this documentation step. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-060) and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---
## 2026-10-23 — Bounded metadata streaming validated (USER-REPORTED)

The developer reports 24/24 focused tests passing and `compileall` completing without errors after pulling `ff49a98ef5ec4f7113f27d68c61d2455a27dd4b7`. The suite includes a declared oversized metadata-response regression. This is focused mocked-service/API validation only; no model download, loading/generation, Desktop integration, or Provider E2E is established. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Hugging Face metadata stream-size hardening (VALIDATION PENDING)

The metadata review service now streams responses with a 2 MiB cap and has an oversized-content regression. This change and its updated tests are not yet locally validated; prior 23-test evidence applies to the earlier revision. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Focused Native Inference metadata/API tests validated

Developer-reported local validation on `290b6abf11f036851cea960ca1bdea8c1abee817`: 23/23 focused unittest tests passed and `python -m compileall -q agent/inference api tests` completed without reported errors. This covers source-contract validation, local Ollama discovery, mocked Hugging Face metadata review, and API route behavior only. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Hugging Face review tests validated; API tests added (VALIDATION PENDING)

The developer reports 18/18 passing focused model-source/Ollama/Hugging Face service tests and successful `compileall` on `fa37bed49dd63c5b0e12bcf7994b45ab73d30ea8`. Added three API-level regressions for the Hugging Face review route in `backend/tests/test_native_inference_api.py`; these are not yet locally validated. No download or generation is enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Hugging Face metadata review slice (SOURCE ADDED; VALIDATION PENDING)

Added a read-only endpoint to review one explicit filename at an immutable Hugging Face revision. It confirms the pinned SHA, reports only available license/LFS digest metadata, and never downloads or loads model artifacts. Focused tests and compile validation are pending on the developer's local checkout. Consent-bound acquisition, downloaded-byte verification, lifecycle and Provider integration remain open. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md`.

---

## 2026-10-23 — Ollama discovery local validation reported; IPv6 follow-up pending

The developer reports 13/13 passing tests for `tests.test_model_source_contract` and `tests.test_ollama_discovery`, plus successful `python -m compileall -q agent/inference api tests`, on commit `867352381d76939fc6d6358f2fbe19de8322cb7a`. A subsequent source review fixed IPv6 loopback URL formatting and added a regression assertion; validation must be rerun against the updated main revision. Discovery remains read-only. Hugging Face acquisition, candidate-bound consent, artifact integrity verification, model lifecycle and Provider integration remain open. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Ollama read-only discovery slice (SOURCE ADDED; VALIDATION PENDING)

Added a loopback-only Ollama model-list endpoint at `GET /api/v1/native-inference/ollama/models`. It labels discovered models as user-supplied and performs no pull, generation, install, or Provider routing. Focused mocked tests and compile validation are pending on the developer's local checkout. Hugging Face acquisition, consent-bound downloads, integrity verification and runtime/provider integration remain open. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Native model source contract batch 1 (SOURCE ADDED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/model_sources.py`, focused unit tests, and the model-source contract document. The new contract validates Ollama identifiers, Hugging Face owner/repository + immutable commit SHA + explicit filename, SHA-256 syntax, and HTTPS provenance/license metadata fields. This is metadata validation only: no network calls, download, installation, model loading, or provider generation were enabled. Developer local test run is pending. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Native Inference current source/validation snapshot

Current source has a macOS-only BackendSupervisor and application-support handoff: Flutter checks health/readiness; the macOS AppDelegate launches the packaged backend and passes MYAGENT_APP_STATE_ROOT and MYAGENT_MANAGED_RUNTIME_ROOT. This is implemented source, not a release-accepted lifecycle. Local Flutter validation, packaged app validation, degraded-startup behavior, and Windows support remain open. Older entries in this file describing a completely missing supervisor are historical and superseded by this snapshot.

Developer-reported validation: `python -m unittest tests.test_runtime_catalog_check_api` — 5 tests, 0.016s, OK. This covers the focused endpoint tests only; manifest verification is mocked in the successful-path test. Runtime acquisition/generation remain disabled. Production trust/endpoint config and a secure packaged delivery mechanism for MYAGENT_RUNTIME_ACQUISITION_CONFIG remain open; the current macOS child environment does not pass that required setting. Replay-state provisioning workflow, consent UI, runtime install/rollback integration, independent model catalog/lifecycle, real provider-routed generation and platform acceptance also remain open. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Canonical runtime replay-state path enforced by catalog check (SOURCE UPDATED; VALIDATION PENDING)

The explicit runtime catalog endpoint now uses `RuntimeManifestReplayStateOwner.open_existing()` and the canonical `runtime-security/runtime-manifest-replay.json` checkpoint. Missing or unsafe state fails before network fetch, and the endpoint no longer points to a separate root-level replay file. Added endpoint regressions for fail-closed missing state and canonical-path use. Tests have not been run by the assistant. This does not supply the still-missing application state-root handoff or provision replay state. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime candidate license/provenance review fields (SOURCE IMPLEMENTED; VALIDATION PENDING)

The signed runtime package parser now carries optional `license_id`, `source_url`, `provenance_url`, and `source_revision`; candidate fingerprints include them, and the Local AI screen displays them or flags missing metadata. This is review metadata only: it does not validate the substantive truth of those claims or enable consent/download/install. Backend and Flutter tests were authored but not run by the assistant. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, and `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Expanded backend-launcher audit (BLOCKED; DOCUMENTATION ONLY)

The repository tree was rechecked on `main`. The root contains only `.gitignore`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and `MYAGENT_PROJECT_RULES.md`; no repository-owned launch/deploy/packaging script or directory was found. The only GitHub Actions workflows are `.github/workflows/backend-ci.yml` (compile + Python unit tests) and `.github/workflows/desktop-ci.yml` (Flutter analyze + tests); neither launches or packages the app/backend. `desktop/lib/main.dart` starts the Flutter `BridgeServer` and UI, and `desktop/macos/Runner/AppDelegate.swift` contains no backend process management. `backend/main.py` defines the FastAPI app and runtime registry but does not invoke Uvicorn or supervise a process. The repository therefore does not identify the actual development or packaged-production backend launcher. No platform application-support API or path-transfer contract can safely be wired until that external/omitted launch owner is identified. No code, dependencies, environment contracts, or tests were changed/run. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime replay-state ownership handoff identified (IMPLEMENTATION BLOCKED)

Repository inspection confirms that `RuntimeManifestReplayStateOwner` requires an explicit existing app-state root, while backend bootstrap only resolves already-installed runtime executables. `desktop/lib/main.dart` starts the Flutter BridgeServer/UI but does not show a backend process launcher or environment handoff; `desktop/pubspec.yaml` does not declare a platform support-directory provider. Added `docs/desktop/RUNTIME_REPLAY_STATE_OWNERSHIP.md` and proposed ADR-059. Next implementation step is to identify the real backend launcher and pass a platform-resolved app-support root through that boundary. Do not guess a fallback path or wire provisioning into startup. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — FastAPI runtime-registry composition (VALIDATION PENDING)

FastAPI now initializes a `RuntimeRegistry` through `agent.inference.runtime_bootstrap.build_runtime_registry()` and stores it on `app.state.native_runtime_registry`. Configuration is explicit via `MYAGENT_LLAMA_CPP_EXECUTABLE` or `MYAGENT_MANAGED_RUNTIME_ROOT`. This resolves only an existing executable and performs no network activity or runtime acquisition. Focused bootstrap tests were added but have not yet been run locally. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Managed runtime pointer focused validation (USER-REPORTED PASS)

The developer reports 18 passing tests for the Native Inference Foundation plus runtime updater, and 68 passing tests across seven runtime/inference modules. The exact commands and limitations are recorded in `docs/history/VALIDATION_LOG.md`. The managed-runtime pointer tests are included in this reported scope. Repository inspection of `backend/main.py` confirms it currently registers API routers and health/info endpoints but does not compose or configure a Native Inference service or `RuntimeRegistry`; therefore startup integration cannot be safely claimed as complete by only adding a managed-root setting. Startup composition and user-consented runtime acquisition remain follow-up work. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Managed runtime registry pointer integration (VALIDATION PENDING)

The backend RuntimeRegistry can now optionally resolve an updater-managed llama.cpp executable from a validated active pointer under a configured install root. Three focused tests were added but not run locally. This does not yet wire the managed root into application startup or implement manifest fetching, consent UI, or runtime acquisition. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Host OS/CPU target detector (SOURCE IMPLEMENTED; VALIDATION PENDING)

`PlatformCapabilityDetector.detect_host()` now normalizes the running host's OS and CPU architecture to the runtime target contract. It uses `cpu`/`generic` defaults and does not guess accelerator backend or ABI. Tests were added but not run. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Host-detected runtime acquisition (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

ADR-058 supersedes the prior decision to bundle a host-specific inference runtime. The installed app must detect OS/CPU/backend capabilities, select an exact compatible runtime from trusted signed metadata, and download/install only after explicit user consent. The installer carries the bootstrap and trust/consent logic, not a presumed-universal inference binary. Safe staging, health-check, rollback and offline behavior remain mandatory. No tests were run; runtime acquisition remains unimplemented.

See `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-058) and `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` §6.6.

## 2026-10-23 — Runtime packaging audit (IMPLEMENTATION PENDING)

Repository audit is recorded in `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`. The current Flutter desktop tree has a macOS runner scaffold but no Windows runner scaffold in the reviewed listing; CI is macOS-only; no llama.cpp baseline is declared in Flutter assets; backend runtime resolution still expects an explicit executable path. The initial target policy is macOS arm64, macOS x86_64 and Windows x86_64, all blocked pending pinned artifact provenance, reproducible builds, package verification and local target validation. No tests were run and no runtime download/install was enabled.

## 2026-10-23 — Bundled baseline runtime and consent-gated updates (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

ADR-057 and the Native Inference contract now define the required lifecycle: ship a known-good baseline runtime with each supported distribution; detect OS/CPU/accelerator capabilities; check a signed manifest at startup; ask explicit consent for the exact compatible candidate; then download, verify, stage, health-check, activate and preserve rollback. Network/update failure must not disable an installed known-good runtime. This is a documented target architecture only: package bundling verification, startup orchestration, downloader, extractor, consent UI, activation and rollback are not yet implemented or accepted. Runtime downloads remain disabled.

See `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-057) and `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` §6.6.

---

## 2026-10-23 — Real llama.cpp smoke harness added (LOCAL VALIDATION PENDING)

An opt-in test now supports one real GGUF generation using an already-installed explicit `llama-cli`. It requires explicit local executable, model, total RAM and available RAM settings, and performs no download or installation. It has not been run; a skipped test is not validation evidence. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Native Inference adapter hardening (validation pending)

The llama.cpp CLI adapter was hardened to retain bounded stdout/stderr while concurrently draining subprocess pipes, avoiding unbounded temporary-file growth, and to reject invalid timeout configuration. Regression tests were added, but they have not yet been run locally. The previous 60-test PASS predates this change and does not validate it. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED; see the Native Inference contract and Validation Log.

---

## 2026-10-23 — Native Inference focused validation update

The developer-reported eight-module backend regression command passed after pulling `main`: **60 tests in 2.022s, OK**. This covers the trusted runtime manifest loader, trust/replay, signatures, package metadata, llama.cpp adapter fixture, GGUF planning/metadata, and Native Inference foundation tests. This is user-reported local evidence, not an independent execution. Real-model smoke tests and download/install/activation/rollback are not validated or enabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. Details are recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Trusted runtime package manifest loader (source implemented; validation pending)

Added `TrustedRuntimePackageManifestLoader` to connect the release-controlled Ed25519 trust store and durable replay checkpoint to existing runtime package metadata validation. Four focused loader tests cover valid signed loading, invalid signature, invalid package metadata without replay advancement, and replay rejection. The previous seven-suite 56-test USER-REPORTED PASS predates this loader and does not validate the new code. No manifest fetching, package download, extraction, installation, consent, activation or rollback is enabled. Multi-process replay writers remain unsupported. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See the Native Inference contract and Validation Log.

---

## 2026-10-23 — Ed25519 runtime manifest verifier (source implemented; local validation pending)

Added `backend/agent/inference/runtime_manifest_signatures.py` for side-effect-free Ed25519 verification over exact signed payload bytes, strict envelope/schema checks, duplicate-key rejection, UTC freshness checks, bounded payloads, and validation against caller-owned anti-replay state. Added focused tests and pinned `cryptography==50.0.2`. This is source implementation only: tests have not been run in this session, and durable trust/replay state, key rotation, package-manifest integration, downloading, extraction, installation, user consent, activation, and rollback remain unimplemented. Runtime download/install remains disabled; Native Inference and Phase 25.7 remain open/not accepted. See the native inference contract and Validation Log.

---

## 2026-10-23 — Trusted Runtime Manifest Contract (design only)

Defined ADR-055 and a normative detached-signature contract for future runtime package trust: Ed25519 over exact payload bytes, release-controlled trust roots, freshness/replay checks, constrained key rotation, redirect and archive safety, staged installation, explicit consent, and last-known-good preservation. This is a documentation decision only; signature verification, download, installation, activation, and rollback are not implemented. The focused 28-test result is recorded as USER-REPORTED PASS, not independently executed in this session. Native Inference and Phase 25.7 remain open/not accepted. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — llama.cpp CLI adapter (implemented in source; validation pending)

Added a synchronous `LlamaCppCliAdapter` using an explicitly configured llama.cpp CLI executable, approved-root GGUF planning, advisory RAM-fit gate, shell-free process launch, timeout, bounded output capture and cancellation by process termination. Runtime registry availability means only that the executable is present and runnable; compatibility and actual generation are not yet verified. Adapter is not integrated with API/UI/Provider Router and must not be enabled for production use until local tests and real-model smoke tests pass. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-10-23 — GGUF planning pipeline (implemented in source; validation pending)

A `GGUFPlanningService` now enforces approved-root inspection before parsing GGUF metadata and passing it to the advisory resource planner. Context reserve scales from a 4096-token baseline when metadata declares context length; this is a heuristic, not a KV-cache measurement. Regression tests were added but have not been run locally. No llama.cpp adapter or model activation is present. See `docs/backend/GGUF_METADATA_PARSER.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-10-23 — Native Inference System Profile follow-up (implemented in source; validation pending)

The native inference slice now includes a standard-library `SystemProfiler` for physical RAM on Windows/POSIX and optional free-storage reporting when a storage path is provided. Accelerator/device-memory facts are not guessed. `ModelInspector` now requires approved model roots to pre-exist and does not create directories. GGUF handling is still magic-header-only: metadata parsing and native runtime activation are not implemented. Focused tests were added but have not been run locally. See the native inference contract and validation log.
---

## 2026-10-23 — Native Inference Foundation (implemented in source; validation pending)

The first bounded native-inference batch adds backend-only typed contracts, bounded GGUF signature inspection, advisory RAM planning and fail-closed runtime resolution. No model loading or runtime dependency was added. Local tests have not been executed; this batch is implemented in source only and is not accepted. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and the validation log.

---

## 2026-10-23 — Project management and workspace controls (IMPLEMENTED IN SOURCE; VALIDATION PENDING)

Project records now have metadata-only update/delete API contracts. Desktop Projects exposes edit and confirmed record deletion, with a visible MyAgentWorkspace root label. Settings includes a directory picker that persists the default workspace path; changing it does not migrate files. Workspace filesystem content is preserved when deleting the canonical project record.

Implementation commits on main include `12a64e1`, `87697a8`, `772de34`, `59fbd3e`, `af91919`, `18e7034`, `1e0e3cb`, and `514f0c8`.

Local validation has not been run because this session only had repository connector access, not a checked-out working tree. Do not treat this slice as accepted; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Chat-first desktop shell redesign (IMPLEMENTED / VALIDATION PENDING)

Primary Chat now uses a narrow icon rail for New chat, Chat history, Projects and Settings. Workspace browsing and recent tasks were removed from the Chat sidebar; the WorkspaceExplorer pane and “Run task” label are gone from Chat. Provider configuration is routed through Settings, Task History is linked from Projects, and WorkspaceExplorer is placed in project details. Dark teal/cyan styling and chat-first greeting were updated toward the supplied reference. Automated validation and visual acceptance have not yet been run after this change. Project-specific workspace path scoping must be checked because the explorer currently opens the configured workspace root. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Conversation visual acceptance checklist + bridge lint follow-up (VALIDATION PENDING)

Added `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md`. Two diagnostic string-concatenation sites in `webview_bridge_service.dart` now use interpolation. No local formatter/analyzer/test run or desktop visual check has been performed after this change. Revalidate locally; Phase 25.7 remains OPEN / NOT ACCEPTED and Provider E2E remains deferred.

---

## Desktop Conversation surface — 2026-10-22 (AUTOMATED TESTS PASS / VISUAL ACCEPTANCE PENDING)

The main Chat pane renders persisted user/assistant turns with empty/loading/error-retry states. Developer-local validation: ConversationTimeline widget tests PASS (3), shell navigation tests PASS (7), full Flutter suite PASS (376). After source cleanup, developer-local validation passed: ConversationTimeline tests (3), shell navigation tests (7), and full Flutter suite (376). `flutter analyze` now reports 109 informational issues; no warning/error severity appeared in the supplied output. `dart format` output and visual desktop acceptance have not been supplied. Formatting output and visual desktop acceptance have not been supplied. Provider E2E remains deferred; Phase 25.7 remains OPEN / NOT ACCEPTED. Audit: `docs/history/NATIVE_INFERENCE_PROJECT_UI_ARCHITECTURE_AUDIT.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## Latest Desktop UI inventory — 2026-10-22 (AUDIT ONLY)

A source-based inventory of `desktop/lib/screens`, `main.dart`, `TaskService`, theme/tokens and architecture contracts identified a concrete gap: Chat history loads in a modal and updates `activeConversationId`, but the main Chat surface does not render the selected transcript or terminal assistant responses as message turns. The inventory also does not establish a dedicated Native Model Manager, Settings route, or full real-time system resource monitor. The next bounded UI slice is a first-class active Conversation surface with loading/error/empty states and focused widget tests; this must preserve Provider/Task/Project execution authority and leave WebView/Bridge unchanged. Audit: `docs/history/NATIVE_INFERENCE_PROJECT_UI_ARCHITECTURE_AUDIT.md`, commit `ccad582a15a62e633cde4d6714259a6a7e8929d2`. No implementation or validation is claimed by this audit. Phase 25.7 remains OPEN / NOT ACCEPTED; Native Inference remains PROPOSED.

---

## Latest Conversation Memory correction — terminal response envelope (2026-10-22, VALIDATION PENDING)

Source review found the TaskRunner status response exposes the stored terminal result as `data`, while transcript persistence previously read only `response`. The persistence extractor now supports both shapes, and the task API rejects malformed/missing Conversation IDs before dispatch. Five focused regression tests cover these boundaries. Commits: implementation `16d011c111a2a77551500f6ba75b1ba9ccb475a2`, tests `09045ce00aa22664c1046a5e1c5032de47f2f09b`, `cfd7da490803e0c18a54c24834b2502bfb643c4d`; Conversation ID guard `60f8ae59238a0486586374fd9ce34ad6a044c20e`. Local tests are not run; Conversation Memory is implemented in source but not validated end-to-end. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/backend/CONVERSATION_MEMORY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## Latest Desktop UI work — shared Projects color tokens (2026-10-22)

`ProjectOverviewScreen` now uses the shared `MyAgentTokens` semantic text colors instead of hard-coded white opacity colors. This is a bounded presentation-only consistency change; project API behavior and Resume Build authorization remain unchanged. Commit: `4c802d872ed2997077a2240bbbef749b74ebfb34`. Flutter formatting, analyzer, tests and visual desktop acceptance are pending. See `docs/desktop/PHASE19_BATCH3_APP_SHELL_UX.md` and `docs/history/VALIDATION_LOG.md`.

---
## Latest engineering status — completed SSE without semantic payload (2026-10-22)

A Desktop regression test now covers the reported terminal SSE shape where the capture contains assistant metadata/content-type/status patches but no framed semantic JSON. The extractor must reject this as missing semantic payload; terminal completion alone is insufficient. Commit: `3933c088f459ed66a97697063c02ae8d6f3c06bc`. This adds regression coverage only: Flutter tests/analyzer were not run here, the upstream reason for the missing semantic content is not confirmed, and Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md` and `docs/history/VALIDATION_LOG.md`.

---

## Latest validation — Tesla informational request recovery (PASS, 2026-10-22)

Developer-provided `log.txt` confirms focused backend tests passed (`47 passed, 3 subtests passed in 0.34s`) and the live macOS E2E completed for `در مورد ماشین جدید تسلا به من توضیح بده`. Request ID: `7a674d9f-a3f3-4ba5-a7a0-299a77901f67`. Backend recovery classified it as response-only `QUESTION` with zero operations; task status was `completed`, response length was 6584 characters, and the Desktop task viewer logged `displayed=true`. This closes the focused Tesla informational-request regression only; do not infer full Phase 25.7 closure without the remaining phase checklist. See `docs/history/VALIDATION_LOG.md`.

## Latest backend semantic-admission correction — 2026-10-22 (VALIDATION PENDING)

Added a bounded recovery for explicit Persian explanation wording after provider classification and the full semantic pass both remain ambiguous. The recovery is response-only (`QUESTION`, empty operations), and does not apply to requests that also contain an explicit application operation. The exact Tesla request and negative mixed-operation cases have regression tests. Implementation commits: `5a28457fcc05b8e23a781bfa549f72cf4c3c2307`, `edd5ee62193e760595bbde965596dbf77191d970`; test commit: `59c73627d991caefd66b072dba7d5044fa12359f`. No post-change local test or live macOS E2E result is available. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## Latest backend semantic-admission follow-up — 2026-10-22 (VALIDATION PENDING)

The real request `در مورد ماشین جدید تسلا به من توضیح بده` passed Desktop semantic-frame validation but backend admission rejected it as ambiguous/below confidence. The client log does not identify which backend classifier pass abstained. Both the isolated first-stage classifier and full semantic-graph prompt now explicitly classify this direct informational request as QUESTION, clarify that model/year uncertainty is factual rather than intent ambiguity, and prohibit inferring an application operation. Regression assertions cover both prompt paths. Local pytest and real macOS Stage A → Stage B E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## Latest backend semantic-admission follow-up — 2026-10-22 (VALIDATION PENDING)

A real Desktop request for an explanation of the new Tesla car passed semantic-frame acceptance but was rejected by backend admission as ambiguous/below confidence. The supplied client log does not reveal the backend classifier result per pass. The first-stage prompt now names the exact Persian request and explains that uncertainty about the specific current model/year belongs in the answer and does not make the request type ambiguous; a focused prompt regression was added. Local pytest and real macOS Stage A → Stage B E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-22 — Provider Network/SSE correlation hardening (VALIDATION PENDING)

The Desktop bridge now scopes Fetch and XHR capture to the active bridge request ID and capture generation, rejects mismatched probe snapshots, and serializes turns per Provider WebView (`provider_session_busy` on overlap). This prevents overlapping request lifecycles from consuming one another's shared capture buffer; it does not claim access to Provider-internal IDs. Implementation commits: `3b0c7edc863e846574dfb933212bc3e5df350fd4`, `978f9b347ddaa1cc8c99e970cb856806fef8cf16`, `7be9606613d1e1b21fe943eda74102486f687ea9`, `5330fd63ff4c73a7e1dd03c5230460367bef2a5c`, `f19a950b8473b4e135883aab3b06209822b82a94`, `d62a5de9ab4b3ef045a442350e9e9335f9a6c431`; regression tests: `8ab5bd841682a1a4d26abdb5163b00cb25e08a49`. Local tests/analyzer and live macOS E2E remain unrun. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Duplicate Provider request identity guard (VALIDATION PENDING)

The Desktop bridge now rejects a second active `/send` with the same `request_id` before Provider submission (`request_already_active`). This protects active-request cancellation/cleanup semantics. Implementation: `d00fcaa2faa16b053325464220062d83b834d748`; regression test: `0d35165334fbc27ccf8fcc1aad320235a1c6f47b`. Local Flutter validation and macOS E2E remain pending because repository cloning was blocked by DNS resolution. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Provider lifecycle terminal-reason follow-up (VALIDATION PENDING)

`WebViewBridgeService.send` now preserves concrete early failure reasons through cleanup and maps timeout/cancellation reasons to the matching terminal lifecycle state. Implementation commits: `075d40a42b6a4d86eb9584bd3b31bc0ac384f9b8`, `83217e6b8980f2135f124b8db8f77aab9f9320e3`; regression test commit: `4363ad5a58e79c1f587f5a9629b5533706e08aef`. Local Dart/Flutter validation and live macOS E2E were not run because repository cloning failed on DNS resolution. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

Implementation evidence: lifecycle state machine and bridge wiring `27e938de8cf3fefff7cb616bf7b28a414f9a0f2d`; explicit state event typing `89f8a2370262b329a17da7c2caa31e249f1807ae`; request identity and timeout propagation `ebad947bf09d4b33673d95e199d6a344965da671`; docs `ea6f05de8926423ae720cfc5f005a044621fed68`. Local formatting/tests/analyzer and live macOS E2E are not run. JSChannel push and remote config are not yet implemented. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Correlated Provider response lifecycle (VALIDATION PENDING)

The Desktop bridge now has a typed per-request lifecycle contract with ordered events and terminal-once semantics. Existing ChatGPT Fetch/XHR/SSE remains preferred; MutationObserver remains a guarded fallback. No automatic retry is performed after uncertain provider submission. Local Flutter validation and live macOS E2E are pending; Phase 25.7 remains OPEN / NOT ACCEPTED. See ADR-053 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — MutationObserver response-only completion fallback (VALIDATION PENDING)

The Desktop WebView Bridge installs a request-scoped MutationObserver for response-only turns. A DOM candidate is eligible only after 2 seconds of stable text/HTML, no visible Stop/generation control, and enabled Send; existing response validation still applies. Correlated network/SSE remains preferred, semantic-admission markers remain mandatory, and execution-action contracts are unchanged. See docs/history/VALIDATION_LOG.md. Flutter tests, analyzer, and live macOS E2E are pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Remove topic-specific intent fallback; ambiguous requests get generic semantic re-resolution (VALIDATION PENDING)

Commit: `bbb0487078713f184e4ad954c8c7d7601fb54d2f`. Removed the Persian recipe/content phrase matcher from generic request admission. A low-confidence or AMBIGUOUS first-stage classification now proceeds through the existing second semantic pass; that pass's canonical intent determines whether the request is response-only or a validated task. A second-pass AMBIGUOUS result remains rejected. The second pass is still not an execution authority: operations continue through the existing ActionProtocol/ActionValidator boundary. Regression coverage uses unrelated prompts (vehicle explanation, creative writing, and language-learning comparison) to verify the route is topic-neutral. Source/test changes are recorded in the current pending-validation entry in `docs/history/VALIDATION_LOG.md`. Local tests and live macOS E2E have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Narrow response-only bridge fallback added; validation pending

The latest user-run macOS trace extracted a 4,326-character CHAT response from a complete terminal SSE capture, but the task-detail boundary reported `status=failed` and `result_chars=0`. The response-only backend requires request-specific in-band markers; if the provider omits them, it now permits a plain-text fallback only when the Desktop bridge envelope's provider and request ID exactly match the active request. Uncorrelated/mismatched envelopes remain rejected. Implementation: `d6884bf47b902253c3b13543ddd0421bdcfc9f3b`; regressions: `99a0ed5cc9a02ac36f4fb1a55afc29af216f7f64`. Tests and live E2E are pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-22 — Response-only E2E still unaccepted; boundary diagnostics added

The latest macOS run captured and accepted the final CHAT response in the Bridge, but MYAGENT still did not visibly show it. The task-detail API wraps state in `request`; after `TaskService` unwraps it, the stored response is under `data`. The source-root fallback alone was not a confirmed fix. Metadata-only diagnostics now trace the completion payload and viewer extraction/display decision. This is diagnostic work only; no fix is confirmed. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-21 — Desktop response envelope fallback (validation pending)

The TaskExecutionViewer now searches nested task lifecycle response-only envelopes for a non-semantic CHAT/QUESTION result, including when `response_completed` is declared at an ancestor level. A widget regression test and a validation record were added. Commits: implementation `a02ffd9208797da232e626f56038022acd321573`, test `ee39eed7facfa3267795d52d520b3290d915a2c3`, validation record `399db9adb5fdedef24d3ad00e226d19e3157ea0c`. Flutter tests, formatting, analyzer and live macOS E2E have not been run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Semantic recovery extended to latest_sse fallback (validation pending)

The latest user-run E2E still failed because the admitted candidate was extracted from `latest_sse`, not the `semantic_sse` field where the first guarded recovery had been installed. The same fail-closed recovery is now applied to the fallback, with a regression test. Source commit: `1e7f4fce76c80406947513161ecdecc19c6123d4`; test commit: `19ce751b2586eac080f481dbb93ebddd806b74fa`. Assistant has not run local validation. Phase 25.7 remains OPEN / NOT ACCEPTED until local tests and the full live macOS/backend Stage A → fresh Stage B E2E pass.

---

## 2026-10-21 — Guarded semantic frame recovery implemented (validation pending)

The Desktop bridge now restores a missing leading semantic BEGIN frame only when a complete non-template classification JSON object and syntactically valid END marker are present. The JSON body and END token are preserved; backend request-ID correlation remains mandatory. Regression tests were added but have not been run by the assistant. Flutter formatting/tests/analyzer and live macOS/backend E2E remain required. Phase 25.7 is OPEN / NOT ACCEPTED. See `docs/02_SYSTEM_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-21 — Semantic rejection diagnostics corrected; validation pending

The metadata-only rejection diagnostics and correlated CHAT-envelope fixture were corrected in commits `453e52aa10ad020eb21ec9ff08b2f0f3c51798bb` and `2adb7e137babb804872592bb5ea2d4a0aa58c859`. No post-change Flutter tests or E2E have run. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Live macOS E2E failure: semantic admission rejected

The user-run E2E captured a complete ChatGPT SSE stream and found a semantic candidate, but the bridge rejected it (`network_acceptable=false`, `semantic_candidate_invalid`) and returned an empty response. No separate CHAT response interaction was observed. The bridge now emits metadata-only validator rejection reasons and has a regression test for the correlated CHAT envelope, but neither test validation nor a post-patch E2E has run. This is diagnostic work only; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — User-reported Flutter validation update

The user reports that the named planning-envelope regression test passed (1 test), `webview_bridge_service_test.dart` passed (19 tests), and the full Flutter suite passed (354 tests, no failures shown). `flutter analyze` reported 73 info/warning issues; it is not clean. Evidence is from the user's macOS terminal, not assistant execution. Real application/backend E2E remains pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Desktop planning envelope regression test corrected (VALIDATION PENDING)

The planning JSON extractor accepts a single versioned envelope from Markdown, but network acceptance requires matching request-specific Project BEGIN/END framing. The regression test previously passed unframed Markdown to the network validator, contradicting that contract. The test now checks extraction separately, accepts framed Markdown, and rejects unframed Markdown. Production code was not changed. Test commit: `ac599a2003c5aa625fc12c68c6939ffc4695fae6`. Flutter local validation, analyzer, and live macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Workspace visibility replay guard (IMPLEMENTED; VALIDATION PENDING)

The user-reported full backend suite reached 1694 passed, 4 skipped, 99 subtests passed, and one failure: replaying evidence after successful visibility verification returned `not_pending` instead of `already_complete`. The verifier now retains bounded completed-token tombstones so consumed evidence remains distinguishable after pending-state cleanup. Source commits: `5e9ade92d02d9f225829e78431b3e6927e3ff174`, `e07883c2f6bc97c6eed939ed54092fc0269e1c87`; token validation precedes completed-state reporting while a challenge is still pending. Post-fix local validation is pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## Validation update — 2026-10-21

The user reports a passing focused backend regression run: 112 passed, 3 subtests passed, 0 failures across semantic prompt isolation, application intent integration, provider bridge, and provider project planning. This is evidence for those four suites only; it is not a full-backend or real macOS E2E acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED until the remaining validation gates are completed.

## Current validation note — 2026-10-21

The latest user-reported focused backend run is 110 passed, 2 failed, and 3 subtests passed. The two remaining failures identified a routing regression between project-shaped file operations and existing-workspace artifact tasks. A source fix now checks for stable project identity before taking the workspace bypass. This fix still requires local retest; do not treat the batch or Phase 25.7 as accepted until evidence is recorded in the validation log.

## 2026-10-21 — Classification/answer separation started (VALIDATION REQUIRED)

A dedicated request-type classification interaction has been added. CHAT/QUESTION now exits admission with the minimal classification result and sends the original prompt to the response-only Provider path in a separate interaction. The classifier is not intended to answer the user or produce an operation graph. TASK still uses a separate structured semantic-resolution interaction. PROJECT now routes directly to the dedicated Project planner with request-specific plan framing. CHAT/QUESTION answers also use request-specific framing and preserve the response body after extraction. Backend tests and real macOS E2E have not been run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Second semantic framing defect found; retest required

The second user-reported macOS E2E failed because the Desktop validator attempted to parse the full request-framed semantic response as bare JSON. The bridge now validates the JSON body between matching request-specific markers while preserving the frame for backend validation; regression tests cover matching and mismatched tokens. Commits: `10f82a32c2bf956bb75d87bdbdffe9f8e16bc6de`, `5fd691a62dec38e1268e77dee7618841e93491c3`, `4c6bbc6f342c26daec1b5ae05656af69daff457b`. Flutter validation and live macOS E2E after the fix are pending. The semantic contract represents intent and is not the final user-facing answer; verify CHAT/QUESTION response generation separately. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Semantic framing regression localized; bridge fix requires retest

The latest user-reported macOS E2E captured a complete 35,844-character ChatGPT SSE stream and extracted a semantic JSON candidate, but the backend rejected it as `semantic_response_markers_missing`. Diagnostic lengths (980 characters from the semantic JSON extractor versus 1,061 from the response-text extractor) identified that the Desktop bridge stripped request-specific framing markers by returning only JSON. The bridge now preserves the full assistant response for semantic admission, and a regression test covers the boundary. Commits: `5db2bbdd579ad1b70fa969375ef58fcf1accfec6`, `aa7ec923f07cd96b75604e6a5b51ba8a7ee5dded`. Focused Flutter validation and a new live macOS E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Verify fresh ChatGPT conversation before semantic admission (RETEST REQUIRED)

User-reported focused tests pass (semantic extraction 68; bridge service 19), but live macOS E2E still fails at semantic_admission with a terminal 2,143-character capture, six valid JSON events, zero semantic extraction, and backend reason semantic_payload_missing. The bridge now verifies conversation identity/visible-turn clearing after New Chat instead of trusting click plus composer presence. Source: 2b6ef0f7ef3e7b4ee81b496a4d92d6a958cf1ae6; regression test: 8baeea3008ad96af9ccb99f65180832b067267d1. This guard is not a complete semantic extraction fix. Local retest and live macOS E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — CHAT SSE reconstruction follow-up (VALIDATION PENDING)

The latest live trace confirms transport completion but only 23 extracted characters from a 15,320-character CHAT SSE capture. Metadata showed string-valued v events without operation/path fields after assistant content began. The Desktop extractor now handles that event shape for CHAT/QUESTION only, while generic extraction remains strict. Implementation commit: 6368b20a3065d6f05e6cad6f2587751084aa5c25; regression test commits: 76990a7c069b3fee926782cb7708a5284f903f9a and 917003dd4d519b56d6de1eff9b1a0a80c1f7e73a. Local tests, formatting/analyzer and live macOS E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Semantic admission isolation mitigation added; E2E retest pending

The latest user-provided macOS trace reached a complete terminal SSE capture (2,255 chars; 6 valid JSON data lines) but extracted no semantic payload. Event metadata showed `model_editable_context` and assistant `code`, with no `intent_class`/`operations` contract; backend correctly rejected `semantic_payload_missing`. ChatGPT semantic admission now attempts a fresh conversation before submitting the internal classifier prompt, while the user-facing stage remains separately isolated. This is a mitigation, not a proven root-cause fix. Source commits: `faa48e3750c946834a64cbafbe0d4e1e997c82f2` and `f516bd565745bd8c972944255eaa5e6686a27c45`; decision regression test commit: `0dca89c81e7b3cb83c63262d9c6beb2820cffad3`. Focused tests, formatting/analyzer and live macOS E2E after the change remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Focused SSE extraction tests pass; live E2E still pending

The user reports all 66 tests in `test/webviews/webview_bridge_service_semantic_extraction_test.dart` pass locally. `flutter analyze` completed with 65 warning/info findings and no errors shown in the provided output. This validates the focused suite only; the 78-character extraction discrepancy is not yet proven fixed until the next real macOS run provides the delta-reconstruction counters and the final answer is visibly complete. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-21 — SSE reconstruction diagnostics added (VALIDATION PENDING)

Added privacy-safe metadata-only diagnostics for ChatGPT CHAT/QUESTION delta reconstruction so the next macOS run can distinguish missing/unrecognized content patches from string fragments that are seen but not incorporated. No raw response fragments are logged. The 78-character extraction discrepancy remains unresolved pending local test execution and new macOS evidence. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-21 — ChatGPT response completion gate (IMPLEMENTED; LOCAL VALIDATION REQUIRED)

ChatGPT CHAT/QUESTION observation now waits for a request-correlated SSE capture and terminal signal before considering extracted network text or DOM/body fallback. This closes the lifecycle gap where a stable intermediate paragraph, tool delta, or media-generation prompt could be published before the provider finished. Added regression coverage for mixed string-delta and nested terminal-patch shapes plus lifecycle gating. The user's latest trace still identifies an independent extraction discrepancy (15,496 captured characters but only 78 extracted); the new test covers the reported event shape but cannot replace replay of the exact raw SSE payload. Local Flutter tests, formatting/analyzer, and live macOS E2E have not run here. Phase 25.7 remains OPEN / NOT ACCEPTED. See ADR-051, desktop architecture, provider contract, and validation log.

---

## 2026-10-20 — Rich response images and file cards (VALIDATION PENDING)

The Flutter rich response renderer now uses bounded network-image presentation with loading/error states and renders file entities as metadata cards. Links are exposed only when a safe URL is explicitly provided; no file endpoint is inferred. Regression tests were added, but local Flutter tests, formatting, analyzer and macOS E2E have not run. Phase 25.7 remains OPEN / NOT ACCEPTED. See docs/desktop/DESKTOP_ARCHITECTURE.md and docs/history/VALIDATION_LOG.md.

## 2026-10-20 — TaskService prompt logging privacy fix (USER-REPORTED FOCUSED TEST PASS)

TaskService now logs prompt character counts rather than raw task text in the `TASK SEND` and `TASK QUEUE` diagnostics. A regression test captures `debugPrint` output and checks that a sample prompt is absent while the length diagnostics are present. The user reports `flutter test test/services/task_service_test.dart` passed all 26 tests. This validates only that focused test suite; queue response/error messages remain logged and broader privacy review, formatter/analyzer, and live macOS E2E are still outstanding. Commits: `c9c1a41e6ef5c71b07a6a909da484a1e5719cb46` (implementation), `711c81da1afe03f138e63764705415102e51d505` (regression test). Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — CHAT response route audit (DIAGNOSTICS ADDED; E2E PENDING)

Source review confirms CHAT/QUESTION requests route through `ExecutionEngine → ProviderBridge.respond`, which returns plain response text without Action extraction. The original request text is passed unchanged from the API route to the response-only branch. The reported 123-byte meta-response remains unexplained: raw provider content versus SSE extraction has not yet been distinguished. Added privacy-safe backend prompt fingerprint/length and route diagnostics plus Desktop WebView-submit metadata; no raw prompt is logged. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/PROVIDER_CONTRACT.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Rich response renderer follow-up

The user-reported renderer test failure was traced to an unsupported inline `(?m)` modifier in a Dart RegExp. Source correction uses `multiLine: true`. Local renderer tests, formatting, and analyzer must be rerun; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Fail closed on malformed semantic payloads in CHAT result display (IMPLEMENTED; VALIDATION PENDING)

The latest user retest showed partially escaped semantic admission fields leaking into the Result UI. TaskExecutionViewer now rejects malformed/truncated internal semantic payloads based on distinctive schema keys, avoids choosing a nested response if it is also semantic data, and normalizes observed transport-escaped newline/space entities. Regression tests were added for both cases. Assistant-run tests and live macOS E2E are not available in this change session; the source fix is provisional pending local validation. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Detect generic ChatGPT Stop control during sequential CHAT submission (IMPLEMENTED; E2E RETEST PENDING)

- Latest local macOS trace: `flutter test test/screens/task_execution_viewer_test.dart` reported `+11: All tests passed` (so the focused widget test did not fail). The live E2E did fail: semantic admission succeeded, but the following CHAT request emitted no conversation request (`request_count: 0`, `latest_sse_length: 0`) and ended with `CHATGPT SEND NOT CONFIRMED`.
- The send snapshot showed the composer form's active button had `aria_label: Stop`, while `isProviderGenerating()` only recognized specific test IDs and labels such as “Stop generating” / “Stop streaming”. Thus the UI's active generation state was not recognized, allowing the bounded Enter fallback to run while a Stop control was visible.
- Updated the busy-state detector to include stop-related test IDs and generic `aria-label` / `title` values (including plain “Stop”), so the CHAT submit routine waits for the prior provider turn to become idle rather than sending into an active generation.
- Implementation commit: `3bf0f1cf3f8198b5a3d92a1c9580510d6a7baac1`.
- The assistant did not run Flutter tests, formatter/analyzer, or live macOS E2E. Run `flutter test test/services/webview_bridge_service_test.dart` and `flutter test test/screens/task_execution_viewer_test.dart`, then repeat the real macOS CHAT request. Acceptance requires a new non-`/prepare` conversation request and a visible plain-text answer. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Handle nested CHAT response envelopes (IMPLEMENTED; RETEST PENDING)

- User's latest macOS trace confirms semantic admission JSON and a separate successful plain-text CHAT capture (459 bytes), but the visible result remained the semantic JSON. The prior widget test covered a flat response envelope only and did not reproduce a nested response wrapper.
- Updated TaskExecutionViewer to recognize response-only status/interaction kind at either supported response-envelope level and to prefer a nested final answer when the direct response result is the versioned semantic-admission JSON. Added a widget regression test for this nested shape.
- Desktop code commit: e14e650e59a9491d9ebf46d852933ebdcc56bce9; Dart import-order follow-up: bd2ba8f59868e448cd4871f218e64b3f2e43bded; regression test commit: addde1e9e2d0d045af735887f0b9c32e2b94d415.
- The assistant did not run Flutter tests or macOS E2E. User's previously reported `flutter test test/screens/task_execution_viewer_test.dart` PASS predates this latest change and does not validate the new regression. Retest the focused test and a real macOS CHAT request; inspect the returned task `data.response` shape if JSON is still displayed. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Prefer final CHAT answer over semantic-admission payload (IMPLEMENTED; RETEST PENDING)

- User-provided macOS E2E logs show both stages succeeding: semantic admission returned a valid CHAT envelope, then the real kind=chat network response was extracted and accepted. The reported UI content was the semantic JSON rather than the requested one-sentence answer.
- Root cause in TaskExecutionViewer: data.execution.result had precedence over the response-only data.response.result, so retained semantic-admission content could mask the final CHAT/QUESTION response.
- Updated result selection to prefer the response-only result when the task envelope is response_completed or the response identifies interaction_kind as chat/question. Added a widget regression test with semantic JSON in execution.result and a final Persian answer in response.result.
- Code commit: ceada292d20812013fee7d3bb67459d35a4dfbc8; regression test commit: 365a71d713b2029ec32029ef694c2ed0a60f553b.
- The assistant did not run Flutter tests or macOS E2E. Run flutter test test/screens/task_execution_viewer_test.dart from desktop/, then repeat a real macOS CHAT test and confirm the final sentence is shown instead of semantic JSON. Phase 25.7 remains OPEN / NOT ACCEPTED pending local retest and remaining acceptance evidence.

## 2026-10-19 — Project admission rollback hardening (IMPLEMENTED; VALIDATION PENDING)

The project admission boundary now wraps bootstrap and control-plane materialization in one guarded flow, so unsuccessful bootstrap results and thrown bootstrap errors enter compensation rather than bypassing rollback. For a newly admitted project, compensation restores the prior Project metadata snapshot and removes a Workspace created during the failed attempt. Existing durable control-plane plans are not deleted by this compensation path. This is source-reviewed only; tests and real Desktop/provider E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-19 — Project admission wiring (validation pending)

Validated provider Project plans are now wired to a dedicated admission boundary that bootstraps the Project Workspace and materializes the durable control-plane plan before returning `planning_review_required`. The provider route does not queue Project planning to the ordinary execution worker. CHAT/QUESTION and ordinary Task routing remain on the upstream semantic admission path; provider output is not direct Action authority.

This is source-reviewed implementation only. Backend tests and real macOS Desktop E2E were not run for this change. Resume Build gating and ActionProtocol → ActionValidator → ActionExecutor remain mandatory. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Project-creation architecture conformance audit

- Architecture clarification: `docs/02_SYSTEM_ARCHITECTURE.md` describes the outer request/security flow; the user-provided `architecture.png` is the canonical Project Creation subflow (durable Workspace → complete plan/control-plane persistence → pause for review → explicit Resume Build → dependency-aware Task/Batch execution with specialized Provider routing → canonical Workspace writes).
- Current verified gap: `backend/api/providers.py::send_prompt` returns `awaiting_plan_persistence` for a provider plan without invoking Workspace bootstrap or `ProjectControlPlaneMaterializer`. Do not call this a successfully created/persisted Project.
- Next bounded batch: safely connect validated provider planning to transactional/idempotent Project bootstrap and durable plan materialization; test partial-failure cleanup, persistence, review pause, and explicit Resume Build. Local tests and real macOS Desktop E2E remain required; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-19 — Provider-first semantic routing (IMPLEMENTATION IN PROGRESS)

Natural-language requests are classified by the configured Provider through non-executing semantic admission, then canonicalized and policy-validated before routing. The user-facing response contract is separate from Action JSON; CHAT/QUESTION can return ordinary text. Workspace mutation remains limited to ActionProtocol → ActionValidator → ActionExecutor. Project plans must persist and pause until explicit Resume Build. See `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md` and ADR-050. Focused tests are added but not run by the assistant; real macOS Desktop E2E remains pending. Phase 25.7 is OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Planning envelope normalization follow-up (IMPLEMENTED; VALIDATION PENDING)

The latest Desktop trace captures a complete stream but the extracted planning response is not parseable JSON and no planning envelope is found. Corrected misleading capture diagnostics (the previous 64 KiB comparison was not the actual capture bound) and added a fail-closed escaped-quote normalization retry for planning envelopes. Required schema fields and ambiguity rejection remain unchanged. Regression coverage was added but not run by the assistant. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Planning response fallback false acceptance (FIX IMPLEMENTED; VALIDATION PENDING)

The latest user-run Desktop E2E exposed a false planning acceptance: a 17-byte incomplete `body_delta` was logged as accepted while network capture was incomplete/unacceptable and the candidate was not JSON. Source inspection confirmed planning was using the generic DOM/body fallback path. Planning now requires a correlated network candidate; a focused regression test was added. Commits: `0b3c57663c7c04ce2dec6d256c42fb226bc84cd9`, `bae4fd2b3272b72c43bd8abb58bdcb99f8d35134`. Local Flutter validation and real Desktop E2E retest are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Provider planning regression triage (IMPLEMENTED; NOT VALIDATED)

The provider-planning correction message and related regression fixtures were aligned with the current contracts: complete JSON-object feedback is actionable; architecture output paths match the selected FastAPI root; an omitted provider architecture plan is tested as omitted; canonical project-goal fallback is tested as intended; and the lifecycle initialization fixture explicitly has no provider plan when plan-review materialization is outside its scope. User-reported pre-change results were 47 focused tests with 1 failure/2 errors and 1622 full-suite tests with 3 failures/2 errors/4 skipped. No post-change tests have run. See `docs/history/VALIDATION_LOG.md`; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Generic Project admission and Project-list resilience (IMPLEMENTED; NOT VALIDATED)

A bounded source correction is available on branch fix/project-admission-and-project-list-reliability:
- Missing standalone Project name no longer rejects a concrete canonical PROJECT goal with requirements; the goal is used as display name only when there is no explicit name.
- Conflicting explicit Project names remain fail-closed.
- ProjectManager loads through its configured storage path.
- Project listing isolates malformed records and exposes per-record errors instead of failing the whole collection.
- Focused regression tests were added. Local tests and real Desktop E2E have NOT RUN in this environment.

Phase 25.7 remains OPEN / NOT ACCEPTED until developer-machine tests and real Desktop E2E evidence pass. See docs/history/VALIDATION_LOG.md and docs/history/PROJECT_CREATION_CONFORMANCE_AUDIT_2026-10-18.md.

---

## 2026-10-17 — Desktop progress display follows Task terminal-state contract (IMPLEMENTED; NOT VALIDATED)

Desktop progress is now cleared only when the status belongs to TaskService's canonical terminal-status set. A non-terminal `created` state no longer implicitly clears visible progress. A regression test was added for terminal-state classification; local tests/analyzer/formatter/Desktop E2E remain NOT RUN. This is a state-display correction, not real Desktop acceptance. See `docs/history/VALIDATION_LOG.md`.

Commits: `bd8ea8e84fb8b587a802a5767295d0d956236d17`, `18c4506263c0ed0c084703fab517817f476e1efe`, `8cfe20377e293f76778a7b08b8266ac338121c33`.

---
## 2026-10-17 — Workspace visibility idle polling backoff (IMPLEMENTED; NOT VALIDATED)

Workspace Visibility polling now uses one-shot scheduling instead of a fixed periodic timer. Empty/no-pending challenge results back off from 750 ms to a 5-second cap; a pending challenge restores the fast interval. This reduces repeated idle requests and avoids overlapping timer ticks while an async check is still running. A widget regression test was added but has not been run. This does not establish Desktop E2E acceptance or replace Task terminal-state ownership. See `docs/history/VALIDATION_LOG.md`.

Commits: `e20278e3d78e64d4110974af81f10b733005a250`, `2ee69c7144fe1d2e5f80d4093a10a2e17b3c88d7`.

---

## 2026-10-17 — Desktop task polling cancellation lifecycle (IMPLEMENTED; NOT VALIDATED)

Desktop TaskService now accepts an explicit cancellation token. After Backend confirms task cancellation, the UI signals the token and the polling loop stops scheduling further status requests once any in-flight request settles. Cancellation/timeout/failure outcomes are distinguished in the task snackbar. Regression tests were added for pre-cancelled and in-flight polling cancellation, but tests/analyzer/formatter/Desktop E2E have NOT RUN. This does not resolve all polling ownership or status-contract issues; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

Relevant commits: `7d5d6b47f58e9839e6e891f55f35ba4e77247e64`, `f61e0ddfda6e8b2d348e35a28c52a811265e4b62`, `93322255b28582053c3e9f7e30d19c037ebf2ace`.

---

## 2026-10-17 — Provider Runtime focused tests PASS

Developer-supplied local result: 22 focused tests passed for Provider Definition API lifecycle, runtime factory, dynamic ProviderManager synchronization, and ProviderBridge. This is not full Backend regression or real Desktop E2E evidence. Phase 25.7 remains open until the existing unprefixed PROJECT Desktop acceptance contract is completed locally.

---

## 2026-10-17 — Provider Runtime CRUD test coverage (NOT VALIDATED)

The definition-driven runtime implementation is present on `main`; a source audit found that the Provider Definition API test harness detached its tested registry from the container used by CRUD synchronization. The test now wires an isolated registry and ProviderManager together and asserts runtime adapter lifecycle behavior. Production code unchanged. Local validation pending; no PASS claimed. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-17 — Project execution application recovery validation (PASS; module scope)

User-local validation passed for the output-contract boundary test (`Ran 1 test`, `OK`) and `tests.test_project_execution_application` (`Ran 17 tests in 0.451s`, `OK`). Production verifier logging now allows recovered, authoritatively present effects to pass artifact verification without duplicate execution; absent effects use the existing retry policy; ambiguous effects remain blocked. This is not a full backend-suite pass. See `docs/history/VALIDATION_LOG.md`.

Relevant commits: `0331e18eab03af65f8c1557399243d66d4ec92ff`, `b0e502cf7824cf5bd7b0e8572f4ad898c63f7c77`.

---

## 2026-10-17 — ADR-049 initial capability matrix baseline (BLOCKED / NOT ACCEPTED)

The product target remains Linux, Windows, macOS and arbitrary filesystem/deployment, with external editing permitted. No exact environment has yet been promoted by evidence. Existing-target digest-conditioned replacement is disabled by default on all unverified local, network/shared, virtualized/container, and unclassified targets; report `UNSUPPORTED_ATOMIC_CAS` instead of fallback. New-file no-replace remains separate. Runtime unchanged; tests/validation NOT RUN. See ADR-049 and Issue #311.

---

## 2026-10-17 — ADR-049 operating boundary (BLOCKED / NOT ACCEPTED)

Existing product requirements retain Linux, Windows, macOS, arbitrary filesystem/deployment compatibility, and external Workspace editing. The safe consequence is **not** to promise universal expected-content CAS. Existing-target replacement stays fail-closed unless a specific target/environment has a proven atomic expected-prior-state primitive covering its competing writers; unknown/unproven targets return `UNSUPPORTED_ATOMIC_CAS`. No hash-then-replace, advisory-lock, staging, or read-back fallback. The supported deployment matrix and per-entry evidence remain outstanding. Runtime unchanged; tests/validation NOT RUN. See Issue #311 and ADR-049.

---

## 2026-10-17 — Current blocker: CAS guarantee boundary needs product-owner decision

ADR-049 remains BLOCKED / NOT ACCEPTED. The source audit found WorkspaceManager lifecycle/config writes, mutating command subprocesses, Flutter/Dart processes, IDE/Computer Use, and external editors can bypass FileSystemManager coordination. A provider-level CAS operation cannot guard direct local writes to the same files.

**Next step:** resolve the explicit guarantee-boundary decision tracked in [Issue #311](https://github.com/MiladShzDev/workflow/issues/311). No runtime CAS implementation or validation is authorized/claimed until that decision and supported deployment matrix are established. Existing-target replacement remains fail-closed.

---
## 2026-10-17 — CAS feasibility: writer-boundary audit remains blocking

The latest bounded source audit confirms canonical file Actions use FileSystemManager, but Workspace lifecycle/configuration, `touch`/`mkdir` commands, Flutter/Dart child processes, and IDE/Computer Use GUI editing can write outside that boundary. Artifact read-back is not concurrency control. See ADR-049 and Validation Log. Existing-target replacement remains fail-closed; no runtime change or validation PASS is claimed. Next gate: define whether expected-state CAS is guaranteed only for a separately managed/mediated target or is required despite arbitrary direct external edits; the latter cannot be guaranteed by the current architecture.

---
## 2026-10-17 — Backend platform evidence review (BLOCKED / NOT ACCEPTED)

Repository CI config currently identifies Ubuntu 22.04 / Python 3.12 for backend CI and macOS 14 for desktop CI; these are CI runners, not a declared production backend support matrix. No inspected deployment/container configuration or specialized conditional replacement dependency establishes the supported Workspace filesystem set. No runtime code changed. Existing-file replacement remains fail-closed pending an explicit deployment OS/filesystem matrix and proven per-target conditional semantics, or an approved architecture controlling all writers. Static review only; tests and runtime validation NOT RUN.

---

## 2026-10-17 — Workspace conditional replacement platform capability research (BLOCKED / NOT ACCEPTED)

A focused review of documented Linux `renameat2`, macOS `renamex_np`, and Windows `ReplaceFileW` APIs did not establish a native operation that atomically replaces a file only when its current content SHA-256 matches an expected value. The repository also does not declare a backend OS/filesystem support matrix. No runtime code changed; replacement of existing files remains fail-closed. Next step: define the supported backend platform/filesystem matrix and prove a suitable primitive per target, or approve a writer-isolation/broker design that contains all writers. API references and review evidence are in ADR-049 and the latest Migration Register entry. No tests or runtime validation were run.

---

## 2026-10-17 — Workspace replacement blocker refined (BLOCKED / NOT ACCEPTED)

Static source review found command/process mutation paths that bypass `FileSystemManager`: `CommandAction` allows `touch`/`mkdir`, and `ProcessAction` launches `flutter`/`dart` inside the Workspace. A lock scoped to `FileSystemManager` cannot guarantee protection against these writers. Existing-target replacement therefore remains fail-closed. Next prerequisite: choose and document either a genuinely atomic conditional filesystem primitive for each supported platform, or an architectural isolation/broker boundary that contains all writers, including subprocesses. See ADR-049 and the latest Migration Register entry. Tests and runtime validation were NOT RUN.

---

## 2026-10-16 — Live branch capability audit refresh (NOT VALIDATED)

Live metadata reconfirmed PR #298, #302 and #305 are OPEN / DRAFT / `merged=false`; #302 remains stacked on `fix/semantic-admission-verification-operations`. The current Migration Register now records refreshed branch compares, contract findings, and explicit closure decisions. Scoped capabilities already present on main were not duplicated. Broad divergent execution-response and SSE branches were not merged wholesale.

Next implementation priority before new feature work: design ownership- and prior-state-fingerprint-aware Workspace publication/reconciliation, then wire verified production and generic output through the existing ArtifactManager only after exact Workspace read-back. Do not implement blind rollback or introduce a second execution/artifact authority. Current status remains PARTIAL / NOT VALIDATED / NOT ACCEPTED.

No runtime code was changed in this documentation batch. No PR was closed; no branch ref was deleted.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Terminal semantic-admission fallback is now bounded (PARTIAL / NOT VALIDATED)

For a terminal SSE capture with no extractable semantic network payload, Desktop now allows three consecutive one-second samples for a fresh valid DOM/body fallback. Missing/rejected candidates then fail with a deterministic semantic payload reason rather than the generic 60-second timeout. Incomplete streams and valid fallbacks do not trigger failure; the 1 MiB capture cap is unchanged. ADR-048 records the decision.

Regression tests were added but NOT RUN. This is not real Desktop E2E acceptance. PR #302 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED for broader lifecycle/freshness/recovery integration and Desktop acceptance.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Open PR contract reconciliation (NOT VALIDATED)

PR #298's scoped execution-intent handoff, scheduler checkpoint/resume, and path/content matching behavior are already on main; raw exception feedback from the branch was not copied because the main implementation uses privacy-safe exception-type feedback. PR #305's capability alias routing, Markdown/plain-text generation, output-format contract, and generic executor format/read-back checks are already on main. PR #302's bounded pre-activation cancellation is now implemented with regression coverage, but tests remain NOT RUN. Adaptive SSE capture and the remaining coupled Desktop lifecycle work remain unaccepted.

All three PRs remain OPEN / PARTIALLY MIGRATED / UNRESOLVED. The Migration Register records current branch evidence and follow-up gaps. No branch ref was deleted.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Desktop Bridge pre-activation cancellation (PARTIAL / NOT VALIDATED)

The Desktop Bridge now accepts bounded, one-shot cancellation tombstones for a request ID when cancellation arrives before `send` activation. The marker is consumed before controller lookup or asynchronous work, preventing a queued-cancelled prompt from being submitted. ADR-047 and the Request Lifecycle/Desktop Bridge contracts define this behavior.

Regression coverage was added but NOT RUN. This is a narrow partial port from PR #302, not proof that an already active Provider interaction is interrupted and not Phase 25.7 acceptance evidence. PR #302 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — ArtifactManager owns registered-format validation (PARTIAL / NOT VALIDATED)

Registered-format checks now live in `ArtifactManager.register`. Known text extensions are validated from actual Workspace read-back and their byte-size/SHA-256 metadata is checked before a registry record is stored. Direct `ProjectLifecycleComposer.register_artifact` calls inherit the same checks. `SoftwareFactoryArtifactBoundary` delegates to ArtifactManager, avoiding duplicate validators. Binary artifact registration fails closed; unknown extensions remain a compatibility path, not proof of format validity. ADR-046 records this boundary.

Still incomplete: Workspace mutation, read-back and registration are not one transaction; failure can leave a changed file without registered metadata. Production provider-task execution and generic TaskOutputContractExecutor do not yet automatically register verified output. Concurrency-safe expected-prior-state protection and rollback/reconciliation remain required. PR #305 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Generic-composition artifact read-back added (PARTIAL / NOT VALIDATED)

The generic-composition `TaskOutputContractExecutor` now validates registered text-format candidates before canonical Action execution and verifies exact Workspace read-back content, byte size, SHA-256 and format after Action success. Registered formats require a `FileSystemManager` bound to the same `WorkspaceManager` as `ActionExecutor`; `GenericProjectExecutionComposition` wires this dependency. Unknown legacy source extensions retain their existing path; binary artifact production fails closed.

This does not complete artifact production. Read-back failure may happen after Workspace mutation; concurrency-safe prior-state protection/rollback and verified `ArtifactManager` registration are still missing. The production provider-task path is not yet connected to register its verified read-back with `ArtifactManager`; direct `ProjectLifecycleComposer.register_artifact` now inherits format validation from the shared `ArtifactManager.register` boundary. PR #305 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED. Batch/phase mapping is unresolved because the source branch's Batch 25.8 label conflicts with main's existing Desktop UX/observability Batch 25.8.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Contract-driven branch reconciliation (NOT VALIDATED)

Canonical Action Protocol, Request Lifecycle, Provider Contract and generic planning contracts were compared with the current code and relevant branches. Main already contains the strict ExecutionEngine ActionResult/request-identity failure boundary, Desktop ProviderService queue/status identity validation, Persian file-content conversion, provider failure-reason preservation, and JSON-only planning. Added the missing English natural-language literal-content regression to `backend/tests/test_coding_task_decomposer.py`; no older branch runtime implementation was transplanted.

The narrow scopes of `fix/execution-response-success-contract`, `fix/provider-request-identity-contract`, `fix/intent-converter-persian-file-content`, and `fix/mpa05-literal-file-content-routing` are complete/superseded on main; see the Migration Register for exact evidence. Several other branches have zero commits ahead of main. The broader divergent refs `fix/execution-response-contract-2026-10-15` and `fix/execution-response-envelope-regression-2026-10-16` remain unresolved as whole refs. PRs #298/#302/#305 remain open because their complete cross-layer scopes are not yet reconciled. No PR was closed and no remote branch ref was deleted.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #305 artifact-production capability partially ported (phase label unresolved; NOT VALIDATED)

The production provider-task path now validates registered text artifact formats before canonical Action execution and verifies exact Workspace read-back content, byte size, SHA-256, and format using the shared `FileSystemManager`. `TaskOutputContract` supports an optional explicit `format_id`, propagated through provider-planning prompt/schema normalization. The separate `SoftwareFactoryArtifactBoundary` also validates known registered text formats against the actual Workspace file before `ArtifactManager` registration and preserves pre-existing registry records on metadata mismatch. Regression coverage is added but NOT RUN.

Status: PARTIAL / NOT VALIDATED / NOT ACCEPTED. Missing: safe transaction semantics and concurrency-aware prior-state protection, rollback/reconciliation after post-mutation verification failure, production wiring from verified read-back to `SoftwareFactoryArtifactBoundary`, format validation for direct `ProjectLifecycleComposer.register_artifact` calls, and equivalent checks in generic-composition `TaskOutputContractExecutor`. PR #305 remains OPEN; its source labels the artifact capability Batch 25.8, while canonical main uses Batch 25.8 for Desktop UX/observability. Resolve this phase-label conflict without replacing the existing canonical definition; the migration register records this as an explicit next batch. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).

---

## Branch migration status — 2026-10-16 (NOT VALIDATED)

- PR #308 merged test-only workspace visibility verifier regression coverage at `8cf8b336a2ea5c088cfe2ce54917831fc423485e`. Source branch ref remains; branch deletion is unavailable through the connector.
- Audit baseline: `main` `8cf8b336a2ea5c088cfe2ce54917831fc423485e`. PRs #298, #302 and #305 remain open with unresolved cross-layer scope. Compare counts: #298 207 ahead / 468 behind (37 files); #302 593 / 468 (51 files); #305 369 / 468 (65 files). These are history divergence metrics, not feature-completion metrics.
- Tests and validation commands NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Branch migration status — 2026-10-16 (NOT VALIDATED)

- Audited against `main` `70150d41094eb4902be83e2787c373358cb64785`.
- #307 is closed/merged; only its isolated WebKit process-recovery slice was transferred from #302.
- #298, #302 and #305 remain open because full feature scope is not yet reconciled. Current history comparison: #298 207 ahead / 463 behind (37 files), #302 593 / 463 (51 files), #305 369 / 463 (65 files). These counts are not feature-completion metrics.
- No further independent safe runtime slice was proven in this pass. Validation was not run; Phase 25.7 OPEN / NOT ACCEPTED, Phase 26 BLOCKED, Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Full live PR recheck and migration decision (no new code port)

- Re-read the canonical rules, root project context, and migration register from `main`. Live blob SHAs at inspection: rules `1bb0d39a04185b77b678b74cf1c6b26ba7dc0ba2`; root context `8dead9fe4aab4496f8201e8a7a2e2a8ee7ed4ee8`; migration register `4b0e93ddf084edd1cde7a0b6c618939ec54ba85d`.
- Re-fetched PR metadata for #298, #299, #300, #301, #302, #304, and #305. All seven remain OPEN / Draft / NOT MERGED. Current head SHA and base:
  - #298: `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`, base `main`, mergeable=false.
  - #299: `1d378bb4c699c5d94c5be7c15fd3705731ff8816`, base `fix/existing-workspace-task-admission`, mergeable=false.
  - #300: `18da74cae6436f1a354657f6683b8abc7e91a390`, base `fix/existing-workspace-task-admission`, mergeable=false.
  - #301: `d143a5f8dcb175b663663cf112fdc4e38510d9da`, base `fix/semantic-admission-verification-operations`, mergeable=true.
  - #302: `b37533d2c4a7930f6d138ddc7c150f63105609d7`, base `fix/semantic-admission-verification-operations`, mergeable=true.
  - #304: `a8d20e0de93765b55f1e00a144659ac84ed1549d`, base `main`, mergeable=false.
  - #305: `0a24773588e9f27931ad4626ae06b675a9392592`, base `main`, mergeable=false.
- GitHub's current open-PR search returned these same seven PRs; no additional open PR appeared in that search. Mergeability is metadata only and is not acceptance evidence.
- Compared each source head against current `main`. No new bounded code port was justified: #298/#299/#300/#302 remain entangled with execution admission, task lifecycle, cancellation, semantic freshness/correlation, and Workspace verification; #301's 256 KiB proposal remains below main's 1 MiB capture bound and its diagnostic source depends on capture semantics; #304's contract/docs must not be duplicated; #305's artifact capability registry, output format contract, Action binding, secure read-back, metadata/rollback and production executor form one cohesive multi-file batch. No tests or runtime validation were executed.
- No source PR was merged/closed, no source branch was deleted, and no new branch was created. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.
- Validation restrictions honored: no tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. This checkpoint is a static repository/PR review, not a PASS or acceptance result.

---

## 2026-10-16 — PR #301/#304 live recheck (no new code port)

- Latest branch migration review found no additional safe code delta in PR #301; main's bounded 1 MiB SSE capture remains preferable to the PR's 256 KiB cap. PR #304's Phase 28 planning contract is already registered on main. No tests or validation commands were run; no acceptance status changed. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

---

## 2026-10-16 — PR #300 / #302 follow-up

- PR #300 semantic NLU and PR #302 workspace scan endpoint match main. Main's visibility verifier keeps stricter duplicate-path rejection; main's task API keeps terminal-request guards. WebView native exception detail logging remains deferred because safe diagnostic content is unproven. No code ported; static review only. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #305 artifact production seam follow-up

- Provider alias/routing behavior is already present on main. The PR's global fenced-block unwrapping is less safe for literal Markdown/text examples; current main behavior is retained.
- Artifact registry, format-aware output contract, Action execution, Workspace read-back and artifact metadata/rollback require cohesive integration and validation; no partial port was made. Static review only. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298 explicit-provider fallback review

- PR #298 proposes direct execution of admitted StructuredIntent operations and fallback to an explicitly selected provider after local semantic-resolution errors. These changes need a cohesive admission/execution contract and careful review of Action validation, workspace boundaries and diagnostic redaction; no partial hunk was transferred.
- Static review only; no validation run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298/#299/#305 dependency-boundary review

- PR #299 Workspace refresh behavior is already present on main. Remaining PR #298/#305 production and artifact-capability differences cross execution admission, durable operation reconciliation, verification, output contracts, secure Workspace read-back and rollback; no independent safe hunk was identified.
- No code transfer or validation run occurred. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — Residual review of PRs #298, #300 and #301

- Remaining selected executor, scheduler, semantic conversion/resolution and task-runner candidates were compared with their source refs; inspected files are already identical to main. PR #301's smaller capture cap remains rejected, and native exception-detail logging was not transplanted because sensitive-content exclusion is not established.
- No code transfer or validation run occurred. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — Branch migration checkpoint: PR #302 / #304

- PR #302 remaining lifecycle/security/UI-evidence patches were reviewed against main; no additional isolated safe code change was found. PR #304 Phase 28 registration is already represented in the repository.
- No validation commands were run and no acceptance status changed. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 remaining capture review checkpoint

Remaining semantic fallback/capture changes are coupled to request-generation, cancellation, freshness, and semantic-admission lifecycle; no safe isolated code hunk was established. Main retains its 1 MiB capture limit and explicit [DONE] completion handling. No tests or validation commands run. Phase gates unchanged. See docs/history/BRANCH_MIGRATION_REGISTER.md.

## 2026-10-16 — PR #305 provider/artifact review checkpoint

Selected PR source files for action logging, project execution loop, semantic conversion, and task runner are already identical to main; capability aliases are already present. Planning retry/documentation-intent changes and Phase 25.8 artifact registry remain deferred because they change coupled contracts, and source retry feedback includes raw validation error content. No code or validation evidence added. See `docs/history/BRANCH_MIGRATION_REGISTER.md`; phase gates unchanged.

## 2026-10-16 — PR #302 workspace-verification review checkpoint

Main retains stricter validation than the PR source for duplicate normalized expected paths and terminal-request guards on visibility-evidence endpoints. These protections were not replaced by source behavior. Execution-engine changes remain deferred; workspace service/UI files reviewed here are already identical. No code or validation evidence added. See `docs/history/BRANCH_MIGRATION_REGISTER.md`; phase gates unchanged.

## 2026-10-16 — PR #302 cancellation-race review checkpoint

The source's early-cancellation support, bounded pending cancellation registry, and WebView-side cancellation signal interact with request lifecycle and controller identity. They were not ported without race/lifecycle evidence. Adaptive SSE changes remain deferred. No code or validation evidence added; phase gates unchanged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 application-intent review checkpoint

The PR's `application_intent_integration.py` changes couple semantic admission, existing-workspace routing, verification metadata, and filesystem action mapping. No portion was transferred because static review without the permitted validation evidence was insufficient to establish safe compatibility. No code or validation evidence added; phase gates unchanged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 WebKit recovery review checkpoint

WebKit process-termination recovery changes span the widget, manager, provider runtime, and tests, so they were not partially ported without sufficient lifecycle evidence. The bridge-server reason-string delta was also deferred pending compatibility evidence. No code or validation evidence added. See `docs/history/BRANCH_MIGRATION_REGISTER.md`; phase gates unchanged.

## 2026-10-16 — PR #302 UI/TaskRunner reconciliation checkpoint

The Desktop workspace refresh and Backend TaskRunner deltas were reviewed against live source and main. Workspace Explorer and WorkspaceService are identical; the main.dart refresh difference and TaskRunner lifecycle/semantic-admission changes need a more bounded contract before transfer. No code was ported in this pass and no validation commands were run. See `docs/history/BRANCH_MIGRATION_REGISTER.md`; phase gates unchanged.

## 2026-10-16 — PR #302 bounded SSE review checkpoint

PR #302 remains open/draft/unmerged. Current main already contains terminal task-status compatibility and bounded SSE completion for explicit `[DONE]`; adaptive 1–8 MiB capture and broader end-turn/status heuristics were not transferred due to capture-bound and request-scoped terminal-evidence risks. See `docs/history/BRANCH_MIGRATION_REGISTER.md`. No validation commands were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Phase 28 — Product Capability Correctness, Request Fidelity & Project Creation Acceptance

**Status: RESERVED / NOT ACTIVE.** Tracking issue: [#303](https://github.com/MiladShzDev/workflow/issues/303). Contract: `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md`. Definition: `docs/history/PHASE28_PRODUCT_CAPABILITY_CORRECTNESS_DEFINITION_2026-10-14.md`.

This is planning-only. It defines evidence-based coverage for supported request classes, project creation/modification, artifact read-back, durable lifecycle, failure/security behavior and independent Desktop visibility. It does not claim general correctness or replace Phase 25.7 acceptance. Activation remains gated on Phase 25 accepted and merged, Phase 26 complete, and Phase 27 complete.

---

## 2026-10-16 — Workspace visibility verification transferred (validation pending)

- PR #302 Workspace Visibility Verification is now wired across Backend verifier/API/ExecutionEngine and Desktop WorkspaceService/Workspace Explorer/main request lifecycle. It requires request-correlated rendered-row evidence for every expected path and fails closed after a 25-second timeout; exact file-content read-back remains independent.
- Regression tests were added but not run. The implementation is PORTED — NOT VALIDATED; local backend/Flutter tests, formatter/analyzer and real Desktop E2E remain pending. The full file/commit ledger and known gaps are in `docs/history/BRANCH_MIGRATION_REGISTER.md`.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — Atomic no-replace move where supported (tests NOT RUN)

- Branch migration ledger: `docs/history/BRANCH_MIGRATION_REGISTER.md` records source PRs, transferred components, commit provenance, validation state, known gaps and next steps.

- `FileSystemManager.move_file` now uses Linux `renameat2(RENAME_NOREPLACE)` through libc when available, making the destination collision check atomic for files and directories on supporting filesystems.
- If the primitive is absent or the filesystem reports it unsupported, the implementation falls back to a descriptor-relative destination check followed by rename. That fallback preserves ordinary collision rejection but does not eliminate a concurrent destination-creation race.
- Added a regression test for the fallback path in addition to existing file/directory collision tests. Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN; validation remains pending.

## 2026-10-16 — Atomic write-file replacement (tests NOT RUN)

- `FileSystemManager.write_text` now stages replacement content in a same-directory temporary file, flushes and fsyncs it, then atomically replaces the destination. A failed write leaves an existing target untouched and removes the temporary name.
- Existing regular-file permission bits are preserved when replacing content; symlink targets are rejected and non-regular targets fail closed.
- Added regression coverage for fsync failure preserving original content and for preserving existing file mode. Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN; validation remains pending.

## 2026-10-16 — Atomic create-file cleanup and permissions (tests NOT RUN)

- `FileSystemManager.create_file` writes to a same-directory temporary file and publishes it only after flush/fsync; hard-link publication preserves exclusive-create behavior. Cleanup removes the temporary name when writing or publication fails.
- Restored the usual `0o644`-subject-to-umask creation mode for the temporary inode so the final hard-linked file does not unintentionally become owner-only.
- Added a regression test for publication-link failure cleanup and clarified the contract. Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN; validation remains pending.

## 2026-10-16 — ActionValidator create_file content contract aligned (tests NOT RUN)

- ActionValidator rejects missing or null create_file.content before execution, matching CreateFileAction; explicit empty-string content remains valid.
- Added regression cases for missing and null content and clarified the requirement in docs/protocols/ACTION_PROTOCOL.md.
- Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN. Validation is pending. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — Narrow Markdown/plain-text artifact extraction slice transferred to main (tests NOT RUN)

- Applied only the artifact-generation changes needed for `.md` and `.txt` provider outputs; no PR or branch was merged or closed.
- `.md` requests now receive a document-specific prompt; `.txt` requests receive a plain-text prompt. Extraction receives the requested path and original task, strips preface before a Markdown heading, validates requested heading/bullet structure, and rejects known refusal/error text for plain text.
- Added focused regression tests while preserving existing main-branch tests. These tests are NOT RUN.
- The canonical `create_file` Action and existing ActionProtocol/ActionValidator/ActionExecutor boundary remain in place.
- No tests, analyzer, formatter, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-15 — Targeted provider capability-alias slice transferred to main (tests NOT RUN)

- Applied a narrow, cohesive slice from PR #305 directly to `main`; no branch or PR was merged or closed.
- Added immutable alias mapping `code-generation → coding` and `matching_capability_confidence` in `backend/agent/providers/capabilities.py`. Routing now compares canonicalized capability IDs while leaving provider-declared metadata unchanged.
- Added focused regression cases in `backend/tests/test_provider_routing.py` for both alias directions and a negative case ensuring `code-execution` does not satisfy a `coding` requirement.
- Files changed: `backend/agent/providers/capabilities.py`, `backend/agent/providers/routing.py`, `backend/tests/test_provider_routing.py`. This is only the provider-routing alias slice; PR #305's artifact-generation changes were NOT transferred in this step because the execution call sites and current-main behavior need a separate end-to-end source review.
- Commits created directly on `main`: `c1b3a7d279327cd6d32c670f3f31110652343e5e`, `df0b7b55a684e02472da47f666d6df5f8c02193c`, `5951270b123c0326cf8417beb866bf5ed278478a`.
- Tests, analyzer, formatter, build and Desktop E2E were NOT RUN by instruction. The added tests are unexecuted and provide no validation result. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; Phase 28 remains RESERVED / NOT ACTIVE.

---

## 2026-10-15 — Refreshed branch consolidation audit (no merge)

- At the audit snapshot before documentation refresh commits, `main` was `47c9ac652429ce71f83a3a2612f7dd0fb8804087`; PR #305 was diverged (369 ahead / 102 behind; merge base `e7b21f2c3861d96d501c3af6f8fcbf13b2c8f252`) and GitHub reports `mergeable=false`; do not merge wholesale.
- #305 includes #298 ancestry, but sibling branches have unique deltas by ancestry comparison: #299 6 commits, #300 27, #301 29, #302 517 relative to #305. These numbers do not replace code/content review.
- Preserve #299 UI refresh, #300 semantic verification diagnostics, #302 adaptive SSE/fallback/visibility verification, and #304's Phase 28 acceptance contract until each unique slice is reconciled. #301's 256 KiB limit is stale versus the 1 MiB cap documented for current `main`.
- No PR merged/closed. Structural review only; tests/analyzers/formatters/Desktop E2E not run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 blocked; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-15 — Branch consolidation audit (structural only)

- PR #305 is the newest cumulative candidate built on PR #298, but GitHub reports it non-mergeable against current `main` (369 commits ahead, 98 behind). It contains provider-capability routing and extension-aware artifact-generation changes.
- Sibling PRs #299 (Workspace UI refresh), #300 (semantic verification admission), and #302 (SSE capture/fallback diagnostics) contain distinct work. Bounded slices already ported to `main` do not mean the full PRs are redundant.
- PR #301's 256 KiB SSE limit is stale against the current 1 MiB limit. PR #304 is a separate documentation-only Phase 28 proposal and is non-mergeable as-is.
- No PR was merged or closed; no tests/analyzers/formatters/Desktop E2E were run. Continue by reconciling PR #305's unique slice against current `main`; Phase 25.7 remains OPEN / NOT ACCEPTED and Phase 26 remains blocked.

---

## 2026-10-11 — Phase 25.7 — latest macOS installer failure evidence (NOT ACCEPTED)
- Developer run reports `script_chars=22953` and `FWFEvaluateJavaScriptError`; the immediate follow-up JavaScript diagnostic succeeds, but `installerEntered=false`, `probePresent=false`, and probe records remain `0`. This confirms the bridge can still execute the small diagnostic after the installer failure; it does not establish whether the cause is script syntax, WebKit evaluation limits, or another evaluation failure.
- The request text used `PROJECT_EE_OK`, which does not match the acceptance contract `PROJECT_E2E_OK`. No successful response or Workspace file read-back was shown. HTTP `POST /send` status 200 is not E2E acceptance evidence.
- No production-code change is justified by this log alone. Next diagnostic must isolate the generated installer failure without relying on CSP-blocked `eval`/`new Function`; then rerun on macOS with the exact acceptance contents and read back both files.
- Local validation was not run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 — installer-size diagnostic added (remote edit; local validation pending)
- Source commit `d07cc35f634ea20793915da9000ac94e65c7a1ab` adds the generated installer character count to the bounded WebView install error log. It is diagnostic instrumentation only; no root cause or fix is established.
- Runtime evidence still shows `FWFEvaluateJavaScriptError`, `installerEntered=false`, no installer metadata, and zero probe records. Local format/analyze/tests and real macOS Desktop E2E have not run after this edit.
- Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

- Repository inspection at PR head `94d13f2fcf7953029b6722b940f7549a960f5276` found a mismatch: this context and validation log describe a guarded installer wrapper that returns bounded parse/evaluation errors, but the current `desktop/lib/services/webview_bridge_service.dart` still directly evaluates `installerScript` with `runJavaScriptReturningResult(installerScript)`. The claimed wrapper is therefore not present in the inspected source at this branch head.
- The current installer also contains existing stage markers, but the supplied macOS evidence still reports `installerEntered=false`, no install error metadata, and zero records. This remains consistent with a failure before the first JavaScript statement, but does not identify the cause.
- No production code fix is claimed in this update. Do not treat Node/static parsing, old 35/35 tests, analyzer output, or CI as proof of WebKit runtime success. The container has no repository checkout and cannot run macOS Flutter/WebKit, so local format/analyze/tests and real Desktop E2E remain required on the developer Mac.
- Next: reconcile the source implementation with the intended diagnostic design, validate locally, then run the exact acceptance request and read back both workspace files. Required content: `README.md` = `Batch 25.7 acceptance artifact.`; `acceptance.txt` = `PROJECT_E2E_OK`. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up — bounded probe-install diagnostics

- The latest local focused Flutter test run passed all 35 semantic extraction tests, but the real macOS run still fails: the basic JS smoke check passes, separate network-probe installation throws PlatformException, diagnostics remain at zero records, and the Flutter device disconnects.
- Added one-attempt-per-controller behavior and bounded error detail logging (up to 240 characters without page content) to help identify the exact WebKit error. This latest source change has not yet been locally formatted or tested.
- The task text in the latest run used `PROJECT_EE_OK`, which differs from the required acceptance content `PROJECT_E2E_OK`; any later acceptance run must use the exact required string. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 stays open/draft/unmerged; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up — isolate WebView network probe installation

- The latest local run showed the basic JavaScript smoke check passing while the response snapshot evaluation failed and network-probe diagnostics reported zero records. Backend semantic admission rejected the provider response.
- The Fetch/XHR probe installation now runs separately before the DOM snapshot, so snapshot failure no longer necessarily prevents probe installation. This is a diagnostic isolation step, not a confirmed root-cause fix.
- Local formatting, focused Flutter tests, and real macOS Desktop E2E are pending. PR #295 remains open/draft/unmerged; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up — isolate WebView network probe installation

- The latest local run showed the basic JavaScript smoke check passing while the response snapshot evaluation failed and network-probe diagnostics reported zero records. Backend semantic admission rejected the provider response.
- The Fetch/XHR probe installation now runs separately before the DOM snapshot, so snapshot failure no longer necessarily prevents probe installation. This is a diagnostic isolation step, not a confirmed root-cause fix.
- Local formatting, focused Flutter tests, and real macOS Desktop E2E are pending. PR #295 remains open/draft/unmerged; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.
## 2026-10-10 — Phase 25.7 follow-up — bounded WebView snapshot traversal

- Reduced ChatGPT response snapshot work from repeated full-DOM scans to bounded selector-first candidate extraction. The change targets repeated WebKit JavaScript evaluation failures logged before network probe records appeared.
- Validation remains pending on the developer Mac: format Dart, run the focused Flutter test, and rerun the real Desktop E2E. This source change is not acceptance evidence.
- PR #295 remains open/draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up — compact SSE capture / validation pending

- The WebView Fetch probe now keeps relevant assistant-content/status/end-turn SSE patch lines and stops on a recognized terminal patch, rather than passing a raw tail that may omit the initial patch needed for reconstruction.
- The 64 KiB WebKit bridge bound remains. Dart formatting, focused Flutter tests, and real macOS Desktop E2E have not run remotely; no success is claimed.
- PR #295 remains open/draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## Current Phase 25.7 follow-up — 2026-10-10

- The existing ChatGPT SSE extractor now replays nested patch arrays in order even when the outer patch envelope uses replace, for both semantic admission and planning/execution response extraction.
- Regression coverage has been added for the envelope shape. Local Dart formatting, focused Flutter tests, and real macOS Desktop E2E are pending; this is not acceptance evidence.
- PR #295 remains open/draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

# Canonical Current State — 2026-10-08

## 2026-10-10 — Phase 25.7 — Provider SSE capture diagnosis

- Current code inspection confirms ChatGPT SSE is captured directly from the WebView Fetch response at /backend-api/f/conversation; FastAPI's project and internal event routes do not produce this provider stream.
- The Flutter-side probe stops reading the cloned stream at 64 chunks or 256 KiB, and returns a 64 KiB tail through the WebKit bridge. The local log's 65,536-character snapshot with no terminal marker is consistent with incomplete capture but does not yet prove whether the provider emitted a terminal event after the probe stopped.
- No FastAPI change is justified by current evidence. Fresh local Desktop trace and real E2E remain required. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## Phase 25.7 — Current authoritative status

**Phase 25.7 is OPEN / NOT ACCEPTED. PR #295 is open, draft, and not merged.**

- Canonical branch: `phase25-batch25-7-real-desktop-e2e-acceptance-2026-10-05`
- Current branch head after documentation synchronization: `d1a786556d71a96b71fd6ac8b38cdf3615bd5d15`
- Last implementation fix commit: `6ad5e0d374fdadaf67145d565e0ec18e8ef5a093`
- PR #295: open, draft, mergeable, not merged.
- The latest implementation work has completed the currently identified planning/materialization/output-binding composition slices, including structured Architecture Plan and durable Documentation Intent round-trip.
- A concrete composition defect found during developer-machine testing was the missing `_ProjectTaskDispatcher._logger`; the canonical branch was fixed with a minimal class logger declaration in commit `6ad5e0d374fdadaf67145d565e0ec18e8ef5a093`.
- The focused composition suite had previously produced **4 failed / 2 passed** on the pre-fix local checkout because of that missing logger. The post-fix suite has **not yet been re-run locally**, so no post-fix PASS is claimed.
- Real developer-machine Desktop E2E has **not yet been executed/recorded**. Therefore AC-1 through AC-13 are not accepted and Phase 25 remains open.
- Checkpoint/resume, exactly-once/duplicate-execution, provider-isolation and domain-independence still require acceptance evidence through the defined production composition; implementation/test coverage is not treated as acceptance evidence without local execution.
- GitHub Actions is informational only; local developer-machine evidence is authoritative.
- **Phase 26 remains undefined until Phase 25 is fully closed.**

### Remaining bounded work

1. Re-run the focused post-fix backend composition/contract tests locally.
2. Run the required local compile/diff checks.
3. Execute the first real unprefixed natural-language PROJECT request through the real Desktop.
4. Capture the complete evidence record: request/intent/planning/materialization/routing/execution/checkpoint/resume/workspace/verification/terminal state/duplicate-safety/provider-isolation.
5. If the real E2E exposes a concrete composition defect, fix only that bounded defect and revalidate.
6. Update the Phase 25.7 validation record with actual developer-machine evidence.
7. Perform the final Phase 25 acceptance audit; only then convert/merge PR #295 and close Phase 25.

### Canonical execution boundary

`Desktop UI → Backend → Generic Intent Resolution → Provider Runtime/Contract → Provider-backed Planning → Durable Project Control Plane → Capability/Modality Routing → Existing ProjectExecutionLoop → TaskGraph scheduling → Provider task output → TaskOutputContract/Semantic Binding → ActionProtocol → ActionValidator → ActionExecutor → Workspace → Verification → Durable Batch Checkpoint/Resume → Completion`

No second scheduler, ProjectExecutionLoop, task executor, Workspace mutation authority, verifier, recovery engine, or lifecycle authority may be introduced.

---

## 2026-09-28 — Phase 25 Batch 25.8 Defined — Desktop Project-Orchestration UX & Lifecycle Observability

A fresh repository/code/UX audit after Phase 24.5 and the Phase 25 definition identified a bounded presentation gap: the backend now has generic Project intent/planning/materialization/routing/execution concepts, while the Desktop remains primarily task-oriented.

Batch 25.8 is now **DEFINED — READY TO IMPLEMENT**.

- Issue: #257
- Branch: `phase25-batch25-8-desktop-project-orchestration-ux`
- Definition: `docs/history/PHASE25_BATCH25_8_DEFINITION_2026-09-28.md`
- Presentation contract: `docs/desktop/PHASE25_BATCH25_8_PROJECT_ORCHESTRATION_UX_CONTRACT.md`
- ADR: ADR-044 in `docs/03_ARCHITECTURE_DECISIONS.md`
- Scope: Mission → Project → Plan/TaskGraph → Execution → Verification/Result presentation, provider/session observability, project-aware activity, adaptive/accessibility states and read-only presentation adapters.
- Boundary: Stable backend/API contracts → read-only presentation projection → Desktop screen models → design system → user interaction.
- No new ProjectExecutionLoop, scheduler, executor, verifier, recovery engine, Workspace mutation authority or provider authority.
- Local implementation validation has **not** yet been performed or claimed.

Phase 25 now contains Batches 25.1–25.8. Batch 25.8 is presentation-only and does not imply Phase 25 closure.

---

## 2026-09-28 — Canonical Current State — Phase 24.5.3.5

Phase 24 — **Project Revision Control Plane** remains active.

Current milestone: **Batch 24.5.3.5 — Durable Revision Activation Integration with Existing Execution Persistence / ProjectExecutionLoop — CLOSED** after developer-machine validation.

- Branch: `phase24-batch24-5-revision-verification-history-arbitrary-editing`
- Validated implementation/test head: `0518c67a7b311bf0fe632899f085b516bfd53282`
- Local validation: **115/115 PASS; compileall PASS; git diff --check PASS; git diff main...HEAD --check PASS**
- Integrated committed-revision activation with the existing durable execution-state persistence path.
- Exact project/workspace/plan/model/version/revision/lineage and operation binding are enforced.
- Exact activation retry is idempotent; conflicting pending activation and stale current-version activation fail closed.
- Pending activation recovery is covered across a fresh execution-state store instance.
- The existing `ProjectExecutionLoop` consumes the durable activation and remains the sole execution authority.
- No parallel scheduler, task executor, verification executor or workspace mutation authority was introduced.
- Unrelated pre-existing working-tree changes remain untouched.
- History: `docs/history/PHASE24_BATCH24_5_3_5_DURABLE_REVISION_ACTIVATION_EXECUTION_PERSISTENCE_DEFINITION_2026-09-28.md`

**Next bounded slice: Batch 24.5.3.6 — Revision Workspace Mutation / Reconciliation Integration.**

---

## 2026-09-28 — Canonical Current State — Phase 24.5.3.4

Phase 24 — **Project Revision Control Plane** remains active.

Current milestone: **Batch 24.5.3.4 — Committed Revision → Execution Orchestration Contract — CLOSED** after developer-machine validation.

- Branch: `phase24-batch24-5-revision-verification-history-arbitrary-editing`
- Validated implementation/test head: `6f0af6455a38171822eba878b2b75f95063a3051`
- Validation: **98/98 PASS; compileall PASS; git diff --check PASS; git diff main...HEAD --check PASS**
- Added the side-effect-free `ProjectRevisionExecutionOrchestrationBoundary`.
- COMMITTED revisions are accepted only against PAUSED execution state with exact project/workspace/plan/model/version/revision/lineage binding.
- The committed parent version must match the active execution version.
- Activation rebinds the existing execution state to the committed revision while preserving the existing execution lineage and execution model.
- `ProjectExecutionLoop` remains the sole execution authority; no new workspace mutation, task execution or verification authority was introduced.
- Unrelated pre-existing working-tree changes were preserved untouched.
- History: `docs/history/PHASE24_BATCH24_5_3_4_COMMITTED_REVISION_EXECUTION_ORCHESTRATION_DEFINITION_2026-09-28.md`

**Next bounded slice: Batch 24.5.3.5 — Durable Revision Activation Integration with Existing Execution Persistence / ProjectExecutionLoop.**
---

## 2026-09-28 — Batch 24.5.3.3 Closed — Durable Revision Commit + Persistent Audit History

Batch 24.5.3.3 is **CLOSED** after final developer-machine validation.

Implemented:
- durable VERIFIED → COMMITTED revision commit;
- persistent append-only revision history;
- exact history-entry binding to committed revision lineage;
- idempotent exact duplicate history retry and fail-closed conflicting duplicate handling;
- immutable version snapshot preservation and active-pointer ordering;
- stale current-version rejection;
- no workspace/filesystem mutation authority introduced.

Final local validation:
- **91/91 PASS**;
- compileall PASS;
- git diff checks PASS;
- unrelated pre-existing local working-tree changes preserved untouched.

Validated implementation head: `ed0357bb03cddf3928ed8346397db9a904845d4f`.

**Current Phase: Phase 24 — Project Revision Control Plane.**
**Current Batch: Batch 24.5 — Revision Verification, History & Arbitrary Editing Acceptance.**
**Next bounded slice: Batch 24.5.3.4 — Committed Revision → Execution Orchestration Contract.**

---

## 2026-09-28 — Batch 24.4 Closed — Transactional Revision & In-Execution Revision

Batch 24.4 is **CLOSED** after developer-machine validation, crash-recovery validation and final architecture audit.

Delivered:
- durable revision transaction across STAGED → APPLIED → VERIFIED → COMMITTED;
- previous active project version remains authoritative until commit;
- idempotent project-version commit with partial-commit recovery;
- durable pending revised-execution activation and restart recovery;
- revision execution lifecycle bound to a pre-existing durable PAUSED checkpoint;
- exact project_version / project_revision_id binding across execution persistence and resume;
- integration with existing TaskGraph reconciliation, replan and ProjectExecutionLoop authorities;
- selective task invalidation/replan composition without duplicate execution authority;
- filesystem directory fsync hardening for atomic state replacement.

Final local validation:
- **91/91 PASS**;
- compileall PASS;
- git diff checks PASS;
- unrelated local working-tree changes preserved untouched.

Crash-recovery evidence includes activation interruption recovery and partial commit retry/idempotency.

**Current Phase: Phase 24 — Project Revision Control Plane.**
**Current Batch: Batch 24.5 — Revision Verification, History & Arbitrary Editing Acceptance.**

---

## 2026-09-27 — Batch 24.2 Closed

Batch 24.2 — Project Dependency Graph & Impact Planning is **CLOSED** after developer-machine validation and documentation synchronization.

Implemented:
- independent ProjectDependencyGraph with canonical cross-layer relationships;
- deterministic traversal and project/workspace/version boundary checks;
- bounded graph size and duplicate relationship protection;
- deterministic impact analysis and revision scope;
- immutable, consistency-checked RevisionPlan;
- immutable pre-apply RevisionPreview;
- explicit preservation consequences for unaffected project targets.

Validation:
- **60/60 PASS**;
- `python -m compileall agent tests` PASS;
- `git diff --check` PASS;
- `git diff main...HEAD --check` PASS;
- only unrelated pre-existing local changes remain untouched.

Validated head: `cc31d39070c12d0d8582fcb893d818ccd2bbf55d`.

History: `docs/history/PHASE24_BATCH24_2_PROJECT_DEPENDENCY_GRAPH_IMPACT_PLANNING_2026-09-27.md`.

**Next Batch: 24.3 — Versioning, Ownership & Conflict Control.**

---

## 2026-09-27 — Batch 24.1 Closed

Batch 24.1 — Change Request & Target Resolution is **CLOSED** after developer-machine validation and documentation synchronization.

Implemented:
- immutable ProjectChangeRequest;
- all nine canonical target kinds;
- deterministic exact target resolution and explicit failure outcomes;
- canonical target catalog plus cross-project registry;
- production composition seam through AgentContainer;
- project/workspace/version boundary validation.

Validation:
- **71/71 PASS**;
- compileall PASS;
- git diff checks PASS;
- only unrelated pre-existing local changes remain in the developer working tree.

Validated head: `cd966c3e7cbca05442365b4d90fad7dbfd56f5b4`.

**Next Batch: 24.2 — Project Dependency Graph & Impact Planning.**

---

## 2026-09-28 — Batch 228 Closure & Fresh Audit

Batch 228 — Canonical Natural-Language Intent Resolution Integration is merged to `main` via PR #248 at `72d39e51cfd926de928285f5dbfe6f6a09de4250` and Issue #228 is completed.

Developer-machine MPA-05 acceptance passed through the real Desktop → provider/NLU → backend → canonical Action path:
- request ID: `2ccf171a-a11b-4945-86bb-01f510396679`;
- task terminal state: `completed`;
- canonical action: `create_file`;
- workspace: `/Users/milad/Documents/Develop/test`;
- artifact: `acceptance_probe.txt`;
- exact content verified: `MYAGENT_ACCEPTANCE_OK`.

A fresh post-closure inspection of the canonical project context, system architecture, roadmap/current-phase records, Batch 228 contract and the Phase 23.7 crash-recovery contracts confirms:
- the canonical mutation boundary remains `ActionProtocol → ActionValidator → ActionExecutor`;
- `ProjectExecutionLoop` remains the sole project orchestration authority;
- Batch 228 adds no execution/planner/scheduler/recovery authority;
- Phase 23.7 remains closed after Batch 23.7.7;
- no subsequent Phase is defined by the current roadmap/context;
- the next architectural Phase must not be invented until another bounded gap is established by fresh repository/code/contract evidence.

**Status: Batch 228 CLOSED. Phase 23.7 CLOSED. Next Phase: NOT DEFINED — bounded target selection requires a subsequent evidence-based audit.**

---

## 2026-09-27 — Phase 23.7.7 Closed — Command Filesystem-Effect Reconciliation

Batch 23.7.7 closed the concrete post-Phase-23.7 audit gap for supported command filesystem effects.

- Supported crash-reconcilable commands: `touch <workspace-relative-target>` and `mkdir <workspace-relative-target>`.
- Durable target preconditions are captured before execution.
- Existing `FileSystemManager` provides authoritative non-mutating evidence after restart.
- `EFFECT_PRESENT` prevents duplicate execution; `EFFECT_ABSENT` follows existing recovery policy; `EFFECT_UNKNOWN` remains fail-closed.
- Process actions and unsupported commands remain fail-closed because no authoritative historical postcondition exists.
- Validation: **42/42 PASS**; production command crash/recreation acceptance PASS; compileall PASS; diff checks PASS; working tree clean.
- Contract: `docs/backend/PROCESS_COMMAND_SIDE_EFFECT_RECONCILIATION_CONTRACT.md`.
- ADR: **ADR-040**.

**Status: CLOSED — Batch 23.7.7 complete; Phase 23.7 audit gap closed.**

---

## 2026-09-27 — Phase 23.7.6 Closed — Production Crash Acceptance

Batch 23.7.6 is implemented, locally production-accepted and documentation-closed.

Target achieved:
`real production application → durable IN_PROGRESS → real filesystem mutation → literal process crash → fresh application/process recreation → same unresolved operation → authoritative filesystem reconciliation → canonical ProjectExecutionLoop`.

Validation:
- **1/1** literal process crash/recreation acceptance PASS;
- **42/42** focused + relevant regression tests PASS;
- `python -m compileall agent tests` — PASS;
- `git diff --check` — PASS;
- `git diff main...HEAD --check` — PASS;
- `git status --short` — clean.

The acceptance proves duplicate-execution prevention after `EFFECT_PRESENT`, bounded `EFFECT_ABSENT` recovery, fail-closed `EFFECT_UNKNOWN`, preservation of operation identity/attempt and real production composition through canonical `ProjectExecutionLoop`.

Contract: `docs/backend/PRODUCTION_CRASH_ACCEPTANCE_CONTRACT.md`.
Definition: `docs/history/PHASE23_BATCH23_7_6_PRODUCTION_CRASH_ACCEPTANCE_DEFINITION_2026-09-27.md`.
Implementation design: `docs/history/PHASE23_BATCH23_7_6_IMPLEMENTATION_DESIGN_2026-09-27.md`.
Architecture decision: ADR-039 in `docs/03_ARCHITECTURE_DECISIONS.md`.

**Status: CLOSED — Batch 23.7.6 complete; Phase 23.7 remains active.**

Next: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.7 slice.

---

## 2026-09-27 — Phase 23.7.3 Defined — Durable Outcome & Crash Recovery Boundary

Batch 23.7.3 is **DEFINED — implementation pending**.

Fresh repository/code/contract audit confirmed that Phase 23.7.1 provides durable OperationIntent identity and Phase 23.7.2 provides deterministic side-effect classification, but the canonical execution path still lacks a durable operation outcome boundary across the external-side-effect crash window.

Target:
`OperationIntent + SideEffectClassification → DurableOperationOutcome → RecoveryClassification → ProjectExecutionLoop`

Key invariant: `IN_PROGRESS` is durably persisted before side-effect execution; after restart it cannot regress to `NOT_STARTED`. If terminal outcome cannot be proven, the operation becomes `UNKNOWN` and cannot be silently retried.

Definition: `docs/history/PHASE23_BATCH23_7_3_DURABLE_OUTCOME_CRASH_RECOVERY_DEFINITION_2026-09-27.md`
Contract: `docs/backend/DURABLE_OPERATION_OUTCOME_CRASH_RECOVERY_CONTRACT.md`

### Delivered\n- immutable durable `OperationOutcome` with explicit `NOT_STARTED / IN_PROGRESS / SUCCEEDED / FAILED / UNKNOWN` lifecycle;\n- bounded atomic `OperationOutcomeStore` independent from ProjectExecutionState;\n- canonical execution composition that persists `IN_PROGRESS` before invoking the existing Action executor;\n- fail-closed UNKNOWN handling after process recreation and no duplicate execution after durable `SUCCEEDED`;\n- production application acceptance through the canonical `ProjectExecutionLoop`.\n\n### Validation\n- 5/5 production application tests PASS;\n- 39/39 relevant durable outcome/execution/project regression tests PASS;\n- `python -m compileall agent tests` — PASS;\n- `git diff --check` — PASS;\n- `git diff main...HEAD --check` — PASS;\n- `git status --short` — clean.\n\nImplementation: `docs/history/PHASE23_BATCH23_7_3_DURABLE_OUTCOME_CRASH_RECOVERY_IMPLEMENTATION_2026-09-27.md`.\n\n**Status: CLOSED — Batch 23.7.3 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.2 Closed — Action Side-Effect Classification

Batch 23.7.2 is **implemented, locally validated and documentation-closed**.

- Classification: `backend/agent/side_effect_classification.py`.
- Tests: `backend/tests/test_action_side_effect_classification.py`.
- Contract: `docs/backend/ACTION_SIDE_EFFECT_CLASSIFICATION_CONTRACT.md`.
- Implementation history: `docs/history/PHASE23_BATCH23_7_2_ACTION_SIDE_EFFECT_CLASSIFICATION_IMPLEMENTATION_2026-09-27.md`.
- Validation: **10/10 focused + 48/48 relevant regression PASS; compileall PASS; diff-check PASS; working tree clean**.
- Classification is deterministic and fail-closed for unknown canonical or nested actions.
- Canonical mutation remains `ActionProtocol → ActionValidator → ActionExecutor`; `ProjectExecutionLoop` remains the sole orchestration authority.
- Durable outcomes, UNKNOWN recovery and reconciliation remain outside Batch 23.7.2.

**Status: CLOSED — Batch 23.7.2 complete; Phase 23.7 remains active.**

Next: fresh repository/code/contract audit before defining Batch 23.7.3.

---

## 2026-09-27 — Phase 23.7.1 Closed — Durable Operation Intent & Identity Contract

Batch 23.7.1 is **implemented, locally validated and documentation-closed**.
### Delivered
- immutable `OperationIntent` bound to project/workspace/task/plan/revision/lineage/operation identity;
- canonical action normalization and deterministic parameter fingerprint;
- atomic, bounded and corruption-detecting durable `OperationIntentStore`;
- restart rehydration of the same intent;
- conflicting/stale identity rejection with fail-closed behavior.

### Validation
- 6/6 focused tests PASS;
- 42/42 relevant ActionProtocol / ActionExecutor / ActionValidator / ProjectLifecycleExecutor regression tests PASS;
- `python -m compileall agent tests` — PASS;
- `git diff main...HEAD --check` — PASS;
- `git status --short` — clean.

Definition: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_DEFINITION_2026-09-27.md`.
Contract: `docs/backend/DURABLE_OPERATION_INTENT_IDENTITY_CONTRACT.md`.
Implementation: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_IMPLEMENTATION_2026-09-27.md`.

**Status: CLOSED — Batch 23.7.1 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.1 Defined — Durable Operation Intent & Identity Contract

Batch 23.7.1 is **DEFINED — implementation pending**. Its bounded target is durable operation identity and `INTENDED` persistence before side-effect execution, with immutable payload fingerprint and fail-closed stale/conflict handling.

Definition: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_DEFINITION_2026-09-27.md`.
Contract: `docs/backend/DURABLE_OPERATION_INTENT_IDENTITY_CONTRACT.md`.

---

## Current Phase — Phase 23.7

Phase 23.6.11 established production multi-generation revised execution and restart-safe replan continuation. A fresh repository/code/contract audit identified a separate lower-level gap: after a crash between durable checkpoint persistence and an external Action/Process side effect, the repository lacks a durable operation outcome authority.

Phase 23.7 is **DEFINED** as the next architectural phase.

- Issue #239.
- Definition: `docs/history/PHASE23_7_CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_DEFINITION_2026-09-27.md`.
- Contract: `docs/backend/CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_CONTRACT.md`.
- Scope: durable operation identity/intent, side-effect classification, durable outcome, crash recovery classification, filesystem/process reconciliation, canonical ProjectExecutionLoop integration and production crash acceptance.
- Guarantee boundary: no unsafe duplicate + explicit UNKNOWN + reconciliation/fail-closed; no exactly-once claim for arbitrary external systems.
- Non-goals: distributed transactions, provider failover, parallel execution, generic step checkpointing, filesystem rollback/transactional filesystem, new execution/recovery authorities and unrelated Desktop/API work.

---

## 2026-09-26 — Phase 23.6.11 Closure — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation

Phase 23.6.11 is implemented, locally validated and documentation-closed.

### Validated target

`durable active Revision N → production rehydration → canonical ProjectExecutionLoop → REPLAN → existing planner → revision admission/reconciliation → durable Revision N+1 activation → canonical ProjectExecutionLoop`

### Evidence

- Validated implementation head: `52794a84ce838c366fcc2ebc9f3ec4c1412bdfd1`.
- Focused production/restart acceptance suites: **9/9 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- `git status --short`: **clean**.
- Acceptance uses real Revision 1 admission/activation, then a fresh application boundary with a valid paused checkpoint derived from the actual durable Revision 1 state; Revision 2 is admitted by the existing planner/replan path and executed by the canonical ProjectExecutionLoop.
- Unaffected COMPLETED + VERIFIED tasks remain preserved and are not re-executed; newly admitted work reaches canonical execution and verification.
- The acceptance test does not claim literal crash-level process interruption or step-level checkpointing; the process-recreation boundary is represented by durable state rehydration through a fresh application boundary.

Definition: `docs/history/PHASE23_BATCH23_6_11_PRODUCTION_MULTI_GENERATION_RESTART_SAFE_REPLAN_DEFINITION_2026-09-26.md`.

Implementation: `docs/history/PHASE23_BATCH23_6_11_PRODUCTION_MULTI_GENERATION_RESTART_SAFE_REPLAN_IMPLEMENTATION_2026-09-26.md`.

Status: **CLOSED — Phase 23.6.11 complete; Phase 23.6 remains active.**

Next: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## 2026-09-26 — Phase 23.6.11 Definition — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation

Phase 23.6.10 is closed. A fresh repository/code/contract audit identified the remaining production lifecycle gap: after process recreation of an already-active revised execution, a later REPLAN cannot currently continue from the active revised generation into the next revision because production replan composition is suppressed on revised resume and the composition source is still tied to the original parent plan.

### Phase 23.6.11 target

Revision N → process restart → rehydrate Revision N → REPLAN → Revision N+1 → durable activation → canonical ProjectExecutionLoop

The batch is defined as a bounded composition/state-source correction only. The active durable revision becomes the source for subsequent replanning after restart; existing planner, admission, reconciliation, activation, ProjectExecutionLoop and Action execution authorities remain unchanged.

Definition: docs/history/PHASE23_BATCH23_6_11_PRODUCTION_MULTI_GENERATION_RESTART_SAFE_REPLAN_DEFINITION_2026-09-26.md.

Status: **DEFINED — implementation pending local validation.**

## Current Phase — Phase 23.6

Phase 23.5 is closed and merged. Phase 23.6 — **Durable Replan & Revisable Project Execution** is the active architectural phase.

### Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition — CLOSED

- Validated implementation head: `6be9b542ab24f081d8045a0e1dba750359bb2651`.
- Scope: explicit replan-request admission, existing-planner delegation, bounded candidate validation, immutable revision lineage and deterministic TaskGraph reconciliation.
- Local regression: **37/37 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- `git status --short`: **clean**.
- History: `docs/history/PHASE23_BATCH23_6_3_PLANNER_CANDIDATE_REVISION_ADMISSION_IMPLEMENTATION_2026-09-26.md`.
- Local developer-machine validation is authoritative; GitHub Actions is not acceptance evidence.
- No durable revised execution-state mutation or ProjectExecutionLoop revised-plan execution integration is included in this batch.

### Phase 23.6 completed slices

- 23.6.1 — Durable Plan Revision Identity & Lineage — CLOSED.
- 23.6.2 — Durable TaskGraph Revision Reconciliation — CLOSED.
- 23.6.3 — Planner Candidate Revision Admission & Replan Composition — CLOSED.

### Next architectural gate

Perform a fresh repository/code/contract audit before defining the next 23.6 batch. The audit must establish the bounded design for durable revised execution-state activation and canonical ProjectExecutionLoop re-entry against the admitted revision.

## Current Phase — Phase 23.6

Phase 23.5 is closed and merged. The current architectural work is Phase 23.6 — **Durable Replan & Revisable Project Execution**.

- Phase 23.6.1 — Durable Plan Revision Identity & Lineage is closed and locally validated.
- Phase 23.6.2 — Durable TaskGraph Revision Reconciliation is closed and locally validated.
- Phase 23.6.2 validation: **7/7 PASS; compileall PASS; diff-check PASS; working tree clean**.
- Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition is the next defined batch.
- Contract: `docs/backend/PROJECT_REPLAN_REVISION_CONTRACT.md`
- ADR: `ADR-035 — Durable Replan & Revisable Project Execution`
## Current Phase — Phase 23.6

Phase 23.5 is closed and merged. The current architectural work is Phase 23.6 — **Durable Replan & Revisable Project Execution**.

The repository currently has a bounded replan intent but no durable revision-admission boundary. Phase 23.6 is defined to close that gap through explicit plan-revision lineage, deterministic TaskGraph reconciliation, durable execution-state revision and re-entry into the existing ProjectExecutionLoop.

- Contract: `docs/backend/PROJECT_REPLAN_REVISION_CONTRACT.md`
- ADR: `ADR-035 — Durable Replan & Revisable Project Execution`
- Phase 23.6.1 — Durable Plan Revision Identity & Lineage is implemented, locally validated and documentation-closed.
- Validated implementation head: `8099e707a4314124618d2f82647cecbfcfd30285`.
- Local validation: **17/17 PASS; compileall PASS; git diff-check PASS; working tree clean**.
- History: `docs/history/PHASE23_BATCH23_6_1_DURABLE_PLAN_REVISION_IDENTITY_AND_LINEAGE_2026-09-26.md`.
- Next: Phase 23.6.2 — Durable TaskGraph Revision Reconciliation.

## 2026-09-26 — Phase 23.1 Current State — Project Preparation Transaction

- Phase 23 — **Resumable & Revisable Autonomous Project Lifecycle** is the active phase.
- Batch 23.1 — **Project Preparation Transaction** is implemented and locally validated on PR #231.
- Validated implementation head: `9d406ef4867ac509987d35238a7f0d5dfd30297c`.
- Local validation: **41/41 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_PREPARATION_TRANSACTION_CONTRACT.md`.
- ADR: **ADR-030 — Atomic Project Preparation Transaction**.
- History: `docs/history/PHASE23_BATCH23_1_PROJECT_PREPARATION_TRANSACTION_2026-09-26.md`.
- PR #231 remains open/draft and is not merged.
- Next step: merge-closure preparation after documentation synchronization; GitHub Actions is not part of acceptance.
## 2026-09-24 — Phase 22 Closed — Full Product Acceptance

- Phase 22 is CLOSED after Batch 22.4.
- Batch 22.3 real product construction acceptance: 1/1 PASS; PR #221 merge f39a9a015e09b06660995e09cfd6f275dcda78ae.
- Batch 22.4 real verification/failure-recovery acceptance: 1/1 PASS; PR #222 merge cbea06d109f5f7633d2da91eda6b2d882af660ec.
- The supported production path now has real positive and deterministic negative acceptance evidence through the canonical task entry boundary.
- Local developer-machine validation is authoritative; GitHub Actions is not acceptance evidence.
- Closure record: docs/history/PHASE22_CLOSURE_2026-09-24.md.
- Next: fresh repository/code/contract inspection before defining Phase 23.

## Canonical Current State — 2026-09-23

### Phase 21 — Batch 21.10 Current State

- Batch: **21.6 — Task → Executable Operation Binding — COMPLETED and merged**.
- Validated implementation head: `7b80795662cffac9f21886c61a82bee22d307349`.
- PR #214 squash-merged to `main` at `8bea74b540737a33791d3c7a039a676bda816c44`.
- Local validation: **21/21 focused PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTABLE_OPERATION_BINDING_CONTRACT.md`.
- Validation history: `docs/history/PHASE21_BATCH21_6_TASK_EXECUTABLE_OPERATION_BINDING_2026-09-23.md`.
- PR #215 squash-merged to `main` at `ba53f4cd546e7573e78b072530d0d12e437b4a19`.
- Batch 21.7 validated implementation head: `3f87045d6d927b034bcd5cc12464065f93df04dc`.
- Batch 21.7 local validation: **25/25 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_TASK_CAPABILITY_ROUTING_CONTRACT.md`.
- PR #216 — Batch 21.8 implementation head: `c290e41fa94d80a2cec612b1a221b5cbfb105c40`.
- Batch 21.8 local validation: **32/32 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTION_LOOP_CONTRACT.md`.
- Validation history: `docs/history/PHASE21_BATCH21_8_PROJECT_EXECUTION_LOOP_2026-09-23.md`.
- Batch 21.9 squash-merged to `main` at `f376d0108612d03b66f16044d394f964ef287d7a`.
- Batch 21.10 validated implementation head: `8de72cbc5e7cd1951cb66aaef75f30a0398effa9`.
- Batch 21.10 local validation: **45/45 PASS; compileall PASS; git diff-check PASS**.
- Batch 21.10 acceptance history: `docs/history/PHASE21_BATCH21_10_REAL_PRODUCT_CONSTRUCTION_ACCEPTANCE_2026-09-23.md`.
- Current status: **Batch 21.10 locally validated; PR #218 pending merge closure**.
- Next milestone after merge closure: **Phase 22 planning / next bounded architectural gap**.

Phase 21 — **Autonomous Project Execution & Product Construction** is the active implementation phase.

Current milestone: **Batch 21.10 — Real Product Construction Acceptance — LOCALLY VALIDATED; PR #218 pending.**
- PR #209 (Batch 21.1) merged to `main` at `09e829ab037f4a1604f6658ddb92fe2638fd69bb`.
- PR #210 (Batch 21.2) squash-merged to `main` at `63bd14cd698a6debe83857adb6b4dd8ee4bbc5ab`.
- PR #211 (Batch 21.3) squash-merged to `main` at `d8002d1afdb712b3a23c89b17c2b79dee6713819`.
- PR #212 (Batch 21.4) squash-merged to `main` at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.
- PR #213 (Batch 21.5) squash-merged to `main` at `d1643a4fae80bead26e535dc6df40420993772d6`.
- PR #214 (Batch 21.6) squash-merged to `main` at `8bea74b540737a33791d3c7a039a676bda816c44`.
- Batch 21.6 validated implementation head: `7b80795662cffac9f21886c61a82bee22d307349`.
- Batch 21.6 local validation: **21/21 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTABLE_OPERATION_BINDING_CONTRACT.md`.
- Scope: bounded typed Task → Executable Operation binding with exact TaskGraph coverage, deterministic ordering, and project/workspace/plan identity validation; no execution authority or capability routing introduced.
- Next milestone: **Batch 21.9 — Verification / Recovery / Replan Integration**.
- Canonical roadmap: `docs/roadmap/PHASE21_AUTONOMOUS_PROJECT_EXECUTION.md`.

Phase 20 remains a prior validation/gap-discovery phase. Phase 21 addresses the project-construction execution gap through bounded workspace, planning, task execution, state, routing and verification slices.

## Phase 18 — Batch 33: Negative-Path Application E2E Acceptance — Completed

Batch 33 closed the negative-path acceptance gap after Batch 32 by exercising failure, blocked-routing and recoverable-verification outcomes through the real application/runtime/domain composition without false completion.

Post-merge correction:
- stopped/partial TaskGraph evidence remains outside Mission completion admission;
- direct Mission completion admission remains fail-closed;
- admitted Mission identity is preserved by Project E2E results;
- finalized completion remains separately observable.

Final validation after PR #190:
- **17/17 targeted Mission/Project/application E2E PASS**
- **955/955 full backend PASS, 2 skipped**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- PR #175 squash-merged at `ae23386291cab65953dfdd7b8d67cb14c491cc70`
- PR #190 merged at `87b694b9f78e75a7c42c35b4c507dfab8dd3ce73`
- Validation history: `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 is formally CLOSED. Batch 33 remains the final defined implementation/acceptance batch.**

Closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.
## Phase 18 — Batch 32: Integrated Application E2E Acceptance — Completed

Batch 32 adds the first integrated acceptance evidence that traverses the canonical Software Factory application submission path from admitted Mission / Project / ProjectPlan / TaskGraph through terminal completion using the existing application/runtime/domain E2E composition. The batch is test-only and introduces no new production authority.

Acceptance path:
`Mission / Project / ProjectPlan / TaskGraph → TaskInputBinding → ApplicationSubmission → Preparation / Invocation / UseCase / Caller / EntryPoint → Runtime → Project E2E → Mission E2E → TaskGraph E2E → Routing → Provider Execution → Action Execution → Project Lifecycle → Verification → Artifact → Completion`.

Validation:
- Local integrated application regression: **47/47 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- PR #173 squash-merged at `0750f4fcb6775212effcb687505495176e612047`.
- Validated implementation head: `11fc1bbb0f360de35281eccf0126cd32c788f54`.
- History: `docs/history/PHASE18_BATCH32_INTEGRATED_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`.

The acceptance verifies Mission / ProjectPlan / task identity preservation, the ordered terminal stages, and final `completed` status. External provider transport and deterministic lifecycle execution are test doubles; the application/domain composition remains real.

The initial acceptance-test mismatch against `TaskRoutingRequirements` was corrected from `capabilities` to the actual `required_capabilities` field. No production code changed for the correction.

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 remains active; Batch 32 is closed after implementation merge and local validation. The next batch must be selected only after fresh repository/code/contract inspection.**

## Phase 18 — Batch 31: Application TaskGraph Input Binding — Completed

Batch 31 closes the application-to-runtime input binding gap by introducing one bounded Software Factory boundary that deterministically binds admitted TaskGraph tasks to canonical application runtime inputs before the existing submission path.

Implemented:
- `SoftwareFactoryApplicationTaskInputBindingBoundary`
- deterministic TaskGraph topological traversal
- exactly-once invocation of the supplied per-task input factory
- Mission / Project / ProjectPlan / Task identity preservation checks
- exact TaskGraph task-id coverage
- `SoftwareFactoryApplicationSubmissionBoundary.submit_project(...)`
- AgentContainer composition-root wiring
- focused binding, submission, and composition-root regression coverage

Canonical application path:
`Mission / Project / ProjectPlan / TaskGraph → SoftwareFactoryApplicationTaskInputBindingBoundary → SoftwareFactoryApplicationSubmissionBoundary.submit_project(...) → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → existing application invocation chain → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 31 + related Phase 18 application regression: **35/35 PASS**
- `python -m compileall -q agent api core main.py`: **PASS; no errors reported**
- `git diff --check`: **PASS; no errors reported**
- GitHub combined status for the implementation head had no registered status checks; local developer validation is the authoritative evidence.

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_TASK_INPUT_BINDING_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH31_APPLICATION_TASK_INPUT_BINDING_2026-09-21.md`

Status: **implementation merged via PR #170 at `33b46435accb7861ad2a71b3fb0d8c93c3acbb79`. Documentation closure follows this implementation merge.**
The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. Batch 31 is closed. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 30: Application Submission Boundary — Completed

Batch 30 closes the remaining application-facing consumer gap by exposing the existing Batch 29 preparation-to-invocation composition through one bounded Software Factory submission boundary.

Implemented:
- `SoftwareFactoryApplicationSubmissionBoundary`
- exactly-once delegation to the existing Batch 29 preparation/invocation composition
- preservation of Mission / Project / ProjectPlan and task-input propagation
- exact `SoftwareFactoryApplicationResult` identity preservation
- AgentContainer composition-root wiring
- focused submission and composition-root regression coverage

Canonical application path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationSubmissionBoundary → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 30 + related Phase 18 regression: **30/30 PASS**
- `python -m compileall -q agent api core main.py`: **no errors reported in supplied local validation output**
- `git diff --check`: **no errors reported in supplied local validation output**
- The supplied shell output included a harmless `cd backend` error because validation was already running from `backend`; the test suite then executed successfully.

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_SUBMISSION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH30_APPLICATION_SUBMISSION_2026-09-21.md`

Status: **merged via PR #168 at `c87094daad76a80d1156109848e7bc07d82d5d9b`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.
## Phase 18 — Batch 29: Preparation-to-Invocation Composition Boundary — Completed

Batch 29 adds the bounded composition seam that canonically composes Batch 28 evidence preparation with the existing Batch 27 application invocation adapter.

Implemented:
- `SoftwareFactoryApplicationPreparationInvocationBoundary`
- exactly-once preparation delegation
- fail-closed short-circuit when preparation fails
- canonical `SoftwareFactoryApplicationUseCaseInput` type enforcement
- exact prepared-input identity preservation into the invocation adapter
- exact invocation-result identity preservation
- AgentContainer composition-root wiring
- focused composition-boundary and composition-root regression coverage

Canonical path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Batch 29 focused + composition-root + preparation/invocation regression: **27/27 PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_PREPARATION_INVOCATION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH29_PREPARATION_INVOCATION_2026-09-21.md`

Status: **merged via PR #166 at `9ac77edf53deb01aaf5ef0103f48a232306543cb`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 28 Current Validated State — 2026-09-21

Phase 18 Batch 28 — Application Input Preparation Boundary — is implemented, locally validated and merged to main.

- PR #163 squash-merged as `ff75d2c1103527b1dfb0bf660d338b46f55ca08d`.
- Focused Batch 28 tests: **7/7 PASS**.
- Phase 18 application preparation/invocation regression: **23/23 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Contract: `docs/backend/SOFTWARE_FACTORY_APPLICATION_INPUT_PREPARATION_CONTRACT.md`.
- Validation record: `docs/history/PHASE18_BATCH28_APPLICATION_INPUT_PREPARATION_2026-09-21.md`.

Canonical application preparation path:`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Batch 28 adds only the bounded preparation/admission boundary. It validates Mission, Project, ProjectPlan, their identity relationships, TaskGraph/task-input coherence and `run_id_prefix`, then constructs the canonical `SoftwareFactoryApplicationUseCaseInput` while preserving the supplied evidence identities. It performs no execution, planning, raw-task interpretation, Workspace mutation, provider routing/execution, persistence or new orchestration authority.

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. Generated `backend/data/` runtime changes are not implementation artifacts.

Current state: Phase 18 remains active. The next batch is not predefined and must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 26 Current Validated State — 2026-09-21

## 2026-09-27 — Phase 24 Batch 24.3: Versioning, Ownership & Conflict Control — Closed

- Developer-machine validation: **73/73 PASS**.
- `python -m compileall agent tests`: PASS.
- `git diff --check`: PASS.
- `git diff main...HEAD --check`: PASS.
- Implemented immutable versioned project-state/revision-lineage admission, stale-version and idempotency guards, user-owned artifact metadata/protection, deterministic conflict detection/resolution, and explicit production artifact ownership registration.
- Durable persistence and transactional activation remain Batch 24.4 scope.
- Final validated implementation head: `3b95d222c14f41be42d0b9995b7aa281ec3e9857`.
- History: `docs/history/PHASE24_BATCH24_3_VERSIONING_OWNERSHIP_CONFLICT_2026-09-27.md`.
- Batch 24.3 is closed and will be merged to `main` before Batch 24.4 starts.
\n\n\n## Phase 25 — Generic Autonomous Project Orchestration\n\n**Status: DEFINED — READY TO START**\n\nPhase 25 defines the next implementation phase for generic natural-language Project intake and orchestration. It adds the semantic admission and provider-backed planning composition above the already-established Project execution/revision authorities.\n\nThe canonical path is:\n\n`User Request → Generic Intent → Provider-backed Planning → Durable Project Control Plane → Capability/Modality Routing → Existing ProjectExecutionLoop → ActionProtocol → ActionValidator → ActionExecutor → Workspace → Verification/Recovery/Revision`\n\nThe phase is explicitly bounded: it does not introduce a second scheduler, ProjectExecutionLoop, Task executor, Workspace mutation authority, verification engine or recovery/reconciliation engine.\n\nCanonical Phase 25 roadmap: `docs/roadmap/PHASE25_GENERIC_AUTONOMOUS_PROJECT_ORCHESTRATION.md`.\n

**Phase 25.7 WebView diagnostic follow-up (2026-10-10):** the latest local log still shows repeated `FWFEvaluateJavaScriptError` and zero network probe records after DOM traversal was bounded. The probe installer also had unbounded recursive iframe traversal; it is now bounded to depth one and three frames per document. This is a hypothesis-driven mitigation, not acceptance evidence. PR #295 stays open/draft/unmerged; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

### Phase 25.7 status update — 2026-10-11
- Latest user-reported local result before the newest source edit: `flutter test` passed all 265 tests.
- Latest source commit `bedd76d2bc8cd0e35b59ca7c588686658562b1a4` restores a bounded installer character-count diagnostic. It is not yet locally validated.
- Real macOS WebView installer failure remains unresolved. Phase 25.7 is OPEN / NOT ACCEPTED, PR #295 remains draft/unmerged, and Phase 26 remains blocked until real Desktop E2E creates and reads back the exact required workspace files.

## 2026-10-16 — PR #305 Markdown extraction review checkpoint

Main retains stricter coding-task extraction behavior than the PR source: literal-content requests bypass artifact generation, and Markdown/plain-text artifacts preserve fenced examples. The source globally unwraps fences, so no code was ported. Other selected scheduler/execution/semantic files are identical between main and source. No validation evidence added; phase gates unchanged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #305 provider capability-reader review checkpoint

The PR source tolerates missing or malformed provider capability metadata in semantic NLU, whereas main calls the capability method directly. This defensive fallback was not ported because it can mask provider contract failures and still select the provider. Capability alias normalization is already present on main. No validation evidence added; phase gates unchanged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298/#299 migration checkpoint

- PR #299's Workspace refresh-token behavior and regression test are already present on main; its older WorkspaceExplorer implementation was not copied over the evolved current version.
- PR #298's residual changes remain coupled across semantic admission, provider fallback/planning, canonical Action execution, secure Workspace boundaries and verification. No additional isolated code change was transferred.
- This was static reconciliation only; no tests or validation commands were run. PRs #298/#299 remain open/Draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. Details: `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #304/#305 migration recheck

- PR #304's Phase 28 contract, definition, roadmap registration and NOT RUN validation record are already present on main. Phase 28 remains RESERVED / NOT ACTIVE.
- PR #305's remaining artifact-capability implementation is coupled across format capability registry, output contract, production execution, secure Workspace read-back, metadata/rollback and regression tests. No partial code transfer was justified; main retains fenced-example preservation for Markdown/text output.
- Static review only; no tests or validation commands were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See docs/history/BRANCH_MIGRATION_REGISTER.md.

## 2026-10-16 — PR #302 terminal-status/SSE residual review

- PR #302's terminal admission statuses and explicit SSE `[DONE]` detection are already represented on main; the current capture remains bounded at 1 MiB. No duplicate or lifecycle-coupled source hunk was copied.
- Adaptive capture/terminal heuristics and cancellation-reason changes remain deferred pending request-generation, cancellation, late-result and consumer-compatibility evidence. No code was transferred in this pass.
- Static review only; no tests or validation commands were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298 scheduler/planning residual audit

- The scheduler checkpoint/resume implementation and regression tests are already byte-identical on main and PR #298's source head; no duplicate transfer was needed.
- Remaining provider-planning recovery, explicit-provider fallback, admitted-intent execution and semantic content/path normalization remain deferred due to potential exception-content exposure and cross-boundary admission/execution/Workspace dependencies.
- Static review only; no tests or validation commands were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #300/#301 semantic bridge residual audit

- PR #300's semantic NLU operations and related regression-test path are already present on main. Native WebKit exception-detail logging remains deferred because the details field is not proven safe to log.
- PR #301's proposed 256 KiB SSE cap is a downgrade from main's existing 1 MiB limit; main retains explicit `[DONE]` detection. No code was transferred in this pass.
- Static review only; no tests or validation commands were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302/#305 bounded residual review

- PR #302's remaining changes span task cancellation/ownership, semantic admission, Workspace visibility verification and WebView lifecycle; no additional independent safe change was identified.
- PR #305's remaining artifact-capability changes require a coherent registry-to-production-executor-to-Workspace-read-back/registration slice and regression evidence. No partial transfer was made; binary output remains fail-closed.
- No tests or validation commands were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #299/#304 refresh-path and Phase 28 audit

- PR #299's Workspace refresh test is already present on main. The current main implementation includes refresh-token handling and additional load-generation/race safeguards; the older source was not copied over it.
- PR #304's Phase 28 contract and definition documents are already on main; no duplicate transfer was needed. Phase 28 remains RESERVED / NOT ACTIVE.
- No tests or validation commands were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298/#300 execution and semantic-boundary audit

- PR #298 scheduler changes/tests and defensive ActionExecutor logging are already on main. The safer provider-planning feedback boundary on main was preserved; raw exception text from the source was not copied.
- PR #298's remaining admitted-intent execution and path/action reconciliation is coupled to semantic admission, Action validation, Workspace security and verification; no isolated safe code change was transferred.
- PR #300's semantic verification-operation guidance is already on main. Native WebKit error-detail logging was not copied because the fields are not proven free of sensitive/page-derived content and would not resolve the process-termination failure.
- No tests or validation commands were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-17 — ADR-049 supplemental evidence and Issue #311 (BLOCKED / NOT ACCEPTED)

- Supplemental source evidence is recorded in [Issue #311](https://github.com/MiladShzDev/workflow/issues/311#issuecomment-6233468731).
- Backend CI's Ubuntu 22.04 / Python 3.12 declaration is not a production support matrix. The reviewed native replacement APIs do not establish atomic replace-if-current-content-SHA256-matches semantics.
- External Workspace editing remains permitted; external writers must be treated as potentially concurrent. Existing-target replacement remains fail-closed, while new-file no-replace publication remains separate.
- Required next input is an owner-approved backend deployment matrix, followed by per-environment primitive evidence and race/crash validation. This is source-only evidence; no runtime code or tests changed/run.

## 2026-10-17 — Universal portability goal recorded for ADR-049 (BLOCKED / NOT ACCEPTED)

The product owner clarified that the application must work on Linux, Windows, and macOS, with any filesystem type and any deployment environment, while external Workspace editing remains permitted. This records the intended product goal; it does not prove feasibility of atomic expected-SHA-256 replacement on every possible filesystem or deployment. Existing-target replacement stays fail-closed where CAS cannot be guaranteed; no hash-then-replace/advisory-lock fallback may be presented as equivalent. New-file no-replace publication remains a separate capability with its own filesystem limitations. See [Issue #311 owner decision](https://github.com/MiladShzDev/workflow/issues/311#issuecomment-6233527286). Runtime code unchanged; tests and validation NOT RUN.

## 2026-10-17 — Portable publication adapter feasibility gate (SOURCE-ONLY; BLOCKED)

A source review of FileSystemManager.publish_text and its focused regression cases confirms the current backend intentionally supports publish-if-absent and fails closed for existing-target replacement, including when the supplied prior SHA-256 matches. The proposed portable adapter can safely standardize provider selection and explicit unsupported outcomes, but cannot create an atomic content-CAS primitive. No reviewed standard platform API or declared dependency establishes such a primitive across Linux, Windows, macOS and arbitrary filesystems/deployment environments while external editing remains permitted. Therefore no interface-only runtime refactor was made; replacement remains disabled unless a concrete provider is proven for the actual target semantics. See ADR-049. Static source review only; tests and validation NOT RUN.

## 2026-10-17 — Native primitive feasibility check (OFFICIAL API DOCS; BLOCKED)

**Question checked:** is there a concrete standard OS primitive to atomically replace a pathname only if the target's current bytes hash to an expected SHA-256, while arbitrary external writers remain permitted?

**Evidence reviewed:**

- Linux `renameat2(2)`: the documented `RENAME_NOREPLACE` rejects an already-existing destination and requires support from the underlying filesystem; `RENAME_EXCHANGE` swaps two existing pathnames. Neither operation accepts an expected content digest or conditionally replaces based on bytes. [Linux man-pages: rename(2)](https://man7.org/linux/man-pages/man2/renameat2.2.html)
- macOS: Apple's documented volume capability flags describe support for exclusive rename (`RENAME_EXCL`) and swap rename (`RENAME_SWAP`), i.e. destination existence or path swapping, not expected-content comparison. [Apple: volumeSupportsExclusiveRenaming](https://developer.apple.com/documentation/foundation/urlresourcevalues/volumesupportsexclusiverenaming) · [Apple: volumeSupportsSwapRenaming](https://developer.apple.com/documentation/foundation/urlresourcevalues/volumesupportsswaprenaming)
- Windows `ReplaceFileW`: the documented operation replaces one file with another and preserves selected metadata; its documented parameters do not include an expected prior digest or a content-conditioned precondition. [Microsoft Learn: ReplaceFileW](https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-replacefilew)
- Repository dependency inspection: `backend/requirements.txt` does not declare a specialized conditional-replacement provider. The project implements a Linux `renameat2(RENAME_NOREPLACE)` path for no-replace rename, but that is not content CAS; the fallback is not a general cross-process atomic no-replace guarantee.

**Result / scope:** no concrete standard OS primitive or existing project dependency was found that satisfies the required content-CAS contract across Linux, Windows, macOS and arbitrary filesystem/mount/deployment types. This is a bounded API/dependency review, not proof that no specialized storage server or filesystem-specific extension could ever offer conditional updates. No such provider is currently identified or evidenced in this repository.

**Decision:** do not add a nominal adapter or enable replacement without a real provider. Existing-target replacement remains fail-closed. A future provider must identify the actual storage backend and prove linearizable expected-digest comparison and publication against non-cooperating writers, plus target identity, crash/durability and failure semantics. Any unknown/unverified backend must return unsupported. The owner's universal portability target remains recorded; it cannot be interpreted as universal availability of every mutation capability.

No runtime code changed. Tests, formatter, analyzer, linter, build, link checker, CI and Desktop E2E were NOT RUN. ADR-049 remains BLOCKED / NOT ACCEPTED.

## 2026-10-17 — Typed Workspace publication failures (IMPLEMENTED; NOT VALIDATED)

File publication conflicts now expose stable `ActionResult.data.error_code` values: `PRECONDITION_FAILED`, `TARGET_MISSING`, `TARGET_EXISTS`, and `UNSUPPORTED_ATOMIC_CAS`. This improves caller handling but does not enable existing-file CAS. Replacement remains fail-closed; ADR-049 is still BLOCKED / NOT ACCEPTED. Regression tests were added/updated but not run. See `docs/protocols/ACTION_PROTOCOL.md` and ADR-049.

## 2026-10-17 — Workspace REST error code propagation (NOT VALIDATED)

Direct Workspace file create/write endpoints now preserve known publication conflict codes in HTTP 409 structured detail (`error_code`, `message`). Regression assertions were added but not run. This is error reporting only; ADR-049 remains BLOCKED / NOT ACCEPTED.

## 2026-10-17 — CAS feasibility research update (NOT VALIDATED)

Official S3, Google Cloud Storage, and Azure Blob documentation confirms conditional-write mechanisms at object-storage API boundaries. This does not solve CAS for arbitrary local/network filesystems or direct external writes bypassing those APIs. No runtime adapter was added because an interface alone cannot provide atomic semantics. Existing-target replacement remains fail-closed; ADR-049 remains BLOCKED / NOT ACCEPTED. No tests or runtime validation were run. Details: ADR-049 and Validation Log.

## 2026-10-17 — Targeted materialization and execution regression validation (PASS; module scope)

User-local macOS / Python 3.14.6 validation passed for the targeted 12-module backend regression command: `Ran 98 tests in 0.325s`, `OK`. The two previously reported materialization and local execution-flow failures were not reproduced after the fixture commits `48ba651b444d4f46a5796139c92d258bed85458d` and `479473ec397fba1344254aa9a9acb78f78e18141`. This is not a full backend-suite result; broader backend validation remains unverified. Details and exact command are in `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Full backend unittest validation (PASS; user-local)

After commit `268a2999aa374d938686efc3e471a7d46903e069`, the user ran the three focused coding-routing/completion regressions successfully (`Ran 3 tests`, `OK`) and then ran `python -m unittest discover -s tests -p "test*.py"` from `backend`. Result: `Ran 1606 tests in 6.262s`, `OK (skipped=4)`. The discovered backend unittest suite is PASS on the user's macOS / Python 3.14.6 environment. This does not claim formatter, analyzer, linter, build, Desktop E2E, or cross-platform validation. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Desktop Workspace Explorer corrections (IMPLEMENTED; NOT VALIDATED)

Header width handling, parent-directory test selection, batched viewport-verified visibility evidence, and the Task terminal-status service API were corrected on main. Flutter tests, formatter, analyzer and Desktop E2E have NOT RUN; no PASS is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED. See docs/history/VALIDATION_LOG.md and docs/history/CHANGELOG.md.

## 2026-10-17 — Desktop validation feedback and follow-up (NOT VALIDATED)

User ran formatter, the targeted TaskService/Workspace Explorer tests, and `flutter analyze`. The targeted tests reported one failure because the parent-navigation view contains the directory name in both the header and list row; analyze reported 61 issues. The test assertion was corrected in commit `45b952d8895de258eb72ec48a4f6c92497088002`, but the correction has not yet been rerun. No PASS is claimed; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.
## 2026-10-17 — Desktop targeted validation result

User-local rerun passed all 37 tests across `test/services/task_service_test.dart` and `test/screens/workspace_explorer_test.dart`. The parent-navigation assertion failure is resolved. `flutter analyze` still reports 60 issues (infos/warnings), including two actionable diagnostics in `workspace_explorer.dart`; analyzer is not clean. This is targeted test evidence only, not full Desktop or real Desktop E2E acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.
## 2026-10-17 — Desktop analyzer follow-up (NOT VALIDATED)

Applied narrow fixes for the Workspace Explorer async mounted guard and unnecessary null check, replaced deprecated `withOpacity` calls with `withValues`, and removed an unused private diagnostic helper. These edits were made after the last local run, so the earlier 37-test PASS / 60 analyzer findings does not validate this new revision. Re-run targeted tests and `flutter analyze`; real Desktop E2E remains outstanding. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-17 — Desktop context guard compile regression

The latest user-local run failed to compile because `ScrollContext.mounted` does not exist. Corrected the guard to use the owning State's `mounted` check and active request predicate (commit `140fb58a9582503f10ebec132d5dacfdabfb50fe`). The fix has not yet been validated locally; targeted tests and analyzer must be rerun. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Desktop context guard compile regression

The latest user-local run failed to compile because `ScrollContext.mounted` does not exist. Corrected the guard to use the owning State's `mounted` check and active request predicate (commit `140fb58a9582503f10ebec132d5dacfdabfb50fe`). The fix has not yet been validated locally; targeted tests and analyzer must be rerun. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-18 — Desktop targeted validation result

User-local targeted Flutter tests passed all 37 tests across `task_service_test.dart` and `workspace_explorer_test.dart`; the `ScrollContext.mounted` compile regression is resolved in the tested revision. `flutter analyze` completed with 54 info/warning findings and no errors, including two unnecessary-cast warnings; analyzer remains non-clean. This is targeted test evidence only, not full Desktop or real Desktop E2E acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-18 — Project plan review and Resume Build (SOURCE IMPLEMENTED; NOT VALIDATED)

Generic provider-backed natural-language Project requests now stop after plan materialization and return `planning_review_required`. The plan and review documents are written under the configured project Workspace `.myagent/planning/` and `.myagent/architecture/`; lifecycle is stored in the project control plane and `.myagent/state/project-lifecycle.json`. Resume Build reloads and reconciles the validated plan, then delegates to the existing ProjectExecutionApplication. The Project API and Desktop Project Overview expose lifecycle/task data and a Resume Build action.

Tests were added for the plan-only gate, materialization, lifecycle state, Resume Build delegation and API. Tests, formatter, analyzer and real Desktop E2E have NOT RUN. No validation PASS is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/PROJECT_CREATION_CONFORMANCE_AUDIT_2026-10-18.md`, `docs/02_SYSTEM_ARCHITECTURE.md` and `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md`.

## 2026-10-18 — Provider planning correction feedback (implemented; local validation pending)

- Provider planning retry now receives bounded, allowlisted structural feedback for known validation failures; unknown failures receive a generic instruction. Raw provider payloads and dynamic validation details are not echoed into correction feedback.
- Added regression assertions for the correction feedback and for suppressing private error details.
- Implementation commits on `main`: `70747b1e7c0dbbbaff64594f22f9a8206b9ad870`, `ece703c29d068b2b387328241cc0c9c75e5b8c90`.
- Local test suite and Desktop/provider E2E have not been run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED pending local validation and diagnosis of the real provider response shape.

## 2026-10-19 — Resume Build interrupted-state recovery (implemented; validation pending)

Resume Build accepts persisted `building` and `verifying` lifecycle states so an interrupted backend run can re-enter the existing durable ProjectExecutionApplication recovery path. Lifecycle transition `verifying → building` is permitted. Source inspection only; tests have NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Resume Build duplicate-request guard (implemented; validation pending)

TaskRunner reserves a project synchronously before queueing Resume Build and rejects duplicate requests while the worker is queued/running. Reservation cleanup occurs on queue failure and worker exit. This guard is in-process only. Tests have NOT RUN; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Backend restart recovery follow-up (IMPLEMENTED; VALIDATION PENDING)

Bootstrap lifecycle checkpoints now use a file-backed store at backend/data/project_lifecycle_checkpoints.json instead of the in-memory store. Focused regression tests were added for reading a BUILDING checkpoint after store recreation and for explicitly resuming projects left in building or verifying. Tests have not been run in this environment. The existing startup recovery marks interrupted queued/running request records failed instead of replaying them. Per-project Resume Build duplicate protection is still in-process only; cross-process locking and actual task-level crash/replay recovery remain unverified. Phase 25.7 remains OPEN / NOT ACCEPTED. See docs/history/VALIDATION_LOG.md.

## 2026-10-19 — Backend restart recovery focused tests passed (USER-REPORTED)

The user reports 7/7 tests passing in test_project_lifecycle_persistence.py and 3/3 passing in test_task_runner_resume_guard.py from the backend virtual environment. This covers checkpoint read-after-store-recreation and explicit resume from building/verifying in focused unit tests, along with the in-process duplicate-request guard. These are not proof of a real process crash/restart during an active build or cross-process locking. Phase 25.7 remains OPEN / NOT ACCEPTED; see docs/history/VALIDATION_LOG.md.

## 2026-10-19 — CHAT/QUESTION response-only lifecycle fix (IMPLEMENTED; VALIDATION PENDING)

The RequestStateManager now recognizes the ExecutionEngine's `response_completed` status for valid CHAT/QUESTION text-only responses, validates the nested response envelope and empty Actions list, and stores the request as `completed` without entering Action execution. Regression tests were added for successful CHAT/QUESTION and fail-closed malformed payloads. Local backend validation and real macOS Desktop retest remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/protocols/REQUEST_LIFECYCLE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Desktop response-only result rendering (IMPLEMENTED; VALIDATION PENDING)

User-provided macOS evidence confirms a real CHAT response was captured and the task reached `completed`, but the UI omitted the text because it read legacy `data.execution.result` / `data.result` fields instead of the saved response-only envelope at `data.response.result`. The Desktop viewer now handles that envelope and has a regression widget test. Local Flutter validation and a second macOS E2E display check remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — ChatGPT composer submit confirmation follow-up (IMPLEMENTED; VALIDATION PENDING)

The latest Desktop run shows successful semantic admission but no confirmed ChatGPT conversation submission: `CHATGPT SEND NOT CONFIRMED`, keyboard fallback, and an empty response. Updated composer submit selectors and form-button diagnostics, and moved the request-count baseline before `requestSubmit()` to close a synchronous-request race. Commit: `d68634c9eb1a27e08cb890fd8c930a7ccc4ab8fd`. User-reported widget test success applies to the prior revision; the new bridge change and real macOS E2E are unvalidated. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — macOS CHAT retest succeeds (USER-REPORTED; PHASE ACCEPTANCE OPEN)

The developer reports the focused bridge suite (17 tests) and TaskExecutionViewer suite (11 tests) pass. The real macOS request `یک جمله در مورد هوش مصنوعی بگو` returned the expected Persian text: «فناوری‌ای است که به ماشین‌ها توانایی یادگیری، تحلیل اطلاعات و حل مسائل را می‌دهد.» Trace evidence for request `602ed98c-02d7-4b91-bc3a-f0617b475b5e` includes successful semantic admission (CHAT, fa, confidence 0.99, ops=0), completed network capture (`sseLength=6876`, extracted=true, 81 response bytes), and HTTP 200 for `POST /send`. Repeated stream-wait diagnostics were eventually followed by successful capture. This is user-provided validation evidence; no test was run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED until all acceptance criteria are satisfied. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Rich provider response rendering (IMPLEMENTED IN SOURCE; VALIDATION PENDING)

Desktop now routes task result presentation through `RichResponseRenderer` for Markdown/HTML-bearing responses, with an allowlisted HTML sanitizer, safe link handling, HTTP(S) image rendering, and readable fallbacks for unresolved provider-specific tags. Plain text remains selectable. Focused tests were added but not run by the assistant; dependency lockfile regeneration and local macOS validation remain required. See `docs/desktop/DESKTOP_ARCHITECTURE.md`, ADR-051 in `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Rich renderer compile-error follow-up (IMPLEMENTED; RETEST REQUIRED)

User-local test output found an Object-key typing error in `RichResponseRenderer` and a missing `matches` method inside `flutter_html 3.0.0`. The key conversion was corrected and `html` was pinned to `0.15.6` pending compatibility verification. Commits: `dc94dd1964a56f7d24d87b5d4b3287c67175da6d`, `a059a34ebb31a98d6a26764c4e0d19cb0392b088`. The reported focused tests failed to compile before these fixes; no post-fix test evidence exists. Run `flutter pub get`, focused tests, analyzer, and macOS rich-response E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — DIL layout response normalization (IMPLEMENTED IN SOURCE; VALIDATION PENDING)

A user-reported live answer exposed custom DIL wrappers such as `<box flex="1" gap={1}>` despite the rich renderer. The renderer now removes a narrow allowlist of known presentation wrappers before Markdown conversion, preserving their children, and omits icon metadata tags. Regression coverage was added using the reported response shape. This does not resolve image-search query components into real images or identify orphan image-description/dimension text. Local tests, analyzer and macOS E2E are still required; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — ChatGPT composer diagnostics (IMPLEMENTED; LOCAL RETEST PENDING)

The latest user-provided macOS trace shows provider submission failed before any conversation SSE was captured: no usable send target, no form, and empty response after timeout. The bridge now records privacy-safe composer state and geometry, input length and requested-text match as a boolean, disabled candidate count, form metadata, and page visibility/focus. This is diagnostic-only; no send-safety checks are bypassed. Source commit: 9a403347c3768d171c8c88bd4b9cf613bd38182d. User-local macOS retest is required. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Rich response DIL normalization (validation pending)

The Desktop rich-response renderer has a source-level normalization path for the observed raw-DIL recipe/checklist response: extract ingredient objects into readable Markdown, suppress known DIL state/loop syntax, normalize escaped newlines, and remove orphaned image dimension metadata. Regression tests were added. Tests/analyzer/formatting and real macOS rendering have not been run here. `AsyncImage query` still requires an image resolver to display a real image. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — CHAT response envelope fallback guard (validation pending)

TaskExecutionViewer now fails closed when a response-only CHAT/QUESTION envelope exists but its final candidate is rejected as semantic-admission payload, instead of displaying a legacy execution result. Focused Flutter tests and macOS E2E remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Rich renderer focused local validation (USER-REPORTED)

The developer reports that the renderer widget suite passes (7 tests) and TaskExecutionViewer suite passes (13 tests) after formatting `lib/widgets/rich_response_renderer.dart`. `flutter analyze` completes with 41 diagnostics: one warning and 40 info items, so it is not clean. This is terminal output supplied by the developer, not a run performed by the assistant. The focused suites do not prove full macOS rendering of live rich ChatGPT responses or real image-query resolution. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — CHAT skipped-mainline sentinel guard (validation pending)

The Desktop response-only validator now rejects the exact one-key JSON sentinel `{"skipped_mainline":true}` so it cannot be treated as a successful CHAT/QUESTION answer. A regression test was added. The source that emits this sentinel has not yet been identified, and local Flutter validation plus a real macOS E2E rerun are pending. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — ChatGPT placeholder rejection and focused validation (USER-REPORTED PASS)

The response-only validator now rejects the composer placeholder `Please enter your message` as transient UI state. The developer reports the targeted regression test passes, `webview_bridge_service_semantic_extraction_test.dart` passes (57 tests), and `webview_bridge_service_test.dart` passes (18 tests). These are focused local tests only; the live macOS rich-response E2E and actual image-query resolution remain unverified. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Semantic admission capture isolation (IMPLEMENTED; VALIDATION PENDING)

The ChatGPT WebView probe now separates generic conversation-stream diagnostics from semantic-admission capture: only a stream containing both intent_class and operations can update or complete the semantic candidate. A context-only stream with terminal metadata can no longer be mistaken for a completed semantic response. A focused regression test was added but has not been run by the assistant. Repeat focused Flutter validation and the real macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; see docs/history/VALIDATION_LOG.md.

## 2026-10-20 — Rich response image resolution implementation (LOCAL VALIDATION PENDING)

Desktop rich response rendering now attempts bounded Wikimedia Commons lookup for query-only DIL image components and renders resolved HTTPS images; unresolved queries retain readable text. An injectable resolver and regression test were added. Run the focused renderer and TaskExecutionViewer tests, formatter, and analyzer locally. Live macOS image resolution is not yet verified; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Semantic-admission capture fallback (LOCAL VALIDATION PENDING)

A user macOS trace showed a completed generic ChatGPT SSE stream but no semantic contract extraction, followed by `response_timeout`. The bridge now inspects the generic completed SSE when the dedicated semantic buffer is empty, with bounded chunk fallback, and a regression test covers semantic JSON extraction from that stream. This does not prove the intended NLU prompt was received or that the request now succeeds. Run focused Flutter tests, formatter/analyzer and real macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; details in `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Generic SSE regression fixture correction (LOCAL VALIDATION PENDING)

The new generic-SSE extraction test was failing because its fixture used literal `\\n` text between SSE records rather than actual line breaks. The fixture now uses newline delimiters and a terminal newline. This is a test-fixture fix only; it does not establish that live semantic admission or rich response rendering works. Rerun focused Flutter tests and the real macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Generic SSE completion fallback (LOCAL VALIDATION PENDING)

Aligned semantic-admission diagnostics and terminal-state detection with the generic `latest_sse` extraction fallback: when `semantic_sse` is empty, the completed generic capture can now supply both the response candidate and its completion state. This is not yet validated by local Flutter tests or real macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Generic SSE fallback focused validation (USER-REPORTED PASS)

User-reported macOS results: `webview_bridge_service_semantic_extraction_test.dart` passed all 58 tests; `webview_bridge_service_test.dart` passed all 18 tests; `dart format` completed for the bridge service and semantic extraction test. `flutter analyze` reported 52 warning/info diagnostics and is not clean. This confirms the focused regression suites only, not live ChatGPT response capture, real image-query resolution, or full macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — CHAT SSE diagnostics fixture correction (LOCAL RETEST REQUIRED)

Fixed the CHAT SSE diagnostics regression fixture: it now uses actual newline delimiters between SSE records rather than literal `\\n` text. The user's local run showed the malformed fixture was parsed as one invalid JSON data line, leaving the extracted response count at zero. The test-only correction is committed directly to `main`; focused tests and real macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Composer submission guard (LOCAL RETEST REQUIRED)

Following the user-reported live E2E failure (semantic admission accepted as CHAT, then the separate CHAT interaction yielded a 25-character rejected candidate), the WebView composer insertion now dispatches input/change events and verifies exact prompt equality before Send. Mismatch triggers bounded repair and prevents submission if the requested text cannot be confirmed. This is a source-level fix, not proof of live provider success; no local tests, formatting/analyzer, or macOS E2E were run here. Phase 25.7 remains OPEN / NOT ACCEPTED; see docs/history/VALIDATION_LOG.md.

## 2026-10-20 — Composer repair control-flow correction (RETEST REQUIRED)

The latest user trace showed composer text length matched the requested prompt and `composer_matches_requested_text=true`, yet the bridge reported `composer-text-mismatch-timeout` and no conversation request was observed. The previous implementation returned unconditionally after repair even when repair succeeded. Commit `3de8515ed05c1b982ad3e396b2a8575b30441588` now proceeds to the send path after verified repair and retries only when repair fails. Local validation after this correction is pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-21 — Framed semantic fixture correction (LOCAL RETEST REQUIRED)

The user's focused test run failed only in `accepts framed semantic JSON while preserving request markers` (70 passed, 1 failed). Source inspection showed the test fixture used literal backslash-`n` delimiters, not actual line breaks. Corrected both framed semantic fixtures in commit `7767cd2d013ff0752b8bc87c68b7ab7e47aee08c`. The fix changes the test fixture, not validator behavior; formatting, focused Flutter tests, and live macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

### Latest update — 2026-10-22

- User-reported focused backend tests on commit `894273c8b35c5a9c019430bbc0f28e6c42cf1323`: 42 passed, 3 failed, and 3 subtests passed. Failures exposed prompt/test contract mismatches.
- On `main`, clarified that first-stage CHAT/QUESTION classifications require an empty operations array unless a concrete operation is explicitly requested; updated the related assertions to match the intended prompt contract.
- Follow-up commits: `4960c5114b72614d6f7be4b702008ec58019c0ef` and `51f46ee20b92b1218c439f43e58235d5e1e5e44c`.
- Validation is pending a fresh local run. Do not claim the Tesla E2E is fixed; Phase 25.7 remains OPEN / NOT ACCEPTED.

## Latest Desktop UI/UX change — responsive shell navigation (2026-10-22, VALIDATION PENDING)

The app-shell navigation now reduces to icon-only controls on narrow windows and prevents overlapping navigation pushes among Projects, Providers, and Task History. A focused narrow-window widget regression was added. Implementation: `ef85794bfa880803de80b80e6f7666feda238369`; test: `03ee822f750683c0ed8224058f4737697e37e309`. Flutter formatting, focused tests, analyzer and visual desktop validation have not yet been run. This is presentation/navigation-only and does not change provider integration or backend contracts.

## 2026-10-23 — Native runtime package manifest contract (implemented in source; validation pending)

Added a bounded manifest parser and platform-target selector for Windows/macOS x86_64/arm64. It enforces HTTPS with an explicit host allowlist, digest syntax and package-size bounds, and refuses ambiguous package selections. No downloads or installation are enabled: signature verification, trusted-key/rotation policy, user consent, staging/rollback, and real-runtime validation remain pending. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-23 — Native inference focused regression (USER-REPORTED PASS)

The user reran the eight focused backend unittest modules after fixing the macOS shell fixture: **62 tests passed in 2.716s**. See `docs/history/VALIDATION_LOG.md` for scope and attribution. This does not validate real GGUF generation, runtime package download/install/activation/rollback, or Desktop/Provider E2E. Native inference acceptance and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — User-reported native inference validation

Six focused backend unittest modules passed in the user's local environment: `Ran 59 tests in 0.026s — OK`. See `docs/history/VALIDATION_LOG.md` for the exact command and scope. This does not validate real GGUF inference, accelerator behavior, runtime installation/activation/rollback, or Desktop/Provider E2E. Native Inference acceptance and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Runtime updater filesystem-boundary hardening (VALIDATION PENDING)

Security review identified and addressed two path-symlink risks in the explicit runtime staging primitive: `.staging` redirection and reuse of a symlinked existing version directory. Focused regression tests were added, but local validation is pending. No production downloader/startup wiring or runtime acquisition was enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Bounded runtime download transport (VALIDATION PENDING)

Added an explicit HTTPS-only runtime package downloader that refuses redirects, uses a finite timeout, checks declared content length when available, and enforces exact bounded response size; focused tests were added. The downloader is not wired into runtime acquisition and has not been locally validated yet. Production trust-root provisioning, artifact provenance, UI consent and end-to-end installation/rollback remain open. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Focused native inference regression result (USER-REPORTED PASS; ONE SKIP)

The developer reports that the focused llama.cpp/GGUF suite passed locally: 29 tests in 2.006s, with one skipped test. The exact command and scope are recorded in docs/history/VALIDATION_LOG.md. The skip reason was not supplied. This does not prove real-model generation or Desktop/Provider integration. Next: identify the skip reason and, when explicit local runtime/model inputs are available, run the opt-in real-runtime smoke test. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED; runtime acquisition remains disconnected from startup.

## 2026-10-24 — Candidate-bound runtime consent contract (SOURCE IMPLEMENTED; VALIDATION PENDING)

The runtime updater now requires a consent decision bound to the verified manifest sequence/digest and the exact candidate fingerprint, including package integrity and license/provenance metadata. Mismatched consent and incomplete review metadata fail closed before download; decline causes no download or install-root creation. Focused updater regression tests were authored but not run by the assistant. This contract is not wired to Flutter approval controls or an end-to-end revalidation/update lifecycle. Production trust/endpoint config, app-owned replay-state lifecycle, and executable health-check policy remain blocking. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, and `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Post-consent candidate revalidation guard (SOURCE IMPLEMENTED; VALIDATION PENDING)

The runtime updater now requires a fresh trusted-manifest callback after candidate approval and before download, compares the refreshed candidate fingerprint to the exact consented fingerprint, and fails closed on refresh errors or candidate changes. Tests were authored but not run by the assistant. This is not yet connected to the live catalog endpoint or Flutter UI; acquisition remains disabled. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, and `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — macOS Debug backend state-root handoff (SOURCE/TESTS COMMITTED; VALIDATION PENDING)

In Debug builds, macOS `AppDelegate` searches for a source checkout and launches its existing Python virtualenv backend with explicit app-managed state/runtime/model roots. Locator XCTest cases cover valid ancestor discovery, incomplete checkout and symlink rejection. Local validation remains pending; this is not evidence of real Desktop E2E or model generation. Windows launcher support and Native Inference / Phase 25.7 acceptance remain open.

## 2026-10-24 — Local AI provider UX slice (USER-REPORTED FLUTTER PASS; DESKTOP E2E OPEN)

Local AI setup no longer contains prompt/chat controls. Settings → Providers offers `Add Local AI Providers` for detected Ollama models, downloaded GGUF files inventoried through a read-only managed-store endpoint, and a user-selected GGUF file. The main chat composer has a compact selector of enabled provider definitions; Web task requests receive the selected provider ID, and Local selections use the existing Ollama/GGUF inference endpoints. Local user/assistant messages are appended through the existing conversation-store API. The developer reports the focused provider-selector test and full Flutter suite (395 tests) passed; `flutter analyze` reports 116 issues, mostly informational, including one warning, so analyzer is not clean. These are user-reported local results. Actual Desktop/provider inference E2E and real model generation remain unverified; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Native model review consent invalidation (VALIDATION PENDING)

The Native Inference screen now clears the reviewed artifact and explicit download consent if the repository ID, pinned revision, or filename changes, and locks these inputs while review/download is active. This prevents stale review details from appearing to authorize modified inputs; it does not enable Runtime installation or generation. Source commit: d99837e5770e7cffc1ef9e930cfc8f8837bb2905. Local Flutter validation is pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; see docs/desktop/LOCAL_AI_SETUP_SCREEN.md and docs/history/VALIDATION_LOG.md.

## 2026-10-24 — Runtime install-root symlink guard (VALIDATION PENDING)

The updater constructor now rejects a configured install-root leaf symlink before path resolution and rejects an existing non-directory root. Regression test added; local execution remains pending. This is a narrow path-hardening measure and not a complete TOCTOU defense. Runtime acquisition remains disabled; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. Evidence: docs/history/VALIDATION_LOG.md.

## 2026-10-24 — Runtime install-root guard validation (USER-REPORTED PASS)

Developer-reported local checks passed: 16/16 runtime updater tests, backend inference compilation, and `git diff --check`. The symlinked-install-root regression is covered. These results do not establish production acquisition, complete TOCTOU resistance, packaged macOS readiness, or real model inference. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; see docs/history/VALIDATION_LOG.md.

## 2026-10-25 — Runtime install request schema prerequisite added (VALIDATION PENDING)

Added a strict Pydantic v2 wire model for candidate-bound runtime consent and negative/positive request-schema tests. This is only a prerequisite: no runtime-install HTTP endpoint was added or connected. The runtime catalog remains review-only and the checked-in macOS acquisition config remains `{}`. Production trust configuration, replay-state provisioning, supported schema-v2 installer lifecycle, explicit consent orchestration, health-check/rollback, model/runtime integration and packaged end-to-end evidence remain open. The developer reports the latest pre-change `tests.test_runtime_update` run passed 21/21 with compileall and diff-check clean; the new request-model tests have not yet been run. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-25 — In-screen local GGUF prompt runner (VALIDATION PENDING)

The Native Inference screen now lists app-managed GGUF models, selects a just-downloaded artifact, and offers a one-prompt/response runner using the existing GGUF generation API. This improves model-to-inference handoff but requires an already-configured compatible runtime and is not a persistent chat. No Flutter tests, analyzer, or real-model smoke test have been run for this source change. Runtime acquisition remains disabled; release trust configuration is still `{}`, and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-25 — Local GGUF prompt service tests added (VALIDATION PENDING)

Added Desktop service regressions for the in-screen local prompt runner's GGUF request/response contract and pre-network rejection of blank prompts. These tests have not been run locally. Runtime acquisition remains disabled, and no real-model inference or Phase 25.7 acceptance is claimed.

## 2026-10-25 — Runtime operation persistence/cancellation validation (USER-REPORTED PASS)

The developer reports 9/9 runtime install operation tests and 35/35 native inference API tests passed locally; the cross-manager persisted-cancellation regression is included. `compileall` and `git diff --check` were also issued with no errors shown/reported. This evidence is developer-reported, not independently executed by the assistant. It does not prove crash-resume, operation-state restoration after UI navigation/relaunch, trusted production acquisition, packaged install/activation/rollback, or real GGUF inference through the Provider Router. The acquisition config remains empty/fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — Desktop runtime operation observer recovery (VALIDATION PENDING)

Implemented process-lifetime recovery of runtime-install progress observation after screen navigation: the service retains the opaque operation UUID and the recreated screen attempts to resume polling. Added a service regression, not yet run locally. Full app-restart persistence, backend crash-resume, trusted release provisioning, packaged installation and real inference remain open. Runtime acquisition remains fail-closed. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — Release-side runtime artifact inspector (VALIDATION PENDING)

Added `backend/scripts/inspect_runtime_artifact.py` to inspect a locally downloaded ZIP/TAR.GZ without extraction or execution, reject unsafe archive member paths/types and excessive declared unpacked size/member count, verify the expected entrypoint is present, and report measured SHA-256 and size metadata for a reviewed manifest draft. Focused tests were added but have not been run. This does not prove upstream provenance or enable runtime trust; official reviewed artifacts, public trust configuration, and a signed manifest endpoint remain outstanding. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`.

## 2026-10-25 — Unsigned Runtime Manifest v2 draft generator (VALIDATION PENDING)

Added `backend/scripts/prepare_runtime_manifest_v2.py` to combine locally measured archive metadata with explicit operator-provided release, platform, source, license, provenance and allowlist inputs; it validates the assembled payload against the existing v2 contract and emits an unsigned draft. Focused tests were added but not run. This tool does not assert provenance, sign manifests, or enable runtime acquisition. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`.

## 2026-10-25 — Unsigned Runtime Manifest v2 draft generator (VALIDATION PENDING)

Added `backend/scripts/prepare_runtime_manifest_v2.py` to combine locally measured archive metadata with explicit operator-provided release, platform, source, license, provenance and allowlist inputs; it validates the assembled payload against the existing v2 contract and emits an unsigned draft. Focused tests were added but not run. This tool does not assert provenance, sign manifests, or enable runtime acquisition. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`.

## 2026-10-25 — llama.cpp release-tooling validation update

Developer-reported local focused suite passed: 13 tests in 0.337s, `OK`, covering the source audit, archive inspector, unsigned manifest draft, and Ed25519 signer. This is unit-test evidence only; reproducible binary builds and source linkage/provenance are not yet established. Runtime acquisition remains fail-closed, and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — llama.cpp native build packager added (VALIDATION PENDING)

Added a release-side script to build `llama-cli` from an exact clean upstream checkout and package the staged install tree into a TAR.GZ with normalized archive metadata, plus focused regression tests. Local test/build validation is pending. Toolchain versions are not yet pinned, so binary reproducibility is not claimed; source linkage, provenance, and runtime trust remain unverified. This initial builder is native-only for macOS/Windows. Runtime acquisition stays fail-closed and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

## 2026-10-25 — llama.cpp packager focused tests passed (developer-reported)

The developer reports 18 focused release-tooling tests passed in 0.928s (`OK`), and `compileall` plus `git diff --check` completed without reported errors. These tests do not establish a native build, reproducible binary, real GGUF inference, or runtime install/rollback E2E. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

## 2026-10-26 — Provider credential regression validation evidence

The developer reports that the focused provider credential resolver and secret-store suite passed locally: 14 tests, `OK`; the related `compileall` and `git diff --check` commands reportedly completed without errors. This is user-reported evidence and was not independently executed by the assistant. The change suppresses underlying lookup/cleanup exception chains but does not prove application-wide secret-safe logging. See `docs/history/VALIDATION_LOG.md` and the persistent implementation checklist. Project/task persistence audit remains open.

## 2026-10-26 — Project restart test assertion correction (VALIDATION PENDING)

A tautological assertion in the project restart recovery test was replaced with an expected-state comparison (commit `d65f3b2d83d41858a2831f4c6fe7c171bb6e37bc`). Local validation remains pending; this test-only correction does not establish end-to-end restart/resume acceptance. See the checklist and validation log for the required commands.

## 2026-10-26 — Project restart recovery validation update

The developer reports 24 focused restart/resume and lifecycle persistence tests passed locally in 0.041s (`OK`); targeted `compileall` and `git diff --check` returned without reported errors. This is user-supplied evidence, not assistant-executed validation, and does not establish full Project/Task API or process-restart E2E. See `docs/history/VALIDATION_LOG.md` and the implementation checklist.

## 2026-10-26 — Corrupt plan projection recovery test added (VALIDATION PENDING)

Added a regression proving the existing materializer reconciliation method can replace an invalid JSON plan projection using the durable Control Plane payload while preserving durable state. Test commit: c1b10b2b2b189c1ddb86011df9bbdfaec88cffa5. Local validation is pending. Project/Task lifecycle acceptance remains OPEN.

## 2026-10-26 — Project plan reconciliation symlink regression (focused test pass)

A new focused regression asserts that the reconciliation-only repair path refuses a symlinked canonical `project-plan.json` and does not mutate the outside target. Developer-provided local output reports the focused admission suite passed 7/7 tests in 0.033s, `OK`; the assistant did not independently execute it. The six-module Project/Task suite, targeted `compileall`, and `git diff --check` remain pending for this revision. No production code changed. and Project/Task lifecycle acceptance remains OPEN. Commit: `cd58bf58263e818f70d7ecf5b01045200d9d7058`.

A new focused regression asserts that the reconciliation-only repair path refuses a symlinked canonical `project-plan.json` and does not mutate the outside target. This adds coverage for an existing WorkspaceManager security guard; no production code changed. Local validation is pending. and Project/Task lifecycle acceptance remains OPEN. Commit: `cd58bf58263e818f70d7ecf5b01045200d9d7058`.


## 2026-10-26 — macOS minimum support decision
The product minimum for MYAGENT Desktop is **macOS 15 Sequoia**. All 12 explicit Xcode build-configuration deployment target settings have been updated to 15.0; `LSMinimumSystemVersion` is sourced from `MACOSX_DEPLOYMENT_TARGET`. Native XCTest, Flutter tests, analyzer, effective build settings, and packaged Info.plist validation for the permanent 15.0 configuration remain pending. The prior 12/12 XCTest report used a temporary 12.0 override and does not validate this configuration.


## 2026-10-26 — Desktop WebView string-lint cleanup (VALIDATION PENDING)

Targeted string-composition lint edits were committed to the two WebView bridge test files (`c95052bcc032c70e71de93c6acee3cd351f93cae`, `da55c0271acda6d1b53359c6f4e897006632e989`). Latest user-provided baseline before these edits was 23 analyzer info findings and 414/414 passing Flutter tests. Latest revision is not locally validated; rerun `flutter analyze --no-pub` and `flutter test` from `desktop/`. Four JavaScript-string escape findings remain unmodified.


## 2026-10-26 — WebView test lint validation update

Latest developer-reported `flutter analyze --no-pub` output contains 17 info-level findings, down from 23; `flutter test` reports 414/414 passed. Remaining findings: four embedded-JavaScript string escape lints in `webview_bridge_service.dart` and thirteen string-composition lints in `webview_bridge_service_semantic_extraction_test.dart`. The assistant has not run local Flutter commands. Terminal `TASK QUEUED: success=false status=invalid_request` / `TASK REJECTED: success=false` messages remain undiagnosed.


## 2026-10-27 — Local-only Runtime distribution policy (SOURCE UPDATED; VALIDATION PENDING)

- Product direction clarified: MYAGENT's runtime catalog is intended to download a user-selected inference engine and install it on the user's own device; 'local' describes installation/execution location, not a prohibition on network downloads.
- Native Inference status reports `runtime_distribution.mode=catalog_download_local_install` and `install_scope=user_device`. Acquisition remains disabled until trusted catalog configuration is provisioned; this is an operational security gate, not a change to the intended product flow.
- `docs/protocols/LOCAL_RUNTIME_SETUP.md` documents the catalog-to-local-install flow and fail-closed requirements. No runtime acquisition or target-machine generation was validated in this change; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Official runtime source discovery architecture

The internal runtime source catalog now identifies the official llama.cpp repository and release API. The read-only `/api/v1/native-inference/runtime-catalog/official-sources` endpoint discovers release assets and conservatively matches target metadata. Discovery candidates are always non-installable; signed-manifest verification and the existing local installer remain mandatory. Tests and static validation for this slice are pending. Production trust configuration and real target-machine install-to-generation evidence remain missing; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Runtime discovery validation gate prepared

Added focused API tests for the official-source discovery route and documented the local validation commands plus the complete target-device release acceptance gate. The assistant environment could not clone GitHub because DNS/network access was unavailable, so no test execution is claimed. Developer local validation remains pending, and actual Apple Silicon Metal install-to-generation evidence is still required.


## 2026-10-27 — Developer-reported tests passed; native E2E still pending

The developer reported 38 focused unit/API tests passing, with compileall and diff-check clean. This evidence is specifically developer-run. It does not establish real llama.cpp artifact build/install or GGUF inference on Apple Silicon. The next engineering gate is integration of reviewed official-source selection with signed-manifest release preparation while preserving the signed manifest as the only install authority. Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-10-27 — Current Mac toolchain assessment added (builds pending)

- Added a read-only environment evaluation script for the current Apple Silicon Mac; it emits a local JSON report and does not change the pinned baseline.
- Developer-reported Xcode 27.1 / SDK 27.0 and installed tool versions differ from the candidate baseline; CMake and Ninja are absent. The assessment script has not yet been run locally as independent evidence.
- No native engine build, CoreML/Metal provider check, model-backed smoke test, signing or packaging is claimed. All four engines remain `not_packaged`; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.
- Next step: run the environment report, resolve prerequisites under an explicitly reviewed candidate toolchain, then build and smoke-test each pinned engine before any baseline promotion.


## Native Inference update — 2026-10-27

The GGUF generation endpoint now fails closed with HTTP 503 / `BUNDLED_RUNTIME_NOT_VERIFIED` until app-bundle provenance, signature/digest verification, and real generation evidence are available to the backend. Request shape validation remains active. Ollama generation is independent and unchanged.

Implementation: `7bb5adc22902a4560f70946634b9697927c0a5ea`. Regression tests added in `c56423c72732f607c110165fc15b1f1126a22627`. Local Python/Flutter/macOS validation has not been run; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-28 — قرارداد Local AI Setup و Model Lifecycle (CONTRACT RECORDED; IMPLEMENTATION NOT STARTED)

- قرارداد canonical و جزئیات الزامی UX/API در `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md` ثبت شد؛ مستند تخصصی UI نیز به آن ارجاع می‌دهد.
- محدودهٔ صفحه به سه بخش محدود است: System & Inference Engines، Model Storage و Models؛ مدل‌ها باید به صورت Grid با pagination حداکثر ۲۰ کارت، Downloaded/Discovery، provider filter واقعی Hugging Face/Ollama، انتخاب فایل محلی، و دانلود با progress واقعی و cancellation سمت backend ارائه شوند.
- باگ status reason code که `BUNDLED_RUNTIME_NOT_VERIFIED` را حتی در حالت verified گزارش می‌کند، باید اصلاح و تست regression شود. integrity verification از real generation readiness مستقل است.
- ثبت مستندات به معنی پیاده‌سازی یا validation نیست. Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

## 2026-10-28 — قرارداد Local AI Setup و Model Lifecycle (CONTRACT RECORDED; IMPLEMENTATION NOT STARTED)

- قرارداد canonical و جزئیات الزامی UX/API در `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md` ثبت شد؛ مستند تخصصی UI نیز به آن ارجاع می‌دهد.
- محدودهٔ صفحه به سه بخش محدود است: System & Inference Engines، Model Storage و Models؛ مدل‌ها باید به صورت Grid با pagination حداکثر ۲۰ کارت، Downloaded/Discovery، provider filter واقعی Hugging Face/Ollama، انتخاب فایل محلی، و دانلود با progress واقعی و cancellation سمت backend ارائه شوند.
- باگ status reason code که `BUNDLED_RUNTIME_NOT_VERIFIED` را حتی در حالت verified گزارش می‌کند، باید اصلاح و تست regression شود. integrity verification از real generation readiness مستقل است.
- ثبت مستندات به معنی پیاده‌سازی یا validation نیست. Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED است.



## 2026-10-28 — Local GGUF import implementation (SOURCE UPDATED; VALIDATION PENDING)

- Local GGUF file import is wired from the Flutter Model Storage section to a streamed backend endpoint. The backend inspects metadata before publishing and refuses overwrites; source files remain untouched.
- New backend/Flutter regression tests are authored but have not been run locally. This does not prove generation readiness. Phase 25.7 remains OPEN / NOT ACCEPTED.
- Implementation commit: `2fe375dec54bde272ba9f12934512b6ca45f1a49`. Details: `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, and `docs/history/VALIDATION_LOG.md`.
\n\n## 2026-10-30 — Hugging Face resumable package acquisition (BACKEND SOURCE UPDATED; UI/VALIDATION PENDING)\n\n- Added a revision-scoped package downloader that stores files under a deterministic per-model directory, validates each filename/digest/optional size, retains `.myagent.partial` bytes after cancellation, resumes with HTTP Range, rejects invalid `Content-Range`, re-hashes the completed file, and publishes without overwriting an existing destination.\n- Added a bounded in-process package task manager and API endpoints to start/retry a reviewed file set, list/get task state, and cancel the active task. One accepted package request represents explicit consent for the complete file list at the pinned revision; each file is re-reviewed by the backend and its SHA-256 is compared before task creation.\n- Added focused contract tests for revision-specific storage paths, symlinked roots, traversal and metadata validation. These tests have NOT been executed in a local backend environment.\n- Important remaining gaps: task history itself is process-local (partial file bytes and the pinned package manifest persist, but task IDs/state do not survive process restart); Flutter Discovery cards are not yet wired to the package endpoints; Downloaded Models inventory/preparation/Ready lifecycle is not yet integrated. No model is marked Ready by this code.\n- Local Python tests, API tests, Flutter tests/analyzer, formatting, macOS build, and real multi-file/resume/cancel/restart tests were not run. Status remains PARTIAL / NOT ACCEPTED.\n\n

## 2026-10-30 — Hugging Face package lifecycle update (SOURCE UPDATED; VALIDATION PENDING)

The Hugging Face multi-file package downloader now performs bounded GGUF metadata inspection after digest/size verification and before writing its atomic completion marker. Managed inventory exposes the inspected metadata and continues to fail closed for Ready/generation. Task snapshots are atomically journaled per pinned package; backend restart restores in-flight tasks as interrupted while retaining partial bytes for retry/resume. A focused restart recovery regression test was added but has not been run locally. The package/UI/API integration and real download/restart acceptance remain open. See docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md and docs/history/VALIDATION_LOG.md. Phase 25.7 remains OPEN / NOT ACCEPTED.


- Task recovery additionally validates bounded journal size/schema, pinned repository/revision, every persisted file entry, progress counters, and model-store symlink boundaries. Local validation remains pending.

- Discovery Models task labels now use opaque rounded semantic-color fills with near-white same-hue text; no border or glass/translucent effect. Source is updated and local Flutter validation/visual verification remain pending.

- Discovery task labels now use intrinsic text width, compact all-side padding, more vivid semantic hues and a two-tone jelly gradient with a restrained color shadow. Text whitening is reduced and no border is present. Local validation remains pending.


## 2026-10-31 — Remove home header connection controls (SOURCE UPDATED; VALIDATION PENDING)

- The MYAGENT home header now retains only its brand label; Connected/Offline and the adjacent Refresh connection control are removed.
- Removed the header-only backend health-check state/method and unused HTTP import. Task and conversation request/error handling remain unchanged.
- Source commit: `c13372eda7eb23b95248ce26428df58664d66e57`; focused widget test commit: `25e810c86b5ddae8c31dd7030ea33ff3d479e569`.
- Dart formatting, focused/full Flutter tests, analyzer, macOS build, and visual QA remain pending.

## 2026-10-31 — CU-01 — Chat Composer and Backend request-intent wiring

- Composer Computer Use state is now owned by AgentShell and controlled by AgentHome; the web-search toggle retains its prior local behavior.
- Provider-backed Chat sends the explicit `computer_use_enabled` boolean (default `false`) with the selected provider and conversation ID. The one-turn value is captured and reset after submission; new/opened conversations reset it as well.
- When the selected provider is Local and Computer Use is enabled, Chat refuses the send with an explanatory message. The Local inference path is intentionally not modified in CU-01.
- Backend rejects non-boolean values and requires exactly one selected provider when enabled. The flag is stored in RequestState and propagated through deferred TaskRunner execution. No proposal, approval, OS action, or Workspace execution path is invoked by this batch.
- Workspace non-regression is binding: this change adds a Chat request path only; no Workspace Computer Use runtime, adapter, policy, or execution code was changed.
- Source commits: `23b067ff9c05fc674fbabde8779f21a8476ef2e9`, `df5f98c31e9091646a8f221d6a2e275945d9bd1b`, `1f0a57093fef914576a402b7402434914eec6c35`, `2341dab6445b64a898639da041158c14c5736f63`, `b2f226278f933f5f69cda0f17ff213844501a39e`, `b1c58f824d18afbee9d98b26cda6852c47766435`, `fa73d95ba32843f28b1a4890e6838f8181bec095`, `1af590883ff0c06e6fc087afcdec5b50f47f3a96`, `f6d4b9703abb5f9ecd642af95df8278155f83ee5`, `557f29f1f1a0284853cbeb97ebb35f2898d50fff`, `223c9e36903e06b14d9996d43acfcd44a8d94582`.
- Local validation: NOT RUN. Focused Backend/Flutter tests, full suites, analyzer, macOS build and explicit Workspace Computer Use regression checks remain required. No PASS is claimed.
- Canonical contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; ADR-069 remains the architecture decision.

## 2026-11-01 — CU-04C cancellation/admission and Desktop auth focused validation update

- Developer-reported local Backend validation: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v` — **18/18 PASS**, including the three cancellation/admission boundary cases.
- Developer-reported `python -m compileall agent api tests` completed without errors.
- Auth-aware Flutter BackendSupervisor test repair committed on `main`: `d2320fc631aa1451207a7d6b152011b5a0c48999`. Developer then ran `flutter test test/backend_supervisor_test.dart` — **3/3 PASS**.
- These are focused, user-reported results, not a full Flutter-suite pass. An earlier full Flutter run had three failures in this test file before the repair; the full suite must be rerun.
- CU-04C remains PARTIAL / NOT ACCEPTED: macOS Debug/Release validation, full Flutter suite, analyzer follow-up, cooperative cancellation, Accessibility/Screen Recording permission tests and Workspace regression remain outstanding. OS Action execution remains disabled. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.


## 2026-11-01 — Computer Use focused Backend regression validation

The approval API regression suite (13/13) and local inference envelope test class (6/6) have been reported passing locally after test-fixture corrections on `main`. The fixes align test request states with the required opted-in identity and provide canonical conversation ownership/request registration in local inference fixtures; production security and execution boundaries were not weakened. This is focused Backend validation only, not a full Backend or product acceptance pass. Computer Use OS execution remains disabled. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.


## 2026-11-01 — Computer Use / Native Inference integrated regression validation

A developer-reported integrated Backend regression batch covering Computer Use composition/contracts, macOS adapter boundaries, execution use case, approval API, Native Inference API, and request-state persistence passed **98/98 tests** (2.946s). This is focused subsystem validation, not a full Backend or product acceptance pass. Computer Use OS execution remains disabled and CU-04C remains PARTIAL / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — Request lifecycle / TaskRunner focused validation

- Developer-reported isolated Backend regression batch: **49/49 PASS** across TaskRunner composition, Request Lifecycle, response contract, RequestWorker lifecycle and reliability (1.432s). Tests used a temporary RequestStore, leaving persistent local `data/` request records untouched.
- Developer-reported `python -m compileall agent api` completed without errors. This is focused subsystem validation only; full Backend and product acceptance remain outstanding. Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — Integrated Computer Use / Native Inference / Request Lifecycle validation

The developer-reported integrated Backend regression batch covering 12 modules passed **147/147 tests** (4.445s, unittest `OK`) using a temporary RequestStore for the default request-data path. The final test-only correction advances the persistence fixture to `queued` before cancellation, consistent with the lifecycle contract (commit `36f53fdd1ca6637e1cda8ca37320d92fa447a470`). `python -m compileall agent api` was also reported successful. This is focused integrated validation, not full Backend or product acceptance; Computer Use OS execution remains disabled and CU-04C remains PARTIAL / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — Batch 2 cancellation integration validation update

- Developer-reported local focused validation passed: Backend **41/41** tests plus `python -m compileall agent api tests`; Flutter **63/63** tests across NativeInferenceService, TaskService, and AgentHome cancellation widget targets.
- Flutter analyzer reports 34 warning/info findings; analyzer follow-up is still open and no clean-analyze claim is made.
- This evidence validates only the named focused suites and compile check. Full suites, macOS Debug/Release acceptance, device-level cancellation behavior, and Workspace regression remain separate gates. Computer Use OS execution remains disabled.
- Full evidence and exact commands: `docs/history/VALIDATION_LOG.md`.


## 2026-11-02 — llama.cpp Dolphin model-backed generation locally exercised (USER-REPORTED PASS)

- The pinned macOS candidate `llama-cli` loaded the developer's existing `~/.myagent/models/dolphin3-ollama.gguf` (GGUF v3, 292 tensors, 77 metadata entries, 4.58 GiB; runtime `Q4_K - Medium`) and generated non-empty text. A separate interactive session also handled a second prompt.
- Developer-supplied verbose output shows MTL0 KV-cache placement, MTL0 compute allocation, and Metal kernels compiled/loaded; reported generation throughput was about 19.9–20.2 tokens/s. Exact model weight-layer offload count is not established by the excerpt.
- This is a focused user-reported model-backed smoke test, not full performance/quality validation or product acceptance. Candidate remains NOT ACCEPTED; app staging/signing/notarization and readiness promotion remain open. Qwen 27B NVFP4 remains untested. Details: `docs/history/VALIDATION_LOG.md` and `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md`.


### Supplemental result — Dolphin 33/33 GPU-layer offload confirmed (2026-11-02, USER-REPORTED)

- Follow-up verbose-log lines explicitly report `offloaded 33/33 layers to GPU`, including 31 repeating layers and the output layer. The same log reports a 4403.50 MiB MTL0-mapped model buffer and a 281.82 MiB CPU-mapped model buffer.
- This confirms full model-layer offload to Metal for the tested Dolphin run on the Apple M4 candidate. It does not imply all runtime allocations are GPU-resident or establish support for Qwen NVFP4. Candidate remains NOT ACCEPTED pending remaining product acceptance gates. See the validation log and macOS inference build audit.


## 2026-11-02 — macOS Xcode candidate staging path audited; packaged-app test is next

- Repository source already wires `Stage Inference Engine Candidates` into `Runner.xcodeproj` after Python Backend packaging and before outer-app signing. The stage script verifies and signs the three current candidate executables, creates an interim inventory with readiness false, and refuses to overwrite an existing payload. README documentation was corrected; no code behavior change was needed for this step.
- The Xcode phase must receive the exact candidate path via `MYAGENT_ENGINE_CANDIDATE_ROOT` because more than one local candidate may exist. Release fails closed without a candidate; Debug may proceed without one but keeps Native Inference unavailable.
- Packaged Backend receives the actual app bundle path; bootstrap resolves only the bundled `llama-cli`, and the GGUF API verifies the staged inventory, source pin, digest, signatures and arm64 before execution. Native Inference UI supports importing an existing GGUF into managed storage without moving/deleting the original.
- Next local validation: build into a fresh isolated output directory with the exact candidate path; inspect the staged payload and outer/nested signatures; launch that fresh app; import the existing Dolphin GGUF and generate a short response from the Native Inference screen. This source audit is not build/test evidence. The two-engine candidate remains NOT ACCEPTED, and the four-engine release audit/readiness remain open.


### CU-BD-03B capability-matrix test alignment — 2026-11-03

The macOS adapter's supported-capability regression fixture now includes the already-implemented `IMPORT_PAYLOAD` action. This is a test expectation correction only. The developer-reported pre-fix full Backend run had one stale-expectation failure (2,266 tests, 10 skipped); focused and full local validation must be rerun against commit `75d02ac42179835d20a3b3656ce7ed09478a9523` before this regression can be marked PASS. Computer Use execution remains disabled.


## 2026-11-03 — CU-BD-03B Preview visual smoke confirmation

- Developer confirmed the real macOS Preview window opened and visibly rendered the red-and-blue checkerboard PNG. The prior human visual-confirmation sub-gate is closed.
- Developer-reported focused Backend tests: 57/57 PASS; compileall and diff-check reported clean. Real Preview automated smoke: 1/1 PASS, with staged-byte integrity and Preview document registration.
- This is evidence for the tested PNG-to-Preview path only. CU-BD-03B remains PARTIAL / NOT ACCEPTED pending remaining payload lifecycle/cleanup, post-correction full Backend regression, and Workspace/non-regression gates. Keep Computer Use flags disabled.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-03 — CU-BD-03B request-terminal cleanup source update (LOCAL VALIDATION PENDING)

- The developer has visually confirmed the earlier real Preview smoke: Preview opened and rendered the red-and-blue checkerboard; the human visual-confirmation sub-gate is closed for that earlier run.
- New source branch `codex/cu-bd-03b-terminal-payload-cleanup` wires durable RequestStateManager terminal transitions (including cancellation and restart recovery) to request-scoped cleanup of source payload bytes, 
- Staged files handed to target applications are intentionally retained until their bounded 300-second TTL: `open -a` dispatch is not proof that the app has finished reading the file. The existing 30-second sweep handles expiry. Failed unlink operations retain records for in-process retry; the existing 30-second sweep retries failed terminal cleanup callbacks. Expired source payload references remain inaccessible. Payload records and temporary roots are process-local, so abrupt-crash orphan discovery across process restarts remains open.
- Regression tests were added for lifecycle transitions, interrupted-request recovery, cleanup failure, request isolation and TTL retry. **No tests/compile/diff checks have been run for this branch yet.**
- Status: terminal source-payload cleanup = SOURCE UPDATED / VALIDATION PENDING; CU-BD-03B overall = PARTIAL / NOT ACCEPTED. Computer Use flags remain `enabled=False` and `execution_enabled=False`.
- Exact local validation commands and scope: `docs/history/VALIDATION_LOG.md`; domain rules: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.


## 2026-11-05 — ADR-075 focus and observation intent guards validated

- Developer-reported local Backend results: **82/82 targeted tests PASS** for application-intent, approval API and macOS adapter suites; `python -m compileall agent api tests` and `git diff --check` completed without reported errors.
- Validation was performed with Computer Use execution disabled. This is targeted evidence for `FOCUS_APPLICATION` and `OBSERVE_UI_TEXT` only; ADR-075 remains in progress pending the other action-specific intent bindings, immutable approval binding/digest and dispatch-time revalidation. Full ADR-073/product acceptance is not implied.
- Canonical evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-05 — ADR-075 OBSERVE_UI_TEXT snapshot integration (LOCAL VALIDATION PENDING)

- Shared request-scoped Snapshot Registry is now composed in AgentContainer and connected to successful macOS `OBSERVE_UI_TEXT` execution. The Backend returns an opaque `observation_ref` bound to the current request/app/focused window.
- Observation elements now include optional AX bounds and explicit editability. Missing geometry stays unknown; secure text fields remain redacted. Registry retains bounded element metadata, not the full observed text.
- Source tests cover enriched observer metadata and registry handoff, but no local Python tests, compileall, diff check, Swift type-check or live macOS observation has been run for this slice.
- `OBSERVE_UI_TEXT` is not universal. Use separate workspace/filesystem, terminal/process, IDE and local-application adapters for local project files, test execution/results and IDE diagnostics. Website content remains exclusively with Web Search and is outside ADR-075. See ADR-075 and the Computer Use contracts. Keep all execution gates disabled.


## 2026-11-05 — ADR-075 live macOS Accessibility smoke

- Developer-reported opt-in TextEdit smoke: **14/14 observer tests PASS**, including live macOS Accessibility observation; 0 failures/errors (2.084s). Text-only observation returned at least one element; no image/screenshot payload was produced.
- This validates the TextEdit observer smoke only. No UI action dispatch, approval-to-dispatch path, packaged-app TCC acceptance or ADR-073 E2E acceptance is implied. Computer Use execution gates remain disabled.
- Exact evidence and command: `docs/history/VALIDATION_LOG.md`. Preserve local `backend/data/` artifacts.



## 2026-11-07 — ADR-075 Batch 2G Action Outcome Verification (BACKEND IMPLEMENTATION AND LOCAL VALIDATION COMPLETE; DEVELOPER-REPORTED)

- Integrated a fail-closed postcondition verification stage after the existing ActionExecutor dispatch. Adapter success/dispatch completion alone no longer produces SUCCEEDED.
- Added exact request/execution/action/application/approved-parameter/postcondition binding, trusted READ_ONLY capability resolution, request-owned evidence read-back, digest recomputation and bounded evidence freshness checks.
- Outcomes are distinct: SUCCEEDED only for a verified postcondition, FAILED for a complete exact observation proving the postcondition false, UNVERIFIED when proof is missing/invalid, and UNKNOWN for ambiguous dispatch/worker outcomes. All uncertain outcomes remain non-replayable.
- The existing macOS System Events post-action state check is accepted only for exact LAUNCH_APPLICATION (process exists) and FOCUS_APPLICATION (frontmost) receipts. No generic verifier is composed by default; CLICK, TYPE_TEXT, PRESS_KEY and IMPORT_PAYLOAD remain UNVERIFIED after dispatch until an action-specific trusted verifier is implemented and injected. No execution gate or action allowlist was expanded.
- Contract: docs/protocols/COMPUTER_USE_ACTION_OUTCOME_VERIFICATION.md. Developer-reported focused suite (72), full Backend suite (2,525; 11 skipped), compileall and post-pull scoped diff-check are PASS. Exact source SHA for tests/compile was not supplied. Backend Batch 2G validation is complete; live macOS/TCC and ADR-073 E2E remain open. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve backend/data/.

## 2026-11-07 — ADR-075 Batch 2H initial implementation (PARTIAL / LOCAL VALIDATION PENDING)

- Added the developer-invoked macOS TCC preflight diagnostic and strict output contract. Default mode is read-only/no-prompt; Accessibility prompt requires an explicit CLI flag. Apple Events permission is intentionally not checked.
- The probe reports the Swift helper PID/path and parent process metadata; it does not establish macOS responsible-code identity or grant permission.
- Focused test source added. Isolated copied Python harness passed 9 tests in the tool sandbox, but repository-local tests, Swift type-check and live macOS validation remain pending.
- Canonical contract: `docs/backend/COMPUTER_USE_MACOS_TCC_PREFLIGHT.md`; acceptance runbook: `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.- Batch 2H remains open for local validation, live Debug TCC, real approved application-control and ADR-073 E2E acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`.

## 2026-11-07 — ADR-075 Batch 2H Swift helper correction (RETEST PENDING)

- Developer-reported Python focused tests passed 9/9 and compileall/diff-check completed at checkout `0fcd9ef10f4a9608954e52cf54df79f8c272e030`.
- Developer-reported Swift compile failed: missing AppKit import for `NSRunningApplication`, and `PROC_PIDPATHINFO_MAXSIZE` is unavailable to Swift. Fixed source by importing AppKit and using a bounded 4,096-byte `proc_pidpath` buffer; commit `9f0fb750dbb35922e1db66d66d91116a5f13549e`.
- Retest `swiftc -typecheck` and direct helper execution on updated main is pending. TCC/Automation and ADR-073 E2E remain open. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

## 2026-11-07 — ADR-075 Batch 2H Swift preflight validation (DEVELOPER-REPORTED PASS; TCC ACCEPTANCE OPEN)

- At checkout 80f283fda75940afe8fc1c71d78dccf0f4a8e062, developer reported /usr/bin/swiftc -typecheck agent/computer_use/macos_tcc_preflight.swift, direct /usr/bin/swift agent/computer_use/macos_tcc_preflight.swift, and python -m agent.computer_use.macos_tcc_preflight all exited successfully.
- Both helper and wrapper returned valid output with accessibility_trusted=false, prompt_requested=false, automation_status=not_checked. This confirms helper build/invocation only; Accessibility trust has not been granted/confirmed and Automation was not probed.
- Next explicit opt-in: python -m agent.computer_use.macos_tcc_preflight --request-accessibility, followed by review of macOS's responsible-app prompt/System Settings and a default no-prompt recheck. Live Automation and ADR-073 E2E acceptance remain open.
- Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve backend/data/. Evidence: docs/history/VALIDATION_LOG.md.

## 2026-11-07 — ADR-075 Batch 2H Accessibility helper trust (DEVELOPER-REPORTED; APP ATTRIBUTION OPEN)

- Developer-reported opt-in preflight returned `accessibility_trusted=true`; subsequent default no-prompt preflight remained true. Earlier opt-in attempt returned false before the later successful result.
- The preflight process is `swift-frontend`, launched by the Python 3.14 `Python.app`; `parent_bundle_identifier` is null. This helper-only signal is not proof that MyAgent Debug is the responsible TCC client or that its packaged identity has Accessibility consent.
- Automation remains `not_checked`. Next: inspect actual Debug app bundle identity/signing/entitlements and exercise a harmless explicitly approved launch/focus operation from that app, observing macOS's exact responsible-app prompt. Batch 2H and ADR-073 E2E remain open.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-08 — ADR-075 Batch 2H explicit Automation TCC probe (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Computer Use Permissions now offers a user-triggered Automation check. The native Runner sends only a fixed, read-only Apple Event to System Events to read its application name; no arbitrary script/input or subprocess path exists.
- Result states are authorized only on the exact System Events response, denied for Apple Event not permitted, unavailable for target resolution/launch errors, and error otherwise. The UI does not infer a grant from entitlements or bundle metadata.
- Focused Flutter tests and macOS build/live TCC validation for this increment remain pending. Batch 2H and ADR-073 E2E remain open; MYAGENT_COMPUTER_USE_EXECUTION_ENABLED stays unset. See docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md and docs/history/VALIDATION_LOG.md.


## 2026-11-09 — Computer Use admitted-request restart recovery correction (LOCAL VALIDATION PENDING)

- Developer-reported post-pull focused Backend run: 145 tests, one failure in `test_restart_recovers_admitted_request_and_execution_as_non_replayable`; `recover_interrupted_requests()` returned 0 instead of 1. Developer-reported `python -m compileall agent api tests` completed successfully. No test PASS is inferred from this run.
- Root cause: the durable Computer Use admission fence is persisted while the parent request remains in `awaiting_computer_use`. Startup recovery previously considered only `queued` and `running`, so it left a request with `computer_use_execution_admitted=true` resumable even though the corresponding approval claim is recovered as `unknown` and must never be replayed.
- Updated `RequestStateManager.recover_interrupted_requests()` to fail closed only for `awaiting_computer_use` requests whose durable admission fence is exactly `true`. Idle awaiting sessions (missing/false fence) remain resumable. Added a persistence regression test covering both cases. The admitted request is marked failed; the approval store's independent recovery keeps the claimed action unknown/non-replayable.
- Source commits: `8016c42d6bcbd4296913c04ddf89e83ae4653295`; regression-test commit: `c244406314c742f4591dc87d99719c000a367d02`. Documentation is being synchronized on `main`.
- Required local retest from `backend/`: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v`; then rerun the prior integrated 145-test command, `python -m compileall agent api tests`, and `git diff --check`. Exact post-fix local evidence is pending; no PASS is claimed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.


## 2026-11-09 — Computer Use admitted-request recovery validation

- Evidence classification: **developer-reported local validation** (captured from the developer's terminal output; not executed by the assistant).
- Tested source checkout: `e9b0ac6e8e36965a84c7d7bcc9170e95be74c20c` (pulled from `origin/main` immediately before the run).
- Focused command: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v` — **35 tests, OK**.
- Integrated command: `python -m unittest tests.test_request_state_persistence tests.test_native_inference_api tests.test_computer_use_approval_api tests.test_computer_use_approval_store tests.test_computer_use_execution_use_case tests.test_agent_container_computer_use_composition -v` — **146 tests, OK**.
- `python -m compileall agent api tests` — completed successfully (all listed packages compiled).
- `git diff --check` — completed with no output/errors.
- Regression specifically confirmed: `test_restart_recovers_admitted_request_and_execution_as_non_replayable` passed. The separate persistence regression `test_restart_recovers_only_admitted_computer_use_sessions` also passed.
- Scope: restart recovery for durably admitted Computer Use requests; idle `awaiting_computer_use` sessions remain resumable, while admitted interrupted sessions fail closed and are not replayed.
- Status: **PASS for the reported local Backend validation scope**. This does not constitute full Backend-suite or macOS end-to-end acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.


## 2026-11-09 — Full Backend regression follow-up: approval projection and payload fixture

- Evidence classification: **developer-reported local validation before correction**. At checkout `c58aaf5673a7807947402acf3b9d2baec74ec21e`, `python -m unittest discover -s tests -v` ran **2,548 tests, 2 failures, 11 skipped**. `python -m compileall agent api tests` completed successfully and `git diff --check` reported no errors.
- Failure 1, `test_approved_proposal_can_be_claimed_only_once`: the approval store's public projection exposed the internal `execution_id`. The claim result already returns this ID directly to the trusted execution caller; ordinary `get()`/conversation-list projections must not expose it. Updated `_public()` to omit both `idempotency_key` and `execution_id`, preserving the one-time claim result contract.
- Failure 2, `test_approved_payload_uses_canonical_action_path_and_remains_unverified`: its injected parent-request fixture reported `running`, but the current execution lifecycle requires `awaiting_computer_use` before admission. Updated the fixture to the active Computer Use session state; production admission checks remain unchanged.
- Source commit: `dbe94e98238dcada7d77c23833605931da9dded0`. Fixture commit: `d20b0c7141f772ba85f6b316cea7c7ab11505ad3`.
- Required retest: run the two focused modules first, then the full Backend discovery suite, compileall and diff-check on the corrected checkout. **Post-fix local validation is pending; no PASS is claimed for either corrected test or the full Backend suite.** Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.

## 2026-11-09 — Full Backend regression validation PASS

- Developer-reported full Backend discovery from `backend/`: `python -m unittest discover -s tests -v` — **2,557 tests in 13.522s; OK (skipped=11)**.
- The preceding focused Computer Use validation passed (143 integrated tests, one optional macOS smoke skipped; macOS adapter suite 48/48). `python -m compileall -q .` and repository-root `git diff --check` completed without reported errors.
- The exact source checkout SHA for the full suite was not included in the terminal output; no tested SHA is inferred.
- This closes the current full Backend regression retest only. ADR-075 Batch 2H still requires live Debug TCC attribution and real approved application-control; ADR-073 E2E remains open. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and `RUN_PROCESS` disabled; preserve local `backend/data/`.

## 2026-11-09 — Approval API execution_enabled projection alignment (SOURCE UPDATED; LOCAL RETEST PENDING)

- `execution_enabled` is the composed platform/runtime gate, not a per-request or per-proposal eligibility indicator. macOS reports the gate as enabled even when a request is cancelled or an individual execution result is disabled.
- Updated the three stale approval API test expectations and clarified the execute endpoint docstring. No approval, cancellation, request identity, intent binding or Action validation control was removed.
- Source commits: `51c1c14126ed4b7f411e2bf9a994e7ba3bfec220`, `45119e6e04f839a68c8c94bb27669f8cacc967ce`. Local retest pending.


## 2026-11-09 — Batch 1B Backend foundation (PARTIAL / VALIDATION PENDING)

B1B has a first Backend source slice: persistent Backend-owned Workspace UUID, deterministic effective ComputerUsePolicy fingerprint, and authenticated Operation create/list/get/decision endpoints. Both identity values are bound into the canonical Operation digest. Requested Action scope is checked against the effective policy/capability allowlist. Completing an idle Computer Use session cancels pending Operations. Regression tests were added but NOT RUN. Durable Action-ledger admission and Operation-level request/cancellation fencing remain open; B1B is not accepted. Keep execution gates unchanged/default-off.


## 2026-11-09 — B1B Action admission source slice (PARTIAL / VALIDATION PENDING)

Added durable sequential Action ledger admission under the canonical Operation digest, with idempotency, scope/count/deadline checks, verified-success dependency ordering and unknown/restart fail-closed behavior. RequestStateManager now serializes the matching in-flight Operation Action admission token with request cancellation. Tests added, NOT RUN. Public HTTP admission is deferred until a shared trusted ActionProtocol/policy/fresh-target descriptor builder exists; executor integration and Operation terminal finalization remain open. B1B remains partial and execution gates remain unchanged.

 
## 2026-11-09 — B1B terminal Operation success boundary (PARTIAL / VALIDATION PENDING)

Added Backend-internal terminal-success finalization for ComputerUseOperation. It requires a complete independently verified Action ledger and exact attestation of every canonical Operation success condition; persists an Operation-bound local evidence attestation and enforces immutable/idempotent terminal state. Regression tests added, NOT RUN. The finalizer is not Provider/API exposed; trusted local verifier and executor integration remain prerequisites. B1B remains partial; execution gates unchanged.

- **Latest B1B terminal-success source commit:** `8ca362a7822f231ede837d7398d88f23c99a361a`; validation pending, tests NOT RUN.


## 2026-11-10 — ADR-076 Desktop Operation approval surface focused validation

The Desktop Operation lifecycle client and Conversation Timeline single-approval surface have passed focused local validation at `313b9ac7b9da62713bd3506cbf3361970e54ba3d`: 62/62 focused Flutter tests passed. The widget visibility regression is fixed. Analyzer completed with no errors and three pre-existing info-level lints; `git diff --check` reported no issues. This closes only the focused Desktop approval-surface validation slice, not the remaining ADR-076 Action admission/execution, trusted dispatch/finalization or broader platform/E2E work. No process-wide Execution Gate was introduced.


## 2026-11-10 — ADR-076 Amendment A enforcement (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Commit `39b9a123e84932da82cf7ac658a71ab48ec05708` removes process-level enable/disable switches from the legacy Computer Use executor, Operation Action executor and Operation terminal verifier.
- AgentContainer no longer exposes process-level enable parameters. Backend API Action admission, execution and finalization no longer contain process-gate branches.
- Request-scoped `computer_use_enabled`, Operation approval/digest binding, exact identity, durable admission, request fences, cancellation, deadline, TCC and evidence verification remain mandatory.
- Focused Backend regressions were updated; local validation is pending. Do not claim Batch 1 acceptance from source changes alone.


## 2026-11-11 — ADR-076 Batch 4 Native Input focused local validation PASS

The standalone Swift/Quartz helper passed `swiftc -typecheck` with no diagnostics, and the focused Python adapter suite passed **14/14** tests on source baseline `4b7cefb947d4bb8b02e634d4e7dc9bdfc3261e29`. This closes only Batch 4's local adapter-contract validation gate. The helper remains disconnected from product Operation execution; catalogue integration belongs to Batch 5, and actual macOS/TCC plus UI E2E remain Batch 7 gates. Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-11 — ADR-076 Batch 5 Extensible durable Action runtime (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Batch 5 source commits: `750ca83b3c4d0139552398eafdd728c1b163354b`, `cb0bb3f1d3a24cba44106864e7dacd242504963c`, `22580f9081f25b0b43761c488bbf0156feb942b0`, `9bac9622355c735ac4a698e9a358725dcd3e714c`, `5a5b1e8eb065e835efdd8eed2370adf9944fb781`, `71a01efc96553a57fdb599c470be523f9c37d355`, and verifier-dispatch correction `232a12d168c9ff83ed397018ef4f5ac5da211ba7`.
- Runtime enforcement is spec-driven and extensible: trusted Action specs resolve immutable runtime bindings for policy authorization, live target revalidation, adapter dispatch and independent outcome verification. The verifier callback resolves the service method dynamically at invocation time.
- Developer-reported local validation on source baseline `232a12d168c9ff83ed397018ef4f5ac5da211ba7`: **57 passed, 23 subtests passed** across the five focused Backend suites; the unavailable-verifier regression also passed independently (1/1). An earlier grouped run had one transient failure that did not reproduce in the isolated or final grouped rerun.
- No new production Action was enabled; the default catalogue remains limited to Launch/Focus. Native Input is not wired into durable Operation execution. Live CGEvent/TCC, UI side-effect verification and end-to-end acceptance remain Batch 7 gates.
- Evidence and exact commands: `docs/history/VALIDATION_LOG.md`. Preserve all `backend/data/` artifacts.


## 2026-11-11 — Batch 7 Native Input focused regression validation

- Developer-confirmed checkout: `d59defd7b6acbd704cfd751e0676e1dcc3770c65`.
- From `backend/`, `pytest -q tests/test_computer_use_macos_native_input.py` returned **23 passed, 7 subtests passed in 0.11s**.
- Scope is limited to Native Input adapter and receipt regression tests. Live native UI effects, TCC attribution, durable CLICK/PRESS_KEY verifier integration, cancellation/E2E and full Batch 7 acceptance remain open. No Action catalogue entry is enabled. Details: `docs/history/VALIDATION_LOG.md` and ADR-076.

## 2026-11-12 — ADR-076 Batch 7 Native Input runtime composition validation

The trusted macOS Native Input adapter's ui.native.input capability and medium risk declaration are now composed into the extensible durable Operation runtime through AgentContainer and OperationActionExecutionUseCase. This composition is not policy authorization: Engine policy remains independently authoritative, and the production default durable Action catalogue remains Launch/Focus only. CLICK, PRESS_KEY and TYPE_TEXT are not enabled.

Developer-reported local validation on exact checkout 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d: the three focused Backend suites for Operation runtime, Operation Action execution and AgentContainer Computer Use composition passed 38 tests plus 5 subtests in 0.25s. The final test-only correction verifies the adapter's actual _resolver dependency slot. Full command and acceptance boundaries are in docs/history/VALIDATION_LOG.md.

This is focused regression evidence only. Live Quartz/CGEvent effects, TCC attribution, live cancellation/deadline, packaged-app behavior, Desktop/macOS E2E and overall Batch 7 acceptance remain open. Documentation-only synchronization; no tests were run for this documentation change.


## 2026-11-12 — ADR-076 Batch 7 durable native-input/verifier integration focused validation

Developer-reported local validation on the checkout reported immediately before the run (`01a94ce9c6f443e882db63b09b53f8400020fc80`) passed **59 tests in 0.23s** across the descriptor-builder, Operation-admission, Operation-execution and Action-integration Backend modules. The exact command, evidence provenance and limits are recorded in `docs/history/VALIDATION_LOG.md`.

This closes only the four-module focused Backend regression slice. It does not establish full-suite acceptance, live Quartz/CGEvent UI effects, macOS TCC responsible-process attribution, live cancellation/deadline behavior, packaged-app behavior or Desktop/macOS E2E. The default durable Action catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled. **ADR-076 Batch 7 remains open.** The documentation synchronization itself was not tested.


## 2026-11-12 — ADR-076 Batch 7 Native Input malformed-success receipt regression

The Native Input adapter now classifies a successful helper process with a non-string `stdout` as `NativeInputDispatchUnknown`, because dispatch may already have occurred even when its receipt is unusable. A direct regression covers `success=True` with `stdout=None`, and malformed JSON now asserts the precise unknown-dispatch type.

Developer-confirmed local checkout `04baedb302526b30c40de0dc4c845350f13594b1`; focused command `pytest -q backend/tests/test_computer_use_macos_native_input.py` returned **30 passed, 7 subtests passed in 0.08s**. This is limited to that adapter test module. It does not prove live Quartz/CGEvent effects, TCC attribution, live cancellation/deadline, packaged-app behavior, Desktop/macOS E2E or full Batch 7 acceptance. The default durable catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled. The separate documentation-only synchronization was not tested.


## 2026-11-12 — ADR-076 Batch 7 Visual CLICK candidate regression validation

- Visual CLICK now has a dedicated candidate-only descriptor/dispatch path bound to fresh AX evidence and exact unique checkbox identity, with an independent post-dispatch AX state-toggle verifier. Source commit: `f69b7bd1308986b9de760019d989fa025dcb70b0`; test-fixture correction: `a719858316eb0ae26cab535fc770d143f76a61c6`.
- Developer-reported local validation: the eight focused Backend modules listed in `docs/history/VALIDATION_LOG.md` passed **139 tests and 38 subtests in 0.33s**.
- Important unresolved blocker: visual pixel mapping uses the current window frame at dispatch, not a frame bound at capture time. Window geometry changes can shift the mapping. Visual CLICK therefore remains candidate-only and disabled; the default durable catalogue remains Launch/Focus only.
- Live Quartz/CGEvent effects, TCC responsible-process attribution, live cancellation/deadline, packaged-app behavior and Desktop/macOS E2E remain unvalidated. **ADR-076 Batch 7 remains OPEN.** No process-wide gate or `backend/data/` change.
- Documentation-only synchronization; this commit is not tested.


## 2026-11-13 — ADR-079 Desktop one-shot visual acquisition ledger focused validation

The Desktop now tracks visual acquisition attempts per approved Operation. A second native capture attempt for the same Operation is rejected; only the Backend-issued opaque evidence reference is retained; conflicting references are rejected; and the ledger is cleared at terminal cleanup. The ledger is integrated into semantic target-resolution and final Operation observation so a prior capture is not repeated. Semantic target-resolution checks the Operation deadline before starting native capture.

Developer-confirmed checkout `01be8d329ea62c0d97d9387b130f7c937a00d61a`; from `desktop/`, `flutter test test/services/computer_use_visual_capture_ledger_test.dart` returned **5 passed**. This is focused ledger unit-test evidence only. Live ScreenCaptureKit/TCC attribution, capture-in-flight cancellation, packaged-app behavior and full Desktop/macOS E2E remain open. ADR-079 remains implementation-in-progress; no production Action was enabled. Preserve all `backend/data/` artifacts. Full provenance and limits: `docs/history/VALIDATION_LOG.md`. This documentation-only update was not tested.

## 2026-11-14 — ADR-080 CU-A Session completion trust boundary

The Desktop Session completion endpoint now rejects client-asserted completion with trusted_completion_evidence_required. On this path it does not complete Request state, cancel pending approvals/Operations or clear request-scoped observation/visual Evidence. Developer-reported focused validation on exact checkout 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c passed **23 tests and 6 subtests** in backend/tests/test_computer_use_operation_api.py. This validates only the API rejection/non-mutation regression. Backend-owned Task completion attestation and Desktop cancellation/rejection lifecycle adaptation remain open; CU-A remains PARTIAL and CU-B BLOCKED. Full provenance and limitations: docs/history/VALIDATION_LOG.md.

## 2026-11-14 — ADR-080 CU-A Backend completion verification focused validation

Exact developer-confirmed local checkout: `b36ec43bafe97c3ba8d7023c80c7c5f42a69f69a` on `main`. Developer-reported focused Backend validation: **95 passed, 15 subtests passed in 1.11s** across the nine completion API/finalizer/evidence/lifecycle modules. Command: `pytest -q backend/tests/test_computer_use_operation_api.py backend/tests/test_task_completion_finalizer.py backend/tests/test_task_postcondition_evidence_capture.py backend/tests/test_task_postcondition_verifier.py backend/tests/test_task_completion_evidence_store.py backend/tests/test_task_completion_attestation_store.py backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_request_worker_task_completion_preparation.py`. Also, `python -m compileall -q backend/agent/computer_use backend/api backend/core backend/tests` completed without reported errors. Evidence provenance: local Mac terminal output supplied by the developer; the assistant did not execute these checks. Full Backend suite, live macOS/TCC and Desktop/macOS E2E were not run. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.

This is not a full Backend-suite or live macOS/TCC/Desktop E2E result. See `docs/history/VALIDATION_LOG.md` for the exact command and evidence provenance.


## 2026-11-15 — ADR-080 macOS capture cancellation compile correction

The developer-reported Xcode run failed at Swift compilation because AppDelegate termination cleanup still referenced the old dictionary `values/removeAll` API after registry extraction; XCTest did not execute. Source commit `b649978059b775598888f6f8a0d8521de7ddd9ac` adds `OperationVisualCaptureTaskRegistry.cancelAll()`, which cancels outstanding Tasks without prematurely releasing their Operation reservations. Local Xcode retest is pending; no native PASS is claimed. CU-A remains PARTIAL and CU-B BLOCKED. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-14 — ADR-080 global application inventory Desktop correction

- Read-only global application/window-title inventory uses the target-free Backend Action `observe_running_applications`; Desktop now treats its result as terminal and does not ask the model for a second proposal that could launch an unrelated application.
- Local developer validation at checkout `53f826e6c266cab62a37b6e17cb9ddd59e593b5b`: `flutter test test/native_inference_service_test.dart` — **49 passed**; formatter clean rerun — **3 files, 0 changed**. The developer also supplied a macOS execution result with status `complete` and result code `running_application_inventory_captured_untrusted`.
- Inventory contents remain untrusted local-source data. This focused correction does not establish overall Computer Use acceptance: CU-A remains PARTIAL and CU-B remains BLOCKED.
- Details: [Desktop Computer Use approval UI](desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md), [Implementation State](implementation/IMPLEMENTATION_STATE.md), [Current Phase](roadmap/CURRENT_PHASE.md), [Validation Log](history/VALIDATION_LOG.md).

## 2026-11-15 — Named-app read-only UI observation routing

- Strict read-only visible-text observation for an already-running named app is routed to Backend `observe_ui_text` using the exact user-supplied or trusted-inventory bundle ID. Desktop must not accept model-authored Completion before Backend observation evidence or permit Launch/Focus/mutating actions.
- Developer-reported validation at exact checkout `1fb7a330aa6785d0ea93d633fb7208f12926ad48`: Flutter regression suite **49 passed**; formatter clean rerun **2 files, 0 changed**.
- The attempted VS Code observation was rejected; no actual VS Code UI capture is established. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — VS Code read-only observation intent binding correction

- The exact observe_ui_text proposal for com.microsoft.VSCode was rejected because the Backend intent matcher did not recognize “currently visible UI text”, lacked the VS Code bundle mapping, and evaluated the full multi-paragraph prompt as a single directive.
- Updated the matcher to recognize that explicit observation wording and bundle ID, extracting the leading observation directive while retaining strict target matching. Added unit and API admission regressions.
- Source commits: 2ba95ee55b82e6c5d3df0f91ea517fb02f4dca3c, 1f9928545d1cf1d9a0ac87906f6d82678c32a775, 92ac0c5d017ff082a5717477aabcf6930bf64630, befd066f8a52cc37dabe3e49310912bf38c3b715, 4ca61a819e8d8af6cab11f71db37a204452f4362.
- Developer-reported Backend focused validation: **79 passed, 27 subtests passed in 0.85s**. This is not live Observer evidence.
- The no-activation/no-focus VS Code capture remains to be tested. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Latest live Computer Use observation checkpoint

- The previously rejected VS Code observation proposal now executes successfully: developer-reported `observe_ui_text` for exact bundle ID `com.microsoft.VSCode` returned Backend status `complete`, code `ui_observation_captured_untrusted`, evidence completeness `complete`.
- Captured window identifier/title: `myagent`. Captured text: `myagent` twice; AX tree includes groups and unlabeled buttons but no editor text. Thus target-bound live capture is proven, while useful/full VS Code text extraction is not.
- Source inspection confirms the observer reads the target app's own focused window without activating/focusing it. Returned element flags are `focused=false`. Evidence remains untrusted local-source content.
- Current acceptance: CU-A PARTIAL; CU-B BLOCKED. See the Desktop Computer Use note, Implementation State and Validation Log for evidence details.

## 2026-11-15 — VS Code Accessibility traversal failure reporting

- Investigation identified that the macOS observer silently treated AXChildren query failures and malformed child values as normal leaf nodes, potentially marking a partially traversed AX tree complete. The exact cause of the earlier sparse VS Code result is not confirmed because its evidence did not include per-node AX status codes.
- The observer now accepts .noValue as a normal leaf and marks other AXChildren errors/malformed values as truncated. Source commit: a1ac289f1ac857ef3c88f2d51d93b99761947e3; static regression guard: 31c72a5d59ed3d962958eb10e5e934206384c365.
- Developer-reported checks: pytest -q tests/test_macos_accessibility_observer.py — 15 passed, 1 skipped; swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift — no reported errors.
- No focus/activation/click/typing/app-setting mutation was performed; AXEnhancedUserInterface was not enabled. Re-run the same read-only VS Code observation next. A traversal complete result still does not guarantee meaningful editor text.
- CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Desktop strict read-only UI observation continuation fix

- The repeated VS Code approval was caused by Desktop continuing model inference after the first successful strict read-only `observe_ui_text` Action. The model proposed the same Action again, resulting in two actual Observer executions.
- Desktop now treats `observe_ui_text` as terminal only when the original user prompt is an explicitly strict read-only visible-UI-text request with prohibited app/window interactions. It presents final feedback and does not call the model again.
- The terminal rule is prompt-bound: compound launch-and-interact and ordinary observation flows keep their continuation path. Global inventory remains terminal as before.
- Commits: `fff12a0b589ec7fbfd33cc0c7ed232170b5dcbf7`, `5c970c2acc0690401baedb92ae0991fd3f89b3fb`, test `1b6606651520f10bddb848ba3346322ca773dc28`.
- Developer-reported focused Flutter test: **49 passed**. Formatter then changed the three requested Desktop files; a post-format test rerun is pending. The local checkout SHA was not supplied.
- The guard prevents duplicate model-driven observation; it does not improve the sparse VS Code AX result. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Post-format Flutter regression rerun (DEVELOPER-REPORTED PASS)

- After the formatter changed the three specified Desktop files, the developer reran `flutter test test/native_inference_service_test.dart` from `desktop/`.
- Supplied terminal result: `00:00 +49: All tests passed!`
- This closes the previously noted post-format focused Flutter-test rerun. The formatter's three local file changes are preserved. No exact checkout SHA was supplied, and this remains focused unit/regression evidence rather than Desktop/macOS E2E or live VS Code AX-content acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — macOS Accessibility title-only regression retest (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The developer reran validation after syncing the fixture correction on `main`.
- From `backend/`, `pytest -q tests/test_macos_accessibility_observer.py` — **17 passed, 1 skipped in 0.05s**.
- From `backend/`, `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` returned to the shell without reported errors.
- This confirms the corrected title-only regression fixture and the Swift observer's static type-check at the developer's local checkout. The exact local checkout SHA was not included in the supplied output.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused observer tests and Swift type-check only. No live VS Code observation was repeated, so useful editor-text extraction remains unproven. No full Backend suite, packaged macOS/TCC attribution, or Desktop/macOS E2E acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — VS Code strict read-only observation attempt failed before content capture (DEVELOPER-REPORTED)

- The developer submitted the exact strict read-only request for `com.microsoft.VSCode`. Desktop displayed a Computer Use proposal for `observe_ui_text`, followed by **Execution failed** and **Execution cannot be automatically repeated**.
- No captured UI text, Backend result code, observer status, AX tree, or execution log was included in the supplied output. This is a failed/undetermined execution attempt, not an observation result and not evidence that the app was activated or focused.
- Source inspection: `MacOSComputerAdapter.execute` converts caught Accessibility observer exceptions into an unsuccessful adapter result; `ComputerUseExecutionUseCase` maps an unsuccessful or invalid observation result to `ui_observation_unavailable_or_invalid`. The supplied Desktop card does not expose the underlying exception or this result code, so the specific failure cause cannot be diagnosed from this evidence.
- Do not automatically replay the proposal: the UI explicitly marks execution as non-repeatable, and the durable execution outcome must be treated conservatively. Do not launch, activate, focus, switch windows, or otherwise interact with VS Code to recover.
- Next diagnostic gate: inspect the correlated Backend log/result for the original request and proposal, including the safe failure/result code and observer helper stderr/timeout classification if present. Only after the failure is classified should a new, separately approved read-only observation be considered.
- Scope: no captured content; no claim of observer regression, TCC failure, process identity failure, or VS Code Accessibility failure. CU-A remains PARTIAL; CU-B remains BLOCKED.



## 2026-11-15 — ADR-080 CU-A Desktop completion trigger boundary hardened

- Desktop completion assertions now require an explicit typed trigger at the NativeInferenceService boundary; non-completion triggers are blocked before HTTP dispatch.
- Regression coverage is committed. Local Flutter test and formatting validation remain pending; CU-A remains PARTIAL and CU-B remains BLOCKED.
- Details: protocols/COMPUTER_USE_SESSION_CONTRACT.md, implementation/IMPLEMENTATION_STATE.md, history/VALIDATION_LOG.md.


## 2026-11-15 — ADR-080 CU-A completion-trigger guard validation checkpoint

- Developer-reported focused Flutter test: **50 passed** before the subsequent formatter changed the three targeted Desktop files.
- A clean formatter rerun and post-format Flutter test rerun remain pending. This is focused regression evidence only; CU-A remains PARTIAL and CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A completion-trigger guard post-format validation

- Developer-reported clean Dart formatter check: **3 files, 0 changed**.
- Developer-reported post-format focused Flutter suite: **50 passed**.
- This closes validation for the focused Desktop completion-trigger guard only. CU-A remains PARTIAL and CU-B remains BLOCKED.

## 2026-11-15 — CU-A Provider-interaction recovery deferral validation

- Recovery no longer tries to close an Iteration while its Provider interaction is still active after an Operation proposal; it preserves the Session and reports it as deferred.
- Source/test commits: `4f20e89489414ba44bb5d2dc4c8299a6e295e53f`, `83fd3ee5175b03232851a97fe1f7605d98b86c59`.
- Developer-reported local validation: **37 passed** across the three focused Backend suites; targeted `compileall` completed without reported error. This closes only the focused recovery validation gate. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A native AX process-identity binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)
- Task postcondition capture now verifies AX application and focused-window element PIDs against the exact target process, failing closed on lookup errors or mismatches.
- Added focused regression assertion. Local pytest, Swift helper type-check and compileall are pending; no validation PASS is claimed for this change.
- This is separate from live Debug-build TCC responsible-process attribution, which remains open. CU-A PARTIAL; CU-B BLOCKED; all ADR-080 E2E remains deferred until complete contract implementation.

## 2026-11-15 — CU-A AX process-identity binding focused validation (DEVELOPER-REPORTED)

- From `backend/`: `pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py` — **24 passed, 1 skipped in 0.07s**.
- `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` and targeted `python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py` completed without reported errors.
- This closes focused local validation for the AX PID binding slice only. It does not prove live TCC responsible-process attribution or full ADR-080 acceptance. Terminal evidence was supplied by the developer; exact local checkout SHA was not supplied.
- CU-A remains PARTIAL; CU-B remains BLOCKED; all ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies.

## 2026-11-15 — CU-A Desktop cancellation race hardening (SOURCE COMMITTED; VALIDATION PENDING)

Desktop now distinguishes confirmed parent Request cancellation, a validated terminal status after a cancellation race, and unresolved status. It releases the exact retained Computer Use prompt only for the first two outcomes. Focused Flutter tests and formatting remain pending; CU-A remains PARTIAL and CU-B BLOCKED.


## 2026-11-15 — CU-A Desktop parent-cancellation reconciliation focused validation

- Developer-reported command from `desktop/`: `flutter test test/task_service_computer_use_cancellation_test.dart test/native_inference_service_test.dart` — **58 tests passed**.
- Mocked HTTP 409 conflict logs occurred in expected cancellation-race/unresolved test cases; Flutter reported `All tests passed!`.
- Dart formatter check remains pending. This is focused Desktop test evidence only, not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/history/VALIDATION_LOG.md` for scope and provenance.

## 2026-11-15 — CU-A terminal cleanup focused validation

- Developer-reported backend suite: **82 passed, 5 subtests passed in 0.55s**, covering Approval Store, Operation Store, Agent Container composition, Session lifecycle and Request terminal cleanup.
- This includes corrupt-record fail-closed regression coverage. Focused tests only; not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-15 — CU-A durable Session file read hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Local validation is pending. No PASS is claimed. Run the focused Session Store and lifecycle regression modules before treating this hardening as validated. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A durable Session file read hardening focused validation

- Developer-reported backend test result: **44 passed in 0.41s**, covering Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission.
- This validates bounded no-follow reads and the associated symlink/oversize regressions. Focused tests only; not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/history/VALIDATION_LOG.md`.


## CU-A Session Store special-file hardening (validation pending)

Session lock, snapshot and event-ledger operations now reject symlinks/special files using no-follow/nonblocking regular-file opens; event append checks the aggregate byte bound before writing. FIFO and append-overflow regression tests were added. Latest local validation is pending; see docs/history/VALIDATION_LOG.md.


## 2026-11-15 — CU-A Session Store special-file validation

- Developer-reported focused Backend validation: **48 passed in 0.52s** for Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission.
- FIFO and aggregate append-bound hardening is locally validated. Test setup fix commit: `0e2a8704d143d8b40e707a711fc906e6533e7046`.
- Focused evidence only; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E is deferred. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-15 — CU-A Evidence Store duplicate-key validation

- Durable Evidence Store records and recovery journals now reject duplicate JSON object keys; focused regression tests cover both parsing paths.
- Developer-reported Backend validation: **60 passed, 14 subtests passed in 0.36s** across evidence store, postcondition capture, verifier and finalizer suites.
- Focused validation only. CU-A remains PARTIAL; CU-B remains BLOCKED; live macOS/TCC responsible-process attribution remains unproven and ADR-080 E2E remains deferred. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-15 — ADR-080 CU-A Evidence Store duplicate-key validation rerun

- Developer-reported focused Backend command from `backend/`: `pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py tests/test_task_postcondition_verifier.py tests/test_task_completion_finalizer.py`.
- Latest result: **61 passed, 14 subtests passed in 0.30s**. The prior run of the same command reported 60 passed, 14 subtests passed in 0.36s.
- This validates only the focused Evidence Store, postcondition capture, verifier and finalizer regression slice. CU-A remains PARTIAL; CU-B remains BLOCKED; live TCC responsible-process attribution and final ADR-080 E2E remain open.
- Evidence is developer-reported; no local checkout SHA was supplied and the assistant did not execute the command.

## 2026-11-16 — Local AI hardware tuning wiring (SOURCE UPDATED; VALIDATION PENDING)

- Hardware & Model Tuning now exposes explicit save/discard behavior and persists versioned per-user settings. First-run defaults are CPU-only.
- The local GGUF provider reads the saved settings and passes effective CPU threads, GPU layers, context size and token budget to the existing Backend inference contract. Ollama remains separate and is not controlled by GGUF-specific tuning.
- Added focused settings persistence/resolution tests. Local formatting, Flutter tests/analyzer and real GGUF generation remain pending; no validation PASS is claimed. See `desktop/LOCAL_AI_SETUP_SCREEN.md` and `history/VALIDATION_LOG.md`.

## 2026-11-16 — Local AI hardware tuning focused validation update

- Developer-reported focused Flutter validation: **65 tests passed** across tuning settings, native inference service and ProviderPanel dynamic suites. Dart formatting was idempotent on the second run.
- `flutter analyze` reported 101 issues (no error-level diagnostics shown; includes existing info-level lint debt and one warning). Follow-up cleanup commits address the tuning settings store and test import; revalidation after those commits is pending.
- Real GGUF inference and Backend-reported effective settings remain the final end-to-end check. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Hugging Face download authentication and recovery (IMPLEMENTATION PENDING LOCAL VALIDATION)

Hugging Face package downloads now have OS SecretStore-backed token management, origin-restricted bearer headers, actionable HTTP/network/storage error categories, disk-space preflight and preserved partial-file resume. Tokens are transient task state and never journaled or returned. Ollama remains isolated and unchanged. Focused validation is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-16 — Hugging Face metadata review credential fallback (SOURCE FIXED; LOCAL REVALIDATION PENDING)

- Public metadata review no longer depends on Keychain availability: a vault read failure is treated as absence of the optional HF token for this read-only endpoint. Hugging Face still enforces authentication for gated repositories.
- Package-download token lookup remains strict and fails closed when the OS credential vault is unavailable. Regression tests cover both boundaries.
- Developer-reported Backend focused validation exposed two API failures (71 passed, 2 failed, 18 subtests). The fix is committed on `main`; rerun the focused suite before acceptance. See `history/VALIDATION_LOG.md` and `protocols/NATIVE_HUGGING_FACE_REVIEW.md`.


## 2026-11-16 — Hugging Face review error-code contract (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Metadata review now exposes only stable API error codes: exact authentication/access failures map to their dedicated 401/403 codes; generic service failures map to HTTP 502 / `HUGGING_FACE_REVIEW_FAILED`.
- Exception message text is not used as a public error code. Regression tests cover the generic fallback and recognized authentication/access cases.
- The developer's latest local run reported 1 failure, 74 passes and 18 passing subtests before this follow-up. Re-run the focused Backend suite; no PASS is claimed. See `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md` and `history/VALIDATION_LOG.md`.


## 2026-11-16 — Hugging Face focused Backend validation

- Developer-reported focused Backend regression command passed: **76 passed, 20 subtests passed in 1.66s**, covering HF metadata review, package download/recovery, native inference API and Ollama pull tests.
- This closes the focused Backend regression gate for the recent Keychain fallback and stable review error-code fixes only. Desktop formatting/Flutter/analyzer checks and manual gated/public download, resume, storage and end-to-end inference checks remain outstanding.
- Evidence and exact command are recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-11-16 — Hugging Face OAuth PKCE browser sign-in (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Desktop no longer asks users to paste Hugging Face access tokens or copy a device code. **Connect Hugging Face** opens the browser authorization page and returns automatically through a one-shot loopback callback using OAuth Authorization Code + PKCE (S256).
- OAuth uses the MYAGENT public Client ID without a Client Secret and requires only the `gated-repos` scope plus the registered loopback redirect URI `http://127.0.0.1/oauth/callback`. Public model access remains available without sign-in.
- Approved OAuth credentials are stored only through the authenticated Backend endpoint in the OS-native SecretStore. Credential status remains presence-only; Disconnect deletes the stored credential. A package blocked by authentication automatically retries after approval.
- Added PKCE/callback/token-persistence and user-denial service tests. The first developer-reported Flutter run exposed that Flutter Test intercepts HttpClient loopback requests (53 passed, 2 OAuth tests failed). OAuth callback tests use raw loopback sockets. A subsequent developer rerun found a compile-time use of nonexistent `Socket.shutdown()` (test suite did not start; analyzer reported 99 issues including that error); this was replaced with `Socket.close()`. Latest developer-reported Desktop validation: `flutter test test/native_inference_service_test.dart` **55 tests passed**. `flutter analyze` completed with **90 info-level diagnostics and no warnings/errors** in the supplied output. This is a focused service suite pass, not a full Desktop validation. Live browser OAuth, public/gated downloads, resume, SecretStore behavior on-device and end-to-end inference remain pending. See `docs/history/VALIDATION_LOG.md`. See `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md`, `docs/03_ARCHITECTURE_DECISIONS.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Hugging Face gated model access UX (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Catalog search/detail now exposes normalized Hugging Face gated status; Desktop model details show public vs gated access.
- Download on a known gated model opens an in-app license/access prompt, links to the exact model page on Hugging Face for the required browser acceptance/request, then allows the user to continue the pinned package download. MYAGENT does not accept terms on the user's behalf.
- Access-denied task results preserve model details and expose a review/retry action. Public model flow and safe partial resume remain unchanged.
- Added focused Backend and Desktop regression coverage. Local validation and live gated model access remain pending. Details: docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md, docs/desktop/LOCAL_AI_SETUP_SCREEN.md, docs/history/VALIDATION_LOG.md.


## 2026-11-17 — Batch 3 local image generation source implementation (VALIDATION PENDING)

- Selected MLX-Gen 0.38.0 as the initial Apple Silicon image-generation engine. A managed-runtime adapter now checks macOS arm64, Metal, available RAM, pinned runtime release and exact local model integrity.
- Image model downloads reuse Local AI Setup's existing Hugging Face package task manager/downloader, model store, credential handling, task journal, progress, resume and cancellation. Optional `package_type=mlx_image` extends the existing route; GGUF remains default. Nested model files can be verified with source LFS SHA-256 or pinned Git blob SHA-1.
- Added local image model inventory, activation and generation API endpoints. Capability remains declared after activation and becomes verified only after a real generation succeeds for the exact model/runtime fingerprint.
- Generation runs offline and serially with bounds/timeouts; output is registered as a transient generated ChatAssetManager asset. Explicit save remains required for durable storage.
- The Desktop NativeInferenceService exposes shared image package download, image-model inventory, exact revision activation and transient generation calls. The existing visible catalog remains GGUF-oriented and does not yet provide image-model discovery/file-list/activation presentation. Unified Chat orchestration is still a later batch.
- Runtime installation, local Backend/Desktop checks and real Apple Silicon generation/asset-save acceptance remain pending. No PASS is claimed. See `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, ADR-085 and `docs/history/VALIDATION_LOG.md`.

2026-11-17: Batch 4 image editing source is committed on main. The pinned local MLX-Gen adapter now supports capability-gated image-to-image and optional inpainting through request-bound ChatAssetManager IDs. Original assets remain unchanged; output assets are transient, separate and lineage-linked until explicit save. Local validation and real Apple Silicon visual QA remain pending. See docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md, ADR-085 Amendment A, docs/roadmap/MULTIMODAL_CHAT_DELIVERY_PLAN.md and docs/history/VALIDATION_LOG.md.


## 2026-11-17 — Batch 6 Desktop Flutter validation update

- Developer-reported focused image/chat/native-inference suite: **102/102 passed**; full Desktop `flutter test`: **603/603 passed**, on source revision `c3cd7000d5c24f3a55e77f2e0fb5f8be15e9d916`.
- Generated-image timeline regression now passes after assigning distinct keys to its card and inner Image.
- This closes the current Flutter test gate only. Backend full-suite/static validation and real Apple Silicon MLX performance, quality, stability, offline and full ordinary-Chat acceptance remain pending. See `docs/history/VALIDATION_LOG.md` and the Batch 6 acceptance runbook.


2026-11-17: Developer-reported fresh full Desktop `flutter test` passed **603/603**. Formatter dry-run (`dart format --output=none --set-exit-if-changed lib test`) reported 101/118 files would change; no formatting edits are inferred or applied, and formatter gate remains open. Prior analyzer result remains 110 infos, zero warnings/errors. Batch 6 remains unaccepted pending real Apple Silicon runtime and end-to-end acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Image-chat dropdown deprecation cleanup (LOCAL REVALIDATION PENDING)

- Triaged the developer-provided full Desktop analyzer run (110 info, 0 warnings, 0 errors). Only the two deprecated dropdown value properties inside the image-chat controls were in this bounded change scope.
- Migrated them to `initialValue` with selection-sensitive keys to keep external model/task changes reflected; added widget regression coverage. Commits: `5819a21bdab18b9734aec9ad0d0eae33f48ddbaf`, `b802cd98a83c2ab7699e78e22f2e576649de2fcc`.
- Local post-change test/analyzer rerun is pending. Batch 6 remains OPEN / NOT ACCEPTED; see the acceptance checklist and Validation Log.

## 2026-11-17 — Follow-up image-chat validation

- Developer-reported focused widget test: 3 passed. Full Desktop analyzer: 108 info diagnostics, no warning/error diagnostics shown; the two deprecated dropdown findings are resolved.
- Formatter check identified one unformatted test file; check-only mode did not apply formatting. Formatter validation remains pending. Batch 6 remains OPEN / NOT ACCEPTED; see Validation Log and Batch 6 acceptance checklist.

## 2026-11-17 — Image-chat formatter gate PASS (local)

- Developer reports the scoped formatter check now passes: 2 files, 0 changed after formatting the test file. Focused widget test: 3 passed; full analyzer: 108 info diagnostics, no warnings/errors shown.
- The test formatting edit is not yet synchronized to main; obtain/review its exact diff before applying. Batch 6 remains OPEN / NOT ACCEPTED; see Validation Log and Batch 6 acceptance checklist.

- The developer's formatting-only test diff was reviewed and synchronized to `main` in `181c319216a84405079cd9b31e10df0d2fe0e647`.

## 2026-11-17 — Image-chat analyzer cleanup (local revalidation pending)

- Developer-reported `flutter analyze --no-pub` on `28e206c39`: 108 info diagnostics, zero warnings/errors. Applied narrow, behavior-preserving lint cleanups to `chat_image_asset_service.dart` and its focused test import.
- Commits: `b7daa86ab78ce334d783e7c908c410c25dcc81f6`, `0efc1733e38806179897517219e482e4bab0c7c1`. Local analyzer and focused service-test reruns are pending. Unrelated analyzer findings were not mass-fixed; Batch 6 remains OPEN / NOT ACCEPTED.

## 2026-11-17 — Targeted Chat image asset cleanup revalidated by developer

- Developer pulled `main` from `28e206c39` to `18322b47b` with `git pull --ff-only origin main`.
- Developer ran `flutter test test/chat_image_asset_service_test.dart`: **6/6 tests passed**.
- Developer reran `flutter analyze --no-pub`: **97 info diagnostics, 0 warnings, 0 errors**. This is a reduction from 108 infos on the preceding revision; the 10 service diagnostics and one redundant test import targeted in the cleanup no longer appear in the supplied output.
- Evidence is developer-provided terminal output. No local test/analyzer command was run by the assistant. The full analyzer is not clean; remaining infos are outside this completed narrow cleanup.
- Next: run the broader focused Chat image regression set (`chat_image_asset_service_test.dart`, `chat_image_task_policy_test.dart`, `unified_image_chat_controls_test.dart`, `conversation_timeline_test.dart`, and `native_inference_service_test.dart`). Do not mass-fix unrelated analyzer infos. Batch 6 remains OPEN / NOT ACCEPTED pending real Apple Silicon MLX and complete end-to-end device acceptance.

## 2026-11-17 — Focused Unified Chat image regression suite passed

- Developer-reported command from `desktop/`: `flutter test test/chat_image_asset_service_test.dart test/chat_image_task_policy_test.dart test/unified_image_chat_controls_test.dart test/widgets/conversation_timeline_test.dart test/native_inference_service_test.dart`.
- Exact terminal result: **103 tests passed; no failures reported** (`00:01 +103: All tests passed!`).
- Evidence provenance: terminal output supplied by the developer; no local Flutter command was run by the assistant.
- This closes the focused five-file Desktop regression gate only. It does not establish a full Flutter suite pass, real MLX execution, visual quality, memory/latency, cancellation/process-reaping, offline isolation or complete end-to-end acceptance.
- Next acceptance work remains the Batch 6 target-device checklist in `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`. Batch 6 remains OPEN / NOT ACCEPTED.


## 2026-11-17 — Provider panel local-detail layout

Local provider detail content now uses a vertical scroll view inside the existing content pane. This prevents RenderFlex overflow when the available height is constrained, without changing the provider header or request lifecycle panel. A focused widget regression checks for rendering exceptions after selecting a local GGUF provider. Commits: `4ff667e12403d4d445b8884be605fdbb4a69d69d`, `ba66c09004e8d57e11f17e391e1c6f998224827c`, `2a6c9c3dea2c5329d81d4f6aac7f71c5c71206ae`, `0a97c8528828fa62de54933a004dbf6485bf4984`. Post-fix local Flutter validation is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-17 — Provider panel focused validation

Developer-reported local validation on `dcdc36182`: isolated `provider_panel_dynamic_test.dart` passed 7/7; the focused four-file provider/chat regression suite passed 28/28. This validates the local provider detail scrolling correction and its focused regression scope only. Full Desktop suite, analyzer/formatter and platform/device acceptance are not implied. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.


### Chat model picker test follow-up — 2026-11-17

The latest developer run of the focused eight-file suite reported 43 passes and one failure because `scrollUntilVisible` received the keyed `ListView` finder instead of its descendant `Scrollable`. The test now targets that descendant for the speech-specialty scrolls (test-only commit `f3e482fe33c75181d95ebf9f67d12468769e04b2`). Local rerun is pending; do not treat the prior 43/1 run as a pass.


### Chat model picker test follow-up — 2026-11-17

The developer's latest focused eight-file run reported 44 passes and one failure. The Scrollable finder correction worked; the remaining failure came from asserting three specialty headings simultaneously after sequential scrolling through a lazy ListView. The test now checks each heading immediately after scrolling it into view (test-only commit b44190494f9919987e8fe365749a5daec948ec05). Local rerun is pending; the suite is not yet validated. See docs/history/VALIDATION_LOG.md.


### Chat model picker and provider regression validation — 2026-11-17

Developer-reported local run of the focused eight-file Chat/provider Flutter regression suite passed **45/45 tests** after pulling `main` at `d57f01a43`. This confirms the picker scrolling/assertion follow-up and the other seven selected test files for this bounded gate. It does not imply a full Desktop suite, analyzer/formatter pass, or platform/device acceptance. See `docs/history/VALIDATION_LOG.md`.

## Latest Desktop Chat/provider validation state — 2026-11-17

- Focused eight-file Chat/provider Flutter regression suite: developer-reported **45/45 passed**.
- Scoped seven-path analyzer before the latest style cleanup: **17 info, 0 warning, 0 error**. Three production files received style-only cleanup; post-edit analyzer is pending.
- Dart formatting remains pending for `desktop/lib/screens/provider_panel.dart` and `desktop/test/screens/provider_panel_dynamic_test.dart`. See `docs/history/VALIDATION_LOG.md` for evidence and scope.

## Latest Chat/provider analyzer state — 2026-11-17

- The previous style cleanup produced 5 warnings and 2 info diagnostics in the developer's follow-up scoped analyzer run. A follow-up correction is committed on `main`; post-correction analyzer validation is pending.
- Focused Chat/provider regression remains developer-reported 45/45 on the earlier tested revision; rerun after the latest collection-syntax correction is pending.
- Dart formatting remains open for the Provider panel source and dynamic test.

## Latest analyzer follow-up — 2026-11-17

- Developer-reported scoped analyzer after the previous correction: **1 info, 0 warnings, 0 errors**. The remaining `use_null_aware_elements` finding was corrected on `main`; rerun is pending.
- Focused tests and Dart formatting remain pending after this latest source edit. See `docs/history/VALIDATION_LOG.md`.

## Latest GGUF sidecar lint correction — 2026-11-17

- Replaced the conditional map entry for `mmproj_path` with null-aware value syntax in `provider_panel.dart` (commit `9874cbc7ccb7fffc40676107441b6237a6dddf5`) following the local analyzer's `use_null_aware_elements` info diagnostic.
- Post-change analyzer, focused tests, and formatting remain pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Add Local AI Providers mmproj picker validation

- Developer-reported focused Flutter command from `desktop/`: `flutter test test/screens/provider_panel_dynamic_test.dart test/models/gguf_artifact_policy_test.dart`.
- Result: **10/10 tests passed** (`00:02 +10: All tests passed!`). This validates the two-file Provider/mmproj regression gate, including the unified scrollable picker and projector-row scrolling assertions.
- Dependency resolution completed; 22 package updates are outside current dependency constraints and were not applied.
- Evidence is developer-supplied terminal output; no Flutter command was run by the assistant and the terminal output did not expose the tested Git SHA.
- This does not establish a full Desktop suite, analyzer/formatter pass, macOS visual QA, or real local inference acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Managed Vision-projector package association correction (LOCAL VALIDATION PENDING)

- Fixed Add Local AI Providers pairing to consume the managed inventory's `package_model_ids` for completed-package projectors, including projectors nested below the package root. Desktop enables selection only for exactly one matching runnable main GGUF; ambiguous/empty associations remain fail-closed, with strict adjacent-file fallback for loose projectors.
- Added a Widget regression whose projector is nested separately from the main GGUF and is paired through package metadata.
- Commits: implementation `dab34e6a93390996c2ad17d72b05456d43381be3`; regression `fe316be9e755b2f0fbfcbc915a69cf0c1b08b363`; Desktop docs `436203f9ad89a87c75c9c72f23b4a7dc8799db96`; protocol `fbb6b0f8af829e316df58eb09c2baf1f82ef260e`; validation log `7dc9628d90914243261d985dc2b509786aa8dbac`; changelog `9f3cbc5d5ec15a9e311866ced2170fba9e59b161`.
- The developer's 10/10 focused Flutter result predates this correction. Re-run the focused suite on the new main revision; no post-change PASS is claimed.

## 2026-11-18 — Nested managed GGUF Vision projector support (LOCAL VALIDATION PENDING)

- Corrected the package-association follow-up after the developer's local focused Flutter run reported 9 passed / 1 failed: Provider creation still rejected a nested projector as non-adjacent, and Backend Vision inference had the same immediate-directory-only assumption.
- Desktop now resolves exactly one non-empty regular projector recursively within the main model package, rejects symlinks/out-of-package paths, and allows explicit selection only when it matches that unique package-scoped result. Backend uses matching recursive package-scoped discovery and preserves ambiguity/missing/projector-size checks.
- Added Desktop service and Backend inference regressions for nested projectors. Updated local setup, GGUF inference, chat attachment and model-selection contracts.
- Source/test commits: `342b6b47a0e27452db4d27d4f8e4685efa0503f7`, `44426e80af698abf4ed5d6440d732b7d0d2feb5a`, `06323d3ac95a94edcfff3a93e2d226ad27664f85`, `a394db0174ac3640f502e99470d5dc0af8b84ab2`, `1faa1a6d1b1509d23e0bb731f86a765057516857`, `c4d0443e2859ca87c9ecb9b5225097f53a4446f4`, `fd042a2a5ef214f6d062db5ec2bd4e24080a22e8`, `13c636065850828928b8c0157c1af6a2b74bb149`; contract/docs commits recorded in `docs/history/CHANGELOG.md`.
- The 9/1 failure predates this correction. Flutter, Backend, analyzer/formatter, full suites, visual QA and real-model Vision inference remain unvalidated after these changes.
- Follow-up hardening added Backend symlink-projector exclusion, a nested-projector Provider-enrichment regression and an explicit Widget assertion for the enabled state: `b100944250bb270f1441ed4fd96a2ffb0f0e7dad`, `2ed5fc741783b97a661fa363d228386300439490`, `dcb320c7c8e5831291ff034f292724e4ebbc190b`.
- Final review also preserves the inventory-selected projector path spelling while validating its resolved in-package target, and adds Desktop regressions for nested-projector Provider creation and list-time Vision capability enrichment. Latest related commits: `b7b496406841cb297be0b540681db1e214f48ed1`, `9b7a164f72cc11e754dc275fca3ac1f50afd3f85`, `4fa1e1518d52b9328e911b031beb7b303424064`.
- Final protocol wording sync: loose-projector fallback is documented as the same strict recursive package-scoped lookup (`b134e9b5801efe37e554648f961211c4d99ab7e6`).
- Desktop regression test trailing-whitespace cleanup: `a69263bf3b98c3ae32aa11b48d89710fda6fcccf`.


## 2026-11-18 — Chat Text/Vision role-independence validation update

- Developer-reported local focused Flutter regression suite: **105/105 tests passed** across the chat model router, dynamic provider panel, provider definition service, GGUF artifact policy and native inference service.
- Tested pull fast-forwarded from `761c74a3a` to revision prefix `d74bf0bc3`. This closes only the five selected test targets; full Desktop suite, analyzer/formatter, macOS visual QA and real local inference remain pending.
- See `docs/history/VALIDATION_LOG.md` for the exact command and evidence.


## 2026-11-18 — Specialty tabs in Chat and local Provider model pickers

- Both model pickers now place specialty navigation in a horizontal, scrollable TabBar. Only candidates for the active specialty are rendered; search remains available.
- Added focused Widget regressions for tab switching and specialty isolation. Local Flutter tests, Dart formatting, analyzer and macOS visual QA remain pending; no PASS is claimed.
- Details: `docs/desktop/UNIFIED_CHAT_MODEL_SELECTION.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`; validation: `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Repair malformed GGUF family matcher

- Developer macOS build exposed a syntax error in `ProviderDefinitionService.isProjectorForModelFamily`: a replacement had truncated a RegExp expression and merged the following method documentation into the string literal.
- Replaced the damaged method with a complete fail-closed filename-family matcher and added direct regression coverage: `dolphin3-ollama.gguf` must not pair with `mmproj-Qwen3.8-27B-F16.gguf`; matching Qwen3.8 names must pair.
- Repair commit: `a6e5ddcfe0d292ad16023cbab707bd04237f437f`; regression test commit: `8d57cecc1459a88e5dbe687f87840e871c4fe3cf`.
- **Local verification remains pending.** Please pull `main`, run focused Flutter tests and `flutter run -d macos`; no build/test PASS is claimed from this environment.


### Chat model picker Vision specialty test follow-up — 2026-11-18

Developer-reported focused Flutter run failed because the Widget test searched for the Vision-specific row while the Text specialty page was active. Corrected the test to navigate to Image understanding before asserting/selecting the Vision row. Test-only commit: `f66bd44356096109fb314c34020afba7979c10df`. Local rerun and scoped analyzer remain pending; see `docs/history/VALIDATION_LOG.md`.


### Chat picker test compile follow-up — 2026-11-18

The developer-reported four-target Flutter run failed to compile because the Chat model-picker Widget test still referenced `pickerList` after its declaration was removed during a prior test refactor. Restored the local finder using the stable `chat-model-picker-list` key. Test-only commit: `24ee8e83ac29cef7bd064b4782ec92ae088dad7b`; local rerun pending. See `docs/history/VALIDATION_LOG.md`.


### Selected Chat model chip assertion follow-up — 2026-11-18

Developer-reported focused Flutter run found two `Text('Text & conversation')` widgets in one selected Text model chip: the specialty label and task-role summary. Updated the Widget test to assert the keyed `ChatModelChip` semantic fields instead of an ambiguous rendered-text count. Test-only commit: `517076149cde6d86277557e06ccc3b9909014d1e`; local rerun pending. See `docs/history/VALIDATION_LOG.md`.


### Chat picker Speech specialty test correction — 2026-11-18

Developer-reported Flutter rerun failed because the test attempted to scroll the active Text results ListView to Speech specialty content. The picker mounts only the selected specialty page. Updated the test to navigate to `stt` and `tts` explicitly and assert each page's content. Test-only commit: `8946628c860642168548b69ac9fc950ae9ec93d0`; local rerun pending. See `docs/history/VALIDATION_LOG.md`.


## Latest Chat model picker validation — 2026-11-18

- Developer-reported focused Flutter regression command passed **21/21 tests** on revision `e6fe8495362110cadf723f3c1a83765131813291`: Chat model router, Chat image-generation controls, Agent Home Provider selector and unified image-chat controls.
- Scoped analyzer over six related production/test paths: **No issues found**. The Speech specialty test file was formatted; `dart format` reported one file changed. No separate formatter check-only result was supplied.
- Evidence is recorded in `docs/history/VALIDATION_LOG.md`; this closes only the focused test and scoped analyzer gates, not full Desktop, visual QA or real local inference acceptance.


## 2026-11-18 — Sent Chat image presentation update (LOCAL VALIDATION PENDING)

- User-attached images render outside the user message bubble in the active Chat timeline; optional user prompt text is shown separately. The Composer preview is unchanged.
- Image submission requires a non-empty user-authored prompt; no default image-analysis instruction is injected.
- Focused Widget regression coverage was added. Local formatter, test, analyzer and macOS visual QA are pending in `docs/history/VALIDATION_LOG.md`.


## 2026-11-18 — Selected Chat chip semantics test matcher follow-up

- Developer-reported focused test on `2746fa38c` still failed because the exact-string semantics finder found no standalone matching label. The test now uses a regex finder to accommodate the composed/merged Flutter semantics label; direct keyed `ChatModelChip` specialty/task-role assertions remain.
- Test-only commit: `46f5fd3b224c78baa6531a6869e323e8b6ef36e3`. Validation Log records the failure and pending local rerun. No production behavior changed; no PASS is claimed.


### Selected Chat model chip semantics correction — 2026-11-18

A second developer-reported run showed that changing the finder to a regex did not resolve the missing semantics node. The root cause was the outer `Semantics` wrapper not creating an explicit node in the presence of nested InkWell/IconButton semantics. `ChatModelChip` now uses `container: true` and `explicitChildNodes: true` to expose its label/selected state separately and preserve the remove button as a child action. Production commit: `ff1b98ec0f6f6e769a69c287be10c0c08cf29027`; exact-label test revalidation pending.


### Chat chip semantics test follow-up — 2026-11-18

The developer's rerun on `987f621c5` still could not locate the chip through `find.bySemanticsLabel`. The regression now inspects the keyed `ChatModelChip`'s own `Semantics` widget and asserts the exact label, `container` and `explicitChildNodes` configuration directly. The scoped analyzer's informational string-concatenation lint in the local model label helper was also corrected using interpolation. Local revalidation pending; no PASS claimed.


### Chat chip semantics property access correction — 2026-11-18

The developer's latest run on `d89b6266f` found a test compilation error because the label is exposed through `Semantics.properties.label`, not `Semantics.label`. Corrected the regression assertion accordingly; local focused test and scoped analyzer revalidation pending. No PASS claimed.


## 2026-11-19 — Selected Chat chip remove-overlay alignment follow-up

- Developer-reported focused Flutter test reached the hover remove-control geometry assertion but measured its right edge at 735.5, below the required threshold of >739.5. Shifted the hover-only overlay 8 logical pixels outward to align it with the chip's upper-right corner.
- Production commit: `35c6948af8df237a913ed7134a628c1183bfbfc2`. Local formatter, focused test and scoped analyzer revalidation are pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Selected Chat chip test assertion scope follow-up

- Developer-reported test run passed the remove-overlay geometry assertion but failed because a screen-global text finder found the Provider's configured display name outside the selected Composer chips. Scoped the raw repository/projector filename assertions to `chat-selected-model-rail`, matching the actual chip-display requirement without forbidding Provider picker content.
- Test-only commit: `abd540ee471901d43f76ea984a699d376d09b296`. Focused test, formatter and analyzer rerun are pending; no PASS is claimed.

## 2026-11-19 — Chat model picker semantics-handle teardown follow-up

- Developer-reported focused test on `1896901dd` reached teardown after 10 passing tests but failed because the Agent Home Provider-selector Widget retained an active `SemanticsHandle`.
- The test inspects `Semantics` widget properties directly and no longer uses a semantics-tree finder. Removed the unnecessary `tester.ensureSemantics()` handle and teardown registration; production UI is unchanged.
- Test-only commit: `4ed920d5a797f484e22acdf6dd03907cc0a9cec1`. Local formatter, focused test and scoped analyzer revalidation are pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

- Generic local model import implementation latest source tip: `5e5320a12028c3e112db2d42569bdccd6aa48745`; local Backend/Flutter validation and macOS visual QA are pending.

- Generic local model import and nested GGUF/projector inventory source tip: `d37057a0ea6bc417cc39ae6ae6c72907d0081b64`; local validation pending.


## 2026-11-19 — Local model import sandbox bridge validation update

- Developer-reported focused Desktop regression: `flutter test test/native_inference_service_test.dart test/macos_permission_manifest_test.dart` passed **78/78 tests** on `main` after test-binding initialization fix `0e9df9b41f65d01bd0b60fffead05889e449950a`.
- This validates the focused service/manifest tests only. Scoped analyzer, formatter, macOS debug build, visual QA and actual external-volume import remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Canonical managed model-root path correction

- Developer-local tests exposed a macOS canonical-path alias issue in the new image-folder discovery: a lexical model-root path was rejected when `Path.resolve()` returned its canonical parent path.
- The resolver now operates on the canonical root rather than requiring lexical-path equality; the model-root directory itself and model content symlinks remain rejected. Added a parent-alias regression test.
- Initial validation remains recorded as FAIL pending rerun; do not treat this correction as validated until local tests and Ruff pass.



## 2026-11-19 — Unified local model inventory implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Downloaded Models is now a unified card inventory across managed GGUF, imported generic packages, manually copied model folders and MLX image models. Specialty is represented on each card rather than as a separate image-model inventory section.
- Backend reconciles discovered managed artifacts into metadata-only Local Provider definitions using canonical path identity. Detected specialties are retained with runtime state unverified; definitions remain disabled until a task-specific adapter proves executable support.
- Local Providers displays these managed definitions and their specialties. Generic edit/enable actions are withheld; Chat continues to use enabled executable Providers only.
- Implementation is source-committed under ADR-090. Local validation and real FLUX runtime acceptance are pending. See docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md, docs/desktop/LOCAL_AI_SETUP_SCREEN.md, docs/history/CHANGELOG.md and docs/history/VALIDATION_LOG.md.

- Backend guards prevent metadata-only managed Providers from being enabled or edited through generic Provider-definition endpoints. A task-specific runtime adapter must own the transition to executable readiness.


## 2026-11-19 — Unified local model inventory validation status

- Developer-reported Backend focused suite: **86/86 tests passed**; compileall completed cleanly; scoped Ruff returned **All checks passed!** after final import-spacing correction `6b31f0f1a2a996b10bc1dd32d1f77f4cd82a25c3`.
- Focused Provider-panel Flutter Widget test: **10/10 passed**.
- Scoped Flutter analyzer: no errors, but 2 warnings and 4 infos remain. Dart formatter check-only reported three files needing formatting and did not write changes. These Desktop quality gates are not yet clean.
- Full Desktop suite, macOS visual QA and real FLUX runtime acceptance remain pending. Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Desktop formatter/analyzer status

- Developer formatted the three unified local inventory Desktop files; check-only formatter rerun reported **3 files, 0 changed**.
- Scoped analyzer: **0 errors, 2 warnings, 15 infos**. Unused image-generation fields and style/maintainability infos remain. Formatted local changes have not yet been synchronized to `main`; rerun focused Provider-panel Widget test after formatting. Full Desktop suite, macOS visual QA and real FLUX runtime acceptance remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — Local Provider registration correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- ADR-091 supersedes ADR-090's automatic ProviderRegistry reconciliation. Local model discovery now annotates inventory specialties without creating Providers; legacy managed metadata is filtered from the Providers API list.
- Add Local AI Providers merges local package/direct-folder and MLX image inventories with existing GGUF/Ollama candidates. Unknown architecture is presented as Unclassified; models without a verified task-specific adapter remain inventory-only and non-selectable.
- Backend/Flutter focused validation and macOS UI acceptance are pending. See docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md, docs/desktop/LOCAL_AI_SETUP_SCREEN.md and docs/history/VALIDATION_LOG.md.

## 2026-11-20 — MLX image output-size lookup correction (SOURCE COMMITTED; VALIDATION PENDING)

- Generate/Edit now read the shared MAX_IMAGE_BYTES limit from agent.inference.image_input rather than a nonexistent ChatAssetManager class attribute. Existing size limit and WebP fallback are unchanged.
- Source commit: 53e971f84ac9f060ebfa80e209f6764ddbc302a. Focused local validation and real generation retry are pending; see docs/history/VALIDATION_LOG.md.

## 2026-11-20 — MLX image output-size correction focused validation

- Focused Backend suite: 35/35 tests PASS; targeted compileall emitted no errors; targeted Ruff returned All checks passed! after source commit 53e971f84ac9f060ebfa80e209f6764ddbc302a.
- Live runtime verification remains pending: the attempted Backend launch lacked MYAGENT_LOCAL_CLIENT_TOKEN in its shell and exited with local_client_auth_unavailable. See docs/history/VALIDATION_LOG.md.

## Generated Chat image presentation — validation status (2026-11-20)

The generated-image Timeline change is committed on `main). Focused Desktop Widget tests pass 19/19; the three-file formatter check passes after formatting; scoped analyzer has zero errors/warnings and three non-blocking style infos. Validation was performed in an isolated worktree. macOS hover reveal and writing image bytes through the native Save As dialog to a chosen path remain pending. See `docs/history/VALIDATION_LOG.md`.

## Chat Composer saved-image picker removal (2026-11-20)

The saved generated-image library button and its Composer picker dialog callback have been removed. Attachment input, image generation, generated-image Save As and Backend saved-asset storage remain unchanged. A focused regression assertion was added; local Flutter validation is pending. See `docs/history/VALIDATION_LOG.md`.

## Chat Composer saved-image picker removal — validation (2026-11-20)

The saved generated-image picker was removed from the Composer and the focused regression test passes (12/12). The targeted formatter check passes after formatting, and `flutter analyze lib/main.dart` reports no issues. Validation ran in an isolated worktree; formatter-produced local changes remain uncommitted there. See `docs/history/VALIDATION_LOG.md`.


### 2026-11-20 — MLX-Gen failure diagnostics (SOURCE COMMITTED; VALIDATION PENDING)

Generate/Edit now log the subprocess exit code and bounded stderr tail when MLX-Gen exits unsuccessfully. The public API continues returning stable error codes. This is diagnostic instrumentation, not a fix for the underlying runtime failure. Source commit: `c4a5984d531de81a63ee2696e711a79d91e398da`. See `docs/history/VALIDATION_LOG.md`.

## Image-generation loading presentation

The Desktop conversation timeline renders a dedicated 1:1 animated placeholder for active local image-generation requests. The loading frame uses the same 420-logical-pixel maximum display size, rounded corners, inset dark surface and subtle teal border as the completed image frame. It shows the active generation stage and a restrained orbital/glow/grid/shimmer animation. The completed image replaces the placeholder in the same list slot through an `AnimatedSwitcher`; the image remains clipped inside the frame and retains Save-on-hover. Generic text-task loading is unchanged. Validation is pending until focused Flutter tests, formatter, analyzer and manual macOS visual acceptance pass.

### Image-generation loading frame correction

The first Flutter validation surfaced a malformed placeholder-key interpolation and missing request-ID plumbing into `AgentHome`. Both were corrected: `activeImageGenerationRequestId` now flows from `_AgentShellState` through `AgentHome` into both `ConversationTimeline` instances, and the placeholder key uses valid Dart interpolation. Focused Flutter validation remains pending.

### Image loading frame — state wiring correction

Both `ConversationTimeline` instances inside `AgentHome` now consume the explicitly passed `activeImageGenerationRequestId` and `imageProgressLabel`. This corrects invalid references to `_imageProgressLabel` and `activeRequestId` that Flutter analyzer reported. Focused widget tests were reported as 20/20 passing on the prior checkout; formatter and analyzer remain pending against the corrected source.

### Image generation loading frame — validation status

Focused timeline tests passed 20/20 and the formatter check passed. Analyzer reported no errors or warnings, with three info-level `prefer_interpolation_to_compose_strings` lints remaining. Automated validation is complete; manual macOS visual acceptance remains pending.

## 2026-11-20 — Image-generation loading visual refinement

- Desktop image-generation placeholder now uses a single softly blurred light moving randomly beneath a semi-transparent themed glass layer; the prior orbital/scanning/shimmer elements are removed. The 1:1 rounded frame and same-frame image replacement remain. Source/test commits: `cb034eb540405705961b76c3354c7fbc0b2550cc`, `2492930a8377191e325e46b2c5cb2a1c50dd17b9`. Local validation and manual visual acceptance pending.

## 2026-11-20 — Icon-only Chat message actions

Copy and Edit beneath message text are icon-only controls; localized tooltips appear on pointer hover and persistent labels are removed. Clipboard and inline-edit/regeneration behavior remain unchanged. Source: `85c71ef8d4288339b889e68c60dcaf0b2c4c9677`; regression test: `d882c46b5b7d729708b3d1289822b538f76e0b3c`. Focused validation and macOS hover acceptance are pending.

### Icon-only Chat actions — validation update

User-reported focused Timeline Widget tests passed 24/24. Scoped analyzer has no errors or warnings; three non-blocking interpolation info lints remain. A no-write formatter check is pending because the preceding command reported two formatted files. Manual macOS hover-tooltip verification remains pending.


## 2026-11-21 — UMRMP Batch 04 consent workflow (CLOSED; LOCAL VALIDATION RECORDED)

Backend now has an authenticated UMRMP v2 review/decision API and a lazy candidate provider that verifies signed manifests and replay state on explicit review/decision requests. Consent is bound to manifest sequence/digest, complete candidate fingerprint, runtime/version and full target. Sessions and approvals expire after 15 minutes; approvals are single-use. Approving an active-version update requires a separate Desktop confirmation and binds approval to the exact previous installed version. The Desktop screen presents signed source/license/provenance/dependency details and Approve/Decline/Defer actions. No download, install, health-check or activation is invoked. The packaged acquisition configuration remains `{}`, so candidate review fails closed until release trust inputs and the existing replay checkpoint are provisioned. User-reported local validation: Backend 142/142 tests PASS, compileall and Ruff PASS; Desktop service tests 83/83 PASS, formatter check 0 changed files, and macOS Runner tests 10/10 PASS. Scoped analyzer exited 1 with 2 warnings and 49 info lints, accepted as documented analyzer debt. See ADR-095, `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`, and `docs/history/VALIDATION_LOG.md`.

### UMRMP Batch 06 — trusted candidate lookup bridge

Implemented exact trusted-catalog candidate lookup in the consent provider for the activation-controller injection boundary. It reuses the same verified manifest/catalog path as consent review and fails closed without release-owned acquisition configuration or the existing replay checkpoint. User-reported focused validation: 41 tests, 11 subtests, targeted compileall and Ruff passed. Release composition, concrete health/capability probes, packaged acceptance and managed inference routing remain incomplete.

### Batch 06 — latest focused validation evidence (2026-11-22)

The nested Runtime Probe package-directory symlink hardening is locally validated on the developer's macOS host: 14 tests passed, 2 subtests passed, targeted compileall completed without reported errors, and targeted Ruff passed. See `docs/history/VALIDATION_LOG.md`. This is a focused module result only; Batch 06 remains OPEN pending Windows-native, release-owned trust/probe, packaged Runtime and real inference acceptance.


### Batch 06 — RuntimeProbePolicy environment validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

RuntimeProbePolicy now independently enforces the signed probe environment allowlist, runner-aligned per-value and aggregate byte limits, strict UTF-8 encodability and NUL rejection. Direct-construction regressions cover disallowed keys, malformed values and size ceilings. Source: 62fa5aa1f6364773677489ad81a226ab191f435c and b4b9f10c25fbb56ee6cc677924f22ec9cd879aee; tests: aebd1bc90b378ed8eb6c4d351db93bc5f78ea6fb and e1f3153faa1253f9efea80f0143d53f4dcd262ed. Focused local validation is pending; Batch 06 remains OPEN.


### Batch 06 — RuntimeProbePolicy direct argument-vector validation (2026-11-22)

RuntimeProbePolicy now independently validates health/capability argument vectors when constructed directly: maximum argument count, non-empty values, NUL rejection, strict UTF-8 encodability, per-argument and aggregate byte ceilings. RuntimeProbeRunner retains final checks immediately before process creation. Developer-reported focused macOS validation: 18 tests passed, 11 subtests passed, targeted compileall completed without errors and targeted Ruff passed. This is module-level evidence only; Batch 06 remains OPEN pending Windows-native, release-owned trust/probe, packaged Runtime and real inference acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 RuntimeProbePolicy timeout boundary (FOCUSED macOS PASS)

`RuntimeProbePolicy` now rejects non-finite timeout values and normalizes numeric conversion failures, including extremely large integers, to `RuntimeProbePolicyError`. Regression coverage includes NaN, ±infinity and an unrepresentably large integer. Developer-reported local validation on macOS: 19 tests passed, 15 subtests passed; targeted compileall completed without reported errors; targeted Ruff passed. Source: `7a19fc8f66908e2a549cd101d7db1a61f11e0fca`; test: `dd4bb2ca8396379441247daabe9da8a7d2381930`. This is focused module evidence only. Batch 06 remains OPEN pending Windows-native, release-owned trust/probe, packaged Runtime and real inference acceptance. See `docs/history/VALIDATION_LOG.md`.


### Batch 06 — Windows-native validation registered for deferred execution (2026-11-22)

The existing Windows-native Job Object suite is registered for later execution by the developer on a Windows host: `backend/tests/test_runtime_probe_windows.py` (five native tests), with complementary dispatch/limit-structure tests in `backend/tests/test_runtime_probe_runner.py`. Exact pytest, compileall and Ruff commands plus evidence requirements are in `docs/history/VALIDATION_LOG.md`. Current macOS skips are not Windows acceptance. Windows package/state durability and packaged lifecycle remain pending; Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 release-input preflight harness

A read-only macOS packaged-release preflight is now source-committed at `backend/scripts/runtime_batch06_preflight.py` with focused regressions. It checks the signed app-bundled acquisition config, existing trust-domain replay checkpoint, signed manifest freshness/signature/replay, exact host target, complete review metadata and signed probe policy for each compatible dependency closure. It does not provision state, install/activate a Runtime, execute probes, or change inference routing. Darwin hard memory isolation is explicitly reported as unavailable; ADR-066 bundled-engine inference readiness remains a separate gate.

**Validation:** local pytest/compileall/Ruff are pending; no PASS is claimed. Production trust/replay/probe inputs, actual Runtime installation and probes, packaged lifecycle/restart/rollback, macOS memory isolation and real inference remain open. Batch 06 remains OPEN. Details: `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md` and `docs/history/VALIDATION_LOG.md`.


**Latest Batch 06 preflight source commit:** `32b0fba84a4ce9b0d76e0b0cca5ada9228f7ae7f`. The source and regression suite are committed; local pytest, compileall and Ruff evidence remains pending. Batch 06 remains OPEN.

**Evidence boundary:** Preflight reports `release_policy_inputs_verified` only. It does not verify the app bundle code signature or Runtime artifact bytes, execute probes, install/activate/rollback, or perform inference. Those remain separate acceptance gates. Local validation is pending.

**Latest preflight source/test commits:** `fdf9f1e90f20e814d4fb69f12fcb8ada5ecd56a6` and `c8a82f72ddf5828ef6c696fcd71d49aa2f39e367`. Formatting review found no lines over 88 columns; this is not a substitute for local Ruff or test execution. Validation remains pending.
 

**Preflight validation correction (2026-11-22):** Developer-local macOS validation exposed three failing tests and three Ruff findings. The preflight now parses release configuration before app-state validation and canonicalizes existing app bundle/state paths after rejecting symlink leaves, avoiding false rejection of macOS `/var` path aliases. Test lint findings and the unused shebang were corrected. Source/test commits: `7dbea02e075ba9d889180f41597023f41c738227`, `0404de306f01b067dcfd2988ec84831a487b9afd`, `629e99c39eaa86e3c79b38f93d91412693dcd7ed`, `6beb2554c41d9f73b5bfdf53d9a57e6b6489de89`. Corrected local pytest/Ruff rerun is pending; Batch 06 remains OPEN.

 Follow-up test fixture assertion was updated for the canonicalized state-root path in `59942b4068661a7cb7804b2ab69a6379ac06566a`; corrected local validation remains pending.


**Batch 06 preflight follow-up:** The second developer-reported macOS run had 3/4 tests pass and Ruff/compileall/diff-check without reported errors. The remaining failure was a stale invalid-config fixture in the missing-app-state test. The fixture now mocks successful config parsing to isolate the state-path behavior (test commit `f78931e750ddf7f723b63acf6fac3ab6f9d22367`). Corrected local rerun is pending; Batch 06 remains OPEN.

**Batch 06 preflight validation update (2026-11-22):** Developer-reported macOS validation of the corrected preflight suite: **4 passed in 0.05s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!**; `git diff --check` reported no errors. This closes only the focused preflight test/lint/compile slice. Production trust/replay provisioning, actual signed Runtime probe/artifact acceptance, packaged lifecycle/crash-restart/rollback, Windows-native validation, Darwin hard memory isolation and real inference remain open. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

**Batch 06 packaged acceptance harness (2026-11-22):** Preflight now verifies macOS app-bundle code-signature integrity. Added an opt-in CLI to exercise activation with the actual signed health/capability probe policy, require and verify rollback to the exact previous LKG runtime, and run the existing recovery manager in a separate fresh process. Source/tests are committed; local validation is pending. This does not provision production trust/replay state or supply real Runtime binaries. Windows-native/package durability, Darwin hard memory isolation and ADR-066 real inference remain open. Batch 06 remains OPEN. See `docs/protocols/RUNTIME_RELEASE_SIGNING.md` and `docs/history/VALIDATION_LOG.md`.
**Packaged acceptance integration follow-up (2026-11-22):** The Batch 06 acceptance mode is dispatched by the frozen backend entrypoint and included as explicit PyInstaller hidden imports. Release commands invoke the backend executable inside the signed app bundle, so acceptance exercises packaged Backend code. Added entrypoint regression tests; local validation and actual signed-package execution remain pending. Batch 06 remains OPEN.
**Windows probe resource-bound update (2026-11-22):** Added a 512 MiB aggregate committed-memory ceiling to the Windows Job Object in addition to the existing per-process limit. Structural tests are updated; local validation and Windows-native execution are pending. This does not resolve Darwin memory isolation or establish a complete OS sandbox. ADR-104 and ADR-066 boundaries remain unchanged. Batch 06 remains OPEN.
**Release replay bootstrap update (2026-11-22):** Added an explicit packaged-backend operation to provision a private sequence-zero replay checkpoint from the trust domain in the verified app-bundled config. It requires confirmation, does not fetch a manifest or change trust roots, and refuses to overwrite existing state. Tests/local validation and execution with real release-approved trust config remain pending; the repository's empty config is intentionally rejected. Batch 06 remains OPEN.
**ADR-066 inference acceptance update (2026-11-22):** Added a packaged `inference-smoke` operation that verifies the bundled llama.cpp executable (bundle inventory, candidate metadata, SHA-256/size, signatures and arm64) and performs real text generation with an explicitly supplied local GGUF model. It reports response length/hash without output text and is independent of managed Runtime trust/replay. Local validation and real package/model execution remain pending. It proves only llama.cpp text inference, not Whisper/ONNX/MLC/Vision or complete ADR-066 readiness. Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 07/08 Integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implemented on main:
- Runtime consent approval now starts a SQLite-backed install operation and returns HTTP 202 with an operation ID. Latest/by-ID status and cancellation APIs are available; installer progress reaches the operation journal. Restarted in-flight operations are marked interrupted, not automatically resumed.
- Flutter polls/restores operation status, displays progress, and offers cancellation. Inactive package installation remains distinct from health check/activation.
- Managed GGUF compatibility is now resolved through a server-owned model inventory path and explicit user-selected task. Runtime profiles are read only from the signed Manifest v2 package model_compatibility declaration; the profile is included in the candidate fingerprint.
- Model-scoped candidate review filters to exact signed compatible candidate identity. Desktop disables install review/approval unless a matching installable candidate exists.
- The unsigned manifest draft CLI accepts explicit model format/architecture/task declarations and signed health/capability probe arguments. A model profile without a complete probe policy is not installable. These claims require release-owner evidence and signing.

**Not accepted yet:** no local Backend/Flutter validation was executed in this environment. The checked-in macOS runtime acquisition config remains {} and no real signed manifest/profile/artifact/replay checkpoint was supplied; actual Runtime download/install therefore remains fail-closed. The inspector remains GGUF-only; Safetensors/ONNX, Ollama/MLX lifecycle adapters, video runtime and inference dispatch remain open. Batch 07/08 is SOURCE IMPLEMENTED / VALIDATION PENDING, not accepted.

Contracts and runbook: docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md, docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md, docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md, docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md, docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md, docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md.


## 2026-11-23 — Latest focused Backend lint evidence

The developer reran the exact 14-file UMRMP Batch 07/08 Ruff command from `backend/` after the import/spacing correction. Reported output: **`All checks passed!`**. This is a focused Ruff-only result; it does not establish pytest, compileall, Desktop validation, signed Runtime acquisition, activation/rollback, restart recovery or inference acceptance. Batch 06 remains OPEN and Batch 07/08 remains source-implemented pending its broader validation matrix. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-23 — UMRMP focused Backend + Desktop validation

Developer-reported local validation now covers the focused Backend and Desktop regression scope: targeted 14-file Ruff **PASS**; seven Python unittest modules **151/151 PASS**; focused Flutter test **92/92 PASS**; Dart format check **3 files, 0 changed**; targeted Flutter analyze completed with **64 info-level diagnostics** and no reported warning/error diagnostics. One SQLite unclosed-connection `ResourceWarning` occurred inside a passing Backend test and remains a cleanup item.

These results do not close Batch 06/07/08 operational acceptance. Signed release trust/replay inputs, actual packaged Runtime acquisition and lifecycle, rollback/recovery under real package conditions, and real model inference remain separate gates. Full evidence and exact commands: `docs/history/VALIDATION_LOG.md`.

## UMRMP — Open-world model discovery status (2026-11-23)

UMRMP must not constrain users to a fixed list of model specialties, tasks, formats or inference engines. The intended flow is: model download → trusted metadata/format inspection → requirement resolution → exact signed Runtime candidate matching → Runtime Management handoff when missing → consented install/activation → readiness re-evaluation and inference routing.

ADR-107 and the UMRMP contract amendment record this architecture. Source implementation currently provides open format/task identifiers, an application-owned pluggable format-inspector boundary, and signed catalog compatibility declarations with open identifiers. The Backend API and Desktop service no longer impose the previous fixed task allowlist.

**Status: PARTIAL / VALIDATION PENDING.** The generic downloaded-model inventory, concrete non-GGUF inspectors, automatic download-completion discovery and UI return/readiness flow, runtime-specific lifecycle adapters and end-to-end inference dispatch are not complete. Do not claim arbitrary-model support or Batch 08 acceptance. See:
- [ADR-107](03_ARCHITECTURE_DECISIONS.md)
- [Unified Model Runtime Management Contract](protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md)
- [UMRMP Runtime Integration Audit](protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md)

## 2026-11-23 — UMRMP generic download-to-inference implementation (SOURCE COMMITTED; VALIDATION PENDING)

The previous open-world architecture has been connected through the registered adapter set:

- Hugging Face Discovery now searches without a fixed task filter. Display labels come only from source-declared pipeline metadata; names/tags are not used to guess tasks.
- Non-GGUF repositories are exposed as complete revision-pinned generic model packages. Every file must have a source digest and size; server-side review obtains task/architecture metadata from the pinned revision.
- Durable download records and atomic completion markers persist model metadata. Managed inventory exposes one generic model identity per package revision.
- GGUF and Safetensors have bounded metadata inspectors. Safetensors validates its header and reads architecture from package config; no downloaded model code is executed.
- Runtime capability declarations are filtered against capabilities contributed by trusted registered runtime inference adapters, not a fixed engine allowlist.
- Runtime candidate review filters out engines without a registered inference adapter. Model readiness requires exact active signed Runtime identity, host target/fingerprint and a matching adapter.
- Desktop automatically hands completed packages to Runtime Management, rechecks after activation/rollback, and provides a managed inference action after readiness.
- Generic managed inference dispatch is adapter-based; only GGUF text generation through `llama.cpp-cli` has a concrete adapter today.

**Important limits:** Safetensors inspection is implemented but no Safetensors inference adapter/runtime is registered. ONNX, PyTorch pickle/bin, Diffusers, video and other formats/tasks still need concrete inspectors, signed Runtime package definitions and trusted execution adapters. Arbitrary bytes are not self-describing. Real signed release inputs, ADR-104/105 isolation and local validation remain outstanding. This latest batch has not been locally validated; earlier developer-reported PASS evidence does not cover these commits. Batch 08 remains OPEN.

## 2026-11-23 — UMRMP artifact/task boundary hardening (SOURCE COMMITTED; VALIDATION PENDING; main 981e097922b98c9fea3ac85910c7a434204ced1f)

The generic managed package path now selects only supported GGUF/Safetensors primary artifacts and does not use largest-file heuristics. Unsupported/ambiguous packages remain visible but cannot be reviewed for installation or inference. Pinned pipeline task metadata is authoritative and hyphenated identifiers are preserved end-to-end; conflicting client task overrides fail closed. See [UMRMP Runtime Integration Audit](protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md), [UMRMP Contract](protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md) and [Validation Log](history/VALIDATION_LOG.md).

The only concrete managed inference adapter remains llama.cpp-cli for GGUF text_generation. Safetensors is inspectable but not inference-ready. Local validation for this source batch is pending; Batch 08 remains OPEN.


## 2026-11-23 — ADR-107 focused validation checkpoint

Developer-reported local validation for source baseline `425ade9e4e5aedf37f23aaf51e3cdc5172294862`:
- Backend focused suite: **227 tests PASS**; compileall (23 files) PASS; Ruff (15 files) PASS.
- Desktop focused tests: model presentation **15/15 PASS**, native inference service **95/95 PASS**; Dart formatter check **4 files / 0 changed** after formatting; Flutter analyze **69 info / 0 warning / 0 error**.

**Status:** Focused ADR-107 regression validation PASS. Batch 08 operational acceptance remains OPEN. The concrete managed inference baseline is still GGUF text generation via `llama.cpp-cli`; Safetensors has bounded inspection but no registered inference adapter. Production signed trust/replay inputs, real Runtime artifacts and lifecycle, Darwin/Windows native security acceptance and packaged model inference remain outstanding. Exact evidence and scope are recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-11-23 — UMRMP Batches 09–13 plan recorded; UI-first gate required

The detailed [implementation contract](roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md) is now the durable source of truth for the next UMRMP work. The Desktop UI preview must be implemented and presented first. It must show the complete model-scoped journey (inspection, compatible engines, separate installability/installation/activation/readiness states, trusted download/install, health check, rollback and negative/error states) without fabricating backend success. Backend/operational Batch 09–13 work is blocked until explicit developer approval of that UI. Batch scopes, target source areas, exit criteria, security invariants and progress ledger are specified in the plan. Registration commits: `5af85de7dd2054295dc8122a7a13c303171465a6` (plan), `8b7a487197e271a3e874e90fe34c1e3d97eb63a8` (root project context). No UI or runtime implementation is claimed by this documentation change.


## 2026-11-23 — Discovery Runtime UI Preview source implementation (VALIDATION / APPROVAL PENDING)

Desktop UI source now includes model-card engine status and the **Install inference engine** handoff, model-scoped **Discovery Runtime** candidate cards/search, the existing signed-candidate consent/install path, and installed managed-runtime cards reconciled from the actual installed inventory. The Discovery Runtime search currently filters model-scoped compatibility candidates; global runtime catalog search is not connected. The bundled engine manifest remains unchanged and continues to report unbuilt/unverified engines accurately. This is a UI Preview implementation only: local formatting, focused Flutter tests/analyzer and manual review are pending. Developer explicit approval is required before Batch 09–13 backend/operational work. Details and exact source commits: [Local AI Setup screen](desktop/LOCAL_AI_SETUP_SCREEN.md) and [UMRMP implementation plan](roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md#11-ui-preview-source-implementation--2026-11-23-not-yet-validated-or-approved).


## 2026-11-24 — Repair duplicated Native Inference screen class body (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop analyzer report exposed a malformed splice in `native_inference_screen.dart`: a byte-for-byte duplicate of 3,914 source lines had been inserted between the Runtime Discovery search method and its continuation. The duplicate also contained a second `NativeInferenceScreenState` method body and a misplaced duplicate painter declaration, prematurely closing the State class. The repair removes only that exact duplicate block, restores the split task-slug regular expression using the Backend's `[a-z][a-z0-9._-]{0,127}` contract, and leaves one canonical copy of each method and painter. No model/runtime behavior is intentionally changed.

Developer-reported Flutter analysis failed before this correction with cascading scope errors and duplicate declarations. Re-run focused Flutter tests and targeted `flutter analyze`; no local validation PASS is claimed for this correction.


## 2026-11-24 — Runtime Discovery method continuation correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The prior splice repair removed the duplicate class body but left the Runtime Discovery method's split expression incomplete. This follow-up restores the complete task-slug validation, conditional assignment, source-status update and `setState` closure. The remaining class body is retained once. Local Flutter analyzer and focused test results are still pending.


## 2026-11-24 — Remove residual duplicate task assignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Final source inspection found one residual duplicated assignment in the reconstructed Runtime Discovery method. The duplicate line is removed; the method now has a single task assignment followed by the anchored task-slug check, source-status update, and complete async error/finally handling. Local Flutter validation remains pending.


## 2026-11-24 — Fix Runtime Discovery const-expression compile errors (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Desktop validation after the Native Inference screen splice repair found three compile-time const-expression issues in `discovery_runtime_section.dart`: interpolated managed-model metadata was placed inside a const widget subtree; `OutlinedButton.icon` was incorrectly invoked as const; and a conditional `widget.task` expression was placed inside a const Text. Removed only those invalid const qualifiers while retaining const on static child values. Existing focused widget coverage exercises upstream results with managed model metadata and unknown task. Developer-reported service suite reached 100 passing tests, but both focused test files failed to load because the shared screen dependency did not compile. Targeted analyzer reported 2 errors and 63 info-level lints. Re-run analyzer and both focused Flutter test files after pulling; no Desktop PASS is claimed.


## 2026-11-24 — Universal Runtime Discovery Backend focused validation PASS

Developer-reported local validation on `main` baseline `cadd470321a985d9b3b58927f9baeb772752db64`:
- Targeted Backend Ruff: **PASS** (`All checks passed!`).
- Runtime Discovery service/API unittest modules: **10/10 PASS**.
- Targeted compileall: **PASS**, no diagnostics.
The focused Backend discovery gate is closed. Discovery remains read-only: GitHub repository results and Homebrew formula metadata are not installable candidates. GitHub Release asset resolution, distribution-specific installer adapters, signed immutable package/dependency verification, managed lifecycle and real model inference remain open.


## 2026-11-24 — GitHub Release asset discovery source slice (VALIDATION PENDING)

Universal Runtime Discovery now has a separate read-only latest-stable-release lookup for exact app-allowlisted GitHub upstream repositories. It returns release tag/date/URL and bounded asset metadata, filters URLs to the exact repository's HTTPS GitHub release-download path, and labels publisher-declared digests as unverified. Platform/architecture remains unassessed. No artifact is downloaded, trusted or made installable. Focused regression tests are committed; developer-local validation is pending.


## 2026-11-24 — Fix GitHub Release asset URL userinfo filtering (VALIDATION PENDING)

The developer-reported 14/15 test run exposed that the valid GitHub asset was rejected. HTTPX represents absent URL username/password as empty strings, not `None`; checking `is not None` therefore rejected every ordinary asset URL. The URL validator now rejects non-empty `url.userinfo` instead, while preserving HTTPS/host/repository-path/port/query/fragment checks. The regression fixture now also includes a credential-bearing github.com URL and asserts that only the valid repository asset remains. Ruff, focused unit tests and compileall must be rerun locally.


## 2026-11-24 — GitHub Release metadata discovery focused Backend validation PASS

Developer-reported local validation on `d7a2cb0ead5d8af9aeb69b79a3e7f96e7ba2980a`: targeted Ruff **PASS**, Runtime Discovery service/API unittest modules **15/15 PASS**, and targeted compileall **PASS** with no diagnostics. The read-only latest stable Release metadata endpoint's focused Backend validation is closed. No artifact download or verification, platform assessment, installability, signed acquisition, managed lifecycle or end-to-end inference is established.


## 2026-11-24 — Universal Runtime Extension Platform (BATCH 1 SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The approved architecture is an extensible Runtime platform, not a finite engine allowlist. The contract, gap analysis and four-batch roadmap are recorded in:
- docs/protocols/RUNTIME_EXTENSION_CONTRACT.md
- docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md
- docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md
- ADR-111 in docs/03_ARCHITECTURE_DECISIONS.md

Batch 1 adds the strict Descriptor v1 parser and tests; developer-reported focused validation passed (13/13 tests, Ruff and compileall). Batch 2 source adds a Runtime-ID-independent trusted-core connector registry, bounded discovery, source-kind/origin binding, unverified discovery state, host requirement/target evaluation and deterministic dependency-first planning. Batch 2 local validation is pending. Remote production connectors, publisher signature verification, sandboxed Extensions, generic install execution and Desktop integration remain open. The parser does not authorize installation. Source commit: d3c3a50453f6018303199516ceed312967269c05.


## 2026-11-24 — Universal Runtime Extension Platform Batch 1 validation and Batch 2 source

Developer-reported local validation for Descriptor v1 Batch 1 passed: 13/13 focused unittests, targeted Ruff passed, and targeted compileall completed without diagnostics. This closes only the parser/contract validation gate.

Batch 2 source adds a Runtime-ID-independent registry for explicitly injected trusted-core source connectors, bounded query/result limits, source-kind and HTTPS-origin binding, explicit unverified/not-assessed discovery state, host capability requirement evaluation, exact target matching, and deterministic dependency-first planning. Required missing dependencies and cycles fail closed; optional missing dependencies are warnings. This is planning infrastructure only: production network connectors, signature verification, signed Extension loading, artifact download, Manifest v2 candidate mapping, install execution, activation, inference dispatch and Desktop integration remain open. Batch 2 local validation is pending.

 
## 2026-11-24 — Batch 2 local validation confirmed

Developer-reported local validation from `backend/`: targeted Ruff PASS; combined Descriptor v1 and Runtime resolution suite PASS (24/24); targeted compileall completed without diagnostics. Batch 2 focused validation is complete. Production network connectors, signature verification, signed sandboxed Extension loading, artifact download, Manifest v2 candidate mapping, install/activation, inference and Desktop integration remain open. Next planned phase: Batch 3 signed Extension Host and standard inference protocol host.

 
## 2026-11-24 — Batch 3 implementation source update (LOCAL VALIDATION PENDING)

Implemented source foundations:
- Signed Extension Manifest v1 with strict bounded JSON parsing, duplicate-key rejection, ABI and capability validation.
- Detached Ed25519 signature verification against the existing release-owned Runtime Manifest Trust Store, using a separate `runtime-extension-*` trust domain, explicit signing-key-to-publisher binding and extension-ID revocation policy.
- Bounded raw WebAssembly package admission with exact module size/SHA-256 checks and an explicit capability-grant subset. Admission never imports or executes module code.
- A fail-closed sandbox dispatch boundary. Execution is denied unless an application-owned sandbox declares the complete isolation profile (no filesystem/network/process/environment plus bounded memory/fuel). The repository does not yet ship a concrete WASM sandbox engine; test doubles validate gating only and are not isolation evidence.
- A bounded OpenAI-compatible Chat Completions adapter with exact origin allowlisting, loopback-only cleartext HTTP, redirects and ambient proxy environment disabled, fixed request path, and prompt/token/timeout/response bounds.

Files added:
- `backend/agent/inference/runtime_extension_host.py`
- `backend/agent/inference/runtime_openai_protocol.py`
- `backend/tests/test_runtime_extension_host.py`
- `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`

**Still open before Batch 3 acceptance:** integrate a concrete maintained WASM runtime with enforceable fuel/memory/time limits and no WASI filesystem/network/process capabilities; persist consent-backed capability grants and extension revocations; connect extension identity and protocol dispatch to the runtime registry/adapter lifecycle; add real sandbox integration tests. Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate. No local validation PASS is claimed.


## 2026-11-24 — Runtime Extension Host Batch 3 focused validation checkpoint

Developer-reported local validation on corrective commit `5fb1bc04f8cbc4d77da3c8216c1f3c79838dde13`: targeted Ruff passed, `tests.test_runtime_extension_host` passed **18/18**, and targeted compileall for the two implementation modules completed without diagnostics. This closes the focused source lint/unit/compile gate only. Batch 3 remains OPEN: a concrete WASM sandbox and real isolation tests, durable consent-backed grants/revocations, and runtime-registry/protocol dispatch integration are still required. Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate.


## 2026-11-24 — Concrete Runtime Extension sandbox source update (LOCAL VALIDATION PENDING)

Added a Wasmtime-backed sandbox adapter using pinned `wasmtime==51.0.0`. It links no host imports and configures no WASI, creates a fresh Store/Instance per invocation, enforces memory/table/instance limits, fuel and epoch-based interruption, and validates the Extension ABI v1 input/output memory ranges. Real-WASM integration tests cover signed-host dispatch, success, forbidden imports, ABI failures, output bounds and fuel exhaustion.

This source implementation is not locally validated yet. The boundary is Wasmtime/WASM isolation, not a separate OS process; native runtime vulnerabilities remain in the Backend process threat model. Durable consent-backed grants/revocations, runtime-registry dispatch and Batch 4 Manifest v2 mapping remain open.


## 2026-11-24 — Wasmtime Runtime Extension sandbox focused validation PASS

Developer-reported local validation from `backend/` on source commit `d865afbdb89a5129163bea2abf2727b801619acb`: pinned Wasmtime 51.0.0 installed successfully; targeted Ruff passed; combined Extension Host and Wasmtime sandbox tests passed **29/29**; targeted compileall completed without diagnostics. The epoch-timeout test now deterministically triggers the watchdog. This validates only the focused Backend sandbox/host source slice. The sandbox is not separate OS-process isolation. Durable consent-backed grants/revocations, runtime-registry/protocol dispatch, Batch 4 Manifest v2 mapping, managed installation/activation, readiness and end-to-end inference remain open.


## 2026-11-24 — Durable Runtime Extension authorization/dispatch focused validation

Developer-reported local validation after fast-forwarding to `c707ebf60131ee93dae7fb84655d972ca19b6639`: targeted Ruff passed; combined Runtime Extension runtime, inference adapter, Extension Host and Wasmtime sandbox suites passed **45/45**; targeted compileall completed without diagnostics. This closes the focused Backend lint/unit/compile gate for durable consent-backed grants/revocations and Runtime Registry/protocol dispatch composition. Full Batch 3 remains open for release-owned Extension trust provisioning, user-facing consent workflow, signed descriptor-to-Manifest-v2 mapping, managed install/activation integration and end-to-end inference. Wasmtime is not separate OS-process isolation.


## 2026-11-24 — Runtime Extension release trust and consent source update (LOCAL VALIDATION PENDING)

The source now contains a dedicated Release-owned Extension trust configuration path, strict trust-domain/publisher-key validation, bounded signed ZIP package review, authenticated approve/decline, effective-grant listing and exact-package capability-revocation endpoints, durable package-scoped consent and a Desktop review/grant/revocation panel. macOS Release reads only the signed bundle resource; Debug requires a separately selected external config in the isolated Debug trust domain. Only `inference.custom_protocol` is grantable; unsupported host capabilities are not exposed as approvals. Consent does not install, bind, activate or execute an Extension.

The checked-in Release trust resource remains `{}` intentionally. The delivery mechanism is implemented, but production approval stays disabled until Release/Security owners provide reviewed public-key and publisher-binding values. Backend, Desktop and Runner local validation remain pending. Contract: `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md`.
## 2026-11-24 — Host Collector / Runtime Extension Discovery integration (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

The existing SystemProfiler is connected to the HostCapabilityInventory mapper and descriptor target/dependency/requirement resolver through the app-owned source connector registry and authenticated read-only discovery endpoint. Developer-local focused tests passed 30/30 and targeted compileall completed without diagnostics. Ruff reported UP035 and B008; both exact findings have been corrected in source commits `7db02e8dcfa13f9ff9fdf7e4712cf245f4b7ea65` and `c0255dfd4f98cac0e122a7cdedb064f265e1adff`. Re-run the same focused Ruff, unittest and compileall commands on corrected HEAD before declaring this batch validated. Official production source connectors, publisher-bound descriptor signatures, signed Manifest v2 conversion/installer execution, live inference dispatch, managed engine adapters, Desktop E2E and real Release trust provisioning remain open.

## 2026-11-24 — Runtime Extension Discovery import-order correction (LOCAL REVALIDATION PENDING)

The latest developer run passed the focused Discovery/Resolution/API tests (30/30) and targeted compileall emitted no diagnostics. Ruff reported one remaining I001 in the Discovery module. The standard-library import order is corrected in commit `ba3731d9b847d1740ee5697afa64a4fa3a386ec3`. Re-run focused Ruff, unittest and compileall on this HEAD before marking validation PASS.



## 2026-11-24 — Host Collector / Runtime Extension Discovery focused validation PASS

Developer-reported local validation on corrected `main`: targeted Ruff **PASS** (`All checks passed!`); focused Discovery/Resolution/API unittest suites **30/30 PASS**; targeted `compileall -q` completed without diagnostics. This closes the focused Backend lint/unit/compile gate for the Host Collector → Discovery → Requirement Resolver integration. It does not establish production source connectors, publisher-bound descriptor signatures, signed Manifest v2 conversion/installation, live inference dispatch, managed engine adapters, Desktop E2E or Release trust provisioning. Discovery remains read-only and non-install-authorizing. Exact commands and scope are in `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — First official Runtime Extension source connector (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The app-owned Runtime Extension source registry now registers a read-only official llama.cpp GitHub Releases connector by default. It is pinned to the existing single `ggml-org/llama.cpp` source catalog entry and emits structurally validated Descriptor v1 records for supported archive assets only when the upstream API supplies a valid SHA-256 digest. Network redirects and ambient proxies are disabled; response size and JSON shape are bounded; asset host/path and release identity are checked. Target classification fails closed rather than treating an accelerator-specific archive as a CPU build.
The upstream digest remains an unverified source assertion, not local artifact verification or publisher signature. Discovery stays unverified and non-installable. Other official sources, descriptor publisher-signature verification, signed Manifest v2 conversion, UMRMP installation and end-to-end inference remain open. Developer-local Ruff, focused tests and compileall are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Official llama.cpp Runtime Extension connector (LOCAL VALIDATION PENDING)

A default trusted-core connector now adapts the existing pinned `ggml-org/llama.cpp` release catalog to Runtime Extension Descriptor v1. It only emits supported archive candidates carrying a valid upstream-reported SHA-256; network response bounds, redirect/proxy policy, duplicate-key handling, release identity and asset URL constraints are enforced. CPU and Metal classification require explicit filename backend markers. The records remain unverified and non-installable because upstream digest metadata is not local artifact verification or publisher signature. Additional official connectors, descriptor trust, signed Manifest v2 conversion and UMRMP installation remain open. Local Ruff, focused tests and compileall are pending; exact commands are in `docs/history/VALIDATION_LOG.md`.

The source registry is keyed by `(source_kind, connector_id)` and supports multiple trusted-core connectors under one protocol family with an aggregate per-kind result cap. The llama.cpp connector is the first registered instance; the embedded source catalog remains a single-entry v1 catalog.

## 2026-11-24 — Official llama.cpp Runtime Extension connector focused validation PASS

Developer-reported local validation on `main` commit `a8475702a09b4baf7e3695249f1ee89eb20f9050`: targeted Ruff **PASS** (`All checks passed!`), focused Backend unittest suite **42/42 PASS**, and targeted `compileall -q` completed without diagnostics. This closes the focused lint/unit/compile gate for the first official llama.cpp GitHub Releases connector, multi-connector registry, Host Collector discovery/resolution and Descriptor v1/catalog regressions. It does not establish publisher-bound descriptor signatures, local artifact integrity verification, additional official connectors, signed Manifest v2 conversion, UMRMP install/activation, managed engine adapters, live inference dispatch, Desktop E2E or Release trust provisioning. Discovery remains read-only, unverified and non-install-authorizing. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Runtime Descriptor publisher-signature admission foundation (LOCAL VALIDATION PENDING)

Added bounded exact-byte Ed25519 verification for Descriptor v1, publisher-key binding, descriptor-ID revocation and optional release-owned descriptor trust configuration. Backend composition exposes the descriptor policy only when explicit descriptor publisher bindings exist. The existing release trust resource remains `{}`; no production key or publisher identity was invented. The llama.cpp connector still supplies no signed descriptor envelope, so live discovery remains unverified and non-installable. Local Ruff, focused tests and compileall are pending; see `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`, ADR-112 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Runtime Extension to UMRMP v2 candidate binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The signed Descriptor v1 plan now has an authenticated review path into the existing UMRMP v2 candidate/consent/install lifecycle. The bridge never synthesizes a Manifest or signature. It verifies publisher-signed descriptors, registered source origins and measured host requirements, then binds exact package identity, target, dependency metadata, artifact URL/digest/size/archive format and supported installer operations to a separately signature/freshness/replay-verified Manifest v2 candidate. Complete signed review metadata and signed probe policies are mandatory.

A successful review creates the existing server-owned candidate consent session. The existing decision endpoint performs fresh revalidation and routes approval through the existing operation manager, downloader and Manifest v2 installer. Review itself does not install, activate or execute. ADR-113 and the protocol contract describe the binding.

Source is committed on `main`; focused local Ruff, unittest and compileall remain pending. The default llama.cpp connector still supplies no signed Descriptor envelope and Release trust remains `{}`, so live extension review remains unavailable. This closes the implementation foundation for Descriptor→UMRMP candidate binding, not Batch 4 acceptance. See `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`, ADR-113 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Runtime Extension active Runtime protocol API (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend now exposes explicit authenticated binding and dispatch routes for consented signed Runtime Extensions. Binding is limited to the exact active managed Runtime; invocation re-admits the signed package and durable grants and uses the existing app-owned protocol dispatcher, which rechecks active identity, binding, revocation, publisher signature and module digest before Wasmtime execution. Package bytes are re-supplied per request and not persisted. The standard managed GGUF generation path is unchanged. Developer-local validation is confirmed: Ruff clean, 62 focused tests passed, compileall and `git diff --check` clean (2026-11-24). Real signed package/active Runtime smoke testing and production trust provisioning remain open.

## 2026-11-24 — Unified Model Inventory T1 accepted

T1 of the Local AI Setup model-to-runtime integration sequence is accepted for the source-aware Hugging Face/Ollama inventory contract and read-only aggregate inventory API. Developer-local validation on the corrected `main` source passed: targeted Ruff, 89/89 focused/regression Backend tests, targeted compileall and `git diff --check`. Exact commands, pull base and evidence are recorded in `docs/history/VALIDATION_LOG.md`. This acceptance does not imply compatibility, runtime installability, Desktop handoff, activation/readiness or inference; those remain downstream tasks.


## 2026-11-24 — T2 Install engine entry flow (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Runtime Discovery now resolves selected models through the canonical source-aware inventory rather than the legacy managed-GGUF-only list. Desktop carries source kind, canonical model ID, revision, artifact ID and task from Downloaded Models; Ollama inventory refresh is included. Backend distinguishes stale/ambiguous references, task mismatch and Ollama daemon unavailability. Unknown metadata remains unknown and read-only discovery remains separate from compatibility and install authorization.

Developer-local Backend and Desktop validation is pending. Exact commands are in `docs/history/VALIDATION_LOG.md`. T2 is not validation-accepted; T3 remains next.

## 2026-11-24 — T3 Compatibility-backed Recommendation accepted

T3 is locally validated within its focused scope on `main` source HEAD `4b48e617d312dc0803a6fcd2d0a5655491b9a485`. Developer-reported Backend validation: Ruff clean, 152 focused/regression tests passed, targeted compileall clean. Desktop validation: 119 focused widget/service tests passed, targeted analyzer reported no errors (82 info-level lints remain), and `git diff --check` was clean. The Desktop source identity references and duplicated-reason widget assertions were corrected before the passing run. See `docs/history/VALIDATION_LOG.md` and `docs/desktop/DESKTOP_TESTING.md` for commands and evidence.

This acceptance is limited to compatibility recommendation and its named Backend/Desktop test scope. It does not establish full-suite/E2E behavior, runtime installation, activation, readiness, or live inference. T4 remains the next separate milestone and has not been started.

## 2026-11-24 — T4 Unified Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

T4 now has a unified Desktop discovery flow: one Desktop service operation composes the model-scoped Legacy Runtime Discovery results with Runtime Extension descriptor discovery against measured host facts. The shared result list retains each record's discovery origin, source/publisher identity, trust state and host compatibility state.

Extension descriptors remain unverified and non-installable in this flow. Extension lookup failure is isolated from Legacy results. No discovery result bypasses signed descriptor admission, exact signed UMRMP candidate binding or the existing consent/install lifecycle.

Focused local Flutter tests, analyzer and diff-check remain pending. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`. T4 is not yet validation-accepted.

## 2026-11-24 — Native-only Runtime catalog Desktop validation pending

The developer's focused Desktop run passed NativeInferenceService tests (115/115) but the Discovery widget suite had one stale assertion typo: the test expected `UMRMP` while the rendered UI correctly says `UMRP`. The assertion was corrected in commit `e7880b80d42a7a177e1e205154155674fefe2cfb`. Targeted analyzer output showed 82 info-level diagnostics and no warning/error diagnostics; its exit code was not captured. Root `git diff --check` passed. Re-run both focused Flutter test files, analyzer and root diff-check on the corrected HEAD before marking the Desktop slice PASS.

## 2026-11-24 — Native-only Runtime catalog focused validation PASS

The developer reran the corrected Desktop source on `f9a903c30`: NativeInferenceService tests **115/115 PASS**, Discovery widget tests **10/10 PASS**, and root `git diff --check` **PASS**. Targeted `flutter analyze` reported 82 info-level diagnostics and no warning/error diagnostics in the supplied output; process exit code was not separately captured, so informational findings remain outstanding. Backend focused Ruff, 19 tests and compileall had previously passed after the catalog type correction. The named focused validation slice is PASS. No real artifact download, publisher signature, signed candidate, installation, activation, readiness or live inference is claimed.

## 2026-11-24 — T6 managed Runtime → adapter → inference (SOURCE WIRED; VALIDATION PENDING)

Backend already contains the managed generation route, the app-owned `llama.cpp-cli` GGUF/text-generation adapter and exact active-candidate/probe checks. Desktop now exposes a prompt/result panel only when compatibility reports `model_ready=true` for active managed GGUF text generation; it invokes the existing managed inference service with canonical model identity. No bundled or Ollama fallback is introduced. Source implementation and widget tests are committed; developer-local validation is pending. Genuine signed Development trust/replay inputs, real install/activation and model-backed inference remain required. See `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — T6 Backend validation follow-up (REVALIDATION PENDING)

The developer reported 130 passing tests, 2 failures and 42 passing subtests in the focused Backend suite, plus one Ruff import-order error. Source follow-ups on main defer Wasmtime sandbox import until Runtime Extension host creation, stabilize the Ollama cancellation test's request-state fixture, and sort imports. Commits: b0ca87c629517ad3aeb953612650d997307e2079, 37768ab254c621afad500b5a08e21dc933e1a5b8, 08cae0ae49e57b6d67a505e48f35ca760bd5791f. The pinned Wasmtime dependency remains required when Runtime Extensions are composed. Local revalidation is pending; T6 remains OPEN and real signed-runtime/model inference evidence is still required.

## 2026-11-24 — T6 Backend validation milestone

Developer-local focused Backend validation is PASS: 132 pytest tests, 42 subtests, Ruff, compileall and git diff --check all passed. Desktop validation is the next pending gate. T6 remains operationally OPEN until genuine signed-candidate installation, activation/probes, restart recovery and real managed-adapter model inference are demonstrated.


## 2026-11-24 — T6 managed inference focused validation status

T6 source is committed on `main` and its focused Backend/Desktop validation is now developer-reported PASS on source HEAD `191ebc2d66988406fb8856993200982fbb8ad9fb`: Backend 132 tests + 42 subtests, Ruff and compileall clean; Desktop 118 focused Flutter tests, targeted analyzer with 79 info-level findings and no warning/error diagnostics, and diff-check clean. Dart formatting was not run and is not an acceptance gate.

T6 remains operationally OPEN. Genuine signed Development Candidate/replay provisioning, actual UMRP install and activation, signed probes, Backend restart recovery, and real model output through the managed adapter are still required. This evidence does not claim E2E acceptance.

## 2026-11-24 — Runtime Discovery source-origin badges (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Discovery Runtime cards now visually distinguish exact app-allowlisted upstream project identities with a green `official source` badge from community/unverified and unsigned Runtime Extension discovery records with an orange `informal source` badge (`#F2994A`). This is a provenance-only UI classification: it does not authenticate release assets or alter compatibility, installability, signed UMRP consent, installation, activation or readiness. Widget tests cover both labels/colors. Local Flutter test/analyzer and root diff-check are pending; see `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`.

## 2026-11-24 — Runtime Discovery source-origin badge validation PASS

The developer validated the source-origin badge slice on `55cecb62265ffa7a90fd4bcfd57fa558eaf52e39`: `discovery_runtime_section_test.dart` 10/10 PASS; targeted analyzer reported 3 info-level interpolation lints and no warning/error diagnostics; root `git diff --check` PASS. No formatter run. This closes only the badge slice. T6 operational acceptance remains OPEN pending genuine signed candidate/replay inputs, actual managed install/activation and signed probes, fresh-process recovery, and real GGUF inference through the active managed adapter. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — T6 next gate: native llama.cpp Release Candidate build

The Runtime Release Runbook now pins a provisional upstream evaluation source commit (`b1b770d90d94cad9e9ea5b993bdbc383a522fb28`, `llama.cpp` release label `v1.0.0`) and provides native macOS Apple Silicon build/audit commands. The tag itself is unsigned and release metadata is mutable; no trust or release approval is inferred. Actual build/audit remains blocked because the available execution host is Linux x86_64 and the builder explicitly rejects cross-compilation. No artifact or digest exists yet. T6 remains operationally OPEN; the next evidence must come from a native macOS target build and independent archive audit. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — macOS arm64 llama.cpp Build/Audit prepared

The developer confirmed Apple Silicon arm64. The Runbook now provides a pinned `llama.cpp` Metal build and audit procedure for commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`, including toolchain checks, clean checkout, archive audit, digest capture and CLI smoke checks. Commands must run on the user's native Mac; they have not yet been executed. Native Build/Audit remains PENDING, and T6 operational acceptance remains OPEN. No artifact, digest or PASS result is claimed. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`.


## 2026-11-25 — llama.cpp macOS RPATH correction (REVALIDATION PENDING)

Native macOS arm64 Build produced a 77-entry TAR.GZ and the archive audit/digest/extraction checks succeeded. The first extracted CLI launch failed because `LC_RPATH` was absent although `libllama-cli-impl.dylib` was present. A diagnostic-only RPATH addition to the extracted binary enabled `llama-cli --version` and `--help`; required adapter flags were present. The builder was corrected to set `CMAKE_INSTALL_RPATH=@loader_path/../lib` and a regression assertion was added. The previous artifact predates this source fix and must not be used as evidence for the corrected builder. Backend regression tests and a fresh native macOS rebuild/audit/CLI smoke are pending. `otool -L` also exposed absolute Homebrew OpenSSL dependencies; portable external dependency handling remains unresolved. Runtime trust, source-artifact linkage, provenance, signed Manifest v2 and T6 operational acceptance remain OPEN. Details and exact evidence: `docs/history/VALIDATION_LOG.md`; procedure: `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`.

The RPATH flag is restricted to Darwin targets so Windows builds do not receive a Mach-O-specific linker setting; follow-up builder commit `1114aa0ae4d4cc52842a9fb49fa5c3d6d9d87f9a`.


## 2026-11-25 — llama.cpp v3 native macOS package status

Developer-reported v3 audit, SHA-256, extraction, relative Mach-O RPATH inspection and unmodified CLI `--version`/`--help` smoke succeeded. Archive SHA-256: `2d9dd3342f04269a2de513229e342e69dd351df06f043c5c3240401bee132511`. Absolute Homebrew OpenSSL 4 dylib references remain in packaged executables/libraries and block portability. Audit explicitly does not establish source-artifact linkage or runtime trust. T6 operational acceptance and Release approval remain OPEN. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-25 — macOS llama.cpp dependency portability follow-up

The v3 package dependency scan found Homebrew OpenSSL 4 absolute paths in seven packaged Mach-O files. The pinned upstream CMake source confirms this comes from optional cpp-httplib HTTPS support (`LLAMA_OPENSSL`). The Darwin builder now disables that optional integration for the current local-GGUF `llama-cli` managed-inference vertical; the trade-off is that packaged `llama-server` does not provide HTTPS/TLS. This is Darwin-only and covered by a regression assertion. Focused tests and a fresh native build/dependency scan are pending developer-local validation. The v3 artifact remains non-portable; Release and T6 operational acceptance remain OPEN. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.


OpenSSL report semantics were tightened: Darwin records the builder's explicit `OFF` override; other targets report `upstream_default` rather than claiming OpenSSL is installed or HTTPS is enabled. Focused tests and native rebuild remain pending. See the runbook and Validation Log.

## 2026-11-25 — ADR-119 model-adapter execution (SOURCE IMPLEMENTED ON MAIN; LOCAL VALIDATION PENDING)

The three planned implementation batches are source-committed directly to `main`: package-store-backed active-candidate binding API; Runtime lifecycle execution lease plus host-mediated prepare/finalize execution; and `generate-managed` integration with focused regression tests. The trusted app-owned Runtime adapter remains the only component with model-file/executable/process authority. No-binding inference preserves the existing managed adapter path. The package, signature, module digest, current consent/revocation and complete Runtime candidate fingerprint are revalidated at execution.

**Validation is pending on the developer's macOS.** No local Ruff, pytest, compileall, diff-check or real signed-package/model-backed smoke PASS is claimed. Exact commands are recorded in `docs/history/VALIDATION_LOG.md`. ADR-119 is source-implemented but not validation-accepted or operationally accepted. Latest documentation synchronization commit: `a97eb98ad2a7017cb6b0f9a3026b48aa27b31ba5`.


### ADR-119 source follow-up — 2026-11-25

Follow-up hardening on `main` adds writer-priority for queued lifecycle mutations (so new inference leases cannot indefinitely starve activation/rollback), bounded streaming and strict UTF-8/content-type validation for the model-adapter binding request, and test/import cleanup. Latest source commit at this synchronization: `9f0e411555060f5e646a03c42f1aa57bd73e37a1`; latest contract synchronization: `c371568b0a75dc86c35c58cc66f692fae7b7bedf`. Validation remains pending; no Ruff, pytest, compileall, diff-check or operational smoke PASS is claimed.


## 2026-11-25 — ADR-120 direct official-upstream Runtime acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Product owner approved direct acquisition from exact official upstream sources without a MYAGENT-hosted manifest/artifact service or mandatory MYAGENT-signed Manifest. ADR-120 supersedes ADR-118's exclusive signed-manifest install gate. The first source slice adds an allowlist-backed GitHub Releases resolver/downloader for Darwin/Windows x86_64/arm64, explicit consent, bounded asset size, restricted HTTPS release-CDN redirects, publisher SHA-256 comparison when supplied, and local SHA-256 recording. Authenticated `POST /api/v1/native-inference/runtime-discovery/releases/acquire` stores the artifact under managed Runtime download storage and returns `not_installed`. Focused mocked-HTTP tests were added. Source branch: `feature/upstream-runtime-acquisition`; latest source/doc commit at this context update: `32aaa9ca114e277c3146a437d7b9294c438d8308`.

**Important boundary:** this is real source download acquisition, not Runtime installation. The typed upstream candidate has not yet been connected to the existing consent, installer, Registry, activation, rollback and recovery pipeline. No Runtime is claimed Installed/Active/Ready. PyPI/vendor-specific adapters and the Ollama/whisper/OpenVINO/MLX-LM package-specific lifecycle remain outstanding. Local macOS Ruff, pytest, compileall and diff-check are pending; do not infer success.


### 2026-11-25 — Direct upstream acquisition Desktop handoff

The first direct-upstream adapter is deliberately registered only for `ggml-org/llama.cpp`. The Backend marks this source with `acquisition_supported=true`; other official repositories remain discoverable without a download action until their own distribution adapters are implemented. Desktop now shows the download action only for a registered source, asks for explicit consent, calls the authenticated Backend acquisition endpoint, validates the returned path and SHA-256, and reports that the artifact is downloaded but not installed or active. Source branch remains `feature/upstream-runtime-acquisition`.

**Remaining:** connect the downloaded archive to typed upstream candidate review/consent and the existing managed installer/Registry/activation/recovery path; implement Ollama, whisper.cpp, OpenVINO and MLX-LM source-specific distribution adapters; add resumable operation/progress persistence; local Backend and Flutter validation is pending.


### PR handoff — direct upstream llama.cpp acquisition

Draft PR: [#342](https://github.com/MiladShzDev/workflow/pull/342), branch `feature/upstream-runtime-acquisition`, latest branch tip (see PR). It contains the first working-source slice for official llama.cpp GitHub release resolution/download and the Desktop consent/download action. The downloaded archive is not yet admitted to the managed installer/Registry/activation lifecycle. Backend and Flutter CI status was not yet available when recorded; local validation is pending. Do not merge or call the feature complete until validation and managed-install integration are done.

### TensorFlow Lite adapter source batch — focused local validation PASS; model smoke pending (2026-11-27)

Added a narrow TensorFlow Lite BERT-style text-embedding driver for macOS arm64 CPU (`tflite` + `embeddings`). It requires local `model.tflite`, `config.json` and `tokenizer.json`, validates the TFLite FlatBuffer and static token/float-output contract, and runs the CPU Interpreter offline with bounded resources. Backend and Desktop catalogs now include TensorFlow embeddings; the 30-entry inventory has 18 implemented drivers and 12 fail-closed declarations. Developer-reported focused local validation passed: 34/34 adapter/registry tests, targeted Ruff, compileall and repository diff-check. Model-backed embedding, compatibility/quality, provisioning, Desktop integration and operational acceptance remain unverified. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-27 — PyTorch TorchScript embeddings adapter (local validation pending)

A source-specific offline PyTorch BERT-style embeddings adapter is committed for macOS arm64 CPU. It accepts a local TorchScript `model.pt`, `config.json` and `tokenizer.json`, requires an app-managed Python environment, runs `torch.jit.load` on CPU and returns validated embeddings through a strict forward signature. It does not support arbitrary PyTorch checkpoints/state dictionaries, GPU/MPS, other hosts, generic PyTorch execution or training. Backend/Desktop catalogs declare embeddings; the registry has 19 implemented drivers and 11 deferred declarations. Focused local validation and real model-backed smoke remain pending.

## 2026-11-27 — Diffusers CogVideoX video adapter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a task-specific offline Diffusers adapter for local CogVideoX text-to-video on Linux x86_64 CUDA. It returns validated MP4 bytes and does not download or install packages/models. The registry now has 20 implemented drivers and 10 fail-closed declarations. Video Chat asset persistence/API and Desktop playback remain unimplemented. Focused local validation and real model-backed CUDA smoke are pending; see `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.
 to the existing model-scoped signed-candidate review and one-time consent workflow. Install is enabled only for a card's exact mapped Runtime ID when the current model/host compatibility result reports both `installable=true` and `inference_adapter_available=true`. The card preserves the selected model/source/revision/artifact/task context and filters consent reviews to that exact Runtime ID.

Approval reuses the existing durable RuntimeInstallOperation API and installer path. Desktop polls and restores operation status, displays stage/package progress, supports cooperative cancellation and refreshes the installed inactive inventory after success. The static 30-entry discovery catalog remains non-authoritative; all entries retain `install_supported=false`. No production trust material, replay checkpoint, signed artifact or Runtime installability is added. Local Flutter/Backend validation is pending; production acquisition remains fail-closed.

## 2026-11-28 — OpenVINO PyPI focused validation checkpoint

The optional PyPI release metadata compatibility regression is locally validated on macOS at source HEAD `00cbe96db5f43472b65a40cc89e0b1a563e13935`: 34/34 focused tests across resolver, wheelhouse contract, acquisition and Runtime candidate; targeted Ruff; targeted compileall; and `git diff --check` all passed (developer-reported output). The initial fixture mismatch was corrected to use Python 3.14-compatible wheel filenames.

This checkpoint is not live operational acceptance. Batch 4B remains OPEN pending real PyPI review/acquisition and managed installation evidence. Runtime activation/Registry consistency and Adapter health/readiness belong to Batch 5; model-backed inference belongs to Batch 6. No success is claimed for those gates. Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-28 — Latest Desktop MLX-LM review validation

The MLX-LM candidate-review service timeout was raised from 15 to 60 seconds, with a delayed-response regression test. Developer-reported macOS validation at 9e6f968de308a32dd0b47fd41f56c19617a9de47 passed 125/125 focused Flutter tests; formatting and root diff-check completed. Targeted analysis reported 86 info-level diagnostics (no warning/error diagnostics shown), so it is not a clean analyzer run.

The local Backend review request took 22.588128 seconds and returned HTTP 200. The candidate still carries PyPI-metadata-only trust and lacks publisher identity verification and signed-candidate binding. Wheel installation, inactive Registry publication, activation/readiness and model-backed inference are not proven. Detailed evidence: docs/history/VALIDATION_LOG.md.


## Latest Desktop UX implementation — MLX-LM installation (2026-11-28)

A feature-branch source update now makes the first MLX-LM Install click carry the explicit one-time consent through exact PyPI wheelhouse acquisition/verification, fresh candidate review, approval and the existing durable installation operation. The redundant second candidate-install action is removed for MLX-LM. Bundled inference engine cards use a fixed 300 px height and compact candidate name/version presentation. Local Flutter formatting/tests/analyzer and root diff-check are pending; see `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`. This does not change the inactive-install boundary or imply activation/readiness/inference.

## 2026-11-29 — llama.cpp audit Ruff validation
The developer reran targeted Ruff after pulling `main`; both `backend/scripts/audit_llama_cpp_build.py` and `backend/tests/test_audit_llama_cpp_build.py` passed with `All checks passed!`. The 17 focused Backend tests passed on the immediately preceding revision and were not rerun with this lint result. This closes the lint gate only. It does not establish a native macOS package build/audit, source-artifact linkage, signed release/trust/replay readiness, managed installation, activation, readiness or GGUF inference.


## 2026-11-29 — Backend inference lint remediation checkpoint

The Backend inference lint remediation continues in small source-reviewed batches on `main`. The latest batch modernizes `collections.abc` imports, removes selected unused imports/bindings, and uses `datetime.UTC` in runtime manifest signature verification. These changes are not yet locally validated; see `docs/history/VALIDATION_LOG.md`. The original developer Ruff report is a historical baseline, not evidence of the current diagnostic count.


## 2026-11-29 — Ruff follow-up report and test-path correction

A fresh developer Ruff run reported 678 diagnostics (492 marked fixable, 53 unsafe). Targeted follow-up edits were committed to `main` for selected Software Factory and task-related tests. The attempted pytest path `backend/tests/test_api_vision.py` is absent; the existing test module is `backend/tests/test_api_vision_inference.py`. No local validation was performed by the assistant; current lint/test status remains pending until rerun. Details and commits are recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-11-29 — llama.cpp direct-release review contract
Desktop's runtime review parser now recognizes the `direct_upstream_release` candidate kind used by the official `ggml-org/llama.cpp` acquisition path. It validates release/tag/asset identity and size binding, the exact macOS arm64/Metal target, metadata-only trust fields, and the inactive install state. Source commit: `79139e1956d36f4361a1599df992dd9517e41056`. Desktop validation and live review remain pending; installation is not established.


## 2026-11-29 — Downloaded model card installed-engine badge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The installed inference engine indicator now uses a compact cyan/mint neon badge in the same metadata row as the model specialty, replacing the default Material Chip that previously consumed enough width to wrap below the specialty. The badge uses a dark teal gradient, luminous outline, restrained glow and memory icon; the exact Runtime ID/version remains in its tooltip. Ollama uses the same visual treatment. Runtime resolution, inventory, install/activation behavior and model classification are unchanged. Source commit: `ec171de3`. Local Desktop formatting, focused Flutter tests, scoped analyzer and diff-check are pending.


## 2026-11-29 — Lapis-blue downloaded-model runtime badge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The installed inference engine badge on downloaded-model cards now uses a lapis/azure blue neon palette instead of mint/teal: `#4F7DFF` accent, `#0A1D4A` dark gradient base and `#DCE7FF` label. Compact inline placement, memory icon, luminous border/glow, tooltip and runtime behavior are unchanged. Source commit: `5b686442`. Local formatting, focused Flutter tests, scoped analyzer and diff-check are pending.


## 2026-11-29 — Wan 2.2 GGUF Runtime misclassification fix (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Root cause: Desktop inferred a Runtime from artifact format alone. Since the catalog mapped GGUF to llama.cpp, the installed llama.cpp runtime was shown for Wan 2.2 video weights. Runtime resolution now combines format and task metadata, normalizes `Text-to-Video` to `video_generation`, and fails closed for ambiguous combinations. The catalog maps GGUF + `text_generation` to `llama.cpp-cli` and GGUF + `video_generation` to `stable-diffusion.cpp`; the catalog contract is now 31 unique engines. The stable-diffusion.cpp entry is compatibility metadata only (`install_supported: false`), not a claim of managed installation/activation support. Regression tests cover both task paths and format-only ambiguity. Source commits: `e9150f40`, `47842620`, `2678d506`, `45f2f955`, `9977278f`. For the exact artifact `off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf`, the upstream model card specifies stable-diffusion.cpp and companion UMT5 encoder + Wan2.2 VAE. Local formatting, tests, analyzer and diff-check pending.


### Follow-up — Wan 2.2 task-label and install-boundary refinements

The actual model catalog display label is `Text To Video` (space-separated); task normalization handles it as `video_generation`. For GGUF video models requiring stable-diffusion.cpp, Desktop shows **Requires stable-diffusion.cpp** and explains that MYAGENT does not currently manage installation, rather than offering a nonfunctional Install engine action. Commits: `51589423`, `9bd880ca`, `40896e13`. Local validation pending.


### Static review correction — Runtime catalog integrity guard

The unique-repository count guard now consistently expects 31 entries (`644a0a72`). Task normalization's whitespace/hyphen regular expression was corrected to match space-separated Hugging Face display labels (`af474173`). Local validation remains pending.

## 2026-12-19 — ComfyUI direct-upstream focused validation PASS

Developer-provided local validation after the formatter follow-up on the then-current `main` revision (expected HEAD `6991162efad5880aa4bc3f28180c88674837275b`; the local command output did not include `git rev-parse HEAD`):

- `pytest -q tests/test_comfyui_direct_upstream.py`: **8 passed**, one non-failing AnyIO `PytestRemovedIn10Warning`.
- `ruff check agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`: **PASS**, “All checks passed!”.
- `ruff format --check agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`: **PASS**, 2 files already formatted.
- `python -m compileall -q agent/inference/comfyui_direct_upstream.py`: completed without diagnostics; command sequence continued successfully.

**Result:** focused tests, Ruff lint, Ruff formatting and targeted compileall are **PASS** according to developer-provided output. Exact local tested SHA was not printed, so this evidence is associated with the current main follow-up but is not independently SHA-bound. This does not validate full Backend suite, real dependency acquisition, API/Desktop progress streaming, offline installation, ComfyUI startup/API, or MPS qualification. CUI-104 remains **BLOCKED**.

## 2026-12-19 — ComfyUI formatter final follow-up

Developer-local validation at the current pre-formatting main revision reported: focused tests **8 passed** (one non-failing AnyIO `PytestRemovedIn10Warning`), `ruff check` **PASS**, and `compileall` completed without diagnostics. `ruff format --check` identified two remaining long error-code raises in `comfyui_direct_upstream.py`; both were reformatted in commit `142fe241ffa844f5ab014eb54a907af90ae8a3e2`. The test/static results were produced before this formatting-only commit; post-commit checks are still required before recording a complete validation PASS. Desktop progress streaming and CUI-104 qualification remain outstanding.

## 2026-12-19 — ComfyUI formatter follow-up

Applied remaining source/test formatting changes based on the developer-provided Ruff formatter diff. Formatter commits: `4a9d890563a37fb8301304597ad87965462c6f7e`, `a8c0c51d7b10b1393ee8b38bc4b8d736037234f1`, `371b6cb803cb144dea5135158863609266562be5`, `82ba9551fddae2f257652442a6533058911fecc1`. The 8-pass pytest output was produced before these edits; no post-fix validation is claimed. Current main must be revalidated with pytest, Ruff check, Ruff format check and compileall. Desktop progress streaming and CUI-104 qualification remain outstanding.

## 2026-12-19 — ComfyUI async-acquisition developer validation feedback

Developer-reported focused tests: **8 passed**, with one non-failing AnyIO/pytest deprecation warning. Ruff reported three UP041 timeout aliases, one I001 import-order issue and one unused test import; Ruff format reported formatting differences in both touched Python files. Corrections were committed to main in `78424466625eefd2c206ea73540f1511c4eec8f3` and `3b6b651764816e058d51f04737c8046aea2edde3`. The developer's output predates these corrections; rerun all four checks at the new HEAD. No post-fix Ruff/format/test/compileall PASS is claimed. Desktop progress streaming and CUI-104 dependency qualification remain outstanding.

## 2026-12-19 — ComfyUI asynchronous dependency subprocess (LOCAL VALIDATION PENDING)

- Replaced the blocking synchronous `pip download` invocation inside the async direct-upstream acquisition flow with an asynchronous subprocess runner.
- The runner drains combined subprocess output without forwarding raw pip lines, emits bounded activity counts through the existing callback, enforces a timeout, and terminates/kills the child on timeout or task cancellation.
- Dependency subprocess nonzero exit/spawn failure and empty/oversized wheelhouse now have dedicated error codes.
- Added tests for successful output draining/activity callback and nonzero subprocess exit.
- Commits: implementation `aba1434ff9a8712a27861bc18bb8ab15707ab211`; tests `e893974425b379ca7d4f3e79523c1ec268632100`.
- No local pytest, Ruff, compileall, Desktop analyzer, or physical macOS acquisition result has been supplied. No PASS is claimed.
- Limitation: callback events are not yet exposed by an API progress endpoint or wired to Desktop UI polling; the Desktop still presents its existing indeterminate acquisition message. CUI-104 remains BLOCKED.

## 2026-12-19 — Execution Engine context/action contract regression (FOCUSED LOCAL VALIDATION PASS)

Developer-reported local pytest result after the FakeContext contract fixes on `main`:

- Command: `pytest -q tests/test_execution_engine_context.py tests/test_execution_engine_action_request_identity.py tests/test_execution_engine_action_results_contract.py tests/test_execution_engine_partial_execution.py tests/test_execution_engine_single_provider_action_contract.py tests/test_execution_engine_coding_routing.py tests/test_execution_engine_local_actions.py tests/test_provider_execution_integration.py`
- Result: **30 passed**, one existing AnyIO `PytestRemovedIn10Warning`, exit 0.
- The report did not include `git rev-parse HEAD`; the exact locally tested commit is therefore not independently established in this entry.

**Result:** this focused Execution Engine/context/action regression batch is **PASS** according to developer-provided local evidence. This does not validate the full Backend suite or resolve unrelated failures from the earlier full-suite report.

---


## 2026-12-18 — ComfyUI CUI-104 resumable wheel acquisition focused validation

Developer-provided local validation against exact code HEAD `be10118b90a47bb416a6d8d5532fc96e6c8e51a4` (after `git pull --ff-only origin main`; repository reported already up to date):

- `ruff check agent/inference/comfyui_wheelhouse_acquisition.py tests/test_comfyui_wheelhouse_acquisition.py`: **PASS**, exit 0.
- `ruff format --check agent/inference/comfyui_wheelhouse_acquisition.py tests/test_comfyui_wheelhouse_acquisition.py`: **PASS**, 2 files already formatted, exit 0.
- Focused pytest for wheelhouse acquisition, dependency resolver and metadata auditor: **31 passed, 5 subtests passed**, exit 0; one existing AnyIO `PytestRemovedIn10Warning` was emitted.
- Targeted `compileall` for acquisition, resolver, auditor and their tests: **PASS**, exit 0.
- Repository diff check `git diff --check 786574eae4946055ba9c7788efec2871f3f89f2e..HEAD`: **PASS**, exit 0.
- Final local HEAD printed by the developer: `be10118b90a47bb416a6d8d5532fc96e6c8e51a4`.

**Result:** focused code/static/regression validation for the resumable acquisition implementation is **PASS** at the exact SHA above. This does not claim that a real 80-wheel acquisition completed, that the resulting wheelhouse is complete, or that a canonical lock/SBOM/license review, network-disabled installation, ComfyUI startup/API, MPS qualification, PyTorch provenance or publisher authentication passed. CUI-104 remains **BLOCKED** and CUI-1 remains **PARTIAL**; `runtime_installable=false`.

---


## 2026-12-18 — ComfyUI CUI-104 dual-ABI metadata closure validation

Developer-provided validation against code SHA `115c2e291aa63d792201d139414d0a83c439608d`:
- Ruff check: **PASS**.
- Ruff format check: **PASS** (4 files already formatted).
- Focused pytest: **24 passed**, one AnyIO `PytestRemovedIn10Warning`.
- CPython 3.12.16 resolver: 80 packages; evidence file SHA-256 `5f250f2840e0e0dee15bcf6954083014124dac9d47962468362cc637c6f49f78`; internal evidence digest `716a5bd80579e9fe0e83475afcb7a7c9191fd7e2b78c726952f03c042f99babd`.
- CPython 3.13.18 resolver: 80 packages; evidence file SHA-256 `e21528295d9349cf6a60ce984a51da6a1d27e4ba9d589b0e84eb365a8b6eecc4`; internal evidence digest `95d5f0e3997d03a813a2defaeddd63dea474718872a8f11cad5f6e25e831a30a`.
- CPython 3.12 closure audit: complete, 94 edges; output SHA-256 `b2963336e0233fd7940c838c5ef6940ec0dd1002c5b9a4fc20fd04c2756900fa`.
- CPython 3.13 closure audit: complete, 91 edges; output SHA-256 `280cc9013db27a4dfd5d80153fc21d8d6fa940233110d972ddc6cc23551c89d6`.
- Edge comparison: 91 common; three 3.12-only edges (`aiohttp -> typing-extensions`, `aiosignal -> typing-extensions`, `httpx2 -> typing-extensions`); no 3.13-only edges. Marker expressions have not yet been supplied, so the precise cause is open.

This is a PASS for the metadata-closure sub-gate only. Wheel bytes/hashes, canonical lockfile, wheelhouse, license/SBOM, offline install, ComfyUI startup/API, MPS, PyTorch nightly provenance and publisher authentication remain unverified. CUI-104 remains BLOCKED and `runtime_installable=false`.

---

## 2026-12-18 — ComfyUI CUI-104 core/non-essential resolver scope correction (LOCAL VALIDATION PENDING)

- Developer diagnostics on both fresh ABI evidence files showed all 28 pinned Core Runtime roots present in `requested=true`, plus exactly six extra requested packages: `kornia`, `spandrel`, `pydantic`, `pydantic-settings`, `PyOpenGL`, and `comfy-angle`.
- The pinned upstream `requirements.txt` places these six after `#non essential dependencies:`. `load_roots` intentionally stops at that boundary, but Resolver had passed the entire requirements file to pip, causing the mismatch.
- Resolver now passes only the 28 extracted Core Runtime requirements as explicit pip arguments after verifying the digest of the full pinned requirements file. The resolver test asserts all six optional requirements are excluded. Auditor Ruff formatting was also corrected.
- No local validation of this correction has been supplied. Previous 3.12/3.13 evidence was resolved with 34 requested roots and must be regenerated.
- CUI-104 remains BLOCKED; no closure PASS is claimed.

---

## 2026-12-18 — ComfyUI CUI-104 pip requested-root semantics correction (LOCAL VALIDATION PENDING)

- Developer ran the metadata closure auditor against the prior CPython 3.12 and 3.13 evidence; both exited 2 with `COMFYUI_DIRECT_ROOT_SET_MISMATCH`. No audit output files were created.
- Root cause: auditor treated pip report `is_direct` as the direct-root marker. Official pip semantics define `is_direct` as a Direct URL requirement flag and `requested` as explicitly requested by the user/requirements file.
- Updated Resolver to validate and retain `requested`, preserve `is_direct`, and reject Direct URL requirements. Updated Auditor to compare the 28 pinned roots against packages with `requested=true` and reject `is_direct=true` artifacts. Updated both resolver/auditor fixtures and regression tests.
- No local validation has been supplied for these changes. The previous evidence files lack the new `requested` projection and must not be reused; rerun both target-host resolver profiles into new output directories before auditing.
- CUI-104 remains BLOCKED / IN PROGRESS. No closure PASS, wheel-byte verification, lock, wheelhouse, SBOM, offline installation or MPS qualification is claimed.

---
## 2026-12-18 — ComfyUI CUI-104 canonical roots and resolver environment audit

- Inspected pinned ComfyUI 0.46.4 `pyproject.toml`: it declares project metadata and `requires-python >=3.10`, but no PEP 621 `project.dependencies`; `requirements.txt` is therefore the operational direct-root source for this release.
- Confirmed the Pylint Python 3.12 setting is tooling configuration, not a Runtime ABI guarantee. The broad Requires-Python floor does not establish support for a specific macOS/Python wheel closure.
- Added resolver reproducibility requirements: pin/record pip and packaging versions, interpreter and platform tags, root-file digest, sanitized PIP environment, disabled user config/installed packages, explicit index allowlist, and independent stable/nightly profiles.
- No resolver or network resolution was executed; no dependency lock, wheelhouse, SBOM, offline installation or MPS qualification was produced. No local PASS is claimed.
- CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL. See audit section 16 and contract section 12.

---

## 2026-12-18 — ComfyUI CUI-104 target resolver and PyTorch macOS source audit

- Inspected the pinned ComfyUI 0.46.4 README: Apple Silicon guidance recommends PyTorch nightly but does not state a macOS index URL. CUDA/ROCm nightly examples are not applicable to macOS.
- Cross-checked the current Apple Developer Mac PyTorch guide, which documents a current stable installation path and prerequisites, and the PyTorch selector's Stable vs Preview distinction. Neither alone qualifies a stable or nightly build for the pinned ComfyUI source.
- Reviewed pip documentation: `install --dry-run --ignore-installed --report` records a resolution without installing; `--only-binary=:all:` is required as a fail-closed guard against sdist/build execution. Pip's installation report is not a lockfile or direct installation input, so a separate canonical lock and hash-verified artifact acquisition stage are required.
- Confirmed the Diffusers resolver/audit code is not directly reusable: it is pinned to CPython 3.14.6+, Diffusers roots and PyPI-hosted artifact URL assumptions.
- Documentation-only audit. No ComfyUI resolver was executed, no wheels were downloaded or installed, no lock/wheelhouse/SBOM was produced, and no startup/API/MPS qualification was run. No local PASS is claimed.
- CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL. See audit report section 15 and contract section 11.

---

## 2026-12-18 — ComfyUI CUI-104 pinned direct-requirements scope audit

- Re-read the immutable ComfyUI 0.46.4 `requirements.txt` at commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`.
- Classified the 28 direct requirements before the explicit `#non essential dependencies:` marker as Core Runtime resolver roots. Recorded the six entries after the marker as non-essential and excluded them from the default Base Runtime bundle pending capability-specific evidence.
- Kept ComfyUI Manager, models, user workflows, Custom Nodes and their dependencies outside the Base Runtime.
- Confirmed that `torch` and `torchvision` remain unpinned in the source; the pinned Apple Silicon README recommends PyTorch nightly. Stable/nightly selection therefore remains unresolved and must bind immutable build identity and exact wheel hashes.
- Documentation-only audit increment. No resolver was run; no wheels were downloaded or installed; no lock, wheelhouse or SBOM was generated; no offline install, startup probe or physical MPS test was run. No local PASS is claimed.
- CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL. See audit report section 14 and the ComfyUI installation contract CUI-104 scope decision.

## 2026-12-18 — ComfyUI CUI-104 pinned-source Python/PyTorch/MPS qualification audit

- Inspected immutable ComfyUI 0.46.4 `README.md`, `pyproject.toml` and `requirements.txt` at commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`. The pinned README supports CPython 3.13 as very well supported and 3.12 as fallback; `requires-python >=3.10` remains only a minimum declaration.
- Cross-checked current upstream docs: the System Requirements page recommends Python 3.12 and warns about some 3.13 Custom Nodes, while the current repository Manual Installation page says 3.13 is very well supported. The pinned README is the more version-relevant evidence for 0.46.4; user-owned Custom Node compatibility remains a separate admission/readiness concern.
- Found a material PyTorch qualification gap: the pinned README's Apple Silicon instructions recommend PyTorch nightly. PyPI `torch==2.15.0` macOS ARM64 wheel availability does not establish that stable 2.15.0 is the selected/recommended Apple Silicon build for this ComfyUI pin. Stable vs nightly must be compared using immutable build identity, provenance, ComfyUI startup and MPS smoke.
- PyTorch 2.15 documents macOS 15+ as the MPS minimum. A reported limitation on virtualized macOS runners means MPS acceptance must run on physical Apple Silicon; VM/CI evidence is insufficient.
- Updated CUI-1 audit section 13, normative contract gate, project context index and root project context. No runtime code/tests changed. No target-host resolver, wheel download, lockfile, wheelhouse, SBOM, offline install or physical-device MPS probe was performed. No PASS is claimed; CUI-104 remains BLOCKED / IN PROGRESS and CUI-1 remains PARTIAL.
- External evidence reviewed: pinned ComfyUI README; current ComfyUI System Requirements and Manual Installation; PyTorch 2.15 release notes; PyTorch issue #202529 on virtualized macOS MPS.

---
## 2026-12-18 — ComfyUI CUI-104 Diffusers tooling reuse audit and context synchronization

- Re-inspected the current `main` tree and the Diffusers target-host wheelhouse builder, Diffusers-specific wheelhouse contract, supply-chain audit tool, Runtime Manifest v2 dependency-closure helper, ComfyUI contract and CUI-104 audit report.
- Confirmed direct reuse of the Diffusers builder/contract/audit is invalid for ComfyUI: fixed Diffusers root packages and CPython 3.14.6+/cp314 target assumptions conflict with the ComfyUI CPython 3.13 first ABI candidate. The Runtime Manifest v2 dependency helper plans already-trusted manifest packages; it is not a PyPI resolver or wheelhouse builder.
- Synchronized the root project context index and `docs/00_PROJECT_CONTEXT.md` with the current CPython 3.13 / 3.12 candidate ordering and the CUI-104 blocked status.
- Validation performed: GitHub repository/tree and source/document inspection only. No local command, pytest, Ruff, compileall, ComfyUI target-host resolver, wheel download, lockfile, wheelhouse, SBOM, offline install or MPS/runtime probe was run. No PASS is claimed. CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL.

---

## 2026-12-18 — ComfyUI CUI-104 public wheel metadata audit (documentation checkpoint)

- Reviewed current upstream ComfyUI Python guidance and PyPI release metadata for selected required distributions. CPython 3.13 is now the first ABI candidate; CPython 3.12 remains a comparison/fallback candidate. This corrects the prior statement that current ComfyUI docs recommend 3.12.
- Preliminary macOS ARM64 wheel evidence: torch 2.15.0 (cp313/cp312), torchvision 0.29.2 (py3-none macOS ARM64), av 17.0.0 (cp311 abi3 macOS ARM64), tokenizers 0.23.3 (cp310 abi3 macOS ARM64), numpy 2.5.5 (cp313 macOS ARM64), comfy-kitchen 0.2.41 (universal wheel), comfy-aimdo 0.6.0 (universal wheel). These are selected artifacts only, not a resolved dependency closure.
- Reviewed provenance signals: PyPI attestation exists for comfy-aimdo and tokenizers; several other inspected artifacts show no provenance. SHA-256 remains integrity evidence, not publisher authentication. GPL-3.0 and native FFmpeg/license obligations remain open.
- No target-host resolver/build, lockfile, wheelhouse, SBOM, offline installation, MPS probe, runtime code change or test run was performed. No PASS is claimed. CUI-104 remains BLOCKED / IN PROGRESS.
- Updated the contract, audit report, project context index, root project context and changelog on main.

---

## 2026-12-18 — ComfyUI target decision documentation checkpoint

- Product target recorded on `main`: macOS 15+ / Apple Silicon (ARM64). CPython 3.12 is an ABI candidate only; it is not locked.
- Public metadata review found macOS ARM64 wheel tags for PyTorch 2.16.0 / CPython 3.12 and TorchVision 0.29.2, plus current ComfyUI guidance recommending Python 3.12. This is preliminary compatibility evidence, not a complete dependency closure or a local installation test.
- Updated the ComfyUI installation contract, audit report, project context index, root project context and changelog. Documentation-only; no runtime source or tests changed.
- No local tests, macOS build, MPS probe, offline installation, wheelhouse, lockfile or SBOM were produced. No PASS is claimed. CUI-104 remains BLOCKED pending the complete target-specific closure and on-target validation.

---

## 2026-12-18 — Batch H Wan terminal-state correction: developer-local macOS validation PASS

**Developer-reported checkout:** `e0eee20fe7c1fff629544ce1333173a366ca364a` (fast-forward from `037e5e54f`).

Command (from `backend/`, Python 3.14, macOS): `python -m pytest -q tests/*video* tests/*comfy*`. Result: **625 passed, 259 subtests passed** in 18.54s; one non-failing AnyIO `CallSpec2` deprecation warning. `ruff check` on the six scoped changed files: **All checks passed!**. Targeted `compileall` and repository-root `git diff --check` produced no diagnostics. Status: **PASS**.

Acceptance boundary: confirms the Wan progress-record terminal-state correction and the video/ComfyUI regression suites on the developer machine. Not supplied and therefore still open: real-model Runtime cancellation (external process/accelerator termination), real model-backed output and universal family qualification. Batch H remains PARTIAL.


## 2026-12-18 — Batch H Wan Product lifecycle terminal-state correction (CLOUD-SANDBOX FOCUSED PASS)

**Commit:** `5b2ae1f47267534e6a5f14064cb29a040d62b0e6` (cloud sandbox, Python 3.13.18, ruff 0.17.7; not the developer macOS checkout).

Defect: an unexpected exception during Wan transient asset publication left the progress record `running`, permanently consuming one of 64 bounded slots and the Request ID. The new regression failed before the fix (`'running' != 'failed'`) and passes after it.

Command: `python -m pytest -q tests/*video* tests/*comfy*` from `backend/`. Result: **624 passed, 1 skipped, 256 subtests passed**, one non-failing AnyIO warning. Scoped `ruff check` passed; compileall and `git diff --check` clean. `ruff format --check` was not applied to `wan_video_product.py` and `test_video_generation_api.py`: both were already unformatted at the parent commit and were not reformatted to keep the diff scoped. Developer-local macOS rerun is required for acceptance. Batch H remains PARTIAL.


## 2026-12-17 — Batch H strict Driver progress telemetry schema validation PASS

- Source implementation commit: `134c17c0e5d363fa266b9dcdb5f62eede67d3bc6`.
- Regression-test commit: `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`.
- Developer-reported macOS checkout: exact local HEAD `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`, confirmed both immediately after `git pull --ff-only origin main` and after validation.
- Commands were run from `backend/` unless noted:
  - `ruff format --check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **2 files already formatted**.
  - `ruff check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **All checks passed**.
  - `python -m pytest -q tests/test_video_runtime_observability.py tests/test_video_generation_execution_contract.py`: **65 passed, 23 subtests passed** in 1.29s.
  - `python -m compileall -q agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: completed without diagnostics.
  - From repository root, `git diff --check`: completed without diagnostics.
- The sole warning was a non-failing AnyIO `PytestRemovedIn10Warning`: its pytest plugin imports deprecated `_pytest.python.CallSpec2`, renamed to `CallSpec`.
- `git status --short` showed numerous untracked runtime-generated artifacts under `backend/artifacts/`, `backend/data/`, plus generated Gemma inventory/sample files and root `data/`. These were not staged, modified or deleted.
- Acceptance: strict `driver_progress` schema and accepted/rejected regression cases are **developer-locally validated PASS**. This confirms bounded telemetry admission only. It does not establish real model-backed inference, production Runtime/hardware qualification, external process/accelerator termination or universal model-family compatibility. Batch H / ADR-144 remains **PARTIAL**.

---

## 2026-12-17 — Batch H Driver readiness telemetry validation checkpoint

- Source implementation commit: `aa01029ac20370bfe13c8c412b392ab922741419`; regression-test refinement commit: `de140cc4f13f634d80a4bc1e73b58e453e0facd1`; formatter-only test commit: `dd6d418370be25771295bab8ed0f6d6418259cd4` (now pushed to `origin/main`).
- The readiness resolver now emits the bounded `driver_readiness_resolved` event for a valid registered Driver/model binding. The strict projection requires Driver identity, measured duration and exactly `readiness_status=ready|blocked`; ready/blocked outcome and stable reason-code consistency are enforced. No inference dispatch is performed during readiness inspection, and private exception details are not emitted.
- Developer-reported macOS validation was run after formatting the regression test file, while local HEAD was `de140cc4f13f634d80a4bc1e73b58e453e0facd1`:
  - Ruff format: **4 files already formatted**.
  - Ruff lint: **All checks passed**.
  - Focused pytest (`tests/test_video_generation_execution_contract.py` and `tests/test_video_runtime_observability.py`): **65 passed, 17 subtests passed** in 1.24s.
  - Targeted compileall completed without diagnostics.
  - `git diff --check HEAD~2..HEAD` completed without diagnostics.
  - One non-failing AnyIO `PytestRemovedIn10Warning` remains for the deprecated `_pytest.python.CallSpec2` alias.
- The formatter-only changes were then committed as `dd6d418370be25771295bab8ed0f6d6418259cd4` and pushed. The complete validation sequence was **not rerun at that final formatting-only commit SHA**; do not attribute the test run to `dd6d418`.
- Acceptance: Driver readiness telemetry and its focused regression slice are developer-locally validated at `de140cc`; the subsequent formatting-only commit is present on remote `main`. This does not establish real model inference, production Runtime/hardware qualification, external process/accelerator termination, or universal model-family compatibility. Batch H / ADR-144 remains **PARTIAL**.

---

## 2026-12-17 — Batch H Observer failure-isolation regression validation PASS

- Source/test commit: `3ec3fe4d54a19e69bdd026b6bee946ef8e983a5d`; developer-reported local HEAD exactly matches this SHA (`git rev-parse HEAD`).
- Developer-local macOS validation, commands run from `backend/`:
  - `ruff format --check tests/test_video_generation_execution_contract.py`: **1 file already formatted**.
  - `ruff check tests/test_video_generation_execution_contract.py`: **All checks passed!**
  - Focused pytest modules `tests/test_video_generation_execution_contract.py` and `tests/test_video_runtime_observability.py`: **62 passed, 17 subtests passed** in 1.24s.
  - Targeted `python -m compileall -q agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py`: completed without diagnostics.
  - Repository-root `git diff --check`: completed without diagnostics.
- New integration regressions prove a raising telemetry Observer does not change successful Driver output/dispatch count and does not mask the typed execution failure from a failing Driver.
- One non-failing AnyIO `PytestRemovedIn10Warning` remains: the installed pytest plugin imports deprecated `_pytest.python.CallSpec2`, renamed to `CallSpec`.
- Acceptance: this focused Observer failure-isolation regression is **developer-locally validated PASS**. It confirms exception isolation only; the synchronous Observer contract can still block the caller if an implementation is slow. It does not establish asynchronous delivery, latency bounds, external inference-process/accelerator termination, real model inference or universal model-family qualification. Batch H / ADR-144 remains **PARTIAL**.

---

## 2026-12-17 — Batch H Driver cancellation/timeout terminal telemetry regression validation PASS

- Source/test commit: `fa3fc7db0f6e7fabfd4e3c3fbaf8c7c8be1c504d`. Current GitHub `main` was verified at this commit after the change. The developer terminal output did not include `git rev-parse HEAD`; the exact local checkout SHA is therefore not independently asserted.
- Developer-reported macOS validation, commands run from `backend/`:
  - `ruff format --check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py`: **2 files already formatted**.
  - `ruff check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py`: **All checks passed!**
  - `python -m pytest -q tests/test_video_generation_execution_contract.py tests/test_video_runtime_observability.py`: **60 passed, 17 subtests passed** in 1.25s.
  - `python -m compileall -q agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py`: completed without diagnostics.
- The focused regression now asserts timeout terminal telemetry (`driver_dispatched` then `driver_failed`, with `DEADLINE_EXCEEDED`) and external cancellation terminal telemetry (`driver_dispatched` then `driver_cancelled`, exact Driver identity, cancelled outcome, no reason code, and one dispatch only).
- One non-failing AnyIO `PytestRemovedIn10Warning` remains because the installed pytest plugin imports deprecated `_pytest.python.CallSpec2`, renamed to `CallSpec`.
- Repository-root `git diff --check` was not included in the developer-supplied command output and is not claimed. Exact local checkout SHA was not printed.
- Acceptance: focused Ruff, pytest and compileall validation for this regression is **developer-locally validated PASS**. This verifies Python task cancellation/timeout classification and bounded terminal telemetry only; it does not prove remote Runtime, external process or accelerator-kernel termination, real inference, output quality or universal model-family qualification. Batch H / ADR-144 remains **PARTIAL**.

---

## 2026-12-17 — Batch H Driver output-inspection identity propagation validation PASS

- Developer-reported macOS validation after fast-forwarding main to source commit 27f2a02cc1882602041da5be186e7404919537ee. The terminal output did not include git rev-parse HEAD; the result is associated with the pulled source commit, but the exact local checkout SHA is not independently asserted.
- Commands run from backend/:
  - ruff format --check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py: **2 files already formatted**.
  - ruff check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py: **All checks passed!**
  - python -m pytest -q tests/test_video_generation_execution_contract.py tests/test_video_runtime_observability.py: **59 passed, 17 subtests passed** in 1.20s.
  - python -m compileall -q agent/inference/video_generation_execution_contract.py: completed without diagnostics.
  - Repository-root git diff --check: completed without diagnostics.
- The first validation attempt exposed a duplicate driver_id keyword because the event context already carried that field. The redundant explicit keyword was removed in commit 27f2a02cc1882602041da5be186e7404919537ee; the complete focused validation sequence was rerun successfully after fast-forwarding.
- One non-failing AnyIO PytestRemovedIn10Warning remains: the pytest plugin imports deprecated _pytest.python.CallSpec2, renamed to CallSpec.
- Acceptance: Driver identity propagation into driver_output_inspected and its Product-generation integration regression are **developer-locally validated PASS**. This confirms bounded telemetry correlation only; it does not prove perceptual quality, MP4 pixel decoding, real model inference, external process/accelerator termination or universal model-family qualification. Batch H / ADR-144 remains **PARTIAL**.

---

## 2026-12-17 — Batch H cancellation-safe API task reaping validation PASS

- Developer-local macOS validation at `e80854388283cab69082c345bb49971e17a0ca6f` (fast-forward from `3a1fdf283`), covering `69e192bfd3316f84563e536f013f9b77572a5622` and the test-placement correction `e808543`.
- `python -m pytest -q tests/test_video_generation_api.py tests/test_video_generation_product_service.py tests/test_video_runtime_observability.py`: **117 passed, 70 subtests passed**, one non-failing AnyIO `CallSpec2` deprecation warning.
- `ruff check` on the API and Product-service modules and their two test files: **All checks passed**.
- `ruff format --check` on the Product-service module and its test file only: **2 files already formatted**. `api/video_generation.py` and `tests/test_video_generation_api.py` have pre-existing formatting drift and are not claimed as format-clean.
- Targeted `compileall` and repository-root `git diff --check` completed without diagnostics.
- Local formatting-only edits (AST-identical) were stashed before the fast-forward.
- Acceptance: this slice only. Python task cancellation/reaping does not prove remote Runtime, external process or accelerator termination. Batch H / ADR-144 remains **PARTIAL**.


## 2026-12-17 — Batch H strict Driver model/Runtime resolution event-schema validation PASS

- Developer-reported macOS validation; exact local checkout SHA was not included in the supplied terminal output, so this result is not attributed to an unverified SHA.
- Commands run from `backend/`:
  - `ruff format --check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **2 files already formatted**.
  - `ruff check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **All checks passed!**
  - `python -m pytest -q tests/test_video_runtime_observability.py`: **23 passed, 17 subtests passed** in 0.09s.
  - `python -m compileall -q agent/inference/video_runtime_observability.py`: completed without diagnostics.
  - Repository-root `git diff --check`: completed without diagnostics.
- The initial format check found only a formatting difference in `tests/test_video_runtime_observability.py`; `ruff format tests/test_video_runtime_observability.py` reformatted that file. The formatter-only test correction was committed as `4594c7a0fb4e93000844cfaf6aa9baa8756c8d84`. The complete format, lint, pytest, compileall and diff-check sequence was then rerun successfully.
- One non-failing AnyIO `PytestRemovedIn10Warning` remains: the pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias, renamed to `CallSpec`.
- Acceptance: the strict `driver_model_resolved` and `driver_runtime_resolved` event-schema increment and its focused regression suite are **developer-locally validated PASS**. This confirms schema projection admission only; it does not prove Runtime readiness, real model inference, external process/accelerator cancellation or universal model-family qualification. Batch H / ADR-144 remains **PARTIAL**.

---

## 2026-12-17 — Batch H Product request-task repeated-cancellation cleanup validation

- Developer-local checkout: `d321d2baa6826b3e55715684a52a5bdce22bc824`.
- Focused suite `python -m pytest -q tests/test_video_generation_product_service.py`: **32 passed, 19 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.
- Scoped `ruff check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **All checks passed**.
- Scoped `ruff format --check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **2 files already formatted**.
- `python -m compileall -q agent/inference/video_generation_product_service.py`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.
- The shell was already in `backend/`; the attempted nested `cd backend` therefore returned “No such file or directory”. The pytest and scoped Python/Ruff commands nevertheless ran from the correct `backend/` directory, and the final `cd ..` returned to repository root for `git diff --check`.
- Acceptance: request-task cleanup regression, including repeated cancellation of the waiter while the child task is handling cancellation, is **locally validated PASS**. Cancellation still only guarantees cancellation/reaping of the awaited Python task; it does not prove remote Runtime, external process, or accelerator-kernel termination. Batch H / ADR-144 remains **PARTIAL**.


## 2026-12-17 — Batch H strict output-inspection schema validation

- Local checkout fast-forwarded to `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **All checks passed** at `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff format --check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **2 files already formatted** at the same HEAD.
- Focused pytest was run immediately before the formatter-only test-layout commits: **23 passed, 5 subtests passed**, with one non-failing AnyIO deprecation warning, at parent `a81edc7400598f62196bfd537455aec2642f9f60`. The subsequent commits `891adb1da83dd385b980d343d8c271a2cfba61c8` and `2d7072317f66eef95cf1eb7fe3941dd8a158192c` only adjusted test formatting; pytest was not rerun at the final HEAD.
- Earlier at `a81edc7400598f62196bfd537455aec2642f9f60`, targeted compileall and repository-root `git diff --check` completed without diagnostics; the later commits only changed test formatting.
- Acceptance: strict `driver_output_inspected` projection and its focused regression tests are accepted for this validation slice. Batch H / ADR-144 remains **PARTIAL**; this does not establish real model inference, output quality, or universal model-family qualification.


## 2026-12-17 — Batch H Driver output-inspection schema (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Source commits: 2efb12b9d3c68d53b0d74aa19b23d28578850fce (strict schema), d5d78c50cc4611f0d03512b643f00b29e11eb321 (regression test correction).

Changed files: backend/agent/inference/video_runtime_observability.py; backend/tests/test_video_runtime_observability.py.

Contract: Require Driver identity, driver/succeeded classification, no reason or unmeasured duration, and exact attributes per decoded-frame versus metadata-only profile. Regressions reject missing identity, contradictory envelope fields, extra attributes, bool frame counts and decoded-frame claims in metadata-only events.

Developer-local validation: PENDING. Do not record PASS until the exact local HEAD and pytest/Ruff/format/compileall/diff-check output are supplied.

Evidence boundary: Schema admission only; no perceptual quality, approved MP4 decoder, real inference or universal family qualification is established. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H ComfyUI local process-host format revalidation PASS

**Developer-reported checkout:** `8c2fab762bee915285440b2d993acdfc709783eb` (after fast-forward pull from `3dc273d51a3d898b8eea6cfa15040953a596df7b`).

**Commands (run from `backend/`):**

```bash
ruff format --check \
  agent/inference/comfyui_local_process_host.py \
  tests/test_comfyui_local_process_host.py

ruff check \
  agent/inference/comfyui_local_process_host.py \
  tests/test_comfyui_local_process_host.py

git diff --check
git rev-parse HEAD
```

**Observed developer-local results:**
- The first format check at `3dc273d51a3d898b8eea6cfa15040953a596df7b` found one missing blank line after the module docstring in `comfyui_local_process_host.py`; the test file was already formatted.
- A subsequent fast-forward pull received format-only commit `8c2fab762bee915285440b2d993acdfc709783eb`, adding that blank line.
- Final `ruff format --check`: **2 files already formatted**.
- Scoped `ruff check`: **All checks passed**.
- `git diff --check`: no diagnostics.
- Final reported local HEAD: `8c2fab762bee915285440b2d993acdfc709783eb`.

**Acceptance boundary:** This is a local formatting/lint/diff-check PASS for the two named ComfyUI process-host files only. Pytest, compileall and broader Batch H validation were not part of this reported run and are not newly claimed. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H execution lifecycle event-schema validation PASS

**Validation commands (run from `backend/`):**

```bash
python -m pytest -q \
  tests/test_video_runtime_observability.py \
  tests/test_video_generation_execution_contract.py \
  tests/test_video_generation_product_service.py \
  tests/test_video_generation_execution_composition.py \
  tests/test_main_lifespan.py

ruff check \
  agent/inference/video_runtime_observability.py \
  tests/test_video_runtime_observability.py

ruff format --check \
  agent/inference/video_runtime_observability.py \
  tests/test_video_runtime_observability.py

python -m compileall -q agent/inference/video_runtime_observability.py
git diff --check
git rev-parse HEAD
```

Developer-local macOS validation was completed after fast-forwarding `main` to `a76fb457b6cbd56be0b463468c7bd14c95a91363`.

- Focused Backend pytest modules: **105 passed, 19 subtests passed** in 3.10s.
- One non-failing dependency warning: AnyIO's pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias (renamed to `CallSpec`); no test failed.
- Scoped `ruff check` on `agent/inference/video_runtime_observability.py` and `tests/test_video_runtime_observability.py`: **All checks passed**.
- Scoped `ruff format --check` on those two files: **2 files already formatted**.
- `python -m compileall -q agent/inference/video_runtime_observability.py` completed without diagnostics.
- `git diff --check` completed without diagnostics.
- Final developer-reported local HEAD: `a76fb457b6cbd56be0b463468c7bd14c95a91363`.

The validated increment hardens the four execution lifecycle event projections (`driver_dispatched`, `driver_completed`, `driver_failed`, `driver_cancelled`) and their accepted/rejected regression cases. A test expectation was corrected so non-finite `fps` is classified by the shared attributes validator as `video_observability_attributes_invalid`; production behavior was not changed by that assertion correction. This is a focused schema/observability PASS only. Batch H / ADR-144 remains PARTIAL; real model-backed inference, universal model-family qualification and the other outstanding reliability gates are not accepted by this validation.

## 2026-12-17 — Batch H strict Runtime observability and asset lifecycle schema validation PASS

Developer-local macOS validation was completed after fast-forwarding `main` to `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`.

- Focused Backend pytest modules: **101 passed, 1 non-failing warning, 19 subtests passed** in 3.23s.
- `ruff check` on `agent/inference/video_runtime_observability.py` and its focused test: **All checks passed**.
- `ruff format --check` on those two files: **2 files already formatted**.
- Targeted `python -m compileall -q agent/inference/video_runtime_observability.py` completed without diagnostics.
- `git diff --check` completed without diagnostics.
- Final local HEAD: `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`.

The sole warning is AnyIO's pytest deprecation notice that `_pytest.python.CallSpec2` was renamed to `CallSpec`; it did not fail the run. This run includes the regression for the asset-publication-failure-specific schema error classification. It validates the focused observability/schema slice only; Batch H / ADR-144 remains PARTIAL. It does not establish external inference-process termination, real model-backed inference, production Runtime/hardware qualification or universal model-family compatibility.

---

## 2026-12-17 — Batch H strict Runtime observability event-schema validation PASS

**Developer-reported final checkout:** `0c3fc97a696e9047b6f3fa97a787393b3cc36a3b`.

- Fast-forward pull from `0c165db6fd8fa2751b2296b7c76e5641666b8724` succeeded.
- Focused Backend pytest at `0c165db6fd8fa2751b2296b7c76e5641666b8724`: **100 passed, 19 subtests passed** in 3.22s. One non-failing AnyIO `PytestRemovedIn10Warning` reports the `CallSpec2` alias rename.
- Scoped `ruff check`: **All checks passed!**
- Initial scoped `ruff format --check` found one formatting-only difference in `video_runtime_observability.py`. The source was corrected in commit `0c3fc97a696e9047b6f3fa97a787393b3cc36a3b`.
- Post-correction scoped `ruff format --check`: **2 files already formatted**.
- Targeted `compileall` completed without diagnostics before the formatting-only correction; final `git diff --check` completed without diagnostics after the correction.
- No test logic or runtime behavior changed in the formatting-only correction; pytest was not rerun after that formatting-only commit.

**Acceptance boundary:** This validates strict event-schema handling for successful/failed `driver_output_finalized` and `video_asset_publication_failed` events. It does not close Batch H or establish external inference-process cancellation, real model-backed output, production Runtime/hardware qualification or universal family compatibility.

---

## 2026-12-17 — Batch H local regression evidence and Ruff formatting correction

- Developer-local focused validation was run at source HEAD `c7a0505bcd2b3a31930b08d707227d83ef69299e`.
- Scoped `ruff check`: PASS (`All checks passed!`).
- Focused pytest suite: PASS — `177 passed, 1 warning, 53 subtests passed in 6.82s`. The warning is the existing AnyIO/pytest `CallSpec2` deprecation warning.
- Targeted `compileall` and `git diff --check` completed without reported errors.
- `ruff format --check`: initially FAIL only for `video_generation_product_service.py` and `test_video_generation_product_service.py`. Formatting-only corrections were committed to `main`; a local format recheck is pending. No format PASS is claimed yet.

## 2026-12-17 — Batch H Driver inspection and transient asset lifecycle telemetry (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Source adds `driver_output_inspected` only from accepted Driver output inspection evidence. Decoded AVI/MJPEG requires a positive decoded frame count; MP4 remains container/timing-only and reports no decoded-frame count.
- The application-scoped Product service now emits `video_asset_published`, `video_asset_publication_rolled_back` and `video_asset_publication_failed` with actual Request/Runtime/model/Driver correlation, measured lifecycle duration, bounded output byte count and stable reason codes. Asset identifiers, conversation IDs, paths and media bytes are excluded.
- Same bounded recorder is injected into the execution registry and Product service. Regression coverage includes decoded-frame and metadata-only inspection schemas, successful asset publication, registration failure, successful rollback and rollback failure.
- Current source, regression and documentation state was committed directly to `main` through `c50eebc3c792cbd9fa3a5b4adb0e8e1734e16905`.
- Developer-local focused pytest, scoped Ruff, Ruff format check, targeted compileall and repository-root `git diff --check` are pending. No PASS is claimed; Batch H remains PARTIAL.

## 2026-12-17 — Batch H output inspection and transient asset lifecycle telemetry (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `driver_output_inspected` at the validated registry finalization boundary. Decoded-frame inspection requires a positive decoded frame count; MP4 metadata-only inspection remains explicitly unavailable for pixel decode.
- Added Product asset publication, rollback and failure events, correlated to the real Request, Runtime, model and Driver. Events contain measured duration, bounded output byte count and stable reason codes only; no asset identifiers or conversation metadata.
- Added regressions for accepted inspection events, invalid inspection claims, successful asset publication, registration failure, successful rollback and rollback failure. Application composition now injects the same bounded recorder into the Product service and execution registry.
- Source/test commits currently on main through `5b4023c14f66cf1b8cf5262def1b1889483e709f`; documentation sync follows this entry.
- Developer-local pytest, scoped Ruff, Ruff format check, targeted compileall and repository-root `git diff --check` have not yet been run. No PASS is claimed; Batch H remains PARTIAL.

## 2026-12-17 — Batch H model and Runtime resolution telemetry local validation (PARTIAL PASS; FORMAT FAIL)

Developer-reported focused pytest: **63 passed, 1 warning in 3.23s**. `ruff check` passed and targeted `compileall` and `git diff --check` returned no errors. `ruff format --check` reports only `tests/test_video_runtime_observability.py` would be reformatted; the other three scoped files are already formatted. Formatting remediation is pending. Local HEAD: `af5cacb0e76b8a374e7ccc66a73e7f0c8bd6b92f`. Batch H remains PARTIAL.

## 2026-12-17 — Batch H scoped Ruff format check (FAIL / remediation pending)

Developer-reported `ruff format --check` for the eight scoped files reports **7 files would be reformatted, 1 file already formatted**. The attached formatter diff is incomplete at its beginning (the first file header and preceding hunk context are absent), so it is not sufficient to safely reconstruct every required edit or identify all seven affected paths. No formatter PASS is claimed. The supplied output does not include results for `ruff check`, `compileall`, or `git diff --check`; those remain unverified. Focused pytest remains **61 passed** as recorded above. Batch H remains PARTIAL.

## 2026-12-17 — Batch H progress regression focused pytest (PASS)

Developer-reported macOS focused pytest from `backend/`, against the corrected progress regression test: **61 passed** in 3.14s. One non-failing AnyIO `PytestRemovedIn10Warning` remains for the deprecated `CallSpec2` alias. This confirms the focused observability, execution-contract, composition and application-lifespan regression suite. The local checkout SHA was not included, so the result is not attributed to an exact local commit. Scoped Ruff lint, Ruff format check, compileall and repository-root diff-check for the corrected increment remain to be confirmed. Batch H remains PARTIAL.

## 2026-12-17 — Batch H progress regression rerun: test-fixture import correction (LOCAL RERUN PENDING)

Developer-local focused pytest reported **60 passed, 1 failed**. The sole failure was a `NameError: replace is not defined` in the newly added `test_registry_records_only_bounded_measured_driver_progress` test; the test used `dataclasses.replace` without importing it. No production-code failure was indicated by this traceback. Added the missing `from dataclasses import replace` import in commit `e5bd6d9a24eaa64bb948a6c57b24e4728eef4bf8`. The focused pytest suite and scoped Ruff/format/compile/diff checks must be rerun against the corrected HEAD before acceptance. Batch H remains PARTIAL; no new PASS is claimed.

## 2026-12-17 — Batch H Driver progress observability (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Source changes add a registry-level wrapper around the existing Driver progress callback. The original callback receives the original values unchanged. Telemetry records only exact integer percentages in 0..100 and maps stage labels through a fixed allowlist (unknown labels become `other`). Invalid percentages are omitted from telemetry, not rewritten or suppressed from the original callback. Added focused regressions for callback preservation, measured/bounded progress recording and invalid percentage rejection. Implementation/test commits include `9e6608c`, `3b8752e`, `fedc14a`, `42a14e6`, `84b1239`, `96a075c`, `2a7209a`, `960c2be` and `c9d1b48`.

Local validation has not yet been supplied for these commits. Required from `backend/`: focused pytest for `test_video_runtime_observability.py` and `test_video_generation_execution_contract.py`; scoped Ruff check and format check for changed Python files; targeted compileall; repository-root `git diff --check`. The previous formatting report still showed six files requiring Ruff formatting; this increment has not resolved or revalidated that separate finding. No PASS is claimed. Batch H remains PARTIAL.

## 2026-12-17 — Batch H focused developer-local validation (PYTEST + RUFF CHECK PASS; FORMAT CHECK OPEN)

Developer-reported macOS validation from `backend/`:

- Focused pytest across `test_video_runtime_observability.py`, `test_video_generation_execution_composition.py`, `test_main_lifespan.py` and `test_video_generation_execution_contract.py`: **59 passed** in 3.15s.
- Scoped `ruff check` across `main.py`, the three video execution/observability modules and the three corresponding test modules: **All checks passed!**
- The run emitted one non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias.
- In the immediately preceding supplied validation output, targeted `compileall` and repository-root `git diff --check e31416fa8de7b54e72a11fdbf2c528cf2d8e7e0..HEAD` completed without diagnostics.
- The earlier `ruff format --check` output reported **6 files would be reformatted**; no subsequent format-check PASS or formatter correction has been evidenced.
- The local `git rev-parse HEAD` was not included, so this result is recorded as developer-reported local evidence without attributing it to an exact source SHA.

This accepts the focused pytest and Ruff lint slice only. Formatting acceptance remains open, and the broader ADR-144 / Batch H reliability acceptance is not established. Batch H remains **PARTIAL**.

## 2026-12-17 — Batch H ComfyUI Product binding test isolation correction

- Follow-up local pytest at `2773d3ef30d0c26f9885ece8087d05af7fd7330b`: **58 passed, 1 failed**. The first fixture correction exposed that this composition test deliberately mocks registry Driver registration, so the real Product service correctly rejected the unregistered callback owner. The fixture also needs bound methods (not lambdas/AsyncMock) to reflect the Product Driver contract.
- Updated the test to use methods bound to one fixture Driver and explicitly mock the registry membership check/product-executor sink alongside the already mocked composition registration. Product service's strict exact-instance validation remains covered by its dedicated tests; production code is unchanged.
- Local rerun of pytest, Ruff, format check, compileall and diff-check is pending. No PASS is claimed; Batch H remains PARTIAL.

## 2026-12-17 — Batch H ComfyUI composition test-double contract correction

- Developer-local focused pytest at source HEAD `075ff70d82fd08e861f9898a0183de8962929cf9`: **58 passed, 1 failed**. The sole failure exposed a stale ComfyUI composition test double that omitted the two Product Driver methods now required by the application composition boundary (`build_product_payload` and `execute_product`).
- Corrected the test double to expose both callable capabilities; production Product API binding remains intact. This is a test-fixture alignment, not a production behavior change.
- Re-run of focused pytest, Ruff, format check, compileall and repository-root diff-check is pending. No PASS is claimed; Batch H remains PARTIAL.

## 2026-12-17 — Batch H Reliability recorder composition (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implementation adds production application-scoped BoundedVideoRuntimeEventRecorder wiring, app/registry identity regressions, and a regression proving invalid event payloads are dropped without escaping into inference. Event construction and sink delivery are both inside the best-effort failure boundary. The recorder remains bounded, in-memory and non-persistent; no public event endpoint is introduced.

Source commits: 81f111476a361d286eac8021d56a10a2cf7105c7, 5d74f411642ed61ca65f0bba6a417b298c186b66, bed5b8ad8edf53c4a30f89e94b70fd23e9ed6dba. Regression commits: 5564e5359a9024bb3a972187a3cabcabc7b640dc, f1984970b551a29b6657cf3a487cc1bee00f511b, d296a09949ebd44e8ecb48efb28d775ba38fd2b0, cf826937def771c5dfabbfbe941810929cdca574. Current main HEAD at this checkpoint: 251cae95e1e7fbd58716c11266b36b1bfb675fff.

Required developer-local validation:
- Focused pytest: pending.
- Scoped Ruff: pending.
- Targeted compileall: pending.
- Repository-root git diff --check: pending.

No local test result is asserted here. Batch H remains PARTIAL until the developer returns the exact local command output and any failures are corrected.
## 2026-12-17 — Batch G coding closure: macOS Desktop validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `69cf3cf`: `flutter analyze` reported no errors (179 issues in total, the same count as before, including one `unused_local_variable` warning); the full `flutter test` run passed (**942 tests, All tests passed**). This supersedes the earlier "Desktop validation pending" status. Batch G source work is complete and its automated validation passed. Desktop Chat acceptance, real Runtime/accelerator cancellation and model-backed qualification remain open, so Batch G acceptance stays **PARTIAL**.

---

## 2026-12-17 — Batch G coding closure: Provider verification binding and Driver-owned rules (BACKEND VALIDATED; DESKTOP VALIDATION PENDING)

Provider records now bind the exact model and Runtime fingerprints of a completed generation (registry schema v3, written only once a record has them; v1/v2 records still load). Provider listing and readiness expose `generation_verified`. The CogVideoX frame rule is owned by its request model, ComfyUI readiness validation moved out of the common API, Driver candidacy no longer lists families, preflight descriptors declare output formats, and Desktop restores the video Provider per conversation (in memory only).

Retained by design: the Wan preflight panel is selected by its `profile_schema` value, not by family name; the legacy family endpoints remain for compatibility.

Claude ran the video/ComfyUI Backend slice on Linux (Python 3.13): **593 passed, 1 skipped, 233 subtests passed**; scoped Ruff, compileall and `git diff --check` passed. No Dart toolchain was available, so `flutter analyze` and `flutter test` are pending. Batch G source work is complete; Batch G acceptance stays **PARTIAL** until Desktop validation, Desktop Chat acceptance, real Runtime cancellation and model-backed qualification are evidenced.

---

## 2026-12-17 — Batch G Provider registration: macOS Desktop validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `301102c`: `flutter analyze` reported no errors, with the same total of 179 issues as the previous run (including the `unused_local_variable` warning in `lib/screens/native_inference_screen.dart:5211`); the Provider panel, Chat model router, native inference service, Driver policy and preflight dialog test files passed (**184 tests, All tests passed**). This supersedes the earlier "Desktop validation pending" status. It is not an end-to-end Chat generation run. Desktop Chat acceptance, cancellation in the real Runtime/accelerator and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Provider registration follows Backend Driver selection (BACKEND VALIDATED; DESKTOP VALIDATION PENDING)

Desktop Provider registration no longer treats GGUF video as Wan-only: every downloaded video model can be registered and the Backend selects the Driver or records a blocked Provider. Registration no longer requires a component download first; the Backend returns `setup_action: "video_components"` and Desktop then offers the download. A model that ComfyUI does not admit falls back to generic registration. Stale Wan-only Chat and Provider texts were removed.

Claude ran the video/ComfyUI Backend slice on Linux (Python 3.13): **592 passed, 1 skipped, 233 subtests passed**; scoped Ruff, targeted compileall and `git diff --check` passed. No Dart toolchain was available, so `flutter analyze` and `flutter test` are pending. Desktop Chat acceptance, cancellation in the real Runtime/accelerator and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair: macOS validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `b453740` (source repair `cbbacf7`): `flutter analyze` reported **no errors**, 179 issues in total including one `unused_local_variable` warning (`lib/screens/native_inference_screen.dart:5211`), so the analyzer is not clean. The Provider panel, Driver policy, native inference service, preflight dialog and Conversation Timeline test files passed (**211 tests, All tests passed**). This supersedes the earlier "local validation pending" status. It is not an end-to-end Chat generation run; Desktop Chat acceptance and real model-backed qualification remain open. Batch G remains **PARTIAL**.

- Commands from `desktop/`: `flutter analyze`; `flutter test test/screens/provider_panel_dynamic_test.dart test/video_generation_driver_policy_test.dart test/native_inference_service_test.dart test/widgets/video_generation_preflight_dialog_test.dart test/widgets/conversation_timeline_test.dart`

---

## 2026-12-17 — Batch G Desktop Provider panel source repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`desktop/lib/screens/provider_panel.dart` had not parsed since `a8271d0e0` (2026-12-13): a patch step expanded `$'` inside a regular expression and pasted a second copy of the file tail there. Developer-reported `flutter analyze` showed the resulting errors. Commit `cbbacf736783a620c6d22c79a37268afdfef129c` removes the duplicate and restores the two hunks (ComfyUI video Provider registration, Active Provider `driver_id`) that had landed only inside it. No Dart toolchain was available to Claude, so `flutter analyze` and `flutter test` are pending. Earlier Desktop PASS entries covered other files and did not show that the application compiled. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G process-group termination: macOS focused validation PASS

Developer-reported macOS validation (Python 3.14.6, pytest 9.2.0) after fast-forwarding `main` to `f17bd63`: the process-group, Diffusers adapter, stable-diffusion.cpp adapter and transcoder test modules passed **29/29**, with one non-failing AnyIO `CallSpec2` deprecation warning. Source commit `fb9dfb7`. This supersedes the earlier "macOS pending" status.

- Command from `backend/`: `python -m pytest tests/test_video_process_group.py tests/test_diffusers_video_runtime_adapter.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_video_transcoder.py`
- Ruff, compileall and `git diff --check` were not part of this macOS run; their Linux results are recorded below.

Accelerator-kernel release, descendants that create their own session, Desktop Chat acceptance and real model-backed qualification remain unproven. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G managed Wan/CogVideoX process-group termination: CLOUD LINUX VALIDATION (macOS PENDING)

Source commit `fb9dfb7a0ccdfa3b8d8629857db9cc7772560932`. Run by Claude in a Linux container with Python 3.13; this is **not** developer-local macOS acceptance evidence.

- Reproduction against the previous transcoder terminator: leader exited `-15`, its SIGTERM-ignoring child was still running.
- `pytest tests/test_video_process_group.py tests/test_diffusers_video_runtime_adapter.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_video_transcoder.py` — **28 passed, 1 skipped, 24 subtests passed**.
- Full `pytest tests`, before and after the change: **46 failed, 5733 passed** and **46 failed, 5736 passed** (33 skipped each). The failing test IDs are identical, so the change adds no failure; the full suite is **not green** on this Linux host.
- Scoped Ruff passed; targeted compileall and `git diff --check` emitted no diagnostics.

Status: focused PASS on Linux; full suite not PASS; macOS validation pending. A descendant that creates its own session escapes the group. Release of accelerator kernels, ComfyUI-side execution, Desktop Chat acceptance and real model-backed qualification are not established. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G ComfyUI request-scoped cancellation and quarantine: DEVELOPER LOCAL VALIDATION PASS

Developer-reported macOS validation at source HEAD `6855299c65b84750eea1266edfa14ef24df3ec56`:

- Command from `backend/`: six focused ComfyUI execution/API/Product modules (`test_comfyui_execution_api.py`, `test_comfyui_workflow_execution.py`, `test_comfyui_video_driver.py`, `test_comfyui_video_api.py`, `test_comfyui_native_workflow_product.py`, `test_comfyui_native_workflow_product_api.py`) — **88 passed, 16 subtests passed** in 4.41s.
- Scoped Ruff for `agent/inference/comfyui_execution_api.py` and `tests/test_comfyui_execution_api.py` — **All checks passed!**
- Targeted `python -m compileall -q agent/inference/comfyui_execution_api.py` — no diagnostics.
- Repository-root `git diff --check HEAD~3..HEAD` — no diagnostics.
- `git rev-parse HEAD` — `6855299c65b84750eea1266edfa14ef24df3ec56`, matching the expected main revision.
- One non-failing AnyIO `PytestRemovedIn10Warning` reports use of the deprecated `CallSpec2` alias.

This PASS covers the six named regression modules and the listed static checks only. It validates queue-level request-scoped cancellation and process-local client quarantine; it does not prove OS child-process or accelerator-kernel termination, Desktop Chat acceptance, real model-backed inference or production Runtime/hardware qualification. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G ComfyUI cancellation quarantine (SOURCE + REGRESSION COMMITTED; DEVELOPER LOCAL VALIDATION PENDING)

A cancellation/cleanup failure after prompt submission now quarantines the bound execution client. Further requests through that client fail closed with `COMFYUI_EXECUTION_CLIENT_QUARANTINED` until the application recreates the client. Explicit cancellation surfaces `COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED`.

Additional required local validation from `backend/`:

```bash
pytest tests/test_comfyui_execution_api.py -q
ruff check agent/inference/comfyui_execution_api.py tests/test_comfyui_execution_api.py
python -m compileall -q agent/inference/comfyui_execution_api.py
git diff --check
git rev-parse HEAD
```

Not run here; no PASS claimed. The quarantine is process-local and is not durable across Backend restart.

---

## 2026-12-16 — Batch G request-scoped ComfyUI cancellation (SOURCE + REGRESSION COMMITTED; DEVELOPER LOCAL VALIDATION PENDING)

Source/test scope: `backend/agent/inference/comfyui_execution_api.py` and `backend/tests/test_comfyui_execution_api.py`.

Implementation: exact prompt-ID queue deletion + targeted interruption + bounded queue-state confirmation; no global interrupt; empty HTTP 200 command responses are supported. Six focused cancellation/command and quarantine regressions are committed.

**Required developer-local commands** (from `backend/`):

```bash
pytest tests/test_comfyui_execution_api.py -q
ruff check agent/inference/comfyui_execution_api.py tests/test_comfyui_execution_api.py
python -m compileall -q agent/inference/comfyui_execution_api.py
git diff --check
git rev-parse HEAD
```

These commands have **not** been run in the developer's local environment for this increment. No validation PASS is claimed. Queue removal is not proof of OS child-process or accelerator-kernel termination. Batch G remains PARTIAL.

---

## 2026-12-16 — Batch G family Product lifecycle split: developer macOS validation PASS

Developer-reported on `main` at `d54110a`: video/ComfyUI Backend slice **561 passed, 216 subtests passed**, 1 non-failing AnyIO warning. The Batch G code items identified in this session are validated. Real model-backed inference and production Runtime/hardware qualification remain open, so Batch G stays **PARTIAL**.

## 2026-12-16 — Batch G family Product lifecycles split from the shared orchestration

Wan, CogVideoX and Managed ComfyUI lifecycles now live in `wan_video_product.py`, `cogvideox_video_product.py` and `comfyui_video_product.py`, each entered through its registered Driver. `video_generation_product_orchestration.py` holds only the family-neutral context, dependencies, errors and helpers. Code move without intended behaviour change. Cloud Linux: 560 passed, 1 skipped, 213 subtests passed; scoped Ruff clean. No real model inference; Batch G remains **PARTIAL**.

## 2026-12-16 — Batch G generic Chat flow and ComfyUI common route: developer macOS validation PASS

Developer-reported on `main` at `e4cf5a2`: video/ComfyUI Backend slice **561 passed, 216 subtests passed**; three focused Flutter test files **163 passed**; targeted `flutter analyze` reported info-level lints only.

## 2026-12-16 — Batch G Managed ComfyUI on the common Driver route (branch `uvg10-comfyui-common-route`; Desktop validation pending)

The Managed ComfyUI Product lifecycle moved from the API into `video_generation_product_orchestration.py`; the Driver now exposes the Product parameter/payload/executor hooks and is bound at composition, so `/generate/driver` (with optional `mode`) and the legacy `/generate/comfyui` share one lifecycle. Desktop Chat now calls only `/generate/driver`. Cloud Linux checks: video/ComfyUI slice 560 passed, 1 skipped, 213 subtests passed; scoped Ruff, compileall and diff-check clean. Flutter checks have **not** run. No real model inference; Batch G remains **PARTIAL**.

## 2026-12-16 — Batch G / UVG-10 generic Chat Driver flow: developer macOS validation PASS

On `uvg10-generic-chat-driver` (code commit `0bfb74e`): video Backend slice **321 passed, 96 subtests passed**; three focused Flutter test files **163 passed**; targeted `flutter analyze` reported info-level lints only (no errors or warnings). No real model inference. Batch G remains **PARTIAL**.

## 2026-12-16 — Batch G / UVG-10 generic Chat Driver flow (branch `uvg10-generic-chat-driver`; Desktop validation pending)

Desktop Chat no longer branches on Wan/CogVideoX identity: every persisted Driver goes through Backend readiness, the panel is selected by the preflight descriptor (`profile_schema`), and confirmed parameters are sent unchanged to `/generate/driver`. Unknown Drivers are now rejected by the Backend rather than a Desktop allowlist. Managed ComfyUI still uses its own endpoint. Removed a duplicated `/generate` route decorator. Backend checks ran in a cloud Linux container; Flutter analyze/test have **not** run. Batch G remains **PARTIAL**.

## 2026-12-16 — Batch G transient publication: developer macOS validation PASS

Developer-reported run on macOS (Python 3.14) after fast-forwarding `main` to `048b770`: the video-related pytest slice reported **320 passed, 96 subtests passed**, 1 non-failing AnyIO warning. Ruff/compileall/diff-check were not part of this run. Batch G remains **PARTIAL**.

## 2026-12-16 — Batch G Product-owned transient video publication

`VideoGenerationProductService.publish_transient_video` now owns transient asset publication for the managed Wan, CogVideoX and ComfyUI paths. If the client disconnects (or the delivery check fails/cancels) after registration, the asset is released instead of holding the bounded quota until TTL; the request is reported as 499 `VIDEO_GENERATION_CANCELLED`. Native ComfyUI is unchanged.

Validation (cloud Linux container, Python 3.13, not the developer macOS): video-related pytest slice **319 passed, 1 skipped, 93 subtests passed**; scoped Ruff, compileall of `agent`/`api` and `git diff --check` clean. No real model inference or production Runtime/hardware qualification; Batch G remains **PARTIAL**.

## 2026-12-16 — Batch G ComfyUI Driver finalization focused validation PASS

**Validated checkout:** `65c5e2954abeca03fbb524c81d884912b135bfdf` (developer-reported `git rev-parse HEAD` matched this SHA).

**Local evidence reported by the developer:**
- Focused seven-module pytest suite: **153 passed**, 1 warning, 51 subtests passed in 4.47s.
- Scoped Ruff: **All checks passed!**
- Targeted `python -m compileall -q`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.
- The sole warning is `PytestRemovedIn10Warning` from the installed AnyIO pytest plugin using the deprecated `CallSpec2` alias; it is non-failing.

**Scope:** this validates the ComfyUI Driver finalization and the seven listed video-generation test modules plus the specified static checks. It does not qualify real model inference, production Runtime/hardware, Desktop Chat acceptance, external process cancellation, or the remaining Batch G lifecycle work. Batch G remains **PARTIAL**.

---


## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G Product progress reservation same-ID fail-closed correction (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Progress reservation now permits reuse of a Request ID only when its existing record has a recognized terminal status. Existing active, queued, unknown or malformed records fail with 409 DUPLICATE_VIDEO_REQUEST and remain untouched; malformed state can no longer be deleted by the same-ID replacement path. Added regression coverage for queued, unknown, null and missing status values. Existing capacity/terminal-eviction behavior is unchanged.

This is a narrow reservation-integrity correction. Local pytest, Ruff, compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G bounded Product progress reservation (LOCAL VALIDATION PENDING)

**Implementation:** Replaced unconditional oldest-record eviction in the shared Wan/CogVideoX Product orchestration with _reserve_progress_record. It rejects duplicate active request IDs before mutation, prunes only expired terminal records, evicts only terminal records when the 64-record bound is reached, and returns typed 429 VIDEO_PROGRESS_CAPACITY_REACHED when no safe eviction candidate exists. Unknown/malformed status values are retained rather than treated as terminal. Added three focused regressions covering active-capacity exhaustion, terminal-only eviction and duplicate rejection without mutation.

**Source commits:** 11d26c802f64c9dffea2411c238cad1ad32e34fa, 11965961517e3c3a0fd5cb082e36b5d2b3a762c6, 0df018420192d6c92596d38c775d729deb732e32.
**Test commit:** 5588a086ad026ba5aec61141b3f00ca4b865a8e8.

**Validation commands:** pytest, scoped Ruff, targeted python -m compileall, and repository-root git diff --check were NOT RUN in this GitHub-connected environment. Developer-local validation is required after fast-forwarding main. No PASS is claimed. Real model-backed inference, exact production Runtime/host qualification and underlying process cancellation remain outside this slice. Batch G remains PARTIAL.

## 2026-12-16 — Batch G local regression feedback and corrective source updates

**Developer-reported validation on the pre-fix checkout:**
- Focused pytest: `71 passed, 2 failed, 34 subtests passed`.
- Failure A: `test_generation_returns_typed_effective_profile_and_asset_metadata` returned `VIDEO_SOURCE_INSPECTION_FAILED`. The test still patched the API module's former transcoder symbol after transcoding ownership had moved into Product orchestration.
- Failure B: `test_generic_managed_driver_dispatch_preserves_wan_profile_and_fingerprints` returned `UNSAFE_APPLICATION_STATE_ROOT`. Generic registered-Driver dispatch did not forward the API-bound Product dependency adapters, so the Driver fell back to environment defaults rather than the test/application storage adapter.
- Ruff reported 11 findings: import ordering/formatting, stale imports after the orchestration move, and a redundant exception handler.
- `compileall` and `git diff --check` emitted no errors in the reported command sequence.

**Corrective source updates committed:**
- Transcoding regression now patches the Product orchestration boundary.
- Request context can carry a validated `VideoGenerationProductDependencies` instance; API generic dispatch injects its request-scoped adapter bundle, and Wan/CogVideoX Driver entrypoints forward it to Product orchestration.
- Generic Wan dispatch regression now mocks the Driver-owned Product orchestration entrypoint and asserts the dependency contract is forwarded.
- Added context tests for accepted/rejected dependency bundles.
- Cleaned the reported stale imports and redundant exception handler.

**Current validation state:** The corrective commits have not yet been rerun in the developer's local environment. Do not treat the prior 71 passing tests as validation of the corrected HEAD. Re-run focused pytest, Ruff, compileall and `git diff --check` on the latest `main` before marking this increment PASS. Batch G remains PARTIAL.

## 2026-12-16 — Batch G transport-neutral Product request boundary (LOCAL VALIDATION NOT RUN)

**Source scope:** `video_generation_product_orchestration.py`, `api/video_generation.py`, Product-service boundary regressions, ADR-144, UVG-01 roadmap and project context.

**Implementation:** Added the transport-neutral `VideoGenerationProductRequestContext` (application state plus disconnect capability) and `VideoGenerationProductError` (status/code/message projection). Removed FastAPI imports and HTTPException construction from the Wan/CogVideoX orchestration module. The API adapter now constructs the context, binds Product service/asset/task dependencies, and translates Product errors to HTTP responses. Generic registered-Driver dispatch also receives the context. Added focused context/error contract tests.

**Validation:** Not run in this environment. The following must be run from the developer checkout after pulling the resulting `main` HEAD:
- `cd backend && pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py`
- `cd backend && ruff check agent/inference/video_generation_product_orchestration.py api/video_generation.py tests/test_video_generation_product_service.py`
- `cd backend && python -m compileall -q agent/inference/video_generation_product_orchestration.py api/video_generation.py tests/test_video_generation_product_service.py`
- Repository root: `git diff --check`

No test/lint/compile/diff-check PASS is claimed. Batch G remains PARTIAL. Real model-backed inference, production Runtime/model/accelerator qualification and underlying process cancellation remain unproven.

## 2026-12-16 — CU-J.4 descriptor-registration validation PASS; latest reference hardening pending

**Validated revision:** `e4a60a49424d045471b4b4db97497b7140b2b447` (the supplied `git pull --ff-only origin main` fast-forward target; no explicit `git rev-parse HEAD` was run).

**Developer-reported commands/results (from `backend/`):**
- Ruff on `action_descriptor_catalogue.py` and `test_computer_use_action_descriptor_catalogue.py`: **All checks passed!**
- Pytest across descriptor catalogue, descriptor builder, Operation admission, runtime, execution and macOS native-input suites: **128 passed, 49 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` (`CallSpec2` renamed to `CallSpec`), in 0.39s.
- Targeted `compileall` for the catalogue and its test: no diagnostics.
- `git diff --check` was not run in the supplied command.

**Accepted scope:** The descriptor-registration hardening in the validated revision. This evidence predates the subsequent operation-binding reference changes and must not be attributed to them. New reference-shape/kind/application-ID regressions require a fresh local Ruff, pytest, compileall and diff-check run. CU-J.4 remains PARTIAL pending those checks and live macOS/TCC plus full Desktop↔Backend E2E.

---
## 2026-12-16 — CU-J.4 ActionDescriptorSpec registration hardening (LOCAL VALIDATION PENDING)

**Source/test commits:** `c315133b3c9dbf771cf61ef61e5e58a41d432914`, `a08e760bde8255494109911d03f883938400b221`, `95dceab7f5d14dd838d9964fb67f64250eef08b4`, `1990f7c85c15ea1fcff2972cf6f1db3181e7793a`.

**Scope:** Strengthened trusted catalogue registration to require a recognized risk class, a non-empty parameter schema, and a declared target parameter (or explicit `$self`). Validation of precondition IDs, prerequisite Action types and capability tuple members now precedes uniqueness checks, ensuring malformed/unhashable members are rejected through the stable `ValueError` registration contract. Added regressions for these cases. No production Action was enabled; production remains Launch/Focus only.

**Local validation required (run from `backend/`):**

```bash
ruff check agent/computer_use/action_descriptor_catalogue.py tests/test_computer_use_action_descriptor_catalogue.py

python -m pytest -q \
  tests/test_computer_use_action_descriptor_catalogue.py \
  tests/test_computer_use_action_descriptor_builder.py \
  tests/test_computer_use_operation_action_admission.py \
  tests/test_computer_use_operation_action_runtime.py \
  tests/test_computer_use_operation_action_execution.py \
  tests/test_computer_use_macos_native_input.py

python -m compileall -q \
  agent/computer_use/action_descriptor_catalogue.py \
  tests/test_computer_use_action_descriptor_catalogue.py

cd .. && git diff --check && git rev-parse HEAD
```

**Result:** NOT RUN in this environment. No PASS is claimed. CU-J.4 remains PARTIAL pending developer-local regression validation, live macOS/TCC acceptance and full Desktop↔Backend E2E.

---
## 2026-12-16 — CU-J.4 validation checkpoint at `2f5092879f221b7c05a71e43184bd99f3171eadf`

Developer-reported local validation:
- Ruff: one remaining `TRY004` finding at the approved-text resolver guard (`ValueError`).
- Pytest across descriptor builder, Operation action admission, Operation action execution and macOS native input: **99 passed, 1 warning, 7 subtests passed** in 0.34s.
- `compileall`: no diagnostics.
- `git diff --check`: no diagnostics.

The resolver's unavailable state is a trusted dependency/configuration failure, not invalid caller input. Preserved the established `ValueError("approved_operation_text_resolver_unavailable")` contract and added a narrowly scoped `noqa: TRY004` rationale. Source commit: `d1c63fa37c3445b30e8e7405f571de12cede105d`. The updated Ruff result and current-checkout validation are pending; the 99-test result applies to the preceding checkout. CU-J.4 remains PARTIAL pending clean revalidation and live macOS/TCC plus full Desktop↔Backend E2E.

---

## 2026-12-16 — CU-J.4 validation regression and targeted correction (LOCAL RE-RUN REQUIRED)

Developer-reported validation at local HEAD `dcba5d2fc5a6399458add19e1b14fb91013a5dfb` found four Ruff F821/F841 findings in the execution test and two pytest failures: the semantic verifier test had lost its local `locator` fixture, and the approved-text resolver guard raised `TypeError` where the established test/API contract requires `ValueError`. The run otherwise reported **97 passed, 2 failed, 1 warning, 7 subtests passed**. `compileall` and `git diff --check` emitted no diagnostics; the supplied output ended at the expected checkout SHA.

Corrected the test fixture placement (restore the locator in the semantic verifier test; remove only the genuinely unused duplicate from the pre-dispatch test) and restored the resolver guard's `ValueError` contract. Source commits: `2d9c686379253612741c458c3fbda97ca3d97d52`, `912a4aee8ddc98d4ba395b4e8c0ee371bcfed6b9`, `6a3f849db16b4c6d2441761f4eeb600cc826e499`. Corrected-checkout Ruff and pytest have not yet been rerun. CU-J.4 remains **PARTIAL**.

---

## 2026-12-16 — CU-J.4 broader-scope Ruff failure and source remediation (LOCAL RE-RUN REQUIRED)

Developer-reported Ruff output at local HEAD `70a376841621e690ddf64c819a1208c8ee182f32` found **41 lint findings** across `action_descriptor_builder.py`, `operation_action_admission.py`, `operation_action_execution.py` and `test_computer_use_operation_action_execution.py`. Findings included import ordering, deprecated `typing` imports, `datetime.UTC`, broad exception handling, exception type preference, unused imports and an unused fixture variable. The earlier **99 passed / 7 subtests** pytest result remains evidence for that pre-remediation checkout only; it does not validate the changes below.

Applied narrow source/test corrections on `main`: standard-library and project import ordering, `collections.abc` imports, `UTC` usage, `TypeError` for invalid dependency/state types, removal of genuinely unused test locals/imports, and explicit BLE001/S110 rationale suppressions where arbitrary trusted callbacks or native dispatch/verification boundaries must fail closed. No blanket exception swallowing was removed and no unsafe auto-fix was used. Source commits: `652aa080454222f06c9b9213abe8e423ce2812f3`, `568042141320bc392d1743ce08e63b3a9330c925`, `b668baabd4c7df02d140025b2d51c6ee24c03450`, `c4e8c12f3920bfa301f46d6b3cff4bb645ce4bf1`, `58fbdbcd09f45056aecc7d820693898999ac713c`, followed by the compatibility-preserving admission reason correction `e93c5b2636e0088b5c7e6516df13f956a558d29f`.

Local revalidation of the corrected checkout is pending; do not claim Ruff, pytest, compileall or diff-check PASS for these edits yet. The supplied compileall command also repeated the descriptor-builder test and omitted `test_computer_use_operation_action_execution.py`; include that file in the next run. CU-J.4 remains **PARTIAL**.

---

## 2026-12-16 — CU-J.4 broader integration validation PASS (developer-reported; checkout SHA not supplied)

Developer-reported local command, run from `backend/`:

```bash
python -m pytest -q \
  tests/test_computer_use_action_descriptor_builder.py \
  tests/test_computer_use_operation_action_admission.py \
  tests/test_computer_use_operation_action_execution.py \
  tests/test_computer_use_macos_native_input.py
```

Result: **99 passed, 1 warning, 7 subtests passed** in 0.31s. The only warning is the installed AnyIO pytest plugin's deprecation notice for `_pytest.python.CallSpec2` (renamed to `CallSpec`); the test run completed successfully. The developer did not include the local `git rev-parse HEAD`, so this evidence is recorded without assigning an unverified source SHA. This validates the four named integration/regression suites only; it does not establish Ruff, compileall, diff-check, live macOS/TCC behavior or full Desktop↔Backend E2E. CU-J.4 remains **PARTIAL** pending those remaining acceptance gates.

---

## 2026-12-16 — CU-J.4 focused catalogue validation PASS

Developer-reported local validation at exact HEAD `508bdd04bfdb4ee14bbc23e0dfcb4af7055cc444`: Ruff passed all four targeted files (`action_descriptor_catalogue.py`, `operation_models.py`, `test_computer_use_action_descriptor_catalogue.py`, `test_computer_use_operation_action_runtime.py`) with **All checks passed**; focused pytest completed **28 passed, 1 warning, 36 subtests passed** in 0.11s; targeted `compileall` and `git diff --check` completed without diagnostics. The sole warning is the installed AnyIO pytest plugin importing deprecated `_pytest.python.CallSpec2` (renamed to `CallSpec`); it did not fail tests. This validates the focused descriptor/catalogue contract slice only. CU-J.4 remains PARTIAL pending broader integration, live macOS/TCC and full Desktop↔Backend acceptance.

---

## 2026-12-16 — CU-J.4 Ruff whitespace diagnostic and correction (RE-RUN PENDING)

Developer-reported `ruff check --diff agent/computer_use/action_descriptor_catalogue.py` isolated the remaining I001 to exactly one excess blank line after `from types import MappingProxyType`; the displayed diff removed one of the two blank lines before `ACTION_DESCRIPTOR_CATALOGUE_VERSION`. Removed that single line in source commit `02259ab9a8b8f43f32a5ecf9c3928c72d3166398`. This output is diagnostic evidence, not a passing Ruff run. Local Ruff, focused pytest, compileall and `git diff --check` on the corrected checkout are still required. Status: PARTIAL / RE-RUN PENDING.

---

## 2026-12-16 — CU-J.4 latest local validation feedback (PARTIAL; FIXED SOURCE PENDING RERUN)

At local HEAD `f1b7f8b66e7a1d737cb8f7f15e7faa3a52859c4c`, developer-reported focused pytest passed **78 tests, 1 warning, 42 subtests**; targeted `compileall` and `git diff --check` completed without diagnostics. Ruff failed with two I001 import-order findings in `action_descriptor_catalogue.py` and `test_computer_use_action_descriptor_catalogue.py`. Both import blocks were corrected on `main` in commits `8edb4d35f56f6dad3f4798d2e5e1fb1a2d432f05` and `a2b8c3d03312e00f804b86dfededa84e8e464c12`. The corrected checkout has not yet been locally rerun; no post-fix PASS is claimed. CU-J.4 remains PARTIAL and production interactive actions remain gated.

---

## 2026-12-16 — CU-J.4 validation follow-up correction (LOCAL RE-RUN REQUIRED)

User reran Ruff after pulling `8939a7e`. It exposed two remaining import-order findings and a syntax regression in `test_computer_use_operation_action_runtime.py`: a prior automated formatting edit converted keyword arguments in a `_spec(...)` call into dictionary-style string keys. Corrected by restoring ordinary keyword argument syntax and fixing import grouping/order. Correction commit: `2e8c6558499ae032cbcb88933a298bdb40f6c3dc`. Previous 78 pytest passes remain valid for the pre-style-fix source only; the corrected checkout must rerun pytest, Ruff, and compileall before a pass can be recorded. CU-J.4 remains PARTIAL; interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 local validation feedback and Ruff follow-up (PARTIAL)

User-reported validation at local checkout of the preceding CU-J.4 descriptor-hardening commit: focused pytest suite completed with **78 passed, 1 warning, 42 subtests passed**; `compileall` completed without diagnostics. Ruff reported 11 findings across import ordering, a deprecated `typing.Mapping` import, two broad callback exception handlers, nested context managers, and fixture dictionary construction. The callback handlers intentionally remain fail-closed for backend-owned but potentially failing strategy callbacks; they now carry narrow BLE001 rationale suppressions rather than allowing callback exceptions to escape. Style fixes were committed in `2c4b4f11d9effbac0b013d50ac2753bbe8a4f843`, followed by a fixture syntax/format correction in `0909a1e8da4a5bf79f2c7004b03fdcae1ca3cf2c` and `c8b9a972876fa2f1d7f2d26fee0691b55747c0fb`. These follow-up changes have **not yet been locally revalidated**; do not record Ruff or post-fix pytest as passing. CU-J.4 remains PARTIAL and interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 reviewed semantic input descriptor hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The candidate semantic-input catalogue now declares fixed parameter values and enforces them during descriptor resolution. `PRESS_KEY` is constrained to the only implemented key, `tab`; unsupported keys fail before durable Action admission. The Operation proposal validator now limits semantic `CLICK` targets to `AXCheckBox`, matching the current native dispatcher and independent verifier rather than admitting `AXButton` targets that cannot be verified. The catalogue contract version is now v3. Production authorization remains launch/focus only; semantic click/key/text and visual click remain disabled pending the complete local and live macOS/TCC acceptance gates. Source commit: `a00634bcf8f6552c67f23d55eb6d52ff964c7b3f`. Local pytest/Ruff/compile validation is pending; no PASS is claimed.

---

## 2026-12-16 — CU-J.3 visual target geometry revalidation hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Source commit `22c30438daae9621179b322f276afc5e7f517aeb` hardens `revalidate_visual_target` against malformed nested capture geometry and invalid image/pixel dimensions before coordinate arithmetic. Test commit `4d4d50801d2b6bfa3fded2a8398202ac1ff879eb` adds four malformed-frame regressions (zero width, missing key, NaN origin, non-numeric width) and asserts no live-window callback. Local pytest/Ruff/compile validation has not yet been reported; no PASS is claimed. CU-J.3 remains PARTIAL.

---

## 2026-12-16 — CU-J.3 focused local validation PASS (HOST ACCEPTANCE OPEN)

**Developer-reported local source HEAD:** `1bcd74e9ec1804b1eca3a5e160ad7b332cc5d59e`.

- Focused pytest for `test_computer_use_operation_target_resolution.py` and `test_computer_use_macos_native_input.py`: **47 passed, 7 subtests passed**, one non-failing AnyIO PytestRemovedIn10Warning.
- Scoped Ruff on the two implementation files and two focused test files: **All checks passed**.
- Targeted Python compileall, Swift `swiftc -typecheck`, and repository-root `git diff --check`: completed without diagnostics.
- The prior run on `9e91cd113114f0d8fe62fa9dd474e1f44b2171a9` had one Ruff UP017 finding; after pulling the fixture-only correction, the developer reran the complete focused validation successfully at the source HEAD above.

**Status:** PASS for the focused source/regression validation slice. CU-J.3 remains **PARTIAL** pending live macOS Retina/multi-display coordinate-dispatch and full Desktop↔Backend acceptance. No runtime acceptance is claimed.

---

## 2026-12-16 — CU-J.3 focused local validation update (pytest/compile PASS; Ruff FAIL; cleanup committed, rerun pending)

**Developer-reported local source HEAD:** `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`.

- Focused pytest for `test_computer_use_operation_target_resolution.py` and `test_computer_use_macos_native_input.py`: **47 passed, 1 non-failing AnyIO deprecation warning, 7 subtests passed**.
- Targeted `python -m compileall -q` for `operation_target_resolution.py` and `macos_native_input.py`: completed without diagnostics.
- Repository `git diff --check`: completed without diagnostics.
- Scoped Ruff on the two implementation files and two test files: **FAIL**, 45 findings (import ordering, legacy nested context-manager style, broad callback exception handling, datetime compatibility rules and one loop-closure capture).

Follow-up lint cleanup was committed on `main` through `b60caef56a3d2a505bc6d9b4c78a886e777a181a`: imports were normalized, callback failures remain fail-closed with explicit BLE001 rationale, the loop callback now binds its iteration value, and narrow style suppressions were added where the existing nested test contexts were intentionally retained. Python 3.10 compatibility was preserved: `timezone.utc` and ISO-Z parsing were retained with documented UP017/FURB162 suppressions rather than adopting Python 3.11-only `datetime.UTC` or changing parsing behavior.

**Important:** the pytest/compile/diff evidence above is for `b68b8c0...`, not the later cleanup commits. Ruff has **not** been rerun after cleanup. Pull current `main` and rerun the focused pytest, scoped Ruff, compileall and Swift type-check before recording a post-cleanup PASS. Live macOS Retina/multi-display acceptance also remains open; CU-J.3 is still partial.

---

## 2026-12-16 — Batch G exact Product payload-builder ownership validation PASS

**Validated source HEAD:** `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`.

The execution registry now exposes an exact-instance ownership check for Driver-bound methods. `VideoGenerationExecutionComposition.register_product_orchestrator` rejects a payload builder unless it is a bound method of the exact Driver instance registered under the supplied Driver ID. Regression coverage rejects both a builder from a different Driver instance and a free-standing callable.

**Developer-reported local validation after fast-forward pull:**
- Focused Backend unittest suites — **131 tests passed** (`OK`).
- Scoped Ruff — **All checks passed**.
- Targeted `compileall` and repository-root `git diff --check` completed without diagnostics.
- Expected negative-path parameter-normalization exceptions were logged; the unittest run completed with `OK`.

The pulled HEAD also contains CU-J changes, which were **not** covered by this focused Video validation command. This evidence validates exact Product builder ownership and the focused Video regression suites only. It does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of underlying inference, or universal compatibility. Batch G / ADR-144 remains open.

---

## 2026-12-16 — CU-J.3 local test feedback correction (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

Developer-local focused pytest on the previous CU-J.3 commit reported 7 failures and 40 passes. Six failures were test-fixture contract drift: the tests uploaded visual evidence without first claiming the required one-shot capture attempt, despite the production VisualEvidenceStore correctly rejecting uploads without that owner-bound claim. The resolver test fixture now performs the exact claim before each intended successful upload. The remaining failure was a stale native-helper payload assertion; it now expects the coordinate-space version, display origin, per-axis backing scales and normalized pixel-center coordinates emitted by the adapter. No production authorization or evidence-store guard was weakened.

The failed run is recorded as **FAIL (developer-local)**. The corrected focused tests have not yet been rerun. Ruff, compileall, Swift type-check and live Retina/multi-display acceptance remain pending; no PASS is claimed.

---

## 2026-12-16 — Batch G composed Product adapter integration validation PASS

**Validated source HEAD:** `eadddd63d6976cd1ce42c8cafc4d7441fb641afa`.

The managed Wan/CogVideoX Product adapters are now composed by `VideoGenerationExecutionComposition.register_product_orchestrator`: each Driver supplies its strict payload builder while the application composition binds the API-owned asynchronous lifecycle callback. The generic `POST /generate/driver` dispatch remains registry-based; Native ComfyUI remains separate. This confirms an explicit composition boundary, not complete migration of generation orchestration into Drivers.

**Developer-reported local validation:**
- Focused Backend unittest command — **137 tests passed** (`OK`). The command listed `tests.test_video_generation_execution_composition` twice, so that module was executed twice.
- Scoped Ruff — **All checks passed**.
- Targeted `compileall` and repository-root `git diff --check` completed without diagnostics (the chained command reached its end).
- Expected negative-path validation tracebacks appeared; they did not fail the suite.

**Accepted scope:** composed Product payload/lifecycle binding and the focused Backend checks above. This does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of underlying inference, or universal compatibility. The CU-J files included in the pulled commit were not covered by this command. Batch G / ADR-144 remains open.

---

## 2026-12-16 — CU-J.3 explicit coordinate-space binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The existing OperationTargetResolver now derives a versioned macOS Quartz global top-left coordinate transform from the exact capture evidence: display origin, independent per-axis backing scale, and pixel-center normalized coordinates. These fields are included in the visual target digest and revalidated before native dispatch. The existing Swift helper requires the complete transform, checks it against the captured frame/image dimensions, projects the normalized point into global display points, then retains its live window identity/topmost-window and unique AX checkbox checks. Negative display origins and independent X/Y scale are covered by a resolver regression. This does not promote arbitrary coordinate-only clicks or change the production Action catalogue.

Local pytest/Ruff/compile validation and live macOS Retina/multi-display acceptance are pending. No PASS is claimed. CU-J.3 remains partial until developer-local tests and host evidence are supplied.

---

## 2026-12-16 — Batch G registry-owned Product response identity validation PASS

**Validated source HEAD:** `ee29001dd7f9427c0596f450f0a90e678299dd0c`.

**Implementation scope:** `VideoGenerationExecutionRegistry.execute_product` now owns the response `driver_id` binding after validating the registered Driver and executor result. The API no longer mutates the Product response to add this identity. A regression test verifies that the registry supplies the exact registered Driver ID when the executor omits it. The API still rejects mismatched IDs through the registry contract; Native ComfyUI remains outside this managed route.

**Developer-reported local validation (after `git pull --ff-only origin main`):**
- Focused Backend suites — **125/125 tests passed** across execution contract, execution composition, Product API, Wan, CogVideoX and Runtime resolution.
- Scoped Ruff — **All checks passed**.
- Targeted `compileall` completed without errors.
- Repository-root `git diff --check` completed without diagnostics.
- Negative-path tests emitted expected logged ValueError/ValidationError traces; unittest completed with `OK`.

**Accepted scope:** Registry-owned Product response identity binding and the listed focused Backend checks only. This does not qualify live model-backed inference, production Runtime/model/accelerator combinations, actual inference cancellation, or universal compatibility. Family orchestration remains injected from API-level functions into Wan/CogVideoX Drivers. Batch G / ADR-144 remains open.

## 2026-12-16 — Batch G Driver-owned Product request adapters validation PASS

**Validated source HEAD:** `0201172a4c8233c4f33d63d77ad360d6064dcc36`.

**Implementation scope:** Wan's `GenerateVideoPayload` and CogVideoX's `GenerateCogVideoXPayload` strict Product request schemas and request construction now live in their respective Driver modules. Each Driver exposes an async `execute_product` adapter and receives its existing API orchestration function as an injected composition callback. The API no longer owns the family-specific payload model definitions or Wan/CogVideoX Product executor wrapper functions; the generic `POST /generate/driver` registry dispatch remains in place. Native ComfyUI remains outside this managed route.

**Developer-reported local validation (after `git pull --ff-only origin main`):**
- Focused Backend suites — **124/124 tests passed** across execution contract, execution composition, Product API, Wan, CogVideoX and Runtime resolution.
- Scoped Ruff over the five changed implementation/test paths — **All checks passed**.
- Targeted `compileall` completed without errors.
- Repository-root `git diff --check` completed without diagnostics.
- The test run emitted expected negative-path validation log tracebacks; unittest completed with `OK`.

**Accepted scope:** Driver-owned strict Product payload schemas and request-adapter entrypoints, composition-time executor binding, and removal of API-owned family adapter wrappers. The underlying orchestration functions remain API-level functions injected into each Driver; this increment does **not** claim complete migration of family orchestration into Driver classes. It does not qualify live model-backed inference, production Runtime/model/accelerator combinations, actual inference cancellation, or universal compatibility. Batch G / ADR-144 remains open.

## 2026-12-16 — Batch G generic Driver Product dispatch validation PASS

**Validated source HEAD:** `f4423ed4c7ae12d529b5b8444914e94360f904b1`.

**Implementation scope:** The managed Product execution registry now owns Product-executor registration and generic dispatch by registered Driver ID. It validates the Driver binding, rejects untrusted common-envelope/parameter key collisions, passes immutable mappings to the adapter, requires an async executor, and validates the returned mapping and Driver identity. Composition permits executor registration only before sealing. The common `POST /generate/driver` route delegates to the registry instead of branching on Wan/CogVideoX IDs. Wan and CogVideoX remain strict family-specific payload adapters registered at composition time; Native ComfyUI remains outside this managed route. A future-Driver API regression demonstrates dispatch without adding another API family branch.

**Developer-reported local validation (after `git pull --ff-only origin main`):**
- Focused Backend suites — **124/124 tests passed** across execution contract, execution composition, Product API, Wan, CogVideoX and Runtime resolution.
- Scoped Ruff across the six implementation/test targets plus `main.py` — **All checks passed**.
- Targeted `compileall` — completed without diagnostics.
- Repository-root `git diff --check` — completed without diagnostics.
- Expected negative-path tests emitted logged ValueError/ValidationError traces; the complete suite ended with `OK`.

**Status:** PASS for generic registry-bound Product dispatch and the listed focused Backend checks. The validation does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of actual inference, or universal compatibility. Family-specific strict adapters and legacy orchestration remain in place behind registered Product executors; this increment does not claim that all family orchestration has moved into Driver classes. Batch G / ADR-144 remains open pending remaining integration and closure criteria.

## 2026-12-16 — Batch G Driver-owned Product parameter normalization validation PASS

The Product execution registry now delegates managed Driver parameter normalization through an optional Driver-owned hook and validates the returned mapping. Wan and CogVideoX implement strict family schemas; CogVideoX additionally enforces its frame-count constraint. The common `POST /generate/driver` facade consumes the normalized parameters before constructing the strict family adapter payload. Missing hooks and malformed/non-mapping normalization results fail closed. Native ComfyUI remains outside this managed Driver path.

Implementation/fix commits: CogVideoX input-type correction `f821d533a28aa8adc7ae1a7fc474748ff1d54791`; registry missing-hook contract correction `e5631babe46c5679842639a0e63eb2a6945485cd`; Wan input-type correction `f0eb2659e46efa83a88688373def877d7f076a53`; API import cleanup `957ad3df35bc4526378c9088371b327ccfdeaebc`; regression expectation aligned with fail-closed TypeError contract `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`.

Developer-reported local validation at source HEAD `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`: focused Backend suite **113/113 tests passed** across execution contract, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff reported **All checks passed**; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. Negative-path tests intentionally emitted logged ValueError/ValidationError traces and the suite completed with `OK`.

This validates Driver-owned parameter normalization and its current Wan/CogVideoX integrations only. The common facade still performs family-specific payload model construction and dispatches to legacy family orchestration; generic Driver-owned adapter dispatch remains the next Batch G gap. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G Driver-owned Product request/result contract validation PASS

The managed Wan and CogVideoX Drivers now construct their engine-neutral execution requests from the trusted Product build context and finalize execution output into the common Product result projection. The API consumes the finalized result while retaining API-owned Chat asset registration and Wan output transcoding. The execution registry validates Driver/request/result binding and provenance. Source commits: contract `d0c9bae5dbe554dd6ca81d5ef1870928c0fb294f`, Wan `64776026426d6131cff2ff450fc8ac32161009e5`, CogVideoX `b05db0028596670a3b1b85ae9da29822dadb6ad9`, API `8d04ebae`, contract regression `5fbf2c15`; lint/import corrections `5b1b09e79fac88c79fc5b6e9643d1e8977f6e072` and `13295650224a25e394c1f906c9aa658b393d1214`.

Developer-reported local validation at `13295650224a25e394c1f906c9aa658b393d1214`: focused Backend suite **109/109 passed**; scoped Ruff reported `All checks passed!`; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. This validates the request-build/finalization contract and its current Wan/CogVideoX integrations only. The common `/generate/driver` facade still contains family-specific payload validation and dispatch to legacy family orchestration; this is the next bounded Batch G integration gap. Native ComfyUI remains outside this managed Driver path. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G managed video Product integration focused validation (DEVELOPER LOCAL VALIDATION PASS)

**Validated source checkpoint:** `e525f2a6e27491b24e2d93b79b948b0e8379ecff` (the developer's preceding `git pull --ff-only origin main` fast-forwarded from `4400ac2bc` to this commit).

**Scope:** Validate the managed Wan/CogVideoX Product integration through the common Desktop Chat path and Backend `POST /generate/driver` API, while preserving strict family adapters and keeping Native ComfyUI separate.

**Developer-reported command (run from repository root):**
```bash
cd backend && python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver tests.test_wan_video_driver tests.test_video_runtime_resolution && ruff check api/video_generation.py tests/test_video_generation_api.py && python -m compileall -q api/video_generation.py tests/test_video_generation_api.py && cd ../desktop && dart format --output=none --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart && flutter test test/native_inference_service_test.dart && flutter analyze lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart && cd .. && git diff --check
```

The first formatter dry-run reported that all three Dart targets needed formatting and stopped the chained command before Flutter validation. The developer then ran:
```bash
dart format lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart && flutter test test/native_inference_service_test.dart && flutter analyze lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart && cd .. && git diff --check
```

**Developer-reported results:**
- Backend focused suites — **108/108 tests passed**.
- Scoped Ruff — **All checks passed**.
- Targeted `compileall` — completed without diagnostics.
- Dart formatter — formatted all **3** target files (3 changed).
- Desktop focused service suite — **152/152 tests passed**.
- Targeted `flutter analyze` — **102 info-level diagnostics**, with no warning- or error-level diagnostics shown. These are informational lints; this is not recorded as a clean/no-issues analyzer result.
- Repository-root `git diff --check` — completed without diagnostics.
- Subsequent `git status --short` showed only the three Dart targets modified by formatting plus numerous untracked local runtime/model/test artifacts under `backend/artifacts/`, `backend/data/`, `backend/` and `data/`. These artifacts were preserved and not staged or removed.

**Status:** PASS for the focused Backend and Desktop regression suites, scoped Ruff, compileall and whitespace diff check. The Desktop formatter changed three tracked files locally; the developer has not reported committing those formatting deltas. The local runtime artifacts remain outside the change and must be preserved. The analyzer has 102 info-level lints and is not described as clean.

**Limitations:** This validates the focused integration/API and service-test contracts only. It does not establish real model-backed inference, production Runtime qualification, actual inference cancellation, or universal model-family compatibility. Batch G / ADR-144 remains open: the family-neutral Driver-owned request-construction/finalization contract and full integration closure criteria are still outstanding.

## 2026-12-15 — Batch G / Driver-owned Wan and CogVideoX readiness validation (DEVELOPER LOCAL VALIDATION PASS)

**Validated source HEAD:** `5b36909c93d72589ae799344b7e0f25eae1fcfdc` (developer-reported fast-forward from `8e12fb257`).

**Scope:** Move Wan and CogVideoX package/signed-Runtime readiness behind their registered Drivers through the shared `video_driver_readiness` resolver. `main.py` injects the trusted package and Runtime authorities; the Provider readiness API delegates registered managed Drivers to `VideoGenerationExecutionRegistry.resolve_readiness`. Native user-owned ComfyUI remains a separate Product path, and managed ComfyUI retains its dedicated readiness path.

**Developer-reported local Backend validation (from `backend/`, after pulling `main`):**
- `python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver tests.test_wan_video_driver tests.test_video_runtime_resolution` — **105 tests passed**.
- Scoped `ruff check` across the shared readiness helper, Wan/CogVideoX Drivers, video API, `main.py` and API tests — **All checks passed**.
- Targeted `python -m compileall -q` across the same implementation/test targets — completed without errors.
- Repository-root `git diff --check` — command completed with no diagnostics.

The test output included the log line `Video Provider model inventory unavailable during driver projection`; it was non-failing and the suite completed with `OK`.

**Status:** PASS for the Driver-owned Wan/CogVideoX Provider-readiness integration and the listed Backend regression/static checks. This does not complete generic generation API/Chat dispatch (UVG-10), Desktop integration validation for this slice, production model/runtime inference qualification, or universal model-family compatibility. Batch G remains open.

---

## 2026-12-15 — Batch G Desktop video-generation Driver admission guard (DEVELOPER LOCAL VALIDATION PASS)

**Validated source HEAD:** `a75440e13216c650e1297272afc5bc9f5280e693` (developer-reported `git pull --ff-only origin main` fast-forwarded local `main` from `3bc8b1f29`).

**Scope:** Fail-closed Chat admission for video Providers: null/blank Driver IDs are blocked as `VIDEO_DRIVER_UNAVAILABLE`; unrecognized persisted IDs are blocked as `VIDEO_DRIVER_NOT_REGISTERED`; only the explicitly admitted Wan, CogVideoX and managed ComfyUI Driver IDs proceed to preflight. This prevents a null Provider Driver ID from silently falling back to Wan.

**Developer-reported local validation (run from `desktop/`, after the pull):**
- `flutter test test/video_generation_driver_policy_test.dart` — **3/3 passed**.
- `flutter analyze lib/main.dart lib/services/video_generation_driver_policy.dart test/video_generation_driver_policy_test.dart` — **No issues found**.
- From repository root, `git diff --check` — no diagnostics; the chained command completed successfully.

**Status:** PASS for the focused Desktop Driver admission policy test, targeted analyzer and repository diff check. This does not validate end-to-end video generation, Backend Driver-owned readiness/execution integration, live model-backed inference, or universal model-family compatibility. Batch G / ADR-144 remains open.

---

## 2026-12-15 — Generic Driver-owned Provider readiness dispatch (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Correct the Provider readiness API dispatch so registered non-CogVideoX Drivers are resolved through the execution registry's generic `resolve_readiness` contract, rather than falling through to the CogVideoX-specific resolver. The registry supports synchronous or asynchronous Driver readiness hooks and validates/projects the returned readiness fields against the registered descriptor. Existing dedicated Wan and ComfyUI readiness paths remain in place.

**Source correction on `main`:** `3376bad32437609ae6315f50b3e34d8e085c7220` — `fix(video): dispatch generic readiness before CogVideoX fallback`.

**Developer-reported local Backend validation (from repository root, with tests/lint/compile run from `backend/`):**
- `python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver tests.test_wan_video_driver` — **85/85 passed**.
- Scoped `ruff check` across `api/video_generation.py`, the execution contract and the two corresponding API/contract test modules — **All checks passed**.
- Targeted `python -m compileall -q` for the API, execution contract and corresponding test modules — completed without errors.
- Repository-root `git diff --check` — command completed with no diagnostics.

**Status:** PASS for this focused generic readiness dispatch/registry contract and Provider API regression scope. This does not establish that every production Driver implements the optional readiness hook, complete UVG-09/10, live model-backed inference, exact model/runtime/accelerator qualification, or universal model-family compatibility.

---

## 2026-12-15 — UVG-09 Wan Driver-owned Provider projection (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Move Wan inventory candidate recognition into `WanStableDiffusionCppVideoDriver.matches_inventory_model` and route new Provider registration, legacy Provider listing and readiness resolution through the trusted execution registry's Driver-owned inventory projection. Remove residual API-side Wan model-ID fallback. Unknown and unrecognized video models remain blocked; they are not promoted to an execution candidate.

**Source commits on `main`:**
- `abb2df9ccbbef621b92eace5e89a3a3c8e449add` — Wan Driver inventory matcher.
- `2eb9408d4bed104c7428b8deebcc2241895f3719` — Provider registration and legacy listing/readiness use registry projection.
- `bbe58941c3e32d8a2bc994d4ff1957ac7171d83a` — remove residual Wan identity fallback in readiness.
- `aa3c980045623dcb961d0665b7fe456b4fde697a` — API test composition and legacy Wan Provider migration regression.
- `5e945e7c8f84f1e194b9269291f5cc617740eb6f` — exact Wan inventory matcher regression tests.

**Developer-reported local Backend validation (from `backend/`):**
- `python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver tests.test_wan_video_driver` — **78/78 passed**.
- Scoped `ruff check` — **All checks passed**.
- Targeted `python -m compileall -q` — completed without errors.
- Repository-root `git diff --check` — no diagnostics.

**Status:** PASS for this focused Wan/CogVideoX Provider projection and Driver matcher regression scope. This does not complete UVG-09 or UVG-10, establish live model-backed inference, qualify any model revision/runtime/accelerator, or prove universal model-family compatibility.

---

## 2026-12-15 — UVG-09 legacy Provider projection regression correction (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Preserve the candidate flag for explicitly persisted, known Driver IDs when Provider inventory retrieval is unavailable, while keeping legacy/unknown model candidate discovery dependent on the trusted registry's Driver-owned inventory matcher. This restores the existing Inventory-503 fallback without broad Safetensors-to-CogVideoX inference.

**Source correction on `main`:** `3dca34e996c09528bc93cc36b616744b90922086`. Related UVG-09 projection increments include `fd6c47ec612fa1ba52126f4f991b0769c94ca355`, `acb1ed4966e340f1da1e5a3af23eb2cbcbc7ba33`, `62f7f5c1834ad163e569e76455ff1b28951c1686` and `83e4909ff79de8d35ee7f51c373df5b74946586f`.

**Developer-reported local Backend validation (from `backend/`):**
- `python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver` — **68/68 passed**.
- Scoped `ruff check` — **All checks passed**.
- Targeted `python -m compileall -q` — completed without errors.
- Repository-root `git diff --check` — no diagnostics.

**Status:** PASS for this focused Provider projection/API/registry/CogVideoX Driver regression scope. This does not complete UVG-09 or UVG-10, establish live model-backed inference, qualify any model revision/runtime/accelerator, or prove universal model-family compatibility.

---

## 2026-12-15 — Batch G native ComfyUI ambiguous-response retry (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Desktop native ComfyUI Product execution recovery when the POST outcome is ambiguous. Service transport timeout/client/socket failures and Backend's duplicate-in-flight response are typed as retryable. The screen retains the immutable graph/task/output-node/request/conversation envelope and offers a retry that reuses the same Request ID. Added service coverage for duplicate-in-flight and transport failures, plus a widget regression proving the same request identity and conversation are reused and successful output is published once.

**Implementation/test commits on `main`:**
- Service classification: `4e11812ea49a580c04846bfc6cf0534813777281`.
- Screen request-envelope retention/retry: `dcb58abbfede3ccb4cbed9937bcf112fc296e651`.
- Service tests: `b99e3cdce902d380199e1f77203aeb4069941696`.
- Widget retry test: `09101ebd3b1eca85a11384cb221f991d8a36b1ef`.
- Test fixture correction: `251e83345b040e24d0d9a3422a5781b9cabcc92d`.
- Test import/layout cleanup: `532c4a96f8208953ba2fcecff26f7e01c8afad73`.

**Developer-reported local validation (from `desktop/`):**
- `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — **43/43 passed**.
- `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — **No issues found**.
- `git diff --check` — no diagnostics.
- Formatter was not run, consistent with the developer's instruction.

This validates the focused Desktop service/widget path. It does not prove process-durable idempotency across Backend restart, exactly-once execution across multiple Backend instances, actual ComfyUI inference cancellation, or universal video model-family compatibility.

---

## 2026-12-15 — Batch G Desktop video-generation Driver preflight numeric parameter editing (DEVELOPER LOCAL VALIDATION: FOCUSED TEST PASS; ANALYZER INFOS REMAIN)

**Scope:** Allow numeric Driver preflight descriptors to be edited in the Chat preflight panel, validate integer/number values against descriptor minimum, maximum and step, submit the edited typed values, and disable confirmation when a value is invalid. The regression test explicitly synchronizes the widget frame after text entry before checking the controller value and confirmation state.

**Implementation/test commits on `main`:**
- Numeric parameter controller implementation: `da404d0651b0a869ef21f791b9e88b31a7e3929d`.
- Test synchronization and controller-value assertions: `4cc46c3209cf454fae51e1c6ff390aa6120e2455`.

**Developer-reported local validation (from `desktop/`):**
- `git pull --ff-only origin main` — fast-forward to the test-synchronization revision.
- `flutter test test/widgets/video_generation_preflight_dialog_test.dart` — **8/8 passed**.
- `flutter analyze lib/widgets/video_generation_preflight_dialog.dart test/widgets/video_generation_preflight_dialog_test.dart` — reported **11 info-level lints** (3 `prefer_interpolation_to_compose_strings`, 8 `deprecated_member_use` for `DropdownButtonFormField.value`); no error- or warning-level diagnostics appeared. This is not recorded as a clean analyzer pass.
- `git diff --check` — no diagnostics.
- No formatter command was run, per the developer's instruction.
- `git status --short` showed unrelated local generated/runtime files, including `macos/Flutter/GeneratedPluginRegistrant.swift`, `backend/artifacts/`, multiple `backend/data/` entries and `data/`. These were not modified, staged or included in this documentation update.

**Status:** PASS for the focused eight-test Driver preflight widget suite and whitespace diff check. Targeted analyzer reports 11 info-level lints and is not clean. No formatter stability is claimed. The working tree is not clean due to unrelated generated/runtime artifacts. This widget evidence does not establish model-backed ComfyUI inference, universal model-family compatibility or runtime qualification.

---

## 2026-12-15 — Batch G Conversation Timeline inline-video initialization-error fallback (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Detect a native video controller that completes `initialize()` but reports `VideoPlayerValue.hasError`, then use the existing unavailable-preview fallback while preserving explicit Save / Open and releasing the controller and staged temporary directory.

**Commits on `main`:**
- Source: `13ebdde9ce87a4298470ba152c5ba14261fda7ed`.
- Regression test: `eb009a10a6a213a4e4fc7df17f78d0ca4dce455a`.

**Developer-reported local validation (from `desktop/`, after `git pull --ff-only` reported Already up to date):**
- `flutter test test/widgets/conversation_timeline_test.dart` — **36/36 passed**.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — **No issues found** (2 items).
- `git diff --check` — no diagnostics; the chained command completed successfully.
- No formatter command was run in this validation pass; no formatter-stability claim is made.

**Status: PASS** for the focused Timeline widget suite, targeted analyzer and Desktop working-tree diff check. The regression uses an injected fake controller and validates the reported initialization-error branch, controller disposal, fallback UI, retained Save / Open action and temporary-directory cleanup. It does not establish native host codec playback, live ComfyUI inference or universal model-family compatibility.

---

## 2026-12-15 — Native ComfyUI phase visibility and Desktop polling lifecycle (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Conversation-bound read-only native workflow progress projection and Desktop phase display, including the follow-up correction that cancels the screen-owned polling delay across dispose/cancel/completion.

**Implementation correction on `main`:** `321d3ef857b7c1a50a4400f1b24e87564f68e3cf` owns and cancels the polling Timer/completion pair on screen disposal, execution cancellation, successful completion and execution-finally. The original local failure below is retained as historical evidence.

**Developer-reported local validation:**
- From `backend/`, `python -m pytest tests/test_comfyui_native_workflow_product_api.py` — **33 passed** in 3.03 s; one non-failing AnyIO `PytestRemovedIn10Warning` about the deprecated `CallSpec2` alias.
- From `backend/`, `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- From `backend/`, `ruff format --check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **2 files already formatted**.
- From `desktop/`, `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — **40 tests passed**.
- From `desktop/`, targeted `flutter analyze` across the service, screen and their two test files — **No issues found** (4 items).
- From `desktop/`, `dart format --set-exit-if-changed` was run on those four files and reported **3 files changed, 1 unchanged**. No subsequent formatter-stability check is claimed.
- From `desktop/`, `git diff --check` — no diagnostics.

**Status: PASS** for the focused Backend API suite, targeted Ruff lint/format check, focused Desktop service/screen tests, targeted Flutter analysis and whitespace diff check. The initial two-test Timer failure is preserved below; the corrected revision passed the 40-test rerun. This evidence validates the phase projection and Desktop observer lifecycle with test doubles; it does not establish live ComfyUI inference, node-level progress, or universal model-family compatibility.

---

## 2026-12-15 — Native ComfyUI progress polling timer leak (DEVELOPER LOCAL FAILURE; CORRECTION COMMITTED, REVALIDATION PENDING AT TIME OF FAILURE)

**Observed local failure:** `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` failed two screen tests: `closes the active asset download HTTP client when the screen is disposed` and `closes the active workflow HTTP client when the screen is disposed`. Both reported a pending 500 ms Timer created by `_ComfyUIWorkflowsScreenState._pollExecutionProgress` after the widget tree was disposed. The other 37 tests completed without a reported failure; overall result was 38 tests run with 2 failures.

**Correction on `main`:** `321d3ef857b7c1a50a4400f1b24e87564f68e3cf` gives the progress observer an owned cancellable Timer/completion pair and stops it on dispose, execution cancellation, successful completion and execution-finally. The poll loop now checks liveness after an observational request failure before scheduling another delay.

**Historical status:** The failure was superseded by the successful developer-local revalidation recorded in the section above. The initial failure is retained for traceability.

---

## 2026-12-15 — Native ComfyUI execution phase visibility (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** expose a read-only native workflow lifecycle/phase projection to the exact owning Conversation and display it in Desktop while execution remains in flight.

**Implementation and test commits on main:**
- Backend progress endpoint and serialized state updates: `b305e98dc0ef44b9307a9a997336f455bd0055dc`, `785422445b2cd51cc6dd8273342c229be5260748`, formatting `76dbc18c04942352f5e36712ef51c751ff916b23`, helper formatting `2ba4a23573db336867be2f8c16bf0be032fffaff`.
- Backend progress ownership/non-disclosure and completed-transition regressions: `c08008688b88cef18d9592b9330554ce510bb109`, `1ef8618ba90a3276b0b442b5c302d0e780c98061`.
- Desktop progress service: `3d2f5972d10b479de456fc50b5cf3f04bea56ab9`; service regressions: `75ed45ba652b34a43f02e4335d8dd54a46bf09a3`.
- Desktop screen phase polling/display: `28eb8a7a70871d623162c67b4ccab8bf4dad3504`, shared-client lifecycle correction `cde692dba074c079e8c2b4bf5810ad1551a3bf65`; screen regression: `90f7aa7caf00e1c06fe676b5d2c85efe8e6deee7`; constructor injection correction `d5e83ea88404ae735c3815d4f8a810de28e9d52a`.
- Polling Timer lifecycle correction: `321d3ef857b7c1a50a4400f1b24e87564f68e3cf`.

**Contract boundary:** the API returns only request ID, conversation ID, task, lifecycle status and coarse phase. Wrong conversation owners and unknown IDs receive the same 404. Desktop polling is observational and shares the screen-owned HTTP client; polling errors do not fail execution. This is not percentage or ComfyUI node-level progress.

**Developer-local validation:** Backend focused API suite **33/33 passed**, targeted Ruff lint passed and Ruff format check reported **2 files already formatted**. Desktop focused service/screen suite **40/40 passed** and targeted Flutter analysis reported **No issues found** across four files. Dart formatter ran and changed three of the four Desktop targets; no subsequent formatter-stability check is claimed. `git diff --check` emitted no diagnostics. One non-failing AnyIO `PytestRemovedIn10Warning` about `CallSpec2` was emitted.

**Status: PASS** for the focused progress API contract and Desktop phase/polling lifecycle regressions. These tests use test doubles where applicable; they do not establish live ComfyUI inference, node-level progress or universal model-family compatibility.

---

## 2026-12-15 — Native ComfyUI workflow API exception and formatting cleanup (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Narrow exception handling in the native Product API and Ruff formatting of the API implementation and focused test file.

**Commits on main:** exception handling `4d31775ce42d2505b8119c51b81691354eaeb4a6`; API formatting `e6c7234ade5f39be2f294bb39af0d1c47789899a`; test formatting `1c6c2e81eaba5852ec064d041c91ed0c0dbc21f9`; final API formatting correction `235a7c534a0d5935c018a234abee92884a3be12d`.

**Developer-reported local validation (from `backend/`):**
- `ruff check` on the six targeted implementation/test files — **All checks passed**.
- `ruff format --check agent/inference/chat_asset_manager.py agent/inference/chat_video_asset_manager.py api/comfyui_native_workflow_product.py tests/test_chat_asset_manager.py tests/test_chat_video_asset_manager.py tests/test_comfyui_native_workflow_product_api.py` — **6 files already formatted**.
- `python -m pytest tests/test_comfyui_native_workflow_product_api.py` — **31 passed**, 1 third-party `PytestRemovedIn10Warning` from AnyIO regarding the `CallSpec2` alias.

**Status:** PASS for the focused API suite, targeted Ruff lint and formatting. The warning is non-failing and originates in the installed AnyIO pytest plugin. No new compileall, wildcard-suite, live ComfyUI inference or repository-root diff-check result is claimed by this entry. These tests use controlled test doubles where applicable and do not establish live inference or universal model-family compatibility.

---

## 2026-12-15 — Batch G Desktop stale ComfyUI binding recovery (VALIDATION PENDING)

**Scope:** Desktop status-contract validation and explicit Trusted Local reattachment after the Backend reports a lost user-owned process binding.

**Commits on main:**
- Service contract: `5c6e7b04c835f40a7ca5dd7ce70fb0cbad54a265`.
- Screen behavior: `f1a9bbe113d6306b30b7ac3514c0bdc8e178b9d2`.
- Service regressions: `d5ddc52764e7dda7b578ecbf1d05cdb0a6b5ff3b`.
- Screen regressions: `8165e8782f2480e351165696774170cc12916e39`.

**Added behavior/tests:** validate the binding_state enum; distinguish a lost process from an unconfigured Product; clear the previous acknowledgement on verified-to-lost transition; require fresh Trusted Local acknowledgement before reattach.

**Required developer-local validation (from `desktop/`):**
- `dart format lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `dart format --set-exit-if-changed lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`

**Required repository-root validation:** `git diff --check`.

No developer-local command output has been supplied for these commits; status is **PENDING**. GitHub Actions is not a substitute for local validation. The tests do not establish live ComfyUI inference, native process termination or model-family compatibility.

---

## 2026-12-15 — Batch G Trusted Local ComfyUI stale-binding recovery (VALIDATION PENDING)

Scope: status liveness check and safe reattachment for a stale user-owned ComfyUI PID/listener binding.

Commits on main:
- Source: 2172793cb3f184e1c051f3432a83d0170e0cbbb4.
- Tests: 188f0253d2418f9fb902e78a6124cbea52afee64, 10111aa724bd6640de409ddc1a50b59b62af8479.

Added regressions: verified/lost status; status does not close the existing execution client; stale binding replacement closes only the prior MYAGENT client; active workflow blocks reattachment.

Required developer-local validation (from backend/):
- python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py" -v
- python -m unittest discover -s tests -p "test_comfyui_*.py"
- ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py
- python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py
- ruff format --check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py

Required repository-root validation: git diff --check.

No local command output has been supplied for these commits; status is PENDING. GitHub Actions, if any, is not a substitute for developer-local validation. The fake binding/client tests do not establish live ComfyUI inference, OS sandboxing or termination of the user's process.

---

## 2026-12-15 — Inline video playback controls regression (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported validation after pulling revision `858a7f96996c9b2bb1df25d6898d182dcce6897b`:
- `dart format lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — formatted 2 files.
- `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — 2 files, 0 changed.
- `flutter test test/widgets/conversation_timeline_test.dart` — **35/35 passed**.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — **No issues found**.
- Root `git diff --check` — no diagnostics appeared in the supplied output.

The regression covers Play/Pause callbacks, a 7500 ms seek from the Slider callback, the updated `00:07 / 00:10` label, long-duration formatting, controller disposal and temporary-directory cleanup. The Slider callback is invoked directly in the test; physical pointer dispatch and native codec playback are not established. The formatter changed both targeted Dart files locally; their final working-tree/commit status is unconfirmed. This does not establish live ComfyUI inference or universal model-family compatibility.

---

## 2026-12-15 — Inline video seek control regression (FAILED; CORRECTION PENDING)

Developer-local validation on 8bd25057bfb91ab699b4fe0de231eec3a6e6866a:
- dart format lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart — formatted 2 files.
- dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart — 2 files, 0 changed.
- flutter test test/widgets/conversation_timeline_test.dart — **34 passed, 1 failed**. Play/Pause callback assertions passed, but the tap on VideoProgressIndicator did not invoke the fake controller's seekTo; expected 7500 ms, actual call list empty.
- flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart — **No issues found**.
- git diff --check — no diagnostics appeared in the supplied output.

Correction replaces the built-in scrubber with a keyed Material Slider, routes its change callback to controller.seekTo, and updates the regression to invoke that callback directly and assert the displayed position. Source commit: 5bbe0402eb6e59f3417e771b70ab891ed1ff5349; test commit: be196609714543592723a20998d7ac5f967035b8. Corrected-revision local test/analyze/format/diff-check are pending. This callback-level test does not validate physical pointer dispatch or native video decoding.

---

## 2026-12-15 — Conversation Timeline inline video controls (SECOND LOCAL VALIDATION FAIL; CALLBACK-LEVEL CORRECTION COMMITTED; REVALIDATION PENDING)

**Developer-reported rerun after pulling `92ce8e8179e6056a077d8d78b7b91f6c80ebc2aa`:**
- `git stash push` — no local changes to save.
- `git pull --ff-only origin main` — fast-forward succeeded.
- `dart format --set-exit-if-changed` — formatted both files (2 changed); therefore the formatter check was not clean.
- `flutter test test/widgets/conversation_timeline_test.dart` — **FAIL**, Play/Pause test failed because the keyed IconButton was reported non-hit-testable/disabled under the test overlay; expected `playCalls == 1`, actual `0`; remaining tests reported 34 passing.
- `flutter analyze` — **1 warning**, fake controller `dispose` override did not call `super.dispose()`.
- `git diff --check` — invoked; no diagnostic included in supplied output.

**Correction:** the test now directly invokes the rendered `IconButton.onPressed` callback (after asserting it is non-null), isolating callback-to-controller behavior from pointer hit testing. The fake controller now calls `super.dispose()`. Commit: `c12023d3a759ca6a8be4dd5b7f2bd679ff3112d0`.

**Status:** **PENDING REVALIDATION**. No PASS is claimed; direct callback testing does not validate pointer dispatch, native codec playback or ComfyUI inference.

---

## 2026-12-15 — Conversation Timeline inline video controls (DEVELOPER LOCAL VALIDATION FAIL; TEST CORRECTION COMMITTED; REVALIDATION PENDING)

**Developer-reported commands/results** after pulling `fd10ffdba89440e6e2aa2d8969dec2a8ccfbd55e`:
- `dart format` on the source and focused test — **2 files changed**.
- `dart format --set-exit-if-changed` on the same files — **2 files, 0 changed** (format state stable after applying formatter).
- `flutter test test/widgets/conversation_timeline_test.dart` — **FAIL**, one regression failed: tooltip-based Play tap was not hit-testable and expected `playCalls == 1`, actual `0`; the remaining tests reported 34 passing.
- Targeted `flutter analyze` — **1 warning**, `must_call_super` on the fake controller's `dispose` override.
- `git diff --check` — invoked; no diagnostic was included in the supplied output.

**Correction:** test taps now target the stable `conversation-video-play-pause` key. The fake controller's `dispose` override has a narrowly scoped `must_call_super` suppression because the fake deliberately avoids the plugin's native disposal path. Test correction commit: `24f2d8449f3b4dab1b79264711d2b7c75f425d32`.

**Status:** **PENDING REVALIDATION**. The correction has not yet been validated locally. No PASS is claimed; no native codec or ComfyUI runtime coverage is implied.

---

## 2026-12-15 — Conversation Timeline inline video controls (LOCAL VALIDATION PENDING)

Source commit: `30b982a0ae34cf6486779d74803689b65d9451f1`.
Test commit: `5552fa8845d070dbf6458d660e71abbe8b503381`.

Added fake-controller widget coverage for Play/Pause, progress-indicator seek, elapsed/total duration rendering, hour formatting and controller/temp-directory cleanup. The implementation uses the existing `video_player` API; the test does not instantiate a native codec or ComfyUI runtime.

Required developer-local evidence (not yet supplied):
- `flutter test test/widgets/conversation_timeline_test.dart`
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`
- `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`
- Repository-root `git diff --check`

Status: **PENDING**. No PASS is claimed.

## 2026-12-15 — Inline video staging writer dependency propagation (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Complete the optional test-writer dependency path from `ConversationTimeline` through `_ConversationVideoAssetCard` to `_InlineConversationVideoPlayer`, preserving production's default flushed file-write path.

**Developer-reported local commands/results** (after pulling corrected `main` at `77341a5398992a9da359b38f1d676232ce253dd1`):
- `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — completed; formatter reported **2 files formatted, 2 changed**. This confirms formatting was applied, not that the formatter dry-run was clean.
- `flutter test test/widgets/conversation_timeline_test.dart` — **33 tests passed**.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — **No issues found**.
- Root `git diff --check` — command was invoked and the supplied output showed no diagnostics; no explicit exit code was included.

**Prior failure and correction:** The first local run on the preceding revision failed compilation and analyze because `_ConversationVideoAssetCard` did not declare/receive `videoFileWriter`. Source correction commit: `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`.

**Status:** PASS for the focused widget regression and targeted analyzer on the corrected working tree. Formatting was applied to two files. The developer's output does not establish whether those formatter changes remain uncommitted or were otherwise persisted; working-tree/commit status is pending. No claim is made about live ComfyUI inference or native codec integration.

---

## 2026-12-15 — Inline video staging writer dependency propagation (DEVELOPER LOCAL VALIDATION FAIL; CORRECTION COMMITTED; REVALIDATION PENDING)

**Scope:** Complete the optional test-writer dependency path from `ConversationTimeline` through `_ConversationVideoAssetCard` to `_InlineConversationVideoPlayer`.

**Developer-reported local commands/results** (after pulling `c198fee410befe5098ab7dec0100195be25549f4`, from `desktop/`):
- `flutter test test/widgets/conversation_timeline_test.dart` — **FAIL at compilation**: `_ConversationVideoAssetCard` has no getter `videoFileWriter` at `conversation_timeline.dart:1274`.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` — **FAIL**, one `undefined_getter` error at the same reference.
- Root `git diff --check` was invoked; the supplied output contains no diagnostics, but does not show an explicit exit status.

**Correction:** Commit `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e` forwards `videoFileWriter` through the intermediate asset-card constructor and field. The default production file-write path remains unchanged. The existing widget regression exercises the injected writer and controller-setup failure/cleanup behavior.

**Status:** FAIL for the reported revision; correction is on `main`, but local Flutter test/analyze, Dart formatting and root diff-check on the corrected revision are **PENDING**. No PASS is claimed.

---

## 2026-12-14 — Batch G native ComfyUI multi-output registration rollback — DEVELOPER LOCAL VALIDATION PASS

**Scope:** Rollback of transient Image/Video assets already registered by a native ComfyUI execution when a subsequent output registration fails. Cleanup is restricted to asset IDs created by that request and exact request/conversation ownership; cleanup failures are logged without masking the primary failure.

**Source commits on `main`:**
- `ec33fb59f0a29c82aa74cef36c9c67bedfc52806` — Product API rollback tracking and cleanup.
- `ea01683a041f1fb77fc672674dd4ec2fd62ad1d7` — Image/Video partial-registration rollback regressions.
- `4f95628af50d13ef977b50d8f842103cf55ffdd4` — request-scoped transient image release.
- `62e0f08fa200b2121b758c17856cc98bfc4dfec6` — request-scoped transient video release.
- `a230424bb07a626f0e9b862fcbac4cdd51c71e1a` — image release ownership/idempotency tests.
- `ead8dde3a28267e8dc63aa546b5ca0e013db59a8` — video release ownership/idempotency tests.

**Developer-reported local commands and results** (run from `backend`):
- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **28 tests, OK**.
- `python -m unittest discover -s tests -p "test_chat_asset_manager.py"` — **24 tests, OK**.
- `python -m unittest discover -s tests -p "test_chat_video_asset_manager.py"` — **13 tests, OK**.
- `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **251 tests, OK**.
- Targeted `ruff check` — **All checks passed**.
- Targeted `python -m compileall -q` — completed with no diagnostics.
- Targeted `ruff format` — reformatted six files; subsequent `ruff format --check` reported all six already formatted.
- `git diff --check 4e1a18278299eb265df3c9070de7d790d425a2a4..HEAD` — completed with no diagnostics.

The three focused test suites overlap with the 251-test wildcard suite; test counts are not additive. These are developer-reported local results, not independently executed by the assistant. The six Ruff-only formatting deltas were inspected from the developer's diffs; they do not alter behavior and are not represented as a separate source commit on `main`.

**Status:** PASS for the bounded Python unit/regression and static-check scope. This does not establish live ComfyUI inference, actual process interruption, rollback of ComfyUI-side files, or universal model-family compatibility.

## 2026-12-14 — Batch G bounded native workflow HTTP request parsing (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local validation after fast-forwarding `34ee45231..cbdf9cd5f` (the fetched `main` HEAD is `cbdf9cd5fab47acab545cc1c042ee1c1c15a23d5`):

- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **26 tests passed**.
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **249 tests passed**.
- Targeted `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- Targeted `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- Repository-root `git diff --check 4cda1cc1547b3ea8ec0286c0d865db527d3f5a0d..HEAD` — completed without diagnostics.

The request-boundary regression covers declared and streamed oversized bodies, duplicate JSON object keys and non-JSON content types. The endpoint now enforces a bounded streamed body before JSON/Pydantic validation and rejects non-standard JSON constants. **Status: PASS for the developer-reported focused API, ComfyUI regression and listed static-validation scope.** The assistant did not independently execute the local commands. This does not establish live ComfyUI inference or universal Image/Video model-family compatibility.

---

## 2026-12-14 — Transcript publication recovery formatting follow-up (DEVELOPER COMMIT CONFIRMED)

The earlier transcript publication recovery validation entry records the screen formatting delta as pending. This is superseded: the developer later committed and pushed the formatted `desktop/lib/screens/comfyui_workflows_screen.dart` as `0cf6fad5e` (`style(desktop): format ComfyUI transcript recovery`). The earlier reported 15-test PASS, formatter dry-run PASS and root diff-check remain developer-reported evidence; the targeted analyzer retained five info-level control-flow-brace findings and no errors or warnings. This documentation correction does not claim a new test run.

---

## 2026-12-14 — Batch G ComfyUI video asset lazy retrieval (DEVELOPER LOCAL VALIDATION PASS; THREE INFO LINTS)

Developer-reported local validation after `git pull --ff-only origin main` fast-forwarded `0cf6fad5e..34ee45231`:

- From `desktop/`, `dart format lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **2 files, 0 changed**.
- From `desktop/`, `flutter test test/comfyui_workflows_screen_test.dart` — **15 tests passed**.
- From `desktop/`, `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **three info-level** `curly_braces_in_flow_control_structures` findings at lines 420, 433 and 442; **no errors or warnings**.
- From `desktop/`, `dart format --output=none --set-exit-if-changed lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **2 files, 0 changed**.
- From repository root, `git diff --check` — no diagnostics.

The regression `defers video asset download until export and closes it on screen disposal` verifies that the video asset GET is not issued before explicit export, starts after the export action, and that disposing the screen closes the client. Image preview retrieval remains eager. The developer supplied the command output; the assistant did not independently execute the commands. **Status: PASS for the focused Desktop widget, formatter and diff-check scope; analyzer retains three informational lints.** No live ComfyUI inference or model-family compatibility is established.

---

## 2026-12-14 — Batch G ComfyUI transcript publication recovery (DEVELOPER LOCAL TEST PASS; FIVE INFO LINTS; FORMAT COMMIT PENDING)

Developer-reported local validation after `git pull --ff-only` to `8ebd6eaee1e6eb6c0f02cc5b03c5c77b942f8b6a`:

- `dart format lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — formatted the screen file; test file unchanged.
- `flutter test test/comfyui_workflows_screen_test.dart` — **15 tests passed**.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **zero errors and zero warnings; five info-level** `curly_braces_in_flow_control_structures` lints at screen lines 420, 433, 442, 973 and 1002.
- `dart format --output=none --set-exit-if-changed lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **0 changed** after formatting.
- Repository-root `git diff --check` — no diagnostics.

The developer reports that the initial formatter invocation changed `desktop/lib/screens/comfyui_workflows_screen.dart`. The resulting local formatting delta has not yet been committed/pushed; therefore the source formatting follow-up remains pending even though the formatter dry-run is clean. Stage only that screen file if committing the formatting delta; do not include unrelated working-tree content.

Implementation commits:
- Initial implementation: `39baee84b23a2f4e4c47d82ceb727113b408c1f4`.
- Clean source correction: `17acbfcae30381e7d8be49df3c789e2501c30513`.
- Dart control-flow style follow-up: `7b7647ab613ef8df0fccbb255fdd410828a067bb`.
- Regression tests: `6f1b22bfda3ab5748d65ef30a048a1fd7ff5a4a6`.

This validates the Desktop widget regressions only. It does not establish live ComfyUI inference, real socket cancellation, or universal Image/Video model-family compatibility.

---



Repository inspection identified two Desktop lifecycle failure modes: an exception thrown by the transcript publisher escaped into the generic workflow error path, and an exception from the post-publication Conversation refresh was likewise surfaced as a workflow error even though the marker had already been persisted. There was also no explicit in-flight guard around publication retry.

Implementation:
- Catch publication exceptions and keep the completed execution/request identity available for retry.
- Reuse the same Request ID across retries; the existing Conversation Store deduplicates by Request ID and role.
- Serialize publication attempts with a screen-local in-flight flag.
- Treat a post-publication refresh failure separately and provide a refresh-only retry that cannot append another marker.
- Add widget regressions for thrown publication recovery and refresh-only recovery.

Initial implementation commit: `39baee84b23a2f4e4c47d82ceb727113b408c1f4`.
Clean source correction commit: `17acbfcae30381e7d8be49df3c789e2501c30513`.
Dart control-flow style follow-up: `7b7647ab613ef8df0fccbb255fdd410828a067bb`.
Regression commit: `6f1b22bfda3ab5748d65ef30a048a1fd7ff5a4a6`.

Required developer-local validation from `desktop/`:
- `dart format lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`
- `flutter test test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`
- `dart format --output=none --set-exit-if-changed lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`

From repository root:
- `git diff --check`

**Status: PENDING.** These source and regression changes are committed, but no developer-local validation output has been supplied yet. Do not mark the new tests as passing. This increment does not establish live ComfyUI inference, real socket cancellation, or universal Image/Video model-family compatibility.

---

## 2026-12-14 — Batch G user-owned ComfyUI detach lifecycle (DEVELOPER LOCAL VALIDATION PASS; ANALYZER INFO LINTS)

Developer-reported local validation after pulling source through `dfa8f33dab69331c31b844405e4e1e310632ec9f`, applying Dart formatting, and committing the formatted Desktop files:

- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **22 tests passed**.
- From `backend/`, `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- From `backend/`, `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- From `desktop/`, `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — **30 tests passed**.
- From `desktop/`, `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — five info-level `curly_braces_in_flow_control_structures` lints in `comfyui_workflows_screen.dart`; no Error or Warning was reported. Analyze is therefore not recorded as issue-free.
- From `desktop/`, `dart format --output=none --set-exit-if-changed lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — **4 files, 0 changed** after formatting.
- From repository root, `git diff --check` — completed without diagnostics.
- Formatting-only commit pushed to `main`: `6a8edd5d5d2b23b54fc43d4fb22eafd45a8bc010` (`style(desktop): format ComfyUI detach lifecycle`).

**Status: PASS for the developer-reported detach API/service/widget regression and listed static-validation scope.** The 22 Backend tests and 30 Desktop tests validate the detach contract and UI re-consent flow. This does not establish live ComfyUI inference cancellation, process termination (the process intentionally remains user-owned), or universal Image/Video model-family compatibility. The assistant did not independently execute the developer's local commands.

The developer's working tree also contains unrelated modified/generated macOS and untracked backend artifacts/data; they were not staged in the formatting commit and must remain untouched.

---

## 2026-12-14 — Batch G User-owned ComfyUI process detach lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added an explicit detach operation for a user-owned Trusted Local ComfyUI binding. The Backend serializes detach with attach/execution admission, rejects detach while any workflow request is running, closes only MYAGENT's execution HTTP client, clears the Backend process binding and reports the service unavailable. The endpoint refuses to detach an injected/non-user-owned service and is idempotent when no user process is attached. It never signals, terminates or restarts the user's ComfyUI process.

Desktop now exposes a detach action only when status identifies `user_owned_trusted_local`; after detaching it resets the previous Trusted Local acknowledgement, refreshes status and returns to the attach flow. The transport validates the complete detach response, including `process_lifecycle=user_owned_not_managed`.

Source files:
- `backend/api/comfyui_native_workflow_product.py`
- `backend/tests/test_comfyui_native_workflow_product_api.py`
- `desktop/lib/services/comfyui_workflow_service.dart`
- `desktop/lib/screens/comfyui_workflows_screen.dart`
- `desktop/test/comfyui_workflow_service_test.dart`
- `desktop/test/comfyui_workflows_screen_test.dart`

Source/test commits: `4510b6cb32110422fa2d3e77d87c74f119e00656`, `ef2ff93c3e80d5812c7d169ed40bac15f3ed7018`, `c61c1a37406bd718b52d25912655a714f782ef4b`, `1b52cd6c2c653e704d2195f6421ec45c412b117a`, `87915375f23488ce0476254ab01058986e6823d3`, `a58b29ef9660aa560b1a1e1e69f690d941d39c8f`, `0c95ab661e685bc150743a04d1846c907ff6a923`, `f809375be1f085523c7ff04279d951de004f09dc`, and `2a37348d338d13804ba8fb4782c5fc1fa4e470f5`.

Developer-local validation is pending. Run the following from the repository root:

Backend:
- `cd backend && python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"`
- `cd backend && ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`
- `cd backend && python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`

Desktop:
- `cd desktop && dart format lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `cd desktop && flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `cd desktop && flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- `cd desktop && dart format --output=none --set-exit-if-changed lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`

Repository root:
- `git diff --check`

No PASS is claimed until these developer-local results are reported. This validates only the MYAGENT binding lifecycle contract; it does not stop or cancel a live ComfyUI inference and does not qualify model-family compatibility.

---

## 2026-12-14 — Batch G Desktop native ComfyUI workflow cancellation widget (DEVELOPER LOCAL VALIDATION PASS; ANALYZER INFO LINTS)

Developer-reported local validation after applying Dart formatting to both files:
- From `desktop/`: `flutter test test/comfyui_workflows_screen_test.dart` — **12 tests passed**.
- From `desktop/`: `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **no errors or warnings**; five info-level `curly_braces_in_flow_control_structures` lints remain at screen-file lines 367, 380, 389, 844 and 873.
- From `desktop/`: `dart format lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — both files formatted; **2 files changed**.
- Formatter verification: `dart format --output=none --set-exit-if-changed lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **2 files, 0 changed**.
- Formatting-only commit pushed to `main`: `ee12999d1` (`style(desktop): format ComfyUI workflow cancellation`).

This supersedes the earlier cancellation-widget entries marked local validation pending. Acceptance is limited to the Desktop widget cancellation/client lifecycle and late-result suppression regression. It does not prove a real ComfyUI inference is interrupted; Backend Uvicorn/ASGI fake-client disconnect evidence is separate. No live model-backed Image/Video inference or model-family compatibility is claimed.

---

## 2026-12-14 — Batch G Desktop cancellation widget regression compile failure and correction (SOURCE CORRECTED; LOCAL VALIDATION PENDING)

Developer-reported local validation of commit `c35db076b3f051c350134542e48f1e312d06ae86`:
- `flutter test test/comfyui_workflows_screen_test.dart` did not compile.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` reported one compile-time type error at test line 702: a `Finder` was passed to `find.byKey`, which requires a `Key`.
- `dart format --output=none --set-exit-if-changed ...` reported both Dart files would change; formatting has not yet been applied.

Correction: the assertion now passes the existing Finder directly to `expect(cancelButton, findsNothing)`. No production screen behavior was changed. The failed test/analyzer evidence is retained. Rerun the focused test, targeted analyzer, and actual `dart format`; no PASS is claimed until those results are reported.

---

## 2026-12-14 — Batch G Desktop native ComfyUI workflow cancellation control (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop now exposes a Cancel workflow action during native ComfyUI execution. The action closes only the active request's HTTP client, allowing the Backend to observe the client disconnect and cancel its request-scoped execution task. A replacement HTTP client is installed for later requests and asset retrieval. The user-owned ComfyUI process is not terminated or managed. Results arriving after cancellation are not published.

Regression added: `desktop/test/comfyui_workflows_screen_test.dart` verifies that cancellation closes the active request client, suppresses transcript publication, and preserves a replacement client until screen disposal.

Required developer-local validation from `desktop/`:
- `flutter test test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`
- `dart format --output=none --set-exit-if-changed lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`

Status: PENDING. No local Flutter test, analyzer or formatter result is claimed.

---

## 2026-12-14 — Batch G Desktop task-bound transient media validation after formatting (DEVELOPER LOCAL PASS)

Developer-reported local validation after the Dart formatting changes:
- From `desktop/`: `flutter test test/comfyui_workflow_service_test.dart` — **15 tests passed**.
- From `desktop/`: `flutter analyze lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart` — **No issues found**.
- From `desktop/`: `dart format lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart` — formatted both files; **2 files changed**.
- Formatting changes were committed on `main` as `5b71398c3489602a9a2c0e5e2e0891394f7460d6`.

The earlier formatter-pending entry below is retained as historical evidence and is superseded by this post-format run. No post-format `git diff --check` result was supplied, so that check is not claimed here. This validation accepts the focused Desktop response-contract regression only; it does not prove live ComfyUI inference or model-family compatibility.

---

## 2026-12-14 — Batch G Desktop task-bound transient media validation (TEST/ANALYZER PASS; FORMAT CLEANUP PENDING)

Developer-reported local validation:
- From `desktop/`: `flutter test test/comfyui_workflow_service_test.dart` — **15 tests passed**.
- From `desktop/`: `flutter analyze lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart` — **No issues found**.
- Formatter check: `dart format --output=none --set-exit-if-changed lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart` reported **2 files changed**. Because `--output=none` was used, formatting changes were not applied; formatter-clean status remains pending.
- From `desktop/`: `git diff --check bc4299f7de87438061c7c12f93b9c79b6f156a5d..HEAD` — no diagnostics.

Implementation: `desktop/lib/services/comfyui_workflow_service.dart` validates returned `media_type` against the requested task before accepting native ComfyUI output metadata. Image accepts only PNG/JPEG/WebP; video accepts only MP4/AVI. Regression tests reject image-task/video-media and video-task/image-media mismatches.

Source commit: `5ca7f976af702601e6fca840d182b18ec5c85997`.
Regression commit: `c7b022c829018de1bddc3c36100308d24b0eaf92`.
Protocol update: `e1b921545168ac2ba8a30f82f081102be08c2e24`.

Scope: this validates the Desktop response contract only. It does not prove live ComfyUI inference or model-family compatibility.

---

## 2026-12-14 — Uvicorn TCP disconnect regression: first local run FAILED; race correction committed, rerun pending

Developer-reported results for the initial TCP test revision (source commit `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`):
- Focused native workflow API suite: **18 tests, 1 failure**.
- ComfyUI wildcard suite: **241 tests, 1 failure** (same test; the focused suite is included).
- Failure: `test_tcp_client_disconnect_cancels_execution_and_marks_terminal` observed progress `status="running"` immediately after the fake execution client's `cancelled` event was set.
- Ruff reported I001 import ordering in the same test file.
- Targeted compileall completed without diagnostics.
- Repository-root `git diff --check 00785fdcfba9c9a63df42383e2192970aebae260..HEAD` emitted no diagnostics.

The failure is a test synchronization race, not evidence that the route never reaches its terminal state: the fake child sets its cancellation event inside its cancellation handler, before the parent route resumes and updates the shared progress record after awaiting the child. The regression now waits for the terminal record using a bounded monotonic deadline and then asserts `cancelled` / `client_disconnected`. Import grouping was corrected for Ruff. Production API code is unchanged.

**Correction source commit:** `f4b44445e7e1ff374405069b09626faf0eb2f5f9`. **Corrected local validation:** pending; do not mark PASS until rerun.


## 2026-12-14 — Batch G Uvicorn loopback TCP disconnect integration regression (SOURCE COMMITTED; VALIDATION PENDING)

Source commit: `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`.

Added `test_tcp_client_disconnect_cancels_execution_and_marks_terminal` to `backend/tests/test_comfyui_native_workflow_product_api.py`. It starts the actual pinned Uvicorn server on an ephemeral IPv4 loopback port, sends the native workflow HTTP request over a TCP socket, waits for fake execution to begin, closes the client socket, and verifies child-task cancellation plus terminal `client_disconnected` progress.

**Required developer-local validation (pending; no results supplied):**
- From `backend/`: `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"`
- From `backend/`: `python -m unittest discover -s tests -p "test_comfyui_*.py"`
- From `backend/`: `ruff check tests/test_comfyui_native_workflow_product_api.py`
- From `backend/`: `python -m compileall -q tests/test_comfyui_native_workflow_product_api.py`
- From repository root: `git diff --check 00785fdcfba9c9a63df42383e2192970aebae260..HEAD`

This test uses a fake execution client and proves only loopback TCP → Uvicorn → ASGI disconnect propagation and cancellation signalling. It does not prove Flutter-originated TCP disconnect, cancellation of a real ComfyUI prompt/inference, or Image/Video model-family runtime compatibility. Do not count this as PASS until the developer-local commands complete successfully.

## 2026-12-14 — ASGI disconnect-event propagation regression (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local validation after the ASGI harness regression:
- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **17 tests, OK**.
- `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **240 tests, OK**.
- `ruff check tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- `python -m compileall -q tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — completed without diagnostics.

The ASGI regression `test_asgi_disconnect_event_cancels_execution_and_marks_terminal` invokes the FastAPI application with an ASGI 3 scope and emits `http.disconnect` while the fake ComfyUI execution is blocked. It verifies HTTP 499, child-task cancellation, and terminal `client_disconnected` progress. Source commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6` and import correction `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. Exact local HEAD SHA was not included in the developer report and is not inferred.

Acceptance is limited to in-process ASGI event propagation and controlled fake execution cancellation. It does not establish a real TCP disconnect from the Flutter HTTP client, production ASGI server behavior under socket closure, or cancellation of a real ComfyUI process/inference. Historical validation failures remain preserved below.

## 2026-12-14 — ASGI disconnect-event propagation regression added (LOCAL VALIDATION PENDING)

After the controlled `Request.is_disconnected()` endpoint test passed, the next boundary gap was the ASGI protocol event itself. Added `test_asgi_disconnect_event_cancels_execution_and_marks_terminal`, which invokes the FastAPI application as an ASGI 3 app, supplies the request body, then emits `http.disconnect` while the fake ComfyUI execution is blocked. It asserts HTTP 499, child-task cancellation, and terminal progress state `client_disconnected`. Commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6` and import correction `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`.

This exercises ASGI receive/disconnect propagation through the actual FastAPI application stack with a deterministic in-process ASGI harness. It is not a live TCP connection from Flutter nor a real ComfyUI process. Local validation is pending:
- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"`
- `python -m unittest discover -s tests -p "test_comfyui_*.py"`
- `ruff check tests/test_comfyui_native_workflow_product_api.py`
- `python -m compileall -q tests/test_comfyui_native_workflow_product_api.py`
- repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD`

The previous 16/239 test PASS applies to the tree before this new ASGI-level regression and must not be reused as evidence for it.

## 2026-12-14 — Backend client-disconnect cancellation branch (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local validation:
- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **16 tests, OK**.
- `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **239 tests, OK**.
- `ruff check tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- `python -m compileall -q tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — completed without diagnostics.

The added route-level regression `test_client_disconnect_cancels_comfyui_execution_and_marks_terminal` directly exercises the `Request.is_disconnected()` branch, asserts cancellation of the blocked execution child task, HTTP 499, and progress state `status="cancelled", stage="client_disconnected"`. Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`. The exact local HEAD SHA was not included in the developer report and is not inferred.

Acceptance is limited to the endpoint's controlled disconnect-signal branch and the Python ComfyUI regression suite. It is not evidence of an actual TCP disconnect propagating through a live ASGI server from Flutter, nor of stopping a real ComfyUI process/inference. Historical validation failures remain preserved below.

## 2026-12-14 — Direct Backend client-disconnect cancellation regression added (VALIDATED PASS BELOW)

Code inspection found that the existing API cancellation regression cancelled the route task directly and asserted `api_task_cancelled`; it did not drive `Request.is_disconnected()` to true. The production endpoint has a separate polling branch that cancels the execution child task and records `stage="client_disconnected"` before returning HTTP 499. Added a focused route-level regression that flips the disconnect signal while the fake ComfyUI execution is blocked, then asserts child-task cancellation, HTTP 499 and the terminal progress stage. Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`.

This is a deterministic endpoint-level disconnect-signal regression, not a real TCP/ASGI socket disconnect integration test. Local validation is pending:
- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"`
- `python -m unittest discover -s tests -p "test_comfyui_*.py"`
- targeted Ruff and compile checks for the changed test
- repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD`

The previously reported Desktop 11/11 PASS remains valid for the earlier test tree; it does not include this new Backend test. No end-to-end live socket or real ComfyUI inference cancellation claim is made.

## 2026-12-14 — ComfyUI video asset-disposal regression (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local validation:
- `flutter test test/comfyui_workflows_screen_test.dart --reporter expanded` — **11 tests, all passed**, including pending image asset GET, pending video asset GET and pending workflow POST client closure on screen disposal.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **PASS**, `No issues found!`.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — no diagnostics.

The video-route regression was added in `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. The exact local HEAD SHA was not included in the developer report, so the result is recorded against the supplied working tree without inventing a revision. This closes the previous video asset disposal validation gap at the Desktop widget/client-ownership layer. It does not establish live socket disconnect propagation through Backend/ASGI or cancellation of a real ComfyUI inference. Earlier failed validation attempts and their corrections remain in the historical entries below.

## 2026-12-14 — Add direct ComfyUI video asset-disposal regression (SUPERSEDED BY PASS BELOW)

Added a screen-level regression that selects the Video task, holds the native video asset GET open at `/api/v1/video-generation/assets/{asset_id}`, disposes the ComfyUI Workflows screen and asserts that the screen-owned HTTP client is closed. This complements the existing image asset-disposal test and exercises the video-specific route through the same screen-owned client. Test commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`.

The test has not yet been run locally. Required validation from `desktop/`:
- `flutter test test/comfyui_workflows_screen_test.dart --reporter expanded`
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`

From repository root:
- `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD`

Do not infer a PASS from the preceding 10-test run; this new video regression is a separate, unvalidated test increment. It validates only widget-level client ownership/close invocation, not live Backend/ASGI disconnect propagation or ComfyUI runtime cancellation.

## 2026-12-14 — ComfyUI screen-owned execution and asset HTTP lifecycle (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local validation from `desktop/` on the current working tree:
- `flutter test test/comfyui_workflows_screen_test.dart --reporter expanded` — **10 tests, all passed**. Coverage includes active asset-download HTTP client closure on screen disposal and active workflow-execution HTTP client closure on screen disposal.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **PASS**, `No issues found!`.
- From repository root, `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — completed without diagnostics.

The asset lifecycle implementation commit is `42bf4f79186cc05d6d072cdd20f0050c49beff0f`; the asset-disposal regression commit is `cea72f5f0756b193975e5dec3f5f14d647650936`. The execution-client disposal regression and its earlier auth/test-harness corrections remain in the history below. The exact local HEAD SHA was not included in the developer report; evidence is therefore recorded as developer-reported for the supplied working tree, not attributed to a guessed revision.

Accepted scope: the default native output asset loader reuses the screen-owned HTTP client, and the widget test verifies that disposing the screen closes that client while an asset GET is pending. The same screen-owned client also backs the default workflow POST, whose disposal regression is included in the 10-test run. This does not establish a live socket disconnect through the actual Backend/ASGI stack, ComfyUI child-task cancellation under a real inference, model-backed image/video inference, or model-family compatibility. The asset-disposal widget regression currently exercises the image asset route; video asset disposal remains a candidate for additional direct screen-level regression coverage.

## 2026-12-14 — Bind native ComfyUI asset downloads to the screen-owned HTTP client (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Inspection after accepting screen execution-client disposal found that the default `_OutputAsset` loader called `ComfyUIWorkflowService.getAssetBytes` without a client. That service therefore created an independent HTTP client, which was not closed when the owning screen was disposed. The screen now routes default image/video asset retrieval through its existing screen-owned `_executionClient`; injected asset loaders remain supported for tests/custom composition. Added a widget regression that holds the asset GET response open, disposes the screen and asserts that the same tracked client is closed. Source commit: `42bf4f79186cc05d6d072cdd20f0050c49beff0f`; regression commit: `cea72f5f0756b193975e5dec3f5f14d647650936`. Focused Flutter test, targeted analyze and root diff-check are pending; no PASS is claimed for this increment.

## 2026-12-14 — Desktop ComfyUI screen-disposal regression (LOCAL VALIDATION PASS)

Developer-reported validation on the post-cleanup revision: from `desktop/`, `flutter test test/comfyui_workflows_screen_test.dart --reporter expanded` passed all 9 tests, including `closes the active workflow HTTP client when the screen is disposed`; `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` reported `No issues found`; from repository root, `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` produced no diagnostics. This closes the focused Desktop widget/analyzer validation gate for screen-owned HTTP client disposal. It does not prove a live Backend disconnect-to-ComfyUI cancellation or model-backed inference. Earlier failed reruns remain below as historical evidence.

## 2026-12-14 — Desktop ComfyUI screen-disposal regression (WIDGET PASS; ANALYZER CLEANUP PENDING)

Developer-reported local validation on the pre-cleanup test revision: `flutter test test/comfyui_workflows_screen_test.dart --reporter expanded` passed all 9 tests, including `closes the active workflow HTTP client when the screen is disposed`; `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` produced no diagnostics. Targeted `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` exited with one info-level `unnecessary_import` finding for `dart:typed_data` at test line 3. Removed that redundant import in `e2a059d66ffadff4cb53d339f8a1eae8255ed45e`. Re-run of the focused Flutter test, targeted analyzer and root diff-check on the post-cleanup revision is pending; analyzer cleanliness is not yet claimed. Historical timeout evidence above is retained.

## 2026-12-14 — Batch G Desktop disposal regression: request blocked before MockClient (REVALIDATION PENDING)

Developer's fourth local run:
- Focused Flutter suite: **FAIL**, eight tests passed and the disposal regression failed with `TimeoutException after 5 seconds` at the request-start wait (test line 417).
- Targeted `flutter analyze`: **PASS**, no issues.
- Root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD`: **PASS**, no diagnostics.

The disposal test already supplied `ensureConversation`; the earlier diagnosis that this callback was missing was incorrect. Inspection of the actual Desktop request path found the real missing precondition: `ComfyUIWorkflowService.executeWorkflow` evaluates `LocalBackendAuth.headers()` before calling `requestClient.post`. That method throws `StateError('Local Desktop authentication is not initialized.')` when the test has not initialized the native-host token. Consequently, the injected MockClient handler is never entered and `started` is never completed.

Test commit `2c7b955e107ac761905fd6f2327201d4f0492d4b` now mocks the backend-supervisor MethodChannel token response and calls `LocalBackendAuth.initialize()` before starting the workflow. This supplies the same authentication prerequisite expected from the desktop host and allows the test to exercise the intended HTTP client lifecycle. This is a test-fixture correction only; Flutter rerun remains pending and no disposal PASS is claimed.

**Status: PENDING local rerun.** Previous timeout failures and the analyzer/diff-check evidence above are retained.

## 2026-12-14 — Batch G Desktop disposal regression: third timeout and ineffective fake-time bound (REVALIDATION PENDING)

Developer's third local rerun:
- `flutter test test/comfyui_workflows_screen_test.dart` — **FAIL**: the disposal regression again timed out after 10 minutes.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen.dart` — **PASS**, no issues found.

The prior correction wrapped `started.future` in `Future.timeout(5s)`, but the widget test awaited that future while running under Flutter's fake-async test clock. Because the test did not advance that clock while awaiting, the five-second timer did not provide a real-time bound; the outer ten-minute test watchdog remained the observed timeout. This explains why the intended diagnostic timeout did not fire, but does not yet establish why the mock request-start signal was not completed.

Test commit `de58577f482512c4b41d437eb629a000cb5c447d` moves the bounded wait into `tester.runAsync`, so the five-second diagnostic uses real time rather than the paused fake clock. This is a test-harness correction only. The next local rerun must determine whether the HTTP request actually starts; no disposal assertion PASS or runtime cancellation claim is made.

**Status: PENDING local rerun.** The three timeout failures are retained as historical evidence. Analyzer passed for the latest user-reported run; no new diff-check result was supplied.

## 2026-12-14 — Batch G Desktop disposal regression: second timeout and scroll-target correction (REVALIDATION PENDING)

Developer's second local rerun:
- `flutter test test/comfyui_workflows_screen_test.dart` — **FAIL**: disposal regression again timed out after 10 minutes.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **PASS**, no issues.
- `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — completed without diagnostics.

The first synchronization fix removed the indeterminate-animation `pumpAndSettle()` wait from the execution-pending portion, but the next run still blocked waiting for the request-start completer. Inspection found the test scrolled the output-node field into view and then tapped the Execute finder without first bringing that button into the viewport. The pointer could therefore miss the off-screen action; the unbounded `started.future` then waited indefinitely. This is the identified test-harness risk; local rerun is required to confirm the correction.

Test commit `6eccc34047b33b835f653a94662a1ec5cf29a0e7` now explicitly ensures the Execute button is visible, settles the scroll before interaction, asserts the button is enabled, and bounds the request-start wait to five seconds so a missed action fails promptly instead of consuming the ten-minute test timeout.

**Status: PENDING local rerun.** The two previous timeout failures remain historical evidence. Analyzer and diff-check passed on the pre-correction revision only; no Flutter test PASS is claimed.

## 2026-12-14 — Batch G Desktop disposal regression: test synchronization timeout diagnosed and corrected (REVALIDATION PENDING)

Developer rerun after the Dart annotation correction:
- `flutter test test/comfyui_workflows_screen_test.dart` — **FAIL**: the new disposal regression timed out after 10 minutes.
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart` — **PASS**, no issues.
- `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — completed without diagnostics.

Code inspection identified the test deadlock: the regression called the shared `tapVisible()` helper, which invokes `pumpAndSettle()` after tapping Execute. The test deliberately holds the HTTP response open until after screen disposal, while the executing screen displays an indeterminate progress indicator. Therefore the animation never settles and the test never reaches its disposal assertion. This is a test synchronization defect, not evidence that client disposal failed.

Corrected the regression to tap Execute and perform one frame pump, await the request-start completer, dispose the screen, assert the injected client was closed, and only then complete the held response. Test correction commit: `5b390f0eea7ece2961157e74e26a943667c8308c`.

**Status: PENDING local rerun.** The corrected Flutter test has not yet been executed. The previous timeout remains historical failure evidence; no Flutter test PASS is claimed.

## 2026-12-14 — Batch G Desktop disposal regression: malformed annotation found and corrected (REVALIDATION PENDING)

Developer-reported validation on the preceding Desktop source revision failed before test execution. `flutter test test/comfyui_workflows_screen_test.dart` could not compile `desktop/lib/screens/comfyui_workflows_screen.dart`: the source contained the literal malformed token `undefined  @override` at line 95. The compiler consequently treated the widget class as having a non-final field and rejected its const constructor; analyzer reported the same parse/type cascade. The developer-reported `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` completed without diagnostics; this does not validate Dart syntax.

The malformed token was replaced with the intended `@override` annotation in commit `9b0f90ead9c5e7d55eae39982a29cb156356d2af`. The Flutter test and analyzer have **not yet been rerun**; status remains **PENDING**.

## 2026-12-14 — Batch G Desktop ComfyUI request lifecycle on screen disposal (FLUTTER VALIDATION PENDING)

Source commits: `88bc8b2458998ab25a9a4f40e6862366856641f0` (screen-owned execution HTTP client and disposal cleanup), `c2162c8a19275ecc258692e8db844c7cd2d87b42` (widget regression), and `31a6d01a6e8ad10c2efcdd969cb640a12f651140` (import ordering follow-up).

The default Desktop execution path now supplies a screen-owned HTTP client to `ComfyUIWorkflowService.executeWorkflow()`; widget disposal closes the client. The new widget regression injects a tracking client, starts a real service request through the HTTP mock, disposes the screen and asserts the client was closed. This tests client ownership/close invocation, not a live socket disconnect or ComfyUI runtime cancellation.

Required developer-local validation from `desktop/`:
- `flutter test test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`

From repository root:
- `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD`

**Status: PENDING.** No Flutter test or analyzer PASS is claimed.

## 2026-12-14 — Batch G native ComfyUI API task cancellation (DEVELOPER LOCAL VALIDATION PASS)

Source commits: `37b08b13c99f3a83f2aa6d4012d9d735583c7e2f`, `25bf46e4beae79b27f4fe185aded5c426745c21b`, `c2066ed9031bf91d17ddcf75ae0e82fd1036c15d`, and corrected regression fixture `6bb5691db92a2e4a9efdcc693b09ba83bff05ecd`.

Developer-reported local validation:
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **15 tests, OK**.
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **238 tests, OK**.
- `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed!**
- `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- From repository root, `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — completed without diagnostics.

The developer's output is the validation evidence; it was not independently executed by the assistant. The earlier synchronous-test-fixture SyntaxError remains recorded below as historical FAIL evidence; the corrected revision passed the rerun. Accepted scope is API request-task cancellation propagation, child-task cleanup and terminal progress state. This does not qualify live ComfyUI execution, model-backed inference, Image/Video model-family support, or runtime security isolation.

### Historical failure — cancellation regression fixture syntax error (CORRECTED)

The initial regression revision placed `await` inside a synchronous unittest method. Focused and wildcard discovery failed to import that test module; 224 other discovered tests ran, but the wildcard suite failed overall. Ruff reported `PLE1142`, compileall reported the same syntax error, and diff-check was clean. Commit `6bb5691db92a2e4a9efdcc693b09ba83bff05ecd` corrected the fixture by executing its async scenario with `asyncio.run()`. The corrected revision passed the validation listed above.

## 2026-12-13 — ADR-147 Trusted Local Custom Node opt-in (ACCEPTED — DEVELOPER LOCAL VALIDATION PASSED)

Source commits:
- d77101208c0417953f7ea02c7f59c89877b36d66 — launch plan allows explicit Trusted Local Custom Node loading.
- 18b92d492724f4dfa2c1c1366637db19d43a4586 — launch identity no longer requires MYAGENT package IDs solely for user-installed Nodes.
- 785acfbfb312214d8af1e0bcf24afa74292ee913 — Trusted Local host capability and attestation reflect the explicit option.
- 1b15bb529c1cc9ac04931af2344fb2affec35a13 — local composition builder exposes enable_custom_nodes.
- fc63cb72600056cf64bab234021189873da2488e — Backend composition hook exposes the option.
- 12b8c94f0a7324b77e4b71f5947e52fbe450a7a0 — launch-plan regression coverage.
- 8445ba1fe07b414b5058410f1f94855bed23a7a6 — local-host capability/attestation regression coverage.

Developer-local validation was reported and passed from `backend/`:
- `python -m unittest discover -s tests -p 'test_comfyui_process_launch_plan.py'` — 6 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_local_process_host.py'` — 8 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_process_supervisor.py'` — 15 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — 201 tests, OK.
- `ruff check agent/inference/comfyui_process_launch_plan.py agent/inference/comfyui_process_supervisor.py agent/inference/comfyui_local_process_host.py agent/inference/comfyui_local_video_composition.py tests/test_comfyui_process_launch_plan.py tests/test_comfyui_local_process_host.py main.py` — All checks passed.
- `python -m compileall -q agent/inference/comfyui_process_launch_plan.py agent/inference/comfyui_process_supervisor.py agent/inference/comfyui_local_process_host.py agent/inference/comfyui_local_video_composition.py tests/test_comfyui_process_launch_plan.py tests/test_comfyui_local_process_host.py main.py` — completed without diagnostics.
- Repository root: `git diff --check a42dacf09e07ed83e96ba59e638ea4d3881158f9..HEAD` — completed without diagnostics.

Total: 230 successful test executions across the four reported unittest commands; the three focused suites are also included in the 201-test wildcard suite, so this is not 230 distinct test cases. Evidence is developer-reported and was not independently executed by the assistant. The local HEAD SHA was not included in the report. The source increment does not provide OS sandboxing, network-egress denial or filesystem confinement. The existing app-owned workflow-template gate and T2V-only Product API remain open migration work.

## 2026-12-13 — Batch G / ADR-144 workflow-catalog ownership gate (ACCEPTED — DEVELOPER LOCAL VALIDATION PASSED)

Source commit: `a63d82196809be689a36815c183c2ab2a0e2c03b` — `feat(comfyui): bind workflow templates to release composition`.

Developer-reported local commands, executed from `backend/`:
- `python -m unittest discover -s tests -p 'test_main_lifespan.py'` — 9 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — 201 tests, OK.
- `ruff check main.py tests/test_main_lifespan.py` — All checks passed.
- `python -m compileall -q main.py tests/test_main_lifespan.py` — completed without diagnostics.
- Repository-root `git diff --check aca59e8ea438ff2503ed89bdf610b25986de7a9c..HEAD` — completed without diagnostics.

Total: 210 successful test executions across the two reported unittest suites. Runtime Extension state-store and Managed Runtime release-composition warning messages appeared during lifecycle tests; the lifecycle unittest process exited successfully. Evidence is developer-reported and was not independently executed by the assistant. The exact local HEAD SHA was not included in the report.

Accepted scope: the workflow-template catalog is now an explicit application composition dependency, registered once before the execution lifecycle starts. Both ComfyUI composition paths require the exact same registered catalog object; a missing or different catalog fails closed before composition/build. Regression coverage verifies single/pre-start registration and rejection of an unregistered catalog.

This does not establish a populated production Release-owned catalog, actual Runtime activation/registration, managed model/artifact inventory, model-backed inference, or native OS isolation. Those ADR-144 requirements remain open and fail-closed.

## 2026-12-13 — Batch G / ADR-144 workflow-template admission gate (ACCEPTED — DEVELOPER LOCAL VALIDATION PASSED)

Source under validation: `dec3aceeb31bd36918ce275b0c63f45f648b5e2b` (includes the workflow-template catalog gate and its Ruff SIM117 correction).

Developer-reported local commands, executed from `backend/`:
- `python -m unittest discover -s tests -p 'test_main_lifespan.py'` — 7 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — 201 tests, OK.
- `ruff check main.py tests/test_main_lifespan.py` — All checks passed.
- `python -m compileall -q main.py tests/test_main_lifespan.py` — completed without diagnostics.
- `git diff --check 6ad394953e88c2b06c6d64dbdc36d88606f0fce8..HEAD` — completed without diagnostics.

Total: 208 successful test executions across the two reported unittest suites. Runtime Extension state-store and Managed Runtime release-composition warnings appeared during lifecycle tests; unittest exited successfully. Evidence is developer-reported and was not independently executed by the assistant.

Accepted scope: ComfyUI Product Composition now fails closed unless a valid workflow-template catalog contains a `video` / `text_to_video` template and its required node-package closure resolves. Regression coverage verifies rejection when the workflow-template catalog is empty. This acceptance does not qualify populated production catalogs, real Runtime registration, managed model/artifact inventory, model-backed inference, or native OS isolation; those remain outstanding and fail-closed.

## 2026-12-13 — Batch G / ADR-144 ComfyUI Product Integration (ACCEPTED — DEVELOPER LOCAL VALIDATION PASSED)

Validated by the developer locally from `backend/` on the Batch G source at `9ac492007f2288942e94f4867c324c86200a6a01` (the developer's `git diff --check 22f4fdf34da0b1a1fdd6aef248b77a70941db1a8..HEAD` completed without diagnostics):

- `python -m unittest discover -s tests -p 'test_main_lifespan.py'` — 6 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_video_api.py'` — 3 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — 201 tests, OK.
- `ruff check main.py tests/test_main_lifespan.py` — All checks passed.
- `python -m compileall -q main.py tests/test_main_lifespan.py` — completed without diagnostics.
- `git diff --check 22f4fdf34da0b1a1fdd6aef248b77a70941db1a8..HEAD` — completed without diagnostics.

Total: 210 tests passed across the three reported unittest suites. The startup warning/log messages about Runtime Extension state and Managed Runtime release composition were present, but the relevant unittest process exited successfully. This validation is developer-reported; it was not independently run by the assistant.

Acceptance scope: the Batch G ComfyUI product-composition integrity increment is accepted. This does not claim that the broader ADR-144 product is production-complete: real Runtime configuration/registration, populated model and artifact inventory, versioned workflow/template and node-package catalogs, actual model-backed inference, and native OS isolation remain separate work and must remain fail-closed until implemented and validated.
## 2026-12-13 — Batch G / ADR-144 ComfyUI Product Integration (ACCEPTED — DEVELOPER LOCAL VALIDATION PASSED)

Source changes:
- `backend/main.py` requires both the release-owned ComfyUI request factory and readiness resolver in each ComfyUI Driver composition hook.
- Callback state is published only after the single video registry accepts the Driver.
- The generic `register_video_generation_driver()` hook rejects the ComfyUI Driver ID, preventing bypass of the complete product composition.
- `backend/tests/test_main_lifespan.py` adds regressions for missing callback rejection, successful paired registration, and generic-hook bypass rejection.

Required developer-local commands (from `backend/`):
- `python -m unittest discover -s tests -p 'test_main_lifespan.py'`
- `python -m unittest discover -s tests -p 'test_comfyui_video_api.py'`
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'`
- `ruff check main.py tests/test_main_lifespan.py`
- `python -m compileall -q main.py tests/test_main_lifespan.py`
- repository-root `git diff --check <previous-main>..HEAD`

No local test, Ruff, compileall or diff-check PASS is claimed. This batch closes only the product-composition integrity gap. Production Runtime/catalog records, actual model-backed inference and Trusted Local OS isolation remain outside this source increment.
## 2026-12-13 — Batch F CogVideoX endpoint contract correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The dedicated `/generate/cogvideox` route now treats text-to-video as an endpoint-owned contract instead of reading a nonexistent `mode` attribute from `GenerateCogVideoXPayload`. The request schema remains strict and does not accept a caller-supplied mode; frame-sequence validation remains before provider lookup. Added a regression assertion that the dedicated payload has no mode field. Also corrected the identified import-order violations in the API and ComfyUI bridge source.

The canonical ComfyUI inventory revision-projection failure has **not** been changed in this increment: the checked-in normalizer and projection currently appear to preserve the Hugging Face revision, so its reported local mismatch still requires a reproducible local trace before a safe source correction can be made. Do not mark Batch F accepted. Developer-local tests, Ruff, compileall and diff-check remain pending.

## 2026-12-13 — Trusted Local Host repeated developer validation FAIL; fixture correction applied

The developer reran the commands after the earlier fixture correction commit and reported the same two COMFYUI_PROCESS_LAUNCH_SPEC_INVALID errors. Inspection of the exact main test file showed that the previous correction had not changed either executable=Path(sys.executable) fixture, and the test import ordering and nested context managers also remained unchanged. The earlier commit therefore did not fix the reported issues; its claimed fixture/lint correction was ineffective.

Follow-up source commit f5a6befe5edf94ce02a99c8cab18695e3249160b now changes both fixtures to Path(sys.executable).resolve(), sorts the test imports and combines the readiness test context managers. This correction has not yet been developer-validated. The last reported run remains 192 tests with 2 errors, 15 process-supervisor tests passing, and Ruff reporting I001 and SIM117. Do not treat the Host tests, full ComfyUI suite, or local Host execution as passing until the commands are rerun and clean.

## 2026-12-13 — ADR-144 Driver composition developer-local validation PASS

Developer-reported macOS local validation against the composition increment:
- `test_comfyui_video_driver_composition.py` — **5 tests passed**.
- `test_comfyui_video_driver.py` — **8 tests passed**.
- `test_comfyui_process_supervisor.py` — **15 tests passed**.
- All ComfyUI tests — **187 tests passed**.
- Targeted Ruff for the composition, supervisor, composition tests and `backend/main.py` — **All checks passed** on the follow-up run after the import-order correction.
- Targeted `compileall` and repository-root `git diff --check` — completed without reported errors.

This accepts the Backend Driver-composition integration and its reported Python regression/lint checks. The test commands were developer-run; no independent execution by the implementation environment is claimed. Native XPC process launch remains unavailable, production template/node-package catalogs are not populated, and model-backed ComfyUI inference remains unavailable. This PASS does not qualify production ComfyUI generation or OS isolation.



## 2026-12-13 — ADR-144 ComfyUI video Driver production composition seam (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the Backend composition object, exact process-supervisor ownership binding, Runtime launch identity checks, loopback endpoint attestation check, opt-in `main.py` registration hook and shutdown cleanup. Added focused composition regressions for successful exact binding, Runtime fingerprint drift, endpoint mismatch cleanup, ownership-check mismatch and missing Trusted Local capability.

Developer-local validation has not yet been run for this increment. Required commands from `backend/`:
- `python -m unittest discover -s tests -p 'test_comfyui_video_driver_composition.py'`
- `python -m unittest discover -s tests -p 'test_comfyui_video_driver.py'`
- `python -m unittest discover -s tests -p 'test_comfyui_process_supervisor.py'`
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'`
- `ruff check agent/inference/comfyui_video_driver_composition.py agent/inference/comfyui_process_supervisor.py tests/test_comfyui_video_driver_composition.py main.py`
- `python -m compileall -q agent/inference/comfyui_video_driver_composition.py agent/inference/comfyui_process_supervisor.py tests/test_comfyui_video_driver_composition.py main.py`
- repository-root `git diff --check c614a905a7406571519b3eb500ae2dcaa0fb789..HEAD`

No local PASS is claimed. The native XPC Host still has no usable process-launch capability, production template/node-package catalogs are not populated, and model-backed ComfyUI inference remains unavailable.

## 2026-12-13 — Batch F ADR-144 universal ComfyUI video Driver local validation PASS

Developer-reported macOS local validation for the ADR-144 universal ComfyUI video Driver source:
- `python -m unittest discover -s tests -p 'test_comfyui_video_driver.py'` — **8 tests passed**.
- `python -m unittest discover -s tests -p 'test_video_generation_execution_contract.py'` — **13 tests passed**.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **182 tests passed**.
- Targeted Ruff for `agent/inference/comfyui_video_driver.py`, `agent/inference/video_generation_execution_contract.py` and `tests/test_comfyui_video_driver.py` — **All checks passed**.
- Targeted `python -m compileall -q` for the same three files — no diagnostics.
- Repository-root `git diff --check` — no diagnostics.

The three reported test commands total **203 successful test executions** (the ComfyUI suite includes the focused Driver tests, so this is not 203 distinct test cases). This accepts the Backend universal Driver, wildcard family-neutral descriptor matching and exact Runtime identity binding regression slice under the reported local checks. The shell emitted `zsh: command not found: #` for pasted comment lines; these are command-entry noise, not failures in the listed checks. The report did not include the tested local Git HEAD, so no tested commit SHA is asserted. Production ComfyUI process launch, production Driver registration, populated trusted template/node-package catalogs and model-backed inference remain unqualified.

## 2026-12-13 — Batch F managed data-root process identity (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the required ComfyUI managed data root to the process launch specification, validated the models/input/output directory namespaces, and included the root path in the filesystem-scope fingerprint. Added supervisor regressions for missing namespaces and data-root fingerprint drift. Developer-local focused tests, Ruff, compileall and root diff-check are pending; no PASS is claimed. No process host or ComfyUI execution is enabled.

## 2026-12-13 — Batch F managed-model error classification correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-local validation exposed a regression where unsupported model_category values were incorrectly reported as COMFYUI_MODEL_CAPABILITY_INVALID. Source correction restores COMFYUI_MODEL_CATEGORY_UNSUPPORTED for model category errors and reserves COMFYUI_MODEL_CAPABILITY_INVALID for malformed/incomplete architecture + artifact-format metadata. Added targeted regression cases. Focused ComfyUI tests, Ruff, compileall and root diff-check are pending; no PASS is claimed.

## 2026-12-13 — Batch F model-inventory-backed workflow dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source increment adds paired model_architecture/artifact_format fields to managed model artifact records and includes them in the resolved reference fingerprint. The workflow execution service offers execute_compatible(), resolving one exact application-owned template from managed model metadata + task + mode, verifying the primary model reference is embedded in the application-owned template graph, then reusing package verification, node schema, artifact digest, compiler, bounded execution and output inspection. Focused tests cover exact dispatch, missing capability metadata, model/template binding mismatch and non-model metadata rejection. Production model metadata/templates, process host, API/Driver wiring and model-backed inference are not included. Local focused tests, Ruff, compileall and root diff-check are pending.

## 2026-12-13 — Batch F explicit Trusted Local supervisor mode (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The ComfyUI process launch specification and supervisor now distinguish the default strict `sandboxed` mode from opt-in `trusted_local`. The latter requires a separate host capability and its attestation must explicitly report `network_egress_denied=false`, `filesystem_scope_enforced=false`, and `sandbox_profile_id=trusted-local-no-sandbox`; it is not accepted as sandbox evidence. Regression tests cover opt-in and rejection without host capability. No production process host or app wiring is included. Local focused tests, Ruff, compileall and root diff-check are pending.

## 2026-12-13 — Batch F universal ComfyUI template capability resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source-only increment: ComfyUIWorkflowTemplate now carries exact model_architectures, artifact_formats and modes declarations. ComfyUIWorkflowTemplateCatalog.resolve_compatible() resolves a single exact template by task, trusted model architecture, artifact format and mode; no match and ambiguous matches fail closed. Compatibility declarations are covered by the template fingerprint. Focused tests cover exact match, unsupported architecture, ambiguity and fingerprint drift.

No Python tests, Ruff, compileall or repository-root diff-check were run in the implementation environment. Developer-local validation is pending. No production template/package records, ComfyUI Runtime host, API/Driver registration or model-backed image/video inference are claimed.

## 2026-12-12 — Batch F dedicated ComfyUI XPC service scaffold (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Source-only increment on main: added a separate ComfyUIHostService XPC target, bounded request/capability protocol, Team-ID + bundle-ID peer signing requirements, fail-closed service implementation, Runner XPC client and four protocol regressions. The service has App Sandbox only and deliberately refuses all lifecycle operations; no process launch or capability is enabled.

No local macOS Xcode build, XCTest, signed Release build or adversarial sandbox/network/filesystem test was run by the implementation environment. Validation status: PENDING. Do not treat GitHub Actions as local acceptance evidence.

## 2026-12-12 — Batch F ComfyUI native-host boundary audit (NO EXECUTION ENABLED)

Inspected the existing macOS Offline Runtime XPC Service/Worker and excluded it from reuse as the ComfyUI process host. Its fixed command allowlist is limited to Python environment creation, verified wheel installation and environment validation; Release/Profile disables Worker command execution; and its current entitlements/staging store do not prove a ComfyUI local server channel or exact Runtime/node/model filesystem scope. Decision: build a separate ComfyUI-specific XPC target and require signed Release plus adversarial macOS evidence for helper identity, inherited child sandbox, network-egress denial, exact filesystem scope, process-incarnation attestation, cancellation and orphan reaping. No native host or Driver implementation is claimed by this audit. No tests were run for this documentation-only increment. Details: docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md §11.7.

## 2026-12-12 — Batch F ComfyUI node package acquisition/publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added UMRP-consented node-package acquisition and immutable publication source. Focused validation commands are pending; no PASS is claimed. The code only publishes inert package files and does not import or execute Custom Nodes.


undefined

## 2026-12-12 — Batch F ComfyUI package acquisition/UMRP binding local validation checkpoint

Developer-local macOS validation reported for the pre-style-fix source: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **122 tests passed**; `python -m compileall -q agent/inference/comfyui_package_installer.py agent/inference/comfyui_umrp_binding.py` — no diagnostics. Ruff identified one I001 import-order issue in `tests/test_comfyui_umrp_binding.py`; root `git diff --check` identified two trailing-whitespace lines in the Batch F package-installer history document. Those style-only findings are corrected in the follow-up source commit. The 122-test result predates that formatting-only correction; post-correction Ruff, focused tests and root diff-check are pending developer rerun. Package acquisition remains inert-file-only; no Custom Node execution, Helper/XPC isolation, public API operation integration or production image/video Driver support is claimed.

## 2026-12-12 — Batch F ComfyUI package acquisition local validation PASS

Developer-local macOS validation on source HEAD `56b83a6fe60d67bf57373846543ab105108912b5`: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **122 tests passed**; targeted Ruff — **All checks passed**; targeted compileall — no diagnostics; root `git diff --check 4f7937ad87af4b5bda56f51f84b63324eebec5cf..HEAD` — no diagnostics. This accepts the focused package acquisition, UMRP binding and associated regression source slice only. It does not enable Custom Node execution, Helper/XPC isolation, public API operation integration or production image/video model-family Drivers.

## 2026-12-12 — Batch F ComfyUI UMRP API/operation integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a strict ComfyUI node-package review route using only Runtime version and app-owned package root IDs. Backend resolves the signed Runtime candidate and recursive node package plan, retains review context server-side, revalidates at decision time, and routes approved publication through the existing one-use Runtime consent store and durable Runtime install operation manager. A trusted catalog registration hook is exposed; no production catalog is populated, so the route fails closed by default. Added service and API regression tests. Run focused ComfyUI tests plus `test_runtime_consent_api.py`, targeted Ruff/compileall and root diff-check on the current HEAD before accepting this increment. No Custom Node execution or production image/video Driver support is enabled.


## 2026-12-12 — Batch F ComfyUI process-supervisor boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the Backend supervisor state machine and fake-host regressions. It requires a verified native host with process sandboxing, denied network egress and exact filesystem-scope enforcement; it binds process incarnation, loopback endpoint and exact Runtime/node-set identities. There is no Backend subprocess fallback. The fake-host tests validate Backend orchestration only, not OS isolation. Native macOS XPC implementation and local validation remain pending.


### Follow-up correction — supervisor ownership recovery and lint

The first developer-local validation exposed a fake-host regression: the fixture kept its ownership flag false after a replacement launch, causing the supervisor to correctly fail closed on the new process. The fixture now models a successful new launch by restoring ownership. The supervisor now treats expected native-host transport/runtime errors during ownership checks as loss of ownership, without broad bare exception catches. The filesystem-scope fingerprint also includes the exact executable path. Re-run of the focused tests/Ruff/compileall/diff-check is pending; no PASS is claimed.


## 2026-12-12 — Batch F ComfyUI process-supervisor focused validation PASS

Developer-reported macOS validation on source HEAD `2d44c56279bb3eb05c58671dd3c9f235bc207f58`: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **139 tests passed**; targeted Ruff for `agent/inference/comfyui_process_supervisor.py` and `tests/test_comfyui_process_supervisor.py` — **All checks passed**; targeted compileall — no diagnostics. This accepts the Backend supervisor and its fake-host orchestration regression slice only. The repository-root diff-check was not included in this latest report. Native macOS Helper/XPC isolation, real process ownership attestation, production Runtime qualification, trusted node/template catalogs and production image/video Drivers remain unimplemented; no Custom Node execution or production ComfyUI image/video capability is enabled.

Source commit: `560fddf3c048cf139f3cf15f78ddd91c8b747e48`.


## 2026-12-12 — Batch F ComfyUI common video-output inspection integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The model-family-neutral `ComfyUIWorkflowExecutionService` now runs every returned video artifact through the existing `inspect_video_output()` contract before returning a successful workflow result. Inspection runs off the asyncio event loop, sequentially to bound CPU/memory pressure, and the total video-artifact batch is capped at 512 MiB. The immutable result carries typed container, codec, dimensions, frame count, FPS, duration and inspection-depth evidence. Unsupported/malformed formats (including WebM, which the common inspector does not support) fail closed; this does not register a Driver or change `VIDEO_DRIVER_NOT_REGISTERED`.

Source commit: `0a90cedf4df8c9cb7b4fd1613fbaddefb4219d1c`. Added focused regressions for valid MP4 inspection and rejection of unsupported WebM. Developer-local ComfyUI tests, Ruff, compileall and root diff-check are pending; no PASS is claimed. This increment does not establish a ComfyUI Runtime, process host, production workflow/template catalog, model-backed video generation or visual-quality acceptance.


### Follow-up test-fixture correction — ComfyUI video inspection

Corrected the MP4/WebM test fixture byte escapes in `backend/tests/test_comfyui_workflow_execution.py` so the synthetic media contains actual binary signatures and box payload bytes rather than literal backslash sequences. Test source correction commit: `6886f9c7917cb958e8bc8c701418f5caa54098a4`. This is a fixture-only correction; local test execution remains pending and no validation PASS is claimed.


## 2026-12-12 — Batch F ComfyUI video inspection local validation report (PARTIAL; Ruff correction committed)

Developer-reported local validation after updating to source HEAD `3372d122d4f329cb4bdc785632b53e59c6c7fb41`: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **141 tests passed**; targeted `python -m compileall -q agent/inference/comfyui_workflow_execution.py tests/test_comfyui_workflow_execution.py` — no diagnostics; repository-root `git diff --check bd6999a505437e44beff5b8f5d64d063b5530710..HEAD` — no diagnostics. Targeted Ruff found two `I001` import-formatting findings in the workflow execution module and its test module. Both are corrected in the follow-up source commit. Post-correction Ruff and focused regression rerun remain pending; this is not a full validation PASS. The developer working tree also contains unrelated runtime data/artifacts under `backend/data/`, `backend/artifacts/` and `data/`; these were not modified or included.


## 2026-12-12 — Batch F ComfyUI video inspection local validation PASS

Developer-reported local validation after updating to commit e7cfad9fbca423271efc5a7e07a710f21f137fdd:
- python -m unittest discover -s tests -p 'test_comfyui_*.py' — 141 tests passed.
- ruff check agent/inference/comfyui_workflow_execution.py tests/test_comfyui_workflow_execution.py — All checks passed.
- python -m compileall -q agent/inference/comfyui_workflow_execution.py tests/test_comfyui_workflow_execution.py — no diagnostics.
- git diff --check bd6999a505437e44beff5b8f5d64d063b5530710..HEAD — no diagnostics.

This accepts the workflow-boundary common video inspection integration and its lint correction only. It does not qualify a ComfyUI Runtime/process host, production package/template/model catalog, MP4 decoded-frame inspection, model-backed generation, visual quality or image/video Driver registration. VIDEO_DRIVER_NOT_REGISTERED remains unchanged.


## 2026-12-12 — Batch F ComfyUI video-inspection evidence consistency (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commit: c4731c80aff6f86e9de9246a29f60f1217df9bf7.

Hardened ComfyUIVideoOutputInspection so metadata cannot combine incompatible container/media/extension/codec values or claim decoded frames when the selected parser did not decode them. MP4 is explicitly metadata/timing-only; AVI decoded evidence is restricted to the existing bounded MJPEG/JPEG path. FPS, duration and frame count must be consistent; malformed mappings and invalid codec/numeric values fail closed. Added three focused regression tests. Developer-local focused tests, Ruff, compileall and root diff-check are pending. This does not register a ComfyUI image/video Driver or enable Custom Node execution.


## 2026-12-12 — Batch F video-inspection evidence consistency validation PASS

Developer-reported macOS local validation after fast-forward to main commit 7d7bc2b5b5bd8797010919814c563ef8e398c181:
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **144 tests passed**.
- `ruff check agent/inference/comfyui_workflow_execution.py tests/test_comfyui_workflow_execution.py` — **All checks passed**.
- `python -m compileall -q agent/inference/comfyui_workflow_execution.py tests/test_comfyui_workflow_execution.py` — no diagnostics.
- `git diff --check e7cfad9fbca423271efc5a7e07a710f21f137fdd..HEAD` — no diagnostics.

This supersedes the pending-validation note for source commit c4731c80aff6f86e9de9246a29f60f1217df9bf7. The typed MP4/AVI evidence consistency increment and its three regression tests are accepted on the reported focused suite and quality checks. This is not a full production video capability qualification: no MP4 frame decoder, visual-quality gate, production ComfyUI Runtime/host, production catalog/templates or image/video Driver registration is established. UVG-08 remains blocked with `VIDEO_DRIVER_NOT_REGISTERED`.

## 2026-12-12 — Batch F native ComfyUI host network-isolation review (DOCUMENTATION DECISION; NO EXECUTION ENABLED)

Reviewed the current ComfyUI XPC service implementation, its App Sandbox-only entitlement file, Runner XPC client, target signing settings and existing protocol regression coverage. The service continues to return all host capabilities false and rejects launch/cancel/stop. The Xcode target disables injected base entitlements in Debug and Release.

Apple's current entitlement documentation confirms that network client/server permissions enable outgoing/incoming connection initiation; for TCP they do not restrict the subsequent data flow. This does not establish a loopback-only policy or deny direct network access from arbitrary Custom Node Python. The present helper therefore cannot be promoted to a ComfyUI HTTP process host by simply adding those entitlements.

No source code, Xcode project, entitlement or test was changed in this decision increment. No macOS build, XCTest, signed Release build, sandbox probe or adversarial test was run. This entry is a source/documentation review only; it is not validation evidence. Host launch remains disabled, Custom Node execution remains unavailable, and video readiness remains `VIDEO_DRIVER_NOT_REGISTERED`. Re-entry proof requirements: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.11.

## 2026-12-12 — Batch F macOS network-isolation architecture research (DOCUMENTATION ONLY)

Reviewed Apple's Network Extension deployment and entitlement documentation, App Sandbox inheritance/helper-tool documentation, NEFilterManager deployment restrictions, flow audit-token APIs, and aiohttp UnixSite support. Findings: macOS content filters require a System Extension and product-build NEFilterManager configurations are restricted to supervised devices; App Sandbox supports child inheritance with a constrained helper entitlement set; aiohttp supports Unix-domain HTTP serving. These references make an inherited-sandbox + private AF_UNIX control path a candidate for a test-only proof harness, not a qualified production architecture.

No source, entitlement, Xcode target or test code changed. No local macOS/Xcode build, signed Release test, sandbox syscall probe or ComfyUI Runtime experiment was run. No AF_UNIX permission or TCP/UDP/DNS denial is claimed. Production host launch remains disabled, Custom Node execution remains unavailable and video readiness remains `VIDEO_DRIVER_NOT_REGISTERED`. Re-entry criteria are recorded in protocol §11.12.


## 2026-12-12 — ComfyUI isolation proof harness scope review (documentation-only)

Reviewed the current ComfyUI XPC service, versioned protocol/client, service entitlements, Info.plist, Xcode project target wiring and existing RunnerTests. The service has no network/App Group entitlement and all lifecycle operations remain fail-closed; existing XCTest coverage validates protocol/capability values but does not exercise a spawned child under the signed Release service sandbox. Refined the test-only proof-harness boundary and syscall/filesystem/lifecycle acceptance matrix in protocol §11.12.

No source, entitlement, Xcode target, or test code changed. No macOS/Xcode build, signed Release test, sandbox syscall probe, AF_UNIX experiment, filesystem adversarial test or ComfyUI Runtime experiment was run. No isolation capability is qualified; `VIDEO_DRIVER_NOT_REGISTERED` remains. This entry is a design/inspection record only, not a validation PASS.


## 2026-12-12 — ComfyUI isolation evidence gate source review (VALIDATION PENDING)

Added test-only evidence evaluator and focused XCTest class in `RunnerTests.swift`. It rejects identity/entitlement drift, missing or duplicate observations, ambiguous network failures and non-Darwin-denial errno values. It only validates a future evidence bundle's shape; it does not run syscalls or inspect the actual signed XPC/child entitlements.

No local Xcode build or XCTest command was run in this environment. No signed Release XPC launch, AF_UNIX experiment, network syscall probe, filesystem/bookmark adversarial test or child-process test was run. Source validation is pending developer execution. No host capability is qualified; `VIDEO_DRIVER_NOT_REGISTERED` remains.


## 2026-12-12 — Isolation evidence classifier hardening (VALIDATION PENDING)

The evaluator now rejects EPERM/EACCES unless the evidence also records an independently observed sandbox violation; service/child network client and server entitlement values are checked independently. This prevents ordinary permission errors from being treated as sandbox proof at the model level. No local XCTest/Xcode validation or OS probe was run.

## 2026-12-12 — ComfyUI isolation evidence evaluator XCTest validation PASS (EVIDENCE MODEL ONLY)

Developer-reported local Xcode test run on source HEAD `ee930f4733ec435a57ef491ae7b62d166ae1c230` completed with **TEST SUCCEEDED**. The `RunnerTests` suite passed, including the fail-closed ComfyUI host protocol/capability regressions, and all seven `ComfyUIIsolationEvidenceTests` passed. The latter cover complete candidate evidence shape, sandbox-violation attribution for EPERM/EACCES, missing/duplicate probes, positive-control and descriptor-audit outcomes, Release/identity/entitlement drift, and inconclusive timeout/refusal/unsupported outcomes.

The Xcode build-phase notes about scripts running on every build are informational configuration notices; they did not prevent the test run from succeeding. This validation accepts only compilation and XCTest behavior of the evidence-shape evaluator and existing fail-closed contracts. It does **not** show a signed Release XPC service launch, a child spawned under the actual production sandbox profile, syscall/audit capture, AF_UNIX success, TCP/UDP/DNS denial, filesystem/bookmark confinement, descriptor policy, cancellation or orphan reaping. No isolation capability is qualified; the ComfyUI host remains fail-closed, Custom Node execution remains disabled, and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-12 — ComfyUI isolation harness execution-path audit (BLOCKED; DOCUMENTATION ONLY)

Inspected the shared Runner scheme, RunnerTests host configuration, ComfyUIHostService target configurations, service source and XPC protocol on main `69f1c8d2894d13752552e1c3f8b02827ec604f94`. The shared TestAction selects Debug; RunnerTests is hosted by the Runner app; the ComfyUI XPC service has only Debug/Release configurations and no test-only probe entry point. Its production XPC interface exposes only capabilities and fail-closed launch/cancel/stop operations. The existing ComfyUIIsolationEvidenceTests remain a synthetic evidence-shape evaluator in RunnerTests.

This confirms the current test topology cannot execute probes inside the actual signed Release XPC service sandbox. No source, entitlement, Xcode project or test code was changed. No Xcode build, signed Release XPC launch, syscall, network, filesystem/bookmark, child-process or lifecycle probe was run. This is a source/project inspection result, not a validation PASS. The next gate is an auditable test-execution design that preserves the exact production sandbox and does not add a generally callable diagnostic production API or duplicate an unverified profile. Host capabilities remain fail-closed and `VIDEO_DRIVER_NOT_REGISTERED` remains.


## 2026-12-12 — Batch F XPC isolation harness execution-path design review (DESIGN ONLY)

Reviewed the existing ComfyUI XPC target, source protocol/service, production entitlement file, Info.plist, RunnerTests hosted-test configuration and shared Xcode scheme. Identified a candidate route that uses the same ComfyUIHostService target and Release configuration with the existing production entitlement file, while compile-gating a fixed test-only probe method out of the production archive. The test XPC service must execute probes; RunnerTests only orchestrates and evaluates evidence. The test service's signed effective entitlements, Team/bundle identity, designated requirement, XPC metadata and relevant build settings must be compared against a separately built production Release archive. The test executable is not byte-identical to production and is never shippable; only sandbox-profile/identity equivalence is claimed.

No source, Xcode project, scheme, build setting or entitlement changed. No Xcode build, signed service launch, sandbox syscall, AF_UNIX/network/filesystem/bookmark/child-process probe or cleanup test was run. This is a proposed execution path, not an implemented harness or validation PASS. The service remains fail-closed; Custom Node execution remains disabled; VIDEO_DRIVER_NOT_REGISTERED remains unchanged.


## 2026-12-12 — Batch F same-target Release XPC probe smoke slice (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a `COMFYUI_ISOLATION_PROBE`-gated method to the existing ComfyUIHostService XPC protocol/service and Runner client. The method takes no arguments, reports the service process PID and signed identifier/Team ID from Security.framework, and executes a fixed AF_UNIX socketpair byte round-trip inside the service. Added a dedicated Release test scheme and an orchestration script that builds/runs the test variant, builds a normal production Release archive without the compile condition, compares signed entitlements/designated requirement/Team+Bundle identity/XPC Info.plist fields, and rejects the test selector in the production service executable.

Validation status: **PENDING**. No local Xcode build, XPC service launch, XCTest execution, codesign comparison or macOS syscall was run in this increment. This is a source implementation only. It proves no network egress denial, filesystem/bookmark confinement, sandboxd violation attribution, child inheritance, descriptor policy, cancellation or orphan cleanup. The probe does not satisfy the existing complete isolation evidence evaluator. Production host capabilities remain false, Custom Nodes remain disabled and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 2026-12-12 — Release XPC comparison script hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Hardened the isolation-test orchestration script to compare the resolved Release service build settings that govern signing, entitlement path/injection, Team, Info.plist, bundle identity, deployment target and Swift version. Designated-requirement comparison now extracts only the requirement expression rather than path-bearing codesign display output. This is a source-only correction; the script has not been run on macOS and no Xcode/codesign validation is claimed.


## 2026-12-12 — AF_UNIX positive-control failure-path hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The test-only socketpair probe now skips the blocking read unless the one-byte write completed successfully, preventing a failed write from turning the smoke probe into an unbounded blocking read. This is source-level failure-path hardening only; no macOS test or syscall execution is claimed.


## 2026-12-12 — Production Archive probe-flag exclusion hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The orchestration script now explicitly clears `SWIFT_ACTIVE_COMPILATION_CONDITIONS` for the production Release build-settings snapshot and Archive invocation. This prevents an inherited shell/build setting from accidentally carrying `COMFYUI_ISOLATION_PROBE` into the production archive. The production executable selector check remains a second fail-closed guard. No local Xcode/archive run is claimed.


## 2026-12-12 — Shell continuation correction in XPC comparison script (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Corrected shell line continuations for the production build-settings and Archive invocations while preserving explicit clearing of the test compile condition. This correction was identified by source inspection; the script has not yet been executed locally.


## 2026-12-12 — First developer-local Release XPC probe run (FAIL; SOURCE CORRECTION COMMITTED)

Developer-provided command: `./desktop/macos/scripts/run_comfyui_isolation_tests.sh`.

Result: **FAIL during Swift compilation** of target `ComfyUIHostService` in Release. The compiler reported `cannot convert value of type 'SecCode' to expected argument type 'SecStaticCode'` at the `SecCodeCopySigningInformation` call. The test session was cancelled because the build failed. The log shows no successful XPC launch, XCTest execution, production Archive comparison or syscall probe; this is a compile failure, not a sandbox-denial result.

Source correction: explicitly convert the `SecCode` returned by `SecCodeCopySelf` to `SecStaticCode` using `SecCodeCopyStaticCode`, check the OSStatus and optional result, then call `SecCodeCopySigningInformation` with that static code. This correction is source-committed but has not yet been rerun locally. Validation status for the Release XPC smoke slice remains **PENDING**; no PASS is claimed.

## 2026-12-13 — Managed CPython packaging cache correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source change: `backend/scripts/package_macos_backend.sh` now keeps the pinned CPython download cache outside the per-build package directory that is deleted at the beginning of each invocation. Reuse remains gated by exact file size and SHA-256. Cache-root symlinks and non-regular cache entries are rejected; cache misses download to a unique temporary file, verify size/digest, and atomically rename the verified archive into place. A failed download or integrity check removes its temporary file.

Validation status: **PENDING**. No macOS Xcode packaging/build or XPC runtime validation has been run for this change. This correction does not establish a successful download, Xcode build, signed XPC bundle, Worker readiness or execution capability.


## 2026-12-13 — Release Xcode build and XCTest validation PASS (BOUNDED)

Developer-reported local command: `xcodebuild -project desktop/macos/Runner.xcodeproj -scheme ComfyUIIsolationTests -configuration Release -derivedDataPath "$PWD/build/comfyui-isolation-derived" -destination 'platform=macOS' ENABLE_TESTABILITY=YES test`, with `MYAGENT_ENGINE_CANDIDATE_ROOT` set to the previously preflighted macOS arm64 candidate. Result: **TEST SUCCEEDED**. The Release build completed its candidate-staging and `Package Python Backend` build phases; `ComfyUIIsolationEvidenceTests` (all seven cases) and the reported `RunnerTests` cases passed. The result bundle is `build/comfyui-isolation-derived/Logs/Test/Test-ComfyUIIsolationTests-2026.12.13_02-32-49--0800.xcresult`.

This run did not set `COMFYUI_ISOLATION_PROBE`; therefore the conditionally compiled `testComfyUIIsolationProbeExecutesInReleaseXPCService()` was not part of this run. The dedicated `run_comfyui_isolation_tests.sh` orchestration, live XPC probe, signed production Archive comparison, and adversarial network/filesystem/child-process probes remain unvalidated. This PASS accepts the Release build/package phase and the existing Runner/evidence-model XCTest coverage only. It does not qualify ComfyUI host isolation or enable any capability; launch/cancel/stop remain fail-closed, Custom Node execution remains disabled, and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged. The local checkout SHA was not included in the developer's output, so this evidence is not attributed to an unverified commit SHA.

## 2026-12-13 — XCTest signing-entitlement isolation in Release XPC comparison (SOURCE CORRECTION COMMITTED; LOCAL VALIDATION PENDING)

Developer-provided `codesign` output showed that the XPC service embedded by the XCTest action carries test-runner-only entitlements absent from the Production Archive: `com.apple.security.temporary-exception.files.absolute-path.read-only = [/]` and testmanagerd Mach lookup names. The target's resolved build settings were otherwise identical and set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS=NO`; this setting snapshot does not describe the final nested service signature produced during the XCTest action.

The orchestration script now performs a separate probe-enabled Release `Runner` build after XCTest and before inspecting the test-side service bundle. This rebuild occurs outside the XCTest signing action, so the subsequent exact entitlement comparison is against the service target's declared signing configuration rather than XCTest's injected test signature. The live XCTest smoke test remains limited to service identity and AF_UNIX socketpair; it is not filesystem-confinement evidence. The broad XCTest read entitlement must not be used to qualify filesystem isolation.

Validation status: **PENDING**. The revised script has not yet been run locally. No XPC isolation, filesystem confinement, network denial, child inheritance or production capability is accepted by this source correction.


## 2026-12-13 — Release XPC Info.plist nested-key path correction (SOURCE CORRECTION COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported orchestration output: Release XCTest completed with **TEST SUCCEEDED**, the production archive completed with **ARCHIVE SUCCEEDED**, and strict signature verification plus designated-requirement checks succeeded for both XPC bundles. The script then stopped while reading `:XPCService.ServiceType`. Repository inspection confirms `XPCService` is a nested dictionary in `ComfyUIHostService/Info.plist`; PlistBuddy requires the colon-delimited path `:XPCService:ServiceType`, not a dotted path. The script now preserves the colon-delimited key path and reports a PASS only after all three Info.plist fields compare equal. The entitlement, designated-requirement, identity and Team ID comparisons still require a fresh local run; no XPC isolation qualification is claimed.


## 2026-12-13 — Batch F live XPC identity/AF_UNIX smoke and signed Release comparison (BOUNDED PASS)

Command: `./desktop/macos/scripts/run_comfyui_isolation_tests.sh` (developer-reported; `MYAGENT_ENGINE_CANDIDATE_ROOT` pointed at the previously preflighted macOS arm64 candidate).

Result: **TEST SUCCEEDED** and **ARCHIVE SUCCEEDED**. Candidate metadata/artifact digest preflight passed. Both test and production `ComfyUIHostService.xpc` bundles passed strict signature verification and designated-requirement checks. The signed XPC `Info.plist` metadata comparison passed, and the clean probe-enabled Release service matched the production archive's signed entitlements and identity metadata.

Accepted scope: the dedicated Release test invocation included the compile-time XPC probe, which reports the service process identity and executes the fixed AF_UNIX socketpair positive control. The orchestration separately builds the ordinary production Release archive without the probe selector and compares the signed service profile/identity metadata. The local transcript did not include `git rev-parse HEAD`; this evidence is therefore not attributed to an unverified local commit SHA.

Not accepted: this does not prove network-egress denial, filesystem confinement, child/grandchild sandbox inheritance, inherited-descriptor policy, sandbox-violation attribution, process-incarnation/audit-token binding, cancellation or orphan cleanup. The follow-up PID-based Security.framework code-identity cross-check added after this run is source-committed but has not yet been developer-locally validated. No production host capability, Custom Node execution or ComfyUI image/video Driver is enabled; `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-13 — Release XPC PID identity cross-check PASS (BOUNDED; PRIOR REVISION)

Developer-reported command: `./desktop/macos/scripts/run_comfyui_isolation_tests.sh`. The output reported **TEST SUCCEEDED**, and specifically `RunnerTests.testComfyUIIsolationProbeExecutesInReleaseXPCService()` passed. The candidate artifact digest preflight passed; the Release Archive succeeded; both test and production XPC bundles passed strict signature and designated-requirement verification; signed XPC Info.plist metadata matched; and the clean probe-enabled Release/production XPC signed entitlement and identity metadata comparison passed.

This validates the PID-based Security.framework lookup and dynamic code-requirement check committed before the public NSXPCConnection peer-PID cross-check. The log excerpt did not include a local `git rev-parse HEAD`; the result is not attributed to an unverified local SHA. It does not validate the subsequent peer-PID equality assertion, nor network denial, filesystem confinement, child inheritance or sandbox-attributed denials.

## 2026-12-13 — Public XPC peer PID cross-check (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The test-only client now captures `NSXPCConnection.processIdentifier` from the same connection that returned the probe response and XCTest requires it to match the service-reported PID before independent Security.framework code-signature validation. This uses public Foundation metadata, not an audit token. The previous PASS predates this source increment. Re-run the dedicated Release XPC orchestration; no validation PASS is claimed for this change.


## 2026-12-13 — Release XPC peer-PID and signed-profile validation PASS (BOUNDED; DEVELOPER-REPORTED)

Developer-reported run of `./desktop/macos/scripts/run_comfyui_isolation_tests.sh` with the previously preflighted `MYAGENT_ENGINE_CANDIDATE_ROOT`: **TEST SUCCEEDED** and **ARCHIVE SUCCEEDED**. The test log reached the RunnerTests suite; candidate metadata and artifact digest preflight passed; both test and production `ComfyUIHostService.xpc` bundles passed strict signature verification and designated-requirement checks; signed XPC Info.plist metadata matched; and the clean probe-enabled Release service's signed entitlements and identity metadata matched the production archive. The XCTest run validates the current test-only XPC probe revision, including the public `NSXPCConnection.processIdentifier` peer-PID equality assertion and the independent Security.framework code-identity check. The supplied excerpt does not include `git rev-parse HEAD`, so this report is not attributed to an unverified local commit SHA.

Accepted scope: Release test invocation, live XPC service identity/peer-PID checks, AF_UNIX socketpair positive control, signed XPC metadata/entitlement/identity comparison, candidate metadata and digest preflight.

Not accepted: network-egress denial, filesystem confinement, child/grandchild sandbox inheritance, inherited-descriptor policy, sandbox-violation attribution, audit-token/process-incarnation binding, cancellation/orphan cleanup, model-backed inference/transcription, or packaging/signing/notarization readiness. `NSXPCConnection.processIdentifier` is a PID cross-check, not an audit-token binding or PID-reuse-proof process-incarnation assertion. Production ComfyUI host capabilities remain fail-closed; Custom Node execution remains disabled and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 2026-12-13 — Clean Release IPv4 TCP sandbox probe (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a compile-time-only probe launcher to the Release Runner app and a fixed IPv4 TCP connect probe inside the existing ComfyUIHostService. The orchestration now starts an unsandboxed loopback listener, proves it accepts a positive-control connection, runs the probe-enabled Release app outside XCTest, verifies the XPC-reported socket/connect errno and peer PID, confirms the service did not reach the listener, and requires a unified-log sandbox network-denial record correlated to the live service PID before proceeding to the production Archive and signature/entitlement comparison.

This source increment has not yet been run on the developer's macOS machine. No build, XCTest, live XPC probe, sandbox denial, archive comparison or network-isolation PASS is claimed. The previous v5 result applies only to the earlier XCTest-hosted probe and signed-archive comparison. Production host capabilities remain fail-closed; Custom Node execution is disabled and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.


## 2026-12-13 — Clean Release IPv4 TCP probe v6 (FAIL: sandbox attribution missing)

Developer-reported local run of `run_comfyui_isolation_tests.sh` v6: **TEST SUCCEEDED** and the probe-enabled Release app **BUILD SUCCEEDED**. The clean XPC probe reported service PID `39450` and peer PID `39450`; TCP socket creation returned errno `0` and connect returned errno `1` (`EPERM`). The active external listener did not receive a service connection.

The orchestration then failed because its unified-log query did not find a sandbox `network-outbound` denial correlated to PID `39450`. Therefore the syscall result is inconclusive as to its cause and is **not** accepted as an App Sandbox denial. The run did not reach the production Archive/signature-comparison phase after this failure. Xcode's stale-file removal and always-run build-phase notes were informational and did not cause the failure.

Source correction committed afterward: query the `com.apple.sandbox.reporting` subsystem with info/debug records enabled, correlate the `deny(...) network-outbound` record by the exact XPC PID without assuming a fixed process-name string, and print bounded relevant records on failure. This correction is **not yet locally validated**. No network-isolation capability is qualified; production host capabilities remain fail-closed, Custom Node execution remains disabled, and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 2026-12-13 — Clean Release IPv4 TCP probe v7 (FAIL: no service-PID sandbox attribution)

Developer-reported v7 run: TEST SUCCEEDED and the probe-enabled Release app BUILD SUCCEEDED. The live XPC service reported PID 41767, matching the public NSXPC peer PID; socket creation returned 0, connect returned 1 (EPERM), and the external listener received no service connection.

The revised sandbox-reporting query returned one record. Its structured JSON metadata identifies the event source as /kernel / Sandbox.kext and reports processID: 0 for the logging event itself. The only process identity appears inside the human-readable eventMessage: Sandbox: myagent-backend(41768) deny(1) file-read-data /opt/homebrew/etc/openssl@3/openssl.cnf. This is a file-read denial for PID 41768, not a network-outbound denial for XPC service PID 41767. A subsequent ps -p 41767,41768 returned no rows because both short-lived processes had exited; it does not establish a parent/child relationship.

Conclusion: the v7 run confirms the previous attribution failure is not merely the old query's process-name filter. The only surfaced sandbox event is unrelated by operation and PID to the XPC TCP probe. The EPERM result remains inconclusive as to App Sandbox enforcement; no network-isolation PASS is accepted. Do not infer a process relationship from adjacent PIDs, and do not accept the backend file-read event as evidence for XPC network denial.

The script remains fail-closed. Next investigation must establish why a myagent-backend process is present during the clean probe and whether the probe launch path initializes any unrelated app/backend process, then obtain independent OS attribution for the XPC service's own fixed network syscall. Do not weaken the exact service-PID plus network-outbound acceptance condition, add network entitlements, or change production capability flags. The run did not proceed to the production Archive comparison after the missing-attribution failure. Production host capabilities remain fail-closed; Custom Node execution remains disabled and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.


## 2026-12-13 — Live sandbox-reporting capture added (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

After v7 exposed only a kernel-originated file-read event for myagent-backend PID 41768 while the XPC service PID was 41767, the orchestration was changed to start log stream for the com.apple.sandbox.reporting subsystem before launching the probe-enabled Release app. It then collects both the live stream and the persisted log-show window into one diagnostic file and retains the exact XPC-PID plus network-outbound acceptance check. The stream is terminated by the script's cleanup trap if the probe fails.

This is a diagnostic capture-path improvement only. It does not relax attribution, accept processID 0 as the denied process, infer PID lineage, or treat the backend file-read event as network evidence. The revised script has not yet been run locally; bash syntax, live log-stream availability, and exact sandbox-event capture remain pending. No network-isolation PASS is claimed.


## 2026-12-13 — Release CPython/XPC secure-timestamp retry (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported v8 packaging failure occurred after PyInstaller completed and while signing managed CPython: codesign reported "The timestamp service is not available" for a nested dylib. A later isolated manual experiment on a copy of the same dylib, using the same Apple Development identity, succeeded both with --timestamp and --timestamp=none; this rules out a permanently unusable signing identity but does not by itself identify the cause of the earlier failure.

Developer-reported v9 completed the Release XCTest action (TEST SUCCEEDED) but failed while the Package Python Backend phase re-sealed OfflineRuntimeService.xpc. All listed CPython Mach-O libraries and the interpreter reached their signing steps; the final XPC bundle signing command reported "A timestamp was expected but was not found." The run did not reach the live ComfyUI probe or production Archive comparison.

The error is consistent with an intermittent Apple secure-timestamp-authority failure. Apple Developer Technical Support has documented this exact error as a timestamp-server incident and recommended network diagnostics when it recurs: https://developer.apple.com/forums/thread/654794 (reviewed 2026-12-13). This is a supported diagnosis, not proof of the specific network failure on this machine.

Source change: sign_managed_cpython_macos.sh now retries only the two recognized secure-timestamp errors, with three total attempts and bounded 2/4-second delays. Release signing continues to require --timestamp; there is no fallback to --timestamp=none, ad-hoc signing, or reduced verification. Other codesign errors fail immediately. Commits: 2983bd2352849e2883ba0de8bdd6badb213429dc and formatting correction 5fd160e5dc1eb05030d94e6d4c0f10e877ff4ab3.

Local bash -n, Release packaging, XPC re-seal, strict signature verification, live sandbox-log capture and probe execution after this change remain pending. No network-isolation PASS is claimed. Production ComfyUI host capabilities remain fail-closed; Custom Node execution remains disabled and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.

## 2026-12-13 — ADR-144 Batch F universal ComfyUI scope clarification (DOCUMENTATION ONLY)

Commit: `943d730003395768943409d96bd166ad45574c97`.

The ADR now explicitly requires one managed ComfyUI execution engine for compatible image and video model families, with model-specific versioned workflow templates and exact package/Runtime/artifact/output declarations. The earlier UVG-08 blocked decision is historical evidence, not the forward product scope. Trusted Local ComfyUI is the MVP execution posture; OS sandbox qualification may be deferred, but UMRP consent, package provenance, bounded execution, artifact integrity and output validation remain required.

Validation: documentation-only change. No Python tests, Ruff, compileall, macOS build, model inference, Runtime launch or image/video end-to-end acceptance was run. No production Driver or ComfyUI capability is claimed by this commit.


## 2026-12-13 — ComfyUI managed data-root fixture ordering (FAILURE DIAGNOSIS; SOURCE FIX COMMITTED; LOCAL RERUN PENDING)

Developer-reported focused run executed 159 ComfyUI tests; 15 supervisor tests errored in shared setUp while constructing ComfyUIProcessLaunchSpec. The new launch-spec contract validates that the managed data root and its models/input/output directories already exist during dataclass construction. The fixture created those directories only after constructing the spec, so validation correctly rejected the incomplete fixture before individual tests ran. Ruff passed, compileall completed without diagnostics, and repository diff-check was clean. The test fixture now creates the three managed namespace directories before constructing the launch spec. This is a test-fixture correction, not a relaxation of runtime validation. Local rerun is pending; no PASS is claimed and no production ComfyUI host or Driver is enabled.


## 2026-12-13 — Batch F ComfyUI launch-plan compiler (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a pure compiler and focused tests for the exact executable/Runtime entrypoint, managed base/input/output directories, loopback-only server arguments, bounded port parsing, extra model roots, symlink rejection and fail-closed Custom Node activation. The compiler emits argv values rather than shell text and carries exact Runtime/package/filesystem identity. It does not launch ComfyUI, write the generated extra-model-path config, attest a process, or establish OS isolation. The `--offline` CLI option is not treated as an egress boundary. Developer-local ComfyUI tests, Ruff, compileall and root diff-check are pending; no PASS is claimed.


## 2026-12-13 — Developer-reported ComfyUI supervisor validation PASS

The developer reran the focused ComfyUI suite after the managed data-root fixture-order correction: `python -m unittest discover -s tests -p 'test_comfyui_*.py'` reported **159 tests, OK**. Targeted Ruff returned **All checks passed!**, targeted compileall completed without diagnostics, and root `git diff --check` returned no diagnostics. This confirms the supervisor managed-data-root increment and its fixture correction only. The deterministic process launch-plan compiler was committed after this run and remains unvalidated locally; this PASS must not be attributed to the new launch-plan source or to native process launch/model inference.


## 2026-12-13 — Atomic ComfyUI model-path config writer (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `comfyui_process_config.py` and focused tests for atomic, directory-relative materialization of the generated extra-model-path config, fixed in-root destination, bounded JSON/YAML-subset payload, mode 0600, symlink/non-regular destination rejection and no-op behavior when no extra roots are configured. The launch plan now carries its managed data root. Developer-local tests, Ruff, compileall and root diff-check for this increment are pending.

The developer separately reported 165 ComfyUI tests passing, Ruff clean, compileall clean and root diff-check clean immediately before this config-writer increment. That run validates the then-current launch-plan compiler/supervisor only; it does not validate this subsequently committed config writer.


## 2026-12-13 — Developer-reported ComfyUI config-writer validation and Ruff correction

The developer ran the focused ComfyUI suite after the atomic config writer was added: **170 tests, OK**. Compileall completed without diagnostics and root `git diff --check` returned no diagnostics. Ruff found one `I001` import-order issue in `comfyui_process_config.py`; therefore the full validation is **not yet PASS**. Source correction committed separately by switching the stdlib Path import to the `pathlib` module form. Targeted Ruff and the focused suite must be rerun before recording the increment as fully validated.


## 2026-12-13 — Follow-up to config writer Ruff I001

The developer reran the focused suite: **170 tests, OK**; compileall and diff-check remained clean, but Ruff continued to report I001 after the first import-only adjustment. To remove the disputed stdlib import entirely, the config writer now annotates its return type as `os.PathLike[str] | None` and no longer imports `pathlib`. The Ruff rerun on this exact revision remains pending; no PASS is claimed.

## 2026-12-13 — Atomic ComfyUI model-path config writer local validation PASS

Developer-reported local validation on the config-writer revision (after the import-spacing correction on main):

- Command: `ruff check agent/inference/comfyui_process_config.py`
  - Result: `All checks passed!`
- Command: `python -m unittest discover -s tests -p 'test_comfyui_*.py'`
  - Result: `Ran 170 tests ... OK`.
- Command: `python -m compileall -q agent/inference/comfyui_process_config.py tests/test_comfyui_process_config.py`
  - Result: completed without diagnostics.

This PASS supersedes the immediately preceding pending Ruff-I001 entries for this config-writer increment. The evidence is limited to the reported focused Python suite, targeted Ruff and compileall commands; no new root `git diff --check`, macOS process launch, ComfyUI Runtime execution, model-backed image/video inference, OS isolation qualification or production Driver acceptance was reported. The writer remains a configuration-materialization component, not a process host.


## 2026-12-13 — Batch F versioned ComfyUI Host launch transport (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `encode_comfyui_host_launch_request()` and focused tests for schema-v2 serialization, exact plan binding, generated config base64 round-trip, invalid request IDs and non-plan rejection. Updated the native Swift XPC request DTO to the same snake_case schema, raised the bounded request ceiling to 128 KiB to accommodate the maximum 64 KiB config after base64 encoding, and validates fixed loopback/CLI/path/package/config constraints. The XPC service still returns its fail-closed unavailable response; no process launch or capability advertisement is enabled. Run the focused ComfyUI suite, Ruff, compileall, macOS Xcode build/tests and root diff-check locally. No PASS is claimed.

## 2026-12-13 — Batch F Swift schema-v2 fixture compile correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's macOS test build reached Swift compilation and found that two RunnerTests fixtures still used the removed schema-v1 initializer. Updated the XCTest fixture to supply every required schema-v2 launch-plan field and added a negative assertion for a CLI port that disagrees with the endpoint. The preceding developer-reported 174 Python tests, targeted Ruff, compileall and root diff-check passed; those results do not validate Swift compilation. Rerun the ComfyUIIsolationTests Xcode action locally. No native process launch or Host capability is enabled.


## 2026-12-13 — Batch F schema-v2 native XPC contract validation PASS (DEVELOPER-REPORTED)

The developer reran the macOS `ComfyUIIsolationTests` Xcode action on the corrected schema-v2 RunnerTests fixture. Xcode reports **TEST SUCCEEDED**. All listed `RunnerTests` cases passed, including `testComfyUIHostLaunchRequestBindsExactLaunchPlanAndFingerprints`, oversized-payload rejection, and the explicit fail-closed capability/operation-response checks. All seven `ComfyUIIsolationEvidenceTests` also passed, including the requirement that errno without an observed correlated sandbox violation is not accepted as isolation evidence.

This closes the Swift schema-v2 DTO/XCTest compile-and-regression checkpoint only. The test output does not demonstrate an actual ComfyUI child process launch, endpoint readiness, process cancellation/reaping, Trusted Local capability, Custom Node activation, model-backed image/video inference, or production Driver readiness. The native service remains fail-closed. Next implementation slice: explicit Trusted Local process lifecycle and its bounded launch/ready/cancel/stop contract, without claiming OS sandbox enforcement.


## 2026-12-13 — Batch F native Host capability posture schema v2 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Swift Host capability DTO now separates strict sandboxed launch from Trusted Local support. Schema v2 accepts Trusted Local only with verified helper identity and explicit false sandbox/egress/filesystem-enforcement claims; strict sandboxed launch retains its full evidence gate. XCTest adds a valid Trusted Local DTO case and a contradictory sandboxed Trusted Local rejection. The production XPC service continues to advertise both execution postures unavailable and continues to reject process operations. Source commit: `e26717870a6680f305a676d382c20c96d243f3e0`. Local Xcode validation is pending; no launch capability is enabled.


## 2026-12-13 — Batch F fail-closed capability schema correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

User-reported Xcode run failed only `RunnerTests.testComfyUIHostCapabilitiesRemainFailClosedUntilIsolationQualification`. Inspection identified `ComfyUIHostCapabilities.failClosed` still emitting schema v1 while the decoder/client and `isValid` require schema v2. Corrected the fail-closed fixture to schema v2; all capability flags remain false and status remains `isolation_unqualified`. This does not enable Trusted Local or sandboxed launch. Re-run the local Xcode suite before recording validation PASS.


## 2026-12-13 — Batch F ComfyUI schema-v2 fail-closed capability XCTest PASS

Developer-reported local macOS Xcode test action on the source revision containing commit `84d6d3e96378e33d37c00cd3a4631f55f8bfc9d9` completed with **TEST SUCCEEDED**. `RunnerTests` passed, including `testComfyUIHostCapabilitiesRemainFailClosedUntilIsolationQualification`, the exact launch-plan DTO/argv binding test, oversized-request rejection and explicit-unavailable operation response. All seven `ComfyUIIsolationEvidenceTests` also passed. This validates the schema-v2 capability DTO and fail-closed contract tests only. The native ComfyUI service still advertises no launch capability and does not spawn a Runtime process; Trusted Local execution, image/video model inference, production workflow catalog qualification and Driver readiness are not established.

## 2026-12-13 — ADR-144 universal ComfyUI video Driver source checkpoint (LOCAL VALIDATION PENDING)

**Source scope:** `ComfyUIVideoDriver`, wildcard Driver descriptor matching, and focused registry/adapter regression tests.

**Validation commands requested from the developer:**
```bash
cd backend
python -m unittest discover -s tests -p 'test_comfyui_video_driver.py'
python -m unittest discover -s tests -p 'test_video_generation_execution_contract.py'
python -m unittest discover -s tests -p 'test_comfyui_workflow_execution.py'
ruff check agent/inference/comfyui_video_driver.py agent/inference/video_generation_execution_contract.py tests/test_comfyui_video_driver.py
python -m compileall -q agent/inference/comfyui_video_driver.py agent/inference/video_generation_execution_contract.py
cd ..
git diff --check
```

**Result:** not run in the developer's local environment at source-commit time.

**Status:** SOURCE COMMITTED — LOCAL VALIDATION PENDING. Do not interpret source registration contracts or wildcard matching as production Host readiness or model-backed inference acceptance.


## 2026-12-13 — ADR-144 Batch F Driver composition local validation PASS (DEVELOPER-REPORTED)

**Source checkpoint:** `dff5e1eda85fe273a3e67fd25a13c6fe8874859b` (current `main` before this evidence-only documentation commit).

**Developer-reported test evidence:**
- `python -m unittest discover -s tests -p 'test_comfyui_video_driver_composition.py'` — 5 tests OK.
- `python -m unittest discover -s tests -p 'test_comfyui_video_driver.py'` — 8 tests OK.
- `python -m unittest discover -s tests -p 'test_comfyui_process_supervisor.py'` — 15 tests OK.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — 187 tests OK.
- Targeted Ruff over `comfyui_video_driver_composition.py`, `comfyui_process_supervisor.py`, `test_comfyui_video_driver_composition.py` and `main.py` — initial `I001` import-order finding was corrected; developer rerun reports **All checks passed!**
- Targeted `compileall` and repository-root `git diff --check` previously reported no diagnostics.

**Status:** PASS for the Backend Driver-composition Python validation slice. This does not qualify the native XPC process lifecycle, enable Trusted Local or sandboxed launch, populate production workflow/package catalogs, or establish model-backed image/video inference. Native Host remains fail-closed.


## 2026-12-13 — Trusted Local ComfyUI process host implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `ComfyUILocalProcessHost` as a direct local-process implementation for the explicit `trusted_local` posture. It starts the configured ComfyUI Python executable with the compiled fixed argv, waits for `/system_stats`, tracks the child process handle and process-incarnation token, and supports terminate/kill/reap. Its capability report explicitly states that no OS sandbox, network-egress restriction, filesystem-scope enforcement, or Custom Node support is provided. It does not enable sandboxed mode or Custom Nodes. This is an ordinary local user process and is not an isolation boundary. The app still needs release configuration to construct the Runtime launch spec, workflow catalog and execution service before the universal Driver can be registered. Developer-local tests and Ruff are pending.


## 2026-12-13 — Trusted Local ComfyUI process host local validation PASS (DEVELOPER-REPORTED)

**Validated source revision:** `831e8a743fb32e176bb6ebd895e45592850afc0a` (pulled by the developer with `git pull --ff-only`).

Developer-reported local commands, run from `backend/`:

- `python -m unittest discover -s tests -p 'test_comfyui_local_process_host.py'` — **5 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_process_supervisor.py'` — **15 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **192 tests, OK**.
- `ruff check agent/inference/comfyui_local_process_host.py tests/test_comfyui_local_process_host.py` — **All checks passed!**
- `python -m compileall -q agent/inference/comfyui_local_process_host.py tests/test_comfyui_local_process_host.py` — completed without diagnostics.

The earlier two launch-spec fixture errors and Ruff findings are closed for this source revision. This validates the Python local-process-host contract and the complete focused ComfyUI Python regression suite. It does **not** demonstrate a real ComfyUI installation launch, Runtime registration in the application, model/template catalog availability, model-backed image/video inference, native XPC process launch, or OS sandbox/network/filesystem isolation. The Python host is explicitly Trusted Local and provides no OS isolation boundary. Repository-root `git diff --check` was not included in this developer report.

**Status:** PASS — local Python source/regression validation only; end-to-end generation remains open.


## 2026-12-13 — ADR-144 fixed-endpoint Trusted Local composition validation PASS (DEVELOPER-REPORTED)

**Validated source revision:** `d04726222229327458891f9846980cdf630ee556` (developer pulled this exact main update before running the commands).

Developer-reported macOS validation from `backend/`:
- `python -m unittest discover -s tests -p 'test_comfyui_local_process_host.py'` — **8 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **198 tests, OK**.
- Targeted Ruff over the local process host, Driver composition, local composition builder, their tests and `main.py` — **All checks passed!**
- Targeted `python -m compileall -q` over the same source/test files and `main.py` — completed without diagnostics.

This supersedes the immediately preceding failed test-fixture/lint checkpoint: the async process mock now exposes an awaitable `wait()`, and both reported Ruff findings are corrected. This accepts the Python fixed-endpoint local-host and composition wiring regression slice only. It does not establish a real installed ComfyUI launch, populated production model/template/node-package catalogs, a generation API/provider path, model-backed video inference or output delivery. Trusted Local remains an ordinary local process with no OS sandbox, network-egress restriction or filesystem isolation. The developer report did not include a new root `git diff --check` run.

**Status:** PASS — developer-local Python tests, targeted Ruff and compileall only; end-to-end video generation remains open.


## 2026-12-13 — ADR-144 ComfyUI T2V Provider/API/Chat bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source added:
- backend/agent/inference/comfyui_video_api.py: trusted request-factory bridge; exact request ID/model ID/revision/architecture/format/path/size, package-root, model fingerprint, Runtime candidate fingerprint and progress callback binding.
- backend/api/video_generation.py: canonical managed-inventory projection, explicit ComfyUI Driver Provider registration, exact readiness/preflight contract and typed /generate/comfyui route through the sole video Driver registry. No raw workflow JSON or caller-supplied path/Runtime/artifact identity is accepted.
- backend/main.py: opt-in registration hook accepts application-owned request and readiness resolvers; neither is synthesized.
- desktop/lib/services/native_inference_service.dart and desktop/lib/main.dart: ComfyUI readiness/preflight and text-to-video dispatch through existing Chat progress and transient asset lifecycle.
- backend/tests/test_comfyui_video_api.py and Desktop service tests: focused inventory projection, Provider/readiness, generation dispatch and Chat request contract coverage added.

The route intentionally supports text_to_video only, with bounded scalar parameters and the existing Chat asset output bounds. Image-to-video/video-to-video inputs and multi-output contracts remain unavailable.

Validation status: PENDING. No local Backend tests, Ruff, compileall, Dart tests/analyzer/format or root diff-check are claimed for this source increment. The production hook remains opt-in; release-owned resolver callbacks, exact Runtime identity, populated workflow/node-package catalogs and a functioning ComfyUI Host are still required for real inference. Trusted Local is not OS isolation.


## 2026-12-13 — Explicit Desktop ComfyUI Provider registration (SOURCE COMMITTED; VALIDATION PENDING)

Desktop Provider management now offers pinned Hugging Face Safetensors video artifacts with a declared video task and architecture as explicit ComfyUI Driver candidates. The user must choose Add Local AI Provider; Desktop sends only the canonical repository:revision identity and Driver ID, never a path. Backend reprojects the canonical managed inventory and still requires configured release-owned request/readiness resolvers. The existing GGUF/Wan component-download flow is unchanged. No model is auto-registered merely because it was downloaded.

This source increment has not been run through Flutter tests/analyzer/format. Production readiness remains blocked until exact Runtime, workflow and node-package catalogs plus a functioning Host are configured.


## 2026-12-13 — ADR-144 ComfyUI inventory projection test isolation correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The canonical inventory normalizer and the real `_comfyui_inventory_models()` projection were independently exercised with a pinned Hugging Face fixture; the projection returned the expected `repository:revision` identity and source/artifact metadata. Investigation found the regression test itself was invoking the class-level `AsyncMock` installed by `setUp()`, rather than the production projection. The test now explicitly restores the captured production function while patching only the managed-inventory provider. Also corrected the three reported Ruff import-order findings in the ComfyUI bridge, video API and test module. Developer-local unittest, Ruff, compileall and diff-check reruns are pending. No Batch F PASS is claimed.


## 2026-12-13 — ADR-144 native user workflow graph transport (LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

**Validated source revision:** `d076f4bb66a8f69610d517a65bffb43d0d991480` (main).

Developer-reported commands, run from `backend/`:
- `python -m unittest discover -s tests -p 'test_comfyui_execution_api.py'` — **8 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **203 tests, OK**.
- `ruff check agent/inference/comfyui_execution_api.py tests/test_comfyui_execution_api.py` — **All checks passed!**
- `python -m compileall -q agent/inference/comfyui_execution_api.py tests/test_comfyui_execution_api.py` — completed without diagnostics.
- `git diff --check 86a257cded8945ca53d5a4894ddc5df9411232a6..HEAD` — completed without diagnostics.

The increment adds a bounded, catalog-neutral native ComfyUI prompt-graph transport with declared output-node collection and requested task-kind enforcement. This evidence accepts the focused Python ComfyUI regression and static checks only. It does not establish Product API/Driver wiring, arbitrary already-running user ComfyUI endpoint ownership, a populated production Runtime/Host, model-backed image/video inference, or OS sandbox/network/filesystem isolation. The graph transport currently remains behind the existing locally owned process check.

**Status:** PASS — developer-local source/regression validation only; Product API integration and end-to-end image/video execution remain open.


## 2026-12-13 — ADR-144 catalog-neutral native workflow Product service (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source added:
- `backend/agent/inference/comfyui_native_workflow_product.py`: shared image/video Product service for exact user-selected native ComfyUI prompt graphs; graph fingerprinting, declared-output binding, task-kind enforcement, and video output inspection.
- `backend/tests/test_comfyui_native_workflow_product.py`: coverage for catalog-neutral image execution, video inspection contract, output-node binding, pre-dispatch task validation and lifecycle close delegation.

This service is not yet exposed as a Desktop Product API route and does not create Chat image/video assets. It requires a trusted injected execution client; the current transport remains bound to a verified MYAGENT-owned ComfyUI process. User-owned external endpoint binding, Desktop asset delivery, and model-backed image/video execution remain open.

Validation status: PENDING. No local unittest, Ruff, compileall or diff-check PASS is claimed for this source increment.


## 2026-12-13 — ADR-144 catalog-neutral native workflow Product service (DEVELOPER-REPORTED LOCAL VALIDATION PASS)

**Validated source checkpoint:** `bdd677302f468387483051efb63b2cc61bda0ba7` (Batch G2 Product service source).

Developer-reported commands, executed from `backend/`:
- `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product.py'` — **5 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **208 tests, OK**.
- `ruff check agent/inference/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product.py` — **All checks passed!**
- `python -m compileall -q agent/inference/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product.py` — completed without diagnostics.
- `git diff --check 86a257cded8945ca53d5a4894ddc5df9411232a6..HEAD` — completed without diagnostics.

The focused 5-test suite is included in the 208-test ComfyUI wildcard suite; these are **208 distinct suite cases, not 213 distinct cases**. Evidence is developer-reported and was not independently executed by the assistant. This PASS accepts the catalog-neutral Product service Python regression and targeted static checks only. It does not establish a public Product API route, Desktop Chat asset lifecycle, arbitrary already-running user ComfyUI endpoint binding, model-backed image/video inference, or OS sandbox/network/filesystem isolation. The service remains bound to the injected execution client and its current MYAGENT process-ownership requirement.


## 2026-12-14 — ADR-144 native workflow Product API + transient asset delivery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commits:
- `11fddd2e81410511b0e4ecbc7c8e7b19cfe61832` — adds authenticated `POST /api/v1/comfyui-workflows/execute` with strict task/request envelope, native user graph pass-through, declared output-node binding, duplicate-request protection, disconnect cancellation and image/video transient asset registration.
- `bca627c776f02c0cc6d2200c50f24ce51d8a8166` — registers the router and adds a pre-startup service-injection hook plus shutdown cleanup in `backend/main.py`.
- `a1a4e515b91e20faa7065790ec34a27a2a244522` — uses the shared Chat image asset store instead of constructing an unconfigured manager.
- `2f1af112c743ba2bebd685155878e5e23d7330df` — adds API regressions for image asset delivery, duplicate requests and fail-closed service availability.
- `7373ed505aed5316331f8f19ec2f3e4af8031fcc` — binds video asset metadata to the native workflow fingerprint rather than implying a selected model identity.

The API accepts the user's exact native ComfyUI graph and does not impose a MYAGENT model/template/node catalog. Image outputs use the shared request-owned Chat image asset manager. Video outputs use the transient Chat video asset manager and its existing Chat bounds; the metadata model identifier is an explicit `comfyui-native-workflow:<graph-fingerprint>` workflow token, not a claim about the model selected inside the graph.

**Validation:** PENDING. No Backend unittest, Ruff, compileall or diff-check has yet been reported for these API/router changes. Required commands from `backend/`:
- `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product_api.py'`
- `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product.py'`
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'`
- `ruff check api/comfyui_native_workflow_product.py main.py tests/test_comfyui_native_workflow_product_api.py`
- `python -m compileall -q api/comfyui_native_workflow_product.py main.py tests/test_comfyui_native_workflow_product_api.py`
- Repository-root `git diff --check <previous-main>..HEAD`.

This is a source-level API/asset-delivery seam. The service must be explicitly injected before startup; the application does not currently construct it from the local ComfyUI composition automatically. Its execution client still enforces MYAGENT-owned process verification. It does not yet implement arbitrary already-running user ComfyUI endpoint binding, Desktop UI dispatch, model-backed generation, or OS sandbox/network/filesystem isolation. Video delivery is additionally constrained by the existing Chat asset contract (MP4/AVI, maximum 1280px, 121 frames and integer 1–24 FPS); unsupported inspected outputs fail closed.


Follow-up hardening commit: `7569e69047f7d7a468bc61553e0082498586eeb6` rejects request-capacity exhaustion without evicting active request records and preflights the existing image/video asset byte and entry quotas before creating output assets. This correction is included in the pending local-validation scope above.


Router-registration correction: `23b41a835bb33e247d184ec39d6c10a195193a27` corrects the main.py import/include-router source splice; the route import and include statement are now separate valid Python lines. This correction is also part of the pending local-validation scope.


Additional source-review corrections included in the same pending validation checkpoint:
- `217be8e2ebb57dabc9cf831943340b8c04df2b91` and `995bb6cdfcefd0fc2de460b2b7d62eaebdfeed9a` wrap the quota guard and test fixture lines.
- `4dcd56433c8c0ebe7d7d17c148121656db28208d` and `b93bc21a9f0d311308cef6f14bc369f478a74639` normalize the source line breaks after those formatting edits.


## 2026-12-14 — ADR-144 native workflow Product API + transient asset delivery (DEVELOPER-REPORTED LOCAL VALIDATION PASS)

**Validated source checkpoint:** `ba757e3974a1697c72477d41a248575e17fd8d03` (the exact HEAD obtained by the developer's successful `git pull --ff-only`; no later source changes were made before the reported commands).

Developer-reported commands, executed from `backend/`:
- `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product_api.py'` — **3 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product.py'` — **5 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **211 tests, OK**.
- `ruff check api/comfyui_native_workflow_product.py main.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed!**
- `python -m compileall -q api/comfyui_native_workflow_product.py main.py tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- Repository-root `git diff --check 17aea3846bc5ed60d9c9e949c668cb17747dab1b..HEAD` — completed without diagnostics.

The focused API and Product service suites are included in the 211-test ComfyUI wildcard suite; **211 is the total suite count, not 219 distinct tests**. Evidence is developer-reported, not independently executed by the assistant. This PASS accepts the API route, request controls, transient asset registration and targeted Python regression/static-check scope only. It does not establish Desktop UI dispatch, automatic Product service composition, arbitrary already-running user ComfyUI endpoint binding, model-backed image/video inference, or OS sandbox/network/filesystem isolation. The service still requires trusted pre-startup injection and the execution client still verifies MYAGENT process ownership.



## 2026-12-14 — ADR-144 user-owned ComfyUI process binding + startup Product composition (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commits (starting from main checkpoint `91cd6fe0a86ba1e56f5fe7a563879021acf81517`):
- `f11e52edbb044eea43aa2806ce256c9d652b2a91` — adds `ComfyUIUserProcessBinding` for same-user PID/start-identity and exact IPv4 loopback listener verification, plus bounded ComfyUI API probing.
- `4d4be170fb42a944878453dd8c1a01bb47f6df25` and `c5e94914cc2e697b8141365f2ae0ff170646ec1a` — generalize the execution-client process binding predicate while preserving the existing MYAGENT-owned process API.
- `7959819e8bbcc455c850898d3fe9e4f5e44c31cb` — auto-composes the native Product service at Backend startup from explicit user PID/port configuration.
- `9882ba24429540ff1145c5b5465d52704826848f` — requires explicit Trusted Local acknowledgement.
- The authenticated Product API now also exposes `GET /api/v1/comfyui-workflows/status` with explicit user-owned Trusted Local Custom Node disclosure (`597241aaf84de3810cedcd545ae1bf5bb53b5f19`, `457477504ea0205969a90c5fcb8cf4abcabb1472`, `999ba3e815ce1821ae10ecb4e9434a8c45e1bbd6`). Process/socket inspection is offloaded from the async event loop (`8b032f79864c8aecac3df666fcc367bf0bed2ab1`). Process-binding callback selection is explicit and rejects ambiguous dual/absent callbacks (`c35ee8517ea43e31ea1f82792468d7c7cde4a237`). Constructor regression for missing or ambiguous callbacks is in `cbf85e2b1dfab1efed7325616c54508ab66ce460`. The status response also normalizes the default `unavailable` startup mode for a manually pre-injected service (`471fdf9b112f970e2dc8f7bb16900411d99a761c`, `41c4afe96d7d0e69e0015cf34ec08fe087334e61`) and has a regression for that case (`279460982f22af926234a36feecf56eac9610f8a`).
- Regression coverage: `d18642c493c1eff5f4038fe606599a8ce242b0df`, `ab31dc4ac2ca220d88e3d887da008ebe5a0dc24f`, `11cf77e5d3ecef9ae7c6c2dd7249631bb4e28c2f`, `8b673ab53f96fefe74f0ffe425547b579bc8d10b`, `a1110176c476ef32af0583fa3fe1e09cb2fc7278`, `f77ab969dc9374ea218a05a4c1aac9ebf99867d0`, and `457477504ea0205969a90c5fcb8cf4abcabb1472`.
- Documentation source status: ADR-147, ADR-144, protocol, project context, root context and changelog updated; see their commits in Git history.

**Source-code checkpoint:** `cbf85e2b1dfab1efed7325616c54508ab66ce460` (latest source/test change in this increment; documentation-only sync commits follow).

**Validation status: PENDING.** No local tests, Ruff, compileall or diff-check PASS is claimed for this source increment. Required developer-local commands:
- From `backend/`: `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product_api.py'`
- From `backend/`: `python -m unittest discover -s tests -p 'test_comfyui_user_process_binding.py'`
- From `backend/`: `python -m unittest discover -s tests -p 'test_comfyui_user_process_composition.py'`
- From `backend/`: `python -m unittest discover -s tests -p 'test_comfyui_execution_api.py'`
- From `backend/`: `python -m unittest discover -s tests -p 'test_comfyui_*.py'`
- From `backend/`: `ruff check api/comfyui_native_workflow_product.py agent/inference/comfyui_user_process_binding.py agent/inference/comfyui_execution_api.py main.py tests/test_comfyui_native_workflow_product_api.py tests/test_comfyui_user_process_binding.py tests/test_comfyui_user_process_composition.py tests/test_comfyui_execution_api.py`
- From `backend/`: `python -m compileall -q api/comfyui_native_workflow_product.py agent/inference/comfyui_user_process_binding.py agent/inference/comfyui_execution_api.py main.py tests/test_comfyui_native_workflow_product_api.py tests/test_comfyui_user_process_binding.py tests/test_comfyui_user_process_composition.py tests/test_comfyui_execution_api.py`
- From repository root: `git diff --check 91cd6fe0a86ba1e56f5fe7a563879021acf81517..HEAD`.

The explicit environment contract is `MYAGENT_COMFYUI_USER_PROCESS_ID`, `MYAGENT_COMFYUI_USER_PORT`, and `MYAGENT_COMFYUI_USER_TRUSTED_LOCAL_ACKNOWLEDGED=1`. The binding is macOS/Unix-process-inspection dependent (`ps` and `lsof`) and fails closed if inspection is unavailable. It does not launch or terminate the selected process, accept caller-supplied URLs, or claim OS sandbox/network/filesystem isolation. Desktop settings/UI, model-backed inference and end-to-end image/video acceptance remain open.



**Process-binding qualification:** the implementation uses best-effort `ps`/`lsof` PID/start-identity and listener observations before HTTP operations. It does not obtain an atomic kernel PID-to-socket capability, so a local TOCTOU race remains possible. This must not be treated as a security boundary or sandbox.


## 2026-12-14 — Developer-local validation result and compatibility/lint corrections

**Developer-reported validation against source checkpoint `d4dfbaf7ec1959d91f07cd5402a71a6595f5773e`:**
- `test_comfyui_native_workflow_product_api.py`: 6 tests OK.
- `test_comfyui_user_process_binding.py`: 7 tests OK.
- `test_comfyui_user_process_composition.py`: 4 tests OK.
- `test_comfyui_execution_api.py`: 11 tests OK.
- Full `test_comfyui_*.py` discovery: 228 tests run, 1 error. The failing regression was `test_builds_one_trusted_local_driver_with_fixed_loopback_endpoint`; the legacy `ComfyUIVideoDriverComposition` still inspected `_owned_process_check`, while the generalized execution client had retained only `_process_binding_check`.
- Ruff reported six findings: UP037 in the binding return annotation; BLE001 in `is_bound`; SIM117 in the async API probe and two test context blocks. The reported fixes are now source-committed.
- `compileall` and `git diff --check` produced no diagnostics in the developer-reported run.

**Corrective source commits after that run:**
- `7e51fb361f6e326a17e09b03b2c9fbf3088e66ae` — restores the legacy `_owned_process_check` compatibility alias without changing the generic process-binding callback used by native Product execution.
- `38431fb9d8f583b9cbfeb10dc73442b17122881f` — resolves the three Ruff findings in the process-binding implementation: future-annotation style, bounded exception handling, and a combined async context manager.
- `4aa759a66ff3dafc41913cea2ff5a4b041fa0882` and `107220f820bf7f837a381e1b1351767b2dc93b33` — resolve the three SIM117 findings in process-binding/composition tests.
- `42320a1e9a7bf0b7b719ce690adbae489808c6dc` — adds a regression asserting that the managed-process callback remains available under the legacy composition attribute. `27ecaf441329083dd42b7e0a5def41c766cb7d32` keeps that regression Ruff-compatible.

**Superseded status:** the initial 228-test run failed with one compatibility error and six Ruff findings. The corrective commits are listed above. The developer reran the complete validation against `2de76e991e4c0239d5e07885e88d856965dfbddb`; the result is recorded below.


## 2026-12-14 — User-owned ComfyUI process binding and Product auto-composition validation PASS

**Developer-reported local validation on source checkpoint `2de76e991e4c0239d5e07885e88d856965dfbddb`:**
- `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product_api.py'` — **6 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_user_process_binding.py'` — **7 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_user_process_composition.py'` — **4 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_execution_api.py'` — **12 tests, OK**.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — **229 tests, OK**.
- Targeted Ruff over the Product API, process binding, execution API, Backend composition and associated tests — **All checks passed**.
- Targeted `python -m compileall -q` — completed without diagnostics.
- Repository-root `git diff --check 91cd6fe0a86ba1e56f5fe7a563879021acf81517..HEAD` — completed without diagnostics.

The focused test runs are included in the wildcard discovery and must not be added to the 229 distinct suite count. This PASS accepts the Python regression and static-validation slice for user-owned process attachment, Product startup composition, execution-client compatibility and Product status API. Evidence is developer-reported; the assistant did not independently execute the commands.

**Scope not accepted by this validation:** Desktop process-selection/settings UI and status/disclosure rendering; actual model-backed Image/Video inference on a user's ComfyUI installation; real-world ComfyUI/Custom Node compatibility across model families; end-to-end Desktop asset dispatch; OS sandboxing, network-egress denial, filesystem confinement or atomic PID-to-socket security. The documented best-effort `ps`/`lsof` binding retains a local TOCTOU limitation.


## 2026-12-14 — ADR-144 / ADR-147 user-owned ComfyUI Product composition correction (DEVELOPER LOCAL VALIDATION PASSED)

Validated source checkpoint: `2de76e991e4c0239d5e07885e88d856965dfbddb` (fast-forward from `d4dfbaf7ec1959d91f07cd5402a71a6595f5773e`). Developer-reported local commands:
- `python -m unittest discover -s tests -p 'test_comfyui_native_workflow_product_api.py'` — 6 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_user_process_binding.py'` — 7 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_user_process_composition.py'` — 4 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_execution_api.py'` — 12 tests, OK.
- `python -m unittest discover -s tests -p 'test_comfyui_*.py'` — 229 tests, OK.
- Targeted `ruff check` across the native Product API, user-process binding, execution API, main composition and corresponding tests — All checks passed.
- Targeted `python -m compileall -q` across the same implementation/test files — completed without diagnostics.
- Repository root: `git diff --check 91cd6fe0a86ba1e56f5fe7a563879021acf81517..HEAD` — completed without diagnostics.

The focused suites overlap with the 229-test wildcard suite; test executions are not additive distinct cases. Evidence is developer-reported and was not independently executed by the assistant. This accepts the Python regression/static validation for the user-owned process binding and native Product API composition correction. It does not validate Desktop UI, live ComfyUI inference, image/video model compatibility, or OS isolation. Trusted Local Custom Nodes remain arbitrary code with the user's local privileges; no sandbox, network-egress denial or filesystem confinement is claimed.


## 2026-12-14 — Desktop ComfyUI readiness initial validation (FAILED; corrective source commits applied, rerun pending)

Developer-reported local Flutter validation against the initial readiness implementation:
- `dart format --output=none --set-exit-if-changed` reported 5 files changed/formatted (the files were not yet formatted).
- `flutter test test/comfyui_workflow_service_test.dart` — failed: tests reached `LocalBackendAuth.headers()` without native auth initialization. Two service tests failed for this test-isolation issue.
- `flutter test test/comfyui_workflows_screen_test.dart` — 3 widget tests failed due to vertical RenderFlex overflow at the fixed test viewport height.
- `flutter analyze` across the five touched Dart files — No issues found.
- `git diff --check 2de76e991e4c0239d5e07885e88d856965dfbddb..HEAD` — completed without diagnostics.

Corrective commits on main: `2cc0f83d290b91d3ed2306692ce5e18c0add6e18` injects a testable auth-header provider while preserving LocalBackendAuth as the production default; `b79f8c60b30379152ad5d1d30c43c4c3bacd9a29` makes status content vertically scrollable; `705d5467299071e7488d35b8f8a80038a94cda1e` supplies deterministic test-only auth headers. These are source corrections only; Flutter validation remains pending and no PASS is claimed.


## 2026-12-14 — Desktop ComfyUI readiness rerun (PARTIAL; one service test and formatting remain open)

Developer-reported local validation after the first readiness corrections, pulled from main at `e52fdec56f88447a1bf2fe9c55a0379efa995329`:
- `dart format --output=none --set-exit-if-changed` — reported four files requiring formatting; the formatter changed those files in the local working tree. Those local formatting changes were not part of the GitHub source checkpoint.
- `flutter test test/comfyui_workflow_service_test.dart` — **failed**: 1 of 3 tests failed because the malformed-status test omitted the injected test auth-header provider and called `LocalBackendAuth.headers()` before initialization. The first service test passed; the unavailable-Product test's StateError expectation also passed, but did not isolate auth from the intended error.
- `flutter test test/comfyui_workflows_screen_test.dart` — **3 tests passed**.
- `flutter analyze` across the five readiness files — **No issues found**.
- The command `git diff --check 2de76e991e4c0239d5e07885e88d856965dfbddb..HEAD` was present in the submitted command block, but no output/result was included; it is not recorded as passed.

Corrective source commit `7c466e70989e5b226e94c1f85ae77cc9d934a386` injects the deterministic test-only auth-header provider into both remaining service tests, ensuring the contract-validation test reaches response validation and the unavailable-status test reaches its intended HTTP error path. This correction has not yet been rerun locally. Formatting remains pending because the reported formatter changes were local-only and were not included in the source commit. No Desktop Flutter PASS is claimed.


## 2026-12-14 — Desktop ComfyUI readiness Flutter validation (TESTS AND ANALYSIS PASSED; FORMAT CHECK OPEN)

Developer-reported local validation after source correction `7c466e70989e5b226e94c1f85ae77cc9d934a386`, pulled with main at `007c9603d780b51867837645722fe90ad8467490`:
- `flutter test test/comfyui_workflow_service_test.dart` — **3 tests passed**.
- `flutter test test/comfyui_workflows_screen_test.dart` — **3 tests passed**.
- `flutter analyze` across the five readiness files — **No issues found**.
- `git diff --check 2de76e991e4c0239d5e07885e88d856965dfbddb..HEAD` — command was included in the submitted run and emitted no diagnostics.
- `dart format --output=none --set-exit-if-changed` — **not clean**: formatter reported four of the five files as needing formatting (`comfyui_workflows_screen.dart`, `settings_hub_screen.dart`, `comfyui_workflow_service_test.dart`, `comfyui_workflows_screen_test.dart`). Because output mode was `none`, this check did not apply those formatting changes to the tracked source.

The earlier service-test defect is resolved: both remaining service cases now inject deterministic test headers, and all six focused Flutter tests pass. Flutter analysis is clean. This is a partial acceptance of the Desktop readiness behavior and static analysis; formatting is still open, so the complete Desktop readiness validation is not marked PASS. Evidence is developer-reported and was not independently executed by the assistant.


## 2026-12-14 — Batch G Desktop native ComfyUI workflow import/dispatch (PENDING LOCAL VALIDATION)

**Source checkpoint:** `3a13fd615ab9cf7d344e72f6fd7cfcbb04f34c65` (Desktop source/test commits listed in ADR-144).

**Scope:** Desktop native ComfyUI workflow import and Product dispatch. The implementation adds API-format JSON parsing with a 16 MiB bound, authenticated POST to the fixed local endpoint, image/video task selection, explicit output-node IDs, request/conversation identity, bounded timeout, strict response validation and transient asset-reference display. The selected graph is forwarded unchanged; no app-owned model-family, workflow-template or node admission catalog is introduced.

**Required developer-local commands** (from `desktop/` unless noted):
- `flutter test test/comfyui_workflow_service_test.dart`
- `flutter test test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- From repository root: `git diff --check 1e85c755faaee0388a8eb60d5ffdeb13bcd2c13d..HEAD`

**Status: PENDING.** The assistant environment does not have Flutter/Dart installed, and no developer-local command output has been supplied for this checkpoint. No test, analyzer or diff-check PASS is inferred. The focused service tests cover graph parsing, image/video dispatch, request payload and response validation; widget tests cover import, dispatch, unavailable-state blocking and duplicate output IDs.

**Known scope limits:** returned asset metadata is displayed, but inline media preview/export and Desktop publication into an existing Chat transcript are not implemented by this increment. Real model-backed inference across model families remains dependent on the user's actual ComfyUI model/workflow/nodes and is not established by contract tests.


## 2026-12-14 — Batch G Desktop native workflow first developer validation (PARTIAL FAILURE; FIX COMMITTED; RERUN PENDING)

Developer-reported results against the initial Desktop import/dispatch source:
- `flutter test test/comfyui_workflow_service_test.dart` — **8 tests passed**.
- `flutter test test/comfyui_workflows_screen_test.dart` — **failed to compile**: `FilePicker.platform` is not present in the resolved `file_picker 12.1.2` API.
- Targeted `flutter analyze` — **1 error and 1 info**: the same removed `FilePicker.platform` getter and deprecated `DropdownButtonFormField.value`.
- `git diff --check 1e85c755faaee0388a8eb60d5ffdeb13bcd2c13d..HEAD` — completed with no diagnostics.

Corrective commit `c54053eedd4d6695d1a2ab457264f11aba6c7385` changes the picker to the v12 static `FilePicker.pickFile()` API and reads bytes through `PlatformFile.readAsBytes()`; it also changes the dropdown to `initialValue`. This correction is source-committed but has not yet been rerun locally. Therefore the Batch G Desktop slice remains **PENDING**, not accepted. The package-version notices about newer incompatible versions are informational and were not treated as failures.


## 2026-12-14 — Batch G Desktop native workflow widget-test follow-up (FAILURE RECORDED; TEST FIX COMMITTED; RERUN PENDING)

Developer-reported local validation against main checkpoint `5e90dcf87e6108e58bec60a7b2045bbd52ade8c8`:
- From `desktop/`, `flutter test test/comfyui_workflow_service_test.dart` — **8 tests passed**.
- From `desktop/`, `flutter test test/comfyui_workflows_screen_test.dart` — **failed: 3 widget tests**. The test viewport was 800×600; the import button was located below the visible viewport (reported centers at y=670 and y=710). The tests tapped the off-screen import/execute controls and attempted to interact with an off-screen output-node field. The resulting `No element` and missing-node assertions were downstream effects of those missed interactions.
- Targeted `flutter analyze` for the workflow service, screen and two test files — **No issues found**.
- Repository-root `git diff --check 1e85c755faaee0388a8eb60d5ffdeb13bcd2c13d..HEAD` — completed without diagnostics.

The screen intentionally uses a `SingleChildScrollView`; the failing widget tests did not scroll controls into the viewport before tapping or entering text. The test harness is corrected to call `ensureVisible` and settle scrolling before each interaction. This is a test-only correction; no production screen behavior or execution contract is changed. The corrected widget suite has not yet been rerun. **Status remains PENDING; no Desktop widget-test PASS is claimed.** Package notices about newer versions incompatible with the current dependency constraints are informational and are not validation failures.

## 2026-12-14 — Batch G Desktop native ComfyUI workflow validation PASS

Developer-reported local validation against source checkpoint `ede29fdbfdd2b80576d87731297f0ed820a59958`:

- From `desktop/`: `flutter test test/comfyui_workflow_service_test.dart` — **8/8 tests passed**.
- From `desktop/`: `flutter test test/comfyui_workflows_screen_test.dart` — **5/5 widget tests passed**.
- From `desktop/`: targeted `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart` — **No issues found**.
- From repository root: `git diff --check 5e90dcf87e6108e58bec60a7b2045bbd52ade8c8..HEAD` — completed without diagnostics.

The earlier widget-test failures were caused by interactions targeting controls outside the 800×600 test viewport. Commit `ede29fdbfdd2b80576d87731297f0ed820a59958` updated the tests to scroll controls into view before tapping or entering text. The developer reran the focused suites after fast-forwarding to that commit; all reported checks now pass.

This PASS is limited to the Desktop native-workflow service/screen tests and targeted static analysis. It does not establish real ComfyUI inference across model families, inline media preview/export, or full Desktop-to-Chat asset publication. Dart formatting was not part of the requested validation and is not a blocker.

## 2026-12-14 — Batch G ComfyUI native workflow asset retrieval and Desktop presentation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source commits:** `6ba72c220050a792f2c97ffbcb573dcb374dd606`, `6c76dd83b2042b6fdbfd9d37d83552801c9bbd6d`, `c15141230bc740ee11573ad1b8fc3e24e9555fca`.

**Scope implemented:** Desktop now retrieves generated native-workflow image/video bytes through the existing authenticated Chat asset APIs, binding every retrieval to the exact request and conversation IDs. Asset IDs are task-specific and validated before transport. Responses require the expected image/video MIME types, are streamed with a 256 MiB aggregate byte ceiling and 90-second inactivity/operation deadlines. The workflow screen previews image outputs, provides explicit image/video export, and opens exported video with the system player. Outputs remain transient; no implicit persistence or transcript publication is introduced.

**Required developer-local validation (from `desktop/`):**
- `flutter test test/comfyui_workflow_service_test.dart`
- `flutter test test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`
- From repository root: `git diff --check 47c9805e68bfac1efbc523b3a6e269135b443971..HEAD`

**Status: PENDING.** No local Flutter test, analyzer or diff-check result has been supplied for these commits. The assistant did not run Flutter/Dart validation. Do not treat the source commits as a validation PASS.

**Remaining scope:** inline video playback (current UI offers metadata plus explicit export/open in the system player), publication into the ordinary Chat transcript with durable conversation lifecycle, and real model-backed ComfyUI image/video inference across representative user-selected model families remain open. No model-family coverage is inferred from transport tests.

## 2026-12-14 — Batch G ComfyUI native workflow asset retrieval and Desktop presentation (LOCAL VALIDATION PASS)

**Source commits:** `6ba72c220050a792f2c97ffbcb573dcb374dd606`, `6c76dd83b2042b6fdbfd9d37d83552801c9bbd6d`, `c15141230bc740ee11573ad1b8fc3e24e9555fca`.

**Developer-reported local evidence (after fast-forward to `f374031940b3de93bd443c4408a5edbda557ac24)):**
- From `desktop/`: `flutter test test/comfyui_workflow_service_test.dart` — **11 tests passed**.
- From `desktop/`: `flutter test test/comfyui_workflows_screen_test.dart` — **6 tests passed**.
- From `desktop/`: targeted `flutter analyze` across the service, screen and their two test files — **No issues found**.
- From repository root: `git diff --check 47c9805e68bfac1efbc523b3a6e269135b443971..HEAD` — completed with no diagnostics.
- Total focused Flutter tests: **17 passed**.

**Status: PASS for this focused Desktop asset retrieval / image preview / explicit export slice.** Evidence is the developer-provided local command output; the assistant did not independently execute Flutter.

**Scope limitations remain:** video is exported and handed to the system player, not played inline; output is not published as a normal Chat transcript message and is not made durable automatically; real model-backed ComfyUI image/video inference and representative model-family qualification remain unvalidated.

## 2026-12-14 — Batch G ComfyUI output publication into Chat transcript (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source commits:** `e21328d35cc3272158d5dab3494d19edd209f200`, `6c1233040532be08c3dc83a520d98807999c291f`, `4992a6f50bbe33b1c0ad9ec654d27d2ad83743bd`, `c29800248f4df590f7ac70dba4de6f273b20b6c8`.

The ComfyUI workflow screen now obtains the real active Chat conversation ID before dispatch, binds execution and asset retrieval to that conversation, and appends opaque image/video asset markers to the existing transcript API using the exact request ID. The AgentShell refreshes only the still-active conversation after successful publication. Publication failure is surfaced separately and can be retried idempotently without re-executing the workflow. The timeline now renders every video marker in one assistant message, matching its existing multi-image marker behavior. Assets remain transient; no implicit save or Workspace mutation was added.

**Validation commands to run from `desktop/`:**
- `flutter test test/comfyui_workflow_service_test.dart`
- `flutter test test/comfyui_workflows_screen_test.dart`
- `flutter test test/widgets/conversation_timeline_test.dart`
- `flutter analyze lib/main.dart lib/screens/settings_hub_screen.dart lib/screens/comfyui_workflows_screen.dart lib/widgets/conversation_timeline.dart test/comfyui_workflows_screen_test.dart test/widgets/conversation_timeline_test.dart`

Then from repository root run `git diff --check d526093398d6c84ffbafc9a50ca68e9017127a28..HEAD`. No local Flutter validation has been supplied for this increment; **do not treat source commits or GitHub Actions as a PASS**. Real ComfyUI model-backed inference and representative image/video family qualification remain open.

### Batch G transcript-publication implementation follow-up — source corrected, validation still pending

The final source state also includes these corrective/integration commits: `1dcda16f908bd52bf0859487ad0fd6e30462cc83` and `4e634f19b9207c9f181909b0211bc6eef9dca34c` (complete and newline-delimit marker publication), `0f5f2afb40f49a9432302613ae7852859236ab42` and `9c3905dece8743ae5d66f9701bc8e9780c58dc90` (multi-video timeline restoration and stable card keys), and `c71effc88240116c7b428aee8c362f89dc104070` (final transcript-publication and retry tests). The resulting source diff from base `d526093398d6c84ffbafc9a50ca68e9017127a28` is limited to the six Desktop source/test files plus the seven documentation files listed in the compare result. Local Flutter tests/analyzer have not yet been run.

### Batch G transcript-publication integration — first local validation attempt

User-reported local evidence (macOS, Flutter):
- `flutter test test/comfyui_workflow_service_test.dart`: **11 tests passed**.
- `flutter test test/comfyui_workflows_screen_test.dart`: **blocked at Dart compilation** because the newly added `task_service.dart` import lacked a terminating semicolon. This was a source defect, not a test assertion failure.
- `flutter test test/widgets/conversation_timeline_test.dart`: **31 tests passed**.

Correction committed on `main`: `69b2bac1c324279257222e310ec2eefa005479cd` (`fix(comfyui): terminate task service import`). The screen test and targeted analyzer must be rerun against this correction before this integration can be accepted. Dependency update notices from `flutter pub get` were informational and are not treated as failures.

### Batch G transcript-publication integration — local validation accepted (2026-12-14)

User-reported macOS Flutter validation after pulling correction `69b2bac1c324279257222e310ec2eefa005479cd`:
- `flutter test test/comfyui_workflow_service_test.dart`: **11 tests passed** (previously reported in the immediately preceding run; no source changes to this service test scope were made for the import correction).
- `flutter test test/comfyui_workflows_screen_test.dart`: **7 tests passed**.
- `flutter test test/widgets/conversation_timeline_test.dart`: **31 tests passed** (reported in the preceding run; no changes to that timeline source/test scope followed).
- Targeted `flutter analyze` over six Desktop source/test files completed with **13 info-level lints only**, zero errors and zero warnings. Findings were `use_null_aware_elements` in `lib/main.dart` and `unnecessary_underscores` in the timeline test; no format gate is required for this batch.

The focused publication integration is accepted based on these local test results. No `git diff --check` result was supplied for this follow-up, so it is not recorded as passed. Real ComfyUI model-backed image/video inference and representative model-family qualification remain open.

## 2026-12-14 — Batch G Conversation Timeline inline video playback (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source commits:** `10b98e8a4a00316d70b10b9bea07dbdd63e89219`, `a6239559b17063e5ecf6f864767bbeadc920ce3d`, `09382cce4bae2f098d09df4bb5d42199289fa5c7`, `7615c38d35a13ce1ccc7692e5aaf35eee3fbaecd`, `608445c6f3ae90ddc1fd238ec761b1692f4f310f`, `547b9c4f0d5b42fbcacc31aa1ae8251d65b45916`.

**Scope:** Add inline playback for generated Chat video assets with play/pause and scrubbing, while retaining explicit Save / Open. The player stages the already-retrieved bytes in an isolated OS temporary directory and deletes that directory when disposed. Playback does not auto-start and does not add persistent asset storage. The existing transcript request/conversation ownership check remains the source of the bytes.

**Required developer-local validation:** from `desktop/`, run `flutter pub get`, `flutter test test/widgets/conversation_timeline_test.dart`, and `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`. Then from repository root run `git diff --check ae92e8a68ca6a17a1733f6228627b155576a7a90..HEAD`.

**Status: PENDING.** The assistant did not run Flutter/Dart validation. Do not treat source commits or GitHub Actions as a PASS. Record the generated `desktop/pubspec.lock` change from `flutter pub get` as part of the developer's local dependency resolution and report any resolver/analyzer/test errors before acceptance.

**Platform boundary:** the repository currently contains a macOS Desktop target. `video_player` provides macOS playback through its endorsed AVFoundation implementation; this batch does not add Linux/Windows targets or claim those platforms are supported. Actual MP4/AVI codec support remains dependent on the host AVFoundation implementation; unsupported formats retain the Save / Open fallback.
## 2026-12-14 — Batch G inline video playback local Flutter validation

Developer-reported evidence: `flutter test test/widgets/conversation_timeline_test.dart` passed (31 tests). `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart` completed with 13 info-level lint findings and no errors or warnings. `flutter pub get` resolved `video_player 2.14.1` and its platform packages; 27 newer package versions were reported as incompatible with current constraints, informational only. The reported `git diff --check ae92e8a68ca6a17a1733f6228627b155576a7a90..HEAD` found one extra blank line at EOF in each of five documentation files. Those EOF whitespace defects are corrected in this commit; rerun diff-check after pulling before recording it as PASS. The generated local `desktop/pubspec.lock` was not present in the GitHub branch at validation time and still needs to be supplied/committed. No formatter was run or required.


## 2026-12-14 — Batch G Desktop-selected ComfyUI process attachment (SOURCE COMMITTED; VALIDATION PENDING)

**Source commits:**
- `c37fe94809ad4587eebe609604aaf93285dfed79` — authenticated Backend attachment route and shared attachment/execution admission lock.
- `b14b0f91b72e4c40dea899d9c5a8d820ecb8e0f5` — Backend attachment consent, composition, replacement and active-execution regressions.
- `89da154c635cd98068d9f6cf113d5a4f06ccb4cc` — Desktop attachment transport client.
- `b32170596fb48821f18c47a2c8316f8f506841b4` — Desktop PID/port and Trusted Local consent UI.
- `8c71b34f84ab7f161fbafe2883ae68fc9b71da69` — Desktop attachment UI regression.
- `25e73b51620e4e865542cc2f1c526e8614718efc` — Desktop attachment transport regression.
- `d3c6e253c2169688338fc8c368eefa3239dd49ed` — initializes the unavailable Product state in the successful attachment API fixture.
- `cdf91eba4a0b2606c90f6e8ebc9f482b914935d8` — requires the exact image/video capability pair in the Desktop attach response.
- `3e2742d09582bf570a0361d6b5b4ef3cc106b138` — keeps the attachment API implementation within project source conventions.

**Required developer-local validation:**

From `backend/`:
- `python -m unittest tests.test_comfyui_native_workflow_product_api tests.test_comfyui_user_process_binding tests.test_comfyui_user_process_composition`
- `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`
- `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`

From `desktop/`:
- `flutter test test/comfyui_workflow_service_test.dart`
- `flutter test test/comfyui_workflows_screen_test.dart`
- `flutter analyze lib/services/comfyui_workflow_service.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`

From repository root:
- `git diff --check f66911eeb26ddc792817bb59cd25c5d86356ca35..HEAD`

**Status: PENDING.** The assistant did not run Python, Ruff, compileall, Flutter tests/analyze or local Git diff-check. Do not treat source commits or GitHub Actions as a local validation PASS. The prior 31-test Conversation Timeline result remains valid only for the earlier inline-player test scope; it does not validate this new process-attachment UI/API.

**Separate dependency artifact:** `desktop/pubspec.yaml` already declares `video_player: ^2.14.1`, but `desktop/pubspec.lock` on `main` still does not contain the package. The developer reported successful local `flutter pub get`; the exact generated lockfile has not been supplied and must not be reconstructed by guesswork.

## 2026-12-14 — Batch G Desktop ComfyUI process attachment — first local validation (PARTIAL FAILURE; FIX COMMITTED; RERUN PENDING)

Developer-reported macOS validation:
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **233 tests passed**.
- From `backend/`, targeted `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- From `backend/`, targeted `python -m compileall -q ...` — completed without diagnostics.
- From `desktop/`, `flutter test test/comfyui_workflow_service_test.dart` — **13 tests passed**.
- From `desktop/`, `flutter test test/comfyui_workflows_screen_test.dart` — **3 widget tests failed** with Flutter's ListTile background/ink assertion. The Trusted Local `CheckboxListTile` was inside the decorated _Panel without its own Material ancestor.
- Targeted `flutter analyze` across the ComfyUI service/screen and test files — **No issues found**.
- Repository-root `git diff --check f66911eeb26ddc792817bb59cd25c5d86356ca35..HEAD` — completed without diagnostics.

Corrective source commit: `eb4dffe6e2d49189f758d855a33d9db1003fc8e3` wraps the Trusted Local consent tile in a transparent `Material`, preserving the panel decoration while providing the proper ink/material surface. This correction has **not yet been rerun locally**. The process-attachment Desktop slice remains **PENDING**, not accepted. No formatter was run or required.


## 2026-12-14 — Batch G Desktop ComfyUI process attachment UI validation accepted

Developer-reported local validation after pulling the Trusted Local consent-tile Material correction:
- From desktop/, flutter test test/comfyui_workflows_screen_test.dart — **8 tests passed**.
- From repository root, git diff --check f66911eeb26ddc792817bb59cd25c5d86356ca35..HEAD — completed without diagnostics.

This accepts the focused process-attachment screen regression. The earlier user-reported Backend ComfyUI suite (233 tests), Desktop workflow service suite (13 tests), targeted Ruff, compileall and Flutter analyze remain the evidence for their respective source scopes. No new local validation is inferred for later commits.

## 2026-12-14 — Batch G ComfyUI native video metadata envelope alignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commits:
- 80fdc2c378ad8b62b4afc9f7867d6bdcf0abf6d6 — aligns transient Chat video metadata limits with the common ComfyUI output-inspection envelope.
- 2e0d9248626a4d3c6b8a31a78926b1a675e193eb — removes legacy 1280px / 24 FPS / 121-frame restrictions from user-owned native ComfyUI video publication and preserves fractional frame rates.
- 2707c031824ff1cd5b6adcebfdf6b4dec0e9f1a1 — covers high-resolution and fractional-rate asset metadata.
- e6adbed067982b4d89e2e48cea78e544da28a592 — covers native ComfyUI video API publication at 3840×2160, 23.976 FPS and 240 frames.

The user-owned ComfyUI graph path now accepts video metadata within the already-enforced common inspector envelope: dimensions up to 16,384, frame rates up to 240 FPS, up to 1,000,000 frames and duration up to six hours. Fractional FPS is retained instead of truncated. Existing request/conversation ownership, supported AVI/MP4 signatures, 256 MiB per-asset and 512 MiB aggregate storage limits remain in force. This does not broaden the separate managed Wan/CogVideoX generation profiles or claim new container/codec support.

Required developer-local validation from backend/:
- python -m unittest discover -s tests -p test_chat_video_asset_manager.py
- python -m unittest discover -s tests -p test_comfyui_native_workflow_product_api.py
- python -m unittest discover -s tests -p test_comfyui_*.py
- ruff check agent/inference/chat_video_asset_manager.py api/comfyui_native_workflow_product.py tests/test_chat_video_asset_manager.py tests/test_comfyui_native_workflow_product_api.py
- python -m compileall -q agent/inference/chat_video_asset_manager.py api/comfyui_native_workflow_product.py tests/test_chat_video_asset_manager.py tests/test_comfyui_native_workflow_product_api.py

From repository root:
- git diff --check f44f5408b8a6d6ef80ce8440be159a824a5e613f..HEAD

Status: PENDING. Source and regression tests are committed, but these commands have not been run in the developer's local environment. No PASS or model-backed inference qualification is claimed.


Follow-up test-fixture correction: commit d3e0bbfe3678b8db4a099a06cc361f8b74fffdb6 uses an actual MP4 ftyp byte signature in the API regression fixture and wraps the long assertion. The validation status remains PENDING; the required local commands above are unchanged.


Numeric-input hardening follow-up: commits 1885bca4a0031320d91abf6aadeb3bd36009bd37, ab8099040b391d56755a6330af7de208f35a18b3 and df47da539b54fd7bb3eef30cd5bb3b3c17fc78b add overflow-safe finite-number validation for transient video metadata and a regression for extremely large integer FPS. The focused local validation status remains PENDING; run the commands in the Batch G metadata-envelope section against the latest main.


## 2026-12-14 — Batch G native ComfyUI video envelope: developer validation results

Developer-reported local results against the native video metadata envelope implementation:
- `python -m unittest discover -s tests -p "test_chat_video_asset_manager.py"` — **12 tests passed**.
- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **11 tests passed**.
- `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **234 tests passed**.
- Targeted `python -m compileall -q ...` — completed without diagnostics.
- `git diff --check f44f5408b8a6d6ef80ce8440be159a824a5e613f..HEAD` — completed without diagnostics.
- Targeted Ruff initially reported one `PYI041` finding on the `fps: int | float` annotation. Source correction commit `3118f3f12a56eefc2373805b28152003b7265b32` changes the annotation to `float` while runtime validation continues to accept exact integers and floats.

**Status:** Unit/API tests, compileall and diff-check are accepted based on developer output. Ruff is **PENDING RE-RUN** after commit `3118f3f12a56eefc2373805b28152003b7265b32`; do not mark it passed until a clean rerun is reported.

Ruff follow-up result (developer-reported, after commit 24c7e19987ca1dc325a1c227b8d4fa002a1600db):
- From `backend/`, `ruff check agent/inference/chat_video_asset_manager.py api/comfyui_native_workflow_product.py tests/test_chat_video_asset_manager.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.

**Status:** The metadata-envelope source increment's reported focused validation is now complete: 12 asset-manager tests, 11 native API tests, 234 ComfyUI wildcard tests, targeted Ruff, compileall and repository-root diff-check all passed. The 12 + 11 focused tests are included within the 234-test wildcard suite and must not be summed as distinct tests. Evidence is developer-reported; the assistant did not independently execute these commands. This does not establish real model-backed inference or qualification across representative user-selected ComfyUI model families.

## 2026-12-14 — Batch G native ComfyUI execution idempotency (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commits:
- `50dde4488ce93a1d00d0cb97452a3f613f276d3c` — bind request IDs to a deterministic request fingerprint, replay successful exact retries, and reject conflicting or terminal request-ID reuse.
- `e725076df633117833ed885a42f04fce3adc177c` — add API regressions for cached response replay without duplicate execution/asset creation and conflicting payload reuse.
- `d003a07215f2f7ae79fc8bc0872c9efd865ef0af` — align successful response replay expiry with the shortest transient Chat asset retention.
- `de283a2f8a5b89d0dfb756cb75eb64ef3ece5b12` — add regression coverage that expired replay never returns stale asset references or reruns inference.
- `6df7a57afe995a998dc4b0eff5dd6dc1a4e9cc50` — start the replay TTL before asset registration so every cached reference expires no later than the earliest transient asset, and harden ledger expiry pruning against malformed timestamps.
- `c59653707ce55f8872a14acd3b89ea3ce81d64d9` — make the six-hour tombstone expiry comparison safe for very large integer timestamps.
- `863074dc24770cdbf9d6d6f605350c4ad9f3c2c4` — reject non-finite cached-response expiry timestamps.
- `9f726273e9e7174839890a78e54885f71513ebe8` — compare persisted fingerprints without assuming internal ledger values are hashable.
- `2c56492b5a492d2c466801ea25000fa706812305` — Desktop accepts HTTP 200 exact-replay responses as well as initial HTTP 201 responses.
- `f703df1846a0df0f28c8f96ae2a0ec05d27b9ad1` — add a Desktop service regression for the HTTP 200 replay contract.

The request fingerprint covers task, graph content, ordered output-node IDs, conversation ID and timeout. The process-local ledger is bounded to 64 entries; request-ID tombstones are retained up to six hours, while cached successful responses expire at the minimum transient Chat asset TTL (currently 15 minutes). After response expiry, the ID is rejected instead of replaying stale asset references or executing the graph again. This does not claim durable or distributed exactly-once execution; Backend restart clears the ledger.

Required developer-local validation from `backend/`:
- `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"`
- `python -m unittest discover -s tests -p "test_comfyui_*.py"`
- `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`
- `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py`

From `desktop/`:
- `flutter test test/comfyui_workflow_service_test.dart`
- `flutter analyze lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart`

From repository root:
- `git diff --check 02604a5d0401dee3e282de26f733d74f93134931..HEAD`

**Developer-reported local results (2026-12-14):**
- Backend focused API suite: `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **14 tests passed**.
- Backend ComfyUI suite: `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **237 tests passed**.
- Backend Ruff: `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- Backend compileall: `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- Desktop service tests: `flutter test test/comfyui_workflow_service_test.dart` — **14 tests passed**.
- Desktop analyze: `flutter analyze lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart` — **No issues found**.
- Repository-root diff-check: `git diff --check 02604a5d0401dee3e282de26f733d74f93134931..HEAD` — no diagnostics.

**Status: PASS for the recorded local validation scope.** These results were supplied by the developer; the assistant did not independently execute them. The 14 focused Backend tests are included in the 237-test ComfyUI suite and must not be added as separate tests. This validates the request-idempotency and Desktop HTTP 200 replay contract; it does not establish durable/distributed exactly-once behavior or real model-backed inference across ComfyUI video model families. GitHub Actions is not local acceptance evidence.


## 2026-12-14 — Batch G native ComfyUI API task cancellation: developer-local validation PASS

Developer-reported local results against main HEAD `674111e6a3eaee3dfe0d5a2bec3949c1df692d12`:
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **15 tests passed**.
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **238 tests passed**. The 15 focused API tests are included in this wildcard suite and are not additive.
- From `backend/`, `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- From `backend/`, `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- From repository root, `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` — completed without diagnostics.

**Status: PASS for the local API cancellation regression and targeted static-validation scope.** Results were supplied by the developer; the assistant did not independently execute the commands. The earlier regression fixture SyntaxError and failed validation remain historical evidence; the corrected fixture is covered by this successful rerun. This validates API request-task cancellation cleanup and test/static checks only. It does not establish live ComfyUI runtime behavior, model-backed inference, or qualification across Image/Video model families.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression: developer-local rerun

Developer-reported results against the pre-style-fix TCP regression source on main (`f220918a7eeb4252f184fa264134e5111c65ec59`):
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **18 tests passed**.
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **241 tests passed**. The 18 focused API tests are included in this wildcard suite and are not additive.
- Targeted `python -m compileall -q tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- Repository-root `git diff --check 00785fdcfba9c9a63df42383e2192970aebae260..HEAD` — completed without diagnostics.
- Ruff `ruff check tests/test_comfyui_native_workflow_product_api.py` — **failed with one I001 import-order finding**.

Source-only style correction commit: `2cf048c697556244a03b83821f77cfe80cacc357` separates the standard-library and third-party import groups. No production code or test behavior changed.

**Status:** TCP regression tests, compileall and diff-check are accepted as developer-reported PASS for the tested source revision. Ruff is **PENDING RE-RUN** after the style correction. The TCP test uses Uvicorn over loopback with a fake execution client; it does not prove Flutter-originated disconnect, live ComfyUI process cancellation, real inference, or model-family compatibility. The assistant did not independently execute the developer's local commands.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression: second Ruff rerun and correction

Developer-reported rerun after commit `2cf048c697556244a03b83821f77cfe80cacc357`:
- `git pull --ff-only origin main` fast-forwarded the local checkout to `306987f0c53a59923cde42b346fe9bb91be78b16`.
- `ruff check tests/test_comfyui_native_workflow_product_api.py` still failed with I001. The previous edit had left a blank line between `import uvicorn` and `from fastapi`; Ruff expects these third-party imports in one contiguous group.
- Repository-root `git diff --check 00785fdcfba9c9a63df42383e2192970aebae260..HEAD` emitted no diagnostics.

Corrected the third-party import grouping in source commit `6079ed9c0ab9ee373382578973d9707bb5e687c4`: the standard-library group remains separated, while `import uvicorn` and the FastAPI imports are contiguous. This is a test-file style-only change; production behavior and test logic are unchanged.

**Status:** Ruff is **PENDING RE-RUN** against commit `6079ed9c0ab9ee373382578973d9707bb5e687c4`. Do not infer a pass from the source edit. Previously reported 18 focused API tests and 241 ComfyUI tests passed on the pre-style-fix source; no new test execution is reported here. TCP test scope remains Uvicorn loopback transport with a fake execution client, not real ComfyUI inference or Flutter-originated disconnect.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression: post-import-fix local validation

Developer-reported local results after source correction `6079ed9c0ab9ee373382578973d9707bb5e687c4`:
- From `backend/`, `ruff check tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- From repository root, `git diff --check 00785fdcfba9c9a63df42383e2192970aebae260..HEAD` — completed with no diagnostics.
- The developer did not provide the exact local HEAD SHA.

The 18 focused API tests and 241 ComfyUI wildcard tests were reported passing on the pre-style-fix TCP regression source; the final source change only corrected third-party import grouping, so those test results are recorded against that earlier revision, not represented as a fresh rerun. The earlier compileall result was also from the pre-final-style-fix revision. **Status: PASS for the newly reported Ruff and diff-check scope; TCP regression test rerun after the import-only correction is not reported.** The Uvicorn loopback test uses a fake execution client and does not prove Flutter-originated disconnect, live ComfyUI process cancellation, real inference, or model-family compatibility. Results are developer-reported; the assistant did not independently execute local commands.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression: post-import-fix test rerun

Developer-reported local results after the final third-party import-grouping correction in source commit `6079ed9c0ab9ee373382578973d9707bb5e687c4`:
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **18 tests passed**.
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **241 tests passed**. The 18 focused API tests are included in this wildcard total and are not additive.
- Earlier post-correction checks: `ruff check tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**; repository-root `git diff --check 00785fdcfba9c9a63df42383e2192970aebae260..HEAD` — no diagnostics.
- The developer did not provide the exact local HEAD SHA.

**Status: PASS for the developer-reported focused API and ComfyUI suites, targeted Ruff and repository diff-check.** The 18-test API suite includes the Uvicorn loopback TCP disconnect regression; the 241-test wildcard suite also includes those focused tests. The test runs Uvicorn on loopback with a fake execution client and verifies disconnect propagation/cancellation signalling and terminal progress. It does not prove Flutter-originated TCP disconnect, cancellation of a live ComfyUI process/inference, or model-family compatibility. The assistant did not independently execute the local commands. Historical failures and corrections above remain preserved.


## 2026-12-14 — Batch G inline video staging cancellation hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Conversation Timeline now checks widget liveness after temporary-directory creation and after writing the staged video bytes. If the player is disposed during either asynchronous staging boundary, it deletes the temporary directory and returns before constructing a native `VideoPlayerController`. Injectable temporary-directory and controller factories make this race deterministic in the widget regression. This is lifecycle/resource cleanup only; it does not change asset ownership, playback platform support, codec support or model-family claims.

Source commit: `e0b039fe209a91fdadbc9f05f418384fb3250b20`. Regression commit: `c75aecd975013d4aa5e63952980b3175e7563881`.

Required developer-local validation from `desktop/`:
- `flutter test test/widgets/conversation_timeline_test.dart`
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`

From repository root:
- `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD`

**Status: PENDING.** The assistant did not run Flutter tests, analyzer or local diff-check. Existing 31-test Conversation Timeline evidence predates this new disposal-race regression and is not post-change validation. `desktop/pubspec.lock` exists on `main` but does not contain `video_player`, despite `desktop/pubspec.yaml` declaring `video_player: ^2.14.1`; dependency lock resolution remains outstanding and must come from an actual `flutter pub get`, not a guessed lockfile edit.


Implementation follow-up: source formatting commit `55afe67ea49e8d8965acf62af464aebabb107dac` and stronger test synchronization commit `c3f221ca7cab94402405e3085f55abd86bc00413` are also on `main`. The regression now asserts the delayed directory factory was actually entered before disposing the player, preventing a false-positive test that could otherwise skip the staging path.


## 2026-12-14 — Batch G inline video staging regression: first developer-local validation (FAILED; correction committed, rerun pending)

Developer-reported `flutter pub get` completed successfully. `flutter test test/widgets/conversation_timeline_test.dart` reached the new `removes staged video directory when player is disposed before setup` regression but failed at the final filesystem assertion: the temporary directory still existed. The targeted `flutter analyze` completed with 12 info-level `unnecessary_underscores` lints and no reported errors/warnings; `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD` emitted no diagnostics. The test failure is retained as evidence. The test now explicitly pumps the fake-async continuation after completing the delayed directory future before waiting for real filesystem cleanup (test commit `5be52c5ff11aa65d7090484c117119e18490490d`). This is a test synchronization correction, not yet validated. Re-run the focused widget suite and analyzer. `flutter pub get` output alone does not establish that the generated `desktop/pubspec.lock` has been committed to `main`; confirm with `git status --short` and `git diff -- desktop/pubspec.lock`, then commit the actual generated lockfile if changed.


## 2026-12-14 — Batch G inline video staging cleanup regression: deterministic cleanup seam (LOCAL VALIDATION PENDING)

The second developer-local run again failed the final temporary-directory existence assertion after all 31 preceding Conversation Timeline tests passed. The previous pump-only correction did not resolve the fake-async/filesystem timing issue. The cleanup path now accepts an injectable `ConversationVideoTemporaryDirectoryCleanup`; production continues to use asynchronous `Directory.exists`/`Directory.delete`, while the widget regression injects synchronous deletion and asserts that the post-dispose cleanup branch was invoked exactly once, no controller was constructed, and the directory no longer exists. Source commit `851a6f6c10b656b5bbcb6566fc87dff927e9edcd`; regression commit `83f107c5458f0456fccf236cb112148e99545d4c`. This correction has not yet been run locally. The two failed runs remain recorded and are not overwritten. Developer-reported analyzer output contained 12 info-level `unnecessary_underscores` lints and no errors; diff-check emitted no diagnostics. `flutter pub get` changed the local `desktop/pubspec.lock`, but the developer's output does not include its diff/content, and the GitHub `main` lockfile still lacks `video_player`; do not commit an inferred lockfile. The working tree also contains numerous unrelated backend data/artifacts and generated macOS files; preserve them and stage only explicitly reviewed files.


## 2026-12-14 — Batch G Conversation Timeline inline video staging cleanup regression (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local validation on the pulled `main` checkpoint:
- Command: `cd desktop && flutter test test/widgets/conversation_timeline_test.dart --reporter expanded`
- Result: **32 tests passed**, including `removes staged video directory when player is disposed before setup`.
- Command: `cd desktop && flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`
- Result: completed with 12 info-level `unnecessary_underscores` lints; no errors or warnings were reported.
- Command: `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD`
- Result: no diagnostics.
- Lockfile check: `git diff --numstat -- desktop/pubspec.lock` and `git diff -- desktop/pubspec.lock` produced no output; no lockfile change was reported in this validation.

This accepts the deterministic post-dispose temporary-directory cleanup regression at the Flutter widget-test level. The analyzer findings are informational and were not treated as blockers. The developer did not provide the exact local HEAD SHA or `git status --short`; neither is inferred. This does not establish native video playback across platforms, live ComfyUI inference, or Image/Video model-family qualification. The prior failed cleanup runs remain historical evidence.


## 2026-12-14 — Desktop video_player dependency resolution (DEVELOPER-REPORTED PASS)

Developer ran `flutter pub get` from `desktop/`; output ended with `Got dependencies!`. The generated lockfile diff added the direct `video_player 2.14.1` dependency and its Android, AVFoundation, platform-interface and web packages, with the exact package hashes/versions emitted by Pub. The same generated diff updated the Dart SDK constraint to `>=3.13.0 <4.0.0` and Flutter SDK constraint to `>=3.47.0`. The output reported 27 packages with newer versions incompatible with current dependency constraints; no dependency upgrade was requested or inferred from that notice. The exact generated lockfile delta was committed as `f4d8d7d5fdf19381904ca3fa2ec2e05f3dcee087`.

This accepts dependency resolution and lockfile synchronization for the declared `video_player` dependency. It is not evidence of cross-platform native playback or runtime ComfyUI inference. No additional Flutter tests or analyzer run were included in this dependency-resolution report.


## 2026-12-14 — Batch G Desktop native output-node membership regression (DEVELOPER-REPORTED LOCAL PASS)

Commands executed by the developer from the repository root:

- `cd desktop && dart format --set-exit-if-changed lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart lib/screens/comfyui_workflows_screen.dart`
  - Result: **3 files, 0 changed**.
- `cd desktop && flutter test test/comfyui_workflow_service_test.dart`
  - Result: **18 tests passed**.
- `cd desktop && flutter test test/comfyui_workflows_screen_test.dart`
  - Result: **15 tests passed**.
- `cd desktop && flutter analyze lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart lib/screens/comfyui_workflows_screen.dart test/comfyui_workflows_screen_test.dart`
  - Result: **No issues found** (four analyzed items).
- `git diff --check 87e9fce54de182e0b779baeb89ecd5567612e3a2..HEAD`
  - Result: no diagnostics.

The service regression verifies that a selected output-node ID absent from the imported graph is rejected with `ArgumentError` before any HTTP request is dispatched. The screen changes only add braces around existing `mounted`-guarded error updates to satisfy the analyzer. The developer supplied command output, not an independently executed run; no exact local HEAD SHA or working-tree status was supplied. This evidence validates the focused Desktop contract and tests only; it does not establish live ComfyUI inference, actual ComfyUI process cancellation, or universal model-family compatibility.


## 2026-12-15 — Batch G Desktop native output asset-reference uniqueness — DEVELOPER LOCAL VALIDATION PASS

**Scope:** Reject duplicate transient asset_id references in a single native ComfyUI execution response. Multiple distinct output assets remain supported. The check is limited to Desktop response validation and does not introduce model-family or node allowlists.

**Source commits on main:**
- 91b25e982a799a2d0f3c991b5011d5dfe86895ea — reject repeated native output asset references and add the regression.
- 308da287a8961cc5bb7f9d5cf48f606ac6b56417 — remove the unnecessary cast reported by the first analyzer run.

**Developer-reported local commands and results** (run from desktop/):
- dart format --set-exit-if-changed lib/services/comfyui_workflow_service.dart test/comfyui_workflow_service_test.dart — **2 files, 0 changed**.
- flutter test test/comfyui_workflow_service_test.dart — **19 tests passed**.
- flutter test test/comfyui_workflows_screen_test.dart — **15 tests passed**.
- Targeted flutter analyze across the service, service test, screen and screen test — **No issues found**.

The first analyzer run reported one unnecessary cast; it was removed in the follow-up source commit and the developer reran formatter, both test suites and analyzer successfully. The latest command sequence did not include a post-fix repository git diff --check; no such result is claimed here. These are developer-reported local results, not independently executed by the assistant. The tests validate duplicate-reference rejection only and do not establish live ComfyUI inference, actual ComfyUI inference cancellation or universal model-family compatibility.

## 2026-12-15 — Batch G native ComfyUI TCP disconnect cancellation — DEVELOPER LOCAL VALIDATION PASS

**Scope:** Real loopback TCP client disconnect against Uvicorn during a native ComfyUI workflow request. The regression observes fake execution-client cancellation and terminal progress state `cancelled` / `client_disconnected`; a bounded monotonic deadline accounts for scheduling between child-task cancellation and parent API progress publication.

**Source commits on `main`:**
- `0ee7730f89f36c7d74f465337c7dbcdc1186ea75` — add TCP/Uvicorn disconnect regression.
- `f4b44445e7e1ff374405069b09626faf0eb2f5f9` — wait for terminal progress publication and correct third-party import grouping.

**Developer-reported local commands and results:**
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_native_workflow_product_api.py"` — **28 tests, OK**.
- From `backend/`, `python -m unittest discover -s tests -p "test_comfyui_*.py"` — **251 tests, OK**.
- Targeted `ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **All checks passed**.
- Targeted `python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — completed without diagnostics.
- Targeted `ruff format --check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py` — **2 files already formatted**.
- From repository root, `git diff --check 7ad0b3109bece2cafbb42ef2f5aad8918761be64..HEAD` — completed without diagnostics.

The focused API suite overlaps the wildcard suite; counts are not additive. These are developer-reported local results, not independently executed by the assistant. The test uses a fake execution client and proves Backend HTTP disconnect propagation/task cancellation only. It does not prove cancellation of a real ComfyUI process or inference, and does not qualify universal model-family compatibility.


## 2026-12-15 — Batch G inline video controller failure fallback regression — VALIDATION PENDING

**Scope:** Conversation Timeline video card when the injected native video-controller factory fails after video bytes have been staged. The regression expects an inline-preview-unavailable state, continued explicit Save / Open availability, exactly one cleanup invocation and removal of the temporary directory.

**Commit:** `526f0e2f7194b2e82f56d565848c1592545c7045` — add the widget regression.

**Required developer-local validation (from `desktop/`):**
- `dart format --set-exit-if-changed test/widgets/conversation_timeline_test.dart`
- `flutter test test/widgets/conversation_timeline_test.dart`
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`

**Required repository-root validation:**
- `git diff --check <previous-main-sha>..HEAD`

No local output has been supplied yet; status remains **PENDING**. The test uses an injected controller failure and does not establish real native codec playback, live ComfyUI inference or universal model-family compatibility.


### Follow-up attempt — inline video fallback regression (FAILURE OBSERVED; FIX COMMITTED; RETEST PENDING)

**Developer-reported first run:** `dart format --set-exit-if-changed` formatted `conversation_timeline.dart` and `conversation_timeline_test.dart` (2 files changed). The focused `conversation_timeline_test.dart` run reached **32 passing tests**, then the new fallback regression failed because `pumpAndSettle` timed out. Targeted `flutter analyze` reported **12 info diagnostics**, all `unnecessary_underscores` in multi-underscore callback parameter names in the test file. `git diff --check` emitted no diagnostics.

**Fix on `main`:** commit `ba50b4f5959b5129d89c3b9035e4a78381b0ed4c` replaces `pumpAndSettle` with a bounded 100 ms pump because the Timeline has continuously animated widgets, and changes unused multi-underscore callback parameters to `_` wildcards. This is a test synchronization/lint fix, not a production player behavior change.

**Status:** focused test suite, format check and analyzer must be rerun against the fix. No PASS is claimed until fresh output is supplied. The source widget file was also formatted in the developer working tree; that local formatting diff has not been supplied or committed to `main` and must be preserved rather than discarded.


## 2026-12-15 — Conversation Timeline inline video controller setup-failure regression (FAILED; deterministic synchronization correction committed, RETEST PENDING)

Developer-reported local evidence:
- `flutter test test/widgets/conversation_timeline_test.dart`: **FAIL**; 32 tests passed before the new regression failed because `conversation-video-inline-unavailable` was not found.
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`: **PASS**, `No issues found!`.
- `git diff -- desktop/lib/widgets/conversation_timeline.dart`: empty; no local source-formatting delta remained.

The failure shows that the test's fixed 100 ms delay did not establish completion of the asynchronous staging/controller-factory/cleanup path. Test-only correction commit `83647f5d8290ca1a9920a5937da555d14902ef9f` now waits for explicit controller-factory and cleanup Completers and asserts one factory invocation. This correction has not yet been validated locally. No widget-test PASS is claimed for this failure path.


## 2026-12-15 — Conversation Timeline inline video controller setup-failure regression (SECOND TEST SYNCHRONIZATION FAILURE; WRITER SEAM COMMITTED, RETEST PENDING)

Developer-reported local evidence for the Completer-based test revision:
- Focused widget suite: **FAIL**; 32 tests passed, then both five-second Completer waits timed out and `controllerFactoryCalls` remained zero.
- Targeted `flutter analyze`: **PASS**, `No issues found!`.

The observed zero factory calls placed the stall before controller construction. The production setup path awaited `File.writeAsBytes` from the widget test's fake-async zone; the Completer wait did not drive that filesystem IO boundary. A testability seam was added: optional `ConversationVideoFileWriter`; production default remains the existing flushed asynchronous write, while the regression injects a synchronous write to a real temporary file. The test uses bounded `pump()` calls and still asserts factory invocation, fallback UI, Save / Open retention and exactly-once cleanup. Source commit `eb0b29199abd637eb22883a361d2f31f43a25600`; test commit `addc4f947842d626b80ad89ea94fbbb8c8570892`. These commits have not yet been validated locally. No PASS is claimed.


## 2026-12-15 — Batch G Desktop Trusted Local stale-binding recovery (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported final local evidence after synchronizing the four target Desktop files from `origin/main`:
- `flutter test test/comfyui_workflow_service_test.dart test/comfyui_workflows_screen_test.dart`: **37/37 passed**.
- Targeted `flutter analyze` across `comfyui_workflow_service.dart`, `comfyui_workflows_screen.dart`, and their two test files: **No issues found**.
- `dart format --set-exit-if-changed` across the same four files: **4 files / 0 changed**.
- Repository-root `git diff --check`: no diagnostics.

Historical first-run failure: the screen test `lost process binding requires fresh Trusted Local consent before reattach` failed with `StateError: Bad state: No element` at test line 236. The developer restored only `desktop/test/comfyui_workflows_screen_test.dart` from `origin/main`; the subsequent focused rerun passed 37/37. The final format and diff checks were run after that restoration. Targeted analyzer was also clean on the initial run.

Accepted scope: Desktop binding-state handling and the explicit fresh-consent reattach UI regression. This does not prove live ComfyUI inference, atomic PID-to-socket binding, OS sandboxing, network-egress denial, filesystem confinement, or termination/cancellation of the user-owned ComfyUI process. Backend runtime validation remains a separate pending item.

## 2026-12-15 — Batch G native ComfyUI Product API regression validation (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Validate the native ComfyUI Product API request/execution lifecycle regression suite, including Trusted Local process-binding recovery and API-owned disconnect handling covered by the focused Product API tests.

**Developer-reported local command (run from `backend/`):**
```bash
python -m pytest tests/test_comfyui_native_workflow_product_api.py && ruff check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py && python -m compileall -q api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py && ruff format --check api/comfyui_native_workflow_product.py tests/test_comfyui_native_workflow_product_api.py && git diff --check
```

**Result:** **33/33 tests passed** in 2.66s; Ruff reported **All checks passed**; compileall completed without diagnostics; Ruff format reported **2 files already formatted**; `git diff --check` completed without diagnostics (the chained command reached its final prompt). Pytest emitted one `PytestRemovedIn10Warning` from the installed AnyIO pytest plugin concerning the deprecated `_pytest.python.CallSpec2` alias. This warning did not fail the run.

**Status:** PASS for the focused Backend Product API regression and the listed static checks, based on developer-reported local output. This does not establish live ComfyUI inference, termination/cancellation of the external ComfyUI process, or universal model-family compatibility. The focused API suite must not be added to wildcard-suite counts unless a separate wildcard run is reported.



## 2026-12-15 — Batch G Trusted Local process-binding recovery and user-owned detach (LATEST DEVELOPER LOCAL VALIDATION PASS)

The latest focused Backend Product API run passed **33/33** tests. The current suite includes regressions for verified/lost binding status, stale PID/listener reattachment, rejection while a workflow is active, user-owned detach, idempotent detach, refusal to detach injected/non-user-owned services, and preservation of the user-owned ComfyUI process. Targeted Ruff passed, compileall completed without diagnostics, Ruff format check reported **2 files already formatted**, and repository-root `git diff --check` completed without diagnostics. Pytest emitted one non-failing AnyIO plugin warning for the deprecated `_pytest.python.CallSpec2` alias.

The latest developer-reported Desktop service/screen validation passed **37/37** tests, including stale-binding UI recovery, renewed Trusted Local acknowledgement and detach/return-to-attach behavior. Targeted Flutter analysis reported no issues; Dart formatter check reported **4 files / 0 changed**; repository-root `git diff --check` emitted no diagnostics. The first screen-test attempt failed with `StateError: Bad state: No element`; the affected test was restored from `origin/main` and the subsequent 37-test rerun passed.

**Status:** PASS for the tested Backend binding/detach API behavior and Desktop service/widget/consent lifecycle. Detach closes only MYAGENT's HTTP execution client; it does not stop or cancel an external ComfyUI process or prove interruption of an in-progress inference. No live model-backed inference or universal model-family compatibility is established.

## 2026-12-15 — Batch G / UVG-09 Backend Provider registration and readiness regression validation (DEVELOPER LOCAL VALIDATION PASS)

**Validated source HEAD:** `371ffd38b87324485ec1cc5d3b3cdddd3b3eaabd`.

**Developer-reported command (run from repository root):**
```bash
git pull --ff-only origin main && cd backend && python -m unittest tests.test_video_generation_api && ruff check api/video_generation.py tests/test_video_generation_api.py && python -m compileall -q api/video_generation.py tests/test_video_generation_api.py && cd .. && git diff --check
```

**Result:** `git pull --ff-only` fast-forwarded to the validated source HEAD; **46/46** `tests.test_video_generation_api` tests passed; targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics; repository-root `git diff --check` completed without diagnostics (the chained command reached the final prompt).

The test output included the expected log line `Video Provider model inventory unavailable during driver projection`; it did not fail the suite.

**Accepted scope:** Backend API regressions for Provider registration/listing/readiness and the existing Wan, CogVideoX and unknown-model paths, plus the listed static checks. This validates the tested Backend slice only. It does not complete UVG-09 dynamic family-neutral Driver registration, UVG-10 unified generation API/Chat selection, Desktop validation, production Runtime qualification, or real model-backed inference. Batch G remains open.

## 2026-12-15 — Batch G / UVG-09 Driver-owned Provider candidate projection (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Validate the read-only, trusted-Driver-owned inventory candidate projection, CogVideoX pinned-metadata recognition, Provider registration without package-readiness resolution, unknown video-model blocked registration, and ambiguous-candidate handling.

**Developer-reported command (run from `backend/`):**
```bash
python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver && ruff check api/video_generation.py agent/inference/video_generation_execution_contract.py agent/inference/cogvideox_video_driver.py tests/test_video_generation_api.py tests/test_video_generation_execution_contract.py && python -m compileall -q api/video_generation.py agent/inference/video_generation_execution_contract.py agent/inference/cogvideox_video_driver.py tests/test_video_generation_api.py tests/test_video_generation_execution_contract.py && cd .. && git diff --check
```

**Result:** **67/67 tests passed** in 3.246s; Ruff reported **All checks passed!**; targeted compileall completed without diagnostics; repository-root `git diff --check` completed without diagnostics (the chained command reached the repository-root prompt). The test output included the informational log line `Video Provider model inventory unavailable during driver projection`; it did not fail the suite. A preceding validation run had exposed two Ruff diagnostics for broad exception handling in the candidate projection; the matcher handler was narrowed to explicit exception types and now logs the excluded Driver candidate. This PASS is for the subsequent run after that correction.

**Validated source checkpoint:** the matcher error-handling correction was committed on `main` as `90d23913b120651df0f8e38b6b54c04c4e105bdc`. The developer did not provide the exact local `git rev-parse HEAD` or working-tree status, so the exact local source HEAD is not independently established.

**Accepted scope:** The focused Backend candidate-projection and Provider-registration regression slice plus the listed static checks. This does not complete UVG-09 family-neutral Provider migration, UVG-10 unified generation API/Chat selection, Desktop integration, signed production Runtime qualification, model-backed inference, or universal compatibility. Batch G / ADR-144 remains open.

## 2026-12-15 — UVG-09 legacy Provider readiness fallback correction (DEVELOPER LOCAL VALIDATION PASS)

**Scope:** Preserve the null Driver identity for an unknown Provider when its inventory model is no longer available. The readiness response now reports `driver_id: null` with `VIDEO_MODEL_UNAVAILABLE`, rather than inferring CogVideoX. Added a regression test for the missing-inventory case.

**Source commits on `main`:**
- API correction: `7a7006643f80e924a3a836a52447357d48883ace`.
- Regression test: `f6a3174cdbfdffacc9a46727b0ecab7290b0bd66`.

**Developer-reported command (run from repository root):**
```bash
git pull --ff-only origin main && cd backend && python -m unittest tests.test_video_generation_api && ruff check api/video_generation.py tests/test_video_generation_api.py && python -m compileall -q api/video_generation.py tests/test_video_generation_api.py && cd .. && git diff --check
```

**Result:** **50/50 tests passed** in 2.208s; Ruff reported **All checks passed!**; targeted compileall completed without errors; repository-root `git diff --check` completed without diagnostics. The test output included the expected informational inventory-unavailable log line; it did not fail the suite. The pull fast-forwarded local `main` from `751193aa5` to `f6a3174cd`.

**Accepted scope:** The focused Provider API regression and the listed static checks. This does not complete UVG-09/10, qualify a production Runtime or model revision, establish real model-backed inference, or prove universal model-family compatibility. Batch G / ADR-144 remains open.


## 2026-12-15 — UVG-09 persisted Driver readiness fallback validation (DEVELOPER LOCAL VALIDATION PASS)

**Validated source HEAD:** `f062e3c6f3957f67423f82ce241ee9e107da422d` (the developer's `git pull --ff-only origin main` fast-forwarded local `main` to this revision).

**Developer-reported command (run from repository root):**
```bash
git pull --ff-only origin main && cd backend && python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver tests.test_wan_video_driver && ruff check api/video_generation.py tests/test_video_generation_api.py && python -m compileall -q api/video_generation.py tests/test_video_generation_api.py && cd .. && git diff --check
```

**Result:** **80/80 tests passed** in 3.304s; targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics; repository-root `git diff --check` completed without diagnostics. The test output included the expected informational log line `Video Provider model inventory unavailable during driver projection`; it did not fail the suite. The pull fast-forwarded local `main` from `f6a3174cd` to `f062e3c6f`.

**Accepted scope:** The four focused Backend suites covering Provider readiness, execution-registry candidate projection, CogVideoX and Wan Driver regressions, including structured fail-closed readiness for an unregistered persisted Driver. This does not implement a generic Driver-owned readiness hook, complete UVG-09/10, qualify a production Runtime/model revision, establish real model-backed inference, or prove universal model-family compatibility. Batch G / ADR-144 remains open.

## 2026-12-15 — UVG-09 generic Driver readiness response hardening (DEVELOPER LOCAL VALIDATION PASS)

**Validated source HEAD:** `bbb5eb7a9f70976f1f4dc70023e845004378847b` (developer-reported `git pull --ff-only origin main` fast-forwarded local `main` from `3376bad32` to this revision).

**Developer-reported command (run from repository root):**
```bash
git pull --ff-only origin main && cd backend && python -m unittest tests.test_video_generation_api tests.test_video_generation_execution_contract tests.test_cogvideox_video_driver tests.test_wan_video_driver && ruff check agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py api/video_generation.py tests/test_video_generation_api.py && python -m compileall -q agent/inference/video_generation_execution_contract.py tests/test_video_generation_execution_contract.py api/video_generation.py tests/test_video_generation_api.py && cd .. && git diff --check
```

**Result:** **86/86 tests passed** in 3.479s; Ruff reported **All checks passed!**; targeted compileall completed without errors; repository-root `git diff --check` completed without diagnostics. The expected informational log line `Video Provider model inventory unavailable during driver projection` appeared and did not fail the suite.

**Accepted scope:** The focused Provider API, execution-registry readiness contract, CogVideoX and Wan Driver regression suites. The added invariant rejects contradictory generic readiness claims (`runtime_ready=true` when `package_ready=false`, or `ready=false` while `runtime_ready=true`). This does not move production Wan/CogVideoX readiness resolution into their Driver implementations, complete UVG-09/10, add a family-neutral generation endpoint, qualify a production Runtime/model revision, or prove real model-backed inference. Batch G / ADR-144 remains open.


## 2026-12-16 — Computer Use observation-scope regression validation (DEVELOPER-REPORTED LOCAL PASS)

The focused Computer Use observation-scope/admission regression suite passed **163/163 tests** in 1.616s. Targeted Ruff reported **All checks passed!** for the nine changed Backend source/test files. The test run emitted the expected admission-failure and recovery-candidate diagnostic log lines; they did not fail the suite.

**Developer-reported test command (run from `backend/`):**
```bash
python -m unittest \
 tests.test_computer_use_application_intent \
 tests.test_computer_use_observation_target_authorization \
 tests.test_task_runner_computer_use_session_admission \
 tests.test_computer_use_trusted_tool_consumer \
 tests.test_computer_use_session_store \
 tests.test_task_postcondition_verifier \
 tests.test_task_postcondition_evidence_capture \
 tests.test_task_completion_finalizer \
 tests.test_provider_tool_route_integration \
 tests.test_conversation_terminal_persistence
```

**Developer-reported Ruff command:**
```bash
ruff check agent/computer_use/application_intent.py agent/computer_use/session_domain.py agent/computer_use/observation_target_authorization.py agent/task_runner.py api/task.py tests/test_computer_use_application_intent.py tests/test_computer_use_observation_target_authorization.py tests/test_task_runner_computer_use_session_admission.py tests/test_conversation_terminal_persistence.py
```

**Validated source correction commit:** `9f39fc83f4231bddbf5121df13c3cd9db1da7061` (Ruff import-block whitespace correction). The developer did not provide `git rev-parse HEAD`, so the exact local checkout SHA is not independently pinned. Compileall, repository diff-check and end-to-end desktop interaction were not included in this validation.

**Accepted scope:** The ten focused Backend suites and targeted Ruff check only. This does not prove successful live TextEdit interaction/typing, OCR end-to-end integration, or resolve the separate `MODEL_FILE_UNAVAILABLE` inference issue.

## 2026-12-16 — Batch G Driver-owned Product Runtime resolution validation PASS

Developer-reported local validation at source HEAD `f896da42e8f5402beb711d677f729c16c5e4df2c`: **129/129** focused Backend tests passed across the execution contract, composition, Product API, Wan, CogVideoX and Runtime resolution suites. Scoped Ruff reported **All checks passed!**; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. The first Ruff run exposed two unused imports; both were removed in commits `535567041a4a621b9c1f6c6ec66639a71838b550` and `f896da42e8f5402beb711d677f729c16c5e4df2c`, then the full command was rerun successfully.

This validates the Driver-owned Product Runtime-resolution contract and current Wan/CogVideoX test integrations. It does not establish real model-backed inference, production Runtime/model/accelerator qualification, universal compatibility, or inference cancellation. Batch G remains open.


## 2026-12-16 — Batch G Registry-owned Product generation lifecycle validation PASS

Developer-reported local validation after `git pull --ff-only origin main`, which fast-forwarded local `main` from `f896da42e` to source HEAD `53791a3ec44bf969c019b057ccfe66d5df91d516`: **129/129** focused Backend tests passed across the execution contract, composition, Product API, Wan, CogVideoX and Runtime-resolution suites. Scoped Ruff reported **All checks passed!**; targeted `compileall` and repository-root `git diff --check` completed without diagnostics.

The run emitted expected negative-path validation logs for deliberately invalid Product parameters and an informational unavailable-inventory diagnostic; the unittest summary was `OK`. The accepted implementation moves the managed Product request-build → registry execute → Driver finalization sequence behind `VideoGenerationExecutionRegistry.execute_product_generation`, consumed by the Wan and CogVideoX API paths. The API continues to own preflight identity resolution, request monitoring/disconnect handling, Wan transcoding and transient-asset registration; Native ComfyUI remains a separate route.

This validates the focused lifecycle contract and regression suites only. It does not establish real model-backed inference, production Runtime/model/accelerator qualification, universal compatibility, or guaranteed cancellation of an underlying inference process. Batch G / ADR-144 remains open.


## 2026-12-16 — Batch G Product-service request-task lifecycle validation PASS

**Validated source HEAD:** `e9e9183c27ea4bc9a441aee7a39ec1b21285a115`.

**Implementation scope:** Added the application-owned `VideoGenerationProductService.await_request_task` lifecycle boundary and composed it in `main.py`. The managed Wan/CogVideoX request tasks and Wan transcoding task now use the service's disconnect polling and cancellation/reaping behavior. The API maps client disconnect to the existing HTTP 499 cancellation response. Native ComfyUI continues to use its separate task lifecycle path. Cancellation is limited to MYAGENT's awaited Driver/client coroutine; it does not establish that a remote Runtime or external inference process stopped.

**Developer-reported local validation command (run from repository root):**
```bash
cd backend && pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py tests/test_video_generation_execution_composition.py tests/test_video_generation_execution_contract.py && ruff check agent/inference/video_generation_product_service.py api/video_generation.py main.py tests/test_video_generation_product_service.py && python -m compileall -q agent/inference/video_generation_product_service.py api/video_generation.py main.py && cd .. && git diff --check
```

**Developer-reported result:** **102 passed, 1 warning, 34 subtests passed** in 3.87s; Ruff reported **All checks passed!**; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. The single non-failing warning is AnyIO's pytest-plugin deprecation notice for `_pytest.python.CallSpec2`.

**Accepted scope:** The focused Product-service lifecycle, managed Video API, execution composition and execution-contract regression suites plus the listed static checks. This does not close Batch G: the API callback inversion and remaining application-level Product orchestration ownership gap remain open. It does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of an underlying inference process, or universal compatibility.


## 2026-12-16 — CU-J.3 focused local validation after fixture correction (TEST PASS; RUFF FOLLOW-UP PENDING)

**Developer-reported local source HEAD:** `9e91cd113114f0d8fe62fa9dd474e1f44b2171a9`.

**Commands and results (Backend commands run from `backend/`):**
- Focused pytest for `tests/test_computer_use_operation_target_resolution.py` and `tests/test_computer_use_macos_native_input.py`: **47 passed, 1 non-failing AnyIO PytestRemovedIn10Warning, 7 subtests passed** in 0.16s.
- Scoped Ruff for the two implementation files and two test files: **FAIL**, one `UP017` finding at the test fixture's `datetime.now(timezone.utc)` expression. The adjacent fixtures intentionally retain `timezone.utc` with the same Python 3.10 compatibility suppression.
- Targeted `python -m compileall -q agent/computer_use/operation_target_resolution.py agent/computer_use/macos_native_input.py`: completed without diagnostics.
- `swiftc -typecheck agent/computer_use/macos_native_input.swift`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

A minimal test-only correction now applies the existing `# noqa: UP017 — retain Python 3.10 compatibility.` rationale consistently to the remaining timestamp fixture. The test suite has not yet been rerun after this correction; no post-correction Ruff/Pytest PASS is claimed. Live macOS Retina/multi-display acceptance also remains open, so CU-J.3 remains **PARTIAL**.


## 2026-12-16 — Batch G Product-service dispatch validation PASS

**Validated source HEAD:** `b6080f83a5679de3f82f259dceb5a75ea5147b1e`.

**Implementation scope:** `VideoGenerationProductService.execute_generation` now owns the application-level dispatch into `VideoGenerationExecutionRegistry.execute_product_generation`. The managed Wan and CogVideoX API paths create their Product tasks through this service; direct API calls to the registry's Product execution method were removed. The service validates the registry, Driver ID, build context and generation-profile binding. Native ComfyUI remains on its independent lifecycle path. API preflight, progress/disconnect handling, Wan transcoding and transient asset registration remain unchanged.

**Developer-reported local validation (run from repository root):**
```bash
cd backend && pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py tests/test_video_generation_execution_composition.py tests/test_video_generation_execution_contract.py && ruff check agent/inference/video_generation_product_service.py api/video_generation.py main.py tests/test_video_generation_product_service.py && python -m compileall -q agent/inference/video_generation_product_service.py api/video_generation.py main.py tests/test_video_generation_product_service.py && cd .. && git diff --check
```

**Result:** **104 passed, 1 warning, 34 subtests passed** in 3.78s; Ruff reported **All checks passed!**; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. The non-failing warning is AnyIO's pytest-plugin deprecation notice for `_pytest.python.CallSpec2`.

**Status:** PASS for this focused Product-service dispatch and lifecycle slice. The generic `POST /generate/driver` composition callback inversion remains open; Batch G / ADR-144 is not complete. This validation does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of an underlying inference process, or universal compatibility.


## 2026-12-16 — CU-J.3 focused local validation at geometry-hardening checkpoint

**Developer-reported local source HEAD:** `bab46b258669573fba1ba82820fc864bc18211bf`.

- Focused resolver/native-input pytest: **47 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.
- Scoped Ruff over the two implementation files and two focused test files: **All checks passed**.
- Targeted Python `compileall`, Swift `swiftc -typecheck`, and repository-root `git diff --check` completed without diagnostics.
- The developer confirmed local HEAD exactly matches this source checkpoint.

**Status:** PASS for the focused CU-J.3 regression/static-validation slice. Live macOS Retina/multi-display coordinate-dispatch and full Desktop↔Backend end-to-end acceptance remain open. CU-J.3 remains **PARTIAL**; no runtime acceptance is claimed.


## 2026-12-16 — Batch G generic Product dispatch service validation PASS

**Validated source HEAD:** `26ed0eaabdcf2cf0be9a32bc252345fed8e1fe03`.

**Implementation scope:** `VideoGenerationProductService.execute_registered_product` now owns application-service dispatch for registered Product adapters on the generic `POST /generate/driver` path. The API delegates the generic route to this service; the service validates the registry, Driver ID, common payload, and normalized parameter mappings before delegating to the registry. The managed Wan/CogVideoX dedicated paths continue to use `execute_generation`. Native ComfyUI remains independent.

**Developer-reported local validation (run from repository root):**
```bash
cd backend && pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py tests/test_video_generation_execution_composition.py tests/test_video_generation_execution_contract.py && ruff check agent/inference/video_generation_product_service.py api/video_generation.py main.py tests/test_video_generation_product_service.py && python -m compileall -q agent/inference/video_generation_product_service.py api/video_generation.py main.py tests/test_video_generation_product_service.py && cd .. && git diff --check
```

**Result:** **106 passed, 1 warning, 34 subtests passed** in 3.77s; Ruff reported **All checks passed!**; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. The non-failing warning is AnyIO's pytest-plugin deprecation notice for `_pytest.python.CallSpec2`.

**Status:** PASS for this focused generic Product-dispatch/service slice. The legacy callback inversion in `main.py` / `VideoGenerationExecutionComposition` remains open; Batch G / ADR-144 is not complete. This validation does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of an underlying inference process, or universal compatibility.

## 2026-12-16 — Batch G generic Product dispatch registration and lifecycle focused validation PASS

**Validated source HEAD:** `ff1d7174944efecafe41209c073384b894175c41` (latest source/test correction on `main` before the developer-reported validation).

**Implementation and regression scope:** The generic managed Product registration path now uses `VideoGenerationProductService.register_product_orchestrator` rather than a removed Composition method. Both the shared Wan test fixture and the generic CogVideoX adapter regression register through the Product service, with Composition remaining responsible for Driver/executor composition. The CogVideoX fixture correction and import-order cleanup are included in the validated source.

**Developer-reported local command (run from repository root):**
```bash
cd backend && pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py tests/test_video_generation_execution_composition.py tests/test_video_generation_execution_contract.py && ruff check agent/inference/video_generation_product_service.py api/video_generation.py main.py tests/test_video_generation_product_service.py tests/test_video_generation_api.py && python -m compileall -q agent/inference/video_generation_product_service.py api/video_generation.py main.py tests/test_video_generation_product_service.py tests/test_video_generation_api.py && cd .. && git diff --check
```

**Developer-reported result:** **106 passed, 1 warning, 34 subtests passed** in 3.80s; Ruff reported **All checks passed!**; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. The non-failing warning is AnyIO's pytest-plugin deprecation notice for the `_pytest.python.CallSpec2` alias.

**Accepted scope:** The focused Product service, managed Video API, execution composition and execution-contract regression suites plus the listed static checks. This confirms the tested Product-service registration/dispatch integration only. It does not establish real model-backed inference, production Runtime/model/accelerator qualification, cancellation of an underlying inference process, or universal compatibility. The generic callback inversion / remaining application-level orchestration ownership gap remains open; Batch G / ADR-144 is not complete.



## 2026-12-16 — CU-J.4 focused action-catalogue integration validation

Developer-reported local validation at source HEAD `05a98536f13f3b6df1f0634fe56674313ea5ff4b` passed for the eight scoped Ruff files and the focused descriptor-builder, operation-admission, operation-execution and macOS-native-input suites: **99 passed, 7 subtests passed**, with one non-failing AnyIO pytest-plugin deprecation warning (`CallSpec2` renamed to `CallSpec`). Ruff reported **All checks passed!** and repository-root `git diff --check` completed without diagnostics.

The validation command was:

```bash
ruff check \
  agent/computer_use/action_descriptor_builder.py \
  agent/computer_use/operation_action_admission.py \
  agent/computer_use/operation_action_execution.py \
  agent/computer_use/macos_native_input.py \
  tests/test_computer_use_action_descriptor_builder.py \
  tests/test_computer_use_operation_action_admission.py \
  tests/test_computer_use_operation_action_execution.py \
  tests/test_computer_use_macos_native_input.py

python -m pytest -q \
  tests/test_computer_use_action_descriptor_builder.py \
  tests/test_computer_use_operation_action_admission.py \
  tests/test_computer_use_operation_action_execution.py \
  tests/test_computer_use_macos_native_input.py

git diff --check
git rev-parse HEAD
```

This confirms the focused local regression and lint gate, including the targeted `TRY004` annotation. It does not close CU-J.4: live macOS/TCC input acceptance and full Desktop↔Backend end-to-end integration remain outstanding. The AnyIO deprecation warning is non-failing and originates in the installed test plugin.


## 2026-12-16 — Batch G Product executor registration ownership (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source base:** `3128957a02ab1ad65611cf3cfb92123ae6b61155`.

**Scope:** Product service, application composition, focused Product-service regression tests, canonical project context, ADR-144 architecture, UVG-01 roadmap and validation history.

Wan/CogVideoX Product executors now register through `VideoGenerationProductService` against the shared registry. The service validates exact registered Driver payload-builder identity and seals Product registration in lifespan. This does not yet relocate API-level orchestration callables. No runtime execution behavior was intentionally changed.

**Developer-local commands (not run by assistant):**
- `cd backend && python -m pytest tests/test_video_generation_product_service.py tests/test_video_generation_execution_composition.py tests/test_video_generation_execution_contract.py -q`
- `cd backend && ruff check agent/inference/video_generation_product_service.py main.py tests/test_video_generation_product_service.py`
- `cd backend && python -m compileall -q agent/inference/video_generation_product_service.py main.py`
- Repository root: `git diff --check`

**Result:** Pending developer-local evidence. No PASS is claimed. Batch G remains PARTIAL.


## 2026-12-16 — Batch G Driver-owned Product executor binding — validation NOT RUN

**Scope:** `VideoGenerationProductService.register_product_driver`, Wan/CogVideoX bound Product entrypoints, startup composition and direct regression coverage.

**Command attempted:**
- `git clone --depth 1 --branch main https://github.com/MiladShzDev/workflow.git /tmp/workflow`

**Result:** The local clone could not resolve `github.com` (DNS/network unavailable). The following project-local commands were therefore **not run**:
- `cd backend && python -m pytest tests/test_video_generation_product_service.py tests/test_video_generation_api.py -q`
- `cd backend && ruff check agent/inference/video_generation_product_service.py agent/inference/video_generation_execution_contract.py agent/inference/wan_video_driver.py agent/inference/cogvideox_video_driver.py main.py tests/test_video_generation_product_service.py tests/test_video_generation_api.py`
- `cd backend && python -m compileall -q agent/inference/video_generation_product_service.py agent/inference/video_generation_execution_contract.py agent/inference/wan_video_driver.py agent/inference/cogvideox_video_driver.py main.py`
- `git diff --check`

**Result:** No test, lint, compile or diff-check PASS is claimed. Source changes are committed for developer-local validation only. **Status: NOT RUN / Batch G PARTIAL.**


## 2026-12-16 — Batch G developer-reported regression run and syntax correction

**Developer-reported command scope:**
- `pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py`
- Scoped Ruff over Product orchestration, Video Generation API and Product-service tests.
- Targeted `compileall` over the same modules.
- Repository-root `git diff --check`.

**Observed result before correction:** Pytest collection stopped with two import errors caused by a malformed `_default_await_task` function: an orphaned `try:` remained after its redundant exception handler was removed. Ruff and compileall reported the same syntax defect. The prior run's 71 passed / 2 failed result is superseded for this source state; the subsequent run did not execute tests because collection failed.

**Correction committed:** Removed the orphaned `try:` and restored the direct awaited return from `VideoGenerationProductService.await_request_task`. This is a syntax-only correction and does not claim runtime validation.

**Next required developer-local verification:** Re-run the exact commands above against the latest `main` HEAD. No PASS is claimed for the corrected source. Batch G remains PARTIAL.


## 2026-12-16 — Batch G Product orchestration/API focused regression rerun (TESTS PASS; RUFF CORRECTION PENDING)

Developer-reported local validation after pulling source HEAD `297b9c002527783cef858faed52d3533d0761835`:
- Focused pytest: **75 passed, 34 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` for the `CallSpec2` alias.
- Targeted `compileall` completed without diagnostics.
- Repository-root `git diff --check` completed without diagnostics.
- Scoped Ruff found one remaining `F401`: unused `VideoGenerationClientDisconnected` import in `agent/inference/video_generation_product_orchestration.py`.

The unused import has been removed in a follow-up source commit. Ruff has **not yet been rerun** against that correction; therefore the full validation gate remains pending. The pytest result applies to the immediately preceding source revision, not the post-lint-fix commit. Batch G / ADR-144 remains PARTIAL; this focused suite does not establish real model-backed inference, production Runtime/model/accelerator qualification, external inference-process cancellation, or universal compatibility.


## 2026-12-16 — Batch G Product orchestration/API focused regression validation PASS

**Developer-confirmed local source HEAD:** `69a4aac790288f789974a7ebe85524fc4e48644c`.

**Command scope:** From `backend`, scoped Ruff over `agent/inference/video_generation_product_orchestration.py`, `api/video_generation.py` and `tests/test_video_generation_product_service.py`; focused pytest over `tests/test_video_generation_product_service.py` and `tests/test_video_generation_api.py`; targeted `compileall` over the same implementation/test modules; repository-root `git diff --check`.

**Developer-reported result:** Ruff **All checks passed!**; pytest **75 passed, 34 subtests passed** in 2.82s; targeted `compileall` and `git diff --check` completed without diagnostics. One non-failing AnyIO pytest-plugin `PytestRemovedIn10Warning` reports that `_pytest.python.CallSpec2` was renamed to `CallSpec`.

**Status:** PASS for this focused Product orchestration/API regression and static-validation slice at the exact confirmed HEAD above. Batch G / ADR-144 remains PARTIAL overall: this does not establish real model-backed inference, production Runtime/model/accelerator qualification, cancellation of an underlying inference process, or universal model-family compatibility. Native ComfyUI remains a separate execution path.



## 2026-12-16 — Batch G legacy endpoint Provider/Driver drift guard (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** `backend/api/video_generation.py` and `backend/tests/test_video_generation_api.py`.

**Correction:** The legacy Wan/CogVideoX route adapter now verifies that an enabled exact Provider/model record is not persisted against a different non-null Driver ID than the route-selected Driver. A mismatch fails closed with HTTP 409 / `VIDEO_PROVIDER_DRIVER_CHANGED` before calling `VideoGenerationProductService.execute_registered_product`. Null Driver IDs remain supported on these explicitly family-scoped compatibility endpoints; the generic family-neutral route continues to apply its unique registered inventory-candidate check.

**Regression:** Added a test that rebinds a Provider to CogVideoX, attempts dispatch through the Wan compatibility adapter, and asserts the conflict response plus no Product executor invocation.

**Commits:** API `5fe58d96f5a35febd2e042125a45d2c513159ed6`; test `0a31b9460cad81ac47ea90ede8a37e8225dc2a2c`.

**Validation:** Not run in this GitHub-connected environment. After pulling latest `main`, run the focused API/Product suites, scoped Ruff, targeted compileall and repository-root `git diff --check`. No PASS is claimed. Batch G remains PARTIAL.


## 2026-12-16 — Batch G fail-closed Product dependency binding (LOCAL VALIDATION PENDING)

**Source scope:** `wan_video_driver.py`, `cogvideox_video_driver.py`, `test_wan_video_driver.py`, `test_cogvideox_video_driver.py`, ADR-144, UVG-01 roadmap and project context.

**Implementation:** Both registered Driver Product entrypoints now require a typed `VideoGenerationProductRequestContext` with non-null application-composed `VideoGenerationProductDependencies`. The previous implicit fallback to module-global default dependencies was removed. Invalid or missing composition returns typed 503 `VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE` before family orchestration. Added a negative regression for each Driver.

**Commits:** Wan source `8a98bac0a5929a74a19e2dbbcd3ac927424ec728`; CogVideoX source `9d9cb96d5d78aa3dd0834c33fa566e1a5fcefa0f`; Driver regressions `e69af68e3185df9f0a41bf06eb2da528bb1ef2a0` and `46443ab7ac5ee6483cd95c94303977211972dc94`.

**Developer-local validation required (not run here):**
- `cd backend && pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py tests/test_wan_video_driver.py tests/test_cogvideox_video_driver.py`
- `cd backend && ruff check agent/inference/wan_video_driver.py agent/inference/cogvideox_video_driver.py tests/test_wan_video_driver.py tests/test_cogvideox_video_driver.py`
- `cd backend && python -m compileall agent/inference/wan_video_driver.py agent/inference/cogvideox_video_driver.py`
- Repository root: `git diff --check`

**Result:** NOT RUN in this environment. No PASS is claimed. Batch G remains PARTIAL.

## 2026-12-16 — Developer-reported Batch G validation failure and corrective source increment

**Developer-local command:** From repository root, cd backend, then the focused pytest suite:

    pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py tests/test_wan_video_driver.py tests/test_cogvideox_video_driver.py

followed by scoped Ruff, targeted compileall, repository-root git diff --check and git rev-parse HEAD.

**Observed source HEAD:** b71bf8bc1675f438e3bd0d46eab73fed85bd1cfa.

**Developer-reported result:** **84 passed, 9 failed, 34 subtests passed**, one non-failing AnyIO CallSpec2 deprecation warning. Ruff reported All checks passed!. Targeted compileall emitted no diagnostics; git diff --check emitted no diagnostics; git rev-parse HEAD returned the observed HEAD above.

**Failure analysis and correction committed:**
- Wan Product fields were split using low-level descriptor parameter names. Added VideoGenerationExecutionRegistry.product_parameter_names with validated Driver override and descriptor fallback; Wan now explicitly declares its public profile/output-format fields. This restores profile validation and successful Product payload construction without changing low-level execution descriptor semantics.
- CogVideoX's cross-field frame-sequence constraint was raised during generic normalization and collapsed into VIDEO_DRIVER_PARAMETERS_INVALID. Moved that check to Product orchestration so INVALID_COGVIDEOX_FRAME_COUNT is preserved.
- Manually composed CogVideoX generation API fixtures replaced the registry without registering its Product executor; code review also found the same fixture gap in manually composed Wan API registries. Added fixture helpers that register each exact bound Driver payload builder/executor through VideoGenerationProductService for both families. Added a fixture helper that registers the exact bound Driver payload builder/executor through VideoGenerationProductService; applied it to manually composed CogVideoX registries.
- Added regression coverage for Product parameter-name fallback/override validation and actual Wan Product field preservation.

**Corrective commits:** registry ee38ed4f89e1bf3343ca82d2e6333ac11e2265e5; Wan schema b27738e57e3e0a01ff2ab345a89cb02399ec5e79; API split 7aae7b381aec8df6222f041600b25a0eacac1abd; CogVideoX validation 66c60e14f4075609cf69b3bd00b660be2a67a7d7; API regression fixtures 10f4a5375a7709dcad4a8ae6be5c431aad67b6d3; registry regression b2aa2d6b3e5bc3b4a1b7cbad8fecc8d6e7202a15.

**Result:** The failure is acknowledged; the corrective source and regressions are committed. The same focused pytest suite and lint/compile/diff commands MUST be rerun locally against the new main HEAD. No post-fix PASS is claimed. Batch G remains PARTIAL.


**Corrective local re-run scope (after pulling current main):**

    cd backend
    pytest -q tests/test_video_generation_product_service.py tests/test_video_generation_api.py tests/test_video_generation_execution_contract.py tests/test_wan_video_driver.py tests/test_cogvideox_video_driver.py
    ruff check agent/inference/video_generation_execution_contract.py agent/inference/wan_video_driver.py agent/inference/cogvideox_video_driver.py api/video_generation.py tests/test_video_generation_execution_contract.py tests/test_video_generation_api.py tests/test_wan_video_driver.py tests/test_cogvideox_video_driver.py
    python -m compileall agent/inference/video_generation_execution_contract.py agent/inference/wan_video_driver.py agent/inference/cogvideox_video_driver.py api/video_generation.py
    cd ..
    git diff --check
    git rev-parse HEAD

Code review after the first correction pass also found manually composed Wan API test registries that replaced the shared registry without binding their exact Product executor. Added a Wan fixture helper, analogous to the CogVideoX helper, and updated all manually composed Wan/CogVideoX API registry fixtures. This is included in source/test commit 789fada779513fd926c9fc50dec9b37e02569394 and the documentation follow-up commits. The corrective local re-run has not yet been supplied.


## 2026-12-16 — Batch G Product parameter-boundary correction: developer-local validation PASS

**Validated local HEAD:** `e6372833076da3bac39b2f88d07a48a48bce3017`.

**Developer-reported commands/results (from `backend/` unless noted):**
- Focused pytest across Product service, Video API, execution contract, Wan Driver and CogVideoX Driver: **127 passed, 1 warning, 34 subtests passed** in 3.89s.
- Ruff across the eight listed implementation/API/test files: **All checks passed!**
- Targeted `python -m compileall` for the execution contract, Wan/CogVideoX Drivers and Video API: no diagnostics.
- Repository-root `git diff --check`: no diagnostics.
- `git rev-parse HEAD`: `e6372833076da3bac39b2f88d07a48a48bce3017`.

The only warning is the installed AnyIO pytest plugin's deprecation notice that `_pytest.python.CallSpec2` has been renamed to `CallSpec`; it did not fail the run.

**Accepted correction scope:** Driver-owned public Product parameter names are now separate from low-level execution descriptor parameter names; Wan profile/output fields survive normalization; CogVideoX frame-sequence validation is performed at the Product/API boundary before Provider lookup; manually composed family API test registries bind their exact Product executors; the completed Wan response schema explicitly includes its Driver identity. Regression tests were aligned with these ownership boundaries.

**Result:** PASS for the named focused Backend regression slice and listed static checks at the exact HEAD above. This does not establish real model-backed inference, production Runtime/model/accelerator qualification, external inference-process cancellation or universal model-family compatibility. Batch G / ADR-144 remains PARTIAL pending those broader acceptance gates.


### Batch G explicit Product request capabilities — 2026-12-16 (LOCAL VALIDATION PENDING)

**Source scope:** `video_generation_product_orchestration.py`, `api/video_generation.py` and `test_video_generation_product_service.py`.

**Implementation:** Replaced Product context `app_state` access with an explicit execution registry and progress-record mapping; removed module-global default dependencies; made family orchestration require the composed dependency bundle; and bound application-scoped service/asset dependencies in API composition. Added context-contract regressions.

**Static review:** The managed orchestration module contains no `request.app_state` or `context.app_state` escape hatch and no `DEFAULT_VIDEO_GENERATION_PRODUCT_DEPENDENCIES` fallback. Native ComfyUI remains outside this managed lifecycle.

**Validation:** Not run in this GitHub-connected environment. Do not treat GitHub Actions as acceptance evidence. Developer-local pytest, Ruff, targeted compileall and repository-root `git diff --check` are required before recording PASS.

**Status:** SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING. Batch G remains PARTIAL.


## 2026-12-16 — Developer-local verification follow-up (pytest PASS; Ruff fix pending rerun)

Developer-reported validation at exact HEAD `f285e94106945fcababbd03a55e8864508e8e119`: focused pytest **128 passed, 34 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. Ruff found one `I001` import-order issue in `video_generation_product_orchestration.py`. That import-only correction was committed as `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`. Ruff has not yet been rerun at the corrected HEAD, so lint acceptance remains PENDING. This does not change the scoped pytest result and does not complete Batch G.


## 2026-12-16 — Batch G explicit Product request capabilities: Ruff revalidation PASS

Developer-reported local Ruff rerun after pulling the latest `main` and applying the import-order correction: the scoped command covering `agent/inference/video_generation_product_orchestration.py`, `api/video_generation.py` and `tests/test_video_generation_product_service.py` returned **`All checks passed!`**. The developer did not include `git rev-parse HEAD`, so this lint evidence is recorded without assigning an unverified local checkout SHA. The related focused pytest result (**128 passed, 34 subtests passed**, one non-failing AnyIO deprecation warning), targeted `compileall`, and repository-root `git diff --check` were reported earlier at `f285e94106945fcababbd03a55e8864508e8e119`; they are not re-attributed to this Ruff rerun. The import-only correction is committed as `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`; documentation checkpoint HEAD before this record was `50c0ca6cd46efddad17282f94802941d6baead37`. **Status:** focused pytest/compile/diff evidence applies to the earlier checkout; Ruff now passes on the developer's post-pull checkout, exact SHA unreported. This closes the targeted lint follow-up only. Batch G / ADR-144 remains **PARTIAL** pending real model-backed inference, runtime/hardware qualification, external process cancellation and universal compatibility.


## 2026-12-16 — Batch G Product dependency bundle eager validation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Strengthen the explicit application-to-Product dependency boundary without changing generation lifecycle behavior.

**Implementation:**
- VideoGenerationProductRequestContext.product_dependencies is now a required capability rather than an optional field.
- _video_product_request_context requires the composed dependency bundle; API call sites already provide it explicitly.
- VideoGenerationProductDependencies.__post_init__ rejects any bundle whose seven adapters (storage, store, inventory_models, video_assets, product_service, await_task, cancel_task) are not callable, failing at composition/request-context construction instead of later in orchestration.
- Added regressions for missing/untyped context dependencies and each malformed adapter slot.
- Wan/CogVideoX orchestration behavior, progress, disconnect/cancellation, model/Runtime resolution, Wan transcoding, transient asset registration and Native ComfyUI are unchanged.

**Source/test commits:** 3df3d6dc7b73b511aa5cf4bde0a1fa456135c4b9, 9ce14f49e0c3656d1383750258982cb897d3eb15, 71d928b86ebe0c2e05165837b70c52da9c2fa787, 58e7fa025f5ce8939bed757198c152de9c29a44a, 691ff8ff8fa82a6c82cea371bb5bf344d9597639.

**Local validation required (run from backend/ after pulling latest main):**
```bash
python -m pytest -q \
  tests/test_video_generation_product_service.py \
  tests/test_video_generation_api.py \
  tests/test_wan_video_driver.py \
  tests/test_cogvideox_video_driver.py

ruff check \
  agent/inference/video_generation_product_orchestration.py \
  api/video_generation.py \
  tests/test_video_generation_product_service.py

python -m compileall -q \
  agent/inference/video_generation_product_orchestration.py \
  api/video_generation.py \
  tests/test_video_generation_product_service.py

cd .. && git diff --check && git rev-parse HEAD
```

**Result:** NOT RUN in this environment. No pytest/Ruff/compileall/diff-check PASS is claimed. This is a fail-fast dependency-contract increment only; Batch G / ADR-144 remains PARTIAL. Real model-backed inference, production Runtime/hardware qualification, external inference-process cancellation and universal compatibility remain unproven.


## 2026-12-16 — Batch G Product dependency bundle focused validation PASS (developer-reported; checkout SHA not supplied)

Developer-reported local rerun after the Ruff SIM117 correction:
- Scoped Ruff over `video_generation_product_orchestration.py`, `api/video_generation.py` and `test_video_generation_product_service.py`: **All checks passed!**
- Focused pytest across Product service, Video API, Wan Driver and CogVideoX Driver suites: **95 passed, 43 subtests passed**, in 2.76s.
- Targeted `python -m compileall -q` for the orchestration module, API adapter and Product-service test: completed without diagnostics.
- One non-failing AnyIO pytest-plugin warning remains: `PytestRemovedIn10Warning` because `_pytest.python.CallSpec2` was renamed to `CallSpec`.

The developer did not include `git rev-parse HEAD` in the supplied output, and the supplied command sequence did not include `git diff --check`. Accordingly, this evidence is recorded without assigning an unverified local checkout SHA and without claiming a diff-check result. The preceding style correction is committed on `main` as `02de0780e71703c75c2f2b4beba1e01fd1e98a8d`; the remote `main` HEAD observed during documentation update is that commit, but it is not asserted as the local test checkout SHA. **Status:** focused pytest, Ruff and compileall PASS as developer-reported; repository diff-check not reported. Batch G / ADR-144 remains **PARTIAL** pending real model-backed inference, production Runtime/hardware qualification, external inference-process cancellation and universal compatibility.


## 2026-12-16 — Batch G Product progress admission focused local validation PASS

**Validated revision:** `5c3006ffb9ee509ecc600200336d139d103344f6` (the current `main` HEAD after the Ruff SIM117 correction).

**Developer-reported local commands, run from `backend/`:**
- Scoped Ruff over `video_generation_product_service.py`, `video_generation_product_orchestration.py` and `test_video_generation_product_service.py`: **All checks passed!**
- Focused pytest for `tests/test_video_generation_product_service.py` and `tests/test_video_generation_api.py`: **85 passed, 51 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` (`CallSpec2` renamed to `CallSpec`), in 2.74s.
- Targeted `python -m compileall` for the Product service and orchestration modules: no diagnostics.
- `git diff --check`: no diagnostics.

**Assessment:** The focused Product progress-admission/service/API regression slice is locally validated at the stated revision. The AnyIO warning is a dependency deprecation warning and did not fail the suite. This does not qualify the entire Batch G architecture, Desktop Chat integration, real model inference, production Runtime/model/accelerator behavior or underlying process cancellation. Batch G remains **PARTIAL**.


## 2026-12-16 — Batch G Managed ComfyUI Product lifecycle service integration (LOCAL VALIDATION PENDING)

**Validated revision target:** `d3c017a907c4cba0f24d3cc17f1f72cd75b5c93c` (source/test commit; developer-local validation has not yet been reported).

**Source scope:** `backend/api/video_generation.py` and `backend/tests/test_comfyui_video_api.py`.

**Implementation:** The catalogued Managed ComfyUI video endpoint now delegates bounded progress reservation to `VideoGenerationProductService.reserve_progress_record` and disconnect-aware execution-task waiting to `await_request_task`. Removed route-local pruning/eviction that could discard active work. Typed duplicate/capacity errors map to HTTP 409/429; disconnect maps to HTTP 499. Added API regressions for duplicate active Request ID preservation and full active-capacity rejection without eviction. Native ComfyUI remains separate; output provenance and transient asset publication remain API-owned.

**Required developer-local validation (from `backend/`):**
- `pytest -q tests/test_comfyui_video_api.py tests/test_video_generation_product_service.py tests/test_video_generation_api.py`
- `ruff check api/video_generation.py tests/test_comfyui_video_api.py agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`
- `python -m compileall -q api/video_generation.py tests/test_comfyui_video_api.py agent/inference/video_generation_product_service.py`
- Repository root: `git diff --check`

No local validation has been run for this revision in the connected environment. No PASS is claimed. Batch G remains PARTIAL; remote/external inference-process termination, real model inference, production Runtime/hardware qualification and universal compatibility remain unproven.


## 2026-12-16 — Batch G Managed ComfyUI lifecycle integration: developer-local validation PASS

**Validated checkout:** `7a522cc1a9c62ba315c72db50db9c979d563425e` (confirmed by the developer's `git rev-parse HEAD` after fast-forward pull from `origin/main`).

**Developer-reported commands and results (pytest/Ruff/compileall from `backend/`; diff-check from repository root):**
- `pytest -q tests/test_comfyui_video_api.py tests/test_video_generation_product_service.py tests/test_video_generation_api.py`: **93 passed, 51 subtests passed**, in 3.42s.
- `ruff check api/video_generation.py tests/test_comfyui_video_api.py agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **All checks passed!**
- Targeted `python -m compileall -q` for the API, ComfyUI API tests, Product service and Product-service tests: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

One non-failing AnyIO/PytestRemovedIn10Warning remains: the pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias, renamed to `CallSpec`. No test or lint failure was reported.

**Assessment:** This closes local validation for the Managed ComfyUI Product lifecycle service integration and its focused Product/API regression slice at the exact validated checkout. It does not complete Batch G / ADR-144. Output provenance/finalization ownership, transient asset publication/lifecycle ownership, external inference-process cancellation qualification, Desktop Chat acceptance, real model-backed inference, production Runtime/hardware qualification and universal compatibility remain open. Batch G remains **PARTIAL**.


## 2026-12-16 — Batch G Managed ComfyUI Driver-owned output finalization (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The catalogued Managed ComfyUI video Driver now implements the shared synchronous `finalize_product_result` contract. The exact registered Driver owns output provenance revalidation and the bounded Product projection (media type, dimensions, frame count, integer frame rate, duration, model/Runtime fingerprints, mode, parameters and workflow/catalog provenance). `VideoGenerationExecutionRegistry.finalize_product_result` rechecks the registration-time descriptor/runtime binding, request/result Runtime-model-host-artifact provenance and Driver ID before invoking that finalizer, then validates the returned Product result against the execution bytes and media metadata.

The Managed ComfyUI API no longer duplicates those provenance/output checks or constructs the generation profile. It consumes the finalized Product result and retains only request/conversation-scoped transient Chat asset publication and HTTP response mapping. The separate user-owned Native ComfyUI workflow lifecycle is unchanged. This increment does not move transient asset publication into the Driver and does not claim remote Runtime/process cancellation.

Source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local pytest, scoped Ruff, targeted compileall and repository-root `git diff --check` are pending developer execution; no validation PASS is claimed. Batch G remains PARTIAL.


## 2026-12-16 — Batch G ComfyUI Driver finalization validation failure and test-import correction

**Developer-reported checkout:** c881cb733f971bc59094922049da7c53d06bbf08.

**Observed local results:** The focused pytest suite reported **151 passed, 2 failed, 51 subtests passed**, with one non-failing AnyIO PytestRemovedIn10Warning. Both failures were NameError in the two new test_comfyui_video_driver.py finalization tests because VideoGenerationExecutionRegistry was not imported. Scoped Ruff independently identified undefined names for VideoGenerationExecutionRegistry and VideoGenerationProductResult in the same test module. The failure is isolated to missing test imports; no application-code failure was reported by this run.

**Correction:** Added both existing contract types to the test module's video_generation_execution_contract import list. No production code or runtime behavior changed. Correction commit: ba54ac8ba531ac5a79ce989dd6bb23b9b4421cf2.

**Required local revalidation after fast-forwarding main:** rerun the same seven-module pytest suite, the same scoped Ruff command, targeted compileall, repository-root git diff --check, and report git rev-parse HEAD. The prior pytest result is a FAIL and must not be reclassified as PASS. The AnyIO warning is non-failing. Batch G remains PARTIAL.


## 2026-12-16 — Batch G ComfyUI finalization failure-code assertions corrected

**Developer-reported checkout:** 5ad2719a1d46fc8196e37e0bf59c5a792404e7f2.

**Observed local result:** Focused pytest reported **151 passed, 2 failed, 51 subtests passed**. Scoped Ruff reported **All checks passed!**. Both failures came from tests using `assertRaisesRegex(RuntimeError, ...)` against `RuntimeInferenceError`. The production exception intentionally exposes the stable category in `exception.code` / its string representation (`RESPONSE_INVALID`) and the detailed machine-readable cause in `exception.reason_code`; therefore the regex was asserting the wrong public field.

**Correction:** Updated both regressions to capture `RuntimeInferenceError` and assert the exact `reason_code` attribute (`COMFYUI_VIDEO_OUTPUT_PROVENANCE_INVALID` and `VIDEO_DRIVER_REGISTRATION_CHANGED`). Production behavior and exception taxonomy are unchanged. Test-only correction commit: pending.

**Required local revalidation:** Repeat the same seven-module pytest command, scoped Ruff, targeted compileall and repository-root `git diff --check`; include `git rev-parse HEAD`. No post-correction PASS is claimed. Batch G remains PARTIAL.


## 2026-12-17 — Batch H execution-contract progress telemetry regression validation

**Developer-reported checkout:** 081fce44f392057560ec79e594dcafb5d57a846a.

**Observed local results:** From the `backend` directory, `python -m pytest -q tests/test_video_generation_execution_contract.py` reported **35 passed, 1 non-failing AnyIO PytestRemovedIn10Warning**. After the final formatting-only correction to this test module, `ruff format --check tests/test_video_generation_execution_contract.py` reported **1 file already formatted**. The pytest result predates only that formatting-only correction; no test logic changed in the correction.

This evidence is limited to the execution-contract test module and its formatting. It does not establish the remaining Batch H Ruff, pytest, compileall or diff-check gates. Batch H remains PARTIAL.


## 2026-12-17 — Batch H Driver Product-finalization telemetry (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Added the `driver_output_finalized` event at the execution registry's exact registered-Driver Product finalization boundary. Successful events record measured finalization duration and allowlisted output metadata; failed events record stable failure categories. Telemetry remains best-effort and does not change finalization outcomes. Added success and missing-finalizer failure regressions.

Source and test commit: `8302aac60e39c5a90df8aad3710bd3e4b27dad74`. Developer-local pytest, scoped Ruff, Ruff format check, targeted compileall and repository-root `git diff --check` are pending. No validation PASS is claimed. This does not establish decoded-frame quality inspection, transient asset lifecycle coverage, real model inference or universal family qualification. Batch H remains PARTIAL.


## 2026-12-17 — Batch H corrective recovery after failed local validation

Developer-local validation exposed that commit `8302aac60e39c5a90df8aad3710bd3e4b27dad74` accidentally replaced the Protocol declaration rather than the concrete Registry implementation, removing public contract types and causing test collection ImportErrors. Ruff additionally reported an unused observer import and test import ordering. The contract module is being restored from the known-good pre-regression revision, with instrumentation applied only to the concrete Registry method. Validation remains FAIL/PENDING until the developer reruns the focused checks against the corrective commit. The earlier claimed Product-finalization implementation must not be treated as validated.


Corrective recovery commit: `64a9449c15deced6d2c64eeb54a11fc994e5c8ee` restored the complete execution contract module from the known-good pre-regression revision and applied finalization telemetry only to the concrete Registry implementation. Follow-up formatting commits: `b83eba30298ddea1de12fce62354a91b2a13f04d`, `6231692bb57c9a64b5b92fe8f1874123fcf32fb1`, `2603c186a9d166c5ef66422e3c0491609fa74bd3`, and `5136c0a28b5df5490f0c6d428985266caefb9c58`. The corrective source has both `VideoGenerationDriver` and `VideoGenerationExecutionRegistry` declarations restored. Developer-local pytest and Ruff validation have not yet been rerun after recovery; no PASS is claimed.


## 2026-12-17 — Batch H Product service Ruff-format revalidation

**Developer-reported checkout:** `fa192fd07ed000cb7053fdc4fa0ae7eedf912529`.

**Observed local results:** After fast-forward pull from `13d8739f7` to `fa192fd07`, the command `ruff format --check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py` reported **2 files already formatted**. `git diff --check` returned no diagnostics. The reported HEAD was `fa192fd07ed000cb7053fdc4fa0ae7eedf912529`.

This closes the previously pending Ruff-format check for these two Product-service files only. It does not replace the broader Batch H scoped Ruff, pytest, compileall, or diff-check evidence, nor establish real model inference or universal model-family qualification. Batch H remains PARTIAL.


## 2026-12-17 — Batch H Driver output-finalization telemetry schema validation

**Source/test commits:** `5f9d2708e591258795336a8fd0d60696fc62ff13`, `35ba2b5b9be66888932b782a7ce6371b7b7ee0a1`.

**Formatter-only commit:** `037e5e54f03a7db7aaa9b76c10cfd943dc92cfb5` (test-file formatting only; 11 insertions, 3 deletions).

**Developer-reported local validation after formatting:**
- `python -m pytest -q tests/test_video_runtime_observability.py tests/test_video_generation_execution_contract.py`: **65 passed, 23 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `_pytest.python.CallSpec2` alias.
- `ruff format --check` on the two scoped files: **2 files already formatted**.
- `ruff check` on the two scoped files: **All checks passed**.
- Targeted `python -m compileall -q`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

The local validation output supplied in the conversation did not include `git rev-parse HEAD`; therefore the exact checkout SHA at validation time is not asserted. The subsequent commit `037e5e54...` is formatting-only, and the developer pushed it to `main`. This evidence accepts the focused strict output-finalization telemetry schema slice only. It does not establish decoded-frame quality inspection, transient asset lifecycle completeness, external inference-process cancellation, real model-backed output or universal model-family qualification. Batch H / ADR-144 remains **PARTIAL**.


## 2026-12-18 — CUI-1 Diffusers wheelhouse reuse audit (documentation-only)

**Repository baseline:** `6604535e81f1f70d6534f82af5f7dba59e1341f7` on `main`.

**Inspection performed:** Read the existing Diffusers macOS wheelhouse builder, Diffusers wheelhouse contract, and Diffusers supply-chain audit implementation. Confirmed these are pinned to Diffusers-specific root requirements and CPython 3.14.6+/cp314 schemas; they are not directly reusable for the ComfyUI CPython 3.13 ABI candidate.

**Validation:** Documentation/source inspection only. No local command, pytest, Ruff, compileall, ComfyUI resolver, wheel download, SBOM generation, or target-host installation was run. No PASS is claimed. CUI-104 remains BLOCKED / IN PROGRESS and CUI-1 remains PARTIAL.

## 2026-12-18 — CUI-104 نخستین ComfyUI target-host resolver (کد اضافه شد؛ اجرای محلی در انتظار)

**Repository HEAD پس از پیاده‌سازی:** `a3204b3f693d64600023e1bcae22f4f879c915c5` (در زمان ثبت این مدخل).  
**Source commit:** `c682e2cfb0247bc3cd65dd1abe4f27bf68ae936a`.  
**Regression test commit:** `705521cadd51d351e09bdee12073ac440ee20604`.  
**Hardening commits:** `35fb15d9afb0922115b58c195493e618cbe976c0`, `a3204b3f693d64600023e1bcae22f4f879c915c5`.

افزوده شد:
- `backend/scripts/resolve_comfyui_macos_dependencies.py`: target validation برای macOS 15+ ARM64 و CPython 3.12/3.13، تطبیق commit و requirements digest ثابت، resolution binary-only و dry-run با PyPI stable profile، حفظ report/evidence و رد nightly تا تعیین منبع معتبر.
- `backend/tests/test_resolve_comfyui_macos_dependencies.py`: regression برای pinned roots/digest، artifact host، sdist، SHA-256 metadata، wheel tag، nightly fail-closed و source symlink.

**Validation status:** اجرا نشده است. در این محیط هیچ macOS ARM64 target host یا checkout محلی توسعه‌دهنده برای اجرای pytest/Ruff/compileall/resolution در دسترس نبود. هیچ PASS، dependency closure، wheelhouse، lock، SBOM، offline install یا MPS qualification ادعا نمی‌شود.

**Developer-local validation required:** تست هدفمند، Ruff، compileall و diff-check روی SHA جاری؛ سپس اجرای profile stable-pypi جداگانه با CPython 3.13 و 3.12 روی دستگاه فیزیکی macOS 15+ ARM64.

## 2026-12-18 — CUI-104 resolver follow-up hardening

Source-path statement correction: `89b6b5fc65e2587091e8c91d82c990f60079d8bb`. Resolver evidence now also records only the names (never values) of inherited HTTP/HTTPS/ALL/NO proxy environment variables: `df79c5147ae208fc848d223c6731a742e0149a41`. Latest code HEAD at this documentation checkpoint: `df79c5147ae208fc848d223c6731a742e0149a41`. No local tests, Ruff, compileall, pip resolution, or macOS target execution have been run.

## 2026-12-18 — CUI-104 resolver diagnostic redaction regression added

Added bounded subprocess failure diagnostics with URL user-info redaction and a regression test that rejects credential leakage. Source commit: `63de0b748d87ff65923be2aa5304af9a1d66b300`; regression test commit: `937c0782bd0885660cda7616b937c9e69ce0f951`. This is source/test registration only. Local pytest, Ruff, compileall and macOS target resolution remain pending; no PASS is claimed.

## 2026-12-18 — Developer feedback and Ruff remediation

Developer ran validation at pre-remediation HEAD 84479fd53359be4e55b403d024613fe5c580e89e:
- python -m pytest -q tests/test_resolve_comfyui_macos_dependencies.py: 10 passed, one PytestRemovedIn10Warning from installed anyio.
- ruff check: failed with five findings in the test file (I001 import sorting and four SIM117 context-manager findings).
- ruff format --check: both resolver script and test file required formatting.
- compileall and git diff --check produced no reported errors; final local HEAD remained the pre-remediation SHA.

Remediation was committed directly to main:
- resolver formatting: fe53a916beda4aed31ca77e467b02484a9612611
- test lint/context manager fixes: 6e2f4c4256b53968fa59caad5c37ed7b51c6f8a9
- test fixture formatting: 8829e4568741d5e0990c02faebd219f9c980d31c
- module docstring spacing: bde54c8be13e5a1bfdcfdbc13f467dd2159e4c1e

Current status: remediation is committed but developer rerun is pending. Do not mark Ruff/format as passing until the user reruns the same commands at the new HEAD. The 10-test PASS applies only to the pre-remediation SHA. No macOS target resolution has been performed yet.


## 2026-12-18 — CUI-104 resolver lint follow-up (test rerun PASS; one lint fix committed)

Developer-reported validation at `bf24375299b67c55c4c3c0a672af6f819edcc781`: focused resolver pytest **10 passed** with one non-failing AnyIO `PytestRemovedIn10Warning`; `ruff format --check` reported **2 files already formatted**; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. `ruff check` found one remaining `I001` import-order issue in `tests/test_resolve_comfyui_macos_dependencies.py`. The test import block was corrected in commit `d04294f566cfc12096b6e23b206bbfbb5abcb372`. The corrected HEAD has not yet been rerun locally; Ruff/pytest/format/compileall/diff-check acceptance at the new HEAD remains pending. No target-host dependency resolution, wheelhouse, lock, SBOM, offline install or MPS qualification is claimed.


## 2026-12-18 — Second resolver import-order adjustment

Developer rerun at `77710b59bc18962cc337c7b2682f0e81de0c1d74`: focused pytest **10 passed** (one non-failing AnyIO deprecation warning); `ruff format --check` passed; targeted `compileall` and `git diff --check` emitted no diagnostics. Ruff still reported `I001` in the test import block. The import block was reordered by module name in commit `82c6cd7f1dffc2de3077f2b0cf75bd88b36cf25a`. This new HEAD has not been validated locally. Do not claim lint acceptance until the developer reruns Ruff on the new SHA. CUI-104 remains blocked pending target-host resolution and dependency closure.

## 2026-12-18 — CUI-104 resolver test import-order rerun and correction

- Developer-local checkout: `a241c9fe74e843e676ce4690c5295162a77e7b3b`.
- Focused pytest: **10 passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`.
- `ruff format --check`: **2 files already formatted**.
- `ruff check`: still failed with one `I001` import-order finding in `backend/tests/test_resolve_comfyui_macos_dependencies.py`; Ruff's diagnostic explicitly placed straight imports before the `from ... import ...` statements.
- Targeted `compileall` and repository-root `git diff --check` emitted no diagnostics.
- Corrected the import block on `main` in commit `8dca3b29b174f83a82b3cc6921fee0020ebe355e`, following Ruff's exact suggested ordering. The correction has not yet been rerun locally; do not claim Ruff acceptance at the new HEAD.
- This is a test-only style correction. CUI-104 remains BLOCKED / IN PROGRESS; target-host dependency resolution and the full offline closure remain outstanding.
2026-12-18 — CUI-104 Ruff import-group remediation

Developer-local validation at `3b6a5914fdee2a578d6397a38257806f9610f6e5`: focused resolver tests **10 passed**; Ruff format check passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. Ruff check still reported one `I001` in `tests/test_resolve_comfyui_macos_dependencies.py`. The test imports were regrouped according to Ruff's emitted fix (standard-library `import` statements, blank line, then `from ... import` statements) in commit `24e2cd167b3fc0336c85a755c961399afa0584d4`. Validation of this remediation commit is pending; no lint PASS is claimed. CUI-104 remains BLOCKED / IN PROGRESS pending target-host resolution and complete reproducible dependency closure.


2026-12-18 CUI-104 Ruff follow-up: developer validation at `d48f439893c4ddafa0bc4f8da5e39436258ea59e` reported 10 focused tests passed, Ruff format passed, compileall and root diff-check without diagnostics, but one `I001` remained. The import block was changed to keep all standard-library `import` and `from` statements in one contiguous group, with the first-party `scripts` import in its own group. Code commit: `afed948126efd7d3b27fc7074632b634c4e72cde`. Local rerun on this commit is pending; Ruff acceptance is not claimed. CUI-104 remains BLOCKED / IN PROGRESS.

## 2026-12-18 — CUI-104 resolver test Ruff I001 follow-up

- Developer-reported checkout: `6124479603b179a674e95820a34c0662116f8c4a`.
- Focused resolver tests: **10 passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`.
- `ruff format --check`: both files already formatted. `git diff --check`: no diagnostics.
- `ruff check` still reported one `I001`. The developer supplied the exact `ruff check --select I001 --fix --diff` patch: remove one surplus blank line after the resolver import and before `PINNED_REQUIREMENTS`. Applied that exact patch on main in `16a4f5f11f3208299565132a6745371a9214a3d4`.
- Ruff has not yet been rerun on the corrected HEAD; lint acceptance remains pending. CUI-104 remains BLOCKED / IN PROGRESS; no target dependency closure, wheelhouse, offline install or MPS qualification is claimed.

## 2026-12-18 — CUI-104 resolver focused local validation PASS

- Developer-reported local checkout: `0b18374875203026778ee1670321867a34a86025`.
- `ruff check scripts/resolve_comfyui_macos_dependencies.py tests/test_resolve_comfyui_macos_dependencies.py`: **All checks passed**.
- `ruff format --check` on both files: **2 files already formatted**.
- Focused pytest: **10 passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` for the `CallSpec2` alias.
- Targeted `compileall`: no diagnostics. Repository-root `git diff --check`: no diagnostics.
- The shell started in `backend/`; the redundant `cd backend` printed “No such file or directory”. The subsequent Ruff, pytest and compileall commands nevertheless ran from the correct `backend/` directory, and `cd ..` returned to repository root before diff-check.
- Acceptance: resolver implementation's focused tests and scoped style/static checks are locally validated at this exact SHA. This does not qualify target-host dependency resolution, complete transitive closure, wheelhouse, lockfile, SBOM, offline install, ComfyUI startup or MPS. CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL.

## 2026-12-18 — CUI-104 target-host resolution روی دو ABI (evidence PASS؛ Runtime qualification همچنان باز)

توسعه‌دهنده روی macOS 27.2.1 / Apple Silicon ARM64 دو اجرای واقعی ارائه کرد:
- CPython 3.13.18، SOABI cpython-313-darwin، resolver exit code 0، تعداد 87 package، evidence SHA-256: e6e4e1bb4e6f6f7ec8735ccd6419a7fcf6046252e4b5f88772674ec7096c34b2.
- CPython 3.12.16، SOABI cpython-312-darwin، resolver exit code 0، تعداد 87 package، evidence SHA-256: 12dbd1c3e2bf8b71af5695d92fd0cb90ca472cfc94e49612a2397f62cb81be78.

هر دو از ComfyUI 0.46.4 commit 4fcb66254e833ef1f22a81f8bcdd033b57579618 و requirements SHA-256 beab5d20e69e5ead8c5fa864bf112c947207d6d370bdddcedc9d492545809a25 استفاده کردند. مقایسه گزارش‌ها: package set یکسان، 87 نسخه یکسان، Requires-Dist یکسان؛ 16 Wheel filename/hash به دلیل ABI متفاوت است. نسخه‌های کلیدی در هر دو یکسان‌اند، از جمله torch 2.16.0 و torchvision 0.29.2.

**Acceptance محدود:** target-host pip metadata resolution برای هر دو ABI PASS است. این PASS به معنی dependency closure مستقل، دانلود/تأیید بایت Wheel، lockfile، wheelhouse، SBOM، نصب آفلاین، startup یا MPS qualification نیست. چون README پین‌شده Apple Silicon نصب PyTorch nightly را توصیه می‌کند، stable-PyPI torch 2.16.0 هنوز انتخاب نهایی تأییدشده نیست. CPython 3.13 نامزد اصلی و 3.12 fallback باقی می‌ماند؛ ABI نهایی هنوز lock نشده است. CUI-104 همچنان BLOCKED / IN PROGRESS.


## 2026-12-18 — ComfyUI CUI-104 dual-ABI target-host resolver evidence

Developer-reported physical macOS ARM64 resolution:
- Pinned source: Comfy-Org/ComfyUI 0.46.4, commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`; `requirements.txt` SHA-256 `beab5d20e69e5ead8c5fa864bf112c947207d6d370bdddcedc9d492545809a25`; 28 direct roots.
- CPython 3.13.18 / `cpython-313-darwin`: resolver exit 0, 87 distributions, evidence SHA-256 `e6e4e1bb4e6f6f7ec8735ccd6419a7fcf6046252e4b5f88772674ec7096c34b2`.
- CPython 3.12.16 / `cpython-312-darwin`: resolver exit 0, 87 distributions, evidence SHA-256 `12dbd1c3e2bf8b71af5695d92fd0cb90ca472cfc94e49612a2397f62cb81be78`.
- Developer's report comparison: identical package sets, versions and `Requires-Dist` metadata; 16 ABI-specific wheel filenames/hashes differ. Important common versions include torch 2.16.0, torchvision 0.29.2, numpy 2.5.5 and scipy 1.18.1.

**Validation status:** target-host pip metadata resolution PASS for both tested ABI environments, based on developer-supplied terminal output. This is not a local test run performed by the assistant and is not a dependency-closure acceptance. Wheel bytes/hash verification, independent closure audit, immutable lock, wheelhouse, SBOM/license/native audit, network-disabled install, `pip check`, ComfyUI startup/API and physical MPS qualification remain unperformed. Stable torch 2.16.0 remains unresolved against the pinned README's Apple-Silicon nightly recommendation. CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL.


## 2026-12-18 — ComfyUI CUI-104 independent metadata dependency-closure auditor added

- Added backend/scripts/audit_comfyui_macos_resolution.py to independently validate resolver evidence identity, exact pinned roots, target/ABI/marker/tag binding, PEP 508 dependency edges, extras propagation, version constraints, direct-root set and graph reachability.
- Added backend/tests/test_audit_comfyui_macos_resolution.py covering complete transitive closure, extras markers, missing dependency, orphan package, direct-root mismatch, pinned-root substitution, fingerprint tampering, target substitution, wheel-tag mismatch, direct URL dependency and unapproved artifact host.
- This is implementation evidence only. The new tests and auditor have **not** been executed locally; no PASS is claimed.
- The auditor consumes pip report metadata and does not fetch or inspect wheel bytes. It explicitly does not create a canonical lock, wheelhouse or SBOM and does not prove publisher identity, offline installation, ComfyUI startup/API or MPS.
- CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL pending developer-local validation and subsequent artifact-level qualification.


### CUI-104 auditor hardening follow-up (2026-12-18)

- Tightened target binding to the exact CPython SOABI and packaging version in addition to the full Python version, marker environment and wheel tags.
- Added regression coverage for malformed resolver evidence and SOABI substitution.
- Tests remain unexecuted locally; no PASS is claimed.


## 2026-12-18 — ComfyUI CUI-104 auditor initial local validation and fixture correction

Developer-provided local run on Python 3.14.6:
- `pytest tests/test_audit_comfyui_macos_resolution.py`: **5 failed, 7 passed** (12 collected). All five failures were caused by the shared fixture assigning version 1.0 to all 28 direct roots, violating exact/minimum versions in the pinned root requirements. The auditor correctly rejected the unresolved root before reaching the intended negative assertions.
- `ruff check`: one I001 import-order failure.
- `ruff format --check`: both auditor and test file required formatting.
- `compileall`: command emitted no diagnostics in the supplied transcript; no separate exit code was provided.
- AnyIO emitted a `PytestRemovedIn10Warning`.

Follow-up committed to main: fixtures now derive versions from exact pins/lower bounds; import ordering and Ruff formatting were adjusted. **Post-fix validation has not yet been run.** The initial failure is not recorded as a pass. CUI-104 remains BLOCKED pending rerun and real CPython 3.12/3.13 evidence audit.


## 2026-12-18 — ComfyUI CUI-104 Python-version marker diagnostic

Developer supplied the exact Requires-Dist metadata and marker evaluation for the three edges present only in the CPython 3.12 closure graph:

- aiohttp==3.14.5: typing_extensions>=4.4; python_version < "3.13" — true on Python 3.12.16, false on Python 3.13.18.
- aiosignal==1.4.0: typing-extensions>=4.2; python_version < "3.13" — true on Python 3.12.16, false on Python 3.13.18.
- httpx2==2.18.1: typing-extensions>=4.5.0; python_version < '3.13' — true on Python 3.12.16, false on Python 3.13.18.

The three CPython-3.12-only graph edges are expected PEP 508 marker behavior. This resolves the previously open explanation for the 94-versus-91 edge count; it does not change the metadata-closure acceptance or establish wheel-byte verification, lock/wheelhouse, SBOM/license, offline installation, ComfyUI startup/API, MPS, PyTorch source approval or publisher trust. CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL. This entry records developer-supplied diagnostic output; no new local tests or static checks are claimed by this documentation update.


## 2026-12-18 — ComfyUI CUI-104 wheel acquisition implementation added

- Added ComfyUIWheelhouseAcquirer and CLI entry point. It re-runs the metadata closure auditor, binds the supplied audit to the exact resolution evidence, cross-checks each exact wheel filename/URL/SHA-256 against the matching PyPI release JSON, obtains bounded artifact sizes, downloads wheel bytes to private staging, verifies actual byte count and SHA-256, then atomically publishes an inert wheelhouse with a verification manifest.
- Added focused tests for successful byte verification, tampered bytes/staging cleanup, explicit consent, and audit/evidence substitution.
- The code has not yet been run locally. Ruff, format, compileall and pytest outcomes are NOT REPORTED; no implementation PASS or real wheel acquisition is claimed.
- No package extraction/import/installation/execution occurs. PyPI digest matching is not publisher authentication. Lockfile, bundle, SBOM/license, offline installation, startup/API, MPS and publisher trust remain open. CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL.


## 2026-12-18 — CUI-104 acquisition timeout regression (LOCAL VALIDATION PENDING)

- Source commit: `c9b9a69fffa3c9c81340bd2522cff3dd3212dadc`.
- Test commit: `11e8a674e192c5605f728aeddcba5445bdbf74fb`.
- Changed the per-request HTTP timeout default from 45s to 300s, raised the accepted maximum from 120s to 600s, and exposed `--timeout-seconds` in the CLI. The overall acquisition deadline remains 3,600s.
- Added unit coverage for 300s/600s acceptance and invalid timeout rejection.
- Developer independently streamed `av==19.1.0` on macOS ARM64 / CPython 3.13.18: HTTP 200, 20,143,144 bytes, 55.7s, exact SHA-256 match `13cc54108dbbc010a15d94692319dd4184ec21cba46616f0517bf589dbdf8143`. This was a diagnostic stream, not a persisted wheelhouse artifact.
- Ruff, format, pytest, compileall and diff-check have not yet been rerun on the new HEAD. No code/test PASS is claimed. Full 80-package acquisition, canonical lock, SBOM/license, offline install, startup/API, MPS and publisher trust remain open; CUI-104 remains BLOCKED and CUI-1 PARTIAL.


### CUI-104 timeout CLI validation follow-up

- Follow-up source commit: `35d9c096762af175c434e92a5ee5a5a00a033b8d`; test commit: `4aad33998e501076dc21d8194e93475a1ee0ee05`.
- CLI now rejects timeout values outside (0, 600] through argparse instead of exposing an uncaught constructor exception. Regression coverage also asserts the 300-second default.
- This remains unvalidated locally. No PASS is claimed until Ruff, format, focused pytest, compileall and diff-check are run against the exact current HEAD.

## 2026-12-18 — CUI-104 wheel acquisition focused developer-local validation

Developer-provided macOS validation was run after fast-forwarding to exact HEAD `094d09d42df12f28f0644dca954c2c78347930e8`:
- `ruff check agent/inference/comfyui_wheelhouse_acquisition.py tests/test_comfyui_wheelhouse_acquisition.py`: **PASS**.
- `ruff format --check` on the same two files: **PASS** (2 files already formatted).
- `python -m pytest -q tests/test_comfyui_wheelhouse_acquisition.py`: **6 passed, 5 subtests passed**; one non-failing AnyIO `PytestRemovedIn10Warning` for deprecated `CallSpec2`.
- Targeted `compileall`: **PASS**, no diagnostics.
- `git diff --check b35e544ca839a3825f2f42ab42ab8d262ae3ccaa..HEAD`: **PASS**, no diagnostics.
- Final local HEAD remained `094d09d42df12f28f0644dca954c2c78347930e8`.

The developer reported 215 untracked paths in the working tree, primarily under runtime-generated `backend/data/`, `backend/artifacts/`, plus local generated files. They were not staged, modified, or deleted as part of this validation. This validation is limited to the acquisition implementation's focused unit/static-check slice; it does not demonstrate a complete 80-wheel acquisition, canonical lock/bundle, SBOM/license closure, offline installation, ComfyUI startup/API, MPS qualification, PyTorch source approval or publisher authentication. CUI-104 remains **BLOCKED** and CUI-1 remains **PARTIAL**.


## 2026-12-18 — ComfyUI canonical lock focused validation and formatting follow-up

Developer-provided validation at exact HEAD `f5a3db129f8395de1f197bd32940ada9033c9bda`:
- Ruff check on canonical lock, wheelhouse acquisition and tests: **PASS**.
- Ruff format check: **FAIL**, two formatting-only findings in `comfyui_canonical_lock.py`.
- Focused CUI-104 suite (canonical lock, acquisition, resolver, auditor): **35 passed, 5 subtests passed**; one non-failing AnyIO deprecation warning.
- Targeted compileall: **PASS**.
- `git diff --check 786574eae4946055ba9c7788efec2871f3f89f2e..HEAD`: **PASS**.

The two formatter findings were corrected in commit `200a6050d5f5bbc449debf39963c0adfe7a5ee2b`. Developer then fast-forwarded to that exact SHA and reported Ruff format check on all four scoped files, Ruff check and diff-check all **PASS**. Pytest and compileall were not rerun at the final formatting-only SHA; their PASS results above belong to parent SHA `f5a3db1...`. No full wheelhouse acquisition, real-artifact canonical lock, SBOM/license approval, publisher authentication, offline install, ComfyUI startup/API or physical MPS qualification is established. CUI-104 remains **BLOCKED**; CUI-1 remains **PARTIAL**.


## 2026-12-18 — ComfyUI CUI-104 canonical lock focused local validation

Validation was run locally from `backend/` at code HEAD `92a3ac192b24dc8bb0a4d3fa8a241b8b8c6bc1f2`:

- Command: `.venv/bin/python -m pytest tests/test_comfyui_canonical_lock.py tests/test_comfyui_wheelhouse_acquisition.py tests/test_resolve_comfyui_macos_dependencies.py tests/test_audit_comfyui_macos_resolution.py -q`
  - Result: **35 passed, 5 subtests passed**.
- Command: `.venv/bin/ruff check` on the two implementation files, two resolver/auditor scripts and four corresponding tests.
  - Result: **PASS**.
- Command: `.venv/bin/ruff format --check` on the same 8 files.
  - Result: **PASS; 8 files already formatted**.
- Command: `.venv/bin/python -m compileall -q` on the same implementation/script/test files.
  - Result: **PASS**.
- Command: `git diff --check`.
  - Result: **PASS**.

The initial invocation from repository root used backend-relative paths and exited before collecting tests; it was rerun from `backend/` as recorded above. The successful focused suite validates code/test behavior only. It does not prove a real complete wheel acquisition, artifact-derived canonical lock, SBOM/license review, publisher authentication, network-disabled installation, ComfyUI startup/API, or physical Apple Silicon MPS. CUI-104 remains **BLOCKED**, CUI-1 remains **PARTIAL**, and `runtime_installable=false`.


## 2026-12-18 — ComfyUI offline wheel metadata/license SBOM audit

Code commit: `8623f221b84e2085f9101ae36db3e2b22baf2ddc` on `main`.

Commands were run from `backend/`:

- `.venv/bin/python -m pytest tests/test_audit_comfyui_wheelhouse.py tests/test_comfyui_canonical_lock.py tests/test_comfyui_wheelhouse_acquisition.py tests/test_resolve_comfyui_macos_dependencies.py tests/test_audit_comfyui_macos_resolution.py -q` — **44 passed, 5 subtests passed**.
- `.venv/bin/ruff check` on the new audit script/test and the eight existing CUI-104 source/test files — **PASS**.
- `.venv/bin/ruff format --check` on the same 10 files — **PASS; 10 files already formatted**.
- `.venv/bin/python -m compileall -q` on the same 10 files — **PASS**.
- `git diff --check` — **PASS**.

Coverage includes SPDX package output, raw License metadata/file hashes, wheel-byte tampering, unexpected inventory, missing or traversal License-File declarations, archive path traversal, audit substitution, METADATA identity mismatch and output non-overwrite. Validation used test fixtures only; no real ComfyUI wheelhouse was present or audited. The tool leaves license review, SBOM completeness, publisher identity, offline install, runtime installability and MPS unapproved. CUI-104 remains **BLOCKED**, CUI-1 remains **PARTIAL**, and `runtime_installable=false`.


## 2026-12-18 — ComfyUI card signed-candidate review wiring

Commands were run from `desktop/`:

- `flutter test test/bundled_inference_engines_section_test.dart` — **25 passed**.
- `flutter analyze lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/bundled_inference_engines_section_test.dart` — **10 diagnostics** (9 style infos and 1 unused-local warning); analyzer is not clean.
- Repository-root `git diff --check` — **PASS**.

Regression coverage verifies ComfyUI review routing and that only an installable signed-manifest candidate is presented for approval. This validates Desktop wiring with fixtures only. There is no signed ComfyUI package set in the release configuration, and no actual download/install was performed. CUI-104 remains **BLOCKED** and CUI-1 remains **PARTIAL**.

Backend candidate-provider follow-up:

- `.venv/bin/python -m pytest tests/test_runtime_consent_provider.py -k comfyui_card_review_uses_only_signed_candidates -q` — **1 passed, 44 deselected**.
- `.venv/bin/ruff check agent/inference/runtime_consent_provider.py tests/test_runtime_consent_provider.py` — **PASS**.
- Full `tests/test_runtime_consent_provider.py` — **43 passed, 2 failed, 7 subtests passed**. The failures are the existing `test_llama_cpp_install_preserves_safe_installer_failure_code` and `test_diffusers_pypi_approval_installs_with_local_backend_python`; both stop at their unrelated host/target revalidation checks. They were not changed as part of ComfyUI.
- Ruff format check reports the two large existing files would be reformatted. Formatting was not applied to avoid unrelated churn.

Audit note: the signed-manifest path downloads artifacts after approval; this test does not validate a ComfyUI portable offline bundle. No ComfyUI bundle review/import API or offline installer exists in the current source tree.


## 2026-12-18 — CUI-1 ABI and managed inference target audit

Read-only source/host checks:

- `backend/.venv/bin/python -c 'import platform,sys; print(platform.python_implementation(), platform.python_version(), platform.machine(), platform.mac_ver()[0], sys.platform)'` — **CPython 3.14.6, arm64, macOS 27.2.1, darwin**.
- `RuntimeConsentCandidateProvider._candidate_installable` requires a signed candidate's Python minor to match the currently running Backend interpreter.
- `ComfyUIManagedInferenceAdapter` declares Linux x86_64/CUDA only and supports safetensors text-to-image only.

No artifact acquisition or runtime test was performed. Earlier dual-ABI resolver results recorded in audit section 14 are metadata-resolution evidence only; they do not override the provider's interpreter gate or establish macOS/MPS inference. This addendum leaves CUI-104 **BLOCKED** and CUI-1 **PARTIAL**.


## 2026-12-18 — CUI-1 packaged trust and replay bootstrap audit

Read-only source checks:

- `desktop/macos/Runner/runtime-acquisition-config.json` is `{}`. `RuntimeAcquisitionConfigResource.read` rejects an empty JSON object; Release `AppDelegate` only forwards accepted config to the Backend.
- `RuntimeConsentCandidateProvider._ensure_acquisition_context` requires the app-bundled acquisition config, then uses `RuntimeManifestReplayStateOwner.open_existing()`.
- `RuntimeManifestReplayStateOwner` documents that `open_existing()` never initializes missing state and is not invoked during Backend startup. Source references to `provision()` are acceptance/debug tooling; no packaged-app first-run provisioning path was found.

No trust material, endpoint, replay state or network operation was created. Signed catalog review remains unavailable in the checked-in packaged app; CUI-1 **PARTIAL**, CUI-104 **BLOCKED**.

## 2026-12-18 — ComfyUI unsigned offline bundle Registry increment (PENDING LOCAL VALIDATION)

**Scope:** `backend/agent/inference/runtime_registry.py` and `backend/tests/test_runtime_registry.py`.

**Changes:** Added the dedicated `comfyui_offline_bundle` source kind with exact macOS arm64/Metal and CPython 3.13 restrictions, bundle fingerprint/SHA/size validation, no synthetic signed-manifest provenance, and required ComfyUI/Torch package inventory. Added round-trip and invalid-target/ABI/digest/package-closure regression cases.

**Command:** Not run in this environment.
**Result:** No local test, Ruff, compileall or diff-check evidence available.
**Tests:** Added; execution pending developer-local validation.
**Status:** PENDING — no PASS claimed. CUI-104 remains BLOCKED; no ComfyUI installability or end-to-end offline installation is established.

## 2026-12-18 — ComfyUI unsigned offline bundle verifier (PENDING LOCAL VALIDATION)

**Scope:** `backend/agent/inference/comfyui_unsigned_offline_bundle.py` and `backend/tests/test_comfyui_unsigned_offline_bundle.py`.

**Changes:** Added a separate strict unsigned ZIP verifier with an exact v1 manifest schema, duplicate-key rejection, archive and per-artifact SHA-256 checks, exact member inventory, target/ABI checks, path and member-type restrictions, expansion/compression-ratio limits, deterministic bundle fingerprint, and explicit false publisher/signature-binding flags. Added seven focused regression tests.

**Command:** Not run in this environment.
**Result:** No local pytest, Ruff, compileall or diff-check evidence available.
**Tests:** Added; execution pending developer-local validation.
**Status:** PENDING — no PASS claimed. Candidate/consent, installer, API and Desktop integration remain outstanding; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI unsigned verifier ZIP hardening (PENDING LOCAL VALIDATION)

**Scope:** `backend/agent/inference/comfyui_unsigned_offline_bundle.py`, `backend/tests/test_comfyui_unsigned_offline_bundle.py`.

**Changes:** Corrected a malformed source newline in the manifest parser and added tests for symlink ZIP members and encrypted-member flags. Nine focused tests are present in the test module.

**Command:** Not run in this environment.
**Result:** No local test, Ruff, compileall or diff-check evidence available.
**Status:** PENDING — no PASS claimed. Runtime consent, persistent bundle storage, offline installation, API and Desktop integration remain outstanding; CUI-104 remains BLOCKED.


## 2026-12-18 — ComfyUI unsigned bundle store and candidate increment (PENDING LOCAL VALIDATION)

**Scope:** `backend/agent/inference/comfyui_unsigned_offline_bundle_store.py` and `backend/agent/inference/comfyui_unsigned_offline_bundle_candidate.py`.

**Changes:** Added private content-addressed storage for unsigned ComfyUI archives, detached digest verification, no-follow source opening, bounded capacity, private file permissions and verifier-on-read. Added deterministic candidate derivation from a reverified archive, binding upstream version/commit, target, Python ABI, artifact inventory and archive identity. Candidate trust flags remain false and installability remains false.

**Command:** Not run in this environment.
**Result:** No local pytest, Ruff, compileall or diff-check evidence available.
**Status:** PENDING — no PASS claimed. RuntimeConsentIdentity/provider/API, offline installer and Desktop integration remain outstanding; CUI-104 remains BLOCKED.


## 2026-12-18 — ComfyUI unsigned consent/API integration (PENDING LOCAL VALIDATION)

**Scope:** Runtime consent identity/provider, local API and focused tests.

**Changes:** Added exact source-specific ComfyUI unsigned identity persistence/reconstruction; provider archive import and digest-bound revalidation; dedicated authenticated local review API; explicit trust metadata and approval rejection while dependency closure, license/SBOM and deny-network execution gates remain unproven. Added consent identity/approval-gate and API route regression source.

**Command:** Not run in this environment.
**Result:** No local pytest, Ruff, compileall, Flutter tests or diff-check evidence available.
**Status:** PENDING — no PASS claimed. ComfyUI is not installable; offline installer and Desktop local-bundle selection remain outstanding. CUI-104 remains BLOCKED.


**Desktop changes:** Added the local ComfyUI ZIP selection/staging flow, API call and strict response identity checks; the card displays unsigned trust state and keeps approval disabled. Desktop regression source covers the non-installable unsigned review. No Flutter or backend tests were executed.


## 2026-12-19 — Backend test failure batch (12 tests) — PASS (full suite, local macOS)

**Scope:** Runtime bootstrap, Computer Use operation contract, and stale test mocks/expectations.

**Changes:** `runtime_bootstrap` ignores the explicit executable when `MYAGENT_APP_BUNDLE_PATH` is set (managed Runtime root remains fallback); `operation_models` requires `AXCheckBox` for CLICK with `ui.checkbox.toggle`; tests updated (`sys.implementation.version` mock, metal targets, HF catalog detail mock, router path via OpenAPI, `cancel_request`, local llama.cpp adapter matrix, catalog source count 31, unmocked direct-review resolvers). Commits: `0272e2b`, `7c6a330`.

**Command:** `cd backend && python -m pytest -q tests`
**Result:** 5910 passed, 18 skipped, 1268 subtests passed (local macOS, Python 3.14).
**Status:** PASS (full backend suite).

## 2026-12-19 — ComfyUI official upstream resolver correction (LOCAL VALIDATION PENDING)

**Scope:** Direct ComfyUI offline source acquisition/install path.

**Changes:** Replaced the stale `comfyanonymous/ComfyUI` Commits API and codeload source identity with the official `Comfy-Org/ComfyUI` repository. The generated bundle manifest and install-side repository check share the same canonical constant. Added a regression for the repository/API identity and updated the install fixture's repository URL.

**Commands:** Not run in this remote editing environment. Developer-local focused test, Ruff and compile checks are required.

**Result:** Source edits committed to `main`; validation evidence not yet available.

**Status:** PENDING — no PASS claimed. Real download, wheelhouse completeness, offline installation and MPS qualification remain unverified.

**Commits:** `437c0110ff2b027c9fa84f74d24b605bf2bc3618`, `829bcbd6c7a41408ddd39bbba5db70f9ca57d663`.

## 2026-12-19 — ComfyUI direct-upstream Ruff cleanup (LOCAL REVALIDATION PENDING)

Developer-local focused pytest completed with **6 passed** on CPython 3.14.6. The subsequent Ruff command identified four findings in the new direct-upstream path/tests: unused `asyncio`, legacy `typing.Callable` import, implicit string concatenation in the MPS probe argument list, and an unused `_safe_extract` test import. Removed the unused imports, moved `Callable` to `collections.abc`, and parenthesized the MPS probe string. Developer reported `compileall` completed without output. Ruff must be rerun after pulling the cleanup commits; no Ruff PASS is claimed yet.

The local environment is CPython 3.14.6, while the direct ComfyUI acquisition/install path intentionally gates on CPython 3.13. Therefore the six unit tests validate mocked installer behavior and repository identity, but do not validate actual acquisition/install on this interpreter. CUI-104 remains BLOCKED pending a correctly provisioned CPython 3.13 target and full dependency-closure/MPS qualification.


## 2026-12-19 — ComfyUI direct-upstream local validation follow-up

**Developer-reported commands:** `ruff check agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`; `python -m pytest tests/test_comfyui_direct_upstream.py -q`; `python -m compileall -q agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`.

**Results:** Focused pytest: **6 passed**, with one third-party AnyIO deprecation warning. Compileall completed without output. Ruff found one remaining `I001` import-order issue in `comfyui_direct_upstream.py`; corrected by moving `collections.abc.Callable` before `pathlib` imports. Ruff must be rerun after this commit; no Ruff PASS is claimed yet.

**Status:** Partial local validation only. The local interpreter is CPython 3.14.6; this does not qualify the ComfyUI CPython 3.13 runtime, real download, offline dependency installation, startup or MPS. CUI-104 remains BLOCKED.


## 2026-12-19 — ComfyUI direct-upstream local validation PASS

Developer pulled `main` at `03a26918ffae39d92ae95f3e9c00d67e9cb792aa` and reran the focused checks.

- `ruff check agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`: **All checks passed**.
- `python -m pytest tests/test_comfyui_direct_upstream.py -q`: **6 passed**, one third-party AnyIO `PytestRemovedIn10Warning`.
- `python -m compileall -q agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`: completed without output (success).

**Status:** Focused source-level local validation PASS. This does not qualify CPython 3.13 acquisition/install, real upstream download, dependency wheelhouse completeness, offline installation, ComfyUI startup or Apple Silicon MPS. CUI-104 remains BLOCKED.

## 2026-12-19 — ComfyUI acquisition progress delivery (VALIDATION PENDING)

**Source revision:** `51b2463c4179c0c2314ec14eaefb24e1abc03f07`.

**Implemented:** durable Backend acquisition operation; source byte progress events; bounded dependency-output activity; cooperative cancellation; authenticated result handoff with bundle size/SHA-256 revalidation; Desktop polling, percentage/byte display when total is known, indeterminate dependency progress and focused widget regressions.

**Required developer-local validation (not yet run):**

Backend:
- `pytest -q tests/test_comfyui_direct_upstream.py tests/test_runtime_consent_api.py`
- `ruff check agent/inference/comfyui_direct_upstream.py agent/inference/runtime_install_operations.py api/runtime_consent.py tests/test_comfyui_direct_upstream.py tests/test_runtime_consent_api.py`
- `ruff format --check agent/inference/comfyui_direct_upstream.py agent/inference/runtime_install_operations.py api/runtime_consent.py tests/test_comfyui_direct_upstream.py tests/test_runtime_consent_api.py`
- `python -m compileall -q agent/inference/comfyui_direct_upstream.py agent/inference/runtime_install_operations.py api/runtime_consent.py tests/test_comfyui_direct_upstream.py tests/test_runtime_consent_api.py`

Desktop:
- `dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart test/bundled_inference_engines_section_test.dart`
- `flutter test test/bundled_inference_engines_section_test.dart`
- `flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart`

Also run repository-root `git diff --check` and include `git rev-parse HEAD` in the submitted output. No PASS is claimed until these commands are run against the exact committed revision. Live acquisition, full dependency closure, offline installation, ComfyUI startup/API and MPS qualification remain separate gates; CUI-104 remains BLOCKED.


## 2026-12-19 — ComfyUI progress Backend validation follow-up (PARTIAL; Ruff cleanup committed)

Developer pulled `a2087c781c5640e7c520ad542d498d362a931079` and reported:
- `pytest -q tests/test_comfyui_direct_upstream.py tests/test_runtime_consent_api.py`: **41 passed**, one third-party AnyIO `PytestRemovedIn10Warning`.
- `ruff format` reformatted four files; the subsequent `ruff format --check` reported five files already formatted.
- `python -m compileall -q ...`: no diagnostics reported.
- `ruff check ...`: **failed with five findings**: one SIM102 nested conditional in the async pip output callback and four I001 local import-group ordering findings in `api/runtime_consent.py`.

The five lint findings were corrected on main in `6f1cc38e854973822afd46524b504e0e46e98a5a`. Ruff check, formatting and focused tests must be rerun against that revision before recording a clean Backend validation PASS. The developer's local `ruff format` changed four working-tree files; inspect `git status --short` before pulling and preserve those edits (do not reset/discard them). Desktop Dart/Flutter checks and live acquisition remain pending. The reported Python environment is CPython 3.14.6; this does not qualify the ComfyUI CPython 3.13 runtime. CUI-104 remains BLOCKED.

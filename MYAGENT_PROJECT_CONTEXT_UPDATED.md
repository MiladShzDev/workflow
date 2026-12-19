## 2026-12-19 — ComfyUI direct-upstream focused validation PASS

Developer-provided local validation after the formatter follow-up on the then-current `main` revision (expected HEAD `6991162efad5880aa4bc3f28180c88674837275b`; the local command output did not include `git rev-parse HEAD`):

- `pytest -q tests/test_comfyui_direct_upstream.py`: **8 passed**, one non-failing AnyIO `PytestRemovedIn10Warning`.
- `ruff check agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`: **PASS**, “All checks passed!”.
- `ruff format --check agent/inference/comfyui_direct_upstream.py tests/test_comfyui_direct_upstream.py`: **PASS**, 2 files already formatted.
- `python -m compileall -q agent/inference/comfyui_direct_upstream.py`: completed without diagnostics; command sequence continued successfully.

**Result:** focused tests, Ruff lint, Ruff formatting and targeted compileall are **PASS** according to developer-provided output. Exact local tested SHA was not printed, so this evidence is associated with the current main follow-up but is not independently SHA-bound. This does not validate full Backend suite, real dependency acquisition, API/Desktop progress streaming, offline installation, ComfyUI startup/API, or MPS qualification. CUI-104 remains **BLOCKED**.

## 2026-12-19 — ComfyUI formatter final follow-up

Developer-local validation at the current pre-formatting main revision reported: focused tests **8 passed** (one non-failing AnyIO `PytestRemovedIn10Warning`), `ruff check` **PASS**, and `compileall` completed without diagnostics. `ruff format --check` identified two remaining long error-code raises in `comfyui_direct_upstream.py`; both were reformatted in commit `142fe241ffa844f5ab014eb54a907af90ae8a3e2`. The test/static results were produced before this formatting-only commit; post-commit checks are still required before recording a complete validation PASS. Desktop progress streaming and CUI-104 qualification remain outstanding.

## 2026-12-19 — ComfyUI async-acquisition formatter follow-up

Applied the remaining Ruff-format adjustments identified by the developer's output, including the source module docstring/import separation and regression-test fixture formatting. Additional commits: `4a9d890563a37fb8301304597ad87965462c6f7e`, `a8c0c51d7b10b1393ee8b38bc4b8d736037234f1`, `371b6cb803cb144dea5135158863609266562be5`, `82ba9551fddae2f257652442a6533058911fecc1`. The developer's 8-pass pytest result predates these formatting-only corrections. Re-run all focused checks at current main before accepting lint/format status. API-to-Desktop live progress reporting is still not implemented; CUI-104 remains BLOCKED.

## 2026-12-19 — ComfyUI async-acquisition developer feedback and lint follow-up

Developer ran the focused direct-upstream tests at the prior implementation: **8 passed** (one non-failing AnyIO/pytest deprecation warning). The same run reported Ruff UP041/I001 and Ruff format differences in the acquisition source and test module. Corrected the aliased timeout exceptions, test import ordering/unused import, and applied formatter changes based on the reported Ruff diff. Follow-up commits: `78424466625eefd2c206ea73540f1511c4eec8f3` and `3b6b651764816e058d51f04737c8046aea2edde3`. Re-run tests, Ruff check, Ruff format check and compileall at the current main HEAD before treating the lint follow-up as accepted. CUI-104 remains BLOCKED; Desktop progress streaming remains outstanding.

## 2026-12-19 — ComfyUI dependency acquisition event-loop and diagnostics correction (LOCAL VALIDATION PENDING)

The direct-upstream acquisition path previously invoked synchronous `subprocess.run` for `pip download` inside an async FastAPI request. The subprocess output was captured and discarded, and dependency acquisition could block the Backend event loop. Replaced only the acquisition-phase invocation with a bounded asynchronous subprocess runner that drains combined output, emits sanitized activity counts through the existing progress callback, terminates/kills the child on timeout or cancellation, and returns a dedicated dependency-acquisition failure code. Empty/oversized wheelhouse now has a more specific failure code. Added focused async-runner success/activity and nonzero-exit tests. Commits: `aba1434ff9a8712a27861bc18bb8ab15707ab211` and `e893974425b379ca7d4f3e79523c1ec268632100`. Local pytest, Ruff, compileall, Desktop analyzer and macOS acquisition remain unrun; no PASS is claimed. The current API does not yet expose callback events as a Desktop progress stream, so visible percentage/phase polling remains outstanding. CUI-104 remains BLOCKED.

## 2026-12-19 — Execution Engine context/action contract regression (FOCUSED LOCAL PASS)

Developer reported the focused Execution Engine/context/action regression suite passing: **30 passed**, with one existing AnyIO `PytestRemovedIn10Warning`. Coverage includes context projection, request identity, action-result identity/failure handling, partial execution, single-provider action execution, coding routing, local actions and provider integration. The local output did not include the exact Git HEAD, so the tested SHA is not recorded. This is a focused regression PASS only; the earlier full Backend suite still had unrelated failures that remain untriaged.

---

## 2026-12-19 — Desktop native inference source recovery (VALIDATION PENDING)

The latest local analyzer report showed parser failures beginning at line 5957 and a large cascade of invalid `static` declarations. The main-branch `native_inference_service.dart` had grown to 17,079 lines with duplicated/orphaned content after the class terminator. It was restored from known revision `5e02c37c42bb490c97ae14d4d8bacaccd0c20780` (5,956 lines), with the missing shared 64-character SHA-256 RegExp declaration added. The current source is 5,957 lines and ends at the class terminator. This source inspection is not a substitute for local Dart analysis; Flutter Analyze, Desktop tests and macOS build remain pending. No PASS is claimed.

## 2026-12-19 — ComfyUI MPS failure publication regression (VALIDATION PENDING)

Added a negative install test that forces the MPS probe to fail and asserts the installer returns `comfyui_mps_qualification_failed` without publishing the runtime directory. Corrected newline escaping in generated source/launcher fixtures. Test commits: `6c1f3b64fa7fb92953bb4d84fc3640b375a52842` and `430564a4a16fcee7d66d0739453aea2338abbeb4`. No local execution has occurred; no PASS is claimed.

## 2026-12-19 — ComfyUI offline install dependency/MPS postconditions (VALIDATION PENDING)

The offline installer now runs `pip check`, imports Torch/TorchVision, and requires MPS to be built and available before publishing the runtime. Failed qualification aborts publication. Regression coverage verifies both checks are invoked. Implementation commit: `6b5555ce18a1ea7879f9d5e85e313706f1733a01`; test commit: `4c115d5591fa2854a558c4a435cc374ed0a395d1`. Local validation and physical Apple Silicon installation remain pending; no PASS is claimed. CUI-104 remains BLOCKED.

## 2026-12-19 — ComfyUI source ZIP extraction hardening (VALIDATION PENDING)

The direct offline acquisition path now uses bounded, preflighted streaming extraction instead of `ZipFile.extractall()`. It rejects traversal/absolute/backslash paths, encrypted/symlink/special members, duplicate/case-fold collisions, file/directory conflicts and oversized/high-ratio entries; files are created exclusively and checked against declared sizes. Regression coverage includes symlink and case-insensitive collision archives. Implementation commits: `c0d1144921d3dd17b13eb043bfd0d949a58f6ad9`, `e07e99be41a41c4c67f0420202ee1725cda5c691`, `c15de49d05113ac1e2ffedc6f2a0355109d4cc77`; tests: `d431d3947c0ac198f82d76fb298b51faf8249bdc`. Local validation remains pending; no PASS is claimed. CUI-104 and runtime qualification remain incomplete.

## 2026-12-19 — ComfyUI source-layout preflight (VALIDATION PENDING)\n\nThe direct offline installer now rejects extracted ComfyUI source archives missing `requirements.txt`, `main.py`, `nodes.py` or the `comfy/` directory before creating the venv/installing dependencies. Added missing-layout regression coverage. Commits: `633435b32e43ea296bac531ed32138f8c2a34fb6` and `9390c5fbe0b2651493282220567a239d5659712e`. Local tests/static checks have not been run; no PASS is claimed. This structural preflight does not close dependency, license/SBOM, MPS, startup or network-isolation gates; CUI-104 remains BLOCKED.\n\n## 2026-12-19 — ComfyUI direct offline install hardening (VALIDATION PENDING)

The existing Desktop → Backend ComfyUI acquisition/install path is now bound to the downloaded archive SHA-256: Desktop sends the digest returned by acquisition, Backend requires it, the installer verifies the digest before reading the archive and rechecks it before atomic runtime publication. Outer ZIP processing now enforces an exact member inventory, rejects duplicate/unsafe/encrypted/symlink entries and unlisted files, bounds expanded size and wheel count, and streams source/wheel payloads while checking manifest digests. The runtime staging parent is provisioned before creating the staging directory. Added focused regression coverage for digest mismatch and API route/payload requirements. Local tests, Ruff, compileall and physical macOS install were not run; no PASS is claimed. This does not prove dependency closure, license/SBOM completeness, ComfyUI startup, MPS behavior or runtime readiness; CUI-104 remains BLOCKED.

Desktop ComfyUI Install now selects a local ZIP, stages it, hashes it and calls the unsigned review endpoint. The returned candidate is displayed as non-installable with approval disabled. Signed online ComfyUI candidate review is no longer the card's default route. The actual offline installer and proof of dependency closure, licensing/SBOM and OS-enforced deny-network execution are still not implemented; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI unsigned consent/API integration (PENDING VALIDATION)

Added `comfyui_offline_bundle` as a separate source-specific Runtime Consent identity bound to upstream commit, ComfyUI version, macOS arm64/Metal, CPython 3.13, bundle fingerprint and archive SHA/size. Added provider import/revalidation against the ComfyUI content-addressed store and the authenticated local `comfyui-unsigned-offline-bundle-review` API. Trust flags remain explicitly false. Approval is rejected until dependency closure, license/SBOM and OS-enforced offline execution gates are evidenced. Tests were added but not run; no PASS is claimed. Offline installer, Desktop local ZIP picker and end-to-end Registry publication remain outstanding; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI unsigned bundle persistence/candidate slice (PENDING VALIDATION)

Added `backend/agent/inference/comfyui_unsigned_offline_bundle_store.py` and `comfyui_unsigned_offline_bundle_candidate.py`. The store imports archives into private SHA-256-addressed storage, rejects unsafe source/store files, bounds capacity, and re-verifies stored archives. Candidate derivation re-verifies the archive and binds upstream version/commit, target, Python ABI, artifact inventory, bundle fingerprint and archive digest. Publisher identity and signed-candidate binding remain false; candidate installability remains false. This is not end-to-end ComfyUI installation: RuntimeConsentIdentity/provider/API, offline installer and Desktop integration remain outstanding. No local tests, Ruff, compileall or diff-check were run; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI unsigned verifier ZIP hardening (PENDING VALIDATION)

The dedicated unsigned ComfyUI verifier source was repaired and its regression suite expanded to nine cases, including ZIP symlink and encrypted-member rejection. A test-fixture ZIP signature literal was corrected. No local tests or static checks have been executed. This work does not implement the durable bundle store, Candidate/Consent integration, offline installer, API or Desktop flow. ComfyUI remains non-installable and CUI-104 remains BLOCKED.

---

## 2026-12-18 — ComfyUI unsigned bundle verifier increment (PENDING VALIDATION)

Added a dedicated `comfyui_unsigned_offline_bundle.py` verifier and seven regression tests for the ADR-148 unsigned portable-bundle model. It enforces an exact v1 manifest for macOS arm64/Metal + CPython 3.13, exact archive inventory, safe ZIP members, bounded expansion/compression ratio, archive/artifact SHA-256 and deterministic bundle fingerprint. Publisher identity and signed-candidate binding remain explicitly false. The old `comfyui_offline_bundle.py` is still the legacy signed-catalog implementation; the new verifier is not yet wired into candidate/consent, Registry, offline installer, API or Desktop. Tests and static checks have not been run locally; no PASS is claimed. CUI-104 remains BLOCKED and ComfyUI is not installable.

---

## 2026-12-18 — ComfyUI unsigned offline bundle trust decision and Registry increment (PENDING VALIDATION)

ADR-148 and contract section 29 now allow ComfyUI portable offline bundles without MYAGENT Ed25519 signing. The new `comfyui_offline_bundle` Registry source kind is isolated from Diffusers' existing `offline_bundle` mode and validates the approved macOS arm64/Metal target, CPython 3.13, bundle fingerprint/SHA/size and ComfyUI/Torch package inventory. Registry regression tests were added but have not been run locally. This is only the first provenance increment: no unsigned bundle verifier, candidate/consent, offline installer, API or Desktop integration is complete; ComfyUI remains non-installable and CUI-104 remains BLOCKED. See ADR-148, contract section 29, audit section 39 and Validation Log.

---

## 2026-12-18 — CUI-1 ComfyUI ABI/adapter mismatch (AUDIT BLOCKER)

The current provider rejects a signed Python Runtime candidate unless its minor matches the running Backend (locally CPython 3.14.6); ComfyUI's proposed target candidates are 3.13/3.12. The current managed ComfyUI adapter supports only Linux x86_64/CUDA safetensors text-to-image, not the approved macOS ARM64/Metal target or image/video scope. Earlier dual-ABI resolver results were metadata-only; no acquisition or runtime validation occurred. CUI-104 remains BLOCKED and CUI-1 PARTIAL. See contract section 26 and audit section 36.

---

## 2026-12-18 — ComfyUI Local AI Setup candidate-review wiring (FOCUSED WIDGET PASS)

The ComfyUI engine card now routes macOS arm64 review through the existing signed Manifest v2 candidate path and existing one-time consent/install operation. Backend reviews only signed catalog candidates and skips other engines' upstream resolvers. Desktop accepts only `runtime_id=comfyui`, `signed_manifest_v2`, `installable=true`, and `darwin/arm64/metal/macos-arm64`; no unsigned/PyPI path was added. Approval still refetches the manifest and downloads artifacts, so this is not a portable offline bundle/import flow. Focused widget tests: **25 passed**; isolated provider regression: **1 passed**. Targeted analyzer reports 9 style infos and 1 unused-local warning. Signed bundle, ABI/closure, license and trust gates remain open; CUI-104 BLOCKED/CUI-1 PARTIAL. See contract sections 25–27 and audit sections 35–37.

Packaged trust bootstrap is also blocked: `desktop/macos/Runner/runtime-acquisition-config.json` is intentionally `{}` and rejected by the Release launcher; candidate review requires this config plus a replay checkpoint opened with `open_existing()`. No packaged-app first-run replay provisioning path was found. See contract section 28 and audit section 38.

---

## 2026-12-18 — CUI-104 offline wheelhouse metadata/license SBOM audit (FOCUSED VALIDATION PASS)

Added `backend/scripts/audit_comfyui_wheelhouse.py` and regression tests in code commit `8623f221b84e2085f9101ae36db3e2b22baf2ddc`. The offline tool verifies lock/evidence/audit/manifest bindings, re-hashes exact wheel bytes, cross-checks wheel METADATA, inventories raw license metadata and license-file digests, and emits a package-level SPDX 2.3 SBOM. It does not extract, import, install or execute wheels. Focused CUI-104 validation: **44 passed, 5 subtests passed**; Ruff check/format, targeted compileall and diff-check passed. This is fixture/code evidence only: no actual wheelhouse was audited; `license_review_complete=false`, `sbom_complete=false`, `publisher_identity_verified=false`, and `runtime_installable=false`. CUI-104 remains BLOCKED and CUI-1 remains PARTIAL. See audit section 34 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-18 — CUI-104 canonical lock builder (FOCUSED LOCAL VALIDATION PASS)

An offline builder now binds resolver evidence, independently audited dependency closure and the acquired wheelhouse manifest, then re-hashes every wheel from disk before emitting deterministic canonical lock JSON. Regression tests cover tampered bytes, extra wheel inventory and audit/manifest substitution. Focused local validation at code SHA `92a3ac192b24dc8bb0a4d3fa8a241b8b8c6bc1f2` passed: **35 tests, 5 subtests**, Ruff check/format and targeted compileall. This is code/fixture validation only; it does not establish a real wheelhouse, artifact-derived lock, publisher identity, license/SBOM, offline installation or runtime installability. CUI-104 remains BLOCKED and CUI-1 remains PARTIAL. See the CUI-104 contract section 23, audit section 33 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-18 — CUI-104 resumable acquisition focused validation PASS

Developer-local focused validation is now recorded for exact HEAD `be10118b90a47bb416a6d8d5532fc96e6c8e51a4`: Ruff check/format, targeted compileall and repository diff-check passed; focused pytest reported 31 passed and 5 subtests passed with one existing AnyIO deprecation warning. This validates the resumable acquisition code/tests only. It does not establish a completed 80-wheel wheelhouse, offline install, runtime/MPS readiness or publisher trust. CUI-104 remains BLOCKED; CUI-1 remains PARTIAL. Detailed evidence: `docs/history/VALIDATION_LOG.md`; implementation and audit status: `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md`.

---

## 2026-12-18 — CUI-104 resumable wheel acquisition checkpoint (LOCAL VALIDATION PENDING)

ComfyUIWheelhouseAcquirer now retains a private, input-bound checkpoint across cancellation/network failure. A deterministic checkpoint identity binds resolver evidence SHA-256, closure-audit fingerprint, exact target and package inventory; an exclusive flock prevents concurrent acquisition for the same identity. Each wheel is written to a temporary file and promoted only after size/SHA-256 verification. On retry, release metadata is rechecked and existing wheel bytes are rehashed before reuse; partial files are discarded, and unsafe/extra files fail closed. A regression covers cancellation after the first wheel and resuming without downloading it again. The checkpoint is quarantine only—not a final wheelhouse or installable runtime.

Implementation commits: 5b030e9a30008caa471e3c2e5e0bc613b4159474, a50acf62fcabffd980f78ee96caee5848541243b, 38e85d9efe1ef0517309f840af5902563f57c2ca, 1efec2e3cc3691d6239b69b4e5e01dc06e086b3e, 5ad99e735e462489f6a9d73b9e3fe3c133378b53, 10fef33925bd039dd26bc3fef4bd17ce2d000415, 3d3c2aeb9b2802a61ae6bc4a73a536a79c73675a. Contract/audit updates: aebb5737b5059fd8442c9b527bd4d2da00e61ba3, 1a27d2c38ad5d4b6912bc83acd9aae5b6bdd516c, 56fcbfa4e5db4dcee575fc4d73c6864427f26c7e. New local validation is pending; the prior focused PASS at 094d09d42df12f28f0644dca954c2c78347930e8 applies only to the earlier acquisition implementation. CUI-104 remains BLOCKED; CUI-1 remains PARTIAL.

---

## 2026-12-18 — ComfyUI CUI-104 acquisition timeout diagnostic

ComfyUIWheelhouseAcquirer now defaults to a 300-second per-request timeout, accepts up to 600 seconds, and exposes `--timeout-seconds`; the overall acquisition deadline remains 3,600 seconds. The developer independently streamed `av==19.1.0` on macOS ARM64 / CPython 3.13.18: HTTP 200, 20,143,144 bytes, 55.7 seconds, and exact SHA-256 match `13cc54108dbbc010a15d94692319dd4184ec21cba46616f0517bf589dbdf8143`. This was a diagnostic stream, not a persisted wheelhouse artifact. Timeout regression tests are added but local validation at the new HEAD is pending. Full 80-package acquisition, canonical lock, SBOM/license, offline installation, startup/API, MPS and publisher trust remain open; CUI-104 is BLOCKED and CUI-1 PARTIAL.

---


## 2026-12-18 — ComfyUI CUI-104 dual-ABI metadata closure checkpoint

Developer validation on code SHA `115c2e291aa63d792201d139414d0a83c439608d`: Ruff check and format passed; 24 focused tests passed with one AnyIO deprecation warning. Fresh CPython 3.12.16 and 3.13.18 resolver runs each reported 80 packages. Independent metadata closure audits passed with 94 and 91 dependency edges respectively. The graphs share 91 edges; three edges occur only in 3.12 (`aiohttp`, `aiosignal`, `httpx2` -> `typing-extensions`). Exact marker expressions remain to be inspected. This is only a metadata-closure sub-gate; wheel-byte verification, canonical lock, wheelhouse, offline installation, startup/API, MPS, PyTorch source/provenance and publisher trust remain outstanding. CUI-104 remains BLOCKED.

---

## 2026-12-18 — ComfyUI CUI-104 core/non-essential requirement scope correction

Developer diagnostics showed that all 28 expected Core Runtime roots were present in `requested=true` for both ABIs, with six extra requested packages: kornia, spandrel, pydantic, pydantic-settings, PyOpenGL and comfy-angle. These six occur after the pinned upstream `#non essential dependencies:` boundary. Resolver had passed the entire requirements file to pip while its root extractor intentionally stopped at that boundary. Resolver now passes only the 28 extracted Core Runtime requirements as explicit pip arguments after validating the digest of the full pinned requirements file. Regression coverage explicitly excludes all six optional requirements. Ruff formatting was corrected. No local validation has been supplied; previous evidence must be regenerated for both ABIs. CUI-104 remains BLOCKED.

---

## 2026-12-18 — ComfyUI CUI-104 pip report root classification correction

The first metadata audit attempts against both prior CPython 3.12 and 3.13 resolver evidence exited 2 with `COMFYUI_DIRECT_ROOT_SET_MISMATCH`; no audit output files were produced. Root cause: the auditor incorrectly interpreted pip report `is_direct` as the direct-root indicator. Official pip semantics define `is_direct` as a Direct URL requirement flag and `requested` as explicitly requested from the requirements input. Resolver and auditor now preserve/validate both fields, use `requested` for exact root-set comparison, and reject Direct URL artifacts. Regression fixtures were updated. These code changes have not been locally validated. Prior evidence lacks the new `requested` field and must be regenerated into fresh output directories for both CPython ABIs before audit. CUI-104 remains BLOCKED; no dependency-closure PASS is claimed.

---
## 2026-12-18 — ComfyUI CUI-104 resolver input checkpoint

Pinned ComfyUI 0.46.4 `pyproject.toml` has no PEP 621 dependency declarations; `requirements.txt` is the operational direct-root source and its SHA-256 must bind resolver input identity. The broad `requires-python >=3.10` floor and Pylint's Python 3.12 setting are not ABI qualification. Resolver evidence must pin/record CPython, pip, packaging, target tags, root digest, sanitized PIP environment and explicit index policy; stable/nightly use independent profiles and no implicit extra-index fallback. No target-host resolver, lock, wheelhouse, SBOM, offline installation or MPS qualification has been run. CUI-104 remains BLOCKED; see audit section 16 and contract section 12.

---

## 2026-12-18 — ComfyUI CUI-104 resolver evidence checkpoint

The next CUI-104 gate now defines a target-host, binary-only resolver protocol. Pip dry-run installation reports are resolution evidence only, not lockfiles; a separate canonical lock and hash-verified acquisition stage are required. The pinned ComfyUI README recommends PyTorch nightly for Apple Silicon but does not give a macOS index URL. Current Apple stable guidance and PyTorch's Stable/Preview distinction do not qualify either build for this pinned ComfyUI release. CUDA/ROCm nightly indexes must not be used for macOS. CPython 3.13/3.12 and stable/nightly remain unresolved pending actual target-host resolution and physical MPS qualification. No resolver, wheelhouse, lock, SBOM or installation was executed. CUI-104 remains BLOCKED; see audit section 15 and contract section 11.

---

## 2026-12-18 — ComfyUI CUI-104 direct dependency scope checkpoint

The pinned ComfyUI 0.46.4 `requirements.txt` has 28 direct Core Runtime requirements before its explicit non-essential section; six requirements after that marker are excluded from the default Base Runtime pending capability-specific evidence. ComfyUI Manager, models, user workflows, Custom Nodes and their dependencies remain outside the Base Runtime. `torch` and `torchvision` are unpinned, and the pinned Apple Silicon README recommends PyTorch nightly, so stable/nightly selection remains open and must bind immutable artifact/build identity. This is a source-scope audit only: no resolver, wheel acquisition, lock, wheelhouse, SBOM, offline install or physical MPS qualification was run. CUI-104 remains BLOCKED; see audit section 14 and the ComfyUI installation contract.

---

## 2026-12-18 — ComfyUI Bundled Runtime CUI-1 audit (PARTIAL; CUI-104 BLOCKED)

The CUI-1 repository audit is recorded in [docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md](docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md). CUI-101/CUI-102/CUI-103/CUI-105 audit work is complete: the existing ComfyUI source inventory is not an offline Runtime bundle; the Custom Node installer is not a Core Runtime installer; the Runtime Registry/Consent/Installer/operation lifecycle can be reused but has no ComfyUI base-runtime strategy; the Desktop catalog lists ComfyUI with install_supported=false. The initial product target is macOS 15+ / Apple Silicon (ARM64); CPython 3.13 (GIL-enabled) is the first ABI candidate and CPython 3.12 is the comparison/fallback candidate (neither is locked). This is not a claim of upstream support. Upstream requirements.txt is not a pinned dependency closure, so CUI-104 remains BLOCKED pending a reproducible target-specific wheelhouse and on-target validation. Existing Runtime Manifest v2 / Ed25519 trust architecture is the intended reuse, but production signing material, artifact endpoint and trust configuration are absent; installability remains fail-closed. Follow-up source audit at `ee1fcf7c446be2b9c9af1878cde4f02fe242d694` also confirmed that the existing Diffusers wheelhouse builder/contract/audit tools are pinned to Diffusers roots and CPython 3.14.6+/cp314 and cannot be reused directly for ComfyUI CPython 3.13. Their engineering patterns may inform a separate ComfyUI target-host tool, but no shared implementation was approved. No ComfyUI resolver, wheelhouse, lockfile, SBOM, code/tests or local validation were performed. Audit report commit: 0dfcf7b946f9b155d51af37700ee042275f4a182; contract status commit: 60b8038c8925f06bf0013aa134a862a5501678b3.

---

## 2026-12-18 — ComfyUI Bundled Offline Runtime contract registered

Registered `docs/protocols/COMFYUI_BUNDLED_RUNTIME_INSTALLATION_CONTRACT.md` as the normative contract and task plan for ComfyUI installation in Local AI Setup → Bundled Inference Engines. The plan is split into CUI-1 through CUI-5: target/dependency audit, offline bundle, Backend install lifecycle, Desktop integration, and integration/security acceptance. Implementation has not started; no local validation is claimed. The agreed workflow is direct implementation and commits by the assistant on `main`, with all project tests/validation run locally by the developer, who returns evidence tied to the exact commit SHA. See the contract for scope, acceptance gates and task IDs.

---

## 2026-12-17 — Batch H Reliability: strict Driver progress telemetry schema validated

The bounded Video Runtime observability contract now enforces an exact `driver_progress` projection: Driver component and identity, progress outcome, no reason code or duration, and exactly `progress_percent` plus normalized `progress_stage`. Percentages must be exact integers in 0–100; stages must be allowlisted. The original Driver callback remains unchanged, and invalid percentages are omitted from telemetry only. Source commit: `134c17c0e5d363fa266b9dcdb5f62eede67d3bc6`; regression commit: `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`. Developer-local validation at exact HEAD `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`: 65 tests and 23 subtests passed; Ruff, targeted compileall and repository-root diff-check passed. One non-failing AnyIO `CallSpec2` deprecation warning remains. This is a focused schema-validation PASS; Batch H / ADR-144 remains PARTIAL.

---

### Batch H Reliability — readiness event contract alignment (2026-12-17)

The normative Video Runtime Observability Contract and ADR-144 now explicitly document the existing `driver_readiness_resolved` event and its strict ready/blocked projection, resolver outcome semantics, Driver/model/Runtime identity, synthetic model-scoped correlation, duration and privacy constraints. This is documentation reconciliation only; no production behavior changed. The underlying code/tests were validated at `de140cc4f13f634d80a4bc1e73b58e453e0facd1` (65 passed, 17 subtests, Ruff/format/compileall/diff-check passed); the later formatter-only commit was not fully rerun at its exact SHA. Batch H remains PARTIAL.

### Batch H Reliability — Driver readiness telemetry (2026-12-17)

The execution registry now emits strict `driver_readiness_resolved` events from registered Driver readiness resolution when a valid model binding exists. Events carry bounded ready/blocked status, measured duration and Driver/model/runtime correlation; the schema enforces outcome/reason consistency. Readiness inspection does not dispatch inference, and private exception details are not recorded.

Developer-local focused validation after formatting: **65 passed, 17 subtests passed**; Ruff format/lint, targeted compileall and repository-root `git diff --check HEAD~2..HEAD` passed at local HEAD `de140cc4f13f634d80a4bc1e73b58e453e0facd1`. Formatter-only commit `dd6d418370be25771295bab8ed0f6d6418259cd4` was subsequently pushed to `main`; the full suite was not rerun at that exact SHA. One non-failing AnyIO deprecation warning remains. Batch H / ADR-144 remains PARTIAL.

### Batch H Reliability — Observer exception isolation (2026-12-17)

The execution-registry test suite now covers telemetry Observer exceptions on both successful and failing Driver paths. Exact developer-local HEAD `3ec3fe4d54a19e69bdd026b6bee946ef8e983a5d`; focused validation: 62 passed, 17 subtests; Ruff, format, targeted compileall and repository-root diff-check passed. The Observer remains synchronous, so latency/blocking isolation is still open. Batch H remains PARTIAL.
## 2026-12-17 — Batch H Reliability checkpoint: cancellation/timeout telemetry regression

The latest execution-contract test increment is committed on `main` as `fa3fc7db0f6e7fabfd3e4c3fbaf8c7c8be1c504d`. Developer-reported local validation passed: 60 tests and 17 subtests; scoped Ruff lint passed; two files already formatted; targeted compileall completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. The terminal output did not include exact local HEAD or repository-root diff-check evidence, so neither is claimed. The regression proves terminal event ordering and no-retry behavior at the Python execution-registry boundary only. Batch H / ADR-144 remains PARTIAL.

## 2026-12-17 — Batch H Driver output-inspection identity propagation validation checkpoint

The registry now emits the strict driver_output_inspected event using the Driver ID already present in its request-correlated context; the redundant keyword that caused a duplicate-argument TypeError was removed. The Product-generation integration regression asserts the retained ID is engine-a-driver. Developer-local macOS validation after fast-forward to source commit 27f2a02cc1882602041da5be186e7404919537ee: 59 tests passed, 17 subtests passed; scoped Ruff passed; two files already formatted; targeted compileall and root diff-check completed without diagnostics. One non-failing AnyIO deprecation warning remains. Exact local checkout SHA was not printed. This is telemetry correlation validation only; Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Driver output-inspection identity propagation (LOCALLY VALIDATED PASS)

- [x] Pass the exact registered `descriptor.driver_id` into `driver_output_inspected` telemetry.
- [x] Add an integration assertion that the recorded inspection event preserves the registered Driver ID.
- [x] Developer-local focused pytest: 59 passed, 17 subtests passed; scoped Ruff and format checks passed; targeted compileall and repository-root `git diff --check` completed without diagnostics.

Source/test commit: `00afcd050107b0522fcd20d5e5ad61064f443093`; duplicate-keyword correction: `27f2a02cc1882602041da5be186e7404919537ee`. Developer-local validation passed with 59 tests and 17 subtests; one non-failing AnyIO deprecation warning remains. This repairs event identity propagation only; it does not prove perceptual quality, MP4 frame decoding, real model inference or universal family qualification. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H strict Driver model/Runtime resolution event schema (LOCALLY VALIDATED PASS)

- [x] Require the Driver identity field supplied by the exact registered Driver boundary and measured finite resolver duration.
- [x] Require exactly the bounded `resolution_status` attribute.
- [x] Enforce ready/no-reason and blocked/stable-reason consistency for both model and Runtime resolution events.
- [x] Add accepted and rejected regression cases for both resolution event types.
- [x] Developer-local focused pytest: **23 passed, 17 subtests passed**; one non-failing AnyIO `CallSpec2` deprecation warning.
- [x] Scoped Ruff check and two-file Ruff format check passed.
- [x] Targeted compileall and repository-root `git diff --check` completed without diagnostics.

The exact local checkout SHA was not included in the supplied terminal output and is therefore not asserted. Source/test commit: `1fdef0b8daa325d99b068b458a8a778b5f77ac0e`; formatter-only test commit: `4594c7a0fb4e93000844cfaf6aa9baa8756c8d84`. This validates only strict telemetry projection admission; it does not prove Runtime readiness, model inference, external process cancellation or universal family compatibility. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Driver output-inspection contract checkpoint

The observability schema now requires an exact, Driver-correlated inspection event projection. Decoded-frame events carry a positive exact-integer frame count; metadata-only events explicitly report decoder unavailability and cannot claim decoded frames. Local validation is pending. Source/test commits: 2efb12b9d3c68d53b0d74aa19b23d28578850fce, d5d78c50cc4611f0d03512b643f00b29e11eb321. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H ComfyUI process-host formatting checkpoint

The ComfyUI local process-host formatting correction is now present at `8c2fab762bee915285440b2d993acdfc709783eb`. Developer-local checks on the two process-host files passed: Ruff format (2 files already formatted), scoped Ruff (all checks passed) and `git diff --check` (no diagnostics). This checkpoint records static validation only; pytest and compileall were not rerun in this increment. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H execution lifecycle event-schema checkpoint

Strict event projections now cover `driver_dispatched`, `driver_completed`, `driver_failed` and `driver_cancelled`: component/outcome/reason rules, Driver identity requirements, exact attribute allowlists and bounded value validation. Exact-integer checks reject booleans; the common attribute validator rejects non-finite telemetry. Developer-local focused validation at `a76fb457b6cbd56be0b463468c7bd14c95a91363`: 105 passed, 19 subtests; one non-failing AnyIO deprecation warning; Ruff, two-file format check, compileall and diff-check passed. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H strict asset lifecycle schema checkpoint

All asset lifecycle events now require asset-manager classification, Driver identity and the exact bounded `output_bytes` attribute; published, rolled-back and failed publication events enforce distinct outcome/reason invariants. The publication-failure event retains its dedicated schema error. Developer-local focused validation at `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`: 101 passed, 19 subtests; Ruff, format check, compileall and diff-check passed, with one non-failing AnyIO deprecation warning. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H strict Runtime observability event-schema checkpoint

The bounded event contract now enforces complete success projections and stable failure-only payloads for Driver Product finalization, and stable failure classification plus output size for failed transient asset publication. Focused developer-local validation: 100 passed, 19 subtests; scoped Ruff, compileall and final format/diff checks passed. The test/static run preceded a formatting-only correction, whose final Ruff format check passed at `0c3fc97a696e9047b6f3fa97a787393b3cc36a3b`. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H output inspection and transient asset lifecycle observability checkpoint

The execution registry emits bounded `driver_output_inspected` events for accepted inspection profiles, distinguishing fully decoded AVI/MJPEG frames from MP4 metadata-only inspection. The application-scoped Product service records transient asset publication, rollback and failure with measured duration and exact Request/Runtime/model/Driver correlation. No asset ID, Conversation ID, path or media bytes are logged. Source and regression commits are on main; developer-local validation is pending. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Driver model and Runtime resolution observability checkpoint

The sole execution registry now records bounded, request-correlated model-package and Runtime resolution events from the exact registered Driver hooks. Events include measured resolver duration and explicit ready/blocked status. This does not claim output inspection or transient asset lifecycle. Source and regressions are committed; developer-local validation is pending. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Driver Product-finalization observability checkpoint

The sole execution registry now records bounded, request-correlated Driver Product-finalization success/failure events. Success events include measured finalization duration and allowlisted output metadata; failure events contain stable reason categories only. The event records Product projection, not decoded-frame quality inspection. Source and regressions are committed; developer-local validation is pending. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H measured progress observability checkpoint

The sole VideoGenerationExecutionRegistry now emits bounded `driver_progress` events from the existing Driver callback. The original callback remains unchanged; only Driver-supplied integer percentages in 0..100 are recorded, and stage labels are normalized through a fixed allowlist. Regression source is committed; developer-local validation is pending. This does not yet cover resolve/readiness, output inspection or transient asset lifecycle events. See ADR-144, UVG-01, the Video Runtime Observability Contract and Validation Log.

---

## 2026-12-17 — Batch H Reliability implementation checkpoint

One application-scoped BoundedVideoRuntimeEventRecorder is now composed in backend/main.py and injected into the existing sole Video Driver execution registry. The recorder is retained at app.state.video_runtime_event_recorder for trusted in-process diagnostics. The implementation is bounded, best-effort and non-persistent; no unauthenticated telemetry endpoint was added. Composition regressions and invalid-event-payload failure-isolation coverage are committed. Developer-local validation is pending; no PASS is claimed. See ADR-144, UVG-01 and docs/protocols/VIDEO_RUNTIME_OBSERVABILITY_CONTRACT.md.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair: macOS validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `b453740` (source repair `cbbacf7`): `flutter analyze` reported **no errors**, 179 issues in total including one `unused_local_variable` warning (`lib/screens/native_inference_screen.dart:5211`), so the analyzer is not clean. The Provider panel, Driver policy, native inference service, preflight dialog and Conversation Timeline test files passed (**211 tests, All tests passed**). This supersedes the earlier "local validation pending" status. It is not an end-to-end Chat generation run; Desktop Chat acceptance and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`desktop/lib/screens/provider_panel.dart` had not parsed since `a8271d0e0` (2026-12-13): a patch step expanded `$'` inside a regular expression and pasted a second copy of the file tail there. Developer-reported `flutter analyze` showed the resulting errors. Commit `cbbacf736783a620c6d22c79a37268afdfef129c` removes the duplicate and restores the two hunks (ComfyUI video Provider registration, Active Provider `driver_id`) that had landed only inside it. No Dart toolchain was available to Claude, so `flutter analyze` and `flutter test` are pending. Earlier Desktop PASS entries covered other files and did not show that the application compiled. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G process-group termination: macOS focused validation PASS

Developer-reported macOS validation (Python 3.14.6, pytest 9.2.0) after fast-forwarding `main` to `f17bd63`: the process-group, Diffusers adapter, stable-diffusion.cpp adapter and transcoder test modules passed **29/29**, with one non-failing AnyIO `CallSpec2` deprecation warning. Source commit `fb9dfb7`. This supersedes the earlier "macOS pending" status. Accelerator-kernel release, descendants that create their own session, Desktop Chat acceptance and real model-backed qualification remain unproven. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G managed Wan/CogVideoX process-group termination

Cancellation or timeout of Wan (stable-diffusion.cpp), CogVideoX (Diffusers) and output transcoding now terminates the whole request-owned POSIX process group through `agent/inference/video_process_group.py`: SIGTERM, a bounded wait for every member (not only the leader), SIGKILL escalation, and leader reaping that a repeated cancellation cannot interrupt. Source commit `fb9dfb7a0ccdfa3b8d8629857db9cc7772560932`; focused tests passed on Linux, macOS validation is pending (see `docs/history/VALIDATION_LOG.md`). A descendant that creates its own session escapes the group. Release of accelerator kernels, ComfyUI-side execution, Desktop Chat acceptance and real model-backed qualification are not established. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G ComfyUI request-scoped cancellation + quarantine (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported macOS validation at source HEAD `6855299c65b84750eea1266edfa14ef24df3ec56`: the six-module ComfyUI execution/API/Product regression slice passed **88 tests and 16 subtests**. Scoped Ruff reported **All checks passed!**; targeted compileall and repository-root `git diff --check HEAD~3..HEAD` completed without diagnostics; local HEAD matched the expected SHA. One non-failing AnyIO `PytestRemovedIn10Warning` remains for the deprecated `CallSpec2` alias. This validates request-scoped queue cancellation and process-local quarantine at the ComfyUI API boundary only. It does not prove OS child-process or accelerator-kernel termination, and does not close Desktop Chat, real model inference or production Runtime/hardware qualification. Batch G remains **PARTIAL**. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-16 — Batch G ComfyUI cancellation quarantine (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

If a submitted ComfyUI job's cancellation or failure cleanup cannot confirm queue removal, the application-composed execution client is quarantined and rejects future submissions. Explicit cancellation reports `COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED`. This is process-local and does not terminate the user-owned ComfyUI server or guarantee child-process/kernel termination. One focused regression was added; local validation is pending.

---

## 2026-12-16 — Batch G ComfyUI request-scoped cancellation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

ComfyUI execution cancellation is now scoped to the accepted prompt ID: pending queue deletion, targeted running-prompt interruption, and bounded verification that the exact ID is absent from both queue projections. Global interrupt is no longer used. Empty HTTP 200 command responses are supported. This does not claim child-process or GPU-kernel termination. Six focused cancellation and quarantine regressions are committed; developer-local validation is pending. Batch G remains PARTIAL.

---

## 2026-12-16 — Batch G Product lifecycle integration reconciliation (developer macOS validation PASS)

At source commit `d54110a`, managed Wan, CogVideoX and ComfyUI Product lifecycle bodies are separated into their Driver-family modules (`wan_video_product.py`, `cogvideox_video_product.py`, `comfyui_video_product.py`). The shared `video_generation_product_orchestration.py` now contains family-neutral request context, dependency contracts, domain errors and shared progress/publication helpers. Transient Chat video publication and rollback-on-undeliverable-response are owned by the application-scoped `VideoGenerationProductService`.

Developer-reported macOS validation for the video/ComfyUI Backend slice: **561 passed, 216 subtests passed**, with one non-failing AnyIO warning. This evidence is scoped to the reported test slice and source revision; it does not establish real model inference, production Runtime/hardware qualification, external inference-process termination, Desktop Chat acceptance or universal model-family compatibility. Batch G remains **PARTIAL**. See the latest entry in `docs/history/VALIDATION_LOG.md` and the UVG-01 roadmap.

---

## 2026-12-16 — Batch G ComfyUI Driver finalization focused validation PASS

The developer confirmed local validation on main HEAD 65c5e2954abeca03fbb524c81d884912b135bfdf. The focused seven-module pytest suite passed: 153 passed, 1 non-failing AnyIO/PytestRemovedIn10Warning, 51 subtests passed. Scoped Ruff reported “All checks passed!”. Targeted compileall completed without diagnostics. Repository-root git diff --check completed without diagnostics, and git rev-parse HEAD matched the expected commit. The warning concerns the deprecated pytest CallSpec2 alias in the installed AnyIO plugin and did not fail validation. This PASS applies only to the listed focused scope; Batch G remains PARTIAL. See docs/history/VALIDATION_LOG.md.

---


## 2026-12-16 — Batch G ComfyUI finalization assertion correction (LOCAL REVALIDATION PENDING)

The developer reran the focused seven-module suite at main HEAD 5ad2719a1d46fc8196e37e0bf59c5a792404e7f2: 151 passed, 2 failed and 51 subtests passed; scoped Ruff passed. Both failures were test assertions matching detailed reason codes against the RuntimeInferenceError string. The stable exception string intentionally remains RESPONSE_INVALID; detailed causes are exposed by the reason_code attribute. Updated both tests to capture RuntimeInferenceError and assert reason_code directly. No production code changed. Post-fix local pytest, Ruff, targeted compileall and repository-root diff-check are pending; no PASS is claimed. Batch G remains PARTIAL. See docs/history/VALIDATION_LOG.md.

---

## 2026-12-16 — Batch G ComfyUI Driver finalization test-import correction (LOCAL REVALIDATION PENDING)

The developer-reported finalization validation run at c881cb733f971bc59094922049da7c53d06bbf08 produced 151 passed, 2 failed and 51 subtests passed. Both pytest failures were NameError in the new ComfyUI Driver finalization tests; Ruff also identified the same missing imports. Added the existing VideoGenerationExecutionRegistry and VideoGenerationProductResult contract types to the test module imports. This is a test-only correction; production code is unchanged. The corrected checkout must rerun the focused pytest suite, scoped Ruff, targeted compileall and repository-root git diff --check. No post-fix PASS is claimed. Batch G remains PARTIAL. See docs/history/VALIDATION_LOG.md.

---

## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G bounded Product progress reservation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX now share a bounded progress-record reservation helper. Duplicate active request IDs are rejected before any eviction; expired terminal records are pruned; capacity pressure evicts only terminal records. If all 64 slots are occupied by active or non-terminal records, the request fails closed with HTTP-mappable 429 VIDEO_PROGRESS_CAPACITY_REACHED. Malformed status values are never treated as evictable terminal state. Added regressions for full-active capacity, terminal-only eviction and duplicate preservation.

Source commits: 11d26c802f64c9dffea2411c238cad1ad32e34fa, 11965961517e3c3a0fd5cb082e36b5d2b3a762c6, 0df018420192d6c92596d38c775d729deb732e32. Test commit: 5588a086ad026ba5aec61141b3f00ca4b865a8e8.

This is source/static-review evidence only. Local pytest, Ruff, compileall and git diff --check have not been run for these commits. No validation PASS or real inference/runtime qualification is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G explicit Product request capabilities (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Removed the managed Product orchestration escape hatch to FastAPI/application state. `VideoGenerationProductRequestContext` now carries the validated execution registry, the application-owned progress-record mapping and the disconnect capability explicitly; Wan/CogVideoX orchestration reads those capabilities directly and no longer accesses `request.app.state`. Module-global default Product dependencies were removed, and both family orchestration entrypoints require the explicitly composed dependency bundle. The API adapter now captures application-scoped Product service and transient-asset adapters in the dependency closures while constructing the transport-neutral context.

Added context regressions for explicit registry/progress capabilities, missing or untyped capabilities, absence of an `app_state` escape hatch, and explicit dependency injection. Existing cancellation, progress, model/Runtime resolution, Wan transcoding, transient asset registration and Native ComfyUI paths were intentionally left behaviorally unchanged. Static source review confirms no `request.app_state`/`context.app_state` access or module-global default dependency remains in the managed orchestration module. This is not local test evidence: pytest, Ruff, compileall and `git diff --check` have not been run here. Developer-local validation is required; Batch G remains PARTIAL.

## 2026-12-16 — Batch G Product parameter-boundary correction (SOURCE + REGRESSION COMMITTED; LOCAL RE-RUN REQUIRED)

The developer-reported focused local validation at HEAD b71bf8bc1675f438e3bd0d46eab73fed85bd1cfa found 9 failures (84 passed, 34 subtests passed). The primary defects were the use of low-level execution parameter names to split Wan's distinct public Product payload schema, CogVideoX cross-field validation being collapsed into a generic normalization error, and manually composed Wan/CogVideoX API test registries lacking the Product executor binding. Corrected on main: added a validated registry-level product_parameter_names projection with descriptor fallback, declared Wan Product parameter names, restored typed CogVideoX frame-sequence validation in orchestration, and registered the exact Product executor in manually composed Wan/CogVideoX test fixtures. Added regression coverage. Ruff/compileall/diff-check from the previous HEAD were clean, but pytest was FAIL. All corrective changes are committed; developer-local rerun is required. Batch G remains PARTIAL.

## 2026-12-16 — Batch G fail-closed Product dependency binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX Driver Product entrypoints now require a typed `VideoGenerationProductRequestContext` carrying non-null application-composed `VideoGenerationProductDependencies`. The implicit fallback to module-global default dependencies has been removed from both registered Driver entrypoints. Missing or untyped request capabilities fail closed with `VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE` before Product orchestration starts. Added one regression to each Driver suite. This closes an implicit dependency-injection bypass only; it does not relocate preflight/progress/transcoding/asset lifecycle ownership or qualify inference. Local pytest, Ruff, compileall and diff-check remain pending; Batch G remains PARTIAL.

## 2026-12-16 — Batch G Product transport-neutral request boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed Wan/CogVideoX Product orchestration now consumes `VideoGenerationProductRequestContext` rather than FastAPI `Request`, and reports failures through `VideoGenerationProductError` rather than raising FastAPI `HTTPException`. The API adapter constructs the context, owns HTTP error translation, and binds application-scoped Product service, transient asset manager and disconnect-aware task waiting. Generic registered-Driver dispatch passes the same context through the Driver-owned Product executor. Native ComfyUI remains independent.

No local pytest, Ruff, compileall or diff-check was run for this increment. No PASS is claimed. Batch G remains PARTIAL.

## 2026-12-16 — Batch G Product Driver-owned executor binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced free-standing Wan/CogVideoX orchestration callbacks in `main.py` with each exact registered Driver instance's bound `execute_product` method.
- `VideoGenerationProductService.register_product_driver` now requires both the strict payload builder and async Product executor to be methods bound to the same registered Driver instance; foreign-instance and free-standing executor injection fail closed.
- Extended the optional Product Driver protocol and added regressions for successful Driver-bound dispatch, unbound payload builders, cross-instance executor injection, and post-startup registration sealing. API composition tests now exercise the Driver-owned entrypoints.
- The family orchestration module, HTTP preflight/progress/cancellation adapters, Wan transcoding, transient Chat asset registration, and Native ComfyUI path remain behaviorally unchanged. The family methods delegate to the existing orchestration implementation; this increment removes composition callback inversion but does not yet remove FastAPI types from the orchestration module.
- Local pytest/Ruff/compileall/diff-check could not be run from this GitHub-connected environment; a local clone attempt was blocked by unavailable DNS. No validation PASS is claimed. Batch G remains PARTIAL.

## 2026-12-16 — Batch G Product executor registration boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX Product executor bindings are now registered through the application-scoped `VideoGenerationProductService` against the shared `VideoGenerationExecutionRegistry`. The service validates exact registered-Driver payload-builder identity, serializes registration, and seals Product registration during application startup. `VideoGenerationExecutionComposition` remains responsible for Driver registration and its own lifecycle seal; Product executor registration no longer depends on that wrapper.

This is a bounded ownership correction, not Batch G completion: the family orchestration callables are still imported from the API module into trusted composition, and dedicated API routes still own preflight/progress/finalization. Existing preflight, progress/disconnect handling, request cancellation, Wan transcoding and transient Chat asset registration are unchanged. Native ComfyUI remains on its independent Product lifecycle.

Developer-local pytest/Ruff/compileall/diff-check have not been run for this increment. No PASS is claimed; Batch G remains PARTIAL pending local validation and the remaining orchestration relocation.

## 2026-12-16 — CU-J.4 operation target-binding reference hardening

The `operation_binding_v1` target validator now requires a canonical semantic/visual target reference with exactly 64 lowercase hexadecimal digest characters, enforces semantic-reference ↔ `semantic_element` and visual-reference ↔ `visual_point` pairing, and validates the application identifier as a bounded bundle-style identifier. Added negative regressions for short/uppercase digests, mismatched target kinds and invalid application IDs. Source commit: `ae5123b01cf1f154d7e63149c696af29cce4a47c`; test commit: `d2abee5ab4f398783d46014fa8777d82813e75b0`. Local validation is pending. Production remains Launch/Focus only; CU-J.4 remains PARTIAL.

## 2026-12-16 — CU-J.4 developer-local validation at `e4a60a49424d045471b4b4db97497b7140b2b447`

Developer-reported after fast-forward pull to this revision: scoped Ruff passed; six focused catalogue/builder/admission/runtime/execution/native-input pytest modules passed **128 tests, 49 subtests**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted compileall completed without diagnostics. `git diff --check` and explicit `git rev-parse HEAD` were not included in the supplied command output. This validates the preceding descriptor-registration hardening, not the later operation-binding-reference change. CU-J.4 remains PARTIAL pending revalidation of the latest commits and live macOS/TCC plus Desktop↔Backend E2E.

---
## 2026-12-16 — CU-J.4 latest implementation checkpoint

A bounded ActionDescriptorSpec registration hardening is now on `main`: known risk-class enforcement, non-empty parameter schemas, declared target-parameter enforcement (except `$self`), and safe validation of tuple members before uniqueness checks. Added regression tests for invalid risk values/types, missing target parameter, and malformed tuple contents. Production Action authorization remains Launch/Focus only; candidate semantic actions remain disabled for production. Source/test commits: `c315133b3c9dbf771cf61ef61e5e58a41d432914`, `a08e760bde8255494109911d03f883938400b221`, `95dceab7f5d14dd838d9964fb67f64250eef08b4`, `1990f7c85c15ea1fcff2972cf6f1db3181e7793a`. Local validation is pending; no pass is claimed. CU-J.4 remains PARTIAL.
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

## 2026-12-16 — CU-J.4 lint remediation status

The developer's broader Ruff run on local HEAD `70a376841621e690ddf64c819a1208c8ee182f32` reported 41 findings across the descriptor builder, admission, execution and execution-test files. Focused source/test cleanup is now on `main` (latest source commit `e93c5b2636e0088b5c7e6516df13f956a558d29f`): import and typing modernization, `datetime.UTC`, exception-type corrections, unused test-code removal and explicit rationale for fail-closed broad catches. Corrected-checkout local validation is pending. The 99-test integration result predates these edits. CU-J.4 remains PARTIAL; live macOS/TCC and full Desktop↔Backend acceptance are still open.

---

## 2026-12-16 — CU-J.4 broader integration test update

Developer-reported Backend pytest for the four CU-J.4 integration suites (descriptor builder, action admission, action execution, macOS native input): **99 passed, 1 AnyIO deprecation warning, 7 subtests passed** in 0.31s. Local checkout SHA was not provided. This adds local regression evidence beyond the previously recorded 28-test catalogue slice. Ruff, compileall, diff-check, live macOS/TCC and full Desktop↔Backend acceptance are not established by this run; CU-J.4 remains PARTIAL.

---

## 2026-12-16 — CU-J.4 focused validation PASS (scope-limited)

Developer-reported local checkout at `508bdd04bfdb4ee14bbc23e0dfcb4af7055cc444`: Ruff passed all four targeted files; focused pytest **28 passed, 1 warning, 36 subtests passed**; targeted compileall and `git diff --check` were clean. The warning is an AnyIO pytest-plugin deprecation notice for `CallSpec2`, not a failure. The immediate catalogue/style correction is validated. CU-J.4 overall remains PARTIAL pending broader integration and live macOS/TCC plus full Desktop↔Backend acceptance.

---

## 2026-12-16 — CU-J.4 exact Ruff whitespace correction (LOCAL RE-RUN REQUIRED)

The developer supplied `ruff check --diff` output proving the remaining I001 was caused solely by one excess blank line between the final stdlib import and `ACTION_DESCRIPTOR_CATALOGUE_VERSION`. Removed exactly that blank line in `backend/agent/computer_use/action_descriptor_catalogue.py`; source commit: `02259ab9a8b8f43f32a5ecf9c3928c72d3166398`. This is a source-only lint correction; local Ruff, focused pytest, compileall and diff-check remain pending. CU-J.4 remains PARTIAL.

---

## 2026-12-16 — CU-J.4 Ruff import-order correction (LOCAL RE-RUN REQUIRED)

The developer rerun at local HEAD `f1b7f8b66e7a1d737cb8f7f15e7faa3a52859c4c` reported 78 focused tests passed (1 warning, 42 subtests), clean targeted `compileall` and `git diff --check`, but two Ruff I001 import-order findings. Corrected the stdlib import grouping and test import order on `main`: `8edb4d35f56f6dad3f4798d2e5e1fb1a2d432f05` and `a2b8c3d03312e00f804b86dfededa84e8e464c12`. The corrected checkout still requires a local Ruff rerun; focused pytest/compileall should also be rerun on the final checkout. CU-J.4 remains PARTIAL and production interactive actions remain gated.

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

`OperationTargetResolver.revalidate_visual_target` now validates the nested capture frame, finite/bounded origin and dimensions, image dimensions and pixel bounds before scale arithmetic. It uses a normalized local frame for subsequent transform verification and digest reconstruction. Added regression cases for zero width, missing frame member, NaN origin and non-numeric width; each must fail closed before the live-window callback. Source commit: `22c30438daae9621179b322f276afc5e7f517aeb`; regression commit: `4d4d50801d2b6bfa3fded2a8398202ac1ff879eb`. Local validation is pending. Live Retina/multi-display acceptance remains open; CU-J.3 remains PARTIAL.

---

## 2026-12-16 — CU-J.3 focused local validation PASS (HOST ACCEPTANCE OPEN)

Developer-reported local validation at source HEAD `1bcd74e9ec1804b1eca3a5e160ad7b332cc5d59e`: focused pytest passed **47 tests / 7 subtests** (one non-failing AnyIO deprecation warning); scoped Ruff reported **All checks passed**; targeted Python compileall, Swift type-check and repository-root `git diff --check` completed without diagnostics. The earlier UP017 finding was fixed in the pulled test fixture and the complete focused validation rerun is clean. This accepts the source/regression slice only. Live macOS Retina and multi-display coordinate acceptance remains open; CU-J.3 remains **PARTIAL**.

---

## 2026-12-16 — CU-J.3 local validation status

Focused local pytest passed **47 tests / 7 subtests** on source HEAD `b68b8c0...`; targeted compileall and `git diff --check` completed without diagnostics. Scoped Ruff failed with 45 findings on that same HEAD. Follow-up lint cleanup is committed on `main` through `b60caef56a3d2a505bc6d9b4c78a886e777a181a`, preserving Python 3.10 compatibility; post-cleanup Ruff/pytest rerun is pending. CU-J.3 remains partial pending rerun, Swift type-check and live Retina/multi-display acceptance. See the CU-J roadmap and Validation Log.

---

## 2026-12-16 — Batch G exact Product builder ownership validation PASS

At source HEAD `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`, developer-reported focused Video Backend validation passed **131 tests**, scoped Ruff, targeted compileall and repository-root `git diff --check`. Product composition now rejects payload builders that are not bound to the exact registered Driver instance; regression tests cover foreign-instance and free-standing callables. The pulled HEAD also contains CU-J changes that were not covered by this focused Video validation. This tightens the composition identity boundary but does not complete Driver-owned lifecycle orchestration or qualify real model-backed inference, production Runtime/model/accelerator combinations, actual inference cancellation or universal compatibility. Batch G remains open.

---

## 2026-12-16 — CU-J.3 local test feedback correction (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

Developer-local focused pytest on the previous CU-J.3 commit reported 7 failures and 40 passes. Six failures were test-fixture contract drift: the tests uploaded visual evidence without first claiming the required one-shot capture attempt, despite the production VisualEvidenceStore correctly rejecting uploads without that owner-bound claim. The resolver test fixture now performs the exact claim before each intended successful upload. The remaining failure was a stale native-helper payload assertion; it now expects the coordinate-space version, display origin, per-axis backing scales and normalized pixel-center coordinates emitted by the adapter. No production authorization or evidence-store guard was weakened.

The failed run is recorded as **FAIL (developer-local)**. The corrected focused tests have not yet been rerun. Ruff, compileall, Swift type-check and live Retina/multi-display acceptance remain pending; no PASS is claimed.

---

## 2026-12-16 — Batch G managed Product composition validation PASS

At source HEAD `eadddd63d6976cd1ce42c8cafc4d7441fb641afa`, developer-reported local Backend validation passed **137 tests**, scoped Ruff, targeted compileall and repository-root `git diff --check`. The composition test module was run twice because it appeared twice in the command. Wan/CogVideoX strict Product payload builders are bound to trusted API lifecycle callbacks through the application composition; the common managed route remains registry-dispatched and Native ComfyUI remains separate. This does not complete Driver-owned lifecycle orchestration or qualify real model-backed inference, production Runtime/model/accelerator combinations, actual inference cancellation or universal compatibility. CU-J files in the same pulled HEAD were not covered by this validation. Batch G remains open.

---

## 2026-12-16 — CU-J.3 explicit coordinate-space binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The existing OperationTargetResolver now derives a versioned macOS Quartz global top-left coordinate transform from the exact capture evidence: display origin, independent per-axis backing scale, and pixel-center normalized coordinates. These fields are included in the visual target digest and revalidated before native dispatch. The existing Swift helper requires the complete transform, checks it against the captured frame/image dimensions, projects the normalized point into global display points, then retains its live window identity/topmost-window and unique AX checkbox checks. Negative display origins and independent X/Y scale are covered by a resolver regression. This does not promote arbitrary coordinate-only clicks or change the production Action catalogue.

Local pytest/Ruff/compile validation and live macOS Retina/multi-display acceptance are pending. No PASS is claimed. CU-J.3 remains partial until developer-local tests and host evidence are supplied.

---

## 2026-12-16 — Batch G registry-owned Product response identity validation PASS

The Product execution registry now owns response identity binding. It validates any executor-provided `driver_id` and attaches the exact registered Driver ID when omitted; the API no longer mutates the response. A regression covers the omitted-identity case. Native ComfyUI remains separate.

Developer-reported local validation at source HEAD `ee29001dd7f9427c0596f450f0a90e678299dd0c`: **125/125** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. Wan/CogVideoX orchestration remains injected API-level callbacks. Real model-backed inference, production Runtime/model/accelerator qualification and universal compatibility remain unproven. Batch G / ADR-144 remains open. See Validation Log, ADR-144 and UVG-01.

## 2026-12-16 — Batch G Driver-owned Product request adapters validation PASS

Wan and CogVideoX strict Product request payload schemas and async Product adapter entrypoints now reside in their Driver modules. Backend composition injects the existing family orchestration functions into the Drivers; the API no longer owns the family payload schemas or separate executor wrappers. The generic registry-based Product route remains in place and Native ComfyUI remains separate.

Developer-reported local validation at source HEAD `0201172a4c8233c4f33d63d77ad360d6064dcc36`: **124/124** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. The existing family orchestration functions are still API-level callbacks, so this is not complete Driver-owned orchestration. Real model-backed inference, production Runtime/model/accelerator qualification and universal compatibility remain unproven. Batch G / ADR-144 remains open. See `docs/history/VALIDATION_LOG.md`, ADR-144 and UVG-01.

## 2026-12-16 — Batch G generic Driver Product dispatch validation PASS

The common managed `POST /generate/driver` route now dispatches through Product executors registered against exact Driver IDs in `VideoGenerationExecutionRegistry`; the route no longer has hard-coded Wan/CogVideoX family branches. The registry revalidates Driver registration, rejects common-context/parameter key shadowing, supplies immutable inputs to async executors, and validates Product response binding. Composition rejects executor registration after sealing. Wan and CogVideoX remain strict family payload adapters over existing orchestration; Native ComfyUI remains separate.

Developer-reported local validation at source HEAD `f4423ed4c7ae12d529b5b8444914e94360f904b1`: focused Backend suites **124/124 passed**, scoped Ruff passed, targeted compileall completed without diagnostics, and repository-root `git diff --check` completed without diagnostics. A future-Driver regression proves generic route dispatch without a new API family branch. This does not qualify real model-backed inference, production Runtime/model/accelerator combinations, actual inference cancellation or universal compatibility. Batch G remains open.

## 2026-12-16 — Batch G Driver-owned Product parameter normalization validation PASS

The Product execution registry now delegates managed Driver parameter normalization through an optional Driver-owned hook and validates the returned mapping. Wan and CogVideoX implement strict family schemas; CogVideoX additionally enforces its frame-count constraint. The common `POST /generate/driver` facade consumes the normalized parameters before constructing the strict family adapter payload. Missing hooks and malformed/non-mapping normalization results fail closed. Native ComfyUI remains outside this managed Driver path.

Implementation/fix commits: CogVideoX input-type correction `f821d533a28aa8adc7ae1a7fc474748ff1d54791`; registry missing-hook contract correction `e5631babe46c5679842639a0e63eb2a6945485cd`; Wan input-type correction `f0eb2659e46efa83a88688373def877d7f076a53`; API import cleanup `957ad3df35bc4526378c9088371b327ccfdeaebc`; regression expectation aligned with fail-closed TypeError contract `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`.

Developer-reported local validation at source HEAD `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`: focused Backend suite **113/113 tests passed** across execution contract, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff reported **All checks passed**; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. Negative-path tests intentionally emitted logged ValueError/ValidationError traces and the suite completed with `OK`.

This validates Driver-owned parameter normalization and its current Wan/CogVideoX integrations only. The common facade still performs family-specific payload model construction and dispatches to legacy family orchestration; generic Driver-owned adapter dispatch remains the next Batch G gap. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G Driver-owned Product request/result contract validation PASS

The managed Wan and CogVideoX Drivers now construct their engine-neutral execution requests from the trusted Product build context and finalize execution output into the common Product result projection. The API consumes the finalized result while retaining API-owned Chat asset registration and Wan output transcoding. The execution registry validates Driver/request/result binding and provenance. Source commits: contract `d0c9bae5dbe554dd6ca81d5ef1870928c0fb294f`, Wan `64776026426d6131cff2ff450fc8ac32161009e5`, CogVideoX `b05db0028596670a3b1b85ae9da29822dadb6ad9`, API `8d04ebae`, contract regression `5fbf2c15`; lint/import corrections `5b1b09e79fac88c79fc5b6e9643d1e8977f6e072` and `13295650224a25e394c1f906c9aa658b393d1214`.

Developer-reported local validation at `13295650224a25e394c1f906c9aa658b393d1214`: focused Backend suite **109/109 passed**; scoped Ruff reported `All checks passed!`; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. This validates the request-build/finalization contract and its current Wan/CogVideoX integrations only. The common `/generate/driver` facade still contains family-specific payload validation and dispatch to legacy family orchestration; this is the next bounded Batch G integration gap. Native ComfyUI remains outside this managed Driver path. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G managed video Product integration focused validation

The common managed-video Chat path dispatches Wan and CogVideoX through the Driver-aware Product API facade, preserving strict family adapters and the separate Native ComfyUI boundary. Developer-reported local validation passed **108/108 Backend tests**, scoped Ruff, targeted compileall, **152/152 Desktop service tests**, and repository-root `git diff --check`. Dart formatting was applied to three Desktop targets. Flutter analysis reported **102 info-level lints** and no warning/error diagnostics; do not describe it as clean. The local formatter deltas remain uncommitted; untracked runtime/model/test artifacts were preserved.

This accepts the focused Product integration slice only. The Driver-owned request-construction/finalization contract and Batch G closure criteria remain open. Real model-backed inference, production Runtime qualification and universal model-family compatibility are not established. Details: `docs/history/VALIDATION_LOG.md`, `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`, `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`.

## 2026-12-15 — Batch G Driver-owned Wan/CogVideoX readiness validated

Wan and CogVideoX Provider readiness now resolves through their registered Drivers using the shared fail-closed readiness helper and trusted Backend-injected package/Runtime authorities. The API delegates managed Driver readiness to the execution registry; managed ComfyUI and user-owned Native ComfyUI retain their separate integration boundaries. Developer-reported local Backend validation passed **105/105** focused tests, scoped Ruff, targeted compileall and repository-root `git diff --check` at `5b36909c93d72589ae799344b7e0f25eae1fcfdc`. See ADR-144, UVG-01, Backend execution contract and Validation Log. Batch G remains open: family-neutral generation request construction/API dispatch and Chat integration remain the next UVG-10 work; real model-backed inference qualification remains open.

---

## 2026-12-15 — Batch G Desktop Driver admission guard validated

Chat Desktop now blocks missing/unknown Provider Driver IDs rather than falling back to Wan. The policy admits only Wan, CogVideoX and managed ComfyUI for the current Chat execution path; native user-owned ComfyUI remains separate. Developer-local validation at `a75440e13216c650e1297272afc5bc9f5280e693`: **3/3** focused Flutter tests passed, targeted Flutter analysis reported **No issues found**, and repository-root `git diff --check` completed without diagnostics. See Desktop Testing, ADR-144, UVG-01 and Validation Log. Batch G remains open; production Driver-owned readiness integration and unified generation dispatch are still outstanding.

---

## 2026-12-15 — Generic Driver-owned Provider readiness dispatch validated

Provider readiness now routes registered non-CogVideoX Driver IDs through the execution registry's generic sync/async Driver-owned readiness contract; dedicated Wan/ComfyUI paths and CogVideoX package/runtime resolution remain separate. The registry validates the response against the registered descriptor. API dispatch fix: `3376bad32437609ae6315f50b3e34d8e085c7220`. Developer-reported local Backend validation passed **85/85** focused tests, scoped Ruff, targeted compileall and repository-root `git diff --check`. This remains a focused UVG-09 increment; UVG-09/10 completion, production Runtime qualification and real model-backed inference remain open. See the Video Generation Execution Contract, ADR-144, UVG-01 roadmap and Validation Log.

---

## 2026-12-15 — UVG-09 Provider candidate projection and unknown-model readiness fallback (DEVELOPER LOCAL VALIDATION PASS)

The sole video execution registry projects inventory candidates through optional trusted Driver-owned matchers for CogVideoX and Wan. Provider registration and legacy listing/readiness use this projection; unknown video-capable models remain persisted with a null Driver, ambiguous candidates fail closed, and missing inventory does not cause a CogVideoX fallback. The focused Wan/CogVideoX/registry/Provider suite passed **78/78** tests with scoped Ruff, compileall and root diff-check. The subsequent missing-inventory fallback correction passed **50/50** Provider API tests, scoped Ruff, compileall and root diff-check. Source correction/test commits: `7a7006643f80e924a3a836a52447357d48883ace`, `f6a3174cdbfdffacc9a46727b0ecab7290b0bd66`. This remains a narrow UVG-09 increment; generic Driver-owned package/Runtime readiness, UVG-10 unified API/Chat integration, production Runtime qualification and real model-backed inference remain open. See UVG-01 roadmap, Video Generation Execution Contract and Validation Log.

---

## 2026-12-15 — Batch G Desktop native ComfyUI ambiguous-response recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop preserves the exact native workflow request envelope after ambiguous transport failures and retries with the same Request ID/conversation, allowing Backend's existing idempotency ledger to replay a completed result instead of running the graph twice. Service and screen regressions cover duplicate-in-flight classification, transport failure classification, and same-identity retry. Commits: service `4e11812ea49a580c04846bfc6cf0534813777281`, screen `dcb58abbfede3ccb4cbed9937bcf112fc296e651`, service test `b99e3cdce902d380199e1f77203aeb4069941696`, screen test `09101ebd3b1eca85a11384cb221f991d8a36b1ef`, fixture `251e83345b040e24d0d9a3422a5781b9cabcc92d`, test cleanup `532c4a96f8208953ba2fcecff26f7e01c8afad73`. Developer-local validation: 43/43 focused Flutter tests passed, targeted analyzer reported No issues found, and git diff --check emitted no diagnostics. Formatter not run. This does not establish durable idempotency across Backend restart, real inference cancellation or universal model-family compatibility. See ADR-144 Product protocol, UVG-01 roadmap, Desktop Testing and Validation Log.

---

## 2026-12-15 — Batch G Desktop native ComfyUI ambiguous-response recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop now preserves the exact native workflow request envelope after ambiguous transport failures and retries with the same Request ID/conversation, allowing Backend's existing idempotency ledger to replay a completed result instead of running the graph twice. Added service and screen regression coverage. Commits: service `4e11812ea49a580c04846bfc6cf0534813777281`, screen `dcb58abbfede3ccb4cbed9937bcf112fc296e651`, service test `b99e3cdce902d380199e1f77203aeb4069941696`, screen test `09101ebd3b1eca85a11384cb221f991d8a36b1ef`. Developer-local validation: 43/43 focused Flutter tests passed, targeted analyzer reported No issues found, and git diff --check emitted no diagnostics. Formatter not run. This does not establish durable idempotency across Backend restart, real inference cancellation or universal model-family compatibility. See ADR-144 Product protocol, UVG-01 roadmap and Desktop Testing.

---

## 2026-12-15 — Batch G Desktop inline-video initialization-error fallback (DEVELOPER LOCAL VALIDATION PASS)

Conversation Timeline now routes `VideoPlayerValue.hasError` after controller initialization into the existing unavailable-preview fallback, while preserving Save / Open and cleaning controller/temp resources. Developer-local validation passed **36/36** focused widget tests; targeted Flutter analysis reported **No issues found**; Desktop `git diff --check` emitted no diagnostics. No formatter run is claimed. Commits: source `13ebdde9ce87a4298470ba152c5ba14261fda7ed`, test `eb009a10a6a213a4e4fc7df17f78d0ca4dce455a`. This does not establish native codec playback, live ComfyUI inference or universal model-family compatibility. Details: ADR-144 Product protocol, Desktop Testing and Validation Log.

---

## 2026-12-15 — Native ComfyUI phase visibility and polling lifecycle (DEVELOPER LOCAL VALIDATION PASS)

The native conversation-bound progress projection and Desktop phase observer are locally validated: Backend focused API tests **33/33**, targeted Ruff lint passed, Ruff format check reported **2 files already formatted**, Desktop focused service/screen tests **40/40**, targeted Flutter analysis **No issues found**, and `git diff --check` emitted no diagnostics. Dart formatter ran on the four Desktop targets and changed three files; no subsequent formatter-stability check is claimed. Timer lifecycle correction commit: `321d3ef857b7c1a50a4400f1b24e87564f68e3cf`. Initial failure and detailed commands are retained in `docs/history/VALIDATION_LOG.md`. This does not establish live ComfyUI inference or percentage/node-level progress.

---

## 2026-12-15 — Native ComfyUI execution phase visibility (DEVELOPER LOCAL VALIDATION PASS)

The authenticated, conversation-bound native workflow progress projection and Desktop phase display passed developer-local validation: Backend focused API tests **33/33**, targeted Ruff lint passed, Ruff format check reported **2 files already formatted**, Desktop focused service/screen tests **40/40**, targeted Flutter analysis reported no issues, and `git diff --check` emitted no diagnostics. The polling Timer lifecycle correction is commit `321d3ef857b7c1a50a4400f1b24e87564f68e3cf`. Formatter ran and changed three of the four Desktop target files; no formatter-stability rerun is claimed. Detailed evidence and the initial Timer failure are recorded in Validation Log. This does not establish percentage/node-level progress or live ComfyUI inference.

---

## 2026-12-15 — Native ComfyUI workflow API exception and formatting validation PASS

Developer-local validation passed the focused native Product API suite (**31/31**), targeted Ruff lint, and Ruff format check across six manager/API implementation and test files (**6 files already formatted**). Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` about the deprecated `CallSpec2` alias. The API exception handler now catches the expected `ComfyUIUserProcessBindingError` rather than broadly swallowing unexpected exceptions; known operational binding failures remain handled by the binding abstraction. Commits: exception handling `4d31775ce42d2505b8119c51b81691354eaeb4a6`; API format `e6c7234ade5f39be2f294bb39af0d1c47789899a`; test format `1c6c2e81eaba5852ec064d041c91ed0c0dbc21f9`; final API format correction `235a7c534a0d5935c018a234abee92884a3be12d`. Detailed commands and limitations are recorded in Backend Testing and Validation Log. This does not establish live ComfyUI inference or universal model-family compatibility.

---

## 2026-12-15 — Batch G Desktop stale ComfyUI binding recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop now consumes the Native Product binding_state enum, distinguishes a lost Trusted Local process from an unconfigured Product, and clears the previous acknowledgement after a verified-to-lost transition. Reattachment requires a fresh explicit Trusted Local acknowledgement. Service and screen regressions cover lost/unknown status and the explicit reattach consent cycle. Commits: `5c6e7b04c835f40a7ca5dd7ce70fb0cbad54a265`, `f1a9bbe113d6306b30b7ac3514c0bdc8e178b9d2`, `d5ddc52764e7dda7b578ecbf1d05cdb0a6b5ff3b`, `8165e8782f2480e351165696774170cc12916e39`. Developer-reported validation passed 37/37 focused service/screen tests, targeted Flutter analysis, a four-file formatter stability check (0 changed) and repository-root diff-check. The first screen-test attempt failed; after restoring the affected test from origin/main, the rerun passed. See ADR-144 Product protocol, Desktop Testing and Validation Log.

---

## 2026-12-15 — Batch G Trusted Local ComfyUI stale-binding recovery (DEVELOPER LOCAL VALIDATION PASS)

The native ComfyUI Product status route revalidates the attached user-owned PID incarnation and exact loopback listener; stale bindings report unavailable. Explicit reattachment may replace a stale binding only after confirming no workflow is running and closes only MYAGENT's previous HTTP execution client. The selected ComfyUI process remains user-owned and is never terminated. Backend regressions cover verified/lost status, stale reattachment and active-execution rejection. Developer-reported Backend validation passed **33/33** focused Product API tests, including detach and stale-binding cases; Ruff, compileall, format check and repository diff-check passed. Desktop service/screen validation passed **37/37** tests with clean targeted analysis, formatter stability and diff-check. See ADR-144 Product protocol, Backend/Desktop Testing and Validation Log.

---

## 2026-12-15 — Inline Conversation video playback controls (DEVELOPER LOCAL VALIDATION PASS)

Developer-local focused validation passed **35/35** Conversation Timeline widget tests. Targeted Flutter analysis reported no issues, and formatter dry-run reported 0 changed after the initial formatting pass. Regression coverage includes Play/Pause callbacks, 75% seek callback and updated elapsed time, long-duration formatting, controller disposal and temporary-directory cleanup. This remains callback-level widget evidence; it does not prove physical pointer dispatch, native codec playback or live ComfyUI inference. The formatter changed the two target Dart files locally; their final commit/status is not confirmed. See Desktop Testing and Validation Log.

---

## 2026-12-15 — Inline video seek control correction (LOCAL REVALIDATION PENDING)

The latest local run reported 34/35 focused Conversation Timeline tests passing; the only failure was the seek gesture not reaching the built-in VideoProgressIndicator scrub handler. The UI now uses a keyed Material Slider wired to controller.seekTo, and the test checks the Slider callback plus updated elapsed-time display. Source/test commits: 5bbe0402eb6e59f3417e771b70ab891ed1ff5349, be196609714543592723a20998d7ac5f967035b8. Re-run focused Flutter tests, targeted analysis, formatter stability and root diff-check before acceptance. The callback-level test does not prove pointer hit testing or native codec playback.

---

## 2026-12-15 — Inline video playback regression harness follow-up (REVALIDATION PENDING)

The follow-up local run confirmed that tapping by widget key still cannot reach the control: the test framework reports the button as disabled/offstage under the current test overlay and the fake controller receives no play call. The test now obtains the `IconButton` and invokes its non-null callback directly, isolating the UI callback-to-controller contract from pointer hit testing. The fake controller now calls `super.dispose()` to satisfy `ChangeNotifier` lifecycle requirements without invoking a native player implementation. Correction commit: `c12023d3a759ca6a8be4dd5b7f2bd679ff3112d0`. Focused local test/analyze/format/diff-check must be rerun; status remains pending.

---

## 2026-12-15 — Inline video playback test harness correction (REVALIDATION PENDING)

Developer-local validation exposed a widget-test interaction issue: `find.byTooltip` resolved the tooltip overlay rather than the actionable Play/Pause button, so the fake controller received no play call. The test now taps the stable `conversation-video-play-pause` key. The fake controller's `dispose` override also has a narrowly scoped `must_call_super` suppression because invoking the superclass would enter plugin/native disposal instead of testing the fake lifecycle. Test correction commit: `24f2d8449f3b4dab1b79264711d2b7c75f425d32`. Focused Flutter test, targeted analyze, formatter dry-run and root diff-check must be rerun locally; status remains pending.

---

## 2026-12-15 — Conversation Timeline inline video playback controls (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The existing inline video player already exposed Play/Pause and scrubbing. This increment makes elapsed/total duration explicit, formats durations over one hour as HH:MM:SS, and adds widget regressions for play, pause, seek, time display and controller/temp-directory disposal. Source commit: `30b982a0ae34cf6486779d74803689b65d9451f1`; test commit: `5552fa8845d070dbf6458d660e71abbe8b503381`. Developer-local Flutter test, analyze, formatter and repository diff-check are pending. The fake controller verifies UI-to-controller calls only; it does not qualify native codec playback or ComfyUI inference. See Desktop Testing and Validation Log.

---

## 2026-12-15 — Inline video staging fallback regression (DEVELOPER LOCAL VALIDATION PASS)

The video staging writer dependency is now forwarded from `ConversationTimeline` through `_ConversationVideoAssetCard` to `_InlineConversationVideoPlayer`, while production retains the default flushed file write. Developer-reported local validation on the corrected working tree: conversation timeline widget tests **33/33 passed**, targeted Flutter analyze **No issues found**, Dart formatter applied to both targeted files, and root `git diff --check` showed no diagnostics. The formatter changed two files; their final local commit status is unconfirmed. Source correction commit: `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`. See Desktop Testing and Validation Log.

---

## 2026-12-15 — Inline video staging writer dependency propagation correction (LOCAL REVALIDATION PENDING)

The first developer-local run exposed a compile-time dependency propagation gap: `_ConversationVideoAssetCard` referenced `videoFileWriter` without receiving it from `ConversationTimeline`. The optional writer is now forwarded through the intermediate asset card into the inline player; production continues to use the normal flushed file write when no test writer is injected. Source correction commit: `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`. The reported test/analyze run failed on the preceding revision; corrected-revision local validation remains pending. See Desktop Testing and Validation Log.

---

## 2026-12-14 — Batch G native ComfyUI multi-output registration rollback (DEVELOPER LOCAL VALIDATION PASS)

Native ComfyUI Image/Video output registration now rolls back transient assets created earlier by the same request when a later registration fails. The cleanup path tracks exact asset IDs, releases them in reverse order under request/conversation ownership checks and preserves the primary failure if cleanup itself fails. Developer-reported local validation: 28 focused native Product API tests, 24 image manager tests, 13 video manager tests and 251 wildcard ComfyUI tests passed; targeted Ruff, compileall, formatter check and repository diff-check passed. Focused test counts overlap with the wildcard suite. This does not establish live inference, ComfyUI process interruption or universal model-family compatibility. See ADR-144 protocol, Backend Testing and Validation Log.

## 2026-12-14 — Batch G native ComfyUI request-body boundary hardening (LOCAL VALIDATION PASS)

The native workflow execute endpoint enforces a bounded streamed HTTP request body before JSON/Pydantic parsing, validates JSON content type and length syntax, and rejects oversized payloads, duplicate object keys and non-standard JSON constants. User-owned native graph/model/node ownership remains unchanged. Developer-reported validation: 26 focused API tests and 249 ComfyUI tests passed; targeted Ruff, compileall and repository diff-check passed. This validates the request parsing boundary only, not live inference or universal model-family compatibility. See ADR-144 and Validation Log.



## 2026-12-14 — ComfyUI video output lazy retrieval

Desktop no longer downloads native ComfyUI video output bytes while constructing the output card. Video retrieval begins only on explicit Export; the card exposes preparing/error/retry states. Image retrieval remains eager for preview. The focused screen widget suite passed 15 tests in developer-reported local validation; formatter and root diff-check were clean, while targeted analysis retained three info-level `curly_braces_in_flow_control_structures` findings and no errors/warnings. This is widget-level evidence only, not live inference or model-family qualification. See `docs/history/VALIDATION_LOG.md`.
## 2026-12-14 — Batch G ComfyUI transcript publication recovery (DEVELOPER LOCAL TEST PASS; FORMAT COMMIT PENDING)

Desktop separates native ComfyUI transcript publication from active Conversation refresh. Publication exceptions are retryable with the original Request ID; concurrent attempts are guarded. Once the marker is persisted, refresh failure has a refresh-only retry and cannot cause republishing or workflow re-execution. Developer-reported validation: 15/15 focused Widget tests passed; analyzer has zero errors/warnings and five info-level curly-brace lints; formatter dry-run and repository diff-check are clean. The initial formatter invocation changed `comfyui_workflows_screen.dart`; that local formatting delta still needs a dedicated commit. See `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G User-owned ComfyUI process detach lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A detach action now releases MYAGENT's binding to a user-owned Trusted Local ComfyUI process without stopping that process. Backend serializes detach with execution admission, refuses while a workflow is running, closes only its execution client, clears the binding and reports Product unavailable. Desktop exposes detach only for the user-owned Trusted Local mode, clears the previous Trusted Local acknowledgement and returns to the attach flow after status refresh. Injected/non-user-owned Product services cannot be detached through this endpoint. Local validation is pending; see the ADR-144 Product protocol and Validation Log.

## 2026-12-14 — Batch G Desktop cancellation regression compile correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Corrected the widget test's Finder assertion after developer-local test/analyzer compilation identified a Finder-versus-Key type mismatch. Production cancellation behavior is unchanged. The original failure is preserved in Validation Log; actual formatting and focused post-fix Flutter validation remain pending.

## 2026-12-14 — Batch G Desktop native ComfyUI workflow cancellation control (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop exposes cancellation for an active user-owned native ComfyUI workflow by closing only the request HTTP client; Backend disconnect handling cancels the request-scoped operation. The selected ComfyUI process remains user-owned and is not terminated. Late results are suppressed from Chat publication. Focused widget test added; local Flutter validation pending. See `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`.

## 2026-12-14 — Batch G Desktop task-bound ComfyUI asset validation (FOCUSED LOCAL VALIDATION PASS)

Post-format developer-local validation: 15 focused Flutter tests passed; targeted analysis reported no issues; both Dart files were formatted and the formatting commit `5b71398c3489602a9a2c0e5e2e0891394f7460d6` is on `main`. No post-format `git diff --check` result was supplied. This closes only the Desktop task/media response-contract and formatting increment; actual ComfyUI inference and model-family compatibility remain unqualified. See `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G Desktop task-bound ComfyUI asset validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop validates task-specific transient media types before accepting native ComfyUI output metadata: image → PNG/JPEG/WebP; video → MP4/AVI. Cross-task mismatch regressions were added. Source commit: `5ca7f976af702601e6fca840d182b18ec5c85997`; test commit: `c7b022c829018de1bddc3c36100308d24b0eaf92`. Protocol and history are synchronized. Developer-local Flutter tests/analyze/format and repository diff-check are pending. This does not qualify real ComfyUI inference or model-family compatibility; see `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Desktop video_player dependency lock synchronized

Developer-reported `flutter pub get` completed successfully. The exact generated lockfile delta was committed, adding `video_player 2.14.1` and its platform packages and updating SDK minimums to Dart 3.13.0 / Flutter 3.47.0. Pub noted 27 newer versions incompatible with current constraints; they were not upgraded. Commit: `f4d8d7d5fdf19381904ca3fa2ec2e05f3dcee087`. This closes the declared dependency's lockfile gap only; native playback and ComfyUI runtime qualification remain separate. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G inline video staging cleanup regression PASS

Developer-reported local validation after pulling the cleanup-injection correction: the focused Conversation Timeline widget suite passed **32/32**, including `removes staged video directory when player is disposed before setup`. Targeted `flutter analyze` completed with 12 info-level `unnecessary_underscores` findings and no reported errors or warnings. Repository-range `git diff --check` emitted no diagnostics; no `desktop/pubspec.lock` diff was reported. Exact local HEAD SHA was not supplied. This accepts the widget-level post-dispose staging cleanup regression only; real ComfyUI inference and model-family qualification remain open. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G TCP disconnect regression synchronization correction (VALIDATION PENDING)

The first developer-local run of the Uvicorn TCP regression reported one failure in both the 18-test focused suite and 241-test ComfyUI suite, plus Ruff I001; compileall and diff-check were clean. The test observed the fake execution client's cancellation signal before the route had completed its terminal progress update. The test now waits, with a bounded deadline, for the route-owned record to become terminal and the import grouping is corrected. Production API code is unchanged. Corrected local rerun pending; no PASS claimed.

## 2026-12-14 — Batch G Uvicorn TCP disconnect regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a loopback TCP regression through the pinned Uvicorn server for native ComfyUI workflow cancellation. The test sends the HTTP request over a real socket, closes the client connection after fake execution starts, and checks child-task cancellation plus terminal `client_disconnected` state. Source commit: `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`. Focused/wildcard Backend tests, Ruff, compileall and root diff-check are pending. This does not establish Flutter-originated disconnect, live ComfyUI inference cancellation or model-family compatibility. Details: ADR-144 and Validation Log.

## 2026-12-14 — Batch G ASGI disconnect propagation regression PASS

Developer-reported validation: 17 focused native workflow API tests and 240 ComfyUI regression tests passed; targeted Ruff passed; compileall and root diff-check emitted no diagnostics. The new in-process ASGI test verifies handling of `http.disconnect`, HTTP 499, execution child-task cancellation and terminal `client_disconnected` progress. Source commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. Live TCP propagation from Flutter and actual ComfyUI inference cancellation are not established.

## 2026-12-14 — Batch G ASGI disconnect propagation regression (SOURCE COMMITTED; VALIDATION PENDING)

A new in-process ASGI 3 test drives the FastAPI application with `http.disconnect` while the fake execution client is blocked, asserting HTTP 499, execution child-task cancellation and terminal `client_disconnected` progress state. Commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. Local validation pending; this is not live TCP or real ComfyUI inference evidence.

## 2026-12-14 — Batch G Backend disconnect-branch regression PASS

Developer-reported validation: 16 focused native workflow API tests and 239 ComfyUI regression tests passed; targeted Ruff passed; compileall and root diff-check emitted no diagnostics. The new controlled disconnect-signal test verifies child execution task cancellation, HTTP 499 and terminal `client_disconnected` progress state. Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`. Actual TCP disconnect propagation from Flutter through ASGI and cancellation of live ComfyUI inference are not established.

## 2026-12-14 — Batch G Backend disconnect-branch regression (VALIDATED PASS BELOW)

The existing Backend cancellation regression exercised direct route-task cancellation but not the explicit `Request.is_disconnected()` branch. Added a test that signals client disconnect while execution is blocked and asserts child-task cancellation, HTTP 499 and terminal `client_disconnected` state. Commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`. Local Python validation is pending; this does not prove real socket-level propagation or cancellation of a live ComfyUI inference.

## 2026-12-14 — Batch G Desktop ComfyUI asset transport lifecycle PASS

Developer-reported local validation passed 11/11 focused ComfyUI workflow-screen widget tests, including pending image asset GET, video asset GET and workflow POST client closure on screen disposal. Targeted Flutter analyzer reported no issues; repository-root diff-check was clean. Video disposal regression commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Exact local HEAD SHA was not supplied. This proves widget-level HTTP client lifecycle only; live Backend disconnect cancellation and ComfyUI runtime interruption remain separate validation gates.

## 2026-12-14 — Batch G ComfyUI video asset-disposal regression (VALIDATED PASS BELOW)

A screen-level test now covers the video asset GET lifecycle: it selects Video, holds the request to `/api/v1/video-generation/assets/{asset_id}` pending, disposes the screen and asserts that the shared screen-owned HTTP client closes. Test commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Local focused Flutter test/analyze and repository diff-check are pending; the earlier 10-test PASS predates this test addition.

## 2026-12-14 — Batch G Desktop ComfyUI transport lifecycle validation PASS

Developer-reported local validation passed 10/10 focused ComfyUI workflow-screen widget tests, including active output-asset GET and workflow POST client closure on screen disposal. Targeted `flutter analyze` reported no issues; repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` completed without diagnostics. Asset transport implementation/test commits: `42bf4f79186cc05d6d072cdd20f0050c49beff0f` and `cea72f5f0756b193975e5dec3f5f14d647650936`. Exact local HEAD SHA was not supplied. Acceptance is limited to Flutter widget-level HTTP client lifecycle; live Backend disconnect cancellation and ComfyUI inference/model-family compatibility remain unverified. Next bounded inspection: determine whether direct screen-disposal coverage for video asset GET is needed, since the current held-asset regression exercises image.

## 2026-12-14 — Desktop ComfyUI output-asset transport lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The default output asset loader now shares the screen-owned HTTP client, extending disposal cleanup from workflow dispatch to pending image/video asset downloads. Added a regression that holds the asset GET open and verifies client closure on screen disposal. Source/test commits: `42bf4f79186cc05d6d072cdd20f0050c49beff0f`, `cea72f5f0756b193975e5dec3f5f14d647650936`. Local focused Flutter validation is pending. See Validation Log, Desktop Testing and ADR-144.

## 2026-12-14 — Desktop ComfyUI disposal regression (LOCAL VALIDATION PASS)

Developer-reported post-cleanup validation passed all 9 focused workflow screen widget tests, including active HTTP-client closure on disposal; targeted analyzer reported no issues; repository-root diff-check was clean. This closes the bounded Desktop screen lifecycle test gate. It does not establish live Backend disconnect cancellation or ComfyUI runtime/model-family compatibility. See Validation Log, Desktop Testing and ADR-144.

## 2026-12-14 — Desktop ComfyUI disposal regression (WIDGET PASS; POST-CLEANUP VALIDATION PENDING)

Developer-reported local focused widget test passed 9/9, including active HTTP-client closure on screen disposal. Targeted analyzer found one unnecessary `dart:typed_data` import; removed in `e2a059d66ffadff4cb53d339f8a1eae8255ed45e`. The post-cleanup focused test/analyzer/diff-check rerun is pending. Historical failed runs remain in Validation Log; this is the first reported widget PASS for the disposal regression. See Validation Log, Desktop Testing and ADR-144.

## 2026-12-14 — Desktop ComfyUI disposal regression: missing local-auth fixture (REVALIDATION PENDING)

The fourth local run failed at the five-second request-start wait; targeted analyze and root diff-check passed. The test already supplied `ensureConversation`; the missing precondition was local backend authentication. The execution service calls `LocalBackendAuth.headers()` before the injected MockClient, and this throws unless the native-host token is initialized. Test commit `2c7b955e107ac761905fd6f2327201d4f0492d4b` mocks the backend-supervisor token MethodChannel and initializes auth before dispatch. Flutter rerun is pending; no disposal PASS is claimed. See Validation Log, Desktop Testing and ADR-144.

## 2026-12-14 — Desktop ComfyUI disposal regression: real-time wait correction (REVALIDATION PENDING)

The third local widget-test run again timed out after ten minutes; targeted analyzer passed. The previous five-second `Future.timeout` was running under Flutter fake async and could not fire while awaiting an unresolved signal without advancing fake time. Commit `de58577f482512c4b41d437eb629a000cb5c447d` moves the wait into `tester.runAsync` so its bound uses real time. This does not yet establish why the mock request-start signal was absent or prove client disposal. Local rerun remains required; see Validation Log, Desktop Testing and ADR-144.

## 2026-12-14 — Desktop ComfyUI disposal regression: second timeout correction (REVALIDATION PENDING)

The second local widget-test run again timed out, this time while waiting for the request-start signal. Inspection found the test tapped Execute without ensuring that button was visible after scrolling the output-node field into view. Commit `6eccc34047b33b835f653a94662a1ec5cf29a0e7` ensures the action is visible, asserts it is enabled and bounds request-start synchronization to five seconds. Flutter rerun is pending; both historical timeouts remain in Validation Log. See `docs/desktop/DESKTOP_TESTING.md`, ADR-144 and Changelog.

## 2026-12-14 — Desktop ComfyUI disposal regression timeout diagnosis (REVALIDATION PENDING)

The local widget-test rerun exposed a test-harness deadlock: `pumpAndSettle()` waited on the indeterminate progress animation while the test intentionally held the execution HTTP response open. The regression now uses a single frame pump and an explicit request-start signal before disposing the screen. Test correction: `5b390f0eea7ece2961157e74e26a943667c8308c`. Developer-reported analyzer passed with no issues and diff-check was clean; the corrected Flutter test has not yet been rerun. See Validation Log, Changelog and ADR-144.

## 2026-12-14 — Desktop ComfyUI disposal regression compile fix (REVALIDATION PENDING)

Developer validation exposed malformed literal `undefined  @override` in the Desktop screen source. Corrected to `@override` in commit `9b0f90ead9c5e7d55eae39982a29cb156356d2af`. The prior Flutter test/analyzer run failed at compilation; rerun of focused widget test and analyzer is pending. See Validation Log and Changelog.

## 2026-12-14 — Batch G Desktop ComfyUI request lifecycle on screen disposal (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

The Desktop ComfyUI Workflows screen now owns and closes its default execution HTTP client when disposed. This allows navigation away during generation to terminate the local request transport and activate the Backend's existing disconnect-to-child-cancellation behavior. An injectable client factory and a disposal regression are committed. Source/test commits: `88bc8b2458998ab25a9a4f40e6862366856641f0`, `c2162c8a19275ecc258692e8db844c7cd2d87b42`. Flutter tests and targeted analyze remain pending; no runtime cancellation or Flutter PASS is claimed until local validation. See the ADR-144 ComfyUI Product protocol and Changelog.

## 2026-12-14 — Batch G native ComfyUI API task cancellation (DEVELOPER LOCAL VALIDATION PASS)

Developer-reported local validation: focused native workflow API suite 15 tests passed; ComfyUI wildcard suite 238 tests passed; targeted Ruff passed; targeted compileall and repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` completed without diagnostics. The earlier SyntaxError in the synchronous unittest fixture is preserved as historical failure evidence; commit `6bb5691db92a2e4a9efdcc693b09ba83bff05ecd` corrected it by running the async scenario through `asyncio.run()`. Acceptance is limited to API request-task cancellation cleanup and its regression/static checks; live ComfyUI runtime, model-backed inference and Image/Video model-family qualification remain unverified. Validation and protocol records: `docs/history/VALIDATION_LOG.md`, `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`. Documentation commits: `4a06dcefcbbef34b864bc51635ded18352d19951`, `a7b3f4263cb0b24467d2a8091c04f349ac6a294d`, `0b2dc594e84a9028521cb42440a43df07e3296a6`.

**Next Batch G inspection gate:** audit Desktop native-workflow dispatch, transcript publication and asset retrieval against the Backend request/asset lifecycle; select the next bounded change only from a concrete unimplemented contract/test gap. Do not infer model-family qualification from native graph dispatch.
## 2026-12-14 — Batch G native ComfyUI API task cancellation cleanup (SOURCE COMMITTED; LOCAL VALIDATION PASS)

The native workflow API propagates cancellation of its ASGI request task to the child ComfyUI execution, awaits cleanup, and records a terminal `cancelled` state (`api_task_cancelled`). The execution client retains responsibility for `/interrupt` after prompt submission. Source and regression commits: `37b08b13c99f3a83f2aa6d4012d9d735583c7e2f`, `25bf46e4beae79b27f4fe185aded5c426745c21b`, `c2066ed9031bf91d17ddcf75ae0e82fd1036c15d`, `6bb5691db92a2e4a9efdcc693b09ba83bff05ecd`. Developer-local validation passed; see the Validation Log.

## 2026-12-14 — Batch G native ComfyUI execution idempotency (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The authenticated user-owned native workflow API now binds each request ID to the exact task/graph/output selection/conversation/timeout fingerprint. Successful exact retries replay the same asset response without rerunning ComfyUI or creating duplicate transient assets; conflicting payload reuse, active duplicates and failed/cancelled terminal IDs are rejected. The process-local ledger is bounded to 64 entries; request-ID tombstones last up to six hours, while cached successful responses expire at the shortest transient Chat asset TTL (currently 15 minutes) to avoid replaying stale asset references. This is not a durable/distributed exactly-once mechanism. Source commits: `50dde4488ce93a1d00d0cb97452a3f613f276d3c`, `e725076df633117833ed885a42f04fce3adc177c`, `2c56492b5a492d2c466801ea25000fa706812305`, `f703df1846a0df0f28c8f96ae2a0ec05d27b9ad1`; contract/docs: `1996415538ea350ab3bdf838403549c2801fe389`, `eb334241c600f81d7c583933bd5632dfddfd5391`, `8b64cf6a18a99b9bdfe766aea60cccea18ca2241`. Developer-local Backend tests, Ruff, compileall and root diff-check are pending. See the ADR-144 protocol and Validation Log.

## 2026-12-13 — ADR-147 user-owned ComfyUI execution (APPROVED; IMPLEMENTATION IN PROGRESS)

ComfyUI is the shared engine for the user's selected image/video models and native workflows across model families. The user owns model/catalog/workflow/Node selection and trust; MYAGENT must not require app-owned model-family, workflow-template or Custom Node allowlists for this path. Trusted Local Custom Nodes are now explicitly opt-in and execute with the user's local privileges, without OS sandbox, egress denial or filesystem confinement. The first launch/composition source increment is committed and developer-locally validated: 6 launch-plan tests, 8 local-host tests, 15 process-supervisor tests and 201 ComfyUI wildcard tests passed; targeted Ruff, compileall and root diff-check passed. The focused suites overlap with the wildcard suite.

Important remaining gap: the existing ComfyUI workflow execution service still requires MYAGENT-owned typed templates, and the Product API remains T2V-only. Next work is native user-workflow submission and family-neutral image/video routing. See ADR-147 and the ComfyUI protocol amendment.

## 2026-12-13 — Batch G / ADR-144 workflow-catalog ownership gate — ACCEPTED

The workflow-template catalog is now an explicit Backend composition dependency. It must be registered exactly once before the video execution lifecycle starts, and both ComfyUI composition paths require the exact registered object. Missing, duplicate, late or mismatched registration fails closed. Developer-reported local validation after source commit `a63d82196809be689a36815c183c2ab2a0e2c03b`: 9 lifecycle tests and 201 ComfyUI tests passed; Ruff passed; compileall and diff-check completed without diagnostics. Exact local HEAD SHA was not supplied; see `docs/history/VALIDATION_LOG.md`.

This is not evidence of populated production Release catalogs, real Runtime activation, managed model/artifact inventory, model-backed inference or native OS isolation. Those remain open.

## 2026-12-13 — Batch G / ADR-144 workflow-template admission gate — ACCEPTED

The ComfyUI Product Composition gate now requires an eligible versioned `video` / `text_to_video` workflow template and successful resolution of its required node-package closure before building/registering the Driver. An empty or unusable template catalog remains fail-closed. Developer-local validation was reported on `dec3aceeb31bd36918ce275b0c63f45f648b5e2b`: 7 lifecycle tests and 201 ComfyUI tests passed; targeted Ruff, compileall and diff-check passed. Exact commands and warning context are recorded in `docs/history/VALIDATION_LOG.md`.

This increment does not establish populated production workflow/package catalogs, real Runtime registration, managed model/artifact inventory, model-backed inference or native OS isolation. The broader ADR-144 integration remains incomplete.

## 2026-12-13 — Batch G / ADR-144 ComfyUI Product Integration — ACCEPTED

The product-composition integrity increment is developer-validated on `9ac492007f2288942e94f4867c324c86200a6a01`: 6 lifecycle tests, 3 ComfyUI API tests and 201 ComfyUI wildcard tests passed; targeted Ruff, compileall and diff-check passed. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.

Acceptance is limited to the atomic Driver + request/readiness resolver composition gate. It does not mean full ADR-144 production integration is complete: real Runtime configuration/registration, model/artifact inventory, versioned workflow and node-package catalogs, model-backed inference and native OS isolation remain outstanding. Keep generation fail-closed until those capabilities are implemented and qualified.
## 2026-12-13 — Batch G / ADR-144 ComfyUI Product Integration — ACCEPTED

The Backend release-composition boundary now treats ComfyUI Driver registration and its Provider/API bridge as one product capability. Both supported ComfyUI composition hooks require an application-owned model/Runtime request factory and readiness resolver before registering the Driver; the hooks publish those callbacks only after successful Driver registration. The generic video Driver registration hook rejects direct ComfyUI registration so it cannot bypass the complete product composition. This does not invent or populate Runtime identities, model records, workflow templates or node-package catalogs, and it does not enable generation by default.
## 2026-12-13 — Current Batch F / ADR-144 checkpoint

The universal ComfyUI video Driver, opt-in composition seam and direct Trusted Local Python process host are source-implemented. The developer has now reported local validation on `831e8a743fb32e176bb6ebd895e45592850afc0a`: 5 local-host tests, 15 process-supervisor tests and all 192 ComfyUI tests passed; targeted Ruff passed; targeted compileall completed without diagnostics. See `docs/history/VALIDATION_LOG.md`.

**Current implementation boundary:** the local Python host can launch and own a configured ComfyUI process in Trusted Local mode, but it is not automatically composed into Backend startup. The native XPC service remains fail-closed. Production model/template/node-package catalogs are not populated, so the universal Driver is not registered by default and model-backed ComfyUI image/video generation is not yet available. Trusted Local makes no OS sandbox, network-egress or filesystem-isolation claim.

**Next bounded work:** wire an explicit local ComfyUI Runtime configuration into Backend startup and the existing Driver registry, then add a real, versioned core-node workflow/template and managed model record for a locally supplied compatible model. Do not invent local paths, weights or model availability; keep generation unavailable until those exact inputs are configured and validated.



## 2026-12-13 — Batch F / ADR-144 latest validated checkpoint

Developer-reported local validation on `d04726222229327458891f9846980cdf630ee556`: 8 local-process-host tests and all 198 ComfyUI tests passed; targeted Ruff passed; targeted compileall completed without diagnostics. See `docs/history/VALIDATION_LOG.md`.

The fixed-endpoint Trusted Local Python host and the opt-in local video Driver composition builder are now covered by the reported regression suite. This still does not make video generation available by itself: production Runtime identity/configuration, trusted model inventory records, reviewed workflow templates and node-package catalogs, an API/provider dispatch path, and actual ComfyUI inference/output delivery are not yet integrated or qualified. Trusted Local has no OS sandbox, network-egress restriction or filesystem isolation.

**Next bounded work:** inspect the existing video-generation API/provider route and managed model-inventory contracts, then implement the narrowest end-to-end registry dispatch integration without inventing model weights, Runtime identities or catalog records.


## 2026-12-13 — Batch F / ADR-144 ComfyUI API and Chat source increment

Backend and Desktop source now include a typed ComfyUI T2V Provider/API/Chat bridge over the existing universal video Driver registry. The API derives candidates from canonical managed inventory, requires explicit ComfyUI Driver registration and release-owned request/readiness callbacks, binds readiness to model/Runtime fingerprints, and delivers a provenance-checked transient Chat asset. Desktop resolves readiness/preflight and dispatches text_to_video through the same progress lifecycle.

This is not a production-ready ComfyUI integration: the app hook remains opt-in, exact Runtime/catalog/resolver inputs are not populated, and real process launch plus model-backed inference are not demonstrated. Local Backend/Dart validation and static checks remain pending. Trusted Local provides no OS sandbox, egress restriction or filesystem isolation.


## 2026-12-13 — Desktop ComfyUI Provider registration source increment

The Add Local AI Providers flow now recognizes pinned Hugging Face Safetensors video artifacts with a declared video task and architecture as ComfyUI Driver candidates. Explicit user registration calls the ComfyUI Provider API with repository:revision identity and Driver ID only; it does not transmit model paths or automatically register downloaded models. Existing GGUF/Wan component handling is unchanged. Backend request/readiness callbacks and production Runtime/workflow/node-package catalogs remain opt-in prerequisites. Flutter validation is pending.


## ADR-144 Product integration checkpoint — 2026-12-13

A catalog-neutral `ComfyUINativeWorkflowProductService` source slice now exists for native user-selected image/video prompt graphs. It validates the bounded graph through the shared execution transport, fingerprints it, binds outputs to declared nodes/task, and inspects video artifacts. This is not yet a Desktop-facing API or asset-delivery path. The transport still requires a verified MYAGENT-owned process; arbitrary already-running user ComfyUI endpoint support remains open. Local validation is pending.



## 2026-12-14 — ADR-144 / ADR-147 user-owned ComfyUI Product composition (DEVELOPER LOCAL VALIDATION PASSED)

The native image/video workflow Product API now has a user-owned process attachment path. Backend startup can build the Product service from explicit PID/port configuration after checking current-user ownership, process start identity, exact IPv4 loopback listener and ComfyUI API response. An explicit Trusted Local acknowledgement is mandatory. The process is not launched or terminated by MYAGENT. The authenticated `GET /api/v1/comfyui-workflows/status` endpoint also reports Product availability and the Trusted Local Custom Node disclosure. Developer-local validation passed on `2de76e991e4c0239d5e07885e88d856965dfbddb`: 229 ComfyUI tests, focused Backend suites, targeted Ruff, compileall and repository diff-check passed. This accepts Python regression/static validation only; Desktop process-selection settings/UI and model-backed inference remain open. Desktop process-selection settings/UI and model-backed inference remain open. See `docs/03_ARCHITECTURE_DECISIONS.md` ADR-147, `docs/architecture/ADR-144-universal-video-model-family-drivers.md`, `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`, and `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Desktop ComfyUI Product readiness surface (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

Desktop Settings now includes a ComfyUI Workflows status surface backed by the authenticated Backend status route. It displays Product availability, image/video tasks, process lifecycle and Trusted Local Custom Node disclosure. It does not configure process attachment or dispatch native graphs yet. Focused Flutter widget tests are committed; local Flutter validation remains pending. Backend Python validation for the preceding process-binding composition is recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G Desktop ComfyUI native workflow Product integration (SOURCE COMMITTED; VALIDATION PENDING)

Desktop can now import a ComfyUI API-format prompt graph, select image/video execution, specify output node IDs, and dispatch the exact graph to the authenticated user-owned ComfyUI Product API. The service applies local graph/transport bounds and validates task, fingerprint and transient output asset identities. The UI displays output references without persisting them. Ordinary ComfyUI UI-workflow JSON is not interchangeable with the API prompt graph. This is a source increment only; Flutter validation is pending. See ADR-144 and the validation log.



## 2026-12-14 — Batch G Desktop native ComfyUI workflow validation PASS

Developer-reported local validation against `ede29fdbfdd2b80576d87731297f0ed820a59958`: 8 service tests and 5 screen widget tests passed; targeted Flutter analysis reported no issues; repository-range `git diff --check` completed without diagnostics. The focused Desktop native-workflow import/dispatch validation checkpoint is accepted. Actual model-backed image/video inference, model-family qualification, inline media preview/export and full Chat asset publication remain outstanding. Exact commands and evidence scope are in `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G ComfyUI native workflow asset retrieval and output presentation (SOURCE COMMITTED; VALIDATION PENDING)

Desktop now retrieves image/video outputs through existing authenticated Chat asset APIs, with request/conversation-bound ownership, task-specific opaque-ID and MIME validation, bounded streaming (256 MiB) and timeouts. The workflow screen previews images and provides explicit image/video export; exported videos open in the system player. No output is persisted automatically or published into Chat. Local Flutter validation remains pending. See ADR-144 and `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G ComfyUI native workflow asset retrieval and output presentation (LOCAL VALIDATION PASS)

Developer-local evidence: 11 service tests and 6 Desktop workflow-screen tests passed; targeted Flutter analyze reported no issues; repository diff-check emitted no diagnostics. The focused image/video asset retrieval, image preview and explicit export slice is accepted. Inline video playback, Chat transcript publication/durable lifecycle, and actual model-backed inference/model-family qualification remain open. See ADR-144 and `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Batch G ComfyUI Chat transcript publication (SOURCE COMMITTED; VALIDATION PENDING)

The native ComfyUI workflow path now uses the active Chat Conversation ID as the execution and asset owner, publishes opaque image/video asset markers through the existing transcript API with Request-ID idempotency, and refreshes only the matching active transcript. Publication retry does not repeat inference. Multiple video outputs are rendered in Chat; assets remain transient until explicit save. Local Flutter validation is pending. Real model-backed image/video inference and representative model-family qualification remain open. See `docs/architecture/ADR-144-universal-video-model-family-drivers.md` and `docs/history/VALIDATION_LOG.md`.

Final source follow-ups: `1dcda16f908bd52bf0859487ad0fd6e30462cc83`, `4e634f19b9207c9f181909b0211bc6eef9dca34c`, `0f5f2afb40f49a9432302613ae7852859236ab42`, `9c3905dece8743ae5d66f9701bc8e9780c58dc90`, and `c71effc88240116c7b428aee8c362f89dc104070`. Local Flutter validation is still pending; see the Validation Log.

### Batch G Chat transcript publication validation accepted — 2026-12-14

Local user-reported Flutter tests: service 11 passed, workflow screen 7 passed, Conversation Timeline 31 passed. Targeted Analyze: 13 info-level lints only; zero errors and warnings. The import compilation defect was fixed in `69b2bac1c324279257222e310ec2eefa005479cd`. The focused transcript publication and multi-video rendering integration is accepted. Real model-backed inference/model-family qualification remains open; diff-check evidence was not supplied for this follow-up.

## 2026-12-14 — Batch G Chat inline video playback (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Conversation Timeline now embeds generated video playback with user-controlled play/pause and seeking. Video bytes are staged in a per-player OS temporary directory and cleaned up when the player is disposed; no autoplay or persistent Workspace save is introduced. Explicit Save / Open remains available when the host codec is unsupported. Source commits: `10b98e8a4a00316d70b10b9bea07dbdd63e89219`, `a6239559b17063e5ecf6f864767bbeadc920ce3d`, `09382cce4bae2f098d09df4bb5d42199289fa5c7`, `7615c38d35a13ce1ccc7692e5aaf35eee3fbaecd`, `608445c6f3ae90ddc1fd238ec761b1692f4f310f`, `547b9c4f0d5b42fbcacc31aa1ae8251d65b45916`. Local Flutter validation remains pending. Current player integration is scoped to the repository's macOS Desktop target; real ComfyUI inference and model-family qualification remain open.


## 2026-12-14 — Batch G Desktop ComfyUI process attachment (SOURCE COMMITTED; VALIDATION PENDING)

Settings can now attach an already-running user-owned ComfyUI process using an explicit PID/port and mandatory Trusted Local consent. The authenticated Backend route verifies process identity, exact loopback binding and ComfyUI API readiness before enabling the native image/video Product path. Attachment is serialized against workflow admission and does not launch or terminate the user process. Local Backend/Flutter validation is pending; real model-backed inference and representative model-family qualification remain open. See ADR-144, its Product protocol, Desktop setup documentation and Validation Log.

## 2026-12-14 — Batch G process attachment UI validation follow-up

Developer-reported local Backend validation passed: 233 ComfyUI tests, targeted Ruff and compileall. Desktop service tests passed (13); targeted analyze reported no issues; repository diff-check completed without diagnostics. Three Desktop workflow-screen widget tests failed on Flutter's ListTile Material/ink assertion because the Trusted Local CheckboxListTile was nested in the decorated panel without a Material surface. Source correction committed as `eb4dffe6e2d49189f758d855a33d9db1003fc8e3`; corrected screen-suite rerun remains pending. Do not mark the Desktop attachment slice accepted until that rerun passes. Exact evidence is in `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G ComfyUI native video metadata envelope (SOURCE COMMITTED; VALIDATION PENDING)

The user-owned ComfyUI native video workflow path now publishes inspected high-resolution and longer-duration outputs without inheriting the legacy Wan/CogVideoX profile caps. Transient asset metadata follows the shared inspector limits (16,384px, 240 FPS, 1,000,000 frames, six hours) and preserves fractional FPS; AVI/MP4 signature checks, request/conversation ownership and byte quotas remain enforced. Source commits: 80fdc2c378ad8b62b4afc9f7867d6bdcf0abf6d6, 2e0d9248626a4d3c6b8a31a78926b1a675e193eb, 2707c031824ff1cd5b6adcebfdf6b4dec0e9f1a1, e6adbed067982b4d89e2e48cea78e544da28a592. Focused Backend validation is pending; no model-backed inference or family qualification is claimed. See the ADR-147 amendment, ADR-144 Product protocol and Validation Log.


Test fixture follow-up for the ComfyUI native video metadata envelope: d3e0bbfe3678b8db4a099a06cc361f8b74fffdb6 corrects the API test payload to contain a real MP4 ftyp signature. Focused Backend local validation remains pending.


Numeric metadata hardening follow-up: transient ComfyUI video metadata rejects non-finite and overflowing FPS/duration values safely, with an extreme-integer regression. Commits: 1885bca4a0031320d91abf6aadeb3bd36009bd37, ab8099040b391d56755a6330af7de208f35a18b3, df47da539b54fd7bb3eef30cd5bb3b3c17fc78b5. Focused Backend validation remains pending.


## 2026-12-14 — Batch G TCP disconnect regression import-order follow-up

The second developer Ruff run still reported I001: a blank line separated `import uvicorn` from FastAPI imports. Corrected the third-party import grouping in `6079ed9c0ab9ee373382578973d9707bb5e687c4`. The updated source requires another local Ruff run; no new PASS is claimed. Historical test results remain tied to the source revision on which they were executed.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression: Ruff/diff-check follow-up

Developer-reported targeted Ruff now passes after the final import-grouping correction, and repository-root `git diff --check` completed without diagnostics. The 18 focused API / 241 ComfyUI test results remain tied to the pre-style-fix source; no post-correction test rerun is claimed. Exact local HEAD SHA was not supplied. This is static validation of the test-source correction, not proof of Flutter-originated disconnect, live ComfyUI cancellation or model-backed inference. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G Uvicorn TCP disconnect regression local validation PASS

Developer-reported post-import-correction results: 18 focused native workflow API tests passed; 241 ComfyUI wildcard tests passed (including the focused tests); targeted Ruff passed; repository-root diff-check emitted no diagnostics. The loopback Uvicorn test uses a fake execution client and does not prove Flutter-originated disconnect, live ComfyUI inference cancellation, or model-family compatibility. Exact local HEAD SHA was not supplied. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G inline video staging lifecycle hardening (SOURCE COMMITTED; VALIDATION PENDING)

The Conversation Timeline inline player now checks widget liveness after temporary-directory creation and after staging video bytes. If disposed during setup, it removes the temporary directory and returns before native controller construction. A deterministic widget regression injects delayed directory creation and a controller factory to assert this behavior. Source commit `e0b039fe209a91fdadbc9f05f418384fb3250b20`; regression commit `c75aecd975013d4aa5e63952980b3175e7563881`. Local Flutter test/analyze and diff-check remain pending. The current `desktop/pubspec.lock` is present but stale because it omits the declared `video_player: ^2.14.1` dependency; regenerate it using `flutter pub get`. This change does not establish native codec playback or ComfyUI model-family qualification.


Implementation follow-up: source formatting commit `55afe67ea49e8d8965acf62af464aebabb107dac` and stronger test synchronization commit `c3f221ca7cab94402405e3085f55abd86bc00413` are also on `main`. The regression now asserts the delayed directory factory was actually entered before disposing the player, preventing a false-positive test that could otherwise skip the staging path.


## 2026-12-14 — Batch G inline video staging regression: first developer-local validation (FAILED; correction committed, rerun pending)

Developer-reported `flutter pub get` completed successfully. `flutter test test/widgets/conversation_timeline_test.dart` reached the new `removes staged video directory when player is disposed before setup` regression but failed at the final filesystem assertion: the temporary directory still existed. The targeted `flutter analyze` completed with 12 info-level `unnecessary_underscores` lints and no reported errors/warnings; `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD` emitted no diagnostics. The test failure is retained as evidence. The test now explicitly pumps the fake-async continuation after completing the delayed directory future before waiting for real filesystem cleanup (test commit `5be52c5ff11aa65d7090484c117119e18490490d`). This is a test synchronization correction, not yet validated. Re-run the focused widget suite and analyzer. `flutter pub get` output alone does not establish that the generated `desktop/pubspec.lock` has been committed to `main`; confirm with `git status --short` and `git diff -- desktop/pubspec.lock`, then commit the actual generated lockfile if changed.


## 2026-12-14 — Batch G inline video staging cleanup regression: deterministic cleanup seam (LOCAL VALIDATION PENDING)

The second developer-local run again failed the final temporary-directory existence assertion after all 31 preceding Conversation Timeline tests passed. The previous pump-only correction did not resolve the fake-async/filesystem timing issue. The cleanup path now accepts an injectable `ConversationVideoTemporaryDirectoryCleanup`; production continues to use asynchronous `Directory.exists`/`Directory.delete`, while the widget regression injects synchronous deletion and asserts that the post-dispose cleanup branch was invoked exactly once, no controller was constructed, and the directory no longer exists. Source commit `851a6f6c10b656b5bbcb6566fc87dff927e9edcd`; regression commit `83f107c5458f0456fccf236cb112148e99545d4c`. This correction has not yet been run locally. The two failed runs remain recorded and are not overwritten. Developer-reported analyzer output contained 12 info-level `unnecessary_underscores` lints and no errors; diff-check emitted no diagnostics. `flutter pub get` changed the local `desktop/pubspec.lock`, but the developer's output does not include its diff/content, and the GitHub `main` lockfile still lacks `video_player`; do not commit an inferred lockfile. The working tree also contains numerous unrelated backend data/artifacts and generated macOS files; preserve them and stage only explicitly reviewed files.


## 2026-12-14 — Batch G Desktop native output-node reference validation (LOCAL VALIDATION PASS)

Desktop native ComfyUI execution now verifies that every selected output-node ID exists in the imported workflow graph before sending the request. The regression proves that an unknown selected node fails with `ArgumentError` and zero HTTP requests. This is limited to graph-key membership and does not inspect or restrict user-selected node classes, models, weights, custom nodes or dependencies.

Developer-reported local evidence: service tests **18/18**, workflow screen tests **15/15**, formatter check **3 files / 0 changed**, targeted Flutter analysis **No issues found** across four files, and repository-range `git diff --check` emitted no diagnostics. Source/test commits: `d644e7969ae6d9078b997b8a2e348350e8474535`, `02aa504b7fa7cd53bfbbca42d7f2924abca9c8da`; test formatting `e31fdb5d4efaa3dc3960faf6afaeab9b90dbae50`; analyzer cleanup `e4678431e1a3beccc02deeca41fc59e42e2b2005`. See `docs/desktop/DESKTOP_TESTING.md`, ADR-144 protocol and `docs/history/VALIDATION_LOG.md`.

No exact local HEAD SHA or working-tree status was supplied. The validation does not establish live ComfyUI inference, ComfyUI process cancellation or universal model-family compatibility.


## 2026-12-15 — Batch G Desktop native output asset-reference uniqueness (DEVELOPER LOCAL VALIDATION PASS)

Desktop rejects duplicate transient asset_id values across native ComfyUI output entries, while preserving multiple distinct outputs. Added a duplicate-reference regression. Developer-reported local validation: workflow service **19/19**, workflow screen **15/15**, formatter check **2 files / 0 changed**, targeted Flutter analyzer **No issues found** across four files. The initial analyzer warning for an unnecessary cast was corrected in source commit 308da287a8961cc5bb7f9d5cf48f606ac6b56417 before the successful rerun. No post-fix git diff --check result was supplied. This does not qualify live ComfyUI inference, ComfyUI process cancellation or universal model-family compatibility. See docs/desktop/DESKTOP_TESTING.md, docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md and docs/history/VALIDATION_LOG.md.

## 2026-12-15 — Batch G native ComfyUI TCP disconnect regression (DEVELOPER LOCAL VALIDATION PASS)

The native ComfyUI Product API's client-disconnect lifecycle now has a loopback TCP/Uvicorn regression. The test waits for fake execution to start, closes the client socket, observes execution-task cancellation and waits for terminal progress `cancelled` / `client_disconnected`. Developer-reported local validation: focused Product API **28/28**, wildcard ComfyUI **251/251**, targeted Ruff passed, targeted compileall completed without diagnostics, Ruff format check **2 files already formatted**, and repository-root `git diff --check 7ad0b3109bece2cafbb42ef2f5aad8918761be64..HEAD` emitted no diagnostics. The focused suite overlaps with the wildcard suite. This is Backend disconnect/task-cancellation evidence only, not real ComfyUI inference interruption or universal model-family qualification. See `docs/protocols/ADR-144_COMFYUI_UNIVERSAL_VIDEO_DRIVER.md`, `docs/backend/BACKEND_TESTING.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-15 — Batch G inline video controller failure fallback (SOURCE TEST COMMITTED; LOCAL VALIDATION PENDING)

Added a Conversation Timeline regression for native inline video-controller setup failure after temporary video staging. The expected behavior is an unavailable-inline-preview fallback while preserving explicit Save / Open and cleaning the staging directory exactly once. Test commit: `526f0e2f7194b2e82f56d565848c1592545c7045`. Local Flutter formatting, focused widget suite, targeted analyzer and repository diff-check remain pending. This does not establish real codec playback or ComfyUI model-family compatibility. See `docs/desktop/DESKTOP_TESTING.md`, ADR-144 Product protocol and `docs/history/VALIDATION_LOG.md`.


### 2026-12-15 — Inline video fallback regression harness correction (RETEST PENDING)

The first developer-local run passed 32 Timeline tests but the new fallback test timed out in `pumpAndSettle`; targeted analysis also reported 12 `unnecessary_underscores` infos in callback parameters. Commit `ba50b4f5959b5129d89c3b9035e4a78381b0ed4c` changes the test to a bounded 100 ms pump and uses `_` wildcard parameters. The fixed suite, format and analyzer have not yet been rerun. The developer's formatter also changed the local `conversation_timeline.dart` working copy; that local diff has not been reviewed or committed and must be preserved. No validation PASS is claimed.


## 2026-12-15 — Inline video controller setup-failure regression (TEST SYNCHRONIZATION CORRECTED; RETEST PENDING)

Developer-local focused Conversation Timeline tests failed because the new fallback key was absent after a fixed 100 ms delay; targeted analyzer reported no issues. Test-only commit `83647f5d8290ca1a9920a5937da555d14902ef9f` now synchronizes on controller-factory entry and cleanup completion using Completers and asserts exactly one factory call. Local focused Flutter rerun remains pending; no PASS is claimed. See `docs/desktop/DESKTOP_TESTING.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-15 — Inline video controller setup-failure regression (WRITER SEAM COMMITTED; RETEST PENDING)

The Completer-based test revision timed out before reaching the injected controller factory; targeted analyzer remained clean. The stall was at real asynchronous file staging inside Flutter fake-async. Added optional `ConversationVideoFileWriter`, preserving the production default `File.writeAsBytes(..., flush: true)` while allowing the test to stage a real file synchronously and deterministically. Regression still checks factory invocation, fallback UI, Save / Open and exactly-once cleanup. Source commit `eb0b29199abd637eb22883a361d2f31f43a25600`; test commit `addc4f947842d626b80ad89ea94fbbb8c8570892`. Local validation pending; no PASS claimed.


## 2026-12-15 — Batch G Desktop Trusted Local stale-binding recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop now distinguishes a lost Trusted Local ComfyUI process binding from an unconfigured Product and invalidates the previous consent after a verified-to-lost transition. Reattachment requires fresh explicit Trusted Local acknowledgement. Developer-reported local validation: focused workflow service/screen suites **37/37 passed**, targeted Flutter analysis **No issues found**, Dart formatter check **4 files / 0 changed**, and repository-root `git diff --check` emitted no diagnostics. The first screen-test attempt failed with `StateError: Bad state: No element`; after restoring that test file from `origin/main`, the focused rerun passed. This is Desktop regression evidence only, not live ComfyUI inference or OS isolation qualification. See `docs/desktop/DESKTOP_TESTING.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-15 — Batch G native ComfyUI Product API validation (DEVELOPER LOCAL PASS)

The focused Backend native ComfyUI Product API suite passed **33/33** tests. Targeted Ruff passed, compileall completed without diagnostics, two files were already formatted, and repository `git diff --check` completed without diagnostics. Pytest emitted one non-failing AnyIO plugin deprecation warning. This accepts the focused Backend API regression slice only; live ComfyUI inference, external process cancellation and universal model-family compatibility remain open. See `docs/backend/BACKEND_TESTING.md`, ADR-144 Product protocol and `docs/history/VALIDATION_LOG.md`.


 
## 2026-12-15 — Batch G Trusted Local ComfyUI binding and detach (DEVELOPER LOCAL VALIDATION PASS)

Backend native Product API validation is accepted: **33/33** focused tests passed; targeted Ruff, compileall, two-file Ruff format check (**2 already formatted**) and repository diff-check passed. Pytest emitted one non-failing AnyIO CallSpec2 deprecation warning. The suite covers verified/lost PID-listener binding, stale reattachment, active-execution rejection, user-owned detach, idempotency and refusal to detach injected/non-user-owned services.

Desktop service/screen validation is recorded as **37/37** tests passed, with targeted Flutter analysis clean, four-file formatter stability (**0 changed**) and repository diff-check clean. The initial screen-test failure and correction remain documented in Validation Log.

Accepted boundary: detach closes only MYAGENT's HTTP client and clears its binding; it does not stop or cancel the user-owned ComfyUI process or prove interruption of inference. Live model-backed inference and universal model-family qualification remain open. Details: ADR-144 Product protocol, Backend/Desktop Testing and Validation Log.

## 2026-12-15 — UVG-09 Driver-owned Provider candidate projection validation

The focused Backend candidate-projection/Provider-registration validation passed: **67/67** unittests, targeted Ruff (**All checks passed**), compileall without diagnostics and repository-root `git diff --check` without diagnostics. The run covered the registry's read-only trusted-Driver candidate projection, CogVideoX pinned metadata matching, registration without package-readiness resolution, unknown video-model blocked registration and ambiguous candidates. The preceding Ruff failure for broad exception handling was corrected by narrowing the matcher exception types and logging the excluded Driver. Correction commit: `90d23913b120651df0f8e38b6b54c04c4e105bdc`. Exact local HEAD SHA was not supplied. This is a narrow UVG-09 increment; family-neutral Provider migration, UVG-10, production Runtime qualification and real model-backed inference remain open. See `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-15 — UVG-09 persisted Driver readiness fallback (DEVELOPER LOCAL VALIDATION PASS)

The persisted-Driver readiness compatibility correction is validated: **80/80** focused Backend tests passed across Provider API, execution registry, CogVideoX and Wan Driver suites; targeted Ruff passed; compileall and repository-root diff-check completed without diagnostics. Validated source HEAD: `f062e3c6f3957f67423f82ce241ee9e107da422d`. An unregistered persisted Driver now remains explicitly identified and receives blocked `VIDEO_DRIVER_NOT_REGISTERED` readiness instead of a family-specific conflict response. This does not yet provide generic Driver-owned readiness, complete UVG-09/10, or qualify production Runtime/model inference. See the UVG-01 roadmap, Video Generation Execution Contract and Validation Log.

## 2026-12-15 — UVG-09 generic readiness invariant validation

Developer-local validation at source HEAD `bbb5eb7a9f70976f1f4dc70023e845004378847b` passed **86/86** focused Backend tests across Provider API, execution registry, CogVideoX and Wan Driver suites. Targeted Ruff passed, compileall completed without errors and repository-root `git diff --check` emitted no diagnostics. The generic readiness registry now rejects contradictory package/runtime/ready states. This does not yet move production Wan/CogVideoX readiness into their Drivers, implement family-neutral generation dispatch, or complete UVG-09/10. Batch G remains open. See `docs/history/VALIDATION_LOG.md` and the UVG-01 roadmap.

## 2026-12-15 — UVG-10 Chat Provider Driver admission guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat no longer treats a null or unrecognized persisted `driver_id` as the legacy Wan Driver. A small policy gate admits only the currently wired Chat execution IDs (Wan, CogVideoX and the separately composed Managed ComfyUI Driver); null/blank IDs return `VIDEO_DRIVER_UNAVAILABLE`, and unknown persisted IDs return `VIDEO_DRIVER_NOT_REGISTERED` before preflight or generation dispatch. The policy has focused unit tests. Source commits: `ea265ce902eb74ffad5ce0fa0556905130c032d6`, `efb3186fe485ab3210d54a3d1434bc6088d12a1e`, `24ca68302da621dd684ce44725805da70249591d`, `9e84d6c77f5a4ffa9792474fd348758d94ba0bbb`. Desktop local test/analyzer validation is pending. This is a fail-closed Chat admission correction, not the family-neutral generation API or full UVG-10 completion.


## 2026-12-16 — Computer Use observation-scope regression validation

The Computer Use observation-scope/admission regression slice is developer-locally validated: **163/163** focused Backend tests passed and targeted Ruff reported **All checks passed!**. Exact local checkout SHA was not supplied; source correction commit: `9f39fc83f4231bddbf5121df13c3cd9db1da7061`. This does not validate live TextEdit typing, OCR end-to-end integration or the separate `MODEL_FILE_UNAVAILABLE` inference path. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-12-16 — Batch G Driver-owned Product Runtime resolution validation

Wan and CogVideoX Product Drivers now own the Runtime-resolution hook consumed by the generic execution registry. The registry validates model-resolution compatibility against the exact Driver descriptor, delegates Runtime resolution to that Driver, and validates returned Driver identity, host target and Runtime-result invariants. The Product API no longer reads the Runtime compatibility resolver directly on these family paths. Developer-local validation at source HEAD `f896da42e8f5402beb711d677f729c16c5e4df2c`: **129/129** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. This does not establish real model-backed inference, production Runtime/model/accelerator qualification, universal compatibility or actual inference cancellation. Remaining Product lifecycle orchestration keeps Batch G open. Details: `docs/history/VALIDATION_LOG.md`, ADR-144 and UVG-01.


## 2026-12-16 — Batch G Registry-owned Product generation lifecycle validation

The managed Wan and CogVideoX paths now use the generic registry lifecycle entry point to sequence Driver-owned request construction, registered execution and Driver-owned Product finalization. Developer-reported local validation at source HEAD `53791a3ec44bf969c019b057ccfe66d5df91d516`: **129/129** focused Backend tests passed; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. Expected negative-path validation logs did not fail the suite.

API preflight identity resolution, progress/disconnect monitoring, Wan transcoding and transient-asset registration remain API responsibilities; Native ComfyUI remains separate. This is not real model-backed inference or production Runtime/model/accelerator qualification, and does not establish universal compatibility or underlying inference cancellation. Batch G remains open. Details: ADR-144, UVG-01 and `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Batch G Product request-task lifecycle validation

The application now composes `VideoGenerationProductService` for managed Product request-task disconnect polling and cancellation/reaping. Wan/CogVideoX request tasks and Wan transcoding use this boundary; the existing HTTP 499 cancellation response is preserved. Native ComfyUI remains on its independent lifecycle path. Developer-reported local validation: **102 passed, 1 non-failing AnyIO deprecation warning, 34 subtests passed**; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. Full command and scope are recorded in `docs/history/VALIDATION_LOG.md`.

The service cancels MYAGENT's awaited Driver/client coroutine only; it does not establish remote Runtime or external inference-process termination. The remaining API callback inversion and Product orchestration ownership gap keep Batch G open. Real model-backed inference and production Runtime/model/accelerator qualification remain unverified.


## 2026-12-16 — CU-J.3 validation status

The focused visual-target-resolution/native-input regression suite has developer-reported **47 passing tests** (7 subtests), and targeted Python compileall, Swift typecheck and repository diff-check completed without diagnostics at local HEAD `9e91cd113114f0d8fe62fa9dd474e1f44b2171a9`. Ruff reported one Python 3.10 compatibility annotation inconsistency (UP017); a test-only consistency fix is committed separately and requires rerun. CU-J.3 remains partial pending post-fix local validation and live macOS Retina/multi-display acceptance. See `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md` and `docs/history/VALIDATION_LOG.md`.


### Current implementation checkpoint — Batch G (2026-12-16)

- Managed Wan and CogVideoX dedicated API paths dispatch Product execution through `VideoGenerationProductService.execute_generation`; API handlers no longer invoke the execution registry's Product dispatch method directly.
- API preflight, progress/disconnect handling, Wan transcoding and transient asset registration remain API-owned. Native ComfyUI remains a separate path.
- Developer-reported local validation at source HEAD `b6080f83a5679de3f82f259dceb5a75ea5147b1e`: **104 passed, 34 subtests passed**; Ruff, compileall and `git diff --check` passed. One non-failing AnyIO deprecation warning.
- **Still open:** callback inversion in generic `POST /generate/driver` composition. Batch G is not complete; no real model-backed inference, external inference-process cancellation or universal compatibility is claimed.


## 2026-12-16 — CU-J.3 geometry-hardening validation checkpoint

Developer-reported local validation at HEAD `bab46b258669573fba1ba82820fc864bc18211bf`: focused resolver/native-input pytest **47 passed, 11 subtests passed** with one non-failing AnyIO/Pytest deprecation warning; scoped Ruff passed; targeted Python compileall, Swift typecheck and repository-root `git diff --check` completed without diagnostics. This confirms the focused local regression/static-validation slice only. Live macOS Retina/multi-display coordinate-dispatch and full Desktop↔Backend acceptance remain unverified; CU-J.3 remains **PARTIAL**.


### Current implementation checkpoint — Batch G (2026-12-16, generic Product dispatch)

- Generic `POST /generate/driver` now delegates registered Product dispatch to `VideoGenerationProductService.execute_registered_product`; service-side binding validation and focused regression tests were added.
- Managed Wan/CogVideoX dedicated paths continue to use `VideoGenerationProductService.execute_generation`. Native ComfyUI remains a separate path.
- Developer-reported local validation at source HEAD `26ed0eaabdcf2cf0be9a32bc252345fed8e1fe03`: **106 passed, 34 subtests passed**, one non-failing AnyIO deprecation warning; Ruff, targeted compileall and repository-root `git diff --check` passed. Full command and scope are recorded in `docs/history/VALIDATION_LOG.md`.
- **Still open:** callback inversion in `main.py` / `VideoGenerationExecutionComposition` and full application-level Product orchestration ownership. Batch G is not complete; no real model-backed inference, external inference-process cancellation or universal compatibility is claimed.

## 2026-12-16 — Batch G focused Product registration validation

Developer-local focused validation at source HEAD `ff1d7174944efecafe41209c073384b894175c41` passed: **106 passed, 34 subtests passed, 1 non-failing AnyIO deprecation warning**. Ruff, targeted compileall and repository-root `git diff --check` passed. The generic CogVideoX Product regression now registers its orchestrator through `VideoGenerationProductService`, consistent with the Wan fixture.

Batch G / ADR-144 remains open. Generic callback inversion and full application-level Product orchestration ownership migration remain outstanding. This focused validation does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of an underlying inference process, or universal compatibility. Native ComfyUI remains separate from the managed Wan/CogVideoX Product path.



## 2026-12-16 — CU-J.4 focused validation checkpoint

- **Confirmed local result:** at developer-reported HEAD `05a98536f13f3b6df1f0634fe56674313ea5ff4b`, scoped Ruff passed all eight files; focused pytest reported **99 passed, 7 subtests passed**, with one non-failing AnyIO pytest-plugin deprecation warning; `git diff --check` was clean.
- **Scope boundary:** CU-J.4 remains **PARTIAL** until live macOS/TCC action acceptance and full Desktop↔Backend end-to-end validation are completed. The focused result does not imply host-level acceptance.


## 2026-12-16 — Batch G validation follow-up

Developer-reported rerun of the focused Product/API pytest, Ruff, compileall and repository-root diff-check found a syntax error in `video_generation_product_orchestration.py`: an orphaned `try:` in `_default_await_task` after removing a redundant exception handler. Pytest collection did not complete; Ruff and compileall reported the same defect. The orphaned `try:` has now been removed on `main`. This correction is not locally validated yet; rerun the exact focused commands against current HEAD before claiming PASS. See `docs/history/VALIDATION_LOG.md`.


### Batch G validation follow-up — 2026-12-16

- Developer-reported focused Product/API pytest against source HEAD `297b9c002527783cef858faed52d3533d0761835`: **75 passed, 34 subtests passed**, one non-failing AnyIO deprecation warning.
- Targeted compileall and repository-root `git diff --check` completed without diagnostics.
- Scoped Ruff identified one unused import (`VideoGenerationClientDisconnected`) in Product orchestration. The import has been removed in a follow-up commit; post-fix Ruff rerun is still required.
- This is not a full validation PASS. Batch G / ADR-144 remains PARTIAL; no live model-backed inference, production Runtime qualification, external inference-process cancellation or universal compatibility is claimed.


### Batch G — Product orchestration/API focused validation PASS (2026-12-16)

- Developer-confirmed local HEAD: `69a4aac790288f789974a7ebe85524fc4e48644c`.
- Focused pytest: **75 passed, 34 subtests passed** in 2.82s.
- Scoped Ruff: **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics.
- One non-failing AnyIO pytest-plugin deprecation warning remains (`CallSpec2` renamed to `CallSpec`).
- This closes the focused Product orchestration/API regression gate only. Batch G / ADR-144 remains PARTIAL pending the wider architecture, runtime and integration acceptance; no real model-backed inference, production Runtime/model/accelerator qualification, underlying inference-process cancellation or universal compatibility is claimed.



## 2026-12-16 — Batch G legacy route Driver-binding guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Legacy Wan/CogVideoX generation adapters now reject a persisted Provider whose non-null `driver_id` differs from the compatibility route's selected Driver. The check runs before Product executor dispatch and returns `VIDEO_PROVIDER_DRIVER_CHANGED`; legacy null-Driver Providers remain supported on explicitly family-scoped routes. Added a focused API regression proving dispatch is not invoked after Driver drift. Commits: `5fe58d96f5a35febd2e042125a45d2c513159ed6`, `0a31b9460cad81ac47ea90ede8a37e8225dc2a2c`. Local validation is pending; Batch G remains PARTIAL. See ADR-144 and `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Batch G focused Product parameter-boundary validation

Developer-local validation at exact HEAD `e6372833076da3bac39b2f88d07a48a48bce3017` passed: focused Product service/API/execution-contract/Wan/CogVideoX pytest **127 passed, 34 subtests passed**, with one non-failing AnyIO pytest deprecation warning; scoped Ruff reported **All checks passed!**; targeted compileall and repository-root `git diff --check` emitted no diagnostics. This accepts the named regression slice only. Real model-backed inference, production Runtime/model/accelerator qualification, external process cancellation and universal compatibility remain unproven; Batch G remains PARTIAL. See `docs/history/VALIDATION_LOG.md`, ADR-144 and UVG-01.


## 2026-12-16 — Developer-local verification follow-up (pytest PASS; Ruff fix pending rerun)

Developer-reported validation at exact HEAD `f285e94106945fcababbd03a55e8864508e8e119`: focused pytest **128 passed, 34 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. Ruff found one `I001` import-order issue in `video_generation_product_orchestration.py`. That import-only correction was committed as `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`. Ruff has not yet been rerun at the corrected HEAD, so lint acceptance remains PENDING. This does not change the scoped pytest result and does not complete Batch G.


### Latest repository checkpoint — 2026-12-16

Batch G's explicit Product request-capability slice has its targeted Ruff follow-up closed: the developer reran the scoped check after pulling `main` and reported `All checks passed!`. The local checkout SHA was not supplied. The earlier 128-test focused pytest result, compileall and diff-check remain recorded against their reported pre-import-correction checkout, not the later lint rerun. Batch G / ADR-144 remains PARTIAL; this does not establish real model-backed inference, production Runtime/hardware qualification, external process cancellation or universal compatibility. Detailed evidence: `docs/history/VALIDATION_LOG.md`.


### Latest Batch G implementation checkpoint — Product dependency bundle fail-fast

The managed Product request context now requires an application-composed VideoGenerationProductDependencies bundle. Its seven infrastructure adapters are validated as callable at construction, and the API request-context factory requires the bundle explicitly. Regression tests cover missing/untyped dependencies and each invalid adapter slot. Source/test commits: 3df3d6dc7b73b511aa5cf4bde0a1fa456135c4b9, 9ce14f49e0c3656d1383750258982cb897d3eb15, 71d928b86ebe0c2e05165837b70c52da9c2fa787, 58e7fa025f5ce8939bed757198c152de9c29a44a, 691ff8ff8fa82a6c82cea371bb5bf344d9597639. Local pytest/Ruff/compileall/diff-check are pending; no PASS is claimed. Batch G / ADR-144 remains PARTIAL. Native ComfyUI and existing lifecycle semantics are unchanged.


### Latest Batch G local validation — 2026-12-16

Developer-reported focused validation after the Product dependency-bundle Ruff correction: **95 passed, 43 subtests passed** across Product service, Video API, Wan Driver and CogVideoX Driver tests; scoped Ruff reported **All checks passed!**; targeted compileall completed without diagnostics. One non-failing AnyIO deprecation warning remains (`CallSpec2` renamed to `CallSpec`). The supplied output omitted the local `git rev-parse HEAD` and did not report `git diff --check`; do not assign an unverified SHA or claim diff-check success. Remote `main` includes the style correction at `02de0780e71703c75c2f2b4beba1e01fd1e98a8d`. Batch G / ADR-144 remains PARTIAL; real model-backed inference, production Runtime/hardware qualification, external inference-process cancellation and universal compatibility remain open.


## 2026-12-16 — Batch G Product progress admission focused local validation PASS

Developer-reported local validation at `main` HEAD `5c3006ffb9ee509ecc600200336d139d103344f6` (after the test-only SIM117 correction): scoped Ruff **passed**; focused Product service/API pytest **85 passed, 51 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted Product service/orchestration `compileall` emitted no diagnostics; `git diff --check` emitted no diagnostics. This validates the focused progress-admission/service/API slice at this exact revision. It does not qualify full Batch G, Desktop Chat integration, real model inference, production Runtime/model/accelerator behavior or underlying process cancellation. Batch G remains **PARTIAL**.


## 2026-12-16 — Batch G Managed ComfyUI Product lifecycle service integration (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The managed `POST /generate/comfyui` adapter now uses the application-owned `VideoGenerationProductService` for bounded progress reservation and disconnect-aware execution-task waiting. It no longer prunes/evicts progress records locally (which could discard active work), and it maps typed duplicate/capacity reservation failures to their existing HTTP status/code contract. Disconnect cancellation is delegated to the shared task lifecycle service and retains HTTP 499 behavior. Added API regressions proving duplicate active Request IDs remain untouched and a full set of 64 active records is not evicted. The scope is the catalogued Managed ComfyUI Driver endpoint only; the user-owned Native ComfyUI workflow path and its detach semantics are unchanged. Output provenance validation and transient asset publication remain in the API adapter in this increment.

Implementation/test commit: `d3c017a907c4cba0f24d3cc17f1f72cd75b5c93c`. Local pytest, Ruff, targeted compileall and repository-root `git diff --check` have not yet been run for this revision. No validation PASS is claimed. This does not prove remote Runtime or external inference-process termination; Batch G remains PARTIAL.


## 2026-12-16 — Batch G Managed ComfyUI lifecycle validation checkpoint

Developer-confirmed local checkout at `7a522cc1a9c62ba315c72db50db9c979d563425e`: focused Managed ComfyUI/Product/API pytest **93 passed, 51 subtests passed**; scoped Ruff **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. The Managed ComfyUI lifecycle integration is locally validated at this exact revision. Batch G / ADR-144 remains **PARTIAL**: output provenance/finalization and transient asset lifecycle ownership, external inference-process cancellation, Desktop Chat acceptance, real model inference, production Runtime/hardware qualification and universal compatibility remain open. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Batch G Managed ComfyUI Driver-owned output finalization

The catalogued Managed ComfyUI Driver now owns the bounded Product result projection and output provenance checks through the existing registry finalization contract. The registry revalidates the exact registered Driver identity and request/result provenance. The API consumes the finalized result and still owns request-scoped transient Chat asset publication and HTTP mapping. Source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local validation is pending. Batch G remains PARTIAL; transient asset lifecycle ownership, external process cancellation qualification, Desktop Chat acceptance, real model inference and production Runtime/hardware qualification remain open.


## 2026-12-16 — Batch G Product-owned transient video publication

`VideoGenerationProductService.publish_transient_video` now owns transient asset publication for the managed Wan, CogVideoX and ComfyUI paths. If the client disconnects (or the delivery check fails/cancels) after registration, the asset is released instead of holding the bounded quota until TTL; the request is reported as 499 `VIDEO_GENERATION_CANCELLED`. Native ComfyUI is unchanged.

Validation (cloud Linux container, Python 3.13, not the developer macOS): video-related pytest slice **319 passed, 1 skipped, 93 subtests passed**; scoped Ruff, compileall of `agent`/`api` and `git diff --check` clean. No real model inference or production Runtime/hardware qualification; Batch G remains **PARTIAL**.

## 2026-12-17 — Batch H focused observability/finalization validation PASS

The bounded observer composition, measured Driver progress and Driver Product-finalization telemetry passed focused developer-local validation: 62 tests passed; scoped Ruff check passed; final format check reports three files already formatted; targeted compileall and repository-root diff-check completed without diagnostics. Final reported local HEAD: `df6488b39cee8a38e594fc4e8fbb990c252c4e0d`. This does not close Batch H; decoded-frame inspection, transient asset lifecycle, external process cancellation and model/family qualification remain open.



## 2026-12-17 — Batch H strict output-inspection schema validation

- Local checkout fast-forwarded to `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **All checks passed** at `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff format --check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **2 files already formatted** at the same HEAD.
- Focused pytest was run immediately before the formatter-only test-layout commits: **23 passed, 5 subtests passed**, with one non-failing AnyIO deprecation warning, at parent `a81edc7400598f62196bfd537455aec2642f9f60`. The subsequent commits `891adb1da83dd385b980d343d8c271a2cfba61c8` and `2d7072317f66eef95cf1eb7fe3941dd8a158192c` only adjusted test formatting; pytest was not rerun at the final HEAD.
- Earlier at `a81edc7400598f62196bfd537455aec2642f9f60`, targeted compileall and repository-root `git diff --check` completed without diagnostics; the later commits only changed test formatting.
- Acceptance: strict `driver_output_inspected` projection and its focused regression tests are accepted for this validation slice. Batch H / ADR-144 remains **PARTIAL**; this does not establish real model inference, output quality, or universal model-family qualification.


## 2026-12-17 — Batch H Product request-task repeated-cancellation cleanup validation

- Developer-local checkout: `d321d2baa6826b3e55715684a52a5bdce22bc824`.
- Focused suite `python -m pytest -q tests/test_video_generation_product_service.py`: **32 passed, 19 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.
- Scoped `ruff check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **All checks passed**.
- Scoped `ruff format --check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **2 files already formatted**.
- `python -m compileall -q agent/inference/video_generation_product_service.py`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.
- The shell was already in `backend/`; the attempted nested `cd backend` therefore returned “No such file or directory”. The pytest and scoped Python/Ruff commands nevertheless ran from the correct `backend/` directory, and the final `cd ..` returned to repository root for `git diff --check`.
- Acceptance: request-task cleanup regression, including repeated cancellation of the waiter while the child task is handling cancellation, is **locally validated PASS**. Cancellation still only guarantees cancellation/reaping of the awaited Python task; it does not prove remote Runtime, external process, or accelerator-kernel termination. Batch H / ADR-144 remains **PARTIAL**.


### Batch H Reliability — strict Driver output-finalization telemetry (2026-12-17)

The `driver_output_finalized` event contract now requires correlated Driver identity and measured duration for terminal outcomes. Success contains exactly the bounded output metadata projection (`output_bytes`, `frame_count`, `width`, `height`, `fps`); failure contains only a stable reason code. Regression tests cover missing correlation/duration and malformed success/failure projections. Source/test commits: `5f9d2708e591258795336a8fd0d60696fc62ff13`, `35ba2b5b9be66888932b782a7ce6371b7b7ee0a1`; formatter-only commit: `037e5e54f03a7db7aaa9b76c10cfd943dc92cfb5`. Developer-local focused validation after formatting: 65 passed, 23 subtests passed; Ruff, targeted compileall and diff-check passed, with one non-failing AnyIO deprecation warning. The validation output did not include the exact local HEAD, so no SHA-at-validation claim is made. Batch H remains PARTIAL; no real model inference or universal family qualification is claimed.


## 2026-12-18 — ComfyUI bundled runtime / ADR-144 integration scope registered

The contract `myagent.comfyui-bundled-runtime-installation.v1` now includes Batch CUI-6 (CUI-601–CUI-607) to connect the future MYAGENT-managed offline ComfyUI Base Runtime with the existing Universal Video Driver architecture (ADR-144), the ComfyUI-specific image/video integration source, and the Managed Workflow/Node and ADR-147 ownership boundaries. Required work includes immutable Runtime identity projection in the existing Managed Runtime Registry, production Runtime Resolver wiring, reuse of the existing Driver Registry, actual Application Composition Root registration, separate Runtime/process/API/model/workflow/node readiness, end-to-end integration tests and preservation of user-owned environments. Source presence is not production wiring or capability readiness. Existing ComfyUI video/host/runtime security blockers remain fail-closed; CUI-6 does not claim image/video readiness. The new tasks are registered, not implemented or locally validated. Contract update commit: `6b0c263cb696e663210909c423f2d5ff6cc07260`.


## 2026-12-18 — CUI-104 dependency closure re-audit (BLOCKED)

Re-audited the pinned upstream ComfyUI `0.46.4` source (`4fcb66254e833ef1f22a81f8bcdd033b57579618`) against current `main` HEAD `98f5a37ee0c43d6da1b027936531f0f5a1b5fca0`. Upstream declares only `requires-python >=3.10`; its Pylint `py-version=3.12` is lint configuration, not a Runtime support declaration. `requirements.txt` mixes exact pins, ranges and unpinned packages including Torch/Torchvision, and is not a transitive lock or target-specific wheel closure. `manager_requirements.txt` separately lists ComfyUI Manager and must not be silently folded into the Base Runtime. The pinned source declares GPL-3.0; dependency license/SBOM review remains outstanding. No official target or CPython ABI is selected, so no honest target-specific Torch/accelerator wheel closure can yet be built. CUI-104 remains BLOCKED pending explicit initial target/hardware selection and reproducible target build, offline install, wheel hashes and SBOM. No code/tests changed and no local validation is claimed. Details: `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` section 9. Audit report commit: `c2bdecba82592aef943f0a06b5cde9ca40095ba0`; contract gate commit: `226241fb0ee0d00ec09e903927cca8f3a63c2e3b`.


## 2026-12-18 — ComfyUI initial bundled-runtime target selected

Product decision: the initial Managed Bundled ComfyUI Runtime target is macOS 15+ on Apple Silicon (ARM64). CPython 3.13 is now the first ABI candidate, with CPython 3.12 retained as a comparison/fallback candidate. Current ComfyUI installation guidance describes 3.13 as very well supported and 3.12 as fallback; selected key dependencies have preliminary compatible/universal wheel evidence. Neither ABI is locked until the complete pinned-source dependency closure is resolved and validated on target. This is a product target decision, not a claim of upstream support or minimum Apple Silicon hardware qualification. CUI-104 remains BLOCKED pending reproducible target build, complete transitive wheelhouse and hashes, MPS qualification, SBOM/license review, and network-disabled install/probe. Native/User-Owned ComfyUI environments remain outside Managed Runtime ownership. See docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md section 10 and the normative installation contract.


## 2026-12-18 — CUI-104 wheel metadata audit checkpoint

The initial Managed Bundled ComfyUI Runtime target remains macOS 15+ / Apple Silicon (ARM64). The first ABI candidate is CPython 3.13; CPython 3.12 is retained for comparison. This corrects the earlier overstatement that current ComfyUI docs recommend Python 3.12: current docs say 3.13 is very well supported and 3.12 is a fallback. Public metadata shows compatible/universal wheels for selected key dependencies, but no full resolver run, target lock, wheelhouse, SBOM, offline installation or MPS validation has been produced. CUI-104 remains BLOCKED. See audit report section 11.


## 2026-12-18 — CUI-104 Diffusers wheelhouse reuse audit

Inspected the current Diffusers macOS wheelhouse builder, contract and supply-chain audit implementation on main. The builder is explicitly CPython 3.14.6+/macOS ARM64 and uses Diffusers-specific roots and cp314 schemas; its contract and audit validator are similarly specialized. Direct reuse for ComfyUI's CPython 3.13 first ABI candidate is rejected. Generic techniques (target-host resolver, binary-only wheels, hash and metadata verification, deterministic inventory/archive, SPDX and Mach-O review) may inform a separate ComfyUI implementation only after its own contract is defined. No ComfyUI resolver, wheelhouse, lockfile, SBOM, installation or local validation was performed. CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL. See docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md section 12.

## 2026-12-18 — ComfyUI CUI-104 pinned-source Python/PyTorch/MPS audit

The exact pinned ComfyUI 0.46.4 README (commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`) confirms CPython 3.13 as very well supported and 3.12 as fallback; the current System Requirements page conflicts by recommending 3.12 and warning about some 3.13 Custom Nodes, so user-owned node compatibility remains separate. Critically, the pinned README's Apple Silicon instructions recommend PyTorch nightly. Therefore PyPI torch 2.15.0 wheel availability is not evidence that stable 2.15.0 is the ComfyUI-approved Apple Silicon build. Stable vs nightly must be compared with immutable artifact identity/provenance and real startup/MPS tests. PyTorch 2.15 MPS requires macOS 15+, but virtualized macOS runners may not expose a compatible Apple GPU; MPS qualification requires physical Apple Silicon. Audit report section 13 and installation contract were updated. No resolver, wheelhouse, lockfile, SBOM, offline install or physical-device probe was produced; CUI-104 remains BLOCKED.

## 2026-12-18 — CUI-104 target-host resolver implementation checkpoint

A ComfyUI-specific target-host resolution evidence collector is now present at `backend/scripts/resolve_comfyui_macos_dependencies.py`, with focused tests at `backend/tests/test_resolve_comfyui_macos_dependencies.py`. It validates macOS 15+ ARM64 and CPython 3.12/3.13, the pinned ComfyUI source commit and requirements SHA-256, resolves only the 28 Core roots using an explicit stable-PyPI dry-run/binary-only profile, and rejects nightly pending approved macOS source/provenance. This is exploratory resolution evidence only: no wheel bytes, independent closure audit, lock, SBOM, offline install, MPS probe, signing, or Runtime readiness is established. Local validation and actual target-host execution are pending. See `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` section 17 and `docs/history/VALIDATION_LOG.md`.

## 2026-12-18 — Developer validation feedback

The developer ran the focused ComfyUI resolver tests at the initial implementation SHA: 10 passed (one third-party anyio deprecation warning). Ruff check found five lint issues and Ruff format reported both files unformatted; the issues were corrected directly on main through commits fe53a916beda4aed31ca77e467b02484a9612611, 6e2f4c4256b53968fa59caad5c37ed7b51c6f8a9, 8829e4568741d5e0990c02faebd219f9c980d31c, and bde54c8be13e5a1bfdcfdbc13f467dd2159e4c1e. Developer rerun is pending; only the 10-test result at the old SHA is confirmed.


## 2026-12-18 — CUI-104 resolver test import-order follow-up

At developer-reported HEAD `bf24375299b67c55c4c3c0a672af6f819edcc781`, focused tests passed (10), Ruff format passed, and compileall/diff-check had no diagnostics; Ruff identified one remaining import-order finding (`I001`). That test-only import correction is committed as `d04294f566cfc12096b6e23b206bbfbb5abcb372`. Rerun at the new HEAD is pending. Do not claim lint acceptance until the corrected SHA is validated locally. Dependency resolution on physical macOS 15+ ARM64 remains the next substantive CUI-104 step.


## 2026-12-18 — Resolver import-order follow-up

The developer reran at `77710b59bc18962cc337c7b2682f0e81de0c1d74`: 10 tests passed; Ruff format, compileall and diff-check passed; Ruff still found `I001` in the test imports. A second ordering adjustment is committed as `82c6cd7f1dffc2de3077f2b0cf75bd88b36cf25a`. Rerun at the new HEAD is required before lint acceptance.

- CUI-104 resolver lint follow-up: developer rerun at `a241c9fe74e843e676ce4690c5295162a77e7b3b` had 10 tests passing and format/compileall/diff-check clean, but Ruff `I001` remained. Import order corrected on main in `8dca3b29b174f83a82b3cc6921fee0020ebe355e`; corrected-HEAD rerun pending. CUI-104 remains BLOCKED / IN PROGRESS.


Latest CUI-104 resolver check: developer validation at `3b6a5914fdee2a578d6397a38257806f9610f6e5` reported 10 focused tests passed, Ruff format passed, and compileall/diff-check without diagnostics; Ruff still found one `I001`. Import grouping was adjusted in `24e2cd167b3fc0336c85a755c961399afa0584d4`; local revalidation is pending. CUI-104 remains BLOCKED / IN PROGRESS.


CUI-104 resolver: the latest developer run at `d48f439893c4ddafa0bc4f8da5e39436258ea59e` had 10 tests passing, format/compileall/diff-check clean, and one Ruff `I001`. Standard-library import grouping was adjusted in `afed948126efd7d3b27fc7074632b634c4e72cde`; revalidation is pending. CUI-104 remains BLOCKED / IN PROGRESS.

### CUI-104 resolver lint checkpoint (2026-12-18)

Ruff's exact I001 diff was applied to the resolver test file in commit `16a4f5f11f3208299565132a6745371a9214a3d4`. The corrected HEAD still requires developer Ruff rerun; CUI-104 remains BLOCKED / IN PROGRESS.

### CUI-104 resolver validation checkpoint (2026-12-18)

Developer confirmed focused local validation at `0b18374875203026778ee1670321867a34a86025`: Ruff check/format passed, 10 tests passed (one non-failing AnyIO deprecation warning), compileall and repository-root diff-check had no diagnostics. Target-host dependency closure, wheelhouse, SBOM, offline installation and MPS qualification remain outstanding; CUI-104 remains BLOCKED / IN PROGRESS.

### CUI-104 dual-ABI resolution evidence (2026-12-18)

Developer supplied successful physical macOS ARM64 stable-PyPI resolver runs for CPython 3.12.16 and 3.13.18 against pinned ComfyUI 0.46.4. Both resolved the same 87 distributions, versions and Requires-Dist metadata; 16 wheel filenames and SHA-256 values differ as expected for ABI-specific artifacts. Key selected versions include torch 2.16.0 and torchvision 0.29.2. Keep CPython 3.13 as primary candidate and 3.12 as fallback/comparison, not a final ABI lock. The pinned Apple-Silicon README recommends PyTorch nightly; stable-vs-nightly provenance and an approved immutable source remain unresolved. No wheel-byte verification, complete lock/wheelhouse, SBOM, offline installation, ComfyUI startup/API probe or MPS qualification is established. CUI-104 remains BLOCKED / IN PROGRESS.


## 2026-12-18 — ComfyUI CUI-1 dual-ABI target resolution checkpoint

Developer-reported physical macOS 27.2.1 / Apple Silicon ARM64 resolver runs succeeded for CPython 3.13.18 and 3.12.16. Both stable-PyPI reports contain 87 distributions with identical package sets, versions and Requires-Dist metadata; 16 wheel filenames and SHA-256 values differ by ABI. CPython 3.13 remains the first ABI candidate and 3.12 the comparison/fallback candidate, not a final lock.

This is target-host metadata-resolution evidence only. Wheel bytes and hashes have not been verified, and no independent dependency closure, lock, wheelhouse, SBOM/license audit, offline install, ComfyUI startup/API or MPS qualification has been completed. Stable torch 2.16.0 remains unresolved against the pinned Apple-Silicon nightly recommendation. CUI-104 remains BLOCKED / IN PROGRESS; therefore CUI-1 remains PARTIAL. See the CUI-1 audit report section 21, installation contract section 14 and validation log.


## 2026-12-18 — ComfyUI CUI-104 metadata dependency-closure auditor checkpoint

Added a ComfyUI-specific post-resolution auditor and regression tests. The auditor binds the evidence to the exact pinned source and 28 roots, target ABI, marker environment and wheel tags; it independently checks PEP 508 dependency edges, extras propagation, versions and graph reachability. This is metadata-only: no wheel bytes are downloaded or verified, no lockfile/wheelhouse/SBOM is produced, and no installability or publisher identity is established. The new tests have not been run locally and no PASS is claimed. CUI-104 remains BLOCKED / IN PROGRESS; CUI-1 remains PARTIAL. See audit section 22 and contract section 15.


### ComfyUI CUI-104 audit target-binding hardening

The metadata closure auditor now binds exact CPython SOABI and packaging version and rejects malformed resolver sections or ABI substitution. Added regressions remain unexecuted locally; CUI-104 remains BLOCKED.


## 2026-12-18 — ComfyUI CUI-104 local validation correction

Developer's initial Python 3.14.6 run reported 5 failed / 7 passed because synthetic root fixtures used version 1.0 despite exact/minimum pinned requirements. Fixtures now derive compliant versions; Ruff import ordering and formatting were also corrected. No post-fix run has been supplied, so no PASS is claimed. CUI-104 remains BLOCKED. See audit section 23 and contract section 16.


## 2026-12-18 — ComfyUI CUI-104 dual-ABI marker diagnostic resolved

Developer inspected the exact Requires-Dist metadata for aiohttp==3.14.5, aiosignal==1.4.0, and httpx2==2.18.1. Each typing-extensions dependency is guarded by python_version < "3.13"; the marker evaluates true on CPython 3.12.16 and false on CPython 3.13.18. The three edges found only in the CPython 3.12 graph are therefore expected PEP 508 environment-marker behavior, not a dependency-closure discrepancy. The metadata closure sub-gate remains PASS for both ABI candidates. No artifact-level or runtime qualification is implied: wheel-byte verification, canonical lock/wheelhouse, SBOM/license, offline installation, startup/API, MPS, approved PyTorch source/provenance and publisher trust remain outstanding. CUI-104 remains BLOCKED and CUI-1 remains PARTIAL.


## 2026-12-18 — ComfyUI CUI-104 wheel acquisition implementation

Added a ComfyUI-specific, consent-gated wheel acquisition implementation and focused regression tests. The acquirer reruns the exact metadata closure audit on the target host, cross-checks each resolver artifact against the exact PyPI release record, obtains bounded file sizes, downloads inert wheel bytes into private staging, verifies actual byte lengths and SHA-256, and atomically publishes a verification manifest. It never extracts, imports, installs or executes a package. PyPI metadata hash matching is not publisher authentication; installable remains false.

The new code and tests are pending developer-local validation. No PASS or real wheelhouse artifact is claimed. CUI-104 remains BLOCKED and CUI-1 remains PARTIAL; canonical lock/wheelhouse release bundle, SBOM/license, offline installation, startup/API, MPS, PyTorch provenance and publisher trust remain open.

## Desktop Dart parser repair — 2026-12-19 (validation pending)

Repaired malformed ComfyUI offline-install SHA-256 validation and ComfyUI/Diffusers offline-review method boundaries in `desktop/lib/services/native_inference_service.dart`. The supplied macOS build log showed a broad Dart parser/type-resolution cascade; these syntax defects were repaired at their source. Developer-local Flutter analyze, Desktop tests and macOS build remain unexecuted. No PASS is claimed; verify on the developer Mac.

## Desktop runtime service duplicate cleanup — 2026-12-19 (validation pending)

Removed repeated runtime-service method blocks from `desktop/lib/services/native_inference_service.dart`, retained one declaration per method, and repaired the truncated ComfyUI/Diffusers review and SHA-256 validation boundaries. A structural source scan is clean for duplicate static methods and malformed raw-regex boundaries. Flutter analysis, Desktop tests and the macOS build still require execution on the developer Mac; no PASS is claimed.

## Latest Desktop validation follow-up
The developer-reported analyzer output identified a missing shared SHA-256 pattern and an undefined managed-runtime inventory refresh call. Both source defects have been patched on `main`. Local Flutter analyzer, test, and macOS build validation remain pending and must be performed on the developer Mac; do not treat GitHub CI as a substitute.

## 2026-12-19 — ComfyUI official upstream resolver correction (VALIDATION PENDING)

The direct offline downloader was still resolving the legacy `comfyanonymous/ComfyUI` API endpoint although the official repository had moved to `Comfy-Org/ComfyUI`. Updated the Commits API, codeload source URL, bundle manifest identity and install-side expected repository through one shared constant. Added regression coverage for the canonical repository/API and updated the install fixture. Commits: `437c0110ff2b027c9fa84f74d24b605bf2bc3618` and `829bcbd6c7a41408ddd39bbba5db70f9ca57d663`. No local tests, Ruff, compileall or live acquisition/install have been run for this change; no PASS is claimed. This only repairs upstream resolution; dependency closure, licensing/SBOM, offline installation, startup and MPS gates remain open. CUI-104 remains BLOCKED.

## 2026-12-19 — ComfyUI direct-upstream lint cleanup and local evidence

Developer-local focused tests after the upstream-owner correction: **6 passed**; `compileall` completed without output. Ruff found four cleanup items, now corrected in `f8edb344d56afa106074ca66613765c49f87eef9` and `ede1dc15946264bd455bead7dd35e77972f78b84`. Ruff must be rerun after pulling. The developer venv is CPython 3.14.6, whereas the ComfyUI direct acquisition helper intentionally gates on CPython 3.13; do not conflate the Backend venv with the ComfyUI managed runtime ABI. CUI-104 remains BLOCKED pending ABI/dependency closure, offline install and physical Apple Silicon MPS qualification.


## ComfyUI direct-upstream validation update — 2026-12-19

Developer-local focused tests: 6 passed; compileall completed successfully; Ruff identified one remaining import-order issue, now corrected on main. Ruff must be rerun after pulling the latest commit. This is not runtime qualification: local Python 3.14.6 differs from the ComfyUI path's CPython 3.13 gate, and real acquisition/offline installation/startup/MPS remain unverified. CUI-104 remains BLOCKED.


## ComfyUI focused validation result — 2026-12-19

Developer pulled `main` through `03a26918ffae39d92ae95f3e9c00d67e9cb792aa` and confirmed Ruff clean, focused tests **6 passed**, and compileall success. One non-failing AnyIO/pytest deprecation warning remains. This is source-level focused validation only; CPython 3.13 target acquisition/install, full offline dependency bundle, startup and MPS remain unverified. CUI-104 remains BLOCKED.

## 2026-12-19 — ComfyUI acquisition progress delivery (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The direct official-source acquisition now runs as a durable `RuntimeInstallOperationManager` operation. The authenticated acquire endpoint returns HTTP 202 and an opaque operation ID; Desktop polls the existing operation status endpoint and can request cooperative cancellation. Backend progress events use the existing bounded stage/completed/total projection. The source ZIP phase reports byte counts and a percentage when the upstream response supplies a valid Content-Length. The dependency phase reports bounded pip-output activity but deliberately keeps an indeterminate progress bar because pip does not expose a reliable total transfer size through the current non-TTY subprocess path. No dependency percentage is fabricated.

After successful completion, Desktop requests a dedicated result endpoint. Backend re-resolves the bundle path from its managed storage root and verifies its file type, declared size and SHA-256 before returning the local path to the authenticated Desktop. The operation snapshot itself does not expose local paths. Cancellation is checked while streaming source bytes and while pip is running; the pip child is terminated with a bounded kill fallback.

Source commits: e9265b1dae4741dc29221c37c7cb7752403b724e, 61d3eb35e880edecc515c547bf92f681fb4802f7, b7d762cc3f7b6bc3c9ac22314df400b114cc8601, f7f7918fa38cdccefa3ca9626d9adbec4a5a0b26, 83ec68a94c982081d0174b7b882dce41785bdb53, 51b2463c4179c0c2314ec14eaefb24e1abc03f07. Current implementation revision: 51b2463c4179c0c2314ec14eaefb24e1abc03f07.

No developer-local tests, Ruff, Dart format, Flutter tests/analyzer, compileall or live acquisition have been run for this increment. Validation is pending. This progress UI does not establish complete dependency closure, publisher authentication, successful offline installation, ComfyUI startup/API readiness or MPS qualification. CUI-104 remains BLOCKED and CUI-1 remains PARTIAL.



## 2026-12-19 — ComfyUI progress Backend validation follow-up (PARTIAL; Ruff cleanup committed)

Developer pulled `a2087c781c5640e7c520ad542d498d362a931079` and reported:
- `pytest -q tests/test_comfyui_direct_upstream.py tests/test_runtime_consent_api.py`: **41 passed**, one third-party AnyIO `PytestRemovedIn10Warning`.
- `ruff format` reformatted four files; the subsequent `ruff format --check` reported five files already formatted.
- `python -m compileall -q ...`: no diagnostics reported.
- `ruff check ...`: **failed with five findings**: one SIM102 nested conditional in the async pip output callback and four I001 local import-group ordering findings in `api/runtime_consent.py`.

The five lint findings were corrected on main in `6f1cc38e854973822afd46524b504e0e46e98a5a`. Ruff check, formatting and focused tests must be rerun against that revision before recording a clean Backend validation PASS. The developer's local `ruff format` changed four working-tree files; inspect `git status --short` before pulling and preserve those edits (do not reset/discard them). Desktop Dart/Flutter checks and live acquisition remain pending. The reported Python environment is CPython 3.14.6; this does not qualify the ComfyUI CPython 3.13 runtime. CUI-104 remains BLOCKED.

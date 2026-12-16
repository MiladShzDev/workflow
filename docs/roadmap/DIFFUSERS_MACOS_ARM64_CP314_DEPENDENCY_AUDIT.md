## 2026-11-30 — PEP 740 verifier API media-type correction and final source revision

The provenance fetch now sends PyPI Integrity API's documented `application/vnd.pypi.integrity.v1+json` Accept media type explicitly, while the release metadata request retains `application/json`. A focused regression asserts the Integrity API header. Source was line-formatted after review.

Final source commits: `f22e819771147ee2b565ee40c7eff768d728636b`, `b285f3c1a84ab7de0c1d1c90efcd0e5b57f406a1`, `a6a8e4b6657c9be6efaade767a970508a8490ea1`. Final regression commits: `1c4168529892e389a74589dd955a6e9d04e53b59`, `3e21de5632c9a95f89712377fa6bdd7354e9e999`, `264ab912631b8dc28a5dbf07b377801031e851d2`, `c903db1cc858bb8e5c5c039fd804ddfe431aba02`.

## 2026-11-30 — PEP 740 wheelhouse provenance verifier (SOURCE + REGRESSION COMMITTED; TARGET-HOST RUN PENDING)

Added `backend/scripts/verify_diffusers_pypi_provenance.py` and focused tests. The review-only tool consumes the existing wheelhouse ZIP, its builder audit JSON, and a separately reviewed publisher-repository allowlist. For every wheel it:

1. Validates the package inventory, exact archive membership, local wheel size and SHA-256.
2. Fetches the exact PyPI release JSON and requires matching filename, download URL, SHA-256 and non-yanked status.
3. Fetches the file's PEP 740 provenance from PyPI's Integrity API; absence and API errors are separate outcomes.
4. Invokes `pypi-attestations verify pypi --repository ... --provenance-file ... <local-wheel>` only when a human-reviewed expected GitHub repository exists in the allowlist. The verifier checks the local wheel against the provenance and the expected repository identity.

The allowlist is intentionally not generated from the attestation itself. Do not infer the expected publisher from the same untrusted provenance record. Example input:

```json
{
  "schema": "myagent.pypi-publisher-allowlist.v1",
  "publishers": {
    "reviewed-project": "https://github.com/owner/repository"
  }
}
```

Run from `backend/` after preparing that allowlist:

```bash
python scripts/verify_diffusers_pypi_provenance.py \
  --archive /path/to/diffusers-macos-arm64-cp314-wheelhouse.zip \
  --wheelhouse-audit /path/to/wheelhouse-audit.json \
  --publisher-allowlist /path/to/publisher-allowlist.json \
  --output /path/to/provenance-audit.json \
  --verifier /path/to/pypi-attestations
```

Install the verifier in a dedicated tooling environment, not the application Runtime. PyPI's documentation currently describes the CLI as experimental/unstable; record its exact version with the resulting evidence and re-review the command contract when upgrading it. The script does not install or import wheels, download package artifacts, sign a manifest, or modify Runtime trust. `publisher_identity_verified=false`, `signed=false`, and `installable=false` remain unchanged even when all checks pass; output is evidence for manual release review only.

Local isolated harness validation: 7 focused tests passed and `compileall` completed without diagnostics. Ruff was unavailable in this execution environment; Ruff, repository `git diff --check`, target-host execution against the actual 49-wheel archive, and live PEP 740 cryptographic verification remain pending. No provenance PASS or release approval is claimed.

Source commit: `f22e819771147ee2b565ee40c7eff768d728636b`. Regression commit: `1c4168529892e389a74589dd955a6e9d04e53b59`.

Official API and verifier references: https://docs.pypi.org/api/integrity/ ; https://docs.pypi.org/attestations/consuming-attestations/ ; https://github.com/pypi/pypi-attestations

## 2026-11-30 — Diffusers CPython 3.14 dependency provenance review (PARTIAL; ACQUISITION NOT APPROVED)

The three newly surfaced HTTP/Hub distributions were checked against their exact PyPI release-file pages. PyPI reports file-level publish attestations for all three selected wheels:

- `huggingface-hub==2.5.0`: `huggingface_hub-2.5.0-py3-none-any.whl`, SHA-256 `f8565260f2031f5a62301d01d8d80bf6f889390f3c3f1b1cfe6d7e10b5a02db8`; PyPI publish attestation identifies GitHub Actions and `huggingface/huggingface_hub`, commit `9dc578a8979c964ff8db0740027aa2fd40470014`. [PyPI release](https://pypi.org/project/huggingface-hub/2.5.0/)
- `httpx2==2.17.0`: `httpx2-2.17.0-py3-none-any.whl`, SHA-256 `4345a932391496a082b65929f72260dbc9ce5cd2d21bcb28d00f0569935a6eb1`; PyPI publish attestation identifies GitHub Actions and `pydantic/httpx2`, commit `cf13c4b5099006c5043e392abaafcf89a5a0604d`. [PyPI release](https://pypi.org/project/httpx2/2.17.0/)
- `httpcore2==2.16.2`: `httpcore2-2.16.2-py3-none-any.whl`, SHA-256 `16051ae2a42f776007543f32de9349a317b23d2cbb4e1456b4bac0e88b87419a`; PyPI publish attestation identifies GitHub Actions and `pydantic/httpx2`, commit `781ea16caf2a5ade6e18b7504b3fe62fe902c4fa`. [PyPI release](https://pypi.org/project/httpcore2/2.16.2/)

These are positive provenance signals for those exact wheel files, not a local Sigstore verification, safety certification, or proof of application compatibility. The PyPI pages describe `httpx2` / `httpcore2` as a separately maintained HTTP stack; do not infer drop-in API compatibility with `httpx` / `httpcore`. The universal `py3-none-any` tags and the resolver's successful CPython 3.14 metadata solve establish wheel/marker eligibility only, not a successful Hugging Face Hub transfer or CogVideoX runtime.

**Review boundary:** only these 3 of the 49 resolved package records have been individually checked here. The other 46 wheel artifacts still need file-level provenance/owner/license review; native-library and license/SBOM review remain separate. The root resolver fingerprint `9ab98a14e1b7f7afc607c7c2afd818b289c81cc0b6893dac2b2a0aeeba39df82` is metadata-only and time-sensitive because transitive versions are not frozen across future resolutions.

**Decision:** proceed with no automatic trust promotion. Keep `publisher_identity_verified=false`, `signed_candidate_bound=false`, and `installable=false`. Do not run downloaded wheels or claim an approved wheelhouse until the remaining artifact review and a target-host compatibility smoke are complete. In particular, test the Hub client path with the selected HTTP stack, offline `pip check`, exact imports, MPS availability and video-export smoke on the actual macOS arm64 / CPython 3.14.6 host. Actual model inference remains a separate gate.

## 2026-11-30 — Audit report target-field collision corrected; focused validation PASS

The audit implementation no longer reuses the target-host metadata variable as a wheel extraction output stream. The regression suite now checks that the target tuple serialized into `supply-chain-audit.json` exactly matches the audit function's returned target metadata.

Developer-reported local macOS validation:
- Focused audit + preparation unittest modules: **29 passed**.
- Targeted Ruff: **PASS** (`All checks passed!`).
- Targeted `compileall`: completed without diagnostics.
- `git diff --check`: completed without diagnostics.

Source commit: `99556bcd13ddad383e6788b3080a787f199432ec`. Regression test commit: `163068726609f8ea8372deac0b4b456e9ab11eff`.

This does not change the release gate: native dependency closure, human license/notice review, publisher provenance, signed manifest/trust configuration, offline installation and actual CogVideoX MPS inference remain unverified. The wheelhouse is not thereby installable or release-approved.

## 2026-11-30 — Diffusers wheelhouse audit host/marker binding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The macOS arm64 / CPython 3.14 wheelhouse audit now verifies that the audit process itself is running on the exact target host recorded by the builder report: Darwin, arm64, CPython 3.14.6+, and macOS 15+. It rejects a report whose target OS, architecture, Python implementation/minor/full version or macOS version differs from the actual audit process. This is required because wheel-tag selection and PEP 508 environment-marker evaluation use the running interpreter; a caller-supplied target JSON alone must not be treated as proof of the marker environment.

The generated supply-chain report now records the target and `target_host_verified=true`. This does not authenticate the publisher, approve licenses/native dependencies, sign the archive or make the candidate installable.

Scope: `backend/scripts/audit_diffusers_macos_wheelhouse.py`, `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
Regression source covers exact target acceptance, cross-platform marker-environment rejection and the minimum Python patch version.
Validation: NOT RUN in this source-edit session. Developer-local focused audit/builder tests, targeted Ruff, compileall and repository-root `git diff --check` are required. No PASS is claimed.

# Diffusers / CogVideoX — macOS arm64 CPython 3.14 Dependency Audit

**Checkpoint:** 2026-11-30  
**Target:** `darwin/arm64/metal/macos-arm64`, CPython 3.14 (developer host reported 3.14.6)  
**Scope:** Minimal Diffusers CogVideoX text-to-video runtime package; model weights are excluded.  
**Status:** OFFICIAL PYPI DIRECT-UPSTREAM RESOLVER, BYTE-VERIFIED WHEEL ACQUISITION, OFFLINE MANAGED INSTALLER AND INACTIVE REGISTRY PUBLICATION SOURCE-IMPLEMENTED FOR APPLE SILICON MACOS / CPYTHON 3.11–3.14; LOCAL VALIDATION AND LIVE INSTALL PENDING; PUBLISHER PROVENANCE NOT CLAIMED; NO MPS VIDEO INFERENCE.

## 1. Repository constraints

- The accepted installer path is the existing signed Runtime Manifest v2 CPython wheelhouse path. It installs explicit wheel paths offline; it does not resolve dependencies.
- `backend/scripts/prepare_runtime_manifest_v2.py` derives wheel project/version/filename/tags/size/SHA-256 from an actual archive, using the builder host's `sys_tags()`. Its Python-environment mode requires the exact target OS, architecture, CPython implementation and minor version.
- Existing limits: 128 wheels, 2 GiB per wheel, 6 GiB aggregate wheelhouse, 8 GiB installed environment. These are ceilings, not evidence that the candidate closure fits.
- The checked-in `desktop/macos/Runner/runtime-acquisition-config.json` is intentionally `{}`. Release signing keys must remain outside the repository; the application bundle carries only reviewed public trust configuration. The existing replay checkpoint is provisioned separately.
- Therefore this document does not enable acquisition, create a trusted candidate, or claim an installable release.

## 2. Pinned root distributions for the Direct Upstream PyPI path

| Distribution | Candidate pin | Evidence / qualification |
|---|---:|---|
| `torch` | `2.15.0` | PyPI publishes `torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl` (138.6 MB). The PyPI file is marked **without provenance**. PyTorch 2.15 supports CPython 3.11–3.15 and requires macOS 15+ for MPS. |
| `torchvision` | `0.29.2` | PyPI publishes `torchvision-0.29.2-py3-none-macosx_14_0_arm64.whl` (1.8 MB). It is marked **without provenance**. Its metadata excludes Python 3.14.1; the reported 3.14.6 host is not excluded. Upstream states torchvision 0.29 is ABI-compatible with torch 2.14 and later, including 2.15. Keep only if the selected CogVideoX/import path requires it. |
| `diffusers` | `0.43.0` | Latest PyPI release observed on 2026-11-30 (2026-11-12), Python >=3.11, Apache-2.0, PyPI reports full provenance for its release files. |
| `transformers` | `5.24.1` | Latest PyPI release observed on 2026-11-30 (2026-11-24), CPython 3.14 classifier present, PyPI reports full provenance for release files. |
| `accelerate` | `1.16.0` | Latest PyPI release observed on 2026-11-30 (2026-11-16), Python >=3.11, Apache-2.0; PyPI reports **no provenance** for its release files. |

The Direct Upstream PyPI installer pins `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1` and `accelerate==1.16.0`. `torchvision==0.29.2` remains conditional and is not part of the current root set. These are pinned root requirements, not a frozen transitive lock: at review time the app resolves active PEP 508 requirements/markers and binds the complete compatible wheel closure, exact wheel tags, sizes and PyPI SHA-256 values to the candidate fingerprint and one-time consent.

## 3. Deliberate scope decisions

- Initial package scope is CogVideoX T2V only. Do not include training, quantization, CUDA, ROCm, XPU, distributed training, audio-generation or unrelated Transformers extras.
- Do not add `torchaudio` or `torchcodec` without a demonstrated import/runtime requirement for the selected T2V path.
- Treat `torchvision` as conditional until the exact pipeline import graph and tests prove it is required. If included, retain its independent pin and ABI evidence.
- Video encoding is a separate dependency decision: determine whether the adapter's selected export path requires `imageio`, `imageio-ffmpeg`, an `ffmpeg` executable, or another approved wheel. Do not assume a system binary exists in an offline installation.
- Tokenizer dependencies (including SentencePiece where required by the exact T5 tokenizer path), Hub/cache dependencies, safetensors, NumPy, Pillow and all transitive packages must be resolved from actual package metadata and verified against the pipeline imports. No transitive versions are guessed in this audit.

## 4. Provenance and supply-chain findings

PyPI metadata SHA-256 values are useful for byte-consistency checks, but they do not independently authenticate the publisher. For this candidate set, PyPI currently reports no provenance for the `torch`, `torchvision` and `accelerate` releases noted above. Diffusers 0.43.0 and Transformers 5.24.1 report provenance. The release owner must separately review upstream source revisions, attestations where available, licenses for every transitive distribution, native library closure, and the final SBOM. Missing provenance must remain explicit in the review record; do not infer it from a successful hash comparison.

## 5. Required closure/build gates

1. Resolve the five candidate roots against official PyPI release metadata for standard CPython 3.14 on macOS arm64, evaluating markers for `darwin/arm64`. No sdist or source build is allowed in the runtime wheelhouse.
2. Reject yanked releases, incompatible wheel tags, duplicate projects, conflicting constraints, missing dependency metadata, unbounded resolution, and any unresolved active requirement. A failed or ambiguous solve produces no lock.
3. Produce a machine-readable lock containing every distribution, exact version, wheel filename, source URL, byte size, SHA-256, `Requires-Python`, `Requires-Dist`, and provenance/attestation state. Re-run the resolver from a clean disposable CPython 3.14.6 environment and require an identical canonical lock fingerprint.
4. Download the exact wheel files into a private staging directory; independently recompute every size and SHA-256; inspect wheel metadata and Mach-O/native payloads; inventory linked native libraries and minimum macOS requirements. Reject external dynamic-library dependencies that are not supplied by the OS or an explicitly admitted package.
5. Generate a complete SPDX or CycloneDX SBOM and a per-distribution license inventory from wheel METADATA/license files; manually review license expressions and bundled third-party notices. Missing/ambiguous license data blocks admission.
6. Build the archive from only the audited wheels, then run the existing Manifest v2 draft builder on the real macOS arm64 CPython 3.14 host. Verify the archive and installed venv fit the existing 6 GiB/8 GiB limits.
7. Run offline installation in a fresh disposable managed environment, `pip check`, exact installed-version inventory, imports for the exact CogVideoX T2V components, video export, MPS capability and a bounded real pipeline smoke. This does not broaden the production MYAGENT adapter host matrix until a separate adapter change and tests pass.
8. The release owner reviews the audit, signs the exact manifest payload with the existing external Ed25519 key, verifies it against the release trust root, provisions the existing replay checkpoint and approved endpoint/host allowlist, and only then considers a release candidate. Never commit a private key or enable the checked-in empty acquisition configuration with placeholder values.

## 6. Current decision

The root candidate versions have been resolved on the developer-reported Apple Silicon macOS CPython 3.14.6 host. The generated wheelhouse contains 49 packages (194,594,003 wheel bytes); its ZIP is 194,603,389 bytes with SHA-256 49ba2594841599476f8fb45dd40c7ec985d06a7e1ae40444d0d29add8780aec3. The developer generated the SPDX/native audit: 49 packages and 66 Mach-O payloads; the initial report required manual native review because the classifier treated dylib install IDs and relocatable references as unresolved. A corrective parser now distinguishes self install IDs, extracts LC_RPATH and resolves wheel-local @loader_path / @rpath references; its local validation and fresh audit output are pending. The SPDX inventory shows zero bundled license files for tokenizers==0.23.3 and no License / License-Expression value in the displayed wheel metadata. Follow-up upstream evidence: PyPI declares Apache Software License and full provenance for all 24 release files, and the upstream repository identifies Apache-2.0. The supplied dump did not display license_classifiers, which the audit does record. Treat this as a missing wheel-local license-text / SBOM-metadata reconciliation item, not as an unlicensed package; verify the classifier and retain the exact v0.23.3 LICENSE text in the release notice inventory. Torch carries 61 license/notice files. Human review remains mandatory for the signed release route. The app now has a separate explicit-consent Direct Upstream PyPI macOS package-install path; its source implementation is recorded below, but local validation and a live install remain pending. No package has yet been installed in this audit. The CogVideoX adapter remains Linux x86_64 CUDA-only, and macOS MPS video generation remains unsupported/unproven by MYAGENT.

## 7. Official references

- PyTorch 2.15 release: https://pytorch.org/blog/pytorch-2-15-release-blog/
- PyTorch 2.15 wheel inventory: https://pypi.org/project/torch/2.15.0/
- TorchVision 0.29.2 wheel inventory: https://pypi.org/project/torchvision/0.29.2/
- TorchVision ABI compatibility: https://github.com/pytorch/vision/releases
- Diffusers 0.43.0 release: https://pypi.org/project/diffusers/0.43.0/
- Transformers 5.24.1 release: https://pypi.org/project/transformers/5.24.1/
- Accelerate 1.16.0 release: https://pypi.org/project/accelerate/1.16.0/
- Diffusers installation requirements: https://huggingface.co/docs/diffusers/installation
- CogVideoX pipeline and memory guidance: https://huggingface.co/docs/diffusers/api/pipelines/cogvideox
- PyTorch MPS requirements: https://docs.pytorch.org/docs/2.15/notes/mps.html


## Direct Upstream PyPI installation path (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Desktop Diffusers card now supports a metadata-only official PyPI review and a one-time-consent installation path for `darwin/arm64/metal/macos-arm64`, macOS 15+ and CPython 3.11–3.14. The pinned root distributions are `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1` and `accelerate==1.16.0`. The Backend resolver fetches official PyPI JSON/PEP 691 metadata, resolves active dependency markers and accepts only compatible binary wheels. It does not use the developer's prebuilt 49-wheel archive.

Selecting Install is the explicit consent. Backend re-resolves the exact candidate, downloads from `files.pythonhosted.org`, verifies every wheel's byte size and SHA-256 against PyPI release metadata, and then installs only the verified local wheel paths into a private CPython venv with `--no-index --no-deps --only-binary=:all:`. `pip check`, exact installed package versions, Diffusers/CogVideoX imports and MPS availability are checked before an inactive Registry record is published. Download progress and cancellation are wired to the existing durable install operation.

Trust is intentionally limited: PyPI metadata digest matching is not publisher authentication. The candidate and installed record keep `publisher_identity_verified=false` and `signed_candidate_bound=false`; PyTorch provenance absence is not hidden. The direct wheelhouse is bounded to 128 wheels, 256 MiB per wheel and 1 GiB aggregate. This package install does not download model weights, activate the Runtime or prove video inference. The existing CogVideoX adapter remains Linux x86_64/CUDA only.

The signed Manifest v2 path remains available for release-owned artifacts and other supported targets. The empty bundled `runtime-acquisition-config.json` blocks only that signed-catalog path; it is not required for the explicit-consent PyPI macOS candidate.

## 7. Target-host wheelhouse builder (source committed; local execution pending)

Added `backend/scripts/prepare_diffusers_macos_wheelhouse.py`. It is deliberately a release-build tool, not an application downloader and not a replacement installer.

Run it from the Backend on the actual Apple Silicon macOS host with CPython 3.14.6 or newer:

```bash
cd backend
.venv/bin/python scripts/prepare_diffusers_macos_wheelhouse.py \
  --output-dir /tmp/diffusers-macos-arm64-cp314
```

The optional `--include-torchvision` flag adds the separately audited `torchvision==0.29.2` root. It is intentionally excluded by default until the selected CogVideoX import/runtime path proves it is required.

The builder:
- refuses non-macOS, non-arm64, non-CPython-3.14.6+, and macOS older than 15.0;
- asks pip's resolver to solve the pinned roots on the target host with binary wheels only, then validates the bounded JSON install report, canonical package identities, wheel tags, HTTPS PyPI file host, and SHA-256 metadata;
- downloads exact selected wheels only, verifies actual file size, wheel identity, target tags and SHA-256 against the resolver report, and rejects unexpected/missing files;
- can optionally install the wheel set into a disposable isolated venv with `--no-index`, `--no-deps`, `--require-hashes`, run `pip check`, import the selected CogVideoX pipeline, and check MPS availability. This execution is disabled by default and requires the explicit `--run-offline-install-smoke` flag because installing untrusted wheels can execute package hooks or `.pth` code;
- measures the disposable validation environment and emits a deterministic ZIP wheelhouse plus `requirements.lock.txt`, the pip resolution report and a machine-readable audit record;
- uses bounded package/wheelhouse/installed-size limits and streams archive/hash I/O; it does not place downloaded packages in the application Runtime directory.

The output remains explicitly `pypi_release_metadata_only`, `publisher_identity_verified=false`, `signed=false`, and `installable=false`. The smoke proves only package installation, pipeline import and MPS backend availability; it does not generate a video or validate the video-export dependency (which remains a separate unresolved requirement). A successful target-host smoke is necessary but insufficient for release admission. Native dylib closure, full per-distribution license/SBOM inventory, upstream provenance review, signed health/capability probes, immutable artifact publication, signed Manifest v2, and release-owned trust/replay configuration remain mandatory. No production config values or private signing keys are added to the repository.

**Validation status:** six focused builder unit tests passed on the developer host; targeted compileall and repository diff-check completed without diagnostics. The initial Ruff run found two style diagnostics, corrected in source commit `d0efd9a2f5c92ab2f712a0940911f46348797292`; post-fix local Ruff/test rerun is pending. The target-host wheelhouse build was interrupted during `pip download`, so no completed wheelhouse/dependency closure, offline smoke, signed manifest, or application installation is claimed.


## 8. Independent wheelhouse supply-chain audit tool (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added:
- `backend/scripts/audit_diffusers_macos_wheelhouse.py`
- `backend/tests/test_audit_diffusers_macos_wheelhouse.py`

Run after the target-host builder has completed, using its three outputs:

```bash
cd backend
.venv/bin/python scripts/audit_diffusers_macos_wheelhouse.py \
  --archive /tmp/diffusers-macos-arm64-cp314/diffusers-macos-arm64-cp314-wheelhouse.zip \
  --wheelhouse-audit /tmp/diffusers-macos-arm64-cp314/wheelhouse-audit.json \
  --pip-report /tmp/diffusers-macos-arm64-cp314/pip-resolution-report.json \
  --output-dir /tmp/diffusers-macos-arm64-cp314/supply-chain-audit
```

The audit tool:
- rechecks the outer archive digest/size and exact wheel inventory against both the builder audit and pip resolver report;
- checks target CPython/macOS wheel tags, each wheel's size/SHA-256 and canonical root `.dist-info/METADATA` identity/requirements;
- emits a package-level SPDX 2.3 SBOM with per-package SHA-256 and PyPI PURL;
- records raw license metadata and bounded hashes/sizes/paths for packaged license/notice files, while leaving SPDX license conclusions as `NOASSERTION` and requiring human legal review;
- scans wheel members for Mach-O payloads and, where available, uses macOS `otool -L` and `lipo -archs` to record dynamic dependencies and architectures. Non-system dependencies, missing tooling, inspection errors or missing arm64 slices remain manual-review conditions;
- never installs, imports or executes package code and always reports publisher identity unverified, unsigned and non-installable.

This is a package-level SBOM and native dependency inventory, not a publisher attestation, legal approval, complete native closure proof, signed release or installation test. It does not change Runtime Manifest v2 or application acquisition configuration. Offline install smoke remains blocked until the resulting reports and upstream provenance have been reviewed.


## 9. Audit tool corrective patch (SOURCE + REGRESSION TEST COMMITTED; LOCAL REVALIDATION PENDING)

The first developer-local validation exposed two aggregate counters that were used without initialization, causing the SBOM-generation test and audit CLI to fail. Ruff also reported a redundant shebang, import-order/unused-import findings and a nested conditional. The source patch initializes the counters before archive traversal and resolves the reported Ruff findings. A focused regression test now forces the aggregate wheel-entry limit to zero and asserts deterministic rejection.

Commits:
- Source: `ac4a20acdd27194ab7844f373cc6c8804aeca57f`
- Test: `ce5bf7d5826691775fad32047b95e640794efaaa`

The developer must rerun the focused tests, Ruff, compileall and diff-check. No successful audit output is claimed until that local evidence is reported.

## 10. Audit test lint correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer-reported focused suite passed 12 tests. Targeted Ruff then identified import ordering (`I001`) and nested context managers (`SIM117`) in the audit test. Both were corrected in test-only commit `9920de5be990af0b6d49da04b8d3601f42146110`. Re-run the focused tests, Ruff, compileall and diff-check on the corrected checkout before rerunning the audit CLI. The previous Ruff failure remains valid evidence for the pre-correction checkout; no post-correction PASS or generated supply-chain report is claimed.

## 11. License-file bound diagnostic (SOURCE + REGRESSION TEST COMMITTED; LOCAL REVALIDATION PENDING)

The developer-run audit CLI rejected the generated wheelhouse with `wheel_license_file_count_limit`. The current per-wheel cap is 32 files and remains unchanged. The diagnostic now reports the bounded wheel dist-info label and actual/allowed count; a regression test covers 33 candidate license/notice files. After pulling the correction, rerun focused tests, Ruff, compileall, diff-check and the audit CLI. Review the exact offending wheel and license inventory before considering any bound change. This failure does not establish that the wheelhouse is corrupt, and no successful SBOM/native audit is claimed.

## 12. PyTorch license inventory bound (SOURCE + TEST COMMITTED; LOCAL REVALIDATION PENDING)

The developer-run audit identified `torch-2.15.0.dist-info` with 61 license/notice files. The former per-wheel count cap of 32 was too low for this observed distribution. The cap is now 128; the 2 MiB per-file and aggregate license-byte bound and all other wheelhouse/archive/member limits remain unchanged. Regression tests cover 61 accepted files and rejection at 129. Re-run focused tests, Ruff, compileall, diff-check and the audit CLI. Review all emitted license paths/hashes; count-limit acceptance does not imply legal approval or publisher provenance.


## 8. Developer-generated SPDX/native audit and corrective parser update (2026-11-30)

The developer reported a successful audit CLI run with package_count=49, native_binary_count=66, native_review_status=manual_review_required, license_review_status=manual_review_required, publisher_identity_verified=false, signed=false, and installable=false. The native inventory listed all 66 payloads as inspected with an arm64 slice (the two charset-normalizer binaries were universal2). This confirms that the Mach-O files were inspectable on the host; it does not establish that their dependency closure is portable.

### Native parser finding

The first report listed many @loader_path, @rpath, /DLC/... and /opt/llvm-openmp/lib/libomp.dylib entries as unresolved. The original implementation merely treated every non-/usr/lib and non-/System/Library string from otool -L as unresolved. That is insufficient:

- For a dylib, the leading otool -L entry can be the dylib's own LC_ID_DYLIB, not a dependency. Delocate uses /DLC/ as an install-ID prefix for copied libraries.
- @loader_path must be resolved relative to the binary containing the load command.
- @rpath must be resolved against that binary's LC_RPATH entries.
- A true absolute non-system dependency remains unresolved unless supplied by the wheel or an explicitly admitted runtime component.

The audit parser has therefore been corrected to query otool -D for the install ID, exclude only the leading matching self-ID, parse LC_RPATH from otool -l, and resolve wheel-local @loader_path and @rpath candidates against the extracted wheel tree. The report now records each dependency's resolution status. A fresh audit run is required before accepting any native closure conclusion. The previous /opt/llvm-openmp/lib/libomp.dylib line came from torch/lib/libomp.dylib; it must be checked as an install ID using the corrected report rather than presumed to be a runtime dependency.

### License inventory finding

The generated SPDX 2.3 document contains 49 packages. The wheel inventory reports 61 license/notice files for torch==2.15.0, and zero license files plus absent License / License-Expression fields in the displayed tokenizers==0.23.3 record. The report also records License classifiers, but the developer's output did not print that field. PyPI's tokenizers 0.23.3 page declares Apache Software License and full provenance for all 24 release files; the upstream repository identifies Apache-2.0. This resolves the apparent package-license ambiguity at upstream metadata level, but not the missing wheel-local license text or SBOM reconciliation. Verify the recorded classifier and retain the exact v0.23.3 LICENSE text in the release notice inventory. Other distributions with license files but absent metadata fields still require human review. SPDX licenseDeclared and licenseConcluded remain NOASSERTION by design. The SPDX file is an inventory, not legal approval or a complete third-party notice determination.

**Current gate:** rerun the focused tests, Ruff, compileall and diff-check after pulling the parser correction; regenerate the audit; inspect the new unresolved dependency list and tokenizers' upstream licensing evidence. Do not run offline installation smoke, sign a manifest, or enable acquisition until native closure, licenses and publisher provenance have been reviewed.


### Tokenizers upstream license follow-up

PyPI's tokenizers 0.23.3 page declares Apache Software License and full provenance for all 24 release files. The upstream huggingface/tokenizers repository identifies Apache-2.0. The supplied SPDX dump did not display the wheel's license_classifiers field, although the audit records it. The zero-file inventory is therefore a missing wheel-local license-text / SBOM reconciliation item, not evidence that tokenizers is unlicensed. Verify the recorded classifier and retain the exact v0.23.3 LICENSE text in the release notice inventory. Sources: https://pypi.org/project/tokenizers/0.23.3/ and https://github.com/huggingface/tokenizers/blob/main/LICENSE.


## 13. otool regression fixture correction (TEST COMMITTED; LOCAL REVALIDATION PENDING)

The developer-reported v2 audit CLI generated the 49-package / 66-Mach-O reports. The native and license review statuses remain `manual_review_required`; publisher identity is unverified, the report is unsigned and non-installable.

The next focused unittest run reported 17 passed and two failures in the install-ID and LC_RPATH tests. Inspection found the mocked `otool` output strings contained literal backslash-`n` sequences rather than actual line breaks, so the line-oriented parser received a single logical line. Corrected those test fixtures only in commit `0b84ff8bbc710ccb60fe1158018f313cbc4ba591`; the production parser and audit policy were not changed.

Rerun the focused audit/builder tests, targeted Ruff, compileall and repository-root diff-check. Treat validation as pending until the developer reports the rerun. Continue to block offline install smoke, signing and acquisition enablement until native dependency closure, license/notice review and publisher provenance are accepted.

## 11. Offline video-export smoke gate (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The opt-in disposable-venv smoke now exercises the adapter's actual Diffusers export helper with two synthetic RGB frames and verifies that the resulting artifact is a bounded regular MP4 file with an `ftyp` signature. This checks that the resolved wheelhouse includes a working Python-side video-export path, rather than stopping at CogVideoX pipeline import and MPS availability. The check runs only together with the explicit `--run-offline-install-smoke` flag, after supply-chain review; no model weights are downloaded and no inference is run. The report records `video_export_smoke` separately, while native-library and license review remains a distinct release gate. Local tests, Ruff, compileall and diff-check are pending; no smoke PASS is claimed.


## 10. SPDX dependency-graph completeness (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The audit now derives SPDX `DEPENDS_ON` relationships from the exact PEP 508 `Requires-Dist` metadata in the pip resolver report. It evaluates target-host markers, propagates requested extras transitively, verifies every active dependency against the resolved wheel/version inventory, and rejects missing dependencies, incompatible versions, orphan wheels, direct-URL requirements and incomplete root requirements. The audit report records `dependency_graph_complete` and the dependency relationship count.

The builder's package-level dependency metadata is now compared with the pip resolver report before it is used, preventing a modified builder audit JSON from changing the SBOM graph independently of the resolver evidence. The wheel METADATA checks remain in place.

This improves SBOM dependency traceability; it does not approve licenses, native-library portability, PyPI publisher identity, signing, or installability. The audit tool still does not install or execute package code.

Source: `bbd122cfc85866a283ab63e319ce3768c1ffdd3a`, `87225e7e0029fae23bfa7f0abc1486cd365cc008`, `973785daa6a949f85f4b4f31d3bc8f75cbbaa089`, `149e1cb51355eda2c28e873621e79f4b456c3735`. Tests: `4d51b3566f806e756a1ee31b7e43bd979ff06433`, `844fc950b903cdaabbf0f1ec30e4299bc2293c07`. Focused tests, Ruff, compileall and `git diff --check` require developer-local validation; no PASS is claimed.


## External artifact-attestation audit (DESIGN RECORDED; IMPLEMENTATION NOT RUN)

The 20 distributions reported as `provenance_absent` by the developer-generated PEP 740 retry3 report have a separate audit design in [DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md](DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md). P0 packages are `torch==2.15.0`, `accelerate==1.16.0` and `safetensors==0.8.0`; the remaining 17 packages are included with candidate upstream repositories explicitly marked unapproved until reviewed. The proposed verifier requires a cryptographic attestation whose subject digest matches the exact local wheel and enforces a separately reviewed repository/workflow identity. PyPI provenance and external attestations remain separate evidence channels. No implementation, live upstream verification, installation or trust promotion is claimed.


## P0 external GitHub artifact-attestation verifier (SOURCE COMMITTED; LOCAL RUN PENDING)

Implemented `backend/scripts/audit_diffusers_external_attestations.py` with focused regression tests and a pinned policy file. It validates the exact three P0 wheel bytes against the builder inventory and PyPI release metadata, then uses GitHub CLI 2.106.0 to verify SLSA v1 attestations. Safetensors is constrained to the canonical `safetensors/safetensors` repository, `python-release.yml`, and `refs/tags/v0.8.0`; Torch and Accelerate remain discovery-only because their exact publishing workflow identities are not established. The verifier never installs/imports wheels and cannot promote signing or installability.

Upstream research found two v0.8.0 Safetensors GitHub attestation records (17 subjects each) for the Python release workflow. The exact local macOS arm64 wheel still requires digest-bound verification on the developer host. Accelerate's tagged release instructions describe manual Twine upload; PyTorch's exact PyPI wheel signer workflow remains unconfirmed.

Run the P0 command from `backend/` as documented in [DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md](DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md). The developer wheelhouse ZIP was not available in this repository-edit session, so actual P0 verification, tests, Ruff, compileall and diff-check remain NOT RUN. No PASS is claimed.

# Diffusers / CogVideoX — macOS arm64 CPython 3.14 Dependency Audit

**Checkpoint:** 2026-11-30  
**Target:** `darwin/arm64/metal/macos-arm64`, CPython 3.14 (developer host reported 3.14.6)  
**Scope:** Minimal Diffusers CogVideoX text-to-video runtime package; model weights are excluded.  
**Status:** ROOT RELEASE CANDIDATES IDENTIFIED; TRANSITIVE LOCK, WHEELHOUSE, SBOM, SIGNED RELEASE AND MPS EXECUTION NOT COMPLETE.

## 1. Repository constraints

- The accepted installer path is the existing signed Runtime Manifest v2 CPython wheelhouse path. It installs explicit wheel paths offline; it does not resolve dependencies.
- `backend/scripts/prepare_runtime_manifest_v2.py` derives wheel project/version/filename/tags/size/SHA-256 from an actual archive, using the builder host's `sys_tags()`. Its Python-environment mode requires the exact target OS, architecture, CPython implementation and minor version.
- Existing limits: 128 wheels, 2 GiB per wheel, 6 GiB aggregate wheelhouse, 8 GiB installed environment. These are ceilings, not evidence that the candidate closure fits.
- The checked-in `desktop/macos/Runner/runtime-acquisition-config.json` is intentionally `{}`. Release signing keys must remain outside the repository; the application bundle carries only reviewed public trust configuration. The existing replay checkpoint is provisioned separately.
- Therefore this document does not enable acquisition, create a trusted candidate, or claim an installable release.

## 2. Proposed exact root pins (candidate baseline, not an admitted lock)

| Distribution | Candidate pin | Evidence / qualification |
|---|---:|---|
| `torch` | `2.15.0` | PyPI publishes `torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl` (138.6 MB). The PyPI file is marked **without provenance**. PyTorch 2.15 supports CPython 3.11–3.15 and requires macOS 15+ for MPS. |
| `torchvision` | `0.29.2` | PyPI publishes `torchvision-0.29.2-py3-none-macosx_14_0_arm64.whl` (1.8 MB). It is marked **without provenance**. Its metadata excludes Python 3.14.1; the reported 3.14.6 host is not excluded. Upstream states torchvision 0.29 is ABI-compatible with torch 2.14 and later, including 2.15. Keep only if the selected CogVideoX/import path requires it. |
| `diffusers` | `0.43.0` | Latest PyPI release observed on 2026-11-30 (2026-11-12), Python >=3.11, Apache-2.0, PyPI reports full provenance for its release files. |
| `transformers` | `5.24.1` | Latest PyPI release observed on 2026-11-30 (2026-11-24), CPython 3.14 classifier present, PyPI reports full provenance for release files. |
| `accelerate` | `1.16.0` | Latest PyPI release observed on 2026-11-30 (2026-11-16), Python >=3.11, Apache-2.0; PyPI reports **no provenance** for its release files. |

These pins are an explicit root candidate set only. They are **not** a dependency lock and must not be copied into a production manifest until the resolver has validated all active PEP 508 requirements, extras and markers, wheel tags, constraints, imports and pipeline smoke on the exact target.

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

The root candidate versions have been resolved on the developer-reported Apple Silicon macOS CPython 3.14.6 host. The generated wheelhouse contains 49 packages (194,594,003 wheel bytes); its ZIP is 194,603,389 bytes with SHA-256 `49ba2594841599476f8fb45dd40c7ec985d06a7e1ae40444d0d29add8780aec3`. The builder reported `pip_resolved_dependency_closure_complete=true`, which means pip produced a resolver closure for this host; it is not a provenance, native-library or license acceptance. The independent SPDX/license/native audit tool is now committed, but its local execution is pending. No package has been installed, no manifest has been signed, and no trusted acquisition config has changed. The CogVideoX adapter remains Linux x86_64 CUDA-only, and macOS MPS video generation remains unsupported/unproven by MYAGENT.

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

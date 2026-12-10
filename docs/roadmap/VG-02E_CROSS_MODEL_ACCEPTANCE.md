## 2026-12-10 — VG-02.E fixture constructor correction (LOCAL RE-RUN PENDING)

The first developer-local 23-test run found one stale fixture-driver constructor missing the newly required model identity and artifact manifest. Corrected in commit 6f8408420f92cf1435390535f57a3e19db31a8e2. Ruff and compileall passed in that run, but unittest failed with one error; rerun the full focused validation before claiming PASS. Preserve unrelated local data and artifact files.

# VG-02.E — Cross-Model Acceptance

**Status:** Exact model identity and artifact-manifest regression expansion committed on `main`; developer-local validation of the latest change is PENDING. Real model-backed acceptance remains OPEN.

**Parent:** VG-02 — Model-Agnostic Video Generation Runtime and Chat Integration.
**Architecture:** ADR-124.
**Contracts:** `docs/protocols/VIDEO_GENERATION_EXECUTION_CONTRACT.md`, `docs/protocols/VIDEO_BENCHMARK_FRAMEWORK_CONTRACT.md`, `docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md`, `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md`.

## Objective

Establish a repeatable, fail-closed acceptance matrix across distinct video model families. Reuse the existing typed execution registry, bounded benchmark framework and format-aware output inspector. Keep contract-fixture acceptance separate from real model, visual and hardware acceptance.

## Current candidate boundaries

| Candidate | Runtime / host | Model artifact | Current output path | Remaining acceptance |
|---|---|---|---|---|
| Wan 2.2 TI2V | stable-diffusion.cpp / macOS arm64 CPU | GGUF plus exact VAE and UMT5 sidecars | Existing Chat path, AVI/MJPEG | Real model-backed run, complete-clip human review, actual backend/device evidence and M-series resource/thermal evidence |
| CogVideoX T2V | Diffusers / Linux x86_64 CUDA | Exact local Safetensors model package | Adapter returns MP4; production Chat asset integration is absent | Exact managed Runtime/model run, MP4 visual decode/review, Chat asset lifecycle if product integration is in scope, CUDA process evidence and host resource measurements |
| ComfyUI video | Not supported by current MYAGENT adapter | — | Current adapter is T2I-only | Excluded until a restricted MYAGENT-owned video adapter and its exact Runtime/model/host contract exist |

These rows describe current source boundaries. They do not promote candidates to production-ready status or infer support on other hosts.

## Implementation checklist

- [x] Add a cross-model acceptance regression matrix using distinct canonical model identities, artifact formats, Runtime IDs and host targets.
- [x] Verify explicit driver allowlisting and exact model ID/revision/architecture/task/format/fingerprint plus Runtime/host tuple matching.
- [x] Verify exact sorted artifact role/SHA-256 manifests, including Wan primary-model, VAE and UMT5 sidecars.
- [x] Verify one-shot execution and exact result provenance for each fixture model.
- [x] Record separate subject and host fingerprints through the existing benchmark framework.
- [x] Verify cross-host benchmark comparisons fail closed.
- [x] Define real-model, output, human-quality and hardware evidence requirements.
- [ ] Developer-local targeted Ruff after exact-manifest regression expansion.
- [ ] Developer-local focused cross-model, execution-contract and benchmark unittests (expected 23 tests after expansion).
- [ ] Developer-local targeted compileall after test changes.
- [ ] Repository-root diff-check after latest commit.
- [ ] Real Wan 2.2 model-backed acceptance on the exact supported macOS host.
- [ ] Real CogVideoX model-backed acceptance on the exact supported Linux/CUDA host.
- [ ] Human visual review and trustworthy hardware/resource evidence for each candidate.

## Regression scope

`backend/tests/test_video_cross_model_acceptance.py` exercises fixture drivers through `VideoGenerationExecutionRegistry` and `VideoBenchmarkFramework`. It validates the complete canonical model identity and exact artifact role/digest manifest before dispatch, as well as contract interoperability only. Fixture bytes are synthetic and do not load model weights or invoke either production inference adapter.

## Required developer-local validation

From `backend/`:

```bash
ruff check tests/test_video_cross_model_acceptance.py agent/inference/video_generation_execution_contract.py agent/inference/video_benchmark_framework.py
python -m unittest tests.test_video_cross_model_acceptance tests.test_video_generation_execution_contract tests.test_video_benchmark_framework
python -m compileall -q tests/test_video_cross_model_acceptance.py agent/inference/video_generation_execution_contract.py agent/inference/video_benchmark_framework.py
```

From repository root:

```bash
git diff --check <BASE_SHA>..HEAD
```

Replace `<BASE_SHA>` with the exact parent revision used for the local validation. Do not treat GitHub Actions as a substitute for these developer-local checks.

## Acceptance gates

- **Contract matrix:** PASS only after local targeted validation passes.
- **Wan real inference:** OPEN until exact managed Runtime/model artifacts generate an AVI that passes VG-02.D frame decode and complete-clip human review.
- **CogVideoX real inference:** OPEN until the exact Linux/CUDA Runtime and model generate MP4; current MP4 metadata-only inspection is insufficient for visual acceptance.
- **Cross-host comparison:** prohibited by the current VG-02.C comparison contract when host fingerprints differ. Keep independent per-host acceptance reports; do not rank their latency/quality metrics.
- **Hardware/device:** OPEN until actual process-level backend/device use and trustworthy resource/thermal measurements are attached. A planned backend or available device is not proof.

## Explicit non-goals

No production adapter migration, new Runtime installation/activation, new host or accelerator eligibility, Chat route changes, ComfyUI video support, MP4 decoder dependency, automatic model ranking, or fabricated real-model/human/hardware evidence.

**Previous local validation (2026-12-10):** The pre-expansion source passed targeted Ruff, 22 focused unittests and targeted compileall. That evidence predates the exact model/artifact manifest regressions added in commits `1894ab2ffa07764155a8561ab747f50c584c51c1` and `523176324e57fec8b8957c9a000fd8b583ca6e97`; rerun all focused checks and repository-root diff-check before accepting the updated matrix. See `docs/history/VALIDATION_LOG.md`.

**Exit status:** VG-02.E is not complete when the fixture suite passes. The earlier fixture slice passed local lint/test/compile checks, but this regression expansion is pending local validation. The milestone remains PARTIAL until the updated local checks, root diff-check and the separate real-model acceptance gates above are closed for each eligible candidate.

## VG-02.8 amendment — Native output conversion (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The original VG-02.D scope intentionally avoided launching an external FFmpeg process for pure container inspection. VG-02.8 extends the generation pipeline with an explicit, separately owned conversion stage; the inspector itself remains a pure byte parser. Adapter-native output is transcoded before asset registration to MP4/H.264, MP4/H.265 Main10, or AVI/MJPEG. The output inspector validates container/timing metadata, while the managed FFmpeg probe checks the first frame's actual codec profile and pixel format. This does not claim full MP4 frame decoding.

The current implementation pins imageio-ffmpeg 0.8.1 / FFmpeg 9.0 for macOS arm64, checks executable SHA-256/version/encoder availability, bundles the package in the PyInstaller Backend, and uses bounded process execution with timeout, thread limits, cancellation and cleanup. The macOS binary's upstream source has no published upstream checksum/signature; exact GPL/LGPL configuration and corresponding source obligations must be reviewed before distribution.

The previous no-external-FFmpeg inspection decision remains valid for inspect_video_output; it does not prohibit the new generation-time conversion boundary. Focused source tests and developer-local validation are pending.

---

# VG-02.D — Multi-Format Output Inspection

**Status:** Original inspector baseline is committed and previously focused-validated. VG-02.8 transcoding extension is source committed; local validation, macOS encoder smoke, packaged-app and legal/supply-chain gates remain pending.

## Objective

Provide one application-owned inspection boundary for video outputs produced by the currently implemented AVI and MP4 adapters. Detect the actual container from bytes, validate it against the declared media type, and return a format-neutral metadata contract without launching shell commands or relying on a host-installed FFmpeg executable.

## Scope delivered

- [x] Add `video_output_inspector.py` as the shared format-dispatch boundary.
- [x] Preserve the existing AVI parser and full sequential MJPEG frame decoding, now exposed through the common inspector.
- [x] Add bounded ISO-BMFF/MP4 structural and timing inspection: top-level box bounds, movie/media timebases, one unambiguous video track, codec sample description, dimensions, sample timing and sample-size consistency.
- [x] Integrate the common inspector into the existing Wan AVI adapter.
- [x] Integrate MP4 inspection into the existing Diffusers/CogVideoX adapter; returned dimensions, frame count, FPS and duration now come from parsed output metadata rather than request echo.
- [x] Extend transient video asset validation to recognize AVI and MP4 media signatures while retaining exact Request/Conversation ownership, byte limits, TTL and quotas.
- [x] Make the API inspection response schema capable of representing decoded-frame and metadata-only inspection results.
- [x] Add MP4 parser, Diffusers adapter, API schema and transient-asset regression tests.
- [x] Correct MP4 binary test fixtures and Ruff import ordering based on the developer's first local validation report.
- [x] Correct the remaining Diffusers MP4 binary fixture and make first-party import blocks contiguous following the second local validation report.
- [x] Complete developer-local focused validation after pulling the corrections: Ruff passed, all 62 focused unittests passed, compileall completed without diagnostics, and repository-root diff-check completed without diagnostics.

## Inspection semantics

| Format | Container validation | Timing/metadata | Pixel decode and visual statistics |
|---|---|---|---|
| AVI / MJPEG | RIFF/AVI and stream/header consistency | Rational stream timebase | Every bounded JPEG frame decoded sequentially; existing luma/RGB/blank/uniform diagnostics retained |
| MP4 / ISO-BMFF | Bounded box parsing, ftyp/moov/mdat, one video track, sample description and sample-table consistency | Movie/media timescales, sample count, duration and derived average FPS | Explicitly unavailable: no approved video decoder is bundled in the Backend dependency set |

MP4 is not reported as visually decoded. Its `decoded_frame_count` and pixel metrics remain null, with `frame_decode_status=unavailable_no_approved_video_decoder` and `inspection_level=container_and_timing`. The inspector does not claim perceptual quality, sample-level decode integrity, or visual statistics for MP4.

## Explicit non-goals

- WebM, QuickTime-only MOV brands, fragmented MP4, multi-video-track selection, audio inspection and arbitrary codec support.
- Adding FFmpeg, OpenCV, PyAV or another decoder dependency.
- Enabling the Diffusers Runtime, registering a new Provider, or migrating the existing Wan Chat route.
- Persistent video library, background inspection, transcoding, normalization or output repair.
- Human visual acceptance or real model/hardware qualification.

Unsupported containers/codecs and malformed or ambiguous MP4 metadata fail closed with stable inspection errors. No fallback parser or external process is invoked.

## Local validation

Run from `backend/`:

```bash
ruff check agent/inference/video_output_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/diffusers_video_runtime_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py tests/test_video_output_inspector.py tests/test_diffusers_video_runtime_adapter.py tests/test_avi_video_inspector.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_chat_video_asset_manager.py tests/test_video_generation_api.py
python -m unittest tests.test_video_output_inspector tests.test_diffusers_video_runtime_adapter tests.test_avi_video_inspector tests.test_stable_diffusion_cpp_video_adapter tests.test_chat_video_asset_manager tests.test_video_generation_api
python -m compileall -q agent/inference/video_output_inspector.py agent/inference/avi_video_inspector.py agent/inference/stable_diffusion_cpp_video_adapter.py agent/inference/diffusers_video_runtime_adapter.py agent/inference/chat_video_asset_manager.py api/video_generation.py tests/test_video_output_inspector.py tests/test_diffusers_video_runtime_adapter.py tests/test_avi_video_inspector.py tests/test_stable_diffusion_cpp_video_adapter.py tests/test_chat_video_asset_manager.py tests/test_video_generation_api.py
```

From repository root:

```bash
git diff --check <BASE_SHA>..HEAD
```

Local execution is the acceptance gate. Focused local source/regression validation is accepted: Ruff passed, 62 focused unittests passed, compileall and repository-root diff-check completed without diagnostics (developer-local revision `51d6c2335`). This does not claim MP4 frame decoding, visual quality, real model-backed generation or hardware acceptance.

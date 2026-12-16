## VG-02.8 — Requested output conversion (FOCUSED BACKEND VALIDATION PASS; PACKAGED/RELEASE GATES OPEN)

The output request adds strict output_container (mp4 or avi) and output_codec (h264, h265_main10 or mjpeg) fields. Defaults are MP4/H.264. AVI/MJPEG is the only valid AVI pair; MP4 accepts H.264 or H.265 Main10. Desktop preflight enforces the same pairing and disables codec selection when AVI is selected.

Every adapter still emits its native output. Before asset registration, video_transcoder.py runs the pinned application-bundled FFmpeg and converts the bytes to the requested output. The final container inspector verifies media signature, dimensions, frame count, FPS and codec sample entry. Diagnostics preserve the adapter-native measurement under source_output_inspection and publish the converted asset measurement under output_inspection, so decoded AVI visual diagnostics are not overwritten by the MP4 metadata-only inspection. The H.264 conversion explicitly normalizes source range to limited-range TV with scale=out_range=tv,format=yuv420p and -color_range tv; this prevents full-range MJPEG input from propagating as yuvj420p. A bounded FFmpeg probe decodes the first output frame and verifies H.264 High / yuv420p / 8-bit, H.265 Main 10 / yuv420p10le / 10-bit, or MJPEG / yuvj420p / 8-bit. This first-frame smoke check is not full MP4 frame decoding or visual-quality validation; the MP4 inspector remains container/timing-only.

The managed dependency is pinned to imageio-ffmpeg==0.8.1 and the bundled macOS arm64 FFmpeg 9.0 executable SHA-256 is checked before use. System PATH and IMAGEIO_FFMPEG_EXE overrides are not used. PyInstaller collects the package, but its macOS Mach-O processing rewrites the FFmpeg executable; the packaging script therefore verifies the wheel-provided source digest before collection, restores the exact source executable after PyInstaller and checks byte-for-byte equality plus the pinned digest before copying it into the app. Conversion has a 300-second timeout, bounded stderr/stdout, scheduler-derived thread budget, process-group cancellation/reaping, temporary-file cleanup and a 256 MiB output ceiling. Any mismatch or conversion failure fails closed; the Backend does not register a fallback or partial asset.

**Release gate:** the package wheel's publishing provenance does not independently authenticate the upstream macOS binary. Its upstream source entry publishes no upstream checksum/signature. The binary's build flags, GPL/LGPL status and corresponding source offer require a legal/supply-chain review before app distribution. Focused macOS Backend tests, managed FFmpeg encoder smoke, targeted Ruff, compileall and repository diff-check passed on developer-reported tested HEAD 0259b2332. Flutter, packaged-app, model-backed visual-quality and legal/supply-chain gates remain open.

The existing AVI/MP4 asset manager already enforces container signatures and request/conversation ownership. Desktop retrieval now accepts either the RIFF/AVI or MP4 ftyp signature, and Save/Open uses the verified .avi/.mp4 extension.

---

# VG-02.D — Video Output Inspection Contract

**Status:** Original AVI/MJPEG and MP4 container/timing inspector baseline was accepted. The VG-02.8 managed transcoding extension is source committed; local validation, macOS encoder smoke, packaged-app and legal/supply-chain gates remain pending.

## Public boundary

`backend/agent/inference/video_output_inspector.py` exposes:

- `inspect_video_output(data: bytes, *, media_type: str | None = None)`
- `VideoOutputInspectionError`

The dispatcher detects the container from the payload, rejects declared media-type mismatches, enforces the common 256 MiB byte ceiling, and returns a stable dictionary containing container, media type, extension, codec, dimensions, frame count, FPS, duration, timeline and inspection-depth fields.

The inspector is pure with respect to the filesystem and process environment. It does not open paths, spawn commands, download code, mutate assets, or infer a decoder from the host.

## Supported format contracts

### AVI / MJPEG

Delegates to the existing bounded AVI parser. It validates RIFF bounds, a single video stream, MJPEG/JPEG stream format, consistent dimensions and frame counts, positive rational timing and every frame payload. Each JPEG frame is decoded sequentially within the existing frame-count, dimension and per-frame-byte ceilings.

Pixel statistics and blank/near-uniform signals are diagnostic only. They are not perceptual-quality acceptance.

### MP4 / ISO-BMFF

The parser validates bounded box headers and extents, requires `ftyp`, `moov` and `mdat`, parses movie/media timebases, requires exactly one video track, validates a supported video sample-entry identifier, dimensions, `stts` timing runs, `stsz` sample-size count/bounds, aggregate sample bytes within the `mdat` payload, and tight movie/media duration agreement. Sample count is bounded to 1,000,000; box count is bounded to 100,000; individual declared sample sizes are bounded to 64 MiB.

It reports container and timing metadata only. No H.264/HEVC/VP9/AV1 frame decoder is included. Decoded-frame count, pixel statistics and visual-content classification are null/unavailable rather than fabricated. Average FPS and timestamps are derived from sample timing; they are not claimed to be independent presentation-timestamp verification.

## Asset and adapter integration

- Wan stable-diffusion.cpp output is routed through the common dispatcher with the exact AVI media type; the existing decoded-frame acceptance behavior is preserved.
- Diffusers/CogVideoX MP4 output is inspected before it is returned. Width, height, frame count, FPS and duration are taken from parsed MP4 metadata and checked against the request.
- The transient asset manager accepts only the two explicit signatures/media types (`video/x-msvideo`, `video/mp4`), preserves request/conversation ownership and quota controls, and derives the extension from the validated media type.
- API response models allow nullable pixel/decode measurements and format/decode-status metadata. The existing Wan API route remains AVI-only.

## Fail-closed behavior and limits

Unknown formats, declared-type mismatches, malformed boxes, ambiguous video tracks, unsupported codecs, invalid dimensions, inconsistent timing/sample metadata and output-size violations are rejected. The contract does not claim that MP4 samples are decodable, does not inspect audio, does not support WebM/fragmented MP4/MOV brands, and does not provide perceptual-quality acceptance.

No external FFmpeg executable or new third-party decoder dependency is introduced.

## Focused validation evidence

Developer-local validation after fast-forward pull to revision `51d6c2335`:

- Targeted Ruff: PASS (`All checks passed!`).
- Focused unittest suite: PASS (62 tests; `OK`).
- Targeted compileall: PASS (no diagnostics).
- Repository-root `git diff --check e521bd0d27c5df237ccba6da251d708c46b7dda7..HEAD`: PASS (no diagnostics).

This evidence accepts the focused source/regression slice only. MP4 frame decoding, visual quality, real model-backed generation and hardware qualification remain separate gates.
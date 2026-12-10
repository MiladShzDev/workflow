# VG-02.D — Video Output Inspection Contract

**Status:** Implemented and focused developer-local source/regression validation ACCEPTED for AVI/MJPEG and MP4 container/timing inspection (62 focused tests, Ruff, targeted compileall and repository-root diff-check). Real model-backed generation, MP4 frame decoding, visual quality and hardware qualification remain separate gates.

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
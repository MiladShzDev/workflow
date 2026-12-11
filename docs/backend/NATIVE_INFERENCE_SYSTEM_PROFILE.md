## VG-02.5 — Video thermal telemetry

SystemProfiler retains its existing physical-memory counters and now exposes a bounded macOS thermal-pressure probe for local video admission. The probe executes only the fixed /usr/bin/pmset -g therm command, caps output, applies a short timeout and accepts only explicit CPU_Speed_Limit / Scheduler_Limit values. Any reported limit below 100 is constrained. Missing, unsupported or malformed output is unknown, never normal. VideoGenerationScheduler requires a second constrained sample three seconds later before deferring a new request.

This telemetry is advisory host state, not a fan/clock control API or proof of model-specific memory fit. See ADR-124, ADR-145 and the video-generation protocol. Local validation is pending.

---

# Native Inference System Profile Follow-up

**Status:** Implemented in source; local validation pending.

## Implemented

- `SystemProfiler.profile_system(storage_path=None)` reports total and available physical RAM using Windows `GlobalMemoryStatusEx` or POSIX `sysconf` counters.
- Free storage is reported only when the caller supplies a storage path.
- Accelerator and device-memory fields remain unknown (`None`); no GPU capability is inferred from the operating-system name.
- `ModelInspector` requires approved roots to already exist and no longer creates directories as a constructor side effect.
- Focused tests cover profiler fields, clamping available memory to total RAM, optional storage, and non-mutating root validation.

## Explicit limitations

- GGUF handling still checks only the four-byte magic and `.gguf` suffix. It does not parse architecture, tokenizer, context length, or quantization metadata.
- No llama.cpp adapter, model activation, generation, cancellation, or unload lifecycle is implemented.
- Local tests were not run in this session. Source changes are not considered validated or accepted until the documented local command is executed and its actual result is recorded.

## Local validation

From `backend/`, run:

```bash
python -m unittest tests.test_native_inference_foundation
```

Record the actual command output and platform in `docs/history/VALIDATION_LOG.md` after execution.

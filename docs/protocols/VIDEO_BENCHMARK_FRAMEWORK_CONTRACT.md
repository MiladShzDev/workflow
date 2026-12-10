# VG-02.C — Universal Video Benchmark Contract

**Status:** Source implementation and validation-driven corrections committed on `fix/vg-02c-benchmark-validation`; developer-local validation pending.

## Purpose

Define a Runtime- and model-agnostic benchmark execution/evidence layer. The framework repeats one immutable request scenario through a caller-supplied trusted executor, records bounded measurements, and summarizes or compares runs without selecting models, changing Runtime configuration, or silently retrying failed inference.

## Scenario identity

A scenario has a stable caller-defined ID, an immutable `VideoExecutionRequest` template and 1–100 sequential repetitions. Its fingerprint binds the execution mode, SHA-256 of the prompt (never the prompt text), canonical scalar request parameters and timeout policy. Artifact/model identity is tracked separately as the benchmark subject.

## Environment and subject identity

Host identity binds OS name, architecture/ABI, OS version, chip identifier and unified-memory capacity; the selected backend is deliberately excluded so CPU/accelerator subjects on the same physical host can be compared. The app commit is recorded separately and must match for comparisons. Subject identity binds Runtime ID/build, canonical model ID/fingerprint and sorted model-artifact SHA-256 values. No machine serial, filesystem path or artifact bytes are retained.

Comparisons are rejected unless host fingerprint, app commit, scenario ID and scenario fingerprint match. Different model/Runtime subjects may be compared on that same host and scenario. Results from different hosts, OS versions, memory sizes, application commits or scenario parameters must remain separate.

## Execution semantics

- The framework calls only the supplied executor; production callers should pass the VG-02.A `VideoGenerationExecutionRegistry.execute` boundary.
- Repetitions are sequential, each with a fresh benchmark request ID; no parallel load, hidden retry, fallback or model substitution is introduced.
- Cancellation is recorded and re-raised. Execution failures are recorded with stable reason codes only; exception text is never persisted.
- The framework verifies exact Runtime/model provenance on returned `VideoExecutionResult`.
- The current implementation is an in-memory bounded ledger (default 10,000, maximum 100,000 runs), not a durable benchmark database or API.

## Measurement contract

Each metric is typed by a strict name/unit/source allowlist. Initial runner measurements are generation wall duration, output byte count, dimensions, reported frame count and FPS from the typed execution result. The typed metric schema admits measured process memory, host CPU/thermal monitor and human-review scores. A trusted external collector can submit a complete typed run through the framework ledger; it must not claim unsupported measurements. A missing measurement must be represented as `status=unavailable`, `value=null` and a stable reason code; zero is never a substitute.

The runner does not infer peak process memory from host-wide free RAM, device execution from a planned backend, or perceptual quality from output dimensions/luma. VG-02.6 remains authoritative for decoded-frame inspection and video quality triage. Human quality scores remain human-supplied evidence.

## Aggregation

Summaries are scoped to one scenario fingerprint, host fingerprint, app commit and exact benchmark subject; callers can filter a shared ledger by host and app commit. Per-metric summaries expose measured/unavailable counts and min/median/max. Comparisons use median deltas only for metrics measured on both subjects; relative percentage is null when the baseline median is zero.

## Privacy and non-goals

Prompt text, local paths, command arguments, raw stdout/stderr, secrets, access tokens and media payloads are never stored. The output SHA-256 may be retained as a content identity, not as media content.

No automatic model ranking/selection, Runtime activation, accelerator qualification, durable export, dashboard, background scheduling, parallel stress testing, real-model benchmark execution or hardware acceptance is claimed. The existing Wan Chat path is not migrated to VG-02.A by this batch.

# VG-02.C — Universal Benchmark Framework

**Status:** ACCEPTED — focused local source/regression validation complete on `main`.

## Scope

Build an engine-neutral, deterministic benchmark runner and bounded evidence ledger on top of the VG-02.A execution contract. Reuse VG-02.B correlation/privacy principles and keep VG-02.6 output/frame-quality diagnostics authoritative.

## Implementation checklist

- [x] Define immutable benchmark environment, scenario, metric, run, summary and comparison records.
- [x] Fingerprint host, scenario and Runtime/model/artifact subject independently.
- [x] Execute fixed repetitions sequentially through a caller-supplied trusted executor.
- [x] Generate a fresh request ID for every repetition; never retry or reroute.
- [x] Record success, stable failure and cancellation outcomes without exception text.
- [x] Validate exact Runtime/model result provenance.
- [x] Measure wall duration and typed output metadata; support explicit unavailable metrics and trusted external measurement sources.
- [x] Aggregate min/median/max and compare only identical host/app/scenario scopes.
- [x] Accept externally measured metrics only through the typed run-recording boundary.
- [x] Bound in-memory run retention and reject duplicate run IDs.
- [x] Add focused regression coverage for execution, cancellation, failure, provenance, scope and metric validation.
- [x] Developer-local Ruff (`All checks passed!`).
- [x] Developer-local focused unittest (12 tests, OK).
- [x] Developer-local targeted compileall (no diagnostics).
- [x] Repository-root diff-check (`git diff --check 3527c67361770d863605f06722f84f4212f4b284..HEAD`; no diagnostics).

## Explicit boundaries

The framework does not persist runs, expose an API, launch benchmark jobs in the background, parallelize repetitions, choose models, activate Runtime, infer actual device selection, infer peak process memory, or score perceptual quality. The existing Wan Chat scheduler/adapter path is not migrated. Real Wan/model/hardware benchmark evidence remains a separate acceptance gate.

## Required local validation

From `backend/`:

```bash
ruff check agent/inference/video_benchmark_framework.py tests/test_video_benchmark_framework.py
python -m unittest tests.test_video_benchmark_framework
python -m compileall -q agent/inference/video_benchmark_framework.py tests/test_video_benchmark_framework.py
```

From repository root:

```bash
git diff --check 3527c67361770d863605f06722f84f4212f4b284..HEAD
```

Developer-local Ruff, focused unittest and compileall PASS are recorded in `docs/history/VALIDATION_LOG.md`. The complete focused local validation checklist is closed. Real Wan/model-backed inference, visual quality review, actual backend/device proof, measured process memory/thermal performance and hardware acceptance remain separate gates.

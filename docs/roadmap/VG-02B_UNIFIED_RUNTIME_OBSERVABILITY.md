# VG-02.B — Unified Runtime Observability

**Status:** Source implementation committed; developer-local validation pending.

## Scope

Introduce a common, privacy-preserving event envelope and bounded in-memory recorder for model-agnostic video Runtime execution. Instrument the VG-02.A execution registry without changing driver selection, one-shot dispatch, timeout, cancellation, or result-provenance rules.

## Implementation checklist

- [x] Define immutable, typed event envelope with request/runtime/model correlation.
- [x] Define stable dispatch/completion/failure/cancellation event names.
- [x] Restrict event attributes to an explicit operational allowlist.
- [x] Reject prompt, path, command, secret and arbitrary payload attributes by schema.
- [x] Add thread-safe bounded in-memory event recorder and eviction accounting.
- [x] Make observer delivery best-effort so telemetry failure cannot change inference behavior.
- [x] Instrument model-agnostic execution-registry lifecycle.
- [x] Document the boundary with existing VG-02.6 output inspection diagnostics.
- [ ] Developer-local Ruff, focused unittests, compileall and repository-root diff-check.

## Explicit boundaries

The current production Wan Chat route is still the engine-specific scheduler/adapter path and is not wired to the VG-02.A registry. This batch does not claim that migration. Existing VG-02.6 output diagnostics remain unchanged. No persistent telemetry, remote exporter, OpenTelemetry dependency, stage timing, per-process RSS, actual device proof or accelerator enablement is introduced.

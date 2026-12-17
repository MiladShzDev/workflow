# VG-02.B — Unified Runtime Observability Contract

**Status:** Application-composed bounded recorder and execution-registry instrumentation source-implemented; developer-local validation pending.

## Purpose

Provide one bounded, engine-neutral event vocabulary for correlating video Runtime execution outcomes without duplicating output-quality diagnostics already defined by VG-02.6.

## Event envelope

Every event carries event_id, occurred_at (UTC ISO-8601), request_id, exact runtime_id and model_id, component, event_name and outcome. Optional fields are stable reason_code, measured duration_ms and bounded scalar attributes.

Initial event names: driver_dispatched, driver_completed, driver_failed and driver_cancelled. Outcomes: started, succeeded, failed and cancelled.

## Privacy and cardinality

The event schema is allowlist-based. Attributes are limited to known operational fields such as artifact count, timeout, duration, output dimensions/size, frame count, resource profile, queue depth and backend-verification status. Unknown keys are rejected.

Prompts, negative prompts, model artifact paths, filesystem paths, command arguments, raw stdout/stderr, secrets, access tokens and media bytes MUST NOT be recorded. Exception messages MUST NOT be used as reason codes; use stable machine-readable codes only.

## Delivery and retention

- Event delivery is synchronous and best-effort; observer failures and invalid/unrepresentable event payloads MUST be dropped and MUST NOT alter inference success, failure, timeout or cancellation.
- The in-memory recorder is thread-safe and capacity-bounded (default 1,024 events, hard maximum 10,000).
- Oldest events are evicted first and counted in dropped_count.
- Events are not persisted to disk and are not a durable audit log.
- Snapshot filtering is request-scoped and returns immutable event records.
- Consumers must not infer device/backend execution from host capability or planned placement. Preserve explicit unverified states.

## Integration boundary

The production FastAPI composition root (backend/main.py) MUST create exactly one BoundedVideoRuntimeEventRecorder and inject that same instance into the sole VideoGenerationExecutionComposition / VideoGenerationExecutionRegistry. The recorder is also retained as app.state.video_runtime_event_recorder for trusted in-process diagnostics and tests; no unauthenticated HTTP read endpoint is added. Its default 1,024-event capacity and oldest-first eviction remain in force. It is process-local, resets on restart and is not a durable audit log.

The model-agnostic VideoGenerationExecutionRegistry emits dispatch, completion, failure and cancellation events through an optional observer. The existing Wan/stable-diffusion.cpp Chat path remains engine-specific and continues to publish VG-02.6 diagnostics; it is not silently migrated to the VG-02.A registry by this batch.

## Non-goals

No persistent telemetry, remote export, OpenTelemetry dependency, metrics backend, stage timing, per-process memory accounting, accelerator qualification or model-quality scoring is added. VG-02.6 remains the authority for decoded-frame inspection and quality-triage fields.

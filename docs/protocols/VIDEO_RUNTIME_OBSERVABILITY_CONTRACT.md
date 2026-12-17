## 2026-12-17 — Batch H: Driver readiness event contract reconciliation

The existing `driver_readiness_resolved` implementation is now explicitly included in this normative event contract. This is a documentation-alignment change; it does not alter readiness decisions or Driver dispatch behavior.

### Driver readiness event

The registry emits `driver_readiness_resolved` after resolving readiness for an exact registered Driver, only when the inventory projection contains a valid model ID suitable for bounded correlation. The event uses component `driver`, the registered Driver ID, its descriptor Runtime ID, the inventory model ID, measured total readiness-resolution duration, and exactly one attribute: `readiness_status` with value `ready` or `blocked`.

- `ready` requires outcome `succeeded` and no reason code.
- `blocked` requires outcome `succeeded` or `failed` and a stable reason code.
- Resolver exceptions and invalid readiness projections are classified as failed outcomes with stable codes; private exception messages are never projected.
- A missing optional readiness hook or another non-exception blocked result is a blocked readiness status, not a telemetry-delivery failure.
- The envelope `request_id` is the synthetic model-scoped key `readiness:{model_id}`; it is not a generation Request ID. No event is emitted when the registered Driver binding or valid model identity is unavailable.
- Event construction and delivery remain bounded and best-effort. The event records a readiness observation only; it does not dispatch inference or qualify real model-backed execution.

### Strict readiness event schema invariants

`driver_readiness_resolved` MUST use component `driver`, a non-empty registered `driver_id`, a measured non-negative finite `duration_ms`, and exactly the `readiness_status` attribute. The ready/blocked outcome and reason-code rules above are enforced before recording. Extra attributes, missing Driver identity or duration, unknown status, and contradictory outcome/reason combinations are rejected.

Implementation: `aa01029ac20370bfe13c8c412b392ab922741419`; regression refinement: `de140cc4f13f634d80a4bc1e73b58e453e0facd1`; formatter-only test commit: `dd6d418370be25771295bab8ed0f6d6418259cd4`. Developer-local focused validation (65 passed, 17 subtests; Ruff, format, targeted compileall and diff-check passed) was run at `de140cc`; the formatter-only commit was pushed afterwards and the full suite was not rerun at that exact SHA.

---

## Strict Driver output-inspection event schema

The driver_output_inspected event MUST use component driver, outcome succeeded, a non-empty registered Driver identity, no reason code and no duration (inspection timing is not currently measured). The exact decoded-frame projection is inspection_level=decoded_frames, frame_decode_status=complete, and positive exact-integer decoded_frame_count; no additional attributes are permitted. The metadata-only projection is exactly inspection_level=container_and_timing plus frame_decode_status=unavailable_no_approved_video_decoder; it MUST NOT include a decoded-frame count. Schema rejection is best-effort and cannot affect inference. Source/regression commits: 2efb12b9d3c68d53b0d74aa19b23d28578850fce, d5d78c50cc4611f0d03512b643f00b29e11eb321.

---

## 2026-12-17 — Batch H strict Driver output-inspection event projection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The driver_output_inspected event now fails closed unless it carries the exact Driver identity, driver component, succeeded outcome, no reason code and no unmeasured duration. Decoded-frame inspection requires exactly inspection_level, frame_decode_status and a positive exact-integer decoded_frame_count; metadata-only inspection requires exactly the first two fields and explicitly reports unavailable_no_approved_video_decoder. Extra attributes, boolean frame counts, missing Driver identity, contradictory reason/duration fields and decoded-frame claims in metadata-only events are rejected. Event delivery remains best-effort.

Implementation commit: 2efb12b9d3c68d53b0d74aa19b23d28578850fce; regression correction commit: d5d78c50cc4611f0d03512b643f00b29e11eb321. Developer-local focused pytest, Ruff, Ruff format check, targeted compileall and repository-root git diff --check are pending. This accepts neither perceptual quality nor MP4 pixel decoding; Batch H remains PARTIAL.

---

## Execution lifecycle event schema

The four execution-registry lifecycle events have strict, event-specific projections. All four MUST use component `execution_registry`.

- `driver_dispatched`: outcome `started`; no reason code; `driver_id` required; exact attributes are `timeout_seconds`, `artifact_count`, and `execution_mode`. Timeout is an exact integer from 1 through 21600 seconds; artifact count is an exact integer >= 1; execution mode is a non-empty string.
- `driver_completed`: outcome `succeeded`; no reason code; `driver_id` and duration required; exact attributes are `output_bytes`, `frame_count`, `width`, `height`, and `fps`. Output bytes is an exact integer >= 16; frame count, width and height are exact positive integers; FPS is finite and > 0 and <= 240.
- `driver_failed`: outcome `failed`; stable reason code and duration required; attributes MUST be empty. Driver identity may be absent when failure occurs before driver binding.
- `driver_cancelled`: outcome `cancelled`; `driver_id` and duration required; reason code MUST be absent; attributes MUST be empty.

The schema rejects missing, extra, contradictory or incorrectly typed fields before recording. Exact-integer validation rejects booleans; non-finite numeric telemetry is rejected by the shared attribute validator. Recording remains bounded, app-scoped, in-memory and best-effort: observer failures do not affect inference.

## 2026-12-17 — Batch H execution lifecycle event-schema validation PASS

Developer-local macOS validation was completed after fast-forwarding `main` to `a76fb457b6cbd56be0b463468c7bd14c95a91363`.

- Focused Backend pytest modules: **105 passed, 19 subtests passed** in 3.10s.
- One non-failing dependency warning: AnyIO's pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias (renamed to `CallSpec`); no test failed.
- Scoped `ruff check` on `agent/inference/video_runtime_observability.py` and `tests/test_video_runtime_observability.py`: **All checks passed**.
- Scoped `ruff format --check` on those two files: **2 files already formatted**.
- `python -m compileall -q agent/inference/video_runtime_observability.py` completed without diagnostics.
- `git diff --check` completed without diagnostics.
- Final developer-reported local HEAD: `a76fb457b6cbd56be0b463468c7bd14c95a91363`.

The validated increment hardens the four execution lifecycle event projections (`driver_dispatched`, `driver_completed`, `driver_failed`, `driver_cancelled`) and their accepted/rejected regression cases. A test expectation was corrected so non-finite `fps` is classified by the shared attributes validator as `video_observability_attributes_invalid`; production behavior was not changed by that assertion correction. This is a focused schema/observability PASS only. Batch H / ADR-144 remains PARTIAL; real model-backed inference, universal model-family qualification and the other outstanding reliability gates are not accepted by this validation.

**Asset lifecycle schema invariants:** All three asset lifecycle events MUST use the `asset_manager` component, include a `driver_id`, and contain exactly one attribute, `output_bytes`, represented as an exact integer >= 16. `video_asset_published` requires outcome `succeeded` and no reason code. `video_asset_publication_rolled_back` requires outcome `cancelled` or `failed` and a stable reason code. `video_asset_publication_failed` requires outcome `failed` and a stable reason code. The publication-failure path retains its dedicated `video_observability_asset_failure_invalid` schema error classification. These constraints reject incomplete and contradictory lifecycle projections before recording; delivery remains best-effort.

## Focused asset lifecycle schema validation — 2026-12-17

## 2026-12-17 — Batch H strict Runtime observability and asset lifecycle schema validation PASS

Developer-local macOS validation was completed after fast-forwarding `main` to `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`.

- Focused Backend pytest modules: **101 passed, 1 non-failing warning, 19 subtests passed** in 3.23s.
- `ruff check` on `agent/inference/video_runtime_observability.py` and its focused test: **All checks passed**.
- `ruff format --check` on those two files: **2 files already formatted**.
- Targeted `python -m compileall -q agent/inference/video_runtime_observability.py` completed without diagnostics.
- `git diff --check` completed without diagnostics.
- Final local HEAD: `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`.

The sole warning is AnyIO's pytest deprecation notice that `_pytest.python.CallSpec2` was renamed to `CallSpec`; it did not fail the run. This run includes the regression for the asset-publication-failure-specific schema error classification. It validates the focused observability/schema slice only; Batch H / ADR-144 remains PARTIAL. It does not establish external inference-process termination, real model-backed inference, production Runtime/hardware qualification or universal model-family compatibility.

---

# VG-02.B — Unified Runtime Observability Contract

**Status:** Application-composed bounded recorder, Driver progress/resolution/finalization/inspection events and Product transient asset lifecycle events are source-implemented. The strict finalization and publication-failure event-schema increment has focused developer-local validation; broader Batch H acceptance remains partial.

## Purpose

Provide one bounded, engine-neutral event vocabulary for correlating video Runtime execution outcomes without duplicating output-quality diagnostics already defined by VG-02.6.

## Progress events

The registry may emit `driver_progress` only when a registered Driver invokes the request's existing progress callback. The original callback is invoked unchanged before telemetry is attempted. The event records only an exact integer percentage in the inclusive range 0–100 supplied by that callback; the registry MUST NOT synthesize, interpolate or infer percentages.

Progress stages are normalized to a fixed vocabulary: `queued`, `execution_started`, `loading_model`, `loading_components`, `sampling`, `denoising`, `decoding`, `encoding`, `output_transcoding`, `inspecting_output`, `registering_asset`, `completed`, `failed`, `cancelled`, or `other`. Unknown stage strings map to `other`; raw stage text is never retained. Invalid percentage values are passed to the original callback as before but are not emitted as telemetry. Event construction and delivery remain best-effort.

### Strict Driver progress event schema invariants

A `driver_progress` event MUST use component `driver`, outcome `progress`, and a non-empty `driver_id` from the exact registered Driver. It MUST omit `reason_code` and `duration_ms`; progress callbacks do not supply a measured event duration. Its attributes MUST contain exactly `progress_percent` and `progress_stage`. The percentage MUST be an exact integer (booleans are not accepted) in the inclusive range 0–100, and the stage MUST be one of the normalized allowlisted values documented above. Missing or extra attributes, missing Driver identity, reason/duration fields, invalid percentage types/ranges, and unknown stages are rejected by the event schema. The registry continues to invoke the original callback unchanged; invalid percentages are omitted from telemetry rather than rewritten or suppressed from the callback. Event delivery remains best-effort.

Implementation commit: `134c17c0e5d363fa266b9dcdb5f62eede67d3bc6`; regression-test commit: `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`. Developer-local validation at exact HEAD `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`: **65 passed, 23 subtests passed**; scoped Ruff lint and format checks passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-failing AnyIO `PytestRemovedIn10Warning` remains for the deprecated `_pytest.python.CallSpec2` alias. This is a focused progress-event schema validation only; Batch H / ADR-144 remains PARTIAL.

## Event envelope

Every event carries event_id, occurred_at (UTC ISO-8601), request_id, exact runtime_id and model_id, component, event_name and outcome. Optional fields are stable reason_code, measured duration_ms and bounded scalar attributes.

Event names: driver_dispatched, driver_progress, driver_completed, driver_failed, driver_cancelled, driver_model_resolved, driver_runtime_resolved, driver_readiness_resolved, driver_output_inspected and driver_output_finalized. Asset lifecycle events are video_asset_published, video_asset_publication_rolled_back and video_asset_publication_failed. Outcomes: started, progress, succeeded, failed and cancelled.

## Driver model and Runtime resolution events

The registry emits `driver_model_resolved` and `driver_runtime_resolved` after the exact registered Driver resolver returns a valid projection. Events carry Driver, Runtime and model identities, measured resolver duration, and a bounded `ready`/`blocked` status. A blocked projection is an observed resolver result, not a readiness pass. Because the current resolver API does not receive a generation Request ID, the envelope's `request_id` uses a synthetic model-scoped correlation key for these two events; it is not a generation request identifier. Invalid/unavailable model identity suppresses correlation; event construction and delivery remain best-effort.

### Resolution event schema invariants

Both `driver_model_resolved` and `driver_runtime_resolved` MUST use component `driver`, outcome `succeeded`, a non-empty `driver_id` supplied by the exact registered Driver boundary, a measured non-negative finite `duration_ms`, and exactly one attribute: `resolution_status` with value `ready` or `blocked`. A `ready` projection MUST NOT carry a reason code; a `blocked` projection MUST carry a stable reason code. Extra attributes and incomplete or contradictory identity/timing/status projections are rejected before recording. Event delivery remains best-effort.

Implementation and regression commit: `1fdef0b8daa325d99b068b458a8a778b5f77ac0e`. Developer-local focused validation: 23 tests and 17 subtests passed; scoped Ruff and two-file Ruff format check passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. The exact local checkout SHA was not supplied. The formatter-only test correction is committed as `4594c7a0fb4e93000844cfaf6aa9baa8756c8d84`. This is a schema-admission validation only, not a Runtime readiness pass or model-family qualification.

## Driver output inspection events

After a registered Driver has returned a valid execution result and its Product finalizer accepts the same output projection, the registry emits `driver_output_inspected` only when the Driver diagnostics contain an allowlisted inspection result. The event records `inspection_level`, `frame_decode_status` and, only for a complete decoded-frame inspection, `decoded_frame_count`. AVI/MJPEG decoded-frame inspection requires `decoded_frames` + `complete` + a positive decoded frame count. MP4 metadata-only inspection requires `container_and_timing` + `unavailable_no_approved_video_decoder`; it MUST NOT report decoded frames or pixel metrics. This event confirms that the inspector's declared contract was accepted; it does not assert perceptual quality.

## Product transient asset lifecycle events

The application-scoped Product service emits `video_asset_published` after transient registration and the client-delivery check both succeed. If delivery is unavailable after registration, successful deletion emits `video_asset_publication_rolled_back`; registration or rollback failures emit `video_asset_publication_failed` with stable reason codes. Events include measured lifecycle duration and bounded output byte count, and correlate the actual Request, Runtime, model and Driver identities. Asset IDs, Conversation IDs, file paths and media bytes are never included. Event delivery remains best-effort and does not change registration, delivery or rollback outcomes.

## Driver Product-finalization events

The registry emits `driver_output_finalized` from the exact registered Driver finalization boundary. A successful event records measured finalization duration and bounded output metadata (byte count, dimensions, frame count and FPS). A failed event records only a stable failure category. The event is correlated to the validated request, Runtime, model and Driver identities when a valid request is available. If request identity is invalid or unavailable, no correlated event is emitted. This event records Product projection/finalization; it does not replace decoded-frame inspection or quality-triage evidence owned by VG-02.6.

## Event-specific finalization and publication-failure invariants

The event schema validates `driver_output_finalized` as a Driver event with outcome `succeeded` or `failed`. A successful event MUST omit `reason_code` and include an exact integer `output_bytes` of at least 16, positive exact-integer `frame_count`, `width` and `height`, and a finite FPS value greater than 0 and no greater than 240. A failed event MUST include a stable `reason_code` and MUST NOT include attributes. These constraints prevent incomplete or contradictory Product-finalization projections from entering the recorder.

A `video_asset_publication_failed` event MUST use the `asset_manager` component and `failed` outcome, include a stable `reason_code`, and include an exact integer `output_bytes` of at least 16. The generic asset lifecycle constraints continue to apply. These are schema-admission rules; event delivery remains best-effort and telemetry rejection MUST NOT change the underlying generation or asset-publication outcome.

## Focused schema validation — 2026-12-17

Developer-local validation covered the strict finalization and publication-failure invariants: 100 focused Backend tests passed (19 subtests), scoped Ruff check passed, targeted compileall and `git diff --check` completed without diagnostics, and the final Ruff format check reported both scoped files already formatted at `0c3fc97a696e9047b6f3fa97a787393b3cc36a3b`. The pytest/static-check run preceded the final formatting-only source change and was executed at `0c165db6fd8fa2751b2296b7c76e5641666b8724`; no test logic changed in the formatting correction. This validates the focused event-schema slice, not all Batch H requirements.

## Privacy and cardinality

The event schema is allowlist-based. Attributes are limited to known operational fields such as artifact count, timeout, duration, output dimensions/size, frame count, resource profile, queue depth, measured progress percentage/stage and backend-verification status. Unknown keys are rejected.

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

## 2026-12-17 — Focused implementation validation

The bounded recorder composition, measured Driver progress events and best-effort Driver Product-finalization events have focused developer-local validation: 62 Backend tests passed; scoped Ruff check passed; the final scoped Ruff format check reports three files already formatted; targeted compileall and repository-root `git diff --check` completed without diagnostics. The final reported checkout is `df6488b39cee8a38e594fc4e8fbb990c252c4e0d`. This validates only the named observer/progress/finalization behavior; it does not qualify decoded-frame inspection, transient asset lifecycle, external process cancellation or model-family inference.



## 2026-12-17 — Strict output-inspection schema validation

The `driver_output_inspected` schema regression slice passed focused pytest at `a81edc7400598f62196bfd537455aec2642f9f60`: 23 tests and 5 subtests passed, with one non-failing AnyIO deprecation warning. The two subsequent commits only reformatted test context-manager layout. At final local HEAD `2d7072317f66eef95cf1eb7fe3941dd8a158192c`, scoped Ruff check passed and Ruff format check reported both files already formatted. Compileall and root diff-check had completed without diagnostics at the parent implementation commit. This is a focused schema-validation PASS only; it does not qualify real model inference or universal model-family support.


## 2026-12-17 — Product request-task cleanup: repeated cancellation

The Product service shields the cancellation/reaping wait from repeated cancellation of its waiter and continues observing the request task until it is done, then re-propagates cancellation. A regression test holds the request task inside its cancellation handler, cancels the waiter again, and verifies cleanup is not abandoned. Developer-local validation at `d321d2baa6826b3e55715684a52a5bdce22bc824`: focused pytest **32 passed, 19 subtests passed** (one non-failing AnyIO `CallSpec2` deprecation warning); scoped Ruff check passed; both files already formatted; targeted compileall and root diff-check completed without diagnostics. This guarantee concerns the awaited Python task only, not remote Runtime, external process, or accelerator termination. Batch H remains PARTIAL.


## 2026-12-17 — Batch H: strict Driver output-finalization schema

The `driver_output_finalized` contract now requires a Driver identity and measured duration for both terminal outcomes. Successful projections must contain exactly `output_bytes`, `frame_count`, `width`, `height` and `fps` with bounded/positive values and no failure reason. Failed projections require a stable reason code and an empty attributes object. Regression coverage rejects missing correlation/duration, incomplete or extra success fields, invalid values and malformed failure payloads. The schema remains best-effort telemetry and does not change finalization behavior.

Source commit: `5f9d2708e591258795336a8fd0d60696fc62ff13`; regression tests: `35ba2b5b9be66888932b782a7ce6371b7b7ee0a1`; formatter-only test commit: `037e5e54f03a7db7aaa9b76c10cfd943dc92cfb5`. Developer-local focused validation after formatting: **65 passed, 23 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` concerning `CallSpec2`; Ruff format check, Ruff lint, targeted compileall and repository-root `git diff --check` passed. The validation command output did not include `git rev-parse HEAD`, so the exact checkout SHA at validation time is not asserted. The final commit changes test formatting only. Batch H remains PARTIAL.

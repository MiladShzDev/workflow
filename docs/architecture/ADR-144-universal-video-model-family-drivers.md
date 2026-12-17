## Batch H — Strict Driver progress telemetry schema (2026-12-17)

The `driver_progress` event now has a fail-closed, event-specific schema. It requires component `driver`, outcome `progress`, the exact registered Driver identity, no reason code, no duration field, and exactly two attributes: `progress_percent` and normalized `progress_stage`. The percentage is an exact integer from 0 through 100 (booleans are rejected); the stage must belong to the fixed allowlist. Extra/missing attributes, missing Driver identity, contradictory reason/duration fields, invalid percentages and unknown stages are rejected before recording. The registry still invokes the original Driver callback unchanged, and invalid percentages are omitted only from telemetry.

Implementation commit: `134c17c0e5d363fa266b9dcdb5f62eede67d3bc6`; regression-test commit: `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`. Developer-local focused validation at exact local HEAD `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`: 65 tests and 23 subtests passed; scoped Ruff lint/format, targeted compileall and repository-root diff-check passed. One non-failing AnyIO `CallSpec2` deprecation warning remains. This validates the strict progress-event schema slice only. Batch H / ADR-144 remains PARTIAL; real model inference, universal model-family qualification and other outstanding reliability gates are not accepted by this increment.

---

## Batch H — Driver readiness observability contract (2026-12-17)

The registered Driver readiness boundary emits `driver_readiness_resolved` through the existing bounded Video Runtime observer. The event distinguishes the readiness result (`readiness_status=ready|blocked`) from the resolver operation outcome: ready requires `succeeded` with no reason code; blocked permits `succeeded` for a completed negative/unavailable projection or `failed` for resolver/projection failure and requires a stable reason code. It carries the exact registered Driver ID, descriptor Runtime ID, inventory model ID and measured resolution duration.

The correlation key is synthetic (`readiness:{model_id}`) because the readiness API is model-scoped rather than generation-request-scoped. The event is emitted only when a registered binding and valid model identity exist. Exception text, prompt content, paths and other private diagnostics are not included. Telemetry remains bounded and best-effort; readiness inspection does not dispatch inference and is not evidence of real model inference or universal compatibility.

Implementation: `aa01029ac20370bfe13c8c412b392ab922741419`; regression refinement: `de140cc4f13f634d80a4bc1e73b58e453e0facd1`; formatter-only test commit: `dd6d418370be25771295bab8ed0f6d6418259cd4`. Focused developer-local validation (65 passed, 17 subtests) was run at `de140cc`; the later formatter-only commit was not fully rerun at its own SHA. Batch H remains PARTIAL.

---

## Driver output-inspection event schema

The driver_output_inspected event MUST use component driver, outcome succeeded, include driver_id, omit reason_code and omit duration_ms because this event does not currently measure an inspection duration. For decoded_frames, the exact attributes are inspection_level, frame_decode_status=complete and a positive exact-integer decoded_frame_count. For container_and_timing, the exact attributes are inspection_level and frame_decode_status=unavailable_no_approved_video_decoder; decoded-frame counts are prohibited. Missing/extra attributes and contradictory projections are rejected before recording. Source and regression commits: 2efb12b9d3c68d53b0d74aa19b23d28578850fce, d5d78c50cc4611f0d03512b643f00b29e11eb321. Local validation is pending; Batch H remains PARTIAL.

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

Implementation provenance: production event-schema hardening is in `34120eeca1ec2a163c33102ace91739cc6884376`; accepted/rejected regression coverage is in `7a5cd63acb1ed24f7d7413948fc37683c65eb35c`; the locally validated assertion-classification correction is in `a76fb457b6cbd56be0b463468c7bd14c95a91363`. The correction changes the test expectation only; shared rejection of non-finite attributes remains the production behavior.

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

## 2026-12-17 — Batch H Reliability: complete asset lifecycle event schema (DEVELOPER-LOCAL VALIDATION PASS)

The three transient asset lifecycle event types now share a strict projection: `asset_manager` component, mandatory Driver identity, and exactly one attribute (`output_bytes`, exact integer >= 16). Published events require succeeded/no-reason; rollback events require cancelled-or-failed plus a stable reason; publication-failure events require failed plus a stable reason. The publication-failure event retains its dedicated schema error code. Regression coverage exercises valid publication/rollback and rejects extra attributes/reasons, missing Driver identity, missing reason and invalid outcome combinations.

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

## 2026-12-17 — Batch H Reliability: strict finalization and asset-publication failure event contracts (FOCUSED LOCAL VALIDATION PASS)

The bounded event schema now fails closed for `driver_output_finalized`: successful events require a complete, bounded output projection (minimum byte count, positive dimensions/frame count and finite FPS within the supported range) and no failure reason; failed events require a stable reason code and no attributes. `video_asset_publication_failed` requires the asset-manager component, failed outcome, stable reason code and a valid output byte count. Regression tests cover accepted and rejected payloads. Event delivery remains best-effort and cannot affect inference or publication outcomes.

Developer-local validation: **100 passed, 19 subtests passed**, one non-failing AnyIO `CallSpec2` deprecation warning; scoped Ruff check passed; targeted compileall and diff-check completed without diagnostics; final scoped Ruff format check passed with both files already formatted. Tests and Ruff/compileall ran at `0c165db6fd8fa2751b2296b7c76e5641666b8724`; the final formatting-only correction was separately format-checked at `0c3fc97a696e9047b6f3fa97a787393b3cc36a3b`. Batch H remains PARTIAL; this does not establish external process cancellation, real model-backed inference or universal family qualification.

---

## 2026-12-17 — Batch H Reliability: decoded output inspection and transient asset lifecycle events (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The execution registry now emits a bounded `driver_output_inspected` event only when accepted Driver diagnostics contain the supported AVI decoded-frame or MP4 metadata-only inspection profile. The event preserves the distinction between decoded frames and explicitly unavailable MP4 pixel decoding. The application-scoped Product service emits request-correlated transient asset publication, rollback and failure events using the actual Runtime/model/Driver identities. No asset ID, Conversation ID, path or media bytes are recorded. Event delivery remains best-effort.

Regression coverage exercises the inspection schema, successful publication, registration failure, successful rollback and rollback failure. Developer-local pytest, Ruff, Ruff format check, compileall and root diff-check are pending. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: Driver model and Runtime resolution events (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The execution registry now emits bounded `driver_model_resolved` and `driver_runtime_resolved` events after the exact registered Driver model-package and Runtime resolver hooks return valid projections. Events carry measured resolver duration, exact Driver/model/Runtime correlation and explicit ready/blocked status. A blocked projection is not represented as readiness success. Telemetry remains best-effort.

Added event-schema and successful model/Runtime resolution regressions. Developer-local pytest, Ruff, Ruff format check, targeted compileall and repository-root diff-check are pending. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: Driver Product-finalization events (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The execution registry now emits bounded `driver_output_finalized` events around the exact registered Driver's synchronous Product result finalizer. Successful events carry measured finalization duration and only bounded output metadata (bytes, dimensions, frame count and FPS); failure events carry stable failure categories. Event correlation uses the validated request, Runtime, model and Driver identities. Telemetry remains best-effort and cannot alter Product finalization behavior. This observes the Product projection boundary only; decoded-frame inspection and quality triage remain governed by VG-02.6.

Added success and fail-closed finalization telemetry regressions. Developer-local pytest, Ruff, Ruff format check, targeted compileall and repository-root diff-check are pending. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: bounded Driver progress events (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The execution registry now wraps the request's existing Driver progress callback without replacing its behavior: it calls the original callback with the exact values first, then attempts best-effort telemetry. Only exact integer percentages in the inclusive 0–100 range are recorded. Stage labels are normalized to the observability contract's fixed vocabulary; unknown values become `other`, and raw stage text is not retained. The progress event is correlated with the exact request, Runtime, model and registered Driver identities.

This does not synthesize or interpolate progress, infer completion percentages, or claim resolve/readiness/output-inspection/asset-publication event coverage. It does not change progress API state, Driver scheduling, inference output, cancellation or asset lifecycle. Local pytest, Ruff, formatting, compileall and diff-check for this increment remain pending.

---

## 2026-12-17 — Batch H Reliability observability composition

The production composition root MUST instantiate one bounded BoundedVideoRuntimeEventRecorder and inject it into the existing single VideoGenerationExecutionComposition. The exact recorder instance is retained in application state for trusted in-process diagnostics and regression tests. This activates the registry's existing dispatch/completion/failure/cancellation event stream in the production process without introducing a second registry, persistence layer, telemetry endpoint or external dependency.

The event recorder is process-local and best-effort; observer failures must not alter generation outcomes. This integration does not imply progress-stage/asset lifecycle telemetry, durable audit retention, external process termination, real model-backed inference or universal compatibility. Invalid event construction and observer delivery failures are both isolated as best-effort telemetry drops. Developer-local validation is pending.

---

## 2026-12-17 — Batch G process-group termination: macOS focused validation PASS

Developer-reported macOS validation (Python 3.14.6, pytest 9.2.0) after fast-forwarding `main` to `f17bd63`: the process-group, Diffusers adapter, stable-diffusion.cpp adapter and transcoder test modules passed **29/29**, with one non-failing AnyIO `CallSpec2` deprecation warning. Source commit `fb9dfb7`. This supersedes the earlier "macOS pending" status. Accelerator-kernel release, descendants that create their own session, Desktop Chat acceptance and real model-backed qualification remain unproven. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G managed Wan/CogVideoX process-group termination amendment

**Decision:** A request-owned video subprocess is cancelled only when its whole process group is gone, not when its leader exits.

**Consequence / evidence boundary:** Cancellation or timeout of Wan (stable-diffusion.cpp), CogVideoX (Diffusers) and output transcoding now terminates the whole request-owned POSIX process group through `agent/inference/video_process_group.py`: SIGTERM, a bounded wait for every member (not only the leader), SIGKILL escalation, and leader reaping that a repeated cancellation cannot interrupt. A descendant that creates its own session escapes the group. Release of accelerator kernels, ComfyUI-side execution, Desktop Chat acceptance and real model-backed qualification are not established. Batch G remains **PARTIAL**. Source commit `fb9dfb7a0ccdfa3b8d8629857db9cc7772560932`.

---

## 2026-12-16 — ComfyUI cancellation and quarantine local validation amendment

Developer-reported macOS validation at source HEAD `6855299c65b84750eea1266edfa14ef24df3ec56`: six focused ComfyUI execution/API/Product pytest modules passed **88 tests and 16 subtests**; scoped Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. This confirms the tested queue-level request cancellation and process-local quarantine regressions only; it does not prove external child-process or accelerator termination. Batch G remains PARTIAL.

---

## 2026-12-16 — ComfyUI cancellation-failure quarantine amendment

If a submitted ComfyUI job cannot be confirmed absent from the running/pending queue, the application-composed execution client is quarantined. Subsequent requests through that same client fail closed with `COMFYUI_EXECUTION_CLIENT_QUARANTINED`; explicit request cancellation surfaces `COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED`. This prevents a second submission from reusing the client while the previous job's terminal state is unknown. The quarantine is process-local, not durable across Backend restart, and does not terminate the user-owned ComfyUI server or prove child-process/accelerator termination. A focused regression is committed; local validation is pending.

---

## 2026-12-16 — Batch G ComfyUI request-scoped cancellation hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The ComfyUI execution API now cancels only the exact accepted prompt: remove its ID from the pending queue, request targeted interruption for the same ID, and confirm absence from running/pending queue state under a bounded deadline. It no longer issues a global interrupt. Empty HTTP 200 command responses are handled correctly. This is ComfyUI queue-level confirmation, not proof of OS child-process or accelerator-kernel termination. Regression tests are committed; developer-local pytest/Ruff/compileall/diff-check are pending. Batch G remains PARTIAL.

---

## 2026-12-16 — Managed ComfyUI request-scoped cancellation amendment

**Decision:** A ComfyUI execution cancellation MUST be scoped to the exact accepted `prompt_id`. The client MUST delete that ID from the pending queue, request targeted interruption for the same ID, and verify that the ID is absent from both running and pending queue projections within a bounded deadline. Global interruption is prohibited for request-scoped cancellation.

**Rationale:** A global interrupt can affect unrelated ComfyUI work. The queue and interrupt endpoints return empty successful responses in supported ComfyUI implementations, so command transport must validate HTTP success without requiring a JSON response body. Queue removal is the strongest evidence available through this API boundary.

**Consequence / evidence boundary:** The contract reports confirmation only when the exact job disappears from ComfyUI's running/pending queue. This is not a claim that arbitrary node-spawned child processes or accelerator kernels have terminated, and it does not permit terminating a user-owned ComfyUI server. Wan/CogVideoX continue to terminate and reap their owned subprocess process groups. Local validation is pending; Batch G remains PARTIAL.

---

## 2026-12-16 — Batch G Product lifecycle integration reconciliation

The managed Product lifecycle implementation now has explicit family boundaries:
- Wan: `backend/agent/inference/wan_video_product.py`
- CogVideoX: `backend/agent/inference/cogvideox_video_product.py`
- Managed ComfyUI: `backend/agent/inference/comfyui_video_product.py`
- Family-neutral request/dependency/error contracts and shared adapters: `backend/agent/inference/video_generation_product_orchestration.py`
- Application-owned Product dispatch, bounded progress admission, disconnect-aware task reaping and transient Chat asset publication/rollback: `backend/agent/inference/video_generation_product_service.py`

This supersedes earlier roadmap notes that still describe transient asset publication as API-owned or family orchestration as a single shared lifecycle body. The separate Native ComfyUI user-owned workflow path remains independent. Developer-reported macOS validation at source commit `d54110a`: **561 passed, 216 subtests passed**, one non-failing AnyIO warning. This does not prove external Runtime/process termination, real model-backed inference, production Runtime/hardware qualification, Desktop Chat acceptance or universal family compatibility. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G Product progress reservation same-ID fail-closed correction (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Progress reservation now permits reuse of a Request ID only when its existing record has a recognized terminal status. Existing active, queued, unknown or malformed records fail with 409 DUPLICATE_VIDEO_REQUEST and remain untouched; malformed state can no longer be deleted by the same-ID replacement path. Added regression coverage for queued, unknown, null and missing status values. Existing capacity/terminal-eviction behavior is unchanged.

This is a narrow reservation-integrity correction. Local pytest, Ruff, compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G bounded Product progress reservation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX now share a bounded progress-record reservation helper. Duplicate active request IDs are rejected before any eviction; expired terminal records are pruned; capacity pressure evicts only terminal records. If all 64 slots are occupied by active or non-terminal records, the request fails closed with HTTP-mappable 429 VIDEO_PROGRESS_CAPACITY_REACHED. Malformed status values are never treated as evictable terminal state. Added regressions for full-active capacity, terminal-only eviction and duplicate preservation.

Source commits: 11d26c802f64c9dffea2411c238cad1ad32e34fa, 11965961517e3c3a0fd5cb082e36b5d2b3a762c6, 0df018420192d6c92596d38c775d729deb732e32. Test commit: 5588a086ad026ba5aec61141b3f00ca4b865a8e8.

This is source/static-review evidence only. Local pytest, Ruff, compileall and git diff --check have not been run for these commits. No validation PASS or real inference/runtime qualification is claimed; Batch G remains PARTIAL.

## 2026-12-15 implementation update — Driver-owned readiness

Wan and CogVideoX readiness now uses the shared `backend/agent/inference/video_driver_readiness.py` projection, invoked by each registered Driver. Package resolution is injected from trusted Backend composition; signed Runtime resolution is obtained from the application-composed compatibility resolver. The Provider readiness API delegates registered managed Drivers to the execution registry, which validates the returned readiness projection against the immutable Driver descriptor. This keeps model/package/runtime ownership in the Driver integration boundary and removes Wan/CogVideoX family-specific readiness resolution from the API route.

The managed ComfyUI readiness path remains distinct because its catalog/template/node-package admission and request factory are a separate managed integration. User-owned Native ComfyUI remains outside this registry path. Developer-reported local validation: 105 focused Backend tests, scoped Ruff, targeted compileall and repository-root diff-check passed at `5b36909c93d72589ae799344b7e0f25eae1fcfdc`; see `docs/history/VALIDATION_LOG.md`.

This is readiness integration only. Generation request construction and Chat/API convergence remain open under UVG-10; it does not qualify real model-backed inference or universal compatibility.

---

## 2026-12-15 — Batch G Desktop Driver admission guard (DEVELOPER LOCAL VALIDATION PASS)

Chat Desktop now fails closed when a persisted Provider has no Driver ID or an unrecognized Driver ID; it no longer substitutes Wan for a null ID. The explicit admitted set is Wan, CogVideoX and managed ComfyUI. The native user-owned ComfyUI Product remains a separate integration and is not added to this managed Driver allowlist.

Developer-local validation passed **3/3** focused Flutter tests, targeted Flutter analysis (**No issues found**) and repository-root `git diff --check` at source HEAD `a75440e13216c650e1297272afc5bc9f5280e693`. This closes only the Desktop admission-guard slice. Production Wan/CogVideoX Driver-owned readiness and unified generation dispatch remain open; Batch G is not complete.

---

## 2026-12-15 — Generic Provider readiness dispatch correction (DEVELOPER LOCAL VALIDATION PASS)

The generic Provider readiness path is now reachable for registered Driver IDs other than CogVideoX, after the dedicated Wan/ComfyUI branches and before the CogVideoX-specific package/runtime resolver. It delegates to the execution registry's optional Driver-owned sync/async readiness contract, whose response is validated against the immutable registered descriptor. The correction removes the unreachable duplicate branch and prevents the CogVideoX fallback from intercepting future registered Drivers. Source commit: `3376bad32437609ae6315f50b3e34d8e085c7220`.

Developer-reported local Backend validation passed **85/85** focused Provider API, registry, CogVideoX and Wan tests; scoped Ruff and targeted compileall passed; repository-root `git diff --check` completed without diagnostics. This is focused API/contract regression evidence only. It does not complete Batch G or UVG-09/10 and does not qualify production model-backed inference or universal compatibility.

---

## 2026-12-15 — UVG-09 Driver-owned Provider candidate projection (DEVELOPER LOCAL VALIDATION PASS)

The sole `VideoGenerationExecutionRegistry` now exposes a read-only inventory-candidate projection that delegates candidate recognition to optional hooks on trusted application-owned Drivers. The CogVideoX Driver recognizes only pinned Hugging Face Safetensors T2V metadata with the exact CogVideoX transformer architecture and a 40-character revision. Provider registration stores this Driver candidate without invoking the package resolver; exact package completeness and signed Runtime readiness remain separate readiness gates. Unknown Safetensors video models remain representable as blocked Providers with a null Driver, and multiple candidate Drivers fail closed as ambiguous. This is a narrow UVG-09 source increment; the generic cross-Driver API/Chat contract and full Batch G acceptance remain open. Developer-reported local Backend validation passed: 67 focused unittests, scoped Ruff, compileall and repository-root git diff-check. Exact local HEAD SHA was not supplied; see `docs/history/VALIDATION_LOG.md`. This does not complete UVG-09/10 or qualify production model-family inference. See the UVG-01 roadmap and Video Generation Execution Contract.

---

## 2026-12-14 — Batch G TCP disconnect regression race correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-local validation exposed a race in the TCP regression: the fake execution client's cancellation event is set inside its `CancelledError` handler before the parent API coroutine resumes from `await execution_task` and writes the terminal progress record. The test asserted the record immediately after observing that child event, so it could observe the legitimate intermediate `running` state. The same run also reported Ruff I001 for the third-party import grouping.

The test now waits, with a bounded five-second monotonic deadline, for the API-owned progress record to leave `running` before asserting `cancelled` / `client_disconnected`; timeout produces an explicit failure. The third-party imports were regrouped for Ruff. Production API behavior is unchanged. Correction commit: `f4b44445e7e1ff374405069b09626faf0eb2f5f9`. Rerun of focused/wildcard tests, Ruff, compileall and diff-check is pending; no PASS is claimed.

## 2026-12-14 — Batch G real TCP disconnect integration regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a loopback TCP integration regression using the pinned Uvicorn server and a real HTTP/1.1 client socket. The test submits the native workflow execution request, waits until the fake ComfyUI execution client starts, closes the client connection, and asserts that Uvicorn/ASGI propagates the disconnect to the route, the child execution task receives cancellation, and progress reaches terminal `cancelled` / `client_disconnected`. The fake execution client deliberately blocks; this validates transport-to-ASGI cancellation propagation, not a live ComfyUI process or model inference.

Source commit: `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`. Developer-local Backend tests, Ruff, compileall and root diff-check are pending. No PASS is claimed. This is the next transport integration slice beyond the existing in-process ASGI `http.disconnect` regression.

## 2026-12-13 — ADR-144 user-owned ComfyUI execution amendment (APPROVED)

The product owner clarified that ComfyUI must operate as the shared execution engine for all compatible image-generation and video-generation model families, and that model/catalog/workflow/Node selection belongs to the user rather than MYAGENT. This amendment supersedes earlier ADR-144/Batch F wording that made application-owned workflow templates or node-admission catalogs mandatory for the user's ComfyUI execution path.

MYAGENT must connect to the user's selected ComfyUI environment and execute the user's selected native workflow. Model families, model weights, model catalogs, workflow definitions, core nodes, Custom Nodes and their dependencies are user-owned choices. MYAGENT must not maintain a model-family allowlist or require a release-published template for every family. The same ComfyUI integration must serve both image and video tasks; the current T2V-only route is an incomplete implementation checkpoint.

In Trusted Local mode, user-installed Custom Nodes may be enabled only through explicit opt-in. This runs third-party code with the user's local account privileges and makes no OS sandbox, network-egress or filesystem-isolation claim. MYAGENT remains responsible for bounded local API transport, process lifecycle when it launches the user's ComfyUI Runtime, request cancellation/deadlines, output integrity and its own Workspace boundary.

Application-owned node/workflow catalogs and UMRP package acquisition remain optional facilities for users who choose MYAGENT-managed installation. They are not a mandatory admission authority for user-owned ComfyUI workflows. Existing source still contains such mandatory template/catalog gates and must be migrated in follow-up implementation; this amendment does not claim that migration is complete.

The first source increment enables Trusted Local Custom Node opt-in at process launch. Developer-local validation PASSED: 6 launch-plan tests, 8 local-host tests, 15 process-supervisor tests and 201 ComfyUI wildcard tests; targeted Ruff, compileall and root diff-check passed. The focused suites overlap with the wildcard suite; exact local HEAD SHA was not supplied. See ADR-147 in docs/03_ARCHITECTURE_DECISIONS.md for the canonical decision and implementation status.

## 2026-12-13 — Batch G workflow-catalog ownership and composition gate — ACCEPTED

The Backend now has an explicit pre-startup registration boundary for the ComfyUI workflow-template catalog. Registration accepts only the typed `ComfyUIWorkflowTemplateCatalog`, rejects duplicate registration, and rejects registration after the video execution lifecycle has started. Both ComfyUI composition paths require the exact catalog object registered in application state; passing a different or unregistered catalog fails closed before the Driver composition is built.

Developer-reported validation after source commit `a63d82196809be689a36815c183c2ab2a0e2c03b`: 9 lifecycle tests and 201 ComfyUI wildcard tests passed; targeted Ruff passed; targeted compileall and root diff-check completed without diagnostics. Exact commands and warning context are recorded in `docs/history/VALIDATION_LOG.md`. The developer did not include the exact local HEAD SHA.

Acceptance is limited to workflow-catalog ownership and composition integrity. It does not populate a production Release catalog or establish Runtime activation, managed model/artifact inventory, model-backed inference, or native OS isolation.

## 2026-12-13 — Batch G workflow-template and package-closure admission gate — ACCEPTED

The ComfyUI Product Composition path now requires a non-empty, valid workflow-template catalog with at least one eligible `task=video`, `mode=text_to_video` template. For eligible templates, required node packages must resolve through the node-admission catalog before Driver composition proceeds. Missing template capability or unresolved package closure fails closed; the Driver builder is not invoked on the empty-template rejection path.

Developer-local validation was reported on `dec3aceeb31bd36918ce275b0c63f45f648b5e2b`: 7 lifecycle tests and 201 ComfyUI tests passed; targeted Ruff, compileall and diff-check passed. See `docs/history/VALIDATION_LOG.md`.

Status is limited to the admission/composition gate. It does not assert that production workflow or package catalogs are populated, that a real Runtime/model inventory is registered, that inference works, or that Trusted Local provides OS isolation. Those ADR-144 requirements remain open.

## 2026-12-13 — Batch G Product Integration composition increment — ACCEPTED

Developer-local validation passed on `9ac492007f2288942e94f4867c324c86200a6a01`: 6 lifecycle tests, 3 ComfyUI API tests and 201 ComfyUI wildcard tests passed; targeted Ruff, compileall and diff-check passed. The acceptance is limited to requiring the request factory and readiness resolver for ComfyUI Driver registration and preventing generic registration from bypassing the product composition. See `docs/history/VALIDATION_LOG.md`.

This does not establish full production integration under ADR-144. Runtime activation, exact model/artifact inventory, versioned workflow and node-package catalogs, model-backed inference, and native OS isolation remain separate requirements. No production generation capability is claimed.
## 2026-12-13 — Batch G Product Integration: atomic ComfyUI product registration (ACCEPTED)

The release-owned Backend composition boundary now requires the universal ComfyUI Driver and its API-facing request/readiness authorities to be configured together. Both ComfyUI composition hooks require callable request and readiness resolvers before Driver registration, publish those callbacks only after registry registration succeeds, and the generic video Driver registration hook rejects direct ComfyUI registration. This prevents a registered Driver from being mistaken for a usable Provider/API product while its request/readiness bridge is absent.

This is a composition-integrity gate, not production model support. It does not create Runtime identities, model artifact records, workflow templates, node-package records or local paths. With no exact release-owned catalogs and model/runtime inputs, ComfyUI remains unregistered by default and generation remains fail-closed. Developer-local Backend validation is pending.
## 2026-12-13 — Bind ComfyUI managed data namespace into process identity (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend process launch specification now requires one existing MYAGENT-owned ComfyUI data root containing non-symlink `models/`, `input/` and `output/` directories. The exact data-root path participates in the filesystem-scope fingerprint, so an attestation cannot be reused after changing the data namespace. This closes the path-identity gap between the managed artifact resolver and process launch contract. It does not implement a native launcher, mount these paths, or enable Runtime execution; local validation is pending.

# ADR-144 — Universal Video Model-Family Driver Architecture

**Date:** 2026-12-11

## Batch F — Universal ComfyUI capability resolution (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Workflow templates now declare exact model-architecture, artifact-format and execution-mode selectors in addition to image/video task and reviewed node-package closure. The template catalog resolves a compatible template only when all four dimensions match exactly and exactly one template is eligible. Empty legacy selector declarations remain available for explicit version lookup but are never selected by capability resolution. Selector declarations participate in the immutable template fingerprint.

This is a model-capability contract, not a hard-coded family allowlist: architecture identifiers come from trusted model inventory, and new compatible architectures are onboarded by reviewed template/catalog records. Ambiguous templates and unsupported combinations fail closed. No production model-family template catalog, Runtime host, image/video Driver registration or model-backed inference is added by this increment. Local tests, Ruff, compileall and root diff-check are pending.

**Status:** Batches A–D retain accepted focused local Backend source-validation evidence. The former UVG-08 ComfyUI video blocked decision is historical and is superseded as forward product scope by the Trusted Local ComfyUI MVP: one shared engine for all compatible image/video model architectures, with exact versioned templates and reviewed node-package closures. Existing ADR-146 foundations remain non-production until Runtime lifecycle, API/Driver composition and model-backed qualification pass. Exact missing workflow/API, node allowlist, model manifest, signed Runtime, execution-boundary, output/provenance and adversarial prerequisites are recorded in `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`. Batch E / UVG-07 remains PARTIAL as described below. Batch E / UVG-07 remains **PARTIAL**. The CogVideoX Driver, strict package resolver and distinct Backend generation endpoint are source-implemented; the earlier Backend API integration selection passed 86/86 focused tests, scoped Ruff, targeted compileall and diff-check. A subsequent restricted Chat bridge is now source-committed: Provider-store Driver identity persistence with v1 compatibility, exact package/signed-Runtime readiness and preflight fingerprints, a capability-schema-driven Flutter preflight, dedicated CogVideoX dispatch and dispatch-time fingerprint drift rejection. The latest Backend/Desktop bridge changes and the added positive CogVideoX API-to-Chat-asset lifecycle regression are not yet developer-locally validated; no PASS is claimed for that slice. Exact production model/package evidence, active signed Diffusers CUDA Runtime closure/probe, real CUDA inference and decoded-frame/visual/provenance acceptance remain open. No CogVideoX production support is advertised.
## Batch F scope clarification — Universal ComfyUI image/video engine (2026-12-13)

**This requirement supersedes the earlier UVG-08 decision as the forward product scope.** Batch F is not a single-family integration and must not ask the product owner to select Wan, Wan 2.2, or another first model family as a prerequisite to the architecture.

MYAGENT MUST deliver ComfyUI as a shared managed execution engine for **all compatible image-generation and video-generation model families** represented by exact, reviewable model/package/runtime capabilities. The common ComfyUI path is model-family neutral: one managed Runtime/process lifecycle, one node-package admission and installation lifecycle, one workflow catalog/compiler/execution transport, one output/provenance boundary, and reusable Driver integration. The same execution service supports both `image` and `video` templates.

“Universal” does not mean that arbitrary upstream checkpoints or arbitrary workflows become executable automatically. Each compatible model/task/mode combination still requires an application-owned, versioned workflow template and exact model artifact roles, required node-package dependency closure, Runtime compatibility, parameters, output schema and provenance. Those declarations are data/catalog entries, not a hard-coded family-name allowlist or a separate bespoke engine implementation per family. New compatible families must be onboarded by reviewed manifests/templates/package records without adding another Driver registry or duplicating the process/API stack.

The initial delivery scope includes both image and video paths, model discovery/capability resolution, approved core and reviewed Custom Node packages, managed local ComfyUI Runtime lifecycle, execution, progress/cancellation, image/video artifact retrieval, output inspection and Provider/API/Chat integration. The MVP may use a **Trusted Local ComfyUI** execution mode and therefore does not claim App Sandbox network-egress or filesystem-isolation qualification. This product-mode decision does not authorize arbitrary caller-supplied workflow JSON, unreviewed Custom Nodes, shell commands, remote URLs, or unbounded filesystem access. Existing UMRMP consent, package provenance, exact artifact verification, bounded execution, and output validation remain in force.

The historical UVG-08 blocked-decision record remains evidence of the prior implementation state and its security analysis; it is **not** the forward scope or a reason to keep ComfyUI video permanently unregistered. Its no-Driver/no-capability statements describe the state before this scope clarification. Readiness must remain fail-closed for any individual model/template/runtime combination that has not passed its own exact gates. Overall Batch F completion requires representative image and video model-backed end-to-end acceptance plus proof that additional compatible families can be onboarded through catalogs without changing the common engine.

**Parent:** ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration
**Related:** ADR-145 — Video Generation Resource-Aware Scheduling
**Normative contract:** `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md`
**Implementation plan:** `docs/roadmap/UVG-01_UNIVERSAL_VIDEO_MODEL_FAMILY_SUPPORT.md`

## Decision

MYAGENT video generation MUST be model-family- and engine-neutral in its common registration, capability resolution, API and Chat routing. Each supported family/engine MUST be implemented as a separately qualified, application-owned Driver/Adapter registered through the existing `VideoGenerationExecutionRegistry`. The common path resolves exact model identity, package/artifact manifest, task/mode capabilities, Runtime identity/version, host target and readiness before one-shot dispatch.

The common path MUST NOT gate models using family-name regexes or a compiled list of model families. A model without a qualified Driver, complete package, compatible Runtime or supported host remains blocked with a stable, actionable reason; it is not marked ready and is not rejected with a misleading Wan-only message.

Runtime discovery, trust, consent, provisioning, installation, activation, rollback and recovery MUST reuse existing UMRMP and Runtime lifecycle authorities. No parallel Runtime registry, installer, trust root, consent flow or remote fallback is introduced.

## Context

ADR-124 establishes model-agnostic local video generation and exact model/revision/artifact/mode/Runtime/host resolution. The existing VG-02.A implementation added a typed one-shot execution primitive, and VG-02.E added a cross-model fixture matrix. Neither migrates the production Wan route or completes real CogVideoX/ComfyUI video integration.

The Provider store now persists opaque model identities without a family regex; Wan identification and artifact/source constraints live in the Wan Driver. The legacy Wan registration endpoint delegates to that Driver validator until UVG-09 generalizes Provider/API/Chat selection. The documented Wan path is the existing stable-diffusion.cpp route; CogVideoX is a separate Diffusers path with distinct host/package constraints and incomplete production Chat asset integration; the ComfyUI adapter is T2I-only.

## Rationale

A family name is not a reliable compatibility contract. Model packages differ in exact artifacts, sidecars, task modes, parameter constraints, dependency closure, runtime interface, host requirements and output behavior. Explicit Driver declarations plus exact package/Runtime/host evidence provide extensibility without trusting model metadata as executable authority.

Separating model download, package verification, capability resolution, Driver availability, Runtime lifecycle, readiness and generation prevents a downloaded model from being represented as executable before all requirements are satisfied.

## Consequences

- Wan, CogVideoX, ComfyUI video and future families require separate Drivers and independent qualification; listing a family is not a support claim.
- The existing typed execution contract remains the single dispatch primitive and is extended/wired rather than duplicated. Its registry is keyed by unique application-owned Driver ID, supports multiple Drivers per Runtime, snapshots descriptors at registration, resolves against immutable declarations, rejects ambiguous matches, and validates Driver/host/artifact provenance on results.
- Model component discovery moves from common family-specific filename patterns to exact manifest/role-based resolution.
- Provider registration becomes Backend-authoritative and records canonical identity/readiness rather than deciding support from a model-name regex.
- API and Chat become capability-driven and family-neutral.
- Existing Wan scheduler, progress, cancellation, output conversion/inspection and Chat asset ownership remain mandatory compatibility constraints.
- Unsupported models receive precise readiness states and remediation guidance.
- No arbitrary model execution, user-supplied code/workflow execution, unrestricted ComfyUI workflow, implicit fallback or unqualified accelerator is enabled.

## Backend composition

`backend/main.py` owns one `VideoGenerationExecutionComposition` and exposes its single `VideoGenerationExecutionRegistry` through application state. Trusted Backend startup code may call `register_video_generation_driver()` before lifespan startup. Lifespan seals registration before serving requests; late registration fails closed. The new `ComfyUIVideoDriverComposition` binds the universal ComfyUI video Driver to one `ComfyUIProcessSupervisor`, verifies that the workflow execution HTTP client uses that exact supervisor's synchronous ownership predicate, requires the discovery and execution clients to target the same loopback endpoint, and binds every launch specification to the request's exact signed Runtime version/candidate fingerprint. `configure_comfyui_video_driver()` additionally requires the exact release-owned node-admission catalog already registered in app composition and an explicitly supported execution posture. The process supervisor is closed during Backend shutdown. No Driver is registered by default: the current native XPC Host advertises no usable Trusted Local or sandboxed launch capability, and production model/template/package records remain unpopulated. This composition seam does not claim model-backed execution. Wan and CogVideoX remain registered in the same sole registry; the ComfyUI Driver is added only when the release composition supplies and qualifies all authorities.

## Security and reliability constraints

Downloaded model metadata and workflow files remain untrusted. Only application-owned Drivers execute. Artifact paths/digests are verified; Runtime probes are source-specific; accelerator qualification requires exact Runtime/model/host evidence. Driver execution is bounded, cancellable and observable, with no shell-based arbitrary execution, no Workspace mutation authority and no silent retries.

## Migration and acceptance

Implementation is tracked in UVG-01 through UVG-13. Existing production routes remain active until their individual migrations pass local direct/regression/API/Desktop validation and exact model-backed acceptance. Contract fixtures do not count as real inference evidence. The final supported matrix is published per model revision × mode × Driver/Runtime build × host target.

Batch A adds the canonical package/capability schema and source inventory. Batch B adds the family-neutral Driver descriptor, deterministic single-registry resolution, duplicate/ambiguity rejection and exact result provenance. Batch C adds exact manifest-to-inventory identity binding, typed required/optional component readiness, package-root artifact verification and dispatch-time drift revalidation; its focused Backend validation is accepted. Batch D adds the Wan Driver, exact sidecar provenance, Runtime-identity-bound executable resolution and API dispatch through the same registry; its focused local Backend validation is accepted. Batch E adds a partial CogVideoX Diffusers Driver and registers it in the same composition. Its Provider/readiness/preflight/dispatch Chat bridge and a positive API-to-Chat-asset lifecycle regression are source-committed; the latest bridge slice still awaits developer-local validation. Exact production model/Runtime qualification, real CUDA inference and decoded-frame/visual/provenance acceptance remain open. Batch F / UVG-08 records the explicit blocked-decision alternative for ComfyUI video; it remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED` until the prerequisites in `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md` are met. Overall architecture acceptance remains open until all required batches and exact model-backed gates pass.


## Batch F / UVG-08 — ComfyUI video blocked decision

The repository's `ComfyUIManagedInferenceAdapter` remains a fixed core-node T2I adapter. Its executable task matrix is only `safetensors + text_to_image`; `generate()` returns `TASK_UNSUPPORTED`, and the implementation does not invoke the ComfyUI server/API or load workflow JSON/custom nodes. The historical immutable upstream source pin `v0.46.4` / `4fcb66254e833ef1f22a81f8bcdd033b57579618` is source selection only and does not establish a video workflow/API schema or an admitted signed Runtime.

Batch F therefore selects the UVG-08 permitted **documented blocked decision** rather than widening T2I behavior or registering an unqualified video Driver. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`. The exact missing prerequisites and re-entry criteria are recorded in `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md`. No Provider/API/Chat route, Runtime lifecycle, Wan path or CogVideoX path is changed. This does not close overall ADR-144 acceptance.


## 2026-12-12 — Batch F ComfyUI ecosystem integration requirement (ADR-144)

The product requirement is broader than the initial UVG-08 blocked-video slice: MYAGENT must provide a managed ComfyUI integration for compatible image and video model families, including workflows that require reviewed Custom Nodes. This work remains **Batch F under ADR-144**. Existing ComfyUI compiler, catalog, package and UMRP foundations are dependencies within this batch; their historical association with other documentation does not move the implementation to another ADR or batch.

The UVG-08 blocked decision remains the accurate capability state until the managed ComfyUI lifecycle, native host isolation, exact Runtime/package/model evidence, output/provenance checks and model-family Driver registration pass their acceptance gates. The dedicated XPC scaffold described below does not enable process launch, Custom Node execution or any ComfyUI image/video Driver.

## 2026-12-12 — ADR-146 ComfyUI compiler hardening progress

The forward ComfyUI integration now has source increments for bounded loopback read-only API discovery, typed workflow compilation, descriptor-relative managed artifact verification and complete bounded input-socket schema pinning. The latest compiler increment preserves full required/optional socket configuration and COMBO options, validates numeric bounds/step and combo membership, and binds node-schema fingerprints into the canonical graph fingerprint.

These are not a ComfyUI video Driver or production support claim. The UVG-08 blocked state remains the correct executable capability state: `VIDEO_DRIVER_NOT_REGISTERED`. Trusted extension admission, workflow catalog, authenticated MYAGENT-owned process/API lifecycle, exact model and signed Runtime qualification, output/provenance inspection, Driver/Provider/Chat integration and adversarial/model-backed acceptance remain open. The legacy T2I adapter and Wan/CogVideoX paths remain unchanged.


The compiler also supports explicitly admitted path-bearing COMBO model-loader sockets: it accepts only a resolver-issued managed reference and requires the resolved relative filename to exist in the exact admitted option set. This closes the safe model-selector case without accepting arbitrary strings or paths. Focused regression source is committed; local validation remains pending.


## 2026-12-12 — ADR-146 node admission and workflow template catalog foundations

Source now includes immutable data models for application-reviewed node-package records and versioned MYAGENT workflow templates. Package identity binds exact source revision, license/provenance, file inventory, dependency closure, declared capabilities and node schemas; the catalog resolves only exact package/dependency fingerprints and verifies selected live schemas. Templates bind exact versioned graph structure and parameter sets, and their fingerprints are included in compiled workflow identity.

No production package or template entries are populated. This does not verify installed files, create package provenance, install or execute Custom Nodes, establish process isolation, or register a ComfyUI Driver. The catalog source increment is pending developer-local validation. The preceding 49-test ComfyUI focused suite passed on `136f72400cdbdcb9ea038627cb034b10b37e57e4`; that evidence predates this increment. ComfyUI video remains blocked with `VIDEO_DRIVER_NOT_REGISTERED`.


The two catalog foundations are now composed by one immutable `ComfyUIWorkflowCatalog`. Resolution binds exact installed package IDs, versions and fingerprints for the complete declared dependency closure, validates the selected live node schemas, and carries the combined node-admission/workflow-template catalog fingerprint plus the exact template fingerprint into `ComfyUIWorkflowSpec`. The compiler includes both values in the canonical graph fingerprint, so a change to reviewed/revoked policy evidence or catalog revision invalidates the previous graph identity. This remains source-only and requires local validation; no production catalog records or execution path are enabled.


## Batch F implementation increment — ComfyUI process-supervisor boundary

The Backend now has a typed supervisor boundary in `backend/agent/inference/comfyui_process_supervisor.py`. Process launch is delegated exclusively to an injected native host; Backend subprocess fallback is prohibited. The launch and attestation bind exact Runtime, node-set and filesystem scope, and every ComfyUI execution API ownership check can call the supervisor's synchronous `is_owned_process()` predicate. Required native capabilities include verified helper identity, sandboxing, network-egress denial and filesystem-scope enforcement; Custom Node mode additionally requires an explicit host capability.

This is not the native Helper/XPC implementation and does not qualify an executable Runtime, package catalog, workflow template or model family. The production ComfyUI host and Driver registration remain unavailable. Batch F remains in progress under ADR-144; the prior `VIDEO_DRIVER_NOT_REGISTERED` blocked state remains accurate until the full gates pass.


## Batch F — Native macOS ComfyUI host boundary audit (2026-12-12)

The existing Offline Runtime XPC Service/Worker is not reusable as the ComfyUI process host: its fixed Worker allowlist covers only Python environment creation, verified wheel installation and environment validation; its production Release/Profile command execution is disabled; and its entitlements do not establish a ComfyUI local server channel or exact Runtime/node/model filesystem scope. Batch F therefore keeps that XPC subsystem unchanged and requires a separate ComfyUI-specific XPC host/protocol.

The new host must pass signed Release-build and adversarial macOS tests for exact helper identity, inherited child sandbox, network-egress denial with a narrowly designed local control channel, exact filesystem scope, process-incarnation attestation, cancellation, termination and orphan reaping. A broad App Group, loopback-only endpoint, or ComfyUI offline flag is not accepted as proof of these controls. No host capability, Custom Node execution, or ComfyUI image/video Driver is enabled by this audit. See docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md §11.7.


## 2026-12-12 — Batch F dedicated ComfyUI XPC service scaffold

A dedicated `ComfyUIHostService.xpc` target, Runner client and bounded versioned request/capability protocol are source-implemented under Batch F / ADR-144. The XPC peer identities are pinned to the service bundle ID and expected Team ID in opposite directions. The helper has App Sandbox only, with no network entitlements or App Group. Launch identity binds Runtime, node-set and filesystem-scope fingerprints.

The service intentionally returns all isolation capabilities as false and rejects launch/cancel/stop operations with `COMFYUI_HOST_ISOLATION_NOT_QUALIFIED`. It starts no ComfyUI process and enables no Custom Nodes or Drivers. This is a fail-closed IPC scaffold, not the native process host. Signed Release and adversarial isolation acceptance remain mandatory.


## 2026-12-12 — Batch F ComfyUI common video-output inspection integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The model-family-neutral `ComfyUIWorkflowExecutionService` now runs every returned video artifact through the existing `inspect_video_output()` contract before returning a successful workflow result. Inspection runs off the asyncio event loop, sequentially to bound CPU/memory pressure, and the total video-artifact batch is capped at 512 MiB. The immutable result carries typed container, codec, dimensions, frame count, FPS, duration and inspection-depth evidence. Unsupported/malformed formats (including WebM, which the common inspector does not support) fail closed; this does not register a Driver or change `VIDEO_DRIVER_NOT_REGISTERED`.

Source commit: `0a90cedf4df8c9cb7b4fd1613fbaddefb4219d1c`. Added focused regressions for valid MP4 inspection and rejection of unsupported WebM. Developer-local ComfyUI tests, Ruff, compileall and root diff-check are pending; no PASS is claimed. This increment does not establish a ComfyUI Runtime, process host, production workflow/template catalog, model-backed video generation or visual-quality acceptance.

## Batch F — ComfyUI common video-output inspection integration

The shared ComfyUI workflow execution composition now invokes the repository's common bounded video output inspector for every video artifact before returning a successful result. It rejects malformed or unsupported video formats, records typed metadata evidence, moves parsing off the event loop and bounds aggregate artifact bytes. Focused source regressions are committed at `0a90cedf4df8c9cb7b4fd1613fbaddefb4219d1c`; developer-local validation is pending. This does not register a ComfyUI video Driver or satisfy Runtime/host/model/workflow qualification. UVG-08 remains blocked with `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Batch F ComfyUI video-inspection evidence hardening

The typed ComfyUI video inspection result now enforces cross-field consistency instead of validating each metadata field independently. Container, media type, extension and codec must match the common inspector's supported MP4 or AVI profile; inspection depth and decode status must match the actual parser path; AVI retains its stricter decoded-frame bounds; and FPS × duration must agree with frame count within a narrow numeric tolerance. Invalid mappings, booleans masquerading as numbers, non-finite/overflowing values and unsupported claims fail closed. This strengthens the output contract only and does not qualify a model, Runtime, host or Driver. Local validation is pending.


## 2026-12-12 — ADR-144 Batch F video-inspection evidence validation

The strict ComfyUI video-inspection evidence implementation (source commit c4731c80aff6f86e9de9246a29f60f1217df9bf7) has developer-reported local validation on main 7d7bc2b5b5bd8797010919814c563ef8e398c181: 144 focused ComfyUI tests passed, targeted Ruff passed, compileall completed without diagnostics, and root diff-check completed without diagnostics. This accepts the output evidence contract increment only; it does not qualify a production video model-family Driver or runtime.

## Batch F — Native ComfyUI host network-isolation decision (2026-12-12)

The dedicated `ComfyUIHostService.xpc` is an IPC scaffold only, not a qualified ComfyUI process host. Its current entitlement set is App Sandbox without network client/server permissions. The stock ComfyUI HTTP control API requires a TCP listener and a local client path; granting the macOS App Sandbox network client/server entitlements is not a loopback-only egress policy. Apple's TCP entitlement semantics restrict connection initiation, not data flow, and do not provide a per-destination allowlist.

Therefore Batch F MUST NOT enable ComfyUI launch or Custom Node execution by merely adding network entitlements or relying on loopback binding, origin middleware, proxy settings or `--offline`. The current service remains fail-closed and the Backend supervisor must continue to reject an unqualified host.

The next implementation step is a supported macOS network-isolation architecture proof that demonstrates (in signed Release and adversarial tests) the required MYAGENT↔ComfyUI local control channel while denying direct network egress from ComfyUI, Custom Nodes and their subprocesses. Exact filesystem scope, process-incarnation attestation and bounded cancellation/orphan cleanup remain independent required gates. If no supported architecture can prove this split, Custom Node execution remains unavailable; the security boundary must not be weakened to achieve compatibility.

Normative details and re-entry criteria: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.11. Apple entitlement references are recorded there. This is a blocker decision, not a claim that macOS isolation or ComfyUI execution has been implemented. `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## Batch F — macOS network isolation architecture spike (2026-12-12)

The generic Network Extension Content Filter is not selected as the default MYAGENT host dependency: macOS deploys content filters as System Extensions, and Apple's NEFilterManager documentation restricts product-build filter configuration to supervised devices. That does not satisfy the general consumer desktop distribution target without changing product scope.

The preferred candidate for a test-only proof spike is an inherited App Sandbox child plus a private AF_UNIX ComfyUI API endpoint. The dedicated XPC service remains the parent authority, has no network client/server entitlement, and launches no production process. A child would inherit the XPC service sandbox; for App Store helper tools the child target must use exactly the documented App Sandbox + inherit entitlement pair. The ComfyUI aiohttp server may be adaptable to `UnixSite`; the XPC service would proxy fixed API operations over XPC and connect locally to the private socket. No broad App Group or loopback TCP path is part of this candidate.

This is a hypothesis, not a selected production architecture. Apple documents sandbox inheritance and aiohttp documents UnixSite, but no authoritative source establishes that AF_UNIX works under this exact sandbox while AF_INET/AF_INET6 TCP/UDP/DNS are denied. The prototype must prove the positive local path and negative egress paths in a signed Release build, including subprocess/grandchild attempts, inherited descriptors, actual child entitlements, exact filesystem scope and bookmark behavior. Dynamic sandbox rights granted after parent launch are not assumed to flow to children; the child must establish approved bookmark scope itself or use staged container-owned assets.

The next increment is a dedicated test-only proof harness with no production launch API. The existing XPC service remains fail-closed, and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged. Normative criteria: protocol §11.12.


## 2026-12-12 — Test-harness boundary refinement

The next implementation is a test-only executable/fixture, never a production launch operation. It must execute with the actual signed Release ComfyUI XPC sandbox profile, prove a private AF_UNIX positive control and kernel-level denial of active IPv4/IPv6 TCP, UDP, DNS/network, raw-socket and grandchild attempts, then verify exact filesystem/bookmark scope, descriptor inheritance and lifecycle cleanup. A timeout/refusal/wrapper rejection is inconclusive, not sandbox-denial evidence. The fixture has fixed compiled probe operations and no arbitrary command/path inputs. If the production sandbox profile cannot be exercised without weakening or duplicating the production boundary, stop; keep the service fail-closed and `VIDEO_DRIVER_NOT_REGISTERED`. Normative matrix: protocol §11.12.


## 2026-12-12 — Isolation evidence evaluator (TEST-TARGET ONLY)

A pure Swift evidence-shape evaluator and focused XCTest cases now define fail-closed acceptance for future host-isolation observations. It pins the XPC service identity, expected Team ID and child executable identifier; requires Release configuration and the no-network/no-App-Group inherited sandbox posture; and rejects incomplete or ambiguous probe outcomes. This evaluator does not collect or authenticate OS evidence and does not qualify the candidate architecture. A real test-only execution path under the signed Release XPC sandbox is still a prerequisite. Production launch remains disabled; `VIDEO_DRIVER_NOT_REGISTERED` is unchanged.

## 2026-12-12 — Batch F isolation evidence evaluator validation

Developer-reported local Xcode test run on `ee930f4733ec435a57ef491ae7b62d166ae1c230` completed with **TEST SUCCEEDED**. The RunnerTests suite and all seven ComfyUI isolation evidence evaluator tests passed. This accepts the test-only evidence-shape classifier and existing fail-closed XPC protocol tests; it does not qualify a signed Release process host, network-egress denial, AF_UNIX control path, filesystem confinement, Custom Node execution or any ComfyUI Driver. The next gate remains the real test-only proof harness specified in protocol §11.12. `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-12 — Batch F isolation harness execution-path blocker

Source inspection found that the current shared Runner scheme runs hosted RunnerTests in Debug, with the Runner application as TEST_HOST. The ComfyUI XPC service target has only Debug/Release configurations, a single production entitlement file and no test-only probe entry point. Its exported XPC methods remain limited to capabilities and fail-closed launch/cancel/stop. The existing isolation evaluator is a synthetic evidence-shape model inside RunnerTests, not a process or syscall harness.

A Runner-hosted test cannot establish behavior inside the XPC service sandbox. Do not add a generally callable production diagnostic method or a copied helper entitlement profile to make the tests appear to pass. The next step is an auditable test-execution design that can run fixed probes under the exact signed Release service sandbox without expanding the production API or weakening/duplicating its security boundary. Until then, host capabilities remain false, Custom Node execution remains disabled, and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged. See protocol §11.12.2.


## 2026-12-12 — Batch F XPC isolation harness execution-path design resolution

A candidate test path now reuses the existing ComfyUIHostService target and its actual Release entitlement file/configuration, with a compile-time-only probe method enabled exclusively for a dedicated Release test invocation. A separately built production Release archive is the comparison authority for normalized signed entitlements, service identity, designated requirement and XPC bundle metadata. The test XPC service—not RunnerTests—must execute the fixed syscall probes. The test executable will differ from the production executable; only the signed sandbox profile and service identity are claimed equivalent, and the test build must never be shipped. This resolves the design question in protocol §11.12.2–§11.12.3 but is not implemented or validated. No production capability changes; ComfyUI video remains VIDEO_DRIVER_NOT_REGISTERED.


## 2026-12-12 — Batch F first same-target Release XPC probe slice (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a compile-time-only XPC probe method to the existing ComfyUIHostService protocol/target and Runner client. Under the dedicated `ComfyUIIsolationTests` Release scheme, the method returns the service PID and its own signed identifier/Team ID and performs a fixed AF_UNIX socketpair round-trip inside the service process. A script runs this scheme, builds an ordinary production Release archive without the probe condition, and compares signed entitlements, designated requirement, signing identity and XPC bundle metadata. This is only an identity/AF_UNIX positive-control smoke probe; it does not collect sandbox violation attribution or test network/filesystem/child-process isolation. Local Xcode and signed-archive validation are pending. Production capabilities remain false; ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Batch F Security.framework compile correction

The first developer-local Release XPC isolation-script run exposed a Swift SDK type mismatch at the test-only service identity probe: `SecCodeCopySelf` returns `SecCode`, but the imported `SecCodeCopySigningInformation` overload requires `SecStaticCode`. The service now explicitly obtains the static representation with `SecCodeCopyStaticCode` before reading signing information. All failures remain fail-closed. The compile correction is source-committed; rerun of the local macOS script is pending. No XPC launch, AF_UNIX runtime result, signed archive comparison or isolation qualification is accepted from the failed build. Production capabilities remain false and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-13 — Batch F independent XPC process identity verification (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Release-only XPC smoke test now resolves the service-reported PID independently through Security.framework, dynamically validates the running code against the pinned ComfyUIHostService bundle identifier and expected Team ID, and compares the resolved signing identity with the service's self-reported identity. This is a PID-based live-code identity cross-check, not an XPC-message audit-token binding. The dedicated orchestration's previous developer-reported run passed the XCTest, archive, strict XPC signature, Info.plist and signed-entitlement/identity comparisons; this new PID-verification source increment still requires its own local rerun.

This does not qualify network denial, filesystem confinement, child inheritance, sandbox-denial attribution or lifecycle cleanup. The ComfyUI host remains fail-closed; Custom Node execution is disabled and no ComfyUI image/video Driver is registered. `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-13 — Public XPC peer PID cross-check (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The test-only ComfyUI XPC client captures the peer PID from `NSXPCConnection.processIdentifier` on the same connection that returned the service probe. XCTest requires equality with the service-reported PID before independently resolving and validating the running code signature. This is a public-API peer PID cross-check, not an audit-token binding and not a PID-reuse-proof process-incarnation assertion. Local validation is pending. No isolation qualification or production capability is inferred.


## 2026-12-13 — Public XPC peer-PID and signed Release comparison validation (BOUNDED PASS)

Developer-reported execution of `run_comfyui_isolation_tests.sh` completed with **TEST SUCCEEDED** and **ARCHIVE SUCCEEDED**. The live test-only XPC probe revision includes the public `NSXPCConnection.processIdentifier` peer-PID equality check and independent Security.framework code-signature identity validation. Candidate metadata/digests, both XPC bundle signatures/designated requirements, Info.plist metadata, and clean probe-enabled Release versus production signed entitlement/identity comparisons passed.

This validates only the bounded Release XPC identity/AF_UNIX smoke path and signed-profile comparison. It does not prove network denial, filesystem confinement, child/grandchild sandbox inheritance, inherited-descriptor policy, sandbox-attributed denials, audit-token/process-incarnation binding, cancellation/orphan cleanup, or production ComfyUI execution. The supplied log excerpt does not identify the local Git SHA. Production host capabilities remain fail-closed, Custom Node execution remains disabled, and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.


## 2026-12-13 — Batch F clean Release IPv4 network probe implementation (SOURCE COMMITTED; VALIDATION PENDING)

The test-only isolation path now has a compile-time-gated Runner launch mode so the fixed XPC probe can be invoked from the clean probe-enabled Release app after the XCTest action. This avoids treating XCTest-injected nested XPC entitlements as the production sandbox profile. The XPC service makes a single fixed IPv4 loopback TCP connect attempt; an unsandboxed listener positive control proves the destination is live, and orchestration requires no service connection plus a unified-log network denial correlated to the live XPC PID. The probe launcher also checks peer-PID equality and independently validates the service's running code identity with Security.framework.

This is a source implementation only. The new clean Release invocation, Swift compilation, syscall result, unified-log attribution and signed-profile comparison remain pending local macOS validation. The probe covers only IPv4 loopback TCP and cannot qualify the broader network/filesystem/child/lifecycle matrix. All production capabilities remain disabled.
## 2026-12-13 — Trusted Local ComfyUI supervisor mode (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ADR-144 Batch F MVP separates the existing strict `sandboxed` host contract from an explicitly opted-in `trusted_local` mode. Trusted Local does not claim helper verification, process sandboxing, network-egress denial or filesystem confinement; its attestation records both network/filesystem enforcement flags as false and uses `trusted-local-no-sandbox`. The supervisor rejects this mode unless the host explicitly advertises Trusted Local support. The strict sandboxed default is unchanged. This source increment adds the mode contract and fake-host regression coverage only; no production process host, app bootstrap wiring, production templates or Drivers are enabled yet.
## 2026-12-13 — Trusted model-inventory workflow dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ComfyUI managed model records now support paired architecture and artifact-format identifiers. The common workflow execution service adds an automatic capability-resolution entry point that reads those identifiers from the managed model record, requires the primary model reference to exist in the application-owned template, resolves exactly one task/architecture/format/mode template, and delegates to the exact package/artifact/compiler/output validation path. This increment connects catalog resolution to execution but does not add production inventory records, templates, Runtime host, API/Driver wiring or model-backed inference.
## 2026-12-13 — Preserve model-category error contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Separated model-category validation from the new optional architecture/format validation. Unsupported or absent model categories retain the established COMFYUI_MODEL_CATEGORY_UNSUPPORTED code; malformed/incomplete paired capability declarations use COMFYUI_MODEL_CAPABILITY_INVALID. Added focused malformed-capability regression coverage. No execution behavior is enabled by this correction.


## 2026-12-13 — Managed data-root fixture correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The first local test run for the supervisor's managed ComfyUI data-root binding found a fixture-order defect: the test created the required models/input/output directories after constructing the launch spec, although construction validates them synchronously. The fixture now prepares those directories first. Runtime validation is unchanged. The source correction is committed; local rerun is pending.


## 2026-12-13 — Deterministic ComfyUI process launch-plan compiler (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_process_launch_plan.py` as a model-family-neutral translation from the immutable process launch identity to a fixed ComfyUI CLI invocation. It pins the Python executable and Runtime entrypoint, explicit base/input/output paths, loopback bind and bounded port, plus the Runtime/package/filesystem fingerprints and execution mode. Extra model roots produce deterministic JSON-as-YAML configuration for ComfyUI's model categories.

This is a pure launch-plan compiler, not a process Host: it does not spawn, persist the generated config, attest process ownership or qualify OS isolation. Custom Node execution remains rejected until the consented inert package closure has an exact activation/materialization path. The native XPC service remains fail-closed. Local tests, Ruff, compileall and diff-check are pending; no Runtime launch or image/video inference is claimed.


## 2026-12-13 — Atomic ComfyUI model-path config materialization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a bounded atomic writer for the deterministic extra-model-path configuration produced by the process launch-plan compiler. The launch plan binds the managed data root; the writer constrains the filename to that root, validates the JSON/YAML-subset payload, checks managed namespaces without following symlinks, creates a mode-0600 exclusive temporary file using directory-relative operations, fsyncs and atomically renames it. Symlink and non-regular destinations fail closed.

This is configuration materialization only. It does not spawn ComfyUI, activate Custom Nodes, establish OS isolation or enable model-family Drivers. Local validation is pending.


## 2026-12-13 — Batch F versioned Host launch-plan transport contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a schema-version-2, bounded Backend-to-XPC launch request that carries the compiler-owned executable/argv/cwd/loopback endpoint, managed data root, Runtime/node/filesystem fingerprints, execution mode, package IDs and optional generated model-path config. The native Swift DTO validates the same snake_case fields and fixed ComfyUI CLI contract before the service considers a request. This removes the prior fingerprint-only request shape as the intended launch payload, but the XPC operation remains fail-closed and does not launch a process. Local Python/Swift validation is pending.


## 2026-12-13 — Trusted Local Host capability is distinct from sandbox qualification

The native ComfyUI Host capability contract is schema v2. Strict sandboxed launch remains gated by the complete helper-identity + child-sandbox + network-egress + filesystem-scope evidence tuple. Trusted Local is a separate capability and is valid only for a verified helper that explicitly does not claim sandboxing, egress denial or filesystem-scope enforcement. The current XPC service advertises both modes unavailable; this contract change does not implement process launch or weaken the historical strict-isolation gate.


### ADR-144 exact Runtime identity binding

The ComfyUI video Driver accepts only requests carrying a non-null `VideoRuntimeIdentity` matching its registered Runtime ID and the request host target. The process-readiness callback receives the complete immutable request so the app-owned supervisor composition can resolve and verify the exact Runtime launch identity before workflow dispatch. Missing Runtime identity is a pre-dispatch unsupported request. Family-neutral wildcard matching does not weaken Runtime identity or host-target matching. Local validation remains pending.


## 2026-12-13 — ADR-144 ComfyUI Driver production composition boundary

Added a concrete Backend composition object for the universal ComfyUI video Driver. It binds the Driver to one process supervisor, requires the workflow execution client to use that supervisor's ownership predicate, requires discovery and execution to target one loopback endpoint, and binds launch plans to the exact request Runtime version and signed candidate fingerprint. The app registration hook requires the release-owned node-admission catalog and an explicitly supported Host execution posture before adding the Driver to the sole video registry. The hook is not invoked by default; no production Host capability or model/template/package record is currently available. Source commit: `2acb927045c63b5af4505c487e990ff2defd9e19`. Local validation is pending.


## 2026-12-13 — ComfyUI Provider/API/Chat T2V bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the first bounded application integration slice above the ADR-144 Driver: the video API projects eligible pinned Hugging Face/local managed artifacts through the canonical build_unified_model_inventory normalizer, and exposes explicit ComfyUI Driver Provider registration plus a typed /generate/comfyui endpoint. The endpoint accepts prompt and scalar template parameters only; caller workflow JSON, node graphs, filesystem paths and Runtime identities are not accepted. Readiness carries exact model and Runtime fingerprints plus a versioned Driver preflight; Chat echoes both fingerprints and Backend revalidates them against the exact VideoExecutionRequest before registry dispatch.

Desktop Chat now resolves ComfyUI Provider readiness, presents the existing generic Driver preflight parameter UI and dispatches text-to-video through the same video asset/progress lifecycle. This first route intentionally supports text_to_video only and enforces the current Chat asset bounds (MP4/AVI, maximum 1280px, 121 frames and integer 1–24 FPS). Other modes and input-media references are not advertised by this endpoint.

This source increment does not configure the release-owned request/readiness callbacks, register a production Runtime, populate workflow/node-package catalogs, or create a model-backed ComfyUI Host deployment. The main hook remains opt-in; production catalogs are not populated and no actual ComfyUI generation is established. Trusted Local remains an ordinary process with no OS sandbox, network-egress restriction or filesystem isolation. Developer-local Backend/Dart tests, Ruff, compile/analyzer and diff-check are pending.


## 2026-12-13 — Explicit Desktop ComfyUI Provider registration

Desktop Provider management now distinguishes managed Safetensors video candidates from the existing GGUF/Wan path. A pinned Hugging Face model revision plus declared video task and architecture is offered as a ComfyUI Driver candidate; the user explicitly registers it through the ComfyUI Provider API. The model path is not sent by Desktop. The Backend reprojects the canonical managed inventory and requires its release-owned request/readiness resolvers before registration. No automatic registration occurs merely because a model was downloaded.


## 2026-12-13 — Native user workflow graph transport (SOURCE + LOCAL VALIDATION PASS)

The low-level ComfyUI execution client now accepts a caller-selected native prompt graph without requiring compilation through an MYAGENT-owned workflow template catalog. It validates graph shape, JSON serialization and byte/node/input/output bounds, preserves the exact graph for ComfyUI `/prompt` submission, collects only caller-declared output nodes, and rejects output artifacts whose media kind differs from the requested image/video task. Custom `class_type` values are not filtered through an app-owned node catalog.

Developer-reported local validation for source revision `d076f4bb66a8f69610d517a65bffb43d0d991480`: focused execution API tests 8/8; full `test_comfyui_*.py` suite 203/203; targeted Ruff, compileall and root-range diff-check clean. Exact commands/results are recorded in `docs/history/VALIDATION_LOG.md`.

**Scope and remaining work:** this is transport-layer support only. It is not yet exposed through the Product API or the image/video Driver composition. The execution client still requires the existing process-ownership predicate, so this increment does not connect to an arbitrary already-running user ComfyUI instance. User-selected endpoint binding/attestation, shared image+video Product API integration, and model-backed end-to-end acceptance remain open. Trusted Local custom nodes are arbitrary local code and this work makes no sandbox, network-egress or filesystem-isolation claim.


## 2026-12-13 — Catalog-neutral Product execution service (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `ComfyUINativeWorkflowProductService` as a task-neutral Product execution boundary for user-selected native ComfyUI API graphs. It accepts both `image` and `video`, delegates bounded transport and process-ownership verification to the existing execution client, computes a stable fingerprint over the exact normalized graph, constrains returned artifacts to the declared output nodes and requested task, and applies the existing video output inspection contract to video artifacts. It does not resolve model identity, select a model, impose app-owned workflow templates or node admission, or itself create Desktop Chat assets.

The service is a source-level Product integration increment, not yet a public Product API route or a complete Desktop asset lifecycle. It still depends on an injected execution client whose current implementation verifies MYAGENT process ownership; connecting to an arbitrary already-running user ComfyUI instance remains open. Local tests, Ruff, compileall and diff-check are pending. No model-backed generation is claimed.


## 2026-12-13 — Catalog-neutral Product service local validation (DEVELOPER-REPORTED PASS)

The preceding `ComfyUINativeWorkflowProductService` source increment is locally validated by the developer:
- Focused Product service tests: **5/5 passed**.
- Complete `test_comfyui_*.py` suite: **208/208 passed**.
- Targeted Ruff: **All checks passed**.
- Targeted compileall and repository-range `git diff --check`: completed without diagnostics.

Exact commands and evidence provenance are recorded in `docs/history/VALIDATION_LOG.md`. This closes local Python validation for the service only. It does not add or qualify a public Product API route, Desktop asset delivery, arbitrary user-owned/external ComfyUI endpoint binding, model-backed generation, or OS isolation. The current injected execution client still enforces MYAGENT process ownership.


## 2026-12-14 — Native workflow Product API and Chat asset boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added an authenticated Backend route `POST /api/v1/comfyui-workflows/execute` for the user-selected native ComfyUI API graph. The request carries task (`image` or `video`), graph, declared output-node IDs, request/conversation ownership and bounded timeout. The graph is passed unchanged through the catalog-neutral Product service; no model-family/template/node admission catalog is consulted. Duplicate active request IDs are rejected and client disconnect cancels the execution task.

Image artifacts are registered through the shared Chat image asset manager. Video artifacts are inspected and registered through the existing transient Chat video asset manager, preserving its established media, geometry, frame-count, frame-rate, ownership and quota bounds. Since this workflow path intentionally does not identify or select a model, the legacy video asset `model_id` slot contains a clearly namespaced `comfyui-native-workflow:<graph-fingerprint>` token; the actual graph fingerprint is also retained in the generation profile and diagnostics.

The router is included in the application and a pre-startup injection hook accepts a trusted `ComfyUINativeWorkflowProductService`; shutdown closes the injected service. The service is not constructed automatically by the current ComfyUI local video composition, so the route remains unavailable (503) until trusted application composition injects it. The injected execution client continues to require MYAGENT process ownership. Arbitrary already-running user ComfyUI endpoint binding, Desktop dispatch, and model-backed generation remain open. This source increment has not yet received developer-local validation.



## 2026-12-14 — Native workflow Product API local validation (DEVELOPER-REPORTED PASS)

The authenticated native workflow Product API and transient Chat asset delivery source increment is locally validated by the developer:
- Product API route tests: **3/3 passed**.
- Product service tests: **5/5 passed**.
- Complete ComfyUI unittest discovery: **211/211 passed**.
- Targeted Ruff: **All checks passed**.
- Targeted compileall and repository-range `git diff --check`: completed without diagnostics.

The exact commands, source checkpoint and evidence provenance are in `docs/history/VALIDATION_LOG.md`. This closes local Python regression/static validation for the route and asset registration slice. It does not establish Desktop UI dispatch, automatic service composition, arbitrary user-owned/external ComfyUI endpoint binding, model-backed inference, or OS isolation. The Product service remains dependent on trusted pre-startup injection and the current execution client still enforces MYAGENT process ownership.



## 2026-12-14 — User-owned ComfyUI process binding and Product auto-composition (DEVELOPER LOCAL VALIDATION PASSED)

The execution API client now accepts either the existing MYAGENT-owned process predicate or a generic verified process-binding predicate. A new `ComfyUIUserProcessBinding` attaches to an explicitly selected PID/port without launching or terminating that process. It requires:
- the selected PID to belong to the current OS user;
- a stable process start identity (UID, process start time and command) across checks;
- that exact PID to own a TCP LISTEN socket at `127.0.0.1:<port>` (wildcard and non-loopback listeners are rejected);
- a bounded successful ComfyUI `/system_stats` probe before Product composition;
- revalidation of process identity and socket binding before each execution API operation.

Backend startup can construct the catalog-neutral native Product service from the explicit environment configuration `MYAGENT_COMFYUI_USER_PROCESS_ID`, `MYAGENT_COMFYUI_USER_PORT`, and `MYAGENT_COMFYUI_USER_TRUSTED_LOCAL_ACKNOWLEDGED=1`. The acknowledgement is mandatory because the selected Trusted Local ComfyUI process may execute arbitrary user-installed Custom Nodes with the user's account privileges. The binding uses only a fixed IPv4 loopback endpoint; no API payload can supply an endpoint URL. The attached process remains user-owned and is not stopped during Backend shutdown.

Developer-local validation passed on `2de76e991e4c0239d5e07885e88d856965dfbddb`: 229 ComfyUI tests, the four focused suites (6, 7, 4 and 12 tests), targeted Ruff, compileall and repository diff-check all passed. This accepts the Python process-binding and Product auto-composition regression/static-validation slice only. It does not add Desktop configuration UI, certify the ComfyUI process or its Nodes as safe, provide OS sandbox/network-egress/filesystem confinement, or qualify model-backed inference. Exact evidence and provenance are recorded in `docs/history/VALIDATION_LOG.md`.



The authenticated `GET /api/v1/comfyui-workflows/status` route exposes Product availability, image/video task support, the execution mode and an explicit Trusted Local Custom Node risk disclosure for Desktop to display before dispatch. Desktop has not yet been wired to this status or to the PID/port selection settings.



**Process-binding limitation:** PID/start-time and listener checks use local `ps`/`lsof` observations before the HTTP request. This is best-effort same-user process binding, not an atomic kernel-enforced PID-to-socket capability; a local time-of-check/time-of-use race remains possible. The integration must not be described as a security boundary or sandbox.


## 2026-12-14 — Batch G Desktop native-workflow Product integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop ComfyUI Workflows surface now imports a ComfyUI **API-format prompt graph** from a user-selected JSON file, exposes the image/video task and explicit output-node IDs, and dispatches the unchanged graph through the authenticated local Product endpoint `POST /api/v1/comfyui-workflows/execute`. The Desktop service enforces the 16 MiB graph bound, fixed IPv4 loopback endpoint, request/conversation ownership identifiers, task/output constraints, timeout bounds, response fingerprint and task-specific transient asset-ID shape. The screen presents returned transient asset references and does not save outputs automatically.

This is the Desktop import/dispatch and response-reference slice of Product integration. It does not create an app-owned model/template/node catalog, infer output nodes, launch/terminate the user's ComfyUI process, or claim model-family compatibility beyond the user's selected native graph and the actual ComfyUI execution result. It also does not yet provide inline media preview/export from this screen. The API-format export is required; ordinary ComfyUI UI-workflow JSON is not the ComfyUI API prompt graph contract.

Source commits: `9cd0b9496f09d19d742ff638b91f88693d9a196b`, `652415b14f226c53c09488f54000264db1895dd9`, `6b3198e8260fe1b6a75f585927ed3dafc7ee6040`, `5a4bd40dd7ebf5204cedf33aabeefec99fbba465`, `7943d3fc4d602358d70104f8e42f8fd35b006216`, `2c4fd30066280c38718e666854e1ca63e8dcaebc`, `dfe0bab4e6f41b4c39cd6666c21ddf6899517de3`, `3a13fd615ab9cf7d344e72f6fd7cfcbb04f34c65`.

**Validation:** pending developer-local Flutter test/analyze and repository diff-check. No PASS is claimed for this increment.


### Batch G Desktop validation follow-up — first local run and correction

The developer's first local run passed all 8 workflow-service tests and completed `git diff --check` without diagnostics. The screen test could not compile because the code used the pre-v12 `FilePicker.platform` API while the project resolves `file_picker 12.1.2`; targeted analysis reported that same error plus a deprecation info for `DropdownButtonFormField.value`. Commit `c54053eedd4d6695d1a2ab457264f11aba6c7385` corrects this by using the v12 `FilePicker.pickFile()` / `PlatformFile.readAsBytes()` API and `initialValue`. Awaiting developer rerun; no PASS is claimed for the corrected screen yet.



### Batch G Desktop native-workflow validation — 2026-12-14 (DEVELOPER-REPORTED PASS)

Developer-local validation against `ede29fdbfdd2b80576d87731297f0ed820a59958` passed:
- Workflow service tests: **8/8**.
- Workflow screen widget tests: **5/5**.
- Targeted Flutter analysis across the service, screen and both test files: **No issues found**.
- Repository-range `git diff --check`: completed without diagnostics.

The screen-test follow-up now scrolls off-screen controls into view before interaction. This closes the focused Desktop import/dispatch UI regression-validation checkpoint. It does not qualify actual ComfyUI image/video inference, representative model-family compatibility, inline media preview/export, or full Chat asset publication; those remain separate work.

### 2026-12-14 — Native ComfyUI workflow asset retrieval and Desktop output surface (SOURCE COMMITTED; VALIDATION PENDING)

The Desktop ComfyUI workflow Product now retrieves request/conversation-owned image and video output bytes using the existing authenticated Chat asset routes. Retrieval validates task-specific opaque asset IDs and MIME types, uses streaming transfer with a 256 MiB cap and bounded timeout, and retains transient asset semantics. The workflow screen adds image preview and explicit export for image/video; exported video is opened using the system player. This does not publish an assistant message, persist an asset, or implement inline video playback. Source commits: `6ba72c220050a792f2c97ffbcb573dcb374dd606`, `6c76dd83b2042b6fdbfd9d37d83552801c9bbd6d`, `c15141230bc740ee11573ad1b8fc3e24e9555fca`. Developer-local Flutter tests/analyze and repository diff-check are pending; no PASS is claimed. Real model-backed image/video inference and family qualification remain open.

### 2026-12-14 — Native ComfyUI workflow asset retrieval and Desktop output surface (LOCAL VALIDATION PASS)

Developer-local validation after pulling source commit `f374031940b3de93bd443c4408a5edbda557ac24`: service tests **11/11**, workflow-screen tests **6/6**, targeted Flutter analyze **clean**, and repository diff-check **no diagnostics**. This accepts the focused request/conversation-bound image/video asset retrieval, image preview and explicit export implementation. This is not an end-to-end inference qualification. Inline video playback, ordinary Chat transcript publication/durable asset lifecycle, and real model-backed inference across user-selected families remain open.

### 2026-12-14 — ComfyUI native workflow Chat transcript publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop ComfyUI execution now uses the actual active Conversation ID rather than a synthetic per-run owner. After successful execution and asset registration, Desktop appends opaque `[MYAGENT_IMAGE_ASSET:...]` or `[MYAGENT_VIDEO_ASSET:...]` references through the existing Conversation transcript API, keyed by the execution Request ID. The main Chat surface reloads only when that same conversation remains active. Failed transcript publication remains retryable with the same Request ID and does not dispatch the workflow again. Multiple video outputs are rendered as individual cards from the one assistant transcript message. Asset bytes remain transient under existing Chat asset retention and explicit-save rules.

Source commits: `e21328d35cc3272158d5dab3494d19edd209f200`, `6c1233040532be08c3dc83a520d98807999c291f`, `4992a6f50bbe33b1c0ad9ec654d27d2ad83743bd`, `c29800248f4df590f7ac70dba4de6f273b20b6c8`. Focused Flutter tests and analyzer are pending; no validation PASS is claimed. This closes no real model-backed inference or model-family qualification gate.

Follow-up source commits completing the implementation and regression coverage: `1dcda16f908bd52bf0859487ad0fd6e30462cc83`, `4e634f19b9207c9f181909b0211bc6eef9dca34c`, `0f5f2afb40f49a9432302613ae7852859236ab42`, `9c3905dece8743ae5d66f9701bc8e9780c58dc90`, and `c71effc88240116c7b428aee8c362f89dc104070`. Local Flutter validation remains pending.

### Batch G transcript publication — local validation status

The active-Conversation publication and multi-video Chat rendering slice has passed the user-run focused Flutter tests: service 11, workflow screen 7, and Conversation Timeline 31. Targeted Analyze completed with 13 info-level lints only and no errors or warnings. The earlier import compilation defect was corrected in `69b2bac1c324279257222e310ec2eefa005479cd`. This accepts the focused Desktop integration only; no `git diff --check` evidence was supplied for this follow-up. Real model-backed image/video inference and model-family qualification remain open.

### Batch G — Inline video playback in Conversation Timeline (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop Chat timeline now embeds generated video outputs with native play/pause and seek controls instead of requiring a save-and-open handoff for playback. The implementation uses Flutter `video_player` on the repository's current macOS Desktop target (AVFoundation), stages each already-authorized transient asset in a dedicated OS temporary directory, and removes that directory when the player widget is disposed. Playback is user-initiated; it does not autoplay, publish new transcript content, or persist the asset into the Workspace. The existing explicit Save / Open action remains available. Unsupported codecs/formats fall back to an explanatory inline state and the explicit export path. This does not claim Windows/Linux playback support or broaden ComfyUI model-family qualification.

Source commits: `10b98e8a4a00316d70b10b9bea07dbdd63e89219`, `a6239559b17063e5ecf6f864767bbeadc920ce3d`, `09382cce4bae2f098d09df4bb5d42199289fa5c7`, `7615c38d35a13ce1ccc7692e5aaf35eee3fbaecd`, `608445c6f3ae90ddc1fd238ec761b1692f4f310f`, `547b9c4f0d5b42fbcacc31aa1ae8251d65b45916`. Developer-local Flutter tests/analyze and repository diff-check are pending; no validation PASS is claimed.


## 2026-12-14 — Desktop-selected user-owned ComfyUI process attachment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The authenticated Product API now exposes `POST /api/v1/comfyui-workflows/attach`. Desktop supplies only a numeric PID, TCP port and explicit Trusted Local acknowledgement; it cannot supply an endpoint URL, model identity, workflow catalog or Node allowlist. Backend attaches only after same-user PID ownership, stable process-incarnation identity, exact `127.0.0.1:<port>` listener and bounded ComfyUI `/system_stats` verification. Process inspection runs off the event loop. The attachment is installed atomically under a per-app lock shared with execution admission; a second attachment is rejected, and attachment is rejected while a workflow is running. MYAGENT never launches, terminates or manages the selected ComfyUI process.

Desktop Settings → ComfyUI Workflows now presents the PID/port fields and a mandatory Trusted Local consent checkbox before attachment. The risk disclosure explicitly states that selected workflows and Custom Nodes may execute arbitrary code with the current user's privileges and that MYAGENT provides no OS sandbox, network-egress denial or filesystem confinement. Successful attachment refreshes the readiness status before enabling native graph execution.

This is process attachment and Desktop Product composition, not model-family qualification or evidence of real inference. The user remains responsible for model weights, model selection, graph construction, nodes and their dependencies. Developer-local Backend/Flutter tests, analyzers and repository diff-check are pending; no PASS is claimed. The previously reported `desktop/pubspec.lock` generated by `flutter pub get` is still not present on `main` and must be reconciled separately.


## 2026-12-14 — ADR-147 native ComfyUI video output envelope

The user-owned native graph Product path is distinct from the optional MYAGENT-managed ComfyUIVideoDriver path. It dispatches the exact user-selected ComfyUI API graph for image or video, without MYAGENT model-family, workflow-template or node-package admission catalogs. The managed Driver's catalog and inventory gates must not leak into this user-owned path.

A follow-up removed the legacy Chat video metadata cap (1280px / 24 FPS / 121 frames / 121 seconds) from user-owned native ComfyUI publication. Transient asset validation now follows the common inspector envelope (16,384px, 240 FPS, 1,000,000 frames, six hours) and preserves fractional FPS. Container support and byte quotas remain unchanged. Source commits: 80fdc2c378ad8b62b4afc9f7867d6bdcf0abf6d6, 2e0d9248626a4d3c6b8a31a78926b1a675e193eb, 2707c031824ff1cd5b6adcebfdf6b4dec0e9f1a1, e6adbed067982b4d89e2e48cea78e544da28a592. Local validation is pending; actual model-backed inference remains unqualified.

## 2026-12-14 — Native ComfyUI Product request idempotency

The user-owned native workflow API now treats `request_id` as an idempotency key within the Backend process. The request fingerprint binds the exact task, graph, output-node selection, conversation and timeout. A successful exact retry replays the cached response and asset references without repeating inference or transient asset registration; a payload mismatch is rejected. Active duplicates and terminal failed/cancelled IDs are rejected.

The ledger is process-local and capped at 64 entries, with request-ID tombstones retained for up to six hours. Cached success responses expire at the shortest transient Chat asset retention (currently 15 minutes); retries after that return an explicit expired-result conflict rather than stale asset references or a second inference run. This is not a durable/distributed exactly-once guarantee. A Backend restart loses the ledger; callers must use a fresh request ID for a new execution attempt. Developer-local validation is pending.


## 2026-12-14 — Native workflow TCP disconnect regression validation

Developer-reported local validation passed after the final import correction: 18 focused native workflow API tests, 241 ComfyUI wildcard tests (including the focused suite), targeted Ruff and repository-root diff-check. The loopback Uvicorn test uses a fake execution client; it demonstrates TCP disconnect propagation and cancellation signalling at the API transport boundary, not Flutter-originated disconnect, cancellation of a live ComfyUI process/inference, or model-family compatibility. Exact local HEAD SHA was not supplied. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G inline video staging cancellation hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Conversation Timeline now checks widget liveness after temporary-directory creation and after writing the staged video bytes. If the player is disposed during either asynchronous staging boundary, it deletes the temporary directory and returns before constructing a native `VideoPlayerController`. Injectable temporary-directory and controller factories make this race deterministic in the widget regression. This is lifecycle/resource cleanup only; it does not change asset ownership, playback platform support, codec support or model-family claims.

Source commit: `e0b039fe209a91fdadbc9f05f418384fb3250b20`. Regression commit: `c75aecd975013d4aa5e63952980b3175e7563881`.

Required developer-local validation from `desktop/`:
- `flutter test test/widgets/conversation_timeline_test.dart`
- `flutter analyze lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`

From repository root:
- `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD`

**Status: PENDING.** The assistant did not run Flutter tests, analyzer or local diff-check. Existing 31-test Conversation Timeline evidence predates this new disposal-race regression and is not post-change validation. `desktop/pubspec.lock` exists on `main` but does not contain `video_player`, despite `desktop/pubspec.yaml` declaring `video_player: ^2.14.1`; dependency lock resolution remains outstanding and must come from an actual `flutter pub get`, not a guessed lockfile edit.


Implementation follow-up: source formatting commit `55afe67ea49e8d8965acf62af464aebabb107dac` and stronger test synchronization commit `c3f221ca7cab94402405e3085f55abd86bc00413` are also on `main`. The regression now asserts the delayed directory factory was actually entered before disposing the player, preventing a false-positive test that could otherwise skip the staging path.


## 2026-12-14 — Batch G inline video staging regression: first developer-local validation (FAILED; correction committed, rerun pending)

Developer-reported `flutter pub get` completed successfully. `flutter test test/widgets/conversation_timeline_test.dart` reached the new `removes staged video directory when player is disposed before setup` regression but failed at the final filesystem assertion: the temporary directory still existed. The targeted `flutter analyze` completed with 12 info-level `unnecessary_underscores` lints and no reported errors/warnings; `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD` emitted no diagnostics. The test failure is retained as evidence. The test now explicitly pumps the fake-async continuation after completing the delayed directory future before waiting for real filesystem cleanup (test commit `5be52c5ff11aa65d7090484c117119e18490490d`). This is a test synchronization correction, not yet validated. Re-run the focused widget suite and analyzer. `flutter pub get` output alone does not establish that the generated `desktop/pubspec.lock` has been committed to `main`; confirm with `git status --short` and `git diff -- desktop/pubspec.lock`, then commit the actual generated lockfile if changed.


## 2026-12-14 — Batch G inline video staging cleanup regression: deterministic cleanup seam (LOCAL VALIDATION PENDING)

The second developer-local run again failed the final temporary-directory existence assertion after all 31 preceding Conversation Timeline tests passed. The previous pump-only correction did not resolve the fake-async/filesystem timing issue. The cleanup path now accepts an injectable `ConversationVideoTemporaryDirectoryCleanup`; production continues to use asynchronous `Directory.exists`/`Directory.delete`, while the widget regression injects synchronous deletion and asserts that the post-dispose cleanup branch was invoked exactly once, no controller was constructed, and the directory no longer exists. Source commit `851a6f6c10b656b5bbcb6566fc87dff927e9edcd`; regression commit `83f107c5458f0456fccf236cb112148e99545d4c`. This correction has not yet been run locally. The two failed runs remain recorded and are not overwritten. Developer-reported analyzer output contained 12 info-level `unnecessary_underscores` lints and no errors; diff-check emitted no diagnostics. `flutter pub get` changed the local `desktop/pubspec.lock`, but the developer's output does not include its diff/content, and the GitHub `main` lockfile still lacks `video_player`; do not commit an inferred lockfile. The working tree also contains numerous unrelated backend data/artifacts and generated macOS files; preserve them and stage only explicitly reviewed files.

## 2026-12-15 — Batch G native ComfyUI TCP disconnect regression accepted

The TCP disconnect regression and its synchronization correction have now passed developer-local validation. Against a loopback Uvicorn listener, the test closes the client socket after fake workflow execution starts, verifies execution-task cancellation, and waits for the progress record to publish `cancelled` / `client_disconnected`. Focused Product API tests **28/28** and wildcard ComfyUI tests **251/251** passed; Ruff, compileall, formatter check and repository diff-check passed. The focused suite overlaps the wildcard suite. This is transport/Backend lifecycle evidence with a fake execution client, not proof of stopping a real ComfyUI process or model inference. See the ADR-144 Product protocol and Validation Log.

## 2026-12-15 — UVG-09 generic readiness dependency invariants validated

The generic Driver readiness registry rejects impossible dependency states: `runtime_ready` cannot be true when `package_ready` is false, and `ready=false` cannot coexist with `runtime_ready=true`. Developer-local focused Backend validation passed **86/86** tests with Ruff, compileall and repository-root diff-check clean at source HEAD `bbb5eb7a9f70976f1f4dc70023e845004378847b`. See `docs/history/VALIDATION_LOG.md`.

The API still owns the production Wan/CogVideoX readiness branches. The family-neutral generation API and full Desktop Chat dispatch required by Batch G remain incomplete; this result does not qualify production inference or universal compatibility.

## 2026-12-15 — UVG-10 Chat Provider Driver admission guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat no longer treats a null or unrecognized persisted `driver_id` as the legacy Wan Driver. A small policy gate admits only the currently wired Chat execution IDs (Wan, CogVideoX and the separately composed Managed ComfyUI Driver); null/blank IDs return `VIDEO_DRIVER_UNAVAILABLE`, and unknown persisted IDs return `VIDEO_DRIVER_NOT_REGISTERED` before preflight or generation dispatch. The policy has focused unit tests. Source commits: `ea265ce902eb74ffad5ce0fa0556905130c032d6`, `efb3186fe485ab3210d54a3d1434bc6088d12a1e`, `24ca68302da621dd684ce44725805da70249591d`, `9e84d6c77f5a4ffa9792474fd348758d94ba0bbb`. Desktop local test/analyzer validation is pending. This is a fail-closed Chat admission correction, not the family-neutral generation API or full UVG-10 completion.


## 2026-12-16 — Batch G Driver-owned Product request adapters validated

Wan and CogVideoX now own their strict Product request payload schemas and the family-specific request-adapter entrypoint. Their `execute_product` methods validate the family payload and invoke an orchestration callback injected by trusted Backend composition. The generic Product executor registry continues to dispatch by exact registered Driver ID, and the API no longer defines the family payload models or separate Wan/CogVideoX executor wrappers. Native ComfyUI remains outside this managed Driver route.

Developer-reported local validation at source HEAD `0201172a4c8233c4f33d63d77ad360d6064dcc36`: **124/124** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. See `docs/history/VALIDATION_LOG.md`.

**Boundary:** Existing `generate_video` and `generate_cogvideox_video` orchestration functions remain API-level functions injected into the Drivers. This increment moves strict request schema ownership and the Product adapter entrypoint, not all orchestration. It does not qualify real model-backed inference, production Runtime/model/accelerator combinations, cancellation of actual inference, or universal compatibility. Batch G remains open.


## 2026-12-16 — Product executor registration boundary

The application-scoped `VideoGenerationProductService` now owns managed Wan/CogVideoX Product executor registration against the shared `VideoGenerationExecutionRegistry`. It validates exact registered-Driver payload-builder identity and seals Product registration before request serving. `VideoGenerationExecutionComposition` remains the Driver-registration boundary. API-level family orchestration callables and dedicated-route lifecycle responsibilities have not yet been relocated; Batch G remains partial pending that work and developer-local validation. Native ComfyUI remains separate.



## 2026-12-16 — Legacy endpoint Provider/Driver binding hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The compatibility Wan and CogVideoX generation endpoints now reject a Provider whose persisted non-null `driver_id` differs from the Driver selected by the legacy route. Previously, the route selected its family Driver while Product orchestration validated only the exact enabled Provider/model pair; a Provider rebound to another Driver could therefore still reach the legacy family route. A null Driver ID remains accepted on the explicitly family-scoped legacy endpoint for backward compatibility. The family-neutral `/generate/driver` path retains its stricter registered-candidate resolution for legacy null-Driver Providers.

Added an API regression asserting that Driver drift returns `VIDEO_PROVIDER_DRIVER_CHANGED` before Product executor dispatch. Source commit: `5fe58d96f5a35febd2e042125a45d2c513159ed6`; regression commit: `0a31b9460cad81ac47ea90ede8a37e8225dc2a2c`. Developer-local pytest, Ruff, compileall and repository-root diff-check are pending; no PASS is claimed. This closes only the compatibility-route identity guard. Batch G remains PARTIAL; real model-backed inference, production Runtime/model/accelerator qualification and external inference cancellation remain unproven.


## 2026-12-16 — Batch G fail-closed Product dependency binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX `execute_product` entrypoints now accept only the typed `VideoGenerationProductRequestContext` with non-null application-composed `VideoGenerationProductDependencies`. The prior implicit fallback to module-global defaults is removed. Invalid/missing composition raises the typed 503 Product error `VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE` before family orchestration. Focused regressions were added for both Drivers. This is a dependency-ownership guard, not a claim that API preflight, progress, transcoding or transient-asset lifecycle have moved into the Drivers. Local validation is pending; Batch G remains PARTIAL.

## 2026-12-16 — Product/public parameter boundary correction (SOURCE + REGRESSION COMMITTED; LOCAL RE-RUN PENDING)

The Product API adapter now splits public Product payload fields using a validated Driver-owned product_parameter_names tuple, separate from VideoGenerationDriverDescriptor.parameter_names (the low-level execution capability set). Wan declares its profile/output-format Product fields explicitly; Drivers without an override continue to use descriptor parameter names, preserving CogVideoX's current schema. This prevents Wan profile fields from being defaulted into the common payload or rejected due to accidental overlap, and restores typed profile-validation outcomes. CogVideoX frame-sequence validation is performed by Product orchestration, preserving INVALID_COGVIDEOX_FRAME_COUNT rather than translating the cross-field constraint into generic VIDEO_DRIVER_PARAMETERS_INVALID.

Regression coverage now asserts the actual Wan Product fields survive API splitting, registry Product-name fallback/override validation, and that manually composed Wan/CogVideoX API test registries bind their exact Driver Product executor through VideoGenerationProductService. The developer's previous local run at b71bf8bc1675f438e3bd0d46eab73fed85bd1cfa reported 84 passed, 9 failed and 34 subtests passed; the failures are recorded in docs/history/VALIDATION_LOG.md. The corrective source/tests are committed, but the same focused local suite MUST be rerun before any PASS claim. Batch G remains PARTIAL.


### 2026-12-16 — Product parameter-boundary regression acceptance

The API registry now obtains the public Product parameter-name set from the registered Driver (with a validated descriptor fallback), rather than treating low-level execution descriptor parameter names as the HTTP/Product payload schema. Wan explicitly declares its public profile and output-format fields. CogVideoX cross-field frame-sequence validation remains at the Product/API boundary and returns the stable typed invalid-frame response before Provider lookup. The managed Product response contract includes the Driver identity. Developer-local focused validation at `e6372833076da3bac39b2f88d07a48a48bce3017` passed: 127 tests and 34 subtests; scoped Ruff, targeted compileall and repository-root diff-check passed. This is focused regression evidence, not model/runtime qualification; Batch G remains PARTIAL.


## 2026-12-16 — Batch G explicit Product request capabilities (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Removed the managed Product orchestration escape hatch to FastAPI/application state. `VideoGenerationProductRequestContext` now carries the validated execution registry, the application-owned progress-record mapping and the disconnect capability explicitly; Wan/CogVideoX orchestration reads those capabilities directly and no longer accesses `request.app.state`. Module-global default Product dependencies were removed, and both family orchestration entrypoints require the explicitly composed dependency bundle. The API adapter now captures application-scoped Product service and transient-asset adapters in the dependency closures while constructing the transport-neutral context.

Added context regressions for explicit registry/progress capabilities, missing or untyped capabilities, absence of an `app_state` escape hatch, and explicit dependency injection. Existing cancellation, progress, model/Runtime resolution, Wan transcoding, transient asset registration and Native ComfyUI paths were intentionally left behaviorally unchanged. Static source review confirms no `request.app_state`/`context.app_state` access or module-global default dependency remains in the managed orchestration module. This is not local test evidence: pytest, Ruff, compileall and `git diff --check` have not been run here. Developer-local validation is required; Batch G remains PARTIAL.


## 2026-12-16 — Developer-local verification follow-up (pytest PASS; Ruff fix pending rerun)

Developer-reported validation at exact HEAD `f285e94106945fcababbd03a55e8864508e8e119`: focused pytest **128 passed, 34 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. Ruff found one `I001` import-order issue in `video_generation_product_orchestration.py`. That import-only correction was committed as `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`. Ruff has not yet been rerun at the corrected HEAD, so lint acceptance remains PENDING. This does not change the scoped pytest result and does not complete Batch G.


## 2026-12-16 — Explicit Product request capabilities: targeted lint follow-up

The developer-reported scoped Ruff rerun after pulling the latest `main` passed (`All checks passed!`) for the Product orchestration module, API adapter and Product-service regression tests. The local checkout SHA was not supplied. The earlier focused pytest/compile/diff evidence remains tied to its stated checkout and is not upgraded by this lint-only rerun. This closes the targeted lint follow-up, not the broader ADR acceptance: real model-backed inference, production Runtime/hardware qualification, external process cancellation and universal compatibility remain open. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Product dependency capability contract hardening

The application-composed VideoGenerationProductDependencies bundle is now a mandatory member of the transport-neutral Product request context. Construction validates that all seven infrastructure adapters are callable; an incomplete bundle fails immediately with video_product_dependencies_invalid. The API context factory requires the bundle explicitly, preventing accidental construction of a request context without its application capabilities. This strengthens the dependency-direction and fail-fast guarantees without changing the Wan/CogVideoX execution lifecycle or Native ComfyUI boundary. Regression validation is pending; this does not close Batch G or qualify live inference/runtime compatibility.


## 2026-12-16 — Batch G Managed ComfyUI Product lifecycle service integration (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The catalogued Managed ComfyUI Driver API delegates progress-record admission and disconnect-aware execution-task waiting to `VideoGenerationProductService`. The route-local cleanup/eviction logic was removed; the shared service enforces terminal-only retention/eviction and fail-closed duplicate/capacity behavior. Execution waiting uses the shared cancellation/reaping boundary and preserves HTTP 499 on client disconnect. API regressions cover duplicate active Request ID preservation and capacity exhaustion with 64 active records. A follow-up now delegates output provenance validation and Product result/profile finalization to the exact registered ComfyUI Driver through `VideoGenerationExecutionRegistry.finalize_product_result`; the API retains request-scoped transient asset publication. Native ComfyUI remains a separate user-owned workflow lifecycle. Lifecycle source/test commit: `d3c017a907c4cba0f24d3cc17f1f72cd75b5c93c`; finalization source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local validation for finalization is pending; Batch G remains PARTIAL.


## 2026-12-16 — Batch G Managed ComfyUI Driver-owned output finalization (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The catalogued Managed ComfyUI video Driver now implements the shared synchronous `finalize_product_result` contract. The exact registered Driver owns output provenance revalidation and the bounded Product projection (media type, dimensions, frame count, integer frame rate, duration, model/Runtime fingerprints, mode, parameters and workflow/catalog provenance). `VideoGenerationExecutionRegistry.finalize_product_result` rechecks the registration-time descriptor/runtime binding, request/result Runtime-model-host-artifact provenance and Driver ID before invoking that finalizer, then validates the returned Product result against the execution bytes and media metadata.

The Managed ComfyUI API no longer duplicates those provenance/output checks or constructs the generation profile. It consumes the finalized Product result and retains only request/conversation-scoped transient Chat asset publication and HTTP response mapping. The separate user-owned Native ComfyUI workflow lifecycle is unchanged. This increment does not move transient asset publication into the Driver and does not claim remote Runtime/process cancellation.

Source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local pytest, scoped Ruff, targeted compileall and repository-root `git diff --check` are pending developer execution; no validation PASS is claimed. Batch G remains PARTIAL.

## 2026-12-17 — Batch H focused observability/finalization local validation

The application-composed bounded runtime observer, measured Driver progress instrumentation and Driver Product-finalization telemetry now have focused developer-local regression evidence. The four-module Backend suite reported 62 passed with one non-failing AnyIO deprecation warning; scoped Ruff check passed, the final format check reports all three scoped files already formatted, and targeted compileall plus repository-root diff-check completed without diagnostics. Final reported local HEAD: `df6488b39cee8a38e594fc4e8fbb990c252c4e0d`.

This accepts only the focused observability/progress/finalization increment. It does not close Batch H or ADR-144. Decoded-frame inspection/quality triage, transient asset lifecycle ownership, external inference-process cancellation, real model-backed output and universal model-family qualification remain open.



## 2026-12-17 — Batch H strict output-inspection schema validation

- Local checkout fast-forwarded to `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **All checks passed** at `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff format --check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **2 files already formatted** at the same HEAD.
- Focused pytest was run immediately before the formatter-only test-layout commits: **23 passed, 5 subtests passed**, with one non-failing AnyIO deprecation warning, at parent `a81edc7400598f62196bfd537455aec2642f9f60`. The subsequent commits `891adb1da83dd385b980d343d8c271a2cfba61c8` and `2d7072317f66eef95cf1eb7fe3941dd8a158192c` only adjusted test formatting; pytest was not rerun at the final HEAD.
- Earlier at `a81edc7400598f62196bfd537455aec2642f9f60`, targeted compileall and repository-root `git diff --check` completed without diagnostics; the later commits only changed test formatting.
- Acceptance: strict `driver_output_inspected` projection and its focused regression tests are accepted for this validation slice. Batch H / ADR-144 remains **PARTIAL**; this does not establish real model inference, output quality, or universal model-family qualification.


## 2026-12-17 — Batch H Product request-task repeated-cancellation cleanup validation

- Developer-local checkout: `d321d2baa6826b3e55715684a52a5bdce22bc824`.
- Focused suite `python -m pytest -q tests/test_video_generation_product_service.py`: **32 passed, 19 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.
- Scoped `ruff check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **All checks passed**.
- Scoped `ruff format --check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **2 files already formatted**.
- `python -m compileall -q agent/inference/video_generation_product_service.py`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.
- The shell was already in `backend/`; the attempted nested `cd backend` therefore returned “No such file or directory”. The pytest and scoped Python/Ruff commands nevertheless ran from the correct `backend/` directory, and the final `cd ..` returned to repository root for `git diff --check`.
- Acceptance: request-task cleanup regression, including repeated cancellation of the waiter while the child task is handling cancellation, is **locally validated PASS**. Cancellation still only guarantees cancellation/reaping of the awaited Python task; it does not prove remote Runtime, external process, or accelerator-kernel termination. Batch H / ADR-144 remains **PARTIAL**.


## 2026-12-17 — Batch H: strict Driver output-finalization telemetry

The `driver_output_finalized` event schema now fails closed unless both success and failure events include the exact registered Driver identity and measured finalization duration. Success requires the exact bounded output projection (`output_bytes`, `frame_count`, `width`, `height`, `fps`) with valid values and no reason code; failure requires a stable reason code and no attributes. Regression tests cover omitted correlation/duration, incomplete and extra success attributes, invalid values and malformed failure payloads. This is a telemetry-contract hardening only; Product finalization semantics are unchanged.

Source/test commits: `5f9d2708e591258795336a8fd0d60696fc62ff13`, `35ba2b5b9be66888932b782a7ce6371b7b7ee0a1`. Formatter-only commit: `037e5e54f03a7db7aaa9b76c10cfd943dc92cfb5`. Developer-local focused validation after formatting: **65 passed, 23 subtests passed**, one non-failing AnyIO `CallSpec2` deprecation warning; Ruff format check, Ruff lint, targeted compileall and root diff-check passed. The reported validation output omitted the exact local HEAD, so no SHA-at-validation claim is made. Batch H / ADR-144 remains PARTIAL; this does not establish decoded-frame quality, external process termination, real model inference or universal family qualification.

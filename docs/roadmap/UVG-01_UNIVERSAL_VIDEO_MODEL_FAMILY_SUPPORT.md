## 2026-12-17 — Batch H Reliability: strict Driver progress event schema (LOCALLY VALIDATED PASS)

- [x] Require `driver_progress` to use the Driver component, progress outcome and exact registered `driver_id`.
- [x] Require the exact attribute projection `progress_percent` + normalized `progress_stage`; reject reason codes, duration and additional/missing attributes.
- [x] Enforce exact-integer percentage semantics in the inclusive range 0–100 and the fixed stage allowlist.
- [x] Preserve the original Driver callback unchanged; omit invalid percentages from telemetry only.
- [x] Developer-local validation at exact HEAD `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`: **65 passed, 23 subtests passed**; Ruff lint/format, targeted compileall and repository-root diff-check passed. One non-failing AnyIO `CallSpec2` deprecation warning remains.

Implementation commit: `134c17c0e5d363fa266b9dcdb5f62eede67d3bc6`; regression-test commit: `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`. This is a focused observability-schema PASS only. It does not establish real model-backed inference, external process/accelerator termination or universal model-family qualification. Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: Driver readiness event contract aligned

The normative Video Runtime Observability Contract and ADR-144 now explicitly include the already-implemented `driver_readiness_resolved` event. Its strict projection distinguishes readiness status from resolver outcome, requires registered Driver identity and measured duration, uses a synthetic model-scoped correlation key, and excludes private exception detail. This is contract/documentation reconciliation only; no runtime behavior changed.

The underlying implementation and focused regressions were developer-locally validated at `de140cc4f13f634d80a4bc1e73b58e453e0facd1` (65 tests, 17 subtests; Ruff, format, targeted compileall and diff-check passed). Formatter-only commit `dd6d418370be25771295bab8ed0f6d6418259cd4` was subsequently pushed; no full rerun at that exact SHA is claimed. Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: Driver readiness telemetry (LOCALLY VALIDATED PASS)

The execution registry now emits the strict `driver_readiness_resolved` event from the registered Driver readiness boundary when a valid model binding is available. The event records measured duration and a bounded ready/blocked status; schema validation enforces Driver identity and outcome/reason consistency. Readiness inspection does not dispatch inference, and exception details are not projected into telemetry.

Developer-local focused validation after formatting: **65 passed, 17 subtests passed**; Ruff format (4 files), Ruff lint, targeted compileall and repository-root `git diff --check HEAD~2..HEAD` passed. The test/static validation was performed at local HEAD `de140cc4f13f634d80a4bc1e73b58e453e0facd1`. Formatter-only commit `dd6d418370be25771295bab8ed0f6d6418259cd4` was subsequently pushed to `main`; the full suite was not rerun at that final SHA. One non-failing AnyIO `PytestRemovedIn10Warning` remains.

Acceptance is limited to readiness telemetry projection and focused regression behavior. It does not prove real model-backed inference, production Runtime/hardware compatibility, process/accelerator termination, or universal family support. Batch H / ADR-144 remains **PARTIAL**.

---

## 2026-12-17 — Batch H Reliability: Observer exception isolation

The execution-registry regression suite now verifies that Observer.record() raising an exception does not alter a successful Driver result and does not mask the typed error from a failing Driver. Developer-local validation passed at exact local HEAD `3ec3fe4d54a19e69bdd026b6bee946ef8e983a5d`: 62 tests, 17 subtests; Ruff, format check, targeted compileall and repository-root diff-check passed. Observer delivery remains synchronous and best-effort; slow/blocking observer behavior and latency isolation remain unqualified. Batch H remains PARTIAL.
## 2026-12-17 — Batch H Reliability: Driver cancellation/timeout terminal telemetry regression (LOCALLY VALIDATED PASS)

- [x] Assert timeout emits `driver_dispatched` followed by `driver_failed` with `DEADLINE_EXCEEDED`.
- [x] Assert external cancellation emits `driver_dispatched` followed by `driver_cancelled`, preserving exact Driver identity and cancelled outcome without retry.
- [x] Developer-local focused pytest: **60 passed, 17 subtests passed**.
- [x] Scoped Ruff lint passed; two target files already formatted.
- [x] Targeted compileall completed without diagnostics.
- [ ] Repository-root `git diff --check` was not present in the supplied terminal output; not claimed.
- Source/test commit: `fa3fc7db0f6e7fabfd3e4c3fbaf8c7c8be1c504d`. Exact local checkout SHA was not printed.
- One non-failing AnyIO `CallSpec2` deprecation warning remains.

Acceptance is limited to timeout/cancellation terminal event classification and no-retry regression coverage. It does not establish remote Runtime, OS process, child-process or accelerator-kernel termination, real inference, output quality or universal model-family qualification. Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Driver output-inspection identity propagation (LOCALLY VALIDATED PASS)

The execution registry emits driver_output_inspected using the exact Driver identity already present in its request-correlated context. A redundant keyword argument was removed after the first local run exposed a duplicate-argument TypeError. The Product-generation integration regression asserts that the recorded inspection event retains engine-a-driver.

Source correction commit: 27f2a02cc1882602041da5be186e7404919537ee. Developer-local macOS validation after fast-forward: **59 passed, 17 subtests passed**; scoped Ruff passed; two files already formatted; targeted compileall and repository-root git diff --check completed without diagnostics. One non-failing AnyIO CallSpec2 deprecation warning remains. The terminal output omitted the exact local checkout SHA.

Acceptance is limited to telemetry identity propagation and its focused regression. It does not establish perceptual quality, MP4 pixel decoding, real model inference or universal model-family qualification. Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Driver output-inspection identity propagation (LOCALLY VALIDATED PASS)

The execution registry now supplies the exact registered `descriptor.driver_id` when emitting `driver_output_inspected`. The previous call omitted this mandatory field, causing the strict event schema to reject and silently drop inspection telemetry. The Product-generation integration regression now asserts that the recorded inspection event retains `engine-a-driver`.

Source/test commit: `00afcd050107b0522fcd20d5e5ad61064f443093`; duplicate-keyword correction: `27f2a02cc1882602041da5be186e7404919537ee`. Developer-local focused validation passed: 59 tests and 17 subtests; scoped Ruff and format checks passed; targeted compileall and repository-root git diff-check completed without diagnostics. One non-failing AnyIO deprecation warning remains. Exact local checkout SHA was not printed. This repairs event identity propagation only; it does not prove perceptual quality, MP4 frame decoding, real model inference or universal family qualification. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H strict Driver model/Runtime resolution event schema (LOCALLY VALIDATED PASS)

- [x] Require the Driver identity field supplied by the exact registered Driver boundary and measured finite resolver duration.
- [x] Require exactly the bounded `resolution_status` attribute.
- [x] Enforce ready/no-reason and blocked/stable-reason consistency for both model and Runtime resolution events.
- [x] Add accepted and rejected regression cases for both resolution event types.
- [x] Developer-local focused pytest: **23 passed, 17 subtests passed**; one non-failing AnyIO `CallSpec2` deprecation warning.
- [x] Scoped Ruff check and two-file Ruff format check passed.
- [x] Targeted compileall and repository-root `git diff --check` completed without diagnostics.

The exact local checkout SHA was not included in the supplied terminal output and is therefore not asserted. Source/test commit: `1fdef0b8daa325d99b068b458a8a778b5f77ac0e`; formatter-only test commit: `4594c7a0fb4e93000844cfaf6aa9baa8756c8d84`. This validates only strict telemetry projection admission; it does not prove Runtime readiness, model inference, external process cancellation or universal family compatibility. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H strict Driver output-inspection event schema (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Require Driver identity, driver component and succeeded outcome.
- [x] Reject reason codes and unmeasured duration on inspection events.
- [x] Enforce exact decoded-frame and metadata-only attribute projections; reject extra/missing fields and boolean frame counts.
- [x] Add accepted/rejected regression cases for both inspection profiles.
- [x] Developer-local focused pytest: 59 passed, 17 subtests passed; one non-failing AnyIO deprecation warning.
- [x] Scoped Ruff and two-file Ruff format check passed; targeted compileall and repository-root git diff --check completed without diagnostics.

Source/test commit: 00afcd050107b0522fcd20d5e5ad61064f443093; duplicate-keyword correction: 27f2a02cc1882602041da5be186e7404919537ee. This schema validates the inspector's declared projection only; it does not establish perceptual quality or MP4 pixel decoding. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H strict Driver output-inspection event projection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The driver_output_inspected event now fails closed unless it carries the exact Driver identity, driver component, succeeded outcome, no reason code and no unmeasured duration. Decoded-frame inspection requires exactly inspection_level, frame_decode_status and a positive exact-integer decoded_frame_count; metadata-only inspection requires exactly the first two fields and explicitly reports unavailable_no_approved_video_decoder. Extra attributes, boolean frame counts, missing Driver identity, contradictory reason/duration fields and decoded-frame claims in metadata-only events are rejected. Event delivery remains best-effort.

Implementation commit: 2efb12b9d3c68d53b0d74aa19b23d28578850fce; regression correction commit: d5d78c50cc4611f0d03512b643f00b29e11eb321. Developer-local focused pytest, Ruff, Ruff format check, targeted compileall and repository-root git diff --check are pending. This accepts neither perceptual quality nor MP4 pixel decoding; Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H execution lifecycle event-schema validation PASS

- [x] Enforce `execution_registry` component and event-specific outcome/reason/identity rules for all four Driver execution lifecycle events.
- [x] Enforce exact dispatched/completed attribute allowlists and bounded typed values.
- [x] Require failed/cancelled events to carry no attributes; require stable failure reason and allow pre-binding failures without Driver identity.
- [x] Add accepted/rejected schema regression coverage, including exact-integer and non-finite telemetry rejection.
- [x] Developer-local focused pytest: **105 passed, 19 subtests passed**, one non-failing AnyIO deprecation warning.
- [x] Scoped Ruff check passed; two-file Ruff format check passed; targeted compileall and diff-check completed without diagnostics.
- [x] Final developer-reported local HEAD: `a76fb457b6cbd56be0b463468c7bd14c95a91363`.

This accepts the execution lifecycle event-schema increment only. Batch H remains PARTIAL; model-backed inference, universal family qualification and outstanding runtime reliability gates remain open.

---

## 2026-12-17 — Batch H strict asset lifecycle event-schema validation PASS

- [x] Require all asset lifecycle events to use the `asset_manager` component and include `driver_id`.
- [x] Require the exact attribute projection `output_bytes` with an exact integer value >= 16.
- [x] Enforce published = succeeded/no reason; rollback = cancelled-or-failed/stable reason; publication failure = failed/stable reason.
- [x] Preserve the dedicated publication-failure schema error classification.
- [x] Add accepted/rejected lifecycle event regressions.
- [x] Developer-local focused pytest: **101 passed, 19 subtests passed**, one non-failing AnyIO deprecation warning.
- [x] Scoped Ruff, two-file format check, targeted compileall and diff-check passed.
- [x] Final developer-reported local HEAD: `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`.

This supersedes the earlier focused 100-test schema checkpoint with validation of the corrective error-classification commit and the full focused suite. Batch H remains PARTIAL; real model/family qualification and the remaining reliability gates are not accepted by this increment.

---

## 2026-12-17 — Batch H strict Runtime observability event-schema validation PASS

- [x] Enforce `driver_output_finalized` component/outcome invariants.
- [x] Require complete bounded output metadata for successful finalization events: output bytes >= 16, positive integer frame count/dimensions, finite FPS in (0, 240].
- [x] Require stable failure reason and empty attributes for failed finalization events.
- [x] Require `video_asset_publication_failed` to include asset-manager/failed classification, stable reason code and output bytes >= 16.
- [x] Add valid/invalid event-schema regression coverage.
- [x] Developer-local focused pytest: **100 passed, 19 subtests passed**, one non-failing AnyIO deprecation warning.
- [x] Scoped Ruff check passed; targeted compileall and diff-check completed without diagnostics.
- [x] Final scoped Ruff format check: **2 files already formatted** at `0c3fc97a696e9047b6f3fa97a787393b3cc36a3b`.

The pytest and other static checks were run at `0c165db6fd8fa2751b2296b7c76e5641666b8724`; the later source change was formatting-only and received a separate successful format/diff check. This accepts the strict event-schema increment only. Batch H remains PARTIAL pending the remaining reliability and real model/family qualification gates.

---

## 2026-12-17 — Batch H inspection and transient asset lifecycle observability (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Observe accepted Driver output inspection with explicit decoded-frame versus metadata-only semantics.
- [x] Record transient asset publication success after client-delivery confirmation.
- [x] Record successful rollback after undeliverable publication.
- [x] Record stable registration and rollback failure categories.
- [x] Correlate lifecycle events with the actual Request, Runtime, model and Driver identities.
- [ ] Developer-local focused pytest, scoped Ruff, Ruff format check, targeted compileall and repository-root `git diff --check`.

These events do not assert perceptual video quality or full MP4 frame decoding. Real model inference, output quality acceptance and universal family qualification remain open. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: Driver model and Runtime resolution events (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Observe model-package resolution at the exact registered Driver boundary.
- [x] Observe Runtime resolution at the exact registered Driver boundary.
- [x] Record measured resolver duration, Driver/model/Runtime correlation and bounded ready/blocked status.
- [x] Add event-schema and successful-resolution regressions.
- [ ] Developer-local focused pytest, scoped Ruff, Ruff format check, targeted compileall and repository-root `git diff --check`.

A blocked resolution is an observed resolver result, not a readiness pass. Output inspection, transient asset lifecycle, real model inference and universal family qualification remain open. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: Driver Product-finalization events (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Emit a correlated `driver_output_finalized` event from the exact registered Driver Product-finalization boundary.
- [x] Record measured finalization duration and bounded output metadata only; failure events retain stable failure categories, not exception messages.
- [x] Preserve exact Driver/request/Runtime/model binding and keep telemetry best-effort.
- [x] Add success and fail-closed finalization telemetry regressions.
- [ ] Developer-local focused pytest, scoped Ruff, Ruff format check, targeted compileall and repository-root `git diff --check`.

This records Product projection/finalization only. It does not claim decoded-frame inspection, quality acceptance, transient Chat asset publication, real model inference or universal family qualification. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Reliability: measured Driver progress telemetry (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Observe the existing registered-Driver progress callback at the execution-registry boundary without changing the callback's values or invocation.
- [x] Emit `driver_progress` only for exact integer percentages from 0 through 100 supplied by the Driver; do not synthesize progress.
- [x] Normalize stage labels to a fixed allowlist and map unknown values to `other`; never retain raw stage strings.
- [x] Add regressions for callback preservation, bounded progress events and rejection of invalid percentages.
- [ ] Developer-local focused pytest, scoped Ruff, Ruff format check, targeted compileall and repository-root `git diff --check`.

This increment extends the application-composed recorder with measured Driver progress only. Resolve/readiness events, output-inspection and transient-asset lifecycle events, common output pipeline completion, real model inference and universal family qualification remain open. Batch H / ADR-144 remains PARTIAL pending local validation and remaining UVG-11/ADR-144 acceptance.

---

## 2026-12-17 — Batch H focused local validation checkpoint (PARTIAL)

- [x] Developer-reported macOS focused pytest for the four observability/execution/composition/lifespan modules: **59 passed** (3.15s).
- [x] Scoped Ruff lint for the application composition, observability/execution modules and related tests: **All checks passed!**
- [x] Earlier supplied targeted `compileall` and repository-root `git diff --check`: no diagnostics.
- [ ] Resolve and rerun `ruff format --check`; the previous supplied result reported six files would be reformatted.
- [ ] Record the exact local checkout SHA and continue remaining ADR-144 reliability / universal-family acceptance.

One non-failing AnyIO `CallSpec2` deprecation warning was emitted. The focused pass validates only the named regression slice and lint command; it does not prove real model inference, external Runtime cancellation, persistent/remote telemetry, or universal model-family qualification. Batch H remains **PARTIAL**.

## 2026-12-17 — Batch H Reliability: application-composed Runtime observability (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Reuse the existing bounded, privacy-preserving BoundedVideoRuntimeEventRecorder; do not add a second telemetry store or external dependency.
- [x] Compose exactly one recorder in backend/main.py and inject the same instance into the sole VideoGenerationExecutionComposition / VideoGenerationExecutionRegistry.
- [x] Retain the recorder on app.state.video_runtime_event_recorder for trusted in-process diagnostics; do not expose an unauthenticated event API.
- [x] Add composition-root and registry-composition regressions proving the recorder identity is shared.
- [x] Drop invalid/unrepresentable event payloads without allowing telemetry validation to escape into inference execution.
- [ ] Developer-local focused pytest, Ruff, targeted compileall and repository-root git diff --check.
- [ ] Review the local test output before recording Validation PASS.

Reliability boundary: this increment activates existing dispatch/completion/failure/cancellation events for the production application composition. The recorder remains in-memory, bounded (default 1,024 events), best-effort and non-durable. It does not add progress-stage or transient-asset events, persistent telemetry, remote export, real model inference, external Runtime cancellation proof or universal family qualification. Batch H remains PARTIAL pending local validation and the remaining ADR-144 reliability acceptance.

---

## 2026-12-17 — Batch G coding closure: macOS Desktop validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `69cf3cf`: `flutter analyze` reported no errors (179 issues in total, the same count as before, including one `unused_local_variable` warning); the full `flutter test` run passed (**942 tests, All tests passed**). This supersedes the earlier "Desktop validation pending" status. Batch G source work is complete and its automated validation passed. Desktop Chat acceptance, real Runtime/accelerator cancellation and model-backed qualification remain open, so Batch G acceptance stays **PARTIAL**.

---

## 2026-12-17 — Batch G coding closure: Provider verification binding and Driver-owned rules (BACKEND VALIDATED; DESKTOP VALIDATION PENDING)

Provider records now bind the exact model and Runtime fingerprints of a completed generation (registry schema v3, written only once a record has them; v1/v2 records still load). Provider listing and readiness expose `generation_verified`. The CogVideoX frame rule is owned by its request model, ComfyUI readiness validation moved out of the common API, Driver candidacy no longer lists families, preflight descriptors declare output formats, and Desktop restores the video Provider per conversation (in memory only).

Retained by design: the Wan preflight panel is selected by its `profile_schema` value, not by family name; the legacy family endpoints remain for compatibility.

Claude ran the video/ComfyUI Backend slice on Linux (Python 3.13): **593 passed, 1 skipped, 233 subtests passed**; scoped Ruff, compileall and `git diff --check` passed. No Dart toolchain was available, so `flutter analyze` and `flutter test` are pending. Batch G source work is complete; Batch G acceptance stays **PARTIAL** until Desktop validation, Desktop Chat acceptance, real Runtime cancellation and model-backed qualification are evidenced.

---

## 2026-12-17 — Batch G Provider registration: macOS Desktop validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `301102c`: `flutter analyze` reported no errors, with the same total of 179 issues as the previous run (including the `unused_local_variable` warning in `lib/screens/native_inference_screen.dart:5211`); the Provider panel, Chat model router, native inference service, Driver policy and preflight dialog test files passed (**184 tests, All tests passed**). This supersedes the earlier "Desktop validation pending" status. It is not an end-to-end Chat generation run. Desktop Chat acceptance, cancellation in the real Runtime/accelerator and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Provider registration follows Backend Driver selection (BACKEND VALIDATED; DESKTOP VALIDATION PENDING)

Desktop Provider registration no longer treats GGUF video as Wan-only: every downloaded video model can be registered and the Backend selects the Driver or records a blocked Provider. Registration no longer requires a component download first; the Backend returns `setup_action: "video_components"` and Desktop then offers the download. A model that ComfyUI does not admit falls back to generic registration. Stale Wan-only Chat and Provider texts were removed.

Claude ran the video/ComfyUI Backend slice on Linux (Python 3.13): **592 passed, 1 skipped, 233 subtests passed**; scoped Ruff, targeted compileall and `git diff --check` passed. No Dart toolchain was available, so `flutter analyze` and `flutter test` are pending. Desktop Chat acceptance, cancellation in the real Runtime/accelerator and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair: macOS validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `b453740` (source repair `cbbacf7`): `flutter analyze` reported **no errors**, 179 issues in total including one `unused_local_variable` warning (`lib/screens/native_inference_screen.dart:5211`), so the analyzer is not clean. The Provider panel, Driver policy, native inference service, preflight dialog and Conversation Timeline test files passed (**211 tests, All tests passed**). This supersedes the earlier "local validation pending" status. It is not an end-to-end Chat generation run; Desktop Chat acceptance and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`desktop/lib/screens/provider_panel.dart` had not parsed since `a8271d0e0` (2026-12-13): a patch step expanded `$'` inside a regular expression and pasted a second copy of the file tail there. Developer-reported `flutter analyze` showed the resulting errors. Commit `cbbacf736783a620c6d22c79a37268afdfef129c` removes the duplicate and restores the two hunks (ComfyUI video Provider registration, Active Provider `driver_id`) that had landed only inside it. No Dart toolchain was available to Claude, so `flutter analyze` and `flutter test` are pending. Earlier Desktop PASS entries covered other files and did not show that the application compiled. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G process-group termination: macOS focused validation PASS

- [x] Developer-reported macOS validation (Python 3.14.6, pytest 9.2.0) after fast-forwarding `main` to `f17bd63`: the process-group, Diffusers adapter, stable-diffusion.cpp adapter and transcoder test modules passed **29/29**, with one non-failing AnyIO `CallSpec2` deprecation warning. Source commit `fb9dfb7`. This supersedes the earlier "macOS pending" status.
- [ ] Desktop Chat acceptance for the managed Driver path.
- [ ] Real model-backed Runtime/accelerator qualification, including accelerator release after cancellation.

Accelerator-kernel release, descendants that create their own session, Desktop Chat acceptance and real model-backed qualification remain unproven. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G managed Wan/CogVideoX process-group termination (LINUX VALIDATED; macOS PENDING)

- [x] Cancellation or timeout of Wan (stable-diffusion.cpp), CogVideoX (Diffusers) and output transcoding now terminates the whole request-owned POSIX process group through `agent/inference/video_process_group.py`: SIGTERM, a bounded wait for every member (not only the leader), SIGKILL escalation, and leader reaping that a repeated cancellation cannot interrupt. Commit `fb9dfb7a0ccdfa3b8d8629857db9cc7772560932`.
- [ ] Developer-local macOS validation of the focused process-group and adapter tests.
- [ ] Desktop Chat acceptance and real model-backed Runtime/hardware qualification.

A descendant that creates its own session escapes the group. Release of accelerator kernels, ComfyUI-side execution, Desktop Chat acceptance and real model-backed qualification are not established. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G ComfyUI request-scoped cancellation + quarantine: LOCAL VALIDATION PASS

- [x] Validate the six focused ComfyUI execution/API/Product pytest modules locally: **88 passed, 16 subtests passed** at `6855299c65b84750eea1266edfa14ef24df3ec56`.
- [x] Scoped Ruff passed; targeted compileall and repository-root `git diff --check HEAD~3..HEAD` completed without diagnostics; HEAD matched the expected revision.
- [x] Validate the six cancellation/command/quarantine regressions as part of the focused suite.
- [ ] Qualify process/accelerator termination beyond ComfyUI queue-level state.
- [ ] Complete Desktop Chat acceptance and real model-backed Runtime/hardware qualification.

The local run emitted one non-failing AnyIO `CallSpec2` deprecation warning. The quarantine remains process-local and is not durable across Backend restart; queue absence is not proof of OS process or accelerator-kernel termination. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G ComfyUI cancellation quarantine hardening (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

- [x] Quarantine the application-composed ComfyUI execution client if cancellation/cleanup cannot confirm the exact job left the queue; reject subsequent submissions through that client.
- [ ] Validate cancellation quarantine regression and the full focused ComfyUI execution API suite locally.
- [ ] Qualify process/accelerator termination beyond ComfyUI queue-level state.

This is a process-local fail-closed guard, not durable recovery after Backend restart and not OS process termination. Batch G remains PARTIAL.

---

## 2026-12-16 — Batch G ComfyUI request-scoped cancellation implementation (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

- [x] Remove global interrupt from request cancellation; queue-delete and interrupt only the exact accepted ComfyUI `prompt_id`.
- [x] Verify exact prompt absence from both running and pending queue projections under a bounded deadline; reject malformed state and report unconfirmed cancellation.
- [x] Accept empty HTTP 200 responses from ComfyUI command endpoints.
- [ ] Developer-local validation of the six new regressions, scoped Ruff, compileall and repository-root diff-check.
- [ ] Qualify termination of any external child process or accelerator execution; ComfyUI queue absence is not that evidence.
- [ ] Complete Desktop Chat acceptance and real model-backed Runtime/hardware qualification.

Batch G remains PARTIAL. The earlier broad external-cancellation checkbox is narrowed by this source increment but is not marked complete until the local tests and runtime-specific process evidence exist.

---

## 2026-12-16 — Batch G Product lifecycle integration reconciliation (CURRENT STATUS)

- [x] Move managed Wan, CogVideoX and ComfyUI Product lifecycle bodies into their family-specific Driver integration modules.
- [x] Keep the shared Product orchestration module family-neutral and transport-neutral (request context, dependency bundle, domain errors and shared helpers).
- [x] Centralize bounded progress admission, registered Product dispatch/task waiting, and transient Chat asset publication with rollback when the asset cannot be delivered in the application-scoped `VideoGenerationProductService`.
- [x] Preserve the distinct Native ComfyUI user-owned workflow lifecycle.
- [x] Developer-reported macOS validation at source commit `d54110a`: video/ComfyUI Backend slice **561 passed, 216 subtests passed**, one non-failing AnyIO warning. See `docs/history/VALIDATION_LOG.md`.
- [ ] Qualify cancellation through the actual Runtime/external inference process; current task cancellation only cancels/reaps MYAGENT's awaited coroutine and is not evidence that a remote process stopped.
- [ ] Complete Desktop Chat acceptance for the managed Driver path.
- [ ] Qualify real model-backed outputs and exact Runtime/model/accelerator revisions before making compatibility claims.

**Reconciliation:** Earlier entries below this section are historical checkpoints. Their unchecked API-owned transient-publication and shared-family-orchestration items are superseded by the implementation above; do not interpret those historical checkboxes as current source state. Batch G remains **PARTIAL** until the remaining cancellation, Desktop and real-inference/Runtime acceptance criteria are evidenced.

---

## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G bounded Product progress reservation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX now share a bounded progress-record reservation helper. Duplicate active request IDs are rejected before any eviction; expired terminal records are pruned; capacity pressure evicts only terminal records. If all 64 slots are occupied by active or non-terminal records, the request fails closed with HTTP-mappable 429 VIDEO_PROGRESS_CAPACITY_REACHED. Malformed status values are never treated as evictable terminal state. Added regressions for full-active capacity, terminal-only eviction and duplicate preservation.

Source commits: 11d26c802f64c9dffea2411c238cad1ad32e34fa, 11965961517e3c3a0fd5cb082e36b5d2b3a762c6, 0df018420192d6c92596d38c775d729deb732e32. Test commit: 5588a086ad026ba5aec61141b3f00ca4b865a8e8.

This is source/static-review evidence only. Local pytest, Ruff, compileall and git diff --check have not been run for these commits. No validation PASS or real inference/runtime qualification is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G explicit Product request capabilities (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Removed the managed Product orchestration escape hatch to FastAPI/application state. `VideoGenerationProductRequestContext` now carries the validated execution registry, the application-owned progress-record mapping and the disconnect capability explicitly; Wan/CogVideoX orchestration reads those capabilities directly and no longer accesses `request.app.state`. Module-global default Product dependencies were removed, and both family orchestration entrypoints require the explicitly composed dependency bundle. The API adapter now captures application-scoped Product service and transient-asset adapters in the dependency closures while constructing the transport-neutral context.

Added context regressions for explicit registry/progress capabilities, missing or untyped capabilities, absence of an `app_state` escape hatch, and explicit dependency injection. Existing cancellation, progress, model/Runtime resolution, Wan transcoding, transient asset registration and Native ComfyUI paths were intentionally left behaviorally unchanged. Static source review confirms no `request.app_state`/`context.app_state` access or module-global default dependency remains in the managed orchestration module. This is not local test evidence: pytest, Ruff, compileall and `git diff --check` have not been run here. Developer-local validation is required; Batch G remains PARTIAL.

## 2026-12-16 — Batch G exact Product builder ownership validation PASS

The managed Product composition now verifies that a payload builder is bound to the exact Driver instance registered for the requested Driver ID. Regression tests reject foreign-instance and free-standing builders. Developer-reported local validation at `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c` passed **131 focused Video Backend tests**, scoped Ruff, targeted compileall and repository-root `git diff --check`. The pulled HEAD also contains CU-J changes not covered by this Video validation. This closes a composition identity check only; the API still owns the generation lifecycle callback and associated preflight/progress/cancellation/transcoding/asset responsibilities. Native ComfyUI remains separate. Batch G remains open; real model inference, production Runtime qualification, actual inference cancellation and universal compatibility are not established.

## 2026-12-16 — Batch G composed Product adapter validation PASS

The generic managed Product API now uses the application composition seam to bind each registered Driver's strict Product payload builder to its asynchronous Product lifecycle callback. The focused local Backend validation at `eadddd63d6976cd1ce42c8cafc4d7441fb641afa` passed **137 tests**, scoped Ruff, targeted compileall and repository-root `git diff --check`. The composition test module was included twice in the test command. This is composition-boundary evidence only: the API still owns model/Runtime preflight, progress/disconnect handling, Wan transcoding and transient asset registration. Native ComfyUI remains separate. Batch G remains open; real model-backed inference, production Runtime qualification, actual inference cancellation and universal compatibility are not established.

## 2026-12-16 — Batch G registry-owned Product response identity validation PASS

`VideoGenerationExecutionRegistry.execute_product` now attaches the exact registered Driver ID to every validated Product response. Any Driver ID supplied by an executor must still match the registered descriptor; omitted identity is supplied by the registry. The API no longer mutates the result after dispatch. A regression covers the omitted-ID case. Native ComfyUI remains a separate integration path.

Developer-reported validation at `ee29001dd7f9427c0596f450f0a90e678299dd0c`: **125/125** focused Backend tests passed; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. This closes the Product response identity ownership gap only. Existing API-level orchestration callbacks, live model/runtime qualification and universal compatibility remain open; Batch G remains open.

## 2026-12-16 — Batch G Driver-owned Product request adapters validation PASS

Wan and CogVideoX strict Product request payload schemas now reside in their Driver modules. Their async Product adapter methods validate the family payload and call orchestration callbacks injected during trusted Backend composition. The API no longer owns these family-specific payload model definitions or the separate family executor wrapper functions; the common Product route continues to dispatch through the execution registry. Native ComfyUI remains a separate integration path.

Developer-reported local validation at source HEAD `0201172a4c8233c4f33d63d77ad360d6064dcc36`: **124/124** focused Backend tests passed, scoped Ruff passed, targeted compileall completed, and repository-root `git diff --check` completed without diagnostics. See `docs/history/VALIDATION_LOG.md`.

This increment establishes Driver ownership of strict Product request schemas and the request-adapter entrypoint only. Existing API orchestration functions are still injected into the Drivers; full orchestration migration, unified Desktop Chat integration, real model/runtime qualification and universal compatibility remain open. Batch G remains open.

## 2026-12-16 — Batch G generic Driver Product dispatch validation PASS

The common managed `POST /generate/driver` facade now dispatches through the Product executor registered against the exact Driver ID in `VideoGenerationExecutionRegistry`. The registry validates registration identity, immutable common/parameter inputs, async executor behavior, and response binding; composition rejects executor registration after sealing. Wan and CogVideoX strict payload adapters are bound during composition. A custom future-Driver API regression proves that a new registered Driver can use the route without a new family-specific API branch. Native ComfyUI remains a separate integration path.

Developer-reported local validation at source HEAD `f4423ed4c7ae12d529b5b8444914e94360f904b1`: **124/124** focused Backend tests passed; scoped Ruff, targeted compileall and repository-root `git diff --check` completed successfully.

This closes the API-level hard-coded Wan/CogVideoX dispatch gap for the current managed Product route. It does not yet move all strict family payload/orchestration logic into Driver classes and does not qualify live inference, production Runtime/model/accelerator combinations or universal compatibility. Batch G remains open pending the remaining Driver/Product lifecycle integration and closure evidence.

## 2026-12-16 — Batch G Driver-owned Product parameter normalization validation PASS

The Product execution registry now delegates managed Driver parameter normalization through an optional Driver-owned hook and validates the returned mapping. Wan and CogVideoX implement strict family schemas; CogVideoX additionally enforces its frame-count constraint. The common `POST /generate/driver` facade consumes the normalized parameters before constructing the strict family adapter payload. Missing hooks and malformed/non-mapping normalization results fail closed. Native ComfyUI remains outside this managed Driver path.

Implementation/fix commits: CogVideoX input-type correction `f821d533a28aa8adc7ae1a7fc474748ff1d54791`; registry missing-hook contract correction `e5631babe46c5679842639a0e63eb2a6945485cd`; Wan input-type correction `f0eb2659e46efa83a88688373def877d7f076a53`; API import cleanup `957ad3df35bc4526378c9088371b327ccfdeaebc`; regression expectation aligned with fail-closed TypeError contract `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`.

Developer-reported local validation at source HEAD `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`: focused Backend suite **113/113 tests passed** across execution contract, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff reported **All checks passed**; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. Negative-path tests intentionally emitted logged ValueError/ValidationError traces and the suite completed with `OK`.

This validates Driver-owned parameter normalization and its current Wan/CogVideoX integrations only. The common facade still performs family-specific payload model construction and dispatches to legacy family orchestration; generic Driver-owned adapter dispatch remains the next Batch G gap. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G Driver-owned Product request/result contract validation PASS

The managed Wan and CogVideoX Drivers now construct their engine-neutral execution requests from the trusted Product build context and finalize execution output into the common Product result projection. The API consumes the finalized result while retaining API-owned Chat asset registration and Wan output transcoding. The execution registry validates Driver/request/result binding and provenance. Source commits: contract `d0c9bae5dbe554dd6ca81d5ef1870928c0fb294f`, Wan `64776026426d6131cff2ff450fc8ac32161009e5`, CogVideoX `b05db0028596670a3b1b85ae9da29822dadb6ad9`, API `8d04ebae`, contract regression `5fbf2c15`; lint/import corrections `5b1b09e79fac88c79fc5b6e9643d1e8977f6e072` and `13295650224a25e394c1f906c9aa658b393d1214`.

Developer-reported local validation at `13295650224a25e394c1f906c9aa658b393d1214`: focused Backend suite **109/109 passed**; scoped Ruff reported `All checks passed!`; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. This validates the request-build/finalization contract and its current Wan/CogVideoX integrations only. The common `/generate/driver` facade still contains family-specific payload validation and dispatch to legacy family orchestration; this is the next bounded Batch G integration gap. Native ComfyUI remains outside this managed Driver path. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G managed video Product integration validation update

The common managed-video Chat path now dispatches Wan and CogVideoX through the Driver-aware Product API facade while preserving strict family adapters and keeping Native ComfyUI separate. Developer-reported focused validation passed **108/108 Backend tests** (Provider API, execution contract, CogVideoX, Wan and Runtime resolution), scoped Ruff and targeted compileall; Desktop native inference service tests passed **152/152**. Dart formatting was applied to the three target Desktop files. Targeted Flutter analysis reported **102 info-level lints** and no warning/error diagnostics; it is not a clean analyzer pass. Repository-root `git diff --check` completed without diagnostics.

This accepts the focused Product integration/API and Desktop service-test slice only. The Driver-owned request-construction/finalization contract and full Batch G closure remain outstanding. No real model-backed inference, production Runtime qualification or universal compatibility is claimed. Exact command and result: `docs/history/VALIDATION_LOG.md`.


## 2026-12-15 — UVG-09 Driver-owned Wan/CogVideoX readiness validated

Wan and CogVideoX now implement the shared Driver-owned readiness projection. The common helper resolves each Driver's exact package through its injected model resolver and the exact signed Runtime/host/compute state through the application-composed compatibility resolver. `main.py` injects those authorities; the Provider readiness endpoint dispatches registered managed Drivers through `VideoGenerationExecutionRegistry.resolve_readiness`. Native user-owned ComfyUI remains a separate Product path, while managed ComfyUI keeps its dedicated resolver.

Developer-reported local Backend validation passed **105/105** focused tests, scoped Ruff, targeted compileall and repository-root `git diff --check` at source HEAD `5b36909c93d72589ae799344b7e0f25eae1fcfdc`. Details: `docs/history/VALIDATION_LOG.md`.

This closes the current Driver-owned readiness implementation slice, not all of UVG-09/10. The next bounded integration is family-neutral generation request construction/dispatch and Chat submission for eligible application-owned Drivers, while preserving explicit Native ComfyUI separation. Real model-backed inference and platform/model qualification remain governed by UVG-12/13.

---

## 2026-12-15 — Batch G Desktop Driver admission guard validated

The Chat Desktop no longer treats a Provider with a null Driver ID as Wan. The fail-closed policy admits only the currently registered Chat execution IDs (Wan, CogVideoX and managed ComfyUI), returning stable blocked reason codes for missing and unknown IDs. Implementation commits: `ea265ce902eb74ffad5ce0fa0556905130c032d6`, `efb3186fe485ab3210d54a3d1434bc6088d12a1e`, `24ca68302da621dd684ce44725805da70249591d`, `9e84d6c77f5a4ffa9792474fd348758d94ba0bbb`, and analyzer correction `a75440e13216c650e1297272afc5bc9f5280e693`.

Developer-local validation passed **3/3** focused Flutter tests, targeted Flutter analysis (**No issues found**) and repository-root `git diff --check`. This is a focused Desktop guard increment, not end-to-end Chat generation validation. Batch G remains open; next backend integration work is to move production Wan/CogVideoX readiness resolution behind their Driver-owned hooks and reduce API family-specific readiness branching.

---

## 2026-12-15 — UVG-09 generic Driver-owned Provider readiness dispatch validated

The Provider readiness API now dispatches registered non-CogVideoX Driver IDs through the execution registry's generic Driver-owned readiness hook. Dedicated Wan and ComfyUI paths remain separate; CogVideoX continues to use its exact package/runtime resolution path. The registry supports sync/async hooks and validates the readiness projection against the registered descriptor. Dispatch correction: `3376bad32437609ae6315f50b3e34d8e085c7220`.

Developer-reported local Backend validation passed **85/85** focused tests, scoped Ruff, targeted compileall and repository-root `git diff --check`. This is a focused UVG-09 contract increment. It does not complete UVG-09/10, prove that all production Drivers implement readiness, or qualify live model/runtime/accelerator combinations and universal compatibility. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — UVG-09 Wan Provider projection validation

Wan inventory candidate recognition now resides in `WanStableDiffusionCppVideoDriver.matches_inventory_model`. New Provider registration and legacy Provider listing/readiness use the trusted execution registry's Driver-owned inventory projection; the residual API-side Wan identity fallback was removed. Regression coverage verifies exact Wan model identity plus declared video-generation capability, and migration of a legacy Wan Provider through the registered Driver. Developer-reported local validation passed **78/78** focused Backend unittests, scoped Ruff, targeted compileall and repository-root `git diff --check`. This is focused regression evidence only: UVG-09/10, live model-backed inference, exact Runtime/model/accelerator qualification and universal compatibility remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — UVG-09 Provider projection fallback regression validated

The legacy Provider listing/readiness projection now preserves explicitly persisted known Driver identities when inventory retrieval returns 503, while legacy or unknown models still require an unambiguous Driver-owned inventory match. The regression correction is committed as `3dca34e996c09528bc93cc36b616744b90922086`. Developer-reported Backend validation passed **68/68** focused unittests, scoped Ruff, targeted compileall and repository-root `git diff --check`. This validates the focused fallback/projection contract only; UVG-09/10, live model-backed inference, exact Runtime/model/accelerator qualification and universal compatibility remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — UVG-09 Provider candidate projection and readiness separation (DEVELOPER LOCAL VALIDATION PASS)

The sole `VideoGenerationExecutionRegistry` now exposes a read-only Driver-owned inventory-candidate projection. A registered Driver may recognize pinned inventory metadata without performing package resolution or Runtime readiness. CogVideoX T2V uses exact pinned Hugging Face revision metadata, Safetensors format, the CogVideoX transformer architecture and text-to-video task to identify a Provider candidate. Provider registration stores the candidate Driver ID without calling the package resolver; readiness continues to verify the exact package and signed Runtime separately. Unrecognized Safetensors video models are retained as blocked Providers with a null Driver; multiple matching registered Drivers fail closed as ambiguous. This is a narrow UVG-09 improvement, not complete family-neutral Provider migration. Developer-reported local Backend validation passed: 67 focused unittests, scoped Ruff, compileall and repository-root git diff-check. Exact local HEAD SHA was not supplied; see `docs/history/VALIDATION_LOG.md`. This remains a narrow UVG-09 increment, not complete family-neutral Provider migration.

Source commits: `a054067cda23b7bdeee26e3b384b0f9f9810d41e`, `c08e740745f8c521d64d559374f640be6f6bc399`, `4d8a3cbc097208514da8d9b7e9319fbc4394f482`, `d1ba855d25996f6edfeb064e67cb7e0ef47e1d46`, `685267ba1b1ec8dc2efcd416276db5e9329c6578`, `ae204f556e92487d90cf0d17df47bcee21b87dbf`, `f4579632a92e0d74976049762040559097e43abb`, `9a19256a5ad0bf28d10e76fc3234d9cff535dde9`, `c4510d6b9f9e0163f12f0214e0c9ffc650352ad5`, `1d5ac5f6c4cde433bb178d248fedd0952a73a788`.

---

## 2026-12-15 — Batch G Desktop native workflow idempotent retry (DEVELOPER LOCAL VALIDATION PASS)

The Desktop native workflow screen retains the exact request envelope after an ambiguous HTTP outcome and retries with the same Request ID, conversation, task, graph and output-node selection. The service treats transport failures/timeouts and Backend's duplicate-in-flight response as retryable. A completed Backend request can be replayed through its existing process-local idempotency ledger without repeating ComfyUI execution or transient asset registration. Added service and screen regressions for duplicate-in-flight classification and same-identity retry.

Source/test commits: `4e11812ea49a580c04846bfc6cf0534813777281`, `dcb58abbfede3ccb4cbed9937bcf112fc296e651`, `b99e3cdce902d380199e1f77203aeb4069941696`, `09101ebd3b1eca85a11384cb221f991d8a36b1ef`, `251e83345b040e24d0d9a3422a5781b9cabcc92d`, `532c4a96f8208953ba2fcecff26f7e01c8afad73`. Developer-local validation: **43/43 focused Flutter tests passed**, targeted analyzer **No issues found**, and `git diff --check` emitted no diagnostics. Formatter was not run. This does not change the process-local/durability boundary or qualify live model-backed inference and universal compatibility.

---

## 2026-12-15 — Batch G Desktop native workflow idempotent retry (DEVELOPER LOCAL VALIDATION PASS)

The Desktop native workflow screen now retains the exact request envelope after an ambiguous HTTP outcome and retries with the same Request ID, conversation, task, graph and output-node selection. The service treats transport failures/timeouts and Backend's duplicate-in-flight response as retryable. A completed Backend request can be replayed through its existing process-local idempotency ledger without repeating ComfyUI execution or transient asset registration. Added service and screen regressions for duplicate-in-flight classification and same-identity retry.

Source/test commits: `4e11812ea49a580c04846bfc6cf0534813777281`, `dcb58abbfede3ccb4cbed9937bcf112fc296e651`, `b99e3cdce902d380199e1f77203aeb4069941696`, `09101ebd3b1eca85a11384cb221f991d8a36b1ef`. Focused developer-local Flutter validation remains pending. This does not change the process-local/durability boundary or qualify live model-backed inference and universal compatibility.

---

## 2026-12-15 — Batch G Desktop inline-video initialization-error fallback validated

The Conversation Timeline inline player now handles controllers that complete `initialize()` but expose `VideoPlayerValue.hasError`: the existing unavailable-preview fallback is shown, explicit Save / Open remains available, and controller/temp-directory cleanup runs. Developer-local validation passed **36/36** focused widget tests; targeted Flutter analysis reported **No issues found**; `git diff --check` emitted no diagnostics. No formatter run is claimed. Source commit: `13ebdde9ce87a4298470ba152c5ba14261fda7ed`; test commit: `eb009a10a6a213a4e4fc7df17f78d0ca4dce455a`. This is a Desktop failure-path regression, not native codec, live ComfyUI inference or model-family qualification. See ADR-144 Product protocol and Validation Log.

---

## 2026-12-15 — Native ComfyUI execution phase visibility (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The user-owned native workflow API now provides an authenticated progress projection bound to both request ID and conversation ID. It exposes only task, lifecycle status and coarse phase; unknown requests and wrong conversation owners share the same 404 response. Desktop polls with its screen-owned HTTP client and displays whether ComfyUI is executing the graph or Backend is registering output assets. Polling remains observational and does not cancel or fail generation. This is not percentage or node-level progress. Backend/Flutter local validation is pending. See the ADR-144 Product protocol and Validation Log.

---

## 2026-12-15 — Trusted Local process-binding liveness recovery (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The user-owned Native ComfyUI Product status path now revalidates the stored process binding and reports a stale PID/listener as unavailable. Explicit attach can recover from a stale binding by closing only MYAGENT's old HTTP client and attaching to a newly selected PID/port, but only when no workflow is running. Valid bindings cannot be replaced; active executions block reattachment. The process remains user-owned and is never terminated by this lifecycle.

Implementation: 2172793cb3f184e1c051f3432a83d0170e0cbbb4. Tests: `188f0253d2418f9fb902e78a6124cbea52afee64`, `10111aa724bd6640de409ddc1a50b59b62af8479`. Developer-reported Backend validation passed 33/33 focused Product API tests, including stale-binding recovery and detach; Ruff, compileall, format check and diff-check passed. Desktop service/screen validation passed 37/37 tests with targeted analysis and formatter/diff checks clean. This does not qualify model-family compatibility or live inference.

---

## 2026-12-15 — Desktop Conversation Timeline video playback controls (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The inline Conversation Timeline control surface now exposes elapsed/total duration (including hour formatting) alongside the existing Play/Pause and seek controls. Widget regressions exercise the controls through an injected fake VideoPlayerController and verify disposal cleanup. Commits: `30b982a0ae34cf6486779d74803689b65d9451f1`, `5552fa8845d070dbf6458d660e71abbe8b503381`. Local validation is pending. This is a Desktop integration slice; it does not establish native codec compatibility, live ComfyUI inference, or universal model-family support.

## 2026-12-14 — ADR-147 Product integration scope amendment: user-owned ComfyUI is the primary native path

ADR-147 supersedes the earlier managed-catalog-first Batch F scope for a user's own ComfyUI environment. The user-owned Native Product path now supports explicit PID/port attachment with Trusted Local acknowledgement, authenticated status/attach/execute, native API-format graph forwarding for both image and video, bounded task-specific output assets, active-conversation publication, request idempotency and request-scoped cancellation. Desktop exposes process selection/consent and workflow import/execute/cancel. The process-detach lifecycle is developer-locally validated by the focused Backend Product API suite (33/33) and Desktop service/screen suite (37/37); detach leaves the user-owned ComfyUI process running.

This user-owned path does not require MYAGENT model, workflow-template or Custom Node catalogs. The existing managed ComfyUI Driver/catalog/installer path remains a separate optional MYAGENT-managed facility and must not gate user-owned execution. No real model-backed inference or universal model-family compatibility is claimed. See ADR-147, the ADR-144 Product protocol and Validation Log.

---

## 2026-12-13 — Batch F scope reset to universal ComfyUI image/video integration

The forward Batch F scope is now a single managed ComfyUI execution engine for compatible image and video model families. The existing model-family-neutral workflow service, typed compiler, package catalogs and UMRP authorities are the foundations to complete, not separate or optional experiments. The earlier UVG-08 blocked decision is historical evidence only. Trusted Local ComfyUI is the MVP posture; OS sandbox proof is deferred, not a prerequisite for the first implementation. Model-specific templates and exact package/runtime declarations remain required. No claim of implementation or production readiness is made by this roadmap update.

# UVG-01 — Universal Video Model-Family and Driver Support

**Parent contract:** `docs/protocols/UNIVERSAL_VIDEO_GENERATION_RUNTIME_CONTRACT.md`
**Architecture decision:** ADR-144 — Universal Video Model-Family Driver Architecture
**Parent architecture:** ADR-124 — Model-Agnostic Video Generation Runtime and Chat Integration
**Status:** Batches A–D retain accepted focused local Backend evidence. Batch E / UVG-07 remains PARTIAL pending its own local validation. Batch F / ADR-144 has the universal ComfyUI video Driver and Backend production-composition seam source-implemented; the composition increment has developer-reported local PASS (187 ComfyUI tests, targeted Ruff, compileall and root diff-check). The seam remains opt-in because the native XPC Host still advertises no usable execution capability and production model/template/package records are empty. Trusted Local is the MVP posture, but real ComfyUI process launch and model-backed inference are not yet available.
**ComfyUI / ADR-146 status:** bounded local API discovery, typed workflow compiler, managed artifact resolver, full input-socket schema pinning, immutable node/workflow catalog foundations and the universal video Driver are source-implemented. The Backend Driver composition seam verifies exact supervisor ownership, Runtime identity and loopback endpoint binding; its reported local validation is accepted (see Validation Log). No production package/template records are populated; the native XPC Host still reports no usable launch capability; no ComfyUI Driver is registered by default and no model-backed image/video inference is enabled.
**Execution strategy:** bounded architectural batches; preserve existing video generation behavior until each replacement passes local validation.

## Batch A delivery status

**Batch A delivery status (2026-12-11):** source inventory, v1 package/capability models, parser, JSON Schema and focused tests are committed on `main`. Developer-reported local validation passed 30 focused tests, Ruff, targeted compileall and repository-root diff-check at `996db5976dea1b5a9b241fd9a7b4a20d67d836ae`; UVG-01/02 source-contract validation is accepted. This does not validate real model inference or production route migration. No production Provider/API/Chat route or additional model family is enabled by Batch A.


### Batch G — transport-neutral Product context (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Introduce a FastAPI-independent Product request context carrying application state and a disconnect capability.
- [x] Replace orchestration-owned HTTP exceptions with a typed Product error; map it to HTTP responses in the API adapter.
- [x] Bind Wan/CogVideoX dependencies and generic registered-Driver dispatch through the context.
- [ ] Run focused Product/API pytest, scoped Ruff, targeted compileall and repository-root `git diff --check` on the exact resulting checkout.
- [ ] Complete remaining family orchestration ownership/transport separation and qualify model-backed execution.

This increment does not claim that cancellation stops an underlying Runtime process or that real model inference is qualified. Native ComfyUI remains on its separate Product lifecycle.

## Objective

Remove family-specific assumptions from MYAGENT's common video model registration and routing path. Resolve every downloaded model into an exact readiness state and execute it only through a trusted, explicitly registered, qualified family/engine Driver. Keep Runtime provisioning and trust inside existing UMRMP authorities.

## Scope and non-goals

**In scope:** model identity/artifact resolution, capability schema, Driver registry/composition, per-family adapters, Runtime/host qualification, API/readiness, Provider registration, Chat model selection, progress/cancellation/output integration, cross-family acceptance.

**Out of scope:** arbitrary model execution without a Driver; unrestricted Python/shell/custom nodes; a parallel Runtime installer/registry/consent system; remote/cloud fallback; claiming every mode/platform/accelerator; training or fine-tuning; changes to image/audio/LLM routes except required shared-regression protection.

## Task dependency graph

`UVG-01 → UVG-02 → UVG-03 → UVG-04 → UVG-05 → UVG-06/07 → UVG-08 → UVG-09 → UVG-10 → UVG-11 → UVG-12 → UVG-13`

UVG-06 and UVG-07 may proceed as separate family Driver batches after UVG-05, but both must satisfy UVG-03/04/05. UVG-08 through UVG-10 integrate only Drivers that have passed their own gates.

## Tasks

### UVG-01 — Repository inventory and legacy-boundary reconciliation

**Implementation status:** Source reconciliation recorded in `docs/roadmap/UVG-01_SOURCE_RECONCILIATION.md`; developer-local source-contract validation accepted.

**Goal:** establish the exact current source and test map before changing behavior.

**Work:**
- Inventory all video model registration, family regexes, component discovery, API routes/schemas, runtime registries, adapters, schedulers, progress stores, output inspectors, asset managers and Flutter selection/preflight code.
- Trace Wan stable-diffusion.cpp and CogVideoX Diffusers paths end-to-end, including exact Runtime IDs/versions, host tuples, package manifests, artifact sidecars and existing failure codes.
- Confirm ComfyUI adapter scope is T2I-only or identify any later video implementation from source.
- Map current implementation to ADR-124, ADR-123, VG-02.A through VG-02.E and their validation records.
- Produce a source-to-contract gap matrix; distinguish implemented, partial, pending-validation and not-implemented.

**Deliverables:** `docs/roadmap/UVG-01_SOURCE_RECONCILIATION.md`, source/test inventory and bounded batch boundaries.

**Acceptance:**
- Every active video route and family-specific branch has a file/API/test reference.
- No implementation is inferred from catalog metadata or old conversation.
- Existing unrelated user changes are preserved.
- No source behavior is changed in this task.

### UVG-02 — Canonical model package and capability schema

**Implementation status:** v1 Backend types/parser, JSON Schema and focused regression tests committed; developer-local source-contract validation accepted.

**Goal:** define a family-neutral, typed identity and capability representation.

**Work:**
- Define immutable canonical identity: model source/repository ID, immutable revision, architecture, task, format and content fingerprint.
- Define exact artifact manifest entries with role, relative approved-root path, size, SHA-256 and required/optional status.
- Define capability descriptor for modes, input/conditioning requirements, parameter schema/bounds, dimensions, frame/FPS constraints, output formats and optional features.
- Define schema versioning, strict unknown-field policy and deterministic canonical fingerprinting.
- Define explicit unknown/unsupported states; no filename-only inference.

**Deliverables:** typed Backend models, parser/validator, protocol schema and focused unit tests.

**Acceptance:**
- Invalid, ambiguous, incomplete or mutable identities fail closed.
- Duplicate roles, path traversal, symlink escape, invalid digest/size and unsupported schema versions are rejected.
- Capability fingerprints change when any execution-relevant field changes.
- No family name is used as a substitute for capability evidence.

### UVG-03 — Family-neutral Driver contract and registry composition

**Implementation status:** Core Driver descriptor, deterministic registry and observability plus explicit Backend composition are locally validated at `a9e41e3c1f094dc77df9419ddc54a504631a59c0` (28 focused unittests, targeted Ruff, compileall and diff checks). `backend/main.py` owns one registry, exposes a trusted pre-startup registration hook and seals registration at lifespan startup. UVG-03's focused Backend source-validation gate is accepted. No production Driver is registered and no production route is migrated.

**Goal:** make the existing execution primitive the single trusted dispatch boundary.

**Work:**
- Extend `VideoGenerationDriver` declarations with an immutable, application-owned descriptor containing unique Driver ID and explicit supported architecture/task/mode/artifact roles and formats/parameter names/host targets/exact Runtime ID constraints.
- Keep `VideoGenerationExecutionRegistry` as the sole execution registry; prohibit a second provider or runtime driver registry.
- Add deterministic Driver resolution against the complete canonical request and exact Runtime ID binding; reject zero or multiple matches and allow multiple distinct Drivers to share a Runtime.
- Wire application-owned Driver registration through explicit Backend composition; never load Driver code from model packages or downloaded descriptors.
- Ensure a Driver's support check is side-effect-free and execution is one-shot with exact Driver/model/Runtime/host/artifact provenance.

**Deliverables:** revised execution contract, explicit Backend composition wiring, registry tests and ADR-144 implementation notes. Composition wiring and focused tests are source-committed and locally validated; exact evidence is recorded in `docs/history/VALIDATION_LOG.md`.

**Acceptance:**
- Unknown or duplicate Driver registration fails closed; Driver IDs are unique independently of Runtime IDs.
- A Driver cannot claim support based only on model display name or filename.
- Zero or ambiguous descriptor matches fail closed; no registration-order selection is allowed.
- Dispatch happens once; no retry, silent fallback or cross-Driver reroute.
- Runtime/model/artifact/host provenance mismatch rejects the result.

### UVG-04 — Exact artifact and model-component resolver

**Goal:** make model readiness depend on verified package completeness.

**Work:**
- Reuse the existing completed-download/package manifest and dependency-resolution authority.
- Resolve required and optional components by exact repository/revision/path/role metadata; support architecture-specific approved rules only where exact source evidence exists.
- Verify approved-root containment, regular-file status, non-symlink path, size and SHA-256 before readiness and recheck identity at dispatch.
- Represent missing VAE, text encoder, tokenizer, conditioner, decoder, motion module and other family-specific roles as typed missing dependencies, not generic unsupported model.
- Remove the Wan-specific VAE/UMT5 discovery assumption from the common registration path.

**Deliverables:** resolver, typed component-readiness result and adversarial filesystem/manifest tests.

**Acceptance:**
- Missing, duplicate, ambiguous, stale or digest-mismatched required components block readiness.
- Optional components do not block unless the selected mode requires them.
- No dependency is guessed or downloaded implicitly.
- Artifact drift between readiness and dispatch is detected.

**Implementation status (Batch C / 2026-12-11):** Source committed and focused Backend validation accepted locally at `897c0db4ab8469e2430220d6940b697f7ff6f35c` (61 focused tests, Ruff, compileall and Git integrity checks). Production integration remains open. Added `backend/agent/inference/video_model_resolution.py` with exact trusted-inventory identity binding, known-capability/mode gating, typed required/optional component readiness and manifest-driven artifact verification. Canonically resolved artifacts retain their package root; the execution registry rechecks their path, symlink/regular-file status, size and SHA-256 before Driver selection. Added adversarial resolution and dispatch-drift regressions in `backend/tests/test_video_model_resolution.py`. No production route or Driver is enabled.

### UVG-05 — Runtime, host and compute compatibility resolution

**Goal:** bind the model/Driver to an exact usable Runtime and host.

**Work:**
- Reuse existing ManagedRuntimeRegistry, signed catalog, compatibility resolver, consent, install, activation, probe and rollback flows.
- Resolve exact Runtime ID/version and exact `candidate_fingerprint` (signed package-closure fingerprint) and host target (OS, CPU architecture, ABI, backend/accelerator).
- Add Driver-specific source health/capability probes where existing probes do not cover required video features.
- Separate host capability, Runtime build capability, Driver capability and observed actual device execution.
- Define actionable blocked states for absent, inactive, incompatible, unprobed or unqualified Runtime.

**Deliverables:** compatibility resolver integration, readiness API model and tests.

**Acceptance:**
- No second installer, consent flow, trust store or Runtime registry is introduced.
- Device presence alone never qualifies CUDA/Metal/ANE or any accelerator.
- Exact target mismatch and missing probe evidence block execution.
- Existing Runtime activation/rollback behavior remains unchanged.

**Implementation status (Batch C / UVG-05):** Source committed on `main`; focused developer-local Backend validation PASS at exact source HEAD `2965b8e903ebe1063150cc4f74b31d6ae1ebb8e0` (117 focused tests, targeted Ruff, compileall and Git integrity checks). Added `backend/agent/inference/video_runtime_resolution.py` with `VideoRuntimeCompatibilityResolver`. It reuses the existing Managed Runtime registry, exact trusted installed-closure resolver, release-owned RuntimeProbeCallbacks and the sole application-owned VideoGenerationExecutionRegistry; checks exact Runtime ID/version and exact `candidate_fingerprint` (signed package-closure fingerprint), signed package/manifest identity, active closure, exact OS/CPU/backend/ABI target, package-required probe capabilities and Runtime capabilities declared by the exact registration-time descriptor in the sole application-owned `VideoGenerationExecutionRegistry`; an unregistered Driver blocks readiness. `VideoGenerationDriverDescriptor` now carries explicit `required_runtime_capabilities` and `required_compute_capabilities`. Non-CPU backends require explicit Driver compute-capability IDs and matching exact Runtime probe evidence; missing evidence blocks with `VIDEO_COMPUTE_BACKEND_UNQUALIFIED`. The readiness projection keeps actual device selection `unverified`. The existing runtime activation composition exposes this resolver using the same registry, closure resolver and probe instance. No installer, trust store, consent flow or registry was added. The current UMRMP inventory still contains no accepted video Runtime identity, so no production Runtime/Driver or accelerator is qualified. This resolver is a readiness snapshot, not an execution lease; dispatch-time revalidation remains mandatory in the family migration gate.

### UVG-06 — Wan / stable-diffusion.cpp Driver migration

**Implementation status (Batch D / UVG-06):** Source implementation committed on `main` at `b671df81326c05bd780e3245d22e4c9a3fb814b5`; exact Runtime-identity dispatch hardening and generic Provider-store cleanup committed at `9b448145d72d5425e2257632274cae95da8cf3b3`. Developer-local validation is **PENDING**; Batch D remains OPEN. Added `backend/agent/inference/wan_video_driver.py` with an application-owned `WanStableDiffusionCppVideoDriver`, exact Wan GGUF package identity, required primary/VAE/UMT5 roles, package/source revision and digest checks, model capability bounds, and a macOS arm64 CPU-only descriptor. UMT5/VAE component provenance is written only after the existing downloader reports digest verification; provenance updates are atomic and serialized. The exact dependency planner distinguishes installed source revisions and digests. The driver uses the existing stable-diffusion.cpp adapter and resource scheduler, and returns typed result provenance including the exact Runtime identity. The generic `VideoExecutionRequest` carries a typed Runtime identity rather than an executable path; immediately before dispatch the application-owned resolver rechecks the exact active signed Runtime record and resolves its entrypoint. `backend/main.py` registers this Driver in the sole execution composition; the generation API now resolves the exact package and Runtime and dispatches once through the same registry. The Provider store no longer owns a Wan regex or family-specific component discovery; the legacy Wan registration endpoint delegates model-ID validation to the Wan Driver pending UVG-09's full Provider/API/Chat generalization. The generic capabilities endpoint does not claim the CPU route is qualified. This source migration supports only the prompt-only `text_to_video` mode; image-to-video is not enabled. The current UMRMP inventory still contains no accepted video Runtime identity, so the route remains fail-closed, `actual_device_selection` remains `unverified`, and no production Driver, accelerator or real model inference is qualified.

**Goal:** migrate the existing Wan route behind the universal contract without regression.

**Work:**
- Adapt Wan's exact GGUF primary artifact plus VAE/UMT5 sidecars into canonical artifact roles.
- Move Wan model identification and family-specific constraints into the Wan Driver declaration/validator, not common Provider/core code.
- Route the current Wan Chat request through canonical resolution and one-shot execution registry.
- Preserve current profile constraints, serial scheduler, resource/thermal admission, progress semantics, cancellation/process cleanup, FFmpeg conversion, output inspection and transient asset ownership.
- Keep the currently qualified host/backend limits explicit.

**Deliverables:** Wan Driver, production composition/API migration and Wan regression suite.

**Acceptance:**
- The migrated API declares only prompt-only `text_to_video`; image-to-video remains blocked until its source-frame artifact contract and regression evidence exist.
- The existing Wan T2V route remains behaviorally compatible only after exact package/sidecar and Runtime readiness; local regression validation is still pending.
- Wrong sidecar, model revision, Runtime or host is rejected before process launch.
- Cancellation and cleanup tests pass; real Wan model-backed output acceptance remains a separate mandatory gate.

### UVG-07 — CogVideoX / Diffusers Driver production integration

**Goal:** move the current standalone CogVideoX adapter into the same production contract where its exact package/host is qualified.

**Work:**
- Audit exact pipeline/model revision, safetensors manifest, tokenizer/text encoder/VAE/scheduler dependencies and Diffusers Runtime closure.
- Declare only the currently evidenced task/mode and host target; do not infer I2V/V2V or macOS MPS support.
- Bind the adapter to the shared execution registry, resource/deadline/cancellation lifecycle and common output inspector.
- Complete request-owned transient asset creation, progress and Chat response integration.
- Preserve signed wheelhouse/UMRMP provisioning and offline inference constraints.

**Deliverables:** production CogVideoX Driver, exact package/host matrix, API/Chat integration and real-run evidence.

**Acceptance:**
- No production support is advertised before exact Runtime installation, activation, probe and model readiness.
- MP4 frame decode/visual review and provenance checks pass for the exact model/host.
- No implicit CPU/MPS/CUDA fallback or unverified accelerator claim.
- Existing CogVideoX fixture tests remain and real model acceptance is recorded separately.

### UVG-07 — CogVideoX / Diffusers Driver production integration

**Implementation status (Batch E / 2026-12-11): PARTIAL; focused source validation accepted.** Added `backend/agent/inference/cogvideox_video_driver.py` with an application-owned `CogVideoXDiffusersVideoDriver`, immutable descriptor restricted to `cogvideox_t2v` / `video_generation` / `text_to_video` / `safetensors` / `diffusers` / Linux x86_64 generic CUDA, and exact signed Runtime-identity-bound entrypoint resolution through the existing Managed Runtime registry. The existing offline `DiffusersVideoGenerationAdapter` remains the only inference implementation; its fixed `CogVideoXPipeline`, local-only Safetensors loading, output inspection and subprocess cancellation are reused. The Driver is registered in the existing application-owned `VideoGenerationExecutionComposition`; no second registry or Runtime lifecycle was introduced.

This remains a trusted Driver/descriptor source slice. The Driver additionally enforces that its sole `primary_model` artifact path ends in `.safetensors` before dispatch; this does not prove complete pipeline dependency coverage. The existing `/generate` API is still Wan-profile-specific and does not dispatch CogVideoX; request-owned asset creation, progress projection and Chat response integration are not yet wired for this Driver. The repository has not supplied accepted exact CogVideoX model revision/package-manifest evidence or an active signed Diffusers Runtime closure/probe for the declared host. Therefore the new Driver remains fail-closed unless all exact model, package, Runtime and host evidence is supplied; registration is not qualification and no production CogVideoX support is advertised. Focused Driver/composition validation passed 43 tests. The follow-up API/Chat asset-delivery compatibility slice passed 74 focused Backend tests, scoped Ruff, targeted compileall and root diff-check; it corrects MP4/AVI asset filename extensions but does not wire CogVideoX generation or create request-owned CogVideoX assets. Complete exact model package and signed Runtime qualification, CogVideoX payload/progress/Chat integration, and real inference acceptance remain pending. Evidence is recorded in `docs/history/VALIDATION_LOG.md`. Real CUDA model inference, MP4 decoded-frame review and visual/provenance acceptance remain separate mandatory gates.

**Remaining UVG-07 work:** audit and pin the exact upstream CogVideoX model revision and all pipeline dependencies; map manifest roles and mode-required components; bind generation API to exact package/Runtime resolution; connect the existing request-owned Chat video asset manager and response contract; add truthful progress/cancellation/asset ownership tests; validate signed Diffusers Runtime closure and exact CUDA probe; perform real model-backed CUDA inference and decoded-frame visual review.

### UVG-08 — ComfyUI video Driver (restricted integration)

**Historical Batch F decision (2026-12-12):** the prior UVG-08 blocked decision accurately records the pre-ADR-144 scope-reset state. It is not the forward implementation direction. The current forward scope is the universal ComfyUI image/video engine described at the top of this roadmap and in ADR-144.

**Goal:** support ComfyUI video only through a MYAGENT-controlled, security-bounded adapter.

**Work:**
- Audit exact ComfyUI server/API version, workflow schema, video nodes, model dependencies, output artifacts and local Runtime lifecycle.
- Define a MYAGENT-owned workflow template/operation allowlist; reject arbitrary custom nodes, scripts, shell commands, URLs, filesystem paths and user-supplied executable workflow logic.
- Restrict the local API origin, authentication, request size, node types, output paths, timeout and cancellation.
- Verify model/runtime/host/artifact provenance and normalize output through common inspection.
- Do not treat the existing T2I adapter as video support.

**Deliverables:** ComfyUI video Driver or a documented blocked decision with exact missing prerequisites.

**Acceptance:**
- No arbitrary workflow execution or unrestricted node/plugin loading.
- Exact video workflow and output metadata are validated.
- A malicious workflow fixture cannot escape the allowlist or approved storage boundary.
- If safe bounded support is not achievable, capability remains unavailable with a stable reason.

### UVG-09 — Dynamic Provider registration and model inventory integration

**Goal:** remove family-name gating from the user-facing model registration path.

**Work:**
- Replace common `is_supported_video_model` regex gating with Backend-authoritative model resolution and capability/readiness response.
- Provider records bind to canonical model identity, package fingerprint and selected Driver/Runtime identity where applicable.
- Separate add-to-Provider, package-complete, Driver-available, Runtime-ready and generation-verified states.
- Ensure unsupported downloaded models can be represented as blocked with an actionable explanation rather than rejected by a Wan-only message.
- Preserve atomic store writes, schema migration and compatibility with existing Provider records.

**Deliverables:** Provider store/API migration, Desktop model-inventory integration and migration tests.

**Current implementation slice (BACKEND PROVIDER PROJECTION FOCUSED VALIDATION PASS; DESKTOP / FULL ACCEPTANCE OPEN):** Provider-store schema v2 persists the application-owned `driver_id` and accepts legacy v1 records. The sole trusted execution registry projects inventory candidates through optional Driver-owned `matches_inventory_model` hooks; CogVideoX and Wan implement bounded metadata recognition, and Provider registration plus legacy listing/readiness use that projection rather than an API-side family fallback. Registration records user intent only and does not resolve package readiness or activate a Runtime. Unknown video-capable models remain persisted with `driver_id=None`; ambiguous matches fail closed. When inventory is unavailable, explicitly persisted known Driver IDs are retained; when an unknown model disappears from inventory, readiness preserves its null Driver and returns `VIDEO_MODEL_UNAVAILABLE` rather than inferring CogVideoX. Exact package and signed Runtime readiness remain separate Driver-specific gates. Developer-reported Backend validation passed **78/78** focused tests across Provider API, execution registry, CogVideoX and Wan Driver suites with scoped Ruff, compileall and root diff-check; the subsequent missing-inventory fallback regression passed **50/50** Provider API tests with Ruff, compileall and root diff-check. Source increments include Wan matcher/projection commits `abb2df9`, `2eb9408`, `bbe5894`, `aa3c980`, `5e945e7`, plus fallback correction/test commits `7a7006643f80e924a3a836a52447357d48883ace` and `f6a3174cdbfdffacc9a46727b0ecab7290b0bd66` (see Validation Log). This remains partial UVG-09: a generic Driver-owned package/Runtime readiness contract, family-neutral generation API and full Desktop integration remain open.

**Acceptance:**
- No family regex remains in the common Provider registration path.
- Existing Wan Provider records migrate deterministically.
- Unknown model families are not falsely marked supported; they receive precise blocked states.
- Registration never triggers install, activation or inference.

### UVG-10 — Unified video API, Chat selection and preflight

**Goal:** expose a single capability-driven Chat workflow for every qualified Driver.

**Work:**
- Make capabilities/readiness API return model-specific modes, parameter constraints, output formats, Runtime status and reason codes.
- Remove family-specific assumptions from common API request validation; delegate model-specific validation to the resolved Driver contract.
- Render Chat model selection and controls from Backend capability data.
- Preserve per-conversation selection and bind confirmation to exact model/revision/Driver/Runtime/artifact fingerprint.
- Keep unsupported modes disabled with precise explanations; do not show generic Wan-only errors.
- Preserve request ownership, progress polling, cancellation and Chat timeline semantics.

**Deliverables:** typed API schema, Flutter service/state/UI updates and Backend/Desktop tests.

**Current implementation slice (SOURCE COMMITTED; LOCAL VALIDATION PENDING):** Desktop Chat can select a registered CogVideoX Driver candidate without borrowing Wan component/Runtime readiness flags. Before opening the shared preflight panel, Flutter obtains the exact readiness result and its generic `driver_preflight` parameter descriptor. The panel renders the descriptor rather than branching on the family name. The confirmation carries exact model-manifest and signed Runtime-candidate fingerprints to the dedicated CogVideoX endpoint; dispatch re-resolves both and rejects drift with `VIDEO_CAPABILITY_CHANGED`, requiring a new user confirmation. NativeInferenceService reuses the existing request/conversation progress and transient asset retrieval path. The existing Wan preflight and request profile remain unchanged. This is a restricted CogVideoX Chat bridge; the generic cross-Driver capability schema, single common generation contract and full UVG-10 acceptance remain open. The Backend API regression suite covering this integration surface passed **46/46** tests with targeted Ruff, compileall and repository-root diff-check at source HEAD `371ffd38b87324485ec1cc5d3b3cdddd3b3eaabd` (see Validation Log). The Desktop service/widget tests, Flutter analyzer and formatter for the Chat bridge have not yet been validated locally.

**Acceptance:**
- Same API and Chat flow serves every qualified Driver.
- UI cannot submit a mode or parameter rejected by the selected capability descriptor.
- Capability drift between preflight and dispatch is detected and requires renewed confirmation.
- No family-specific UI branch is required to add a new Driver.

### UVG-11 — Shared output, asset lifecycle and observability integration

**Goal:** standardize result validation and diagnostics across Drivers.

**Work:**
- Route all Driver outputs through the shared format-aware inspector and managed FFmpeg conversion only when explicitly required/allowed.
- Validate container, codec, dimensions, FPS, frame count, duration, size and exact provenance.
- Register a request/conversation-owned transient asset only after successful inspection.
- Normalize progress stages while preserving only measured Driver counters as percentages.
- Emit bounded structured events for resolve, readiness, dispatch, progress, cancellation, output inspection and completion.
- Keep per-Driver diagnostics bounded and redact prompt/secrets/raw output.

**Deliverables:** common result pipeline, observability schema and asset/API regression tests.

**Acceptance:**
- Invalid, partial or mismatched output never becomes a Chat asset.
- Progress never fabricates measured percentage.
- Cancellation cleans process, temporary files and scheduler ownership before terminal response.
- Existing image/audio/LLM asset behavior is unchanged.

### UVG-12 — Cross-family contract, adversarial and real-model acceptance

**Goal:** prove both extensibility and honest support claims.

**Work:**
- Expand fixture matrix across different architectures, artifact formats, Runtime IDs, host targets and task modes.
- Add negative tests for unknown family, missing Driver, unsupported mode, missing sidecar, digest drift, host mismatch, inactive Runtime, unqualified accelerator, timeout, cancellation and invalid output.
- Add integration tests for Provider registration → readiness → Chat preflight → dispatch → progress → asset retrieval/save.
- Run real model-backed acceptance separately for each exact model revision, Driver/Runtime build and advertised host tuple.
- Record complete-clip human visual review, actual process/device evidence and resource/thermal measurements; prohibit cross-host performance ranking unless the benchmark contract permits it.

**Deliverables:** cross-family acceptance matrix, local test evidence, real model acceptance records and gap list.

**Acceptance:**
- Contract fixture suite, Backend direct/regression/API suites and Flutter focused/full suites pass locally.
- Each advertised model/mode/host has a separate real-run evidence record.
- Synthetic fixtures are never represented as real inference.
- No family or accelerator is accepted based only on metadata, compile success or CI.

### UVG-13 — Documentation, migration closure and release gate

**Goal:** synchronize architecture and close the universal video work package without overstating coverage.

**Work:**
- Update ADR-144 and ADR-124 implementation status.
- Update the universal contract, existing video runtime/Chat contract and execution contract references.
- Update Backend/Desktop architecture docs, current phase/roadmap, changelog, validation log and root project context.
- Document supported family × mode × Runtime × host matrix and explicit unsupported candidates.
- Remove obsolete Wan-only messages only after their replacements and compatibility migrations pass.
- Record exact commands, local results, base/HEAD SHA and commit SHA for each batch.

**Deliverables:** synchronized documentation, release-readiness matrix and closure record.

**Acceptance:**
- Documentation matches code and local validation evidence.
- No PASS is claimed without actual local command output.
- All blocking real-model, visual, hardware, packaging and licensing gates are either closed with evidence or explicitly remain open.
- Work package is marked complete only for the exact matrix that passed; universal extensibility does not mean universal model support.

## Batch boundaries

| Batch | Tasks | Architectural slice |
|---|---|---|
| A | UVG-01, UVG-02 | Inventory and canonical model/capability contract |
| B | UVG-03 | Driver protocol and trusted registry |
| C | UVG-04, UVG-05 | Artifact readiness and Runtime/host resolution |
| D | UVG-06 | Wan migration |
| E | UVG-07 | CogVideoX production integration |
| F | UVG-08 | Restricted ComfyUI video Driver |
| G | UVG-09, UVG-10 | Provider, API and Chat integration |
| H | UVG-11 | Shared lifecycle/output/observability |
| I | UVG-12, UVG-13 | Acceptance and documentation/release closure |

Each batch must inspect its complete dependency slice, add direct and regression tests, run local validation, update evidence and commit only after successful validation. Do not bundle unrelated changes. If a batch crosses the 10–20 related-file guideline, split it at a stable contract boundary.

## Required local validation baseline

Commands must be finalized from the actual changed files and repository test layout during UVG-01; do not assume test names or paths. At minimum:
- focused Backend unittest/pytest selection for each changed contract, resolver and Driver;
- targeted Ruff and compileall for changed Backend files;
- relevant API integration tests;
- focused Flutter tests and analyzer for Desktop changes;
- full relevant Backend/Desktop regression suites at integration gates;
- repository-root `git diff --check <BASE_SHA>..HEAD`;
- real model-backed inference and output inspection on each claimed target.

GitHub Actions is informational only; local developer-machine evidence is the acceptance authority.

## Current implementation facts at registration

- The repository already has ADR-124 and a typed model-agnostic one-shot execution primitive in `backend/agent/inference/video_generation_execution_contract.py`.
- VG-02.A defines that primitive but explicitly did not migrate the production Wan API path.
- VG-02.E fixture acceptance covers distinct Wan and CogVideoX identities; it is not real model inference.
- The Provider store now persists opaque model identities without family regexes. The legacy Wan registration endpoint delegates the current Wan model-ID check to the Wan Driver; UVG-09 still owns full family-neutral Provider/API/Chat selection.
- The documented Wan path and CogVideoX path have different host/runtime and Chat integration status.
- The documented ComfyUI adapter is T2I-only; Batch F explicitly records ComfyUI video as unavailable with `VIDEO_DRIVER_NOT_REGISTERED` until the exact UVG-08 prerequisites are met.
- Therefore this work package extends/migrates existing architecture and must not be described as a greenfield universal runtime or as already implemented.

## Overall exit criteria

UVG-01 is complete only when all UVG-01 through UVG-13 task acceptance criteria are met for the explicitly published model/Driver/Runtime/host matrix. A model without a qualified Driver remains visibly unsupported but receives a precise reason and remediation path; it must never fail with a misleading Wan-only family restriction.


## ComfyUI ecosystem workstream — ADR-146 (2026-12-12; IMPLEMENTATION IN PROGRESS)

The product requirement is a general ComfyUI integration for compatible image and video workflows, including admitted Custom Nodes. This workstream is tracked by ADR-146 and `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md`; it is not complete by UVG-08's prior blocked-decision artifact.

Implementation is split into independently reviewable gates:
1. Audit ComfyUI local API, Runtime source/build, host targets and node-extension provenance/installability.
2. Extend existing UMRMP lifecycle authorities for exact isolated node-extension packages; do not create a second Runtime/consent/installer authority.
3. Implement local-only authenticated ComfyUI process/API lifecycle and capability inventory.
4. Implement typed workflow specifications, graph validation/compiler and versioned MYAGENT-owned templates.
5. Integrate image execution and existing asset lifecycle.
6. Integrate video execution, output inspection and existing video asset/progress/cancellation lifecycle.
7. Integrate Provider/readiness/preflight/Chat selection with exact fingerprint confirmation.
8. Complete developer-local focused validation, adversarial security tests and exact model-backed image/video visual/provenance acceptance.

The existing ComfyUI T2I adapter, Wan and CogVideoX paths remain compatibility baselines until each migration gate is accepted. The integration supports every model whose exact workflow, node packages, model artifacts, Runtime and host capabilities are admitted; it does not execute arbitrary unreviewed nodes or promise every upstream model/host combination.


### ADR-146 implementation increment 1 — local API discovery (SOURCE COMMITTED; VALIDATION PENDING)

- [x] Add bounded read-only ComfyUI API client source for numeric loopback endpoints.
- [x] Restrict reads to fixed metadata routes and enforce redirect, response-size, timeout and concurrency bounds.
- [x] Parse a bounded immutable `/object_info` node inventory without treating discovery as execution authorization.
- [x] Add focused regression source for endpoint, schema, path, response and lifecycle rejection cases.
- [x] Developer-local focused ComfyUI validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 tests passed; Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. Latest increment 4 remains outside this run.
- [ ] Compose the client only with a MYAGENT-owned ComfyUI process and a separately enforced local security boundary.
- [ ] Implement the typed workflow compiler and exact admitted-node mapping.
- [ ] Implement managed extension provenance/consent/isolation and image/video workflow dispatch.
- [ ] Complete image/video API, Chat, asset, cancellation, output-inspection and model-backed acceptance.

This increment does not change the current ComfyUI capability declaration: the legacy adapter remains fixed T2I only and ComfyUI video remains unavailable.


### ADR-146 implementation increment 2 — typed workflow compiler (SOURCE COMMITTED; VALIDATION PENDING)

- [x] Preserve required/optional input socket types in ComfyUI `/object_info` discovery.
- [x] Add typed MYAGENT workflow node/spec/link records.
- [x] Require separate application-owned node admission records and exact live schema match.
- [x] Validate task declarations, required/unknown inputs, output links/socket types, cycles and output nodes.
- [x] Bound nodes, inputs, edges, literals and canonical graph size; create deterministic package-bound graph fingerprints.
- [x] Require opaque managed artifact references for admitted path-bearing inputs; reject raw paths and URL-like literals.
- [x] Add focused regression source for successful compilation and fail-closed schema/graph/path cases.
- [x] Developer-local focused ComfyUI validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 tests passed; Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. Latest increment 4 remains outside this run.
- [x] Add filesystem-backed managed artifact resolver source and typed compiler boundary; developer-local validation pending.
- [ ] Implement trusted extension admission records/catalog and connect it to the resolver without a parallel inventory/trust root.
- [ ] Implement versioned workflow template catalog and process-owned API submission/queue/progress/cancellation/output lifecycle.
- [ ] Register image/video Driver and integrate Provider/readiness/preflight/Chat.

This is compiler source only; no ComfyUI image/video execution capability is enabled.


#### Compiler scope clarification

The current compiler pins required/optional socket names, types and canonical per-socket configuration metadata, output types and output-node flag. It preserves bounded numeric min/max/step/default fields and complete ordered COMBO choices, enforces numeric bounds/step alignment and exact COMBO membership, and includes per-node admission/schema fingerprints (package identity/version, tasks, path-input declarations and socket configuration) in the canonical workflow fingerprint. ComfyUI server-side prompt validation remains a mandatory final gate; this source does not submit graphs.


### ADR-146 implementation increment 3 — managed artifact resolver (SOURCE COMMITTED; VALIDATION PENDING)

- [x] Add immutable typed managed references and trusted artifact-record projections.
- [x] Verify model files beneath a fixed allowlisted ComfyUI model category; verify input/mask/video files beneath the managed input namespace.
- [x] Verify path components with no-follow directory/file descriptors; reject symlink, traversal, special-file, missing-file, size and SHA-256 failures.
- [x] Restrict output prefixes to one safe component and require an empty request-owned output namespace.
- [x] Replace the compiler's arbitrary managed-path mapping with the typed resolver result.
- [x] Bind the exact managed-artifact fingerprint into the compiled workflow fingerprint and reject unused/missing resolved references.
- [x] Add focused resolver and compiler regression source.
- [x] Developer-local focused ComfyUI validation on parent HEAD `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 tests passed; Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. Latest increment 4 remains outside this run.
- [ ] Connect records to the canonical MYAGENT model/input asset inventory and durable request/operation ownership.
- [ ] Implement node admission, workflow catalog and app-owned ComfyUI process/API lifecycle.

This is a filesystem boundary source increment only. The resolver does not authenticate inventory provenance, create/copy artifacts, install models, start ComfyUI or enable image/video execution.


Source commits: `b1feb6462b065416fb38c2e1a138194cea786396`, `01f617e0d689697452f93fcd121b76818a063a29`.

Hard-link guard follow-up: file-backed managed artifacts require a single link (`st_nlink == 1`) before and after hashing. Source commit: `1f201cc29c118b91109a3578c733839e8c9c3215`; local validation pending.


### ADR-146 implementation increment 4 — full bounded input-socket schema pinning (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Preserve canonical required/optional input schema JSON, including socket type, ordered COMBO choices and bounded configuration metadata.
- [x] Reject malformed/non-finite metadata, invalid numeric min/max/step, misaligned numeric defaults and invalid COMBO defaults.
- [x] Require exact schema JSON agreement between read-only discovery and the application-owned node admission record.
- [x] Enforce admitted numeric bounds/step and exact COMBO membership during workflow compilation.
- [x] Support managed STRING/COMBO path sockets; COMBO model filenames must exactly match the admitted option set.
- [x] Bind per-node schema fingerprints into the canonical workflow fingerprint.
- [x] Add API/compiler regressions for metadata parsing, malformed definitions, range/step checks, COMBO membership and schema drift.
- [ ] Run developer-local focused ComfyUI unittests, Ruff, compileall and root diff-check on the new HEAD.
- [ ] Connect admission records to the reviewed immutable extension/package catalog and exact Runtime build.
- [ ] Implement workflow catalog and MYAGENT-owned process/API submission, progress, cancellation and output lifecycle.

No image/video execution capability is enabled by this increment. The T2I adapter, Wan and CogVideoX routes remain unchanged; ComfyUI video remains unavailable.


### ADR-146 implementation increment 5 — node admission and workflow template catalog foundations (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Add immutable package declarations binding source repository/revision, license/provenance, exact file inventory, dependency fingerprints, declared capabilities and reviewed node schemas.
- [x] Keep review/revocation policy identity separate from immutable installed package identity.
- [x] Reject prestartup scripts and capabilities outside the initial bounded policy for approved records.
- [x] Resolve only exact template-required package sets and exact installed package/dependency fingerprints; compare selected classes against live socket schemas.
- [x] Add an application-owned versioned workflow-template catalog with exact parameter binding and deterministic template fingerprints.
- [x] Compose node-admission and workflow-template catalogs; bind the combined catalog revision and template fingerprint into canonical compiled workflow fingerprints.
- [ ] Run developer-local focused ComfyUI tests (expected 68), Ruff, compileall and root diff-check on the new HEAD.
- [ ] Populate no production records until exact source/license/file/dependency review and the verified installed-package inventory exist.
- [ ] Implement the verified package inventory, isolated installation/activation and process-level sandbox through existing UMRMP authorities.

This increment adds catalog domain foundations only. Synthetic tests do not represent admitted upstream packages or usable templates. No Custom Node execution, ComfyUI image/video Driver registration or production video capability is enabled.


### ADR-146 implementation increment 6 — verified installed node-package inventory (FOCUSED LOCAL VALIDATION PASS; latest source 8bef20abf794d4792c0aaf8f422ae968c73d3f1f)

- [x] Add a filesystem-backed verifier for exact reviewed node-package file inventories beneath one configured MYAGENT-owned package-store root, with an aggregate 8 GiB dependency-closure byte ceiling.
- [x] Resolve and verify the complete dependency closure against immutable approved catalog records and exact dependency fingerprints.
- [x] Open package directories/files descriptor-relatively with no-follow semantics; reject symlinks, non-regular files, hard links, missing/extra files, size/digest drift and concurrent replacement.
- [x] Return measured `ComfyUIInstalledNodePackageIdentity` values for the existing node-admission catalog resolver; no caller-supplied arbitrary package paths are accepted.
- [x] Add 12 focused regressions for exact/nested inventory, tampering, extra/missing files, symlinks, hard links, dependency closure, blocked review status and feeding measured identities into catalog admission.
- [x] Developer-reported macOS focused ComfyUI discovery suite: **80/80 tests passed**.
- [x] Scoped Ruff: **All checks passed!**; targeted compileall and repository-root diff-check completed without diagnostics.
- Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`. The command transcript did not echo local `git rev-parse HEAD`; GitHub `main` at documentation time was `0a862006f0a68f03d477e037b3251d91cd9cfbc2`.
- [ ] Integrate package acquisition, explicit consent, isolated install/activation and process-level sandbox only through existing UMRMP lifecycle authorities.
- [ ] Keep production package/template records empty until immutable upstream source/license/dependency review and exact installation evidence exist.

This increment measures installed package contents only. It does not install, import, execute or sandbox Custom Nodes, establish a trust/consent authority, attest the running ComfyUI process, or register an image/video Driver. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.


### ADR-146 implementation increment 7 — UMRP and host-isolation integration audit (AUDIT COMPLETE; EXECUTION BLOCKED)

- [x] Audit the existing Runtime candidate-bound consent, durable install-operation manager, Runtime Manifest v2 installer, Runtime Registry and activation/rollback ownership.
- [x] Confirm that the installed-node-package verifier is measurement-only and that the Runtime Manifest v2 installer is not a generic arbitrary Python package installer.
- [x] Confirm that the existing Runtime Extension Host sandbox applies to signed WebAssembly modules, not Python Custom Nodes.
- [x] Audit current upstream ComfyUI loopback defaults, origin middleware, offline flag, Custom Node whitelist and prestartup-script execution.
- [x] Audit macOS App Sandbox child-process inheritance and record the unresolved Darwin hard per-process memory-isolation gate (ADR-104).
- [ ] Define and review one UMRP-owned candidate/consent/operation bridge for the exact ComfyUI Runtime plus node dependency closure, without conflating node-package identity with Runtime Registry identity.
- [ ] Establish a dedicated macOS helper/XPC execution boundary with authenticated IPC, minimal file/network entitlements, enforceable resource limits, process-tree cleanup and adversarial acceptance before any Python Custom Node can execute.
- [ ] Only after the above gates, implement package acquisition, isolated publication/rollback and exact activation binding through the approved lifecycle authorities.

**Decision:** no Custom Node installation, import, execution, process launch, ComfyUI Driver registration or video capability is enabled by this audit. A loopback URL, Origin check, `--offline`, Custom Node whitelist, Python subprocess or Wasmtime sandbox is not sufficient evidence of the required Python execution boundary. Detailed findings and upstream references are in `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.1. ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.


### ADR-146 implementation increment 8 — exact UMRP Runtime/node-set identity binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Add a pure-domain binding from one trust-verified, version-pinned ComfyUI Runtime candidate to an exact reviewed node-package dependency closure and measured installed identities.
- [x] Bind Runtime ID/version/target/candidate fingerprint/Manifest sequence+digest separately from node catalog revision and sorted node package IDs/versions/fingerprints.
- [x] Require an application-composed expected Runtime ID; reject incomplete Runtime review/probe evidence, unapproved or missing node packages, dependency cycles/drift, and extra/mismatched measured identities.
- [x] Add 11 focused tests covering exact recursive closure, Runtime identity, approval state, dependency drift/cycles, measured inventory drift, duplicate roots and fingerprint changes.
- [x] Developer-local ComfyUI focused tests, Ruff, compileall and root diff-check (92 tests passed; Ruff clean; compileall and diff-check clean on `e561e6ead7c8399bfa78b86da35a98c293edc857`).
- [ ] Integrate this binding with the existing server-owned one-time UMRP review/consent session and durable operation manager; no parallel consent or Runtime Registry.
- [ ] Define and accept the dedicated macOS helper/XPC isolation boundary before acquisition, install, process launch or Custom Node import/execution.

**Boundary:** this is a deterministic identity primitive only. It does not create consent, HTTP APIs, package acquisition/installation/publication, activation, process isolation or execution. No Custom Node execution or Driver registration is enabled; `VIDEO_DRIVER_NOT_REGISTERED` remains.


### ADR-146 implementation increment 9 — pre-install exact node-package plan binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Add an immutable `ComfyUINodePackageSetPlan` derived only from the application-owned approved node-admission catalog.
- [x] Resolve and fingerprint the complete recursive dependency closure, including catalog identity/revision, canonical root package IDs and exact package IDs/versions/fingerprints.
- [x] Reject missing/unapproved dependencies, dependency cycles, version/fingerprint drift, duplicate roots and closure overflow.
- [x] Add `ComfyUIRuntimeNodeSetPlanBinding` to bind the pre-install package plan to the exact signed Runtime candidate identity, target, Manifest sequence/digest and candidate fingerprint.
- [x] Add a post-install exact-inventory check that compares verifier-measured package identities against the reviewed pre-install plan.
- [x] Reuse the recursive package-set plan in `resolve_for_template()` so compiler admission also requires the complete transitive dependency closure.
- [x] Add 10 focused regression tests for recursive closure, approval/missing/cycle/drift cases, plan revision binding, measured inventory equality and Runtime-to-plan binding.
- [ ] Developer-local ComfyUI focused tests, Ruff, compileall and root diff-check.
- [ ] Connect this pre-install plan to the existing server-owned one-time UMRP review/decision and durable operation manager; no parallel consent or Runtime Registry.
- [ ] Define the package acquisition, immutable publication, rollback/removal and crash-recovery owner before implementing package installation.
- [ ] Define and accept the dedicated macOS helper/XPC isolation boundary before process launch or Custom Node import/execution.

**Boundary:** the plan is review identity only. It does not acquire or install package bytes, create/persist consent, start an operation, publish package roots, activate a Runtime or execute Custom Nodes. The prior measured binding remains the post-install inventory check. `VIDEO_DRIVER_NOT_REGISTERED` remains.

### ADR-144 implementation increment — universal ComfyUI video Driver bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Add one ComfyUI video Driver adapter for the existing `VideoGenerationExecutionRegistry`.
- [x] Allow family-neutral architecture, artifact-format, workflow-mode, artifact-role and scalar-parameter matching without a compiled model-family allowlist.
- [x] Keep task and exact native host target constrained by the registered Driver descriptor.
- [x] Route execution through the existing process-readiness callback and trusted managed-artifact inventory callback.
- [x] Delegate model-family compatibility to the exact versioned ComfyUI workflow catalog via `execute_compatible()`.
- [x] Preserve package-closure verification, live node-schema discovery, managed artifact hashing, typed workflow compilation, bounded execution and common video-output inspection.
- [x] Bind one inspected output to the existing single-payload VideoExecutionResult provenance contract.
- [ ] Register the Driver in the production app composition root after the ComfyUI Host can report a usable execution capability.
- [ ] Populate reviewed model-family templates and node-package closures; no family is enabled by its name alone.
- [ ] Run developer-local focused ComfyUI/video tests, Ruff, compileall and repository-root diff-check.
- [ ] Qualify actual model-backed output for each admitted template/model revision.

**Boundary:** this increment implements the reusable Driver bridge only. The current native XPC service remains fail-closed, production template/package catalogs are not populated by this increment, and no model-backed generation or universal compatibility claim is made.


### ADR-144 implementation increment — production Driver composition seam (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Add an app-owned `ComfyUIVideoDriverComposition` that binds the universal Driver to the exact `ComfyUIProcessSupervisor` and workflow execution service.
- [x] Require the workflow execution HTTP client to use the same supervisor's ownership predicate; require read-only discovery and execution clients to share one loopback endpoint.
- [x] Bind every launch specification to the request's exact Runtime version and signed candidate fingerprint; reject execution-mode drift.
- [x] Verify the post-launch attestation endpoint against the configured workflow clients and stop an unexpected process before returning failure.
- [x] Add a `main.py` release-composition hook that requires the exact release-owned node-admission catalog and explicit Host execution-mode capability before registering the Driver in the sole registry.
- [x] Close the configured supervisor during Backend shutdown.
- [ ] Run developer-local focused ComfyUI Driver/composition/supervisor tests, Ruff, compileall and repository-root diff-check.
- [ ] Implement and qualify a native ComfyUI Host process lifecycle; the current XPC service remains fail-closed.
- [ ] Populate reviewed production model-family templates and exact node-package closures; keep unsupported combinations blocked.
- [ ] Integrate the ComfyUI Provider/readiness/preflight/Chat path and accept representative model-backed image/video outputs.

**Boundary:** this is a Backend composition increment only. It does not create a native process host, register the Driver in the default app composition, populate production catalogs, execute Custom Nodes or qualify model-backed generation.


## 2026-12-14 — Batch G Desktop ComfyUI Product integration alignment

ADR-147's user-owned native workflow path is the normative ComfyUI integration path for all compatible image/video model families. The legacy UVG-01 text describing mandatory app-owned templates, model manifests and package admission applies only to the separate MYAGENT-managed installation/Driver path; it must not be used to gate user-owned native ComfyUI workflow execution. The Desktop increment now imports API-format prompt graphs and dispatches them through the catalog-neutral Product API. See ADR-144 amendment and the pending validation entry.

## 2026-12-15 — Batch G native ComfyUI Backend disconnect regression validated

The loopback TCP/Uvicorn client-disconnect regression is now developer-locally validated: 28 focused native Product API tests and 251 wildcard ComfyUI tests passed, with targeted Ruff, compileall, formatter check and repository diff-check clean. The test verifies cancellation propagation to a fake execution client and terminal Backend progress state; it does not demonstrate real ComfyUI process/inference cancellation or model-family qualification. User-owned native ComfyUI remains catalog-neutral and separate from the optional managed Driver path. See the ADR-144 Product protocol and Validation Log.


## 2026-12-15 — Batch G Desktop inline video fallback regression added

Added a Conversation Timeline regression for native video-controller setup failure after staging. The intended contract preserves explicit Save / Open while presenting the inline-preview-unavailable state and cleaning temporary files. Test commit: `526f0e2f7194b2e82f56d565848c1592545c7045`. Developer-local Flutter validation remains pending. This is a Desktop lifecycle/fallback test, not model-family qualification or proof of host codec playback.


### 2026-12-15 — Inline video fallback test harness correction

A first local test attempt exposed a Timeline `pumpAndSettle` timeout and callback-parameter analyzer infos. The regression harness was corrected in commit `ba50b4f5959b5129d89c3b9035e4a78381b0ed4c`; retest remains pending. This is Desktop test-harness maintenance, not model-family qualification.

## 2026-12-15 — Batch G native ComfyUI Product API validation update

The focused native ComfyUI Product API suite now has developer-local validation evidence: **33/33 tests passed**, targeted Ruff passed, compileall completed without diagnostics, two files were already formatted, and repository `git diff --check` completed without diagnostics. One non-failing AnyIO pytest-plugin deprecation warning was emitted. See `docs/history/VALIDATION_LOG.md` and `docs/backend/BACKEND_TESTING.md`.

This closes only the focused Backend Product API validation item for this increment. It does not qualify model-backed output for any model family, prove real ComfyUI process/inference cancellation, or establish universal compatibility. Keep representative model-backed family qualification open; do not conflate the user-owned native workflow path with the optional managed Driver path.


 
## 2026-12-15 — Batch G Trusted Local process-binding recovery and detach accepted

The Native Product Backend binding-liveness, stale reattachment and user-owned detach lifecycle is developer-locally validated: focused Product API tests **33/33** passed; Ruff, compileall, two-file format check (**2 already formatted**) and repository diff-check passed. Desktop stale-binding state, renewed Trusted Local acknowledgement and detach UI are validated by **37/37** focused service/screen tests, clean targeted analysis, four-file formatter stability (**0 changed**) and repository diff-check. The initial Desktop screen-test failure and corrected rerun remain in Validation Log.

This accepts the local Product lifecycle contract only. Detach releases MYAGENT's client/binding and leaves the user-owned ComfyUI process running; it does not interrupt inference. Live model-backed inference and universal model-family qualification remain open.

 
## 2026-12-15 — Batch G Desktop Product lifecycle validation reconciliation

The previously pending native ComfyUI phase-visibility increment is validated: Backend focused Product API tests **33/33** passed and Desktop focused service/screen tests **40/40** passed; targeted Ruff/Flutter analysis and the recorded format/diff checks passed. The inline Conversation Timeline playback-control and initialization-error fallback increments are also validated by the recorded **35/35** and **36/36** focused widget runs respectively. Trusted Local stale-binding recovery and detach are validated by Backend **33/33** and Desktop **37/37** focused tests.

The direct video-asset disposal regression is already present: explicit Export triggers the video GET, and screen disposal closes the shared client while that GET is pending. It is included in the later 37/37 Desktop service/screen validation; the earlier “video route coverage” follow-up note is superseded.

These results accept the covered local API/service/widget contracts only. They do not establish native codec playback on a real host, live ComfyUI model inference, actual interruption of an external ComfyUI process, or universal model-family compatibility. Preserve those runtime qualification gates as open.


## 2026-12-15 — UVG-09 persisted Driver readiness fallback validated

The structured blocked-readiness correction for an unregistered persisted Driver is developer-locally validated: **80/80** focused Backend tests passed across Provider API, execution registry, CogVideoX and Wan Driver suites; targeted Ruff passed; compileall and repository-root diff-check completed without diagnostics. Validated source HEAD: `f062e3c6f3957f67423f82ce241ee9e107da422d`. See `docs/history/VALIDATION_LOG.md`.

This closes only the tested response-compatibility regression. The generic Driver-owned readiness hook and integration into the common Provider readiness path remain open UVG-09 work; UVG-10 unified API/Chat integration and real model/runtime qualification also remain open. No universal compatibility claim is made.

## 2026-12-15 — UVG-09 generic readiness dependency invariants validated

The generic registry readiness contract now rejects contradictory package/runtime/ready states. Developer-local validation passed **86/86** focused Backend tests across Provider API, execution registry, CogVideoX and Wan Driver suites; targeted Ruff passed; compileall and repository-root diff-check completed without diagnostics. Validated source HEAD: `bbb5eb7a9f70976f1f4dc70023e845004378847b`. See `docs/history/VALIDATION_LOG.md`.

This is a contract-hardening increment, not completion of UVG-09. Production Wan/CogVideoX readiness still resides in API family branches, and UVG-10 unified generation API/Chat dispatch remains open. No universal model compatibility or real inference claim is made.

## 2026-12-15 — UVG-10 Chat Provider Driver admission guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat no longer treats a null or unrecognized persisted `driver_id` as the legacy Wan Driver. A small policy gate admits only the currently wired Chat execution IDs (Wan, CogVideoX and the separately composed Managed ComfyUI Driver); null/blank IDs return `VIDEO_DRIVER_UNAVAILABLE`, and unknown persisted IDs return `VIDEO_DRIVER_NOT_REGISTERED` before preflight or generation dispatch. The policy has focused unit tests. Source commits: `ea265ce902eb74ffad5ce0fa0556905130c032d6`, `efb3186fe485ab3210d54a3d1434bc6088d12a1e`, `24ca68302da621dd684ce44725805da70249591d`, `9e84d6c77f5a4ffa9792474fd348758d94ba0bbb`. Desktop local test/analyzer validation is pending. This is a fail-closed Chat admission correction, not the family-neutral generation API or full UVG-10 completion.

## 2026-12-16 — Batch G Driver-owned Product model resolution validation PASS

- [x] Add an optional async model-resolution hook to the registered managed Product Driver contract for Wan and CogVideoX.
- [x] Delegate Product model resolution through the exact registered Driver in `VideoGenerationExecutionRegistry`, passing an immutable inventory-model mapping.
- [x] Validate the returned resolution against the registered Driver descriptor, `video_generation` task, architecture, artifact format and required artifact roles; reject wrong-family resolution.
- [x] Remove direct Wan/CogVideoX model-resolver calls from the Product API generation path; consume the registry result and fail closed for non-ready resolutions.
- [x] Developer-reported local validation at source HEAD `af52ec26c7cb09f645fc5e6c4a87b56c859cb149`: **127/127** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics.
- [ ] Move remaining Runtime qualification and Product lifecycle orchestration into bounded Driver-owned contracts without changing progress, cancellation, transcoding or transient-asset semantics.
- [ ] Qualify representative real model-backed outputs and exact Runtime/model/accelerator revisions before making any compatibility claims.

Implementation commit: `9ea10cbe0bc9551e6e091a534b2a187a1dcf3707`; test-fixture correction: `b380387153a07b6a00abc3e2f39dcc74f934afc9`. Detailed evidence is recorded in `docs/history/VALIDATION_LOG.md`.

**Boundary:** this accepts the registry model-resolution contract and current Wan/CogVideoX test integrations only. It does not establish real inference qualification, universal model-family compatibility, production Runtime qualification or actual inference cancellation. Batch G remains open.

## 2026-12-16 — Product Runtime resolution validation PASS

- [x] Add Driver-owned Product Runtime-resolution hooks for Wan and CogVideoX.
- [x] Delegate Runtime resolution through the exact registered Driver in `VideoGenerationExecutionRegistry`; validate the incoming model resolution against the Driver descriptor and validate returned Driver identity, host target and Runtime result invariants.
- [x] Remove direct Runtime compatibility-resolver access from the Product API Wan/CogVideoX generation paths.
- [x] Developer-reported local validation at source HEAD `f896da42e8f5402beb711d677f729c16c5e4df2c`: **129/129** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics.

**Boundary:** this validates the registry Runtime-resolution contract and current Wan/CogVideoX test integrations only. Real model-backed output qualification, production Runtime/model/accelerator revisions, universal compatibility, and remaining Product lifecycle orchestration are still open. See `docs/history/VALIDATION_LOG.md` and ADR-144.


## 2026-12-16 — Registry-owned Product generation lifecycle validation PASS

- [x] Add a registry-owned lifecycle entry point that sequences exact-Driver request construction, registered execution and Driver-owned Product finalization, returning a validated request/execution/Product result bundle.
- [x] Migrate managed Wan and CogVideoX API paths to the common lifecycle entry point.
- [x] Developer-reported local validation at source HEAD `53791a3ec44bf969c019b057ccfe66d5df91d516`: **129/129** focused Backend tests passed; scoped Ruff, targeted compileall and repository-root `git diff --check` passed.
- [ ] Continue moving remaining Product orchestration responsibilities into explicit Driver/registry contracts without changing progress, disconnect/cancellation, output-transcoding or transient-asset semantics.
- [ ] Qualify representative real model-backed outputs and exact Runtime/model/accelerator revisions before making compatibility claims.

**Boundary:** API preflight identity resolution, progress/disconnect monitoring, Wan transcoding and transient-asset registration remain API responsibilities. Native ComfyUI remains separate. This validation does not establish real inference, production Runtime qualification, universal compatibility or actual underlying inference cancellation. Batch G remains open. Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Product request-task lifecycle service validation PASS

- [x] Add an application-owned Product request-task lifecycle service and compose it in Backend application startup.
- [x] Route managed Wan/CogVideoX request tasks and Wan transcoding through shared disconnect polling and cancellation/reaping; preserve the existing HTTP 499 cancellation response.
- [x] Add focused asynchronous regression coverage for completed tasks, client disconnect, caller cancellation and invalid polling intervals.
- [x] Developer-reported local validation: **102 passed, 1 non-failing AnyIO deprecation warning, 34 subtests passed**; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. Exact command and source checkpoint: `docs/history/VALIDATION_LOG.md`.
- [ ] Remove the remaining API callback inversion and complete application-level ownership of managed Product orchestration while preserving preflight, progress, cancellation, Wan transcoding and transient-asset semantics.
- [ ] Qualify representative real model-backed outputs and exact Runtime/model/accelerator revisions before making compatibility claims.

**Boundary:** The service cancels/reaps MYAGENT's awaited Driver/client coroutine; it does not prove that a remote Runtime or external inference process stopped. Native ComfyUI retains its separate lifecycle and user-owned process boundary. Batch G remains open.


### 2026-12-16 — Product-service dispatch increment

Managed Wan and CogVideoX generation tasks now enter the registry-owned Product execution contract through `VideoGenerationProductService.execute_generation`; dedicated API handlers no longer call `execute_product_generation` directly. Focused developer-local validation passed at source HEAD `b6080f83a5679de3f82f259dceb5a75ea5147b1e`: 104 tests, 34 subtests, Ruff, compileall and repository-root diff check. One non-failing AnyIO deprecation warning was emitted.

This is a bounded integration increment, not UVG/Batch G completion. The generic `POST /generate/driver` composition callback inversion remains unresolved. Native ComfyUI remains separate, and no real model-backed inference or universal compatibility claim is made.


### 2026-12-16 — Generic Product dispatch service increment

- [x] Add `VideoGenerationProductService.execute_registered_product` as the application-service entry point for generic registered Product adapter dispatch.
- [x] Route generic `POST /generate/driver` through the service and add delegation/invalid-binding regression tests.
- [x] Developer-reported local validation at source HEAD `26ed0eaabdcf2cf0be9a32bc252345fed8e1fe03`: **106 passed, 1 non-failing AnyIO deprecation warning, 34 subtests passed**; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. Exact command: `docs/history/VALIDATION_LOG.md`.
- [ ] Remove legacy callback inversion from `main.py` / `VideoGenerationExecutionComposition` and complete application-level ownership of Product orchestration without changing preflight, progress, cancellation, transcoding or transient-asset semantics.
- [ ] Qualify representative real model-backed outputs and exact Runtime/model/accelerator revisions before making compatibility claims.

**Boundary:** This increment centralizes the generic dispatch call only; it does not yet remove composition callbacks or establish complete Product orchestration ownership. Native ComfyUI remains separate. Batch G remains open.

## 2026-12-16 — Batch G Product-service registration validation checkpoint

The managed generic CogVideoX Product regression now uses the application-owned `VideoGenerationProductService.register_product_orchestrator` boundary, consistent with the shared Wan test fixture. Focused developer-local validation at source HEAD `ff1d7174944efecafe41209c073384b894175c41` passed: **106 tests**, **34 subtests**, one non-failing AnyIO deprecation warning; Ruff, targeted compileall and repository-root diff-check passed.

**Roadmap status:** This is a focused integration checkpoint only. Batch G remains open because generic callback inversion / full application-level Product orchestration ownership migration is not complete. It does not qualify real model-backed inference, production Runtime/model/accelerator combinations, external inference cancellation, or universal compatibility.


## 2026-12-16 — Product executor registration ownership increment

- [x] Move managed Wan/CogVideoX Product executor registration to application-scoped `VideoGenerationProductService` and the shared registry.
- [x] Validate exact registered-Driver payload-builder identity and seal Product registration before serving requests.
- [x] Add regression coverage for post-startup registration rejection.
- [ ] Developer-local pytest, Ruff, targeted compileall and repository-root `git diff --check`.
- [ ] Relocate API-level Wan/CogVideoX orchestration functions into the application Product integration boundary while preserving preflight, progress, cancellation, Wan transcoding and transient asset semantics.
- [ ] Qualify real model-backed outputs and exact Runtime/model/accelerator revisions before compatibility claims.

This increment changes Product executor registration ownership only; it does not complete orchestration relocation. Native ComfyUI remains separate. Batch G remains PARTIAL.


## 2026-12-16 — Batch G Driver-owned Product executor binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- [x] Replace `main.py` free-standing Wan/CogVideoX orchestration callback registration with bound `execute_product` methods on the exact registered Driver instances.
- [x] Require Product payload builder and async executor to be methods of the same registered Driver instance.
- [x] Add regressions for foreign-instance executor rejection, unbound payload builder rejection and startup registration sealing.
- [ ] Run developer-local pytest, Ruff, targeted compileall and repository-root `git diff --check`.
- [ ] Remove remaining FastAPI `Request` / `HTTPException` dependency from family Product orchestration by introducing an explicit transport-neutral Product context/result boundary.
- [ ] Qualify representative real model-backed outputs and exact Runtime/model/accelerator revisions before compatibility claims.

The current change removes free-standing callback inversion from trusted composition. The family lifecycle body still delegates to the existing orchestration module, whose transport coupling is intentionally retained until a separately validated HTTP adapter boundary is introduced. Native ComfyUI remains independent. Batch G remains PARTIAL.


## 2026-12-16 — Batch G Product dependency binding guard (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Require Wan and CogVideoX `execute_product` entrypoints to receive a typed Product request context with explicit application-composed dependencies.
- [x] Remove implicit module-global dependency fallback from both registered Driver entrypoints.
- [x] Add fail-closed regression coverage for missing/untyped composition capabilities in both Driver suites.
- [ ] Run developer-local focused pytest, Ruff, targeted compileall and repository-root `git diff --check`.
- [ ] Continue moving preflight/progress/cancellation/transcoding/transient-asset ownership into explicit Product/Driver contracts without changing existing behavior.

**Boundary:** this prevents Product execution from silently bypassing application composition. It does not complete Batch G, qualify model-backed inference, or establish universal model-family compatibility.

## 2026-12-16 — Batch G Product parameter boundary correction

- [x] Separate Driver-owned public Product payload parameter names from low-level execution descriptor parameter names.
- [x] Preserve Wan profile/output-format fields through Product request normalization and payload construction.
- [x] Keep CogVideoX cross-field frame-sequence validation in Product orchestration so typed API errors remain stable.
- [x] Update manually composed Wan/CogVideoX API test registries to register the exact bound Product executor through VideoGenerationProductService.
- [ ] Rerun the focused developer-local Product/API/Driver pytest suite, Ruff, targeted compileall and repository-root git diff --check after pulling the corrective commits.

**Validation note:** The supplied run at b71bf8bc1675f438e3bd0d46eab73fed85bd1cfa had 84 passed, 9 failed and 34 subtests passed. The failures exposed the Product/execution parameter-name mismatch and missing Product executor registration in manually composed CogVideoX test registries. Corrections are committed; no post-fix PASS is claimed. Batch G remains PARTIAL.


## 2026-12-16 — Batch G Product parameter-boundary correction validation

- [x] Separate Driver-owned public Product parameter names from low-level execution descriptor parameter names.
- [x] Preserve Wan profile/output-format fields through Product request normalization and payload construction.
- [x] Keep CogVideoX frame-sequence validation at the Product/API boundary, before Provider lookup, preserving its typed 422 response.
- [x] Include the registered Driver identity in the managed Product generation response contract.
- [x] Validate the focused Product-service/API/execution-contract/Wan/CogVideoX regression slice locally: **127 passed, 34 subtests passed**; scoped Ruff, targeted compileall and repository-root `git diff --check` passed at `e6372833076da3bac39b2f88d07a48a48bce3017`.
- [ ] Qualify representative real model-backed outputs and exact Runtime/model/accelerator revisions before compatibility claims.
- [ ] Complete remaining Batch G integration and lifecycle acceptance.

**Validation boundary:** the focused local pass does not prove live model inference, production Runtime qualification, external inference-process termination or universal model-family compatibility. Batch G remains PARTIAL.


## 2026-12-16 — Developer-local verification follow-up (pytest PASS; Ruff fix pending rerun)

Developer-reported validation at exact HEAD `f285e94106945fcababbd03a55e8864508e8e119`: focused pytest **128 passed, 34 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. Ruff found one `I001` import-order issue in `video_generation_product_orchestration.py`. That import-only correction was committed as `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`. Ruff has not yet been rerun at the corrected HEAD, so lint acceptance remains PENDING. This does not change the scoped pytest result and does not complete Batch G.


## 2026-12-16 — Batch G Product dependency bundle validation (LOCAL VALIDATION PENDING)

Managed Product request construction now requires the explicitly composed VideoGenerationProductDependencies capability. The API context factory requires the bundle, and its constructor rejects any non-callable storage/store/inventory/assets/Product-service/await/cancel adapter with a stable video_product_dependencies_invalid error. Focused regression tests cover all seven adapter slots plus missing/untyped context dependencies. This is a fail-fast composition contract improvement only; it does not change Wan/CogVideoX inference lifecycle, Native ComfyUI, or prove model/runtime qualification. Local validation is pending; Batch G remains PARTIAL.


## 2026-12-16 — Batch G Product dependency bundle validation checkpoint

- [x] Require the Product request context to receive the application-composed dependency bundle.
- [x] Reject non-callable storage/store/inventory/assets/Product-service/await/cancel adapters at bundle construction.
- [x] Developer-reported focused Product/API/Wan/CogVideoX pytest: **95 passed, 43 subtests passed**; scoped Ruff: **All checks passed!**; targeted compileall completed without diagnostics.
- [ ] Record and verify the exact local checkout SHA and run repository-root `git diff --check` (not present in the supplied validation output).
- [ ] Qualify representative real model-backed outputs and exact Runtime/model/accelerator revisions.
- [ ] Complete external inference-process cancellation and universal model-family compatibility acceptance.

**Validation boundary:** local evidence accepts the named regression and static-check slice only. The local checkout SHA was not supplied; do not attribute the result to an unverified SHA. Batch G / ADR-144 remains PARTIAL.


## 2026-12-16 — Batch G Managed ComfyUI Product lifecycle service integration (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- [x] Replace Managed ComfyUI route-local progress cleanup/eviction with `VideoGenerationProductService.reserve_progress_record`.
- [x] Preserve transport mapping for duplicate Request ID (409) and active-capacity exhaustion (429); only terminal records are eligible for pruning/eviction.
- [x] Route Managed ComfyUI execution-task waiting through `VideoGenerationProductService.await_request_task`; preserve disconnect HTTP 499 behavior.
- [x] Add API regressions for duplicate active record preservation and no eviction when 64 active records occupy capacity.
- [x] Developer-local focused pytest, scoped Ruff, targeted compileall and repository-root `git diff --check` passed at `7a522cc1a9c62ba315c72db50db9c979d563425e` (93 passed, 51 subtests; one non-failing AnyIO deprecation warning).
- [ ] Continue moving output provenance/finalization and transient asset publication into explicit Product/Driver-owned contracts after this increment is locally validated.
- [ ] Qualify actual external inference-process cancellation, production Runtime/model/accelerator combinations and universal family compatibility.

**Boundary:** Applies only to the catalogued Managed ComfyUI Driver endpoint. Native ComfyUI remains a separate user-owned workflow path. The shared service cancels/reaps MYAGENT's awaited Driver/client coroutine; it does not prove remote Runtime or external process termination. Commit: `d3c017a907c4cba0f24d3cc17f1f72cd75b5c93c`. Batch G remains PARTIAL pending local validation and remaining lifecycle ownership/qualification.


## 2026-12-16 — Batch G Managed ComfyUI lifecycle local validation

- [x] Developer-local focused pytest at `7a522cc1a9c62ba315c72db50db9c979d563425e`: **93 passed, 51 subtests passed** (one non-failing AnyIO deprecation warning).
- [x] Scoped Ruff: **All checks passed!**
- [x] Targeted compileall and repository-root `git diff --check`: no diagnostics.
- [x] Move Managed ComfyUI output provenance/finalization into the registered Driver-owned Product projection (source committed; local validation pending).
- [ ] Move transient Chat asset publication/lifecycle into an explicit Product-owned contract.
- [ ] Qualify external inference-process cancellation, real model-backed outputs and production Runtime/model/accelerator combinations.
- [ ] Complete Desktop Chat acceptance and universal family compatibility qualification.

**Validation boundary:** the local pass validates the Managed ComfyUI Product lifecycle service integration and its focused regression slice only. Batch G / ADR-144 remains PARTIAL.


## 2026-12-16 — Batch G Managed ComfyUI Driver-owned output finalization (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The catalogued Managed ComfyUI video Driver now implements the shared synchronous `finalize_product_result` contract. The exact registered Driver owns output provenance revalidation and the bounded Product projection (media type, dimensions, frame count, integer frame rate, duration, model/Runtime fingerprints, mode, parameters and workflow/catalog provenance). `VideoGenerationExecutionRegistry.finalize_product_result` rechecks the registration-time descriptor/runtime binding, request/result Runtime-model-host-artifact provenance and Driver ID before invoking that finalizer, then validates the returned Product result against the execution bytes and media metadata.

The Managed ComfyUI API no longer duplicates those provenance/output checks or constructs the generation profile. It consumes the finalized Product result and retains only request/conversation-scoped transient Chat asset publication and HTTP response mapping. The separate user-owned Native ComfyUI workflow lifecycle is unchanged. This increment does not move transient asset publication into the Driver and does not claim remote Runtime/process cancellation.

Source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local pytest, scoped Ruff, targeted compileall and repository-root `git diff --check` are pending developer execution; no validation PASS is claimed. Batch G remains PARTIAL.

## 2026-12-17 — Batch H focused Runtime Observability / Product-finalization validation PASS

- [x] Application-composed bounded in-memory observer is wired to the sole execution registry.
- [x] Preserve original Driver progress callback behavior; emit only measured integer percentages in 0..100 and normalize stage names through the allowlist.
- [x] Emit best-effort Driver Product-finalization success/failure events with bounded operational metadata and stable failure codes.
- [x] Focused developer-local Backend pytest: **62 passed** (one non-failing AnyIO deprecation warning).
- [x] Scoped Ruff check passed; final Ruff format check: **3 files already formatted**.
- [x] Targeted compileall and repository-root `git diff --check` completed without diagnostics.
- [x] Final developer-reported checkout: `df6488b39cee8a38e594fc4e8fbb990c252c4e0d`.

**Acceptance boundary:** The focused observer/progress/finalization increment is locally validated. Batch H remains PARTIAL: decoded-frame inspection/quality triage, transient asset publication and lifecycle ownership, external inference-process cancellation, real model-backed output evidence and universal model-family qualification are not accepted by this validation.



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


## 2026-12-17 — Batch H strict Driver output-finalization telemetry validation

- [x] Require Driver identity and measured finalization duration on both `driver_output_finalized` terminal outcomes.
- [x] Require the exact success projection (`output_bytes`, `frame_count`, `width`, `height`, `fps`) with bounded/positive values and no failure reason.
- [x] Require failure events to contain a stable reason code and no attributes; reject incomplete/extra success fields and missing correlation/duration.
- [x] Developer-local focused pytest after formatting: **65 passed, 23 subtests passed**, one non-failing AnyIO deprecation warning; Ruff format check, Ruff lint, targeted compileall and root `git diff --check` passed.
- Source/test commits: `5f9d2708e591258795336a8fd0d60696fc62ff13`, `35ba2b5b9be66888932b782a7ce6371b7b7ee0a1`; formatter-only commit: `037e5e54f03a7db7aaa9b76c10cfd943dc92cfb5`.
- Validation output did not record the exact local HEAD; no SHA-at-validation claim is made. Batch H remains PARTIAL. This slice does not establish real model-backed inference, decoded-frame quality or universal family qualification.

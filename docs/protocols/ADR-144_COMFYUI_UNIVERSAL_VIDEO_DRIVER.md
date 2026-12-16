## 2026-12-16 — ComfyUI request-scoped cancellation and quarantine: local validation PASS

Developer-reported macOS validation at source HEAD `6855299c65b84750eea1266edfa14ef24df3ec56`: the six focused ComfyUI execution/API/Product pytest modules passed **88 tests and 16 subtests**; scoped Ruff passed; targeted compileall and repository-root `git diff --check HEAD~3..HEAD` completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. This validates the request-scoped queue cancellation and process-local quarantine contract at the tested API boundary only. It does not establish OS child-process or accelerator-kernel termination. Batch G remains PARTIAL.

---

## 2026-12-16 — ComfyUI cancellation-failure quarantine (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

If a submitted ComfyUI job cannot be confirmed absent from the running/pending queue after request cancellation or an error cleanup path, the bound execution client is quarantined. Subsequent requests through that client fail with `COMFYUI_EXECUTION_CLIENT_QUARANTINED`; the execution lease may be released, but the client cannot submit another job while the prior job's terminal state is unknown. Explicit cancellation surfaces `COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED`. The quarantine is process-local and tied to the application-composed client instance; it is not durable across Backend restart and does not terminate the user-owned ComfyUI server.

A regression proves that failed cancellation confirmation quarantines the client before any later request can reuse it. Local validation remains pending.

---

## 2026-12-16 — Managed ComfyUI request-scoped cancellation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Managed ComfyUI cancellation is bound to the exact ComfyUI `prompt_id`. After a prompt is accepted, cancellation removes that exact ID from the pending queue with `POST /queue {"delete":[prompt_id]}`, requests interruption of that exact running prompt with `POST /interrupt {"prompt_id":prompt_id}`, and polls `GET /queue` until the ID is absent from both running and pending entries. A bounded five-second default confirmation window is used. No global interrupt is issued. Empty HTTP 200 command responses are accepted as command acknowledgements rather than incorrectly parsed as JSON. Each command and queue read revalidates the process binding.

Malformed queue entries and unconfirmed cancellation fail closed. For an explicit task cancellation, inability to confirm queue removal surfaces `COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED` instead of silently reporting cancellation as clean. On non-cancellation workflow failures, cancellation remains best-effort so cleanup does not replace the original failure.

**Evidence boundary:** queue absence proves only that the exact job is no longer listed as running or pending by the ComfyUI API. It does not prove termination of arbitrary Custom Node child processes, asynchronous accelerator kernels, or the ComfyUI server process. Wan and CogVideoX use their existing local subprocess process-group termination/reaping paths. The user-owned Native ComfyUI server is never terminated as part of request cancellation.

Regression coverage: exact pending deletion and running interruption, malformed queue rejection, bounded unconfirmed timeout, cancellation propagation with exact prompt identity, and empty successful command responses. Developer-local pytest, Ruff, compileall and root diff-check are pending; no PASS is claimed. Batch G remains PARTIAL.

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

## 2026-12-16 — Exact Product payload-builder ownership validation PASS

> **2026-12-16 Batch G implementation update — Product transport boundary (LOCAL VALIDATION PENDING):** Managed Wan/CogVideoX Product orchestration now consumes `VideoGenerationProductRequestContext` rather than FastAPI's `Request`, and raises `VideoGenerationProductError` rather than `HTTPException`. The API adapter supplies application state and the disconnect probe, owns HTTP error mapping, and binds asset/service/task adapters. The generic registered-Driver route passes the same context through the Driver-owned Product executor. Native ComfyUI remains separate. This is a source-level boundary increment only; local pytest/Ruff/compileall/diff-check have not been run, and no PASS is claimed.


The application composition now verifies that each managed Product payload builder is a bound method of the exact Driver object registered under the requested Driver ID. A builder from a different instance, or an arbitrary free-standing callable, is rejected before the Product executor is registered. This closes a composition-time identity gap while retaining the existing trusted API lifecycle callback boundary. The API still owns model/Runtime preflight, progress/disconnect handling, output transcoding and transient Chat asset registration; Native ComfyUI remains separate.

Developer-reported local validation at source HEAD `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`: **131/131** focused Video Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. The pulled HEAD also contains CU-J changes not covered by this Video validation.

This does not complete Driver-owned lifecycle orchestration and does not qualify real model-backed inference, production Runtime/model/accelerator combinations, actual inference cancellation or universal compatibility. Batch G remains open.

---

## 2026-12-16 — Composed managed Product adapter boundary validation PASS

The common managed Product route dispatches through the registered execution registry. Wan and CogVideoX supply their own strict Product payload builders; trusted application composition binds those builders to the existing asynchronous API lifecycle callbacks. This makes the boundary explicit and keeps family-specific payload schemas out of the generic route. It does **not** make the API lifecycle Driver-owned: model/runtime preflight, progress/disconnect handling, output transcoding and transient Chat asset registration remain API responsibilities. Native ComfyUI remains separate.

Developer-reported local validation at source HEAD `eadddd63d6976cd1ce42c8cafc4d7441fb641afa`: **137 tests passed**, scoped Ruff passed, targeted compileall and repository-root `git diff --check` completed without diagnostics. The composition test module appeared twice in the command. CU-J files in the same commit were not covered.

The remaining Batch G work includes consolidating the managed Product lifecycle without losing exact Driver/model/runtime binding, progress, client cancellation semantics, Wan output transcoding, transient asset behavior and the separate ComfyUI boundary. No real model-backed inference, production Runtime qualification, actual inference cancellation or universal compatibility is claimed.

---

## 2026-12-16 — Registry-owned Product response identity validation PASS

The Product execution registry now owns the response Driver identity boundary: after the registered async executor returns a valid mapping and any supplied Driver ID has passed exact-match validation, the registry binds the response `driver_id` to the registered descriptor. The API no longer writes this field after dispatch. A regression verifies the registry fills the exact ID when an executor omits it. Native ComfyUI remains outside this managed Driver route.

Developer-reported local validation at source HEAD `ee29001dd7f9427c0596f450f0a90e678299dd0c`: **125/125** focused Backend tests passed across execution contract, composition, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. Negative-path tests logged expected validation exceptions and the suite completed with `OK`.

This validates the registry response identity contract only. Wan/CogVideoX family orchestration remains injected API-level callbacks; real model-backed inference, production Runtime/model/accelerator qualification, actual inference cancellation and universal compatibility remain unproven. Batch G remains open.

## 2026-12-16 — Generic Driver Product adapter dispatch validation PASS

The managed Product execution registry now owns the Driver-ID-to-Product-executor binding. Registration is allowed only for an already registered Driver and before composition is sealed. At execution, the registry revalidates the exact Driver descriptor/runtime binding, rejects key collisions between trusted common context and normalized user parameters, passes immutable mappings to the registered async executor, and validates the returned mapping and any returned Driver ID. The common `POST /generate/driver` route delegates through this registry and no longer selects Wan/CogVideoX with API-level Driver-ID branches. Wan and CogVideoX remain strict family payload adapters registered in composition; their legacy family orchestration is not yet fully relocated into Driver implementations. Native ComfyUI remains outside this managed Driver route.

Developer-reported local validation at source HEAD `f4423ed4c7ae12d529b5b8444914e94360f904b1`: **124/124** focused Backend tests passed across the execution contract, composition, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. A custom future-Driver regression verifies generic route dispatch without a new family branch.

This validates the registry dispatch boundary and current registered adapters only. It does not qualify live model-backed inference, production Runtime/model/accelerator revisions, actual inference cancellation, or universal compatibility. Batch G remains open.

## 2026-12-16 — Batch G Driver-owned Product parameter normalization validation PASS

The Product execution registry now delegates managed Driver parameter normalization through an optional Driver-owned hook and validates the returned mapping. Wan and CogVideoX implement strict family schemas; CogVideoX additionally enforces its frame-count constraint. The common `POST /generate/driver` facade consumes the normalized parameters before constructing the strict family adapter payload. Missing hooks and malformed/non-mapping normalization results fail closed. Native ComfyUI remains outside this managed Driver path.

Implementation/fix commits: CogVideoX input-type correction `f821d533a28aa8adc7ae1a7fc474748ff1d54791`; registry missing-hook contract correction `e5631babe46c5679842639a0e63eb2a6945485cd`; Wan input-type correction `f0eb2659e46efa83a88688373def877d7f076a53`; API import cleanup `957ad3df35bc4526378c9088371b327ccfdeaebc`; regression expectation aligned with fail-closed TypeError contract `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`.

Developer-reported local validation at source HEAD `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`: focused Backend suite **113/113 tests passed** across execution contract, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff reported **All checks passed**; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. Negative-path tests intentionally emitted logged ValueError/ValidationError traces and the suite completed with `OK`.

This validates Driver-owned parameter normalization and its current Wan/CogVideoX integrations only. The common facade still performs family-specific payload model construction and dispatches to legacy family orchestration; generic Driver-owned adapter dispatch remains the next Batch G gap. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G Driver-owned Product request/result contract validation PASS

The managed Wan and CogVideoX Drivers now construct their engine-neutral execution requests from the trusted Product build context and finalize execution output into the common Product result projection. The API consumes the finalized result while retaining API-owned Chat asset registration and Wan output transcoding. The execution registry validates Driver/request/result binding and provenance. Source commits: contract `d0c9bae5dbe554dd6ca81d5ef1870928c0fb294f`, Wan `64776026426d6131cff2ff450fc8ac32161009e5`, CogVideoX `b05db0028596670a3b1b85ae9da29822dadb6ad9`, API `8d04ebae`, contract regression `5fbf2c15`; lint/import corrections `5b1b09e79fac88c79fc5b6e9643d1e8977f6e072` and `13295650224a25e394c1f906c9aa658b393d1214`.

Developer-reported local validation at `13295650224a25e394c1f906c9aa658b393d1214`: focused Backend suite **109/109 passed**; scoped Ruff reported `All checks passed!`; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. This validates the request-build/finalization contract and its current Wan/CogVideoX integrations only. The common `/generate/driver` facade still contains family-specific payload validation and dispatch to legacy family orchestration; this is the next bounded Batch G integration gap. Native ComfyUI remains outside this managed Driver path. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Managed Wan/CogVideoX Product integration validation

The managed Chat generation path now uses the common Driver-aware Product API facade for Wan and CogVideoX, while preserving strict family-specific payload adapters and keeping Native ComfyUI outside the managed Driver route. Developer-reported local validation passed 108 focused Backend tests, scoped Ruff, targeted compileall, 152 Desktop native-inference service tests and repository-root `git diff --check`. The Dart formatter was applied to three target files. Targeted Flutter analysis reported 102 info-level lints and no warning/error diagnostics; it is not a clean analyzer result.

This is focused Product integration/API and service-contract evidence only. It does not qualify real inference, production Runtime/model revisions, or universal compatibility. The family-neutral Driver-owned request-construction/finalization contract remains a Batch G closure requirement. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-15 — Desktop native ComfyUI ambiguous-response recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop classifies native workflow transport timeouts/socket/client failures and Backend's `DUPLICATE_COMFYUI_NATIVE_WORKFLOW_REQUEST` response as retryable ambiguous outcomes. It retains the exact graph, task, output-node selection, conversation ID and Request ID; the retry action resubmits that immutable envelope. Backend can then accept the request if it was never admitted, report that the same request is still running, or replay the cached completed response without repeating inference or output registration. Non-retryable API failures and explicit cancellation do not expose this retry action. While a retryable envelope is retained, the workflow inputs are locked against accidental mutation.

Commits: service `4e11812ea49a580c04846bfc6cf0534813777281`; screen `dcb58abbfede3ccb4cbed9937bcf112fc296e651`; service tests `b99e3cdce902d380199e1f77203aeb4069941696`; screen test `09101ebd3b1eca85a11384cb221f991d8a36b1ef`; fixture correction `251e83345b040e24d0d9a3422a5781b9cabcc92d`; test cleanup `532c4a96f8208953ba2fcecff26f7e01c8afad73`.

Developer-local validation from `desktop/`: focused service/screen tests **43/43 passed**; targeted Flutter analysis **No issues found**; `git diff --check` emitted no diagnostics. No formatter was run. This change improves recovery across the Desktop/Backend idempotency boundary; it does not make the process-local Backend ledger durable across restart, guarantee exactly-once behavior across multiple Backend instances, cancel real ComfyUI inference, or qualify model-family compatibility.

---

## 2026-12-15 — Desktop native ComfyUI ambiguous-response recovery (DEVELOPER LOCAL VALIDATION PASS)

Desktop now classifies native workflow transport timeouts/socket/client failures and Backend's `DUPLICATE_COMFYUI_NATIVE_WORKFLOW_REQUEST` response as retryable ambiguous outcomes. It retains the exact graph, task, output-node selection, conversation ID and Request ID; the retry action resubmits that immutable envelope. Backend can then accept the request if it was never admitted, report that the same request is still running, or replay the cached completed response without repeating inference or output registration. Non-retryable API failures and explicit cancellation do not expose this retry action. While a retryable envelope is retained, the workflow inputs are locked against accidental mutation.

Commits: service `4e11812ea49a580c04846bfc6cf0534813777281`; screen `dcb58abbfede3ccb4cbed9937bcf112fc296e651`; service tests `b99e3cdce902d380199e1f77203aeb4069941696`; screen test `09101ebd3b1eca85a11384cb221f991d8a36b1ef`.

Developer-local focused Flutter tests passed 43/43; targeted analysis reported No issues found; repository diff-check emitted no diagnostics. This change improves recovery across the Desktop/Backend idempotency boundary; it does not make the process-local Backend ledger durable across restart, guarantee exactly-once behavior across multiple Backend instances, cancel real ComfyUI inference, or qualify model-family compatibility.

---

## 2026-12-15 — Desktop inline-video initialization-error fallback (DEVELOPER LOCAL VALIDATION PASS)

The inline Conversation Timeline player now inspects `VideoPlayerController.value.hasError` after the asynchronous `initialize()` call. Some native/plugin initialization failures are reported through the controller value rather than thrown by the factory or initialization future. Such a reported error is converted into the existing setup-failure path: the controller is disposed, staged temporary bytes are cleaned, the inline preview becomes unavailable, and explicit Save / Open remains available.

Source commit: `13ebdde9ce87a4298470ba152c5ba14261fda7ed`; regression test: `eb009a10a6a213a4e4fc7df17f78d0ca4dce455a`. Developer-local validation from `desktop/`: focused Conversation Timeline tests **36/36 passed**, targeted Flutter analysis reported **No issues found** across two files, and `git diff --check` emitted no diagnostics. No formatter run is claimed. Detailed evidence: `docs/desktop/DESKTOP_TESTING.md` and `docs/history/VALIDATION_LOG.md`.

This verifies the widget's reported-initialization-error fallback with a fake controller. It does not qualify native host codec playback, real ComfyUI inference or universal model-family compatibility.

---

## 2026-12-15 — Desktop progress-poll timer lifecycle correction (DEVELOPER LOCAL VALIDATION PASS)

The Desktop progress observer owns its 500 ms delay timer and pending delay completion. The timer is cancelled and the waiter released when the screen is disposed, execution is cancelled, execution completes, or the execution method exits. Polling also rechecks widget/execution liveness after an observational request failure before scheduling another delay. Progress remains observational and does not affect execution outcome.

Source commit: `321d3ef857b7c1a50a4400f1b24e87564f68e3cf`. Developer-reported local evidence: focused service/screen Flutter tests **40/40 passed**; targeted Flutter analysis reported **No issues found** across four files; formatter ran and changed three of the four targets (no formatter-stability rerun is claimed); `git diff --check` emitted no diagnostics. Backend progress API tests **33/33 passed**, targeted Ruff lint passed, and Ruff format check reported **2 files already formatted**. Detailed commands and the initial Timer failure are recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — Native workflow execution phase projection (DEVELOPER LOCAL VALIDATION PASS)

The authenticated `GET /api/v1/comfyui-workflows/progress/{request_id}?conversation_id=...` endpoint exposes a read-only projection of the native Product request ledger. It returns only request/conversation identity, task, lifecycle status and current phase; it does not return the graph, output bytes, cached response or request fingerprint. A request is visible only to the exact conversation owner; unknown IDs and owner mismatches share the same not-found response.

The current phases are `executing_user_workflow`, `registering_output_assets`, and terminal stages already recorded by the execution lifecycle (for example `assets_registered`, `client_disconnected` or `api_task_cancelled`). Desktop polls at a bounded interval and labels the active phase. This is phase visibility, not percentage progress or ComfyUI node-level progress. Polling failure is observational and MUST NOT fail or cancel the execution.

The projection uses the existing bounded process-local request ledger and shared admission lock; it adds no durable task store, no new execution authority and no second cancellation mechanism.

Developer-local evidence: Backend focused API tests **33/33 passed**, targeted Ruff lint passed and Ruff format check reported **2 files already formatted**; Desktop focused service/screen tests **40/40 passed**, targeted Flutter analysis reported no issues, and `git diff --check` emitted no diagnostics. The Desktop formatter changed three of four targets; no stability rerun is claimed. See `docs/history/VALIDATION_LOG.md`. This evidence does not qualify live ComfyUI inference or universal model-family compatibility.

---

## 2026-12-15 — Desktop stale-binding recovery and renewed Trusted Local consent (DEVELOPER LOCAL VALIDATION PASS)

The Native Product status contract's binding_state is consumed by Desktop as one of verified, lost, or not_applicable. A lost binding is distinct from an unattached Product: Desktop labels the process connection as lost, retains the Trusted Local disclosure, and presents the explicit reattachment flow. When a previously available binding transitions to lost, Desktop clears the prior Trusted Local acknowledgement. Reattachment is disabled until the user explicitly acknowledges Trusted Local again. This is a fresh consent to attach to the newly selected PID/port; it does not stop or manage the previous or selected ComfyUI process.

Desktop Service rejects unknown/missing binding_state values. Regression coverage validates lost-state parsing, unknown-state rejection, transition messaging, consent reset and the second explicit acknowledgement before reattachment.

Commits: Service `5c6e7b04c835f40a7ca5dd7ce70fb0cbad54a265`; Screen `f1a9bbe113d6306b30b7ac3514c0bdc8e178b9d2`; Service tests `d5ddc52764e7dda7b578ecbf1d05cdb0a6b5ff3b`; Screen tests `8165e8782f2480e351165696774170cc12916e39`. Developer-reported local validation passed **37/37** focused service/screen tests, targeted Flutter analysis reported **No issues found**, formatter check reported **4 files / 0 changed**, and repository-root `git diff --check` emitted no diagnostics. The first screen-test attempt failed with `StateError: Bad state: No element`; after restoring the affected test file from `origin/main`, the focused rerun passed. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — Trusted Local process-binding liveness and reattachment (DEVELOPER LOCAL VALIDATION PASS)

The native Product status endpoint now revalidates the selected user-owned ComfyUI PID incarnation and exact loopback listener before reporting available=true. The response adds binding_state with verified, lost, or not_applicable. A lost binding is reported unavailable while retaining the Trusted Local disclosure and without closing an in-flight execution client or terminating the user's ComfyUI process.

A subsequent explicit attach may replace a stale user-owned binding only when no native workflow execution is recorded as running. It closes only the old MYAGENT HTTP execution client, clears the stale binding, and then performs the new PID/port/API verification. A still-valid binding remains non-replaceable; a running execution blocks reattachment. The new attach still requires explicit Trusted Local acknowledgement. A failed close aborts reattachment with COMFYUI_NATIVE_WORKFLOW_DETACH_FAILED.

This is best-effort local process identity/listener revalidation, not an atomic kernel PID-to-socket capability. Transient OS inspection failures fail closed. Trusted Local remains unsandboxed and does not claim network-egress denial or filesystem confinement. The process remains user-owned; MYAGENT never signals or terminates it.

Implementation commit: `2172793cb3f184e1c051f3432a83d0170e0cbbb4`. Regression commits: `188f0253d2418f9fb902e78a6124cbea52afee64`, `10111aa724bd6640de409ddc1a50b59b62af8479`. Developer-reported Backend validation passed **33/33** focused Product API tests, including verified/lost binding, stale reattachment, active-execution rejection and detach cases; Ruff, compileall, two-file format check and repository diff-check passed. Desktop service/screen validation passed **37/37** tests with targeted analysis clean, four-file formatter stability and repository diff-check clean. The first Desktop screen-test attempt failed and was corrected by restoring the affected test from `origin/main` before the passing rerun. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-14 — Native ComfyUI multi-output registration rollback (DEVELOPER LOCAL VALIDATION PASS)

Native workflow publication is atomic with respect to transient assets created by the current execution request. The Product API tracks each successfully registered Image/Video asset together with its manager and asset ID. If any later registration step fails and the execution record does not reach `completed`, the API releases only those tracked assets, in reverse registration order, through request/conversation-owner-scoped `delete_transient` operations. Cleanup failures are logged and MUST NOT replace the primary execution/publication failure. Assets belonging to other requests or conversations are not eligible for this rollback.

This is an in-memory transient-registration rollback boundary. It does not roll back ComfyUI-side files, stop the user-owned ComfyUI process, or claim inference cancellation. Native graph/model/node ownership remains user-controlled and no model-family or node allowlist is introduced.

Developer-reported local evidence: focused native Product API tests **28/28**, image asset manager tests **24/24**, video asset manager tests **13/13**, and wildcard ComfyUI suite **251/251** passed. Targeted Ruff, compileall, formatter check and repository diff-check passed. The focused suites overlap with the wildcard suite; counts are not additive. See `docs/history/VALIDATION_LOG.md`. The assistant did not independently execute local commands.

---

## 2026-12-14 — Native workflow HTTP request boundary hardening (DEVELOPER LOCAL VALIDATION PASS)

`POST /api/v1/comfyui-workflows/execute` accepts JSON only and reads the request body incrementally under a fixed byte ceiling derived from the existing prompt cap plus bounded request-envelope overhead. A declared `Content-Length` above the ceiling is rejected before body consumption; streamed bodies are also capped when the header is absent. Malformed length headers, non-JSON media types, oversized bodies, duplicate object keys and non-standard JSON constants are rejected before execution. The bounded bytes are decoded and validated through `ExecuteNativeWorkflowPayload`; native graph content, output-node selection and user-owned model/node ownership remain unchanged.

Stable request-boundary responses: 415 `COMFYUI_NATIVE_WORKFLOW_JSON_REQUIRED`, 400 `COMFYUI_NATIVE_WORKFLOW_CONTENT_LENGTH_INVALID`, 413 `COMFYUI_NATIVE_WORKFLOW_REQUEST_TOO_LARGE`, and 422 `COMFYUI_NATIVE_WORKFLOW_REQUEST_INVALID`. This protects API request buffering/parsing; it is not a ComfyUI graph semantic allowlist and does not qualify runtime/model-family compatibility.

Developer-reported local validation: focused native workflow API suite **26/26**, wildcard ComfyUI suite **249/249**, targeted Ruff passed, targeted compileall completed without diagnostics, and repository-range `git diff --check` emitted no diagnostics. See `docs/history/VALIDATION_LOG.md`. The assistant did not independently execute the local commands.

---

## 2026-12-14 — Desktop ComfyUI video output lazy retrieval (DEVELOPER LOCAL VALIDATION PASS; THREE INFO LINTS)

The ComfyUI Workflows screen keeps image output retrieval eager for preview, but defers video asset-byte retrieval until the user explicitly selects Export. The video card communicates that the output is ready without downloading the payload. Export shows a preparing state; retrieval failure is surfaced inline and the action can be retried. The screen checks widget liveness after retrieval before opening the save flow. This reduces unnecessary video network and memory pressure for workflows that produce multiple outputs; it does not change Backend asset retention, per-asset limits, or user-owned ComfyUI process lifecycle.

Developer-reported local validation: focused `comfyui_workflows_screen_test.dart` passed **15/15**; `dart format` and its dry-run left both files unchanged; root `git diff --check` emitted no diagnostics. Targeted `flutter analyze` reported **three info-level** `curly_braces_in_flow_control_structures` findings at lines 420, 433 and 442, with no errors or warnings. The assistant did not independently execute the local commands. This validates the Desktop widget behavior only; it does not establish live ComfyUI inference or model-family compatibility.

---

## 2026-12-14 — Desktop Chat publication and transcript-refresh failure isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The user-owned native ComfyUI Desktop result lifecycle separates three outcomes: execution completion, durable transcript marker publication, and active Conversation refresh. A thrown/negative publication result leaves the execution and its request/conversation identity available for retry; retry MUST reuse the original request ID and MUST NOT re-run the native graph. Publication is guarded against concurrent attempts. The Conversation Store deduplicates assistant messages by the same request ID and role, making an ambiguous append retry safe from duplicate transcript insertion.

Once publication succeeds, the published state becomes terminal for that result. A subsequent onConversationUpdated failure is represented as a refresh-only error with a refresh retry action; it MUST NOT be presented as workflow or publication failure and MUST NOT append the marker again.

Regression coverage added for thrown publication recovery and refresh-only recovery. Developer-local Flutter test, analyzer, formatter and repository diff-check are pending. No new claim is made for live ComfyUI inference or model-family compatibility.

---

## 2026-12-14 — User-owned ComfyUI process detach lifecycle (DEVELOPER LOCAL VALIDATION PASS; LATEST REGRESSION SUITES RECONFIRM)

The authenticated `POST /api/v1/comfyui-workflows/detach` endpoint releases only the MYAGENT binding to a user-owned Trusted Local ComfyUI process. It shares the attachment/execution admission lock, rejects while any native workflow request is running, closes the Product execution client, clears the stored process binding and changes Product status to unavailable. A missing user binding is an idempotent no-op. A non-user-owned/injected Product service is not eligible for this operation and is left untouched.

Desktop exposes the action only for `execution_mode=user_owned_trusted_local`, validates the detach response and refreshes Product status to restore the attach flow. It also clears the prior Trusted Local acknowledgement so attaching again requires a fresh explicit opt-in. The response explicitly states `process_lifecycle=user_owned_not_managed`. Detach MUST NOT signal, terminate, restart or otherwise manage the user's ComfyUI process. It also MUST NOT be used as evidence that an already-running ComfyUI inference was interrupted.

The earlier developer-local detach validation passed 22 Backend tests and 30 Desktop tests, with Ruff, compileall, formatter and diff-check evidence recorded in `docs/history/VALIDATION_LOG.md`. The latest Backend 33-test run includes the detach regressions, and the latest Desktop 37-test service/screen run includes detach and fresh-consent UI coverage. Targeted Desktop analysis, formatter stability and repository diff-check passed. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-14 — Desktop native ComfyUI workflow cancellation widget validated

Developer-reported local validation after formatting: `flutter test test/comfyui_workflows_screen_test.dart` passed **12/12**; targeted Flutter analysis reported **zero errors and zero warnings**, with five info-level `curly_braces_in_flow_control_structures` lints; `dart format` changed both files and the subsequent formatter check reported **0 changed**. Formatting commit pushed to `main`: `ee12999d1`.

The widget regression covers closing the active request-scoped HTTP client, suppressing late transcript publication and retaining a replacement client for subsequent work. It does not establish cancellation of a real ComfyUI prompt/inference or termination of the user-owned process. Backend Uvicorn/ASGI disconnect tests use a fake execution client and remain a separate validation boundary.

---

## 2026-12-14 — ASGI disconnect-event propagation regression validated PASS

Developer-reported evidence: focused native workflow API suite **17 tests OK**; full ComfyUI Python regression suite **240 tests OK**; targeted Ruff passed; compileall and repository diff-check emitted no diagnostics.

The ASGI 3 regression invokes the FastAPI application directly and emits `http.disconnect` while fake ComfyUI execution is blocked. Assertions cover HTTP 499, child-task cancellation and terminal `client_disconnected` progress. Source commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. This proves in-process ASGI event propagation, not a real TCP disconnect from Desktop or cancellation of a live ComfyUI inference.

## 2026-12-14 — ASGI disconnect-event propagation regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added an ASGI-level regression invoking the FastAPI app directly with an ASGI 3 scope/receive/send contract. The harness delivers `http.request`, waits until fake ComfyUI execution begins, then emits `http.disconnect`. Assertions cover HTTP 499, cancellation of the execution child task, and terminal `client_disconnected` progress. Commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`. Local validation pending. This verifies app-level ASGI disconnect event handling, not a real TCP disconnect from Desktop or a live ComfyUI inference.

## 2026-12-14 — Explicit Backend disconnected-request branch validated PASS

The route-level disconnect regression now directly drives `Request.is_disconnected()` to true while the fake ComfyUI execution is blocked. It verifies child-task cancellation, HTTP 499 with `COMFYUI_NATIVE_WORKFLOW_CANCELLED`, and progress terminal state `status="cancelled", stage="client_disconnected"`.

Developer-reported evidence: focused API suite **16 tests OK**; full ComfyUI Python regression suite **239 tests OK**; targeted Ruff passed; compileall and repository diff-check emitted no diagnostics. Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`. This proves the controlled ASGI Request disconnect branch, not actual socket-level disconnect delivery from the Flutter HTTP client or cancellation of a live ComfyUI inference.

## 2026-12-14 — Explicit Backend disconnected-request branch regression (VALIDATED PASS BELOW)

The endpoint's existing disconnect poll branch was not directly exercised by the prior cancellation test, which cancelled the route task itself. Added a deterministic route-level test that signals `Request.is_disconnected()` while the execution client is blocked, then checks child execution cancellation, HTTP 499 and progress state `status="cancelled", stage="client_disconnected"`. Commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`.

Focused and regression Python suites plus targeted static checks are pending. This tests the endpoint disconnect branch with a controlled Request object; it does not prove a live Desktop socket close reaches ASGI or that a real ComfyUI process stops inference.

## 2026-12-14 — Video asset transport disposal regression validated PASS

The screen-level Video asset test selects the Video task, holds a GET to `/api/v1/video-generation/assets/{asset_id}` pending, disposes the ComfyUI Workflows screen and verifies that the shared screen-owned HTTP client closes. Together with the image asset and workflow execution tests, this establishes widget-level disposal coverage for both media asset routes and workflow dispatch.

Developer-reported evidence: **11 focused tests passed**, targeted analyzer reported no issues, and repository diff-check emitted no diagnostics. Test commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Exact local HEAD SHA was not supplied. This does not establish live Backend/ASGI disconnect propagation or ComfyUI runtime cancellation.

## 2026-12-14 — Video asset transport disposal regression (SUPERSEDED BY PASS BELOW)

Added a direct screen-level regression for the video asset retrieval route. The test selects `video`, holds the request to `/api/v1/video-generation/assets/{asset_id}` open, disposes the ComfyUI Workflows screen and checks that its shared HTTP client is closed. This complements image asset and workflow execution disposal coverage. Test commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Focused Flutter test, targeted analyzer and root diff-check are pending. No live Backend disconnect or ComfyUI runtime cancellation is implied.

## 2026-12-14 — Desktop execution and output-asset transport disposal (DEVELOPER LOCAL VALIDATION PASS)

The ComfyUI Workflows screen owns one HTTP client for its default native workflow dispatch and default image/video asset-byte retrieval. The default asset loader passes this client to `ComfyUIWorkflowService.getAssetBytes`; injected asset loaders remain supported. Screen disposal closes the shared client, covering active workflow POST and output asset GET transports.

Developer-reported local evidence:
- Focused workflow screen suite: **10 tests passed**, including pending asset-download and pending workflow-execution client closure on disposal.
- Targeted Flutter analyzer: **No issues found**.
- Repository-range `git diff --check`: no diagnostics.

Implementation/test commits: `42bf4f79186cc05d6d072cdd20f0050c49beff0f`, `cea72f5f0756b193975e5dec3f5f14d647650936`. Exact local HEAD SHA was not supplied. Acceptance is limited to Desktop widget-level ownership and client-close invocation. It does not prove a live Backend disconnect reaches ASGI cancellation, that ComfyUI execution is interrupted in a real runtime, or that image/video model families infer successfully. The new screen-level pending-asset regression currently uses an image asset; direct video-route disposal coverage remains a useful follow-up.

## 2026-12-14 — Desktop output-asset transport ownership (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Default native ComfyUI image/video asset-byte retrieval now shares the ComfyUI Workflows screen-owned HTTP client. This extends the screen disposal boundary to in-flight asset GET requests as well as workflow POST dispatch. Explicitly injected asset loaders remain supported. Regression test holds the asset response open and verifies that disposing the screen closes the client. Commits: `42bf4f79186cc05d6d072cdd20f0050c49beff0f` and `cea72f5f0756b193975e5dec3f5f14d647650936`. Local Flutter validation remains pending; no live Backend or ComfyUI runtime cancellation is implied.

## 2026-12-14 — Desktop disposal regression validated locally

Post-cleanup developer-local validation passed: 9/9 focused Desktop ComfyUI workflow widget tests, including active HTTP-client closure on screen disposal; targeted analyzer reported no issues; repository-root diff-check was clean. This establishes the screen-owned HTTP transport disposal behavior in the Flutter widget test. Live Backend disconnect-to-ComfyUI cancellation, process lifecycle behavior and model-backed inference remain outside this evidence.

## 2026-12-14 — Desktop disposal regression local widget evidence

Developer-reported `flutter test test/comfyui_workflows_screen_test.dart --reporter expanded` passed 9/9 tests, including screen-owned HTTP client closure during disposal. The same run's targeted analyzer reported one unnecessary import in the test; removed in `e2a059d66ffadff4cb53d339f8a1eae8255ed45e`. Post-cleanup focused validation remains pending. This validates the Flutter widget/client lifecycle regression only; it does not establish a live Backend disconnect-to-ComfyUI cancellation or model-backed inference.

## 2026-12-14 — Desktop disposal regression: mock native auth prerequisite (REVALIDATION PENDING)

The fourth local run reached the five-second request-start timeout. Source inspection established that the test's conversation callback was already supplied; the actual missing precondition was local backend authentication. `ComfyUIWorkflowService.executeWorkflow` calls `LocalBackendAuth.headers()` before `MockClient.post`, and the former throws when the native-host token has not been initialized. The test now mocks the backend-supervisor token MethodChannel and initializes `LocalBackendAuth` before dispatch. Test commit `2c7b955e107ac761905fd6f2327201d4f0492d4b`. Flutter rerun remains pending; no disposal acceptance is claimed.

## 2026-12-14 — Desktop disposal regression: real-time request-start timeout (REVALIDATION PENDING)

The third developer-local widget-test run again hit the ten-minute watchdog. The preceding five-second `Future.timeout` was awaited inside Flutter's fake-async zone without advancing fake time, so it was not an effective real-time bound. Commit `de58577f482512c4b41d437eb629a000cb5c447d` moves the bounded wait into `tester.runAsync`. This addresses the test's timeout mechanism only; whether the mock HTTP request starts remains unverified. Local Flutter rerun is required; no transport-cancellation acceptance is claimed.

## 2026-12-14 — Desktop disposal regression: ensure visible Execute target (REVALIDATION PENDING)

A second local widget-test run timed out while waiting for the mock HTTP request-start signal. The test had scrolled the output-node field into view but had not explicitly scrolled the Execute button into view before tapping. The regression now calls `ensureVisible` for the action, settles the scroll, asserts the action is enabled, and bounds request-start synchronization to five seconds. Test commit: `6eccc34047b33b835f653a94662a1ec5cf29a0e7`. This is a test-fixture correction; Flutter revalidation remains pending and no transport-cancellation acceptance is claimed.

## 2026-12-14 — Desktop disposal regression test synchronization correction (REVALIDATION PENDING)

The first local rerun reached the new widget test but timed out because the test used a helper that calls `pumpAndSettle()` while an intentionally pending HTTP request kept the indeterminate execution indicator animating. The regression now advances one frame, waits for the request-start signal, disposes the screen and checks client closure before releasing the mock response. Test correction: `5b390f0eea7ece2961157e74e26a943667c8308c`. Flutter rerun is pending; this is a test-harness correction, not yet runtime cancellation evidence.

## 2026-12-14 — Desktop native workflow request cancellation on screen disposal (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

The Desktop ComfyUI Workflows screen owns the HTTP client used by its default execution request. Disposing the screen closes that client, terminating the in-flight request transport so the Backend's existing client-disconnect lifecycle can cancel and await the ComfyUI child execution. This adds no cancellation endpoint and does not terminate the user-owned ComfyUI process. An injectable client factory supports deterministic lifecycle regression testing. Source commit: `88bc8b2458998ab25a9a4f40e6862366856641f0`; test commit: `c2162c8a19275ecc258692e8db844c7cd2d87b42`. Local Flutter validation is pending.

## 2026-12-14 — Batch G native ComfyUI API task cancellation cleanup (DEVELOPER LOCAL VALIDATION PASS)

The native workflow Product API treats cancellation of its own ASGI request task as a terminal execution event. It cancels and awaits the child Product execution task before marking the request `cancelled` with stage `api_task_cancelled` and re-raising cancellation. The shared ComfyUI execution client remains responsible for issuing `/interrupt` after prompt submission. This complements client-disconnect detection; it does not add a user-facing cancel endpoint or durable task recovery. The regression verifies child execution cancellation and terminal request state.

Developer-local validation: 15 focused API tests and 238 ComfyUI wildcard tests passed; targeted Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. This is API lifecycle and Python regression/static evidence only; no live ComfyUI runtime or model-backed inference PASS is claimed.

# ADR-144 — Universal ComfyUI Video Model-Family Driver

## Decision

Use one application-owned ComfyUI video Driver registered through the existing `VideoGenerationExecutionRegistry`. The Driver is model-family-neutral at its dispatch boundary; the existing managed inventory and versioned ComfyUI workflow catalog determine whether a particular model revision can execute.

## Architecture

```text
VideoExecutionRequest
        |
        v
VideoGenerationExecutionRegistry
        |
        v
ComfyUIVideoDriver (one universal adapter)
        |
        +--> ComfyUI Process Supervisor readiness authority
        |
        +--> MYAGENT managed artifact inventory
        |
        v
ComfyUIWorkflowExecutionService.execute_compatible()
        |
        +--> exact model architecture + task + artifact format + mode
        +--> reviewed versioned workflow template
        +--> verified node-package dependency closure
        +--> live ComfyUI node/socket inventory
        +--> managed artifact resolver + digest checks
        +--> typed workflow compiler
        +--> bounded ComfyUI execution API
        +--> common video output inspector
        |
        v
One provenance-bound VideoExecutionResult
```

## Family-neutral descriptor semantics

The existing immutable Driver descriptor accepts the singleton wildcard `*` for:

- model architecture;
- artifact format;
- workflow mode;
- artifact roles;
- scalar parameter names.

The wildcard is not permitted for task or host target. A wildcard descriptor only means that the Driver can receive arbitrary model-family identifiers. It does not bypass exact template resolution or imply universal model compatibility.

## Dispatch and failure behavior

1. The registry selects exactly one Driver using its registration-time descriptor snapshot.
2. The Driver calls the injected process-readiness authority; the app composition MUST bind this to `ComfyUIProcessSupervisor`.
3. The Driver resolves the exact primary model reference and complete artifact-record mapping from the app-owned MYAGENT inventory.
4. The shared workflow service resolves exactly one compatible template and runs the existing package, node-schema, artifact, compiler, execution and output-inspection gates.
5. The current video result contract supports one payload. Zero or multiple outputs are rejected.
6. The Driver returns exact request model/runtime/host/Driver/artifact provenance and inspected video dimensions, timing and media type.

No caller-supplied ComfyUI workflow JSON, node code, filesystem path or package identity crosses this boundary.

## Scope and non-goals

The Backend production-composition seam is now source-implemented. It binds the Driver to one process supervisor, requires the workflow execution client to use that supervisor's ownership predicate, checks that discovery and execution share the attested loopback endpoint, and binds launch plans to the exact request Runtime identity. The app registration hook requires the release-owned node-admission catalog and an explicitly supported Host execution posture. The native XPC Host still advertises no usable launch capability, production workflow/package records remain empty, and the hook is not invoked by default. Custom Nodes and model-backed generation remain unavailable.

## Validation

**Status:** source committed; developer-local focused tests, Ruff, compileall and diff-check pending. No model-backed inference PASS is claimed.


## Exact Runtime identity binding

The ComfyUI video Driver MUST require a non-null `VideoRuntimeIdentity` whose Runtime ID matches the registered ComfyUI Runtime and whose target matches the request host target. The process-readiness callback receives the complete immutable `VideoExecutionRequest`, allowing the application-owned supervisor composition to bind launch/readiness to that exact Runtime identity and host target. A Driver descriptor wildcard MUST NOT weaken Runtime identity or host-target matching. Missing Runtime identity is rejected before process readiness or workflow dispatch.


## Production composition binding

`ComfyUIVideoDriverComposition` is the only supported app-owned bridge between the reusable Driver and process/workflow authorities. It rejects a workflow execution client whose process-ownership predicate is not bound to the exact supervisor, endpoint drift between read-only discovery and execution clients, Runtime version/candidate-fingerprint drift in the launch plan, and a process attestation whose endpoint differs from the clients' configured endpoint. The app registration hook also requires the exact release-owned node-admission catalog and an explicitly advertised execution mode. No Host or production catalog is synthesized by this contract.


## 2026-12-13 — Provider/API/Chat binding for the ComfyUI T2V Driver (SOURCE COMMITTED; VALIDATION PENDING)

The API/Chat bridge is source-defined around the existing sole VideoGenerationExecutionRegistry:

- Provider registration accepts the explicit comfyui-universal-video Driver only when its descriptor is registered and the managed inventory exposes a pinned/local managed video artifact with exact architecture and format declarations. Both the trusted request factory and readiness resolver must be configured by application composition.
- The ComfyUI inventory projection is derived from the canonical unified model-inventory normalizer over managed model records. Hugging Face revisions are immutable 40-hex revisions; model IDs bind repository + revision and are bounded for Chat asset metadata. Local-file records remain bound to managed paths.
- Readiness must report the exact registered Runtime ID, model architecture, package/runtime readiness, 64-hex model and Runtime fingerprints, and a typed driver_preflight parameter schema. A ready claim without these bindings is rejected.
- The Chat endpoint accepts only text_to_video, prompt and bounded scalar parameters. It rejects arbitrary workflow JSON. The app-owned factory must return a typed VideoExecutionRequest whose model/revision/architecture/format/path/size and model/runtime fingerprints match the inventory and preflight; artifact roots and the primary artifact are required.
- Desktop echoes preflight model/runtime fingerprints on generation. Backend revalidates them before dispatch, then checks Driver/model/runtime/host/artifact provenance on the result before creating a transient Chat video asset.
- Output delivery is bounded to the current Chat asset contract; unsupported media, geometry, frame count or frame-rate values fail closed.

This is a T2V API/Chat integration seam, not production readiness. It does not configure callbacks, create model/template/node-package records, launch an installed ComfyUI Runtime by default, or establish real inference. The registration hook remains opt-in and actual model-backed acceptance is outstanding.


## 2026-12-13 — Explicit Desktop ComfyUI Provider registration

Desktop Provider management now distinguishes managed Safetensors video candidates from the existing GGUF/Wan path. A pinned Hugging Face model revision plus declared video task and architecture is offered as a ComfyUI Driver candidate; the user explicitly registers it through the ComfyUI Provider API. The model path is not sent by Desktop. The Backend reprojects the canonical managed inventory and requires its release-owned request/readiness resolvers before registration. No automatic registration occurs merely because a model was downloaded.


## 2026-12-14 — Catalog-neutral native workflow Product API source increment

The Backend exposes an authenticated `POST /api/v1/comfyui-workflows/execute` route for a caller-selected native ComfyUI graph. Its strict envelope contains:
- `task`: `image` or `video`;
- `graph`: the native ComfyUI API prompt graph;
- `output_node_ids`: explicit output-node allowlist for collection;
- request and conversation IDs for transient asset ownership;
- a bounded execution timeout.

The route delegates graph validation, canonical fingerprinting, execution and output-node/task binding to `ComfyUINativeWorkflowProductService`. It does not select a model or consult an MYAGENT-owned model, workflow-template or node catalog. Image outputs enter the shared Chat image asset lifecycle; video outputs enter the existing transient Chat video asset lifecycle after inspection and strict enforcement of its MP4/AVI, 1280px, 121-frame and integer 1–24 FPS bounds. The video asset's legacy model identifier is a namespaced workflow-fingerprint token, not a model identity.

Backend startup now conditionally constructs this service from the explicit user-owned PID/port/Trusted Local environment binding described below. It remains fail-closed when that configuration is absent or invalid. The attached process is not launched or terminated by MYAGENT. Desktop status visibility is implemented as a separate readiness surface; native graph dispatch from Desktop and model-backed inference remain outstanding.



## 2026-12-14 — Native workflow Product API validation result

Developer-local validation passed for the new authenticated Product API and transient Chat asset-registration source increment: 3 API tests, 5 Product service tests, and 211 tests in the full `test_comfyui_*.py` discovery; targeted Ruff, compileall and repository diff-check also completed without diagnostics. This is Python regression/static evidence only. The Product service is still unavailable until trusted pre-startup injection; execution remains bound to an MYAGENT-owned ComfyUI process. Desktop UI dispatch, arbitrary user-running ComfyUI endpoint support and real model-backed inference are not validated or implemented by this increment. See `docs/history/VALIDATION_LOG.md` for exact commands and provenance.



## 2026-12-14 — User-owned ComfyUI process attachment protocol (DEVELOPER LOCAL VALIDATION PASSED)

The Backend may attach the native workflow Product service to an already-running ComfyUI process selected by the user. Configuration is server-side and consists of:
- `MYAGENT_COMFYUI_USER_PROCESS_ID`: decimal PID of the selected ComfyUI process;
- `MYAGENT_COMFYUI_USER_PORT`: decimal TCP port;
- `MYAGENT_COMFYUI_USER_TRUSTED_LOCAL_ACKNOWLEDGED=1`: explicit acknowledgement that workflow execution can run user-installed Custom Nodes with the current user's local privileges.

The process binding rejects a PID not owned by the current OS user, a changed process start identity, a PID that does not own the exact `127.0.0.1:<port>` LISTEN socket, or a failed/invalid bounded `/system_stats` probe. The same PID/start identity and socket are rechecked before transport operations. The API request body never accepts a host, URL, port or PID. The attached process is not launched, restarted, interrupted at shutdown, or terminated by MYAGENT; only request-scoped ComfyUI `/interrupt` is used for execution cancellation.

The attachment is a Trusted Local integration, not a sandbox or security boundary around ComfyUI. Custom Nodes remain arbitrary code running with the user's account privileges. No network-egress denial or filesystem confinement is claimed. If the explicit environment configuration is absent or invalid, Product service composition remains unavailable and the API fails closed. Developer-local validation passed on `2de76e991e4c0239d5e07885e88d856965dfbddb`: 229 ComfyUI tests, focused process-binding/composition/API/execution suites, targeted Ruff, compileall and repository diff-check. This is Python regression/static evidence only; Desktop integration, actual model-backed inference and security isolation remain unqualified. See `docs/history/VALIDATION_LOG.md`.



The API also exposes authenticated `GET /api/v1/comfyui-workflows/status`. For a user-owned Trusted Local attachment it reports `execution_mode=user_owned_trusted_local`, `process_lifecycle=user_owned_not_managed`, both supported tasks, and a disclosure that Custom Nodes execute with the current user's privileges without OS sandbox, network-egress denial or filesystem confinement. Desktop now consumes and displays this status in Settings → ComfyUI Workflows before any future dispatch is enabled. This increment is status-only; Desktop graph selection/submission and asset presentation remain outstanding.



The PID/start-identity and listener checks are best-effort local OS observations (`ps` and `lsof`), not an atomic kernel-enforced PID-to-socket capability. A local time-of-check/time-of-use race remains possible between socket inspection and the HTTP connect. This attachment is not a security boundary or sandbox.


## 2026-12-14 — Desktop ComfyUI Product readiness integration (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

Desktop adds an authenticated, bounded status client and a Settings destination for the native ComfyUI Product. It displays Product availability, supported `image`/`video` tasks, execution mode, process lifecycle and the Trusted Local Custom Node disclosure returned by Backend. It does not accept arbitrary PID/URL/host values, configure Backend process attachment, execute a workflow or claim inference readiness beyond the Backend status response. Focused Flutter widget tests are committed; local Flutter validation is pending.


### Desktop readiness validation correction — 2026-12-14

The first developer-run Flutter test pass exposed two integration defects: the service unit tests did not initialize native Desktop authentication, and the status page overflowed a constrained viewport. The service now accepts an injectable auth-header provider for deterministic unit tests while production still defaults to `LocalBackendAuth.headers()`; the screen uses a scrollable content viewport. Corrective commits are on main; rerun Flutter format/tests/analyzer before treating this readiness surface as validated.




### Desktop readiness service-test follow-up — 2026-12-14

The follow-up local run passed all three ComfyUI workflow screen widget tests and Flutter analysis reported no issues. One of three service tests failed before contract validation because that test omitted the injected test auth-header provider. Commit `7c466e70989e5b226e94c1f85ae77cc9d934a386` supplies the deterministic test headers to the remaining service cases. The developer also reported that Dart formatting modified four local files; those formatting changes were not yet committed to main. Rerun the formatter and both focused test files before accepting Desktop readiness validation. No Flutter PASS is claimed yet.




### Desktop readiness Flutter test result — 2026-12-14

The developer reran the focused Desktop checks after the service-test correction. Both service and screen test files passed (3 tests each), and Flutter analysis reported no issues. The formatter check still reports four files requiring formatting; because it was run with `--output=none`, those changes were not applied. The behavior/test and analyzer slice is validated, but the complete readiness increment remains pending formatting cleanup. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Native workflow Chat output publication (SOURCE COMMITTED; VALIDATION PENDING)

Desktop execution now binds user-selected native ComfyUI output assets to the real active Conversation and appends opaque image/video markers to the ordinary transcript using the execution Request ID as the idempotency key. Transcript refresh is guarded by the active Conversation identity. Multiple video output markers render as separate cards. No media bytes or local paths enter the transcript; transient retention and explicit-save behavior remain authoritative. Focused Flutter validation remains pending; this does not establish model-family inference qualification.

Final source follow-ups complete the active-conversation binding, marker publication/retry, and multiple video-card rendering. Relevant commits: `1dcda16f908bd52bf0859487ad0fd6e30462cc83`, `4e634f19b9207c9f181909b0211bc6eef9dca34c`, `0f5f2afb40f49a9432302613ae7852859236ab42`, `9c3905dece8743ae5d66f9701bc8e9780c58dc90`, and `c71effc88240116c7b428aee8c362f89dc104070`. Local Flutter validation remains pending.


## 2026-12-14 — Desktop process-attachment API contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The authenticated local Desktop route `POST /api/v1/comfyui-workflows/attach` accepts a strict JSON object with exactly:
- `process_id`: strict integer greater than 1 and at most 2,147,483,647;
- `port`: strict integer in 1024–65535;
- `trusted_local_acknowledged`: strict boolean, which must be `true`.

Unknown fields, coercions and missing fields are rejected by the strict request model. No host, URL, scheme or arbitrary endpoint is accepted. The Backend verifies same-user PID ownership, process start identity, exact IPv4 loopback listener and the ComfyUI API before composing the execution client and Product service. Process inspection runs in a worker thread. Failure leaves the existing unavailable state unchanged and returns a stable error code.

Attachment and execution admission share an application-scoped asynchronous lock. The Backend rejects attachment if a process is already attached or a workflow request is running. It does not replace, launch, terminate or otherwise manage the user process. Successful attachment reports `user_owned_trusted_local` and `user_owned_not_managed`; the status route continues to disclose arbitrary Custom Node execution with the user's privileges and the absence of OS sandbox, egress denial and filesystem confinement.

This route is available only through the authenticated local Desktop client boundary. It does not establish a security boundary against other local processes, remove the documented PID/socket TOCTOU limitation, select a model, validate a model-family workflow, or prove inference. Local validation is pending.


## ADR-147 amendment — user-owned native workflow path and output envelope

The application-owned ComfyUIVideoDriver / VideoGenerationExecutionRegistry path above remains an optional MYAGENT-managed installation integration. Its release-owned model inventory, workflow templates and node-package closure are not admission requirements for the separate user-owned ComfyUI Product path. The user-owned path accepts the user's native API prompt graph directly and supports both image and video; it does not route through the managed-template Driver or select model families on the user's behalf. See the approved ADR-147 amendment in docs/architecture/ADR-144-universal-video-model-family-drivers.md and docs/03_ARCHITECTURE_DECISIONS.md.

For user-owned native video outputs, Chat asset metadata limits must not reintroduce the legacy Wan/CogVideoX profile envelope. The Product path accepts the common inspector's bounded metadata range (dimensions ≤16,384, FPS ≤240, frame count ≤1,000,000, duration ≤6 hours), including fractional FPS. Existing AVI/MP4 parsing, per-output byte limit, aggregate quota and request/conversation ownership remain mandatory. These metadata bounds do not imply support for additional containers, codecs or decoder capabilities.

Implementation status (2026-12-14): source committed in 80fdc2c378ad8b62b4afc9f7867d6bdcf0abf6d6, 2e0d9248626a4d3c6b8a31a78926b1a675e193eb, 2707c031824ff1cd5b6adcebfdf6b4dec0e9f1a1 and e6adbed067982b4d89e2e48cea78e544da28a592. Developer-local validation is pending.

## 2026-12-14 — Native workflow execution idempotency (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The user-owned native workflow execute endpoint binds each `request_id` to a SHA-256 fingerprint of the task, canonical JSON graph content, ordered output-node IDs, conversation ID and timeout.

- A duplicate request while the original is running returns HTTP 409 and does not start another ComfyUI execution.
- Repeating a completed request with the same ID and exact fingerprint returns the cached response with HTTP 200. It does not rerun the graph or register duplicate transient assets.
- Reusing the ID with a different fingerprint returns HTTP 409 (`COMFYUI_NATIVE_WORKFLOW_REQUEST_ID_CONFLICT`).
- Failed or cancelled terminal request IDs are not reusable; a new execution attempt must use a new request ID.
- The in-memory ledger is bounded to 64 entries and retains request-ID tombstones for up to six hours. Successful response replay is shorter: it expires at the minimum transient-asset retention (currently 15 minutes, bounded by the Chat image asset TTL). After that, the same request ID is rejected rather than returning stale asset references or rerunning inference. Desktop accepts both the initial HTTP 201 response and the exact-replay HTTP 200 response while applying the same asset-contract validation. The ledger is process-local and volatile: it does not provide cross-restart or distributed exactly-once execution guarantees.

This idempotency boundary prevents duplicate work on client retries while preserving the user's exact native graph and model/Node choices. Local Backend validation remains pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Native workflow TCP disconnect regression validation

The Backend API regression suite now includes a loopback TCP client disconnect against Uvicorn. Developer-reported local rerun after the final test import correction passed: 18 focused native workflow API tests and 241 ComfyUI wildcard tests (focused tests included), targeted Ruff passed, and repository-root diff-check emitted no diagnostics. The test uses a fake execution client and validates transport-to-ASGI disconnect propagation and cancellation signalling only; it is not evidence of Flutter-originated disconnect, live ComfyUI process/inference cancellation, or model-family compatibility. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-14 — Desktop native workflow cancellation control (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

While a native workflow request is active, Desktop exposes a Cancel workflow action. It closes the request's HTTP client so the Backend observes the client disconnect and cancels the request-scoped execution task. Desktop replaces the closed client for later asset downloads and subsequent requests. Cancellation does not terminate, restart or otherwise manage the user-owned ComfyUI process. Late results are ignored and are not published to Chat. Focused widget regression and local Flutter validation are pending.

## 2026-12-14 — Desktop task-bound transient media validation (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

Before publishing native ComfyUI execution results into Chat, Desktop validates each returned transient asset's media type against the requested task:
- `image`: `image/png`, `image/jpeg`, or `image/webp`;
- `video`: `video/mp4` or `video/x-msvideo`.

The asset identity prefix, declared output-node membership, generated purpose and unsaved/transient state remain independently validated. A task/media-type mismatch is rejected before the result is returned to the screen and before transcript publication. These sets match the existing Chat image/video asset managers and the current common video inspector; they do not imply support for additional containers, codecs or model families.

Implementation commit: `5ca7f976af702601e6fca840d182b18ec5c85997`. Regression commit: `c7b022c829018de1bddc3c36100308d24b0eaf92`. Developer-reported post-format local validation passed 15 focused Flutter tests; targeted analysis reported no issues; `dart format` formatted both files and those changes were committed on `main` as `5b71398c3489602a9a2c0e5e2e0891394f7460d6`. No post-format `git diff --check` result was supplied. This does not imply live ComfyUI inference or model-family qualification.


## 2026-12-14 — Desktop native graph output-node reference validation (VALIDATED)

Before dispatching a native ComfyUI execution request, Desktop now requires every selected output-node ID to be present as a key in the imported workflow graph. Unknown references fail locally with `ArgumentError`; the regression verifies that no HTTP request is sent. This is a structural reference-integrity check only. It does not inspect `class_type`, model identifiers, weights, custom-node implementations or dependency availability, preserving user ownership of native ComfyUI graphs and model selection.

Developer-local validation: service tests **18/18**, workflow screen tests **15/15**, formatter check **3 files / 0 changed**, targeted analyzer **No issues found** across four files, and repository-range `git diff --check` emitted no diagnostics. Commits: implementation `d644e7969ae6d9078b997b8a2e348350e8474535`, regression `02aa504b7fa7cd53bfbbca42d7f2924abca9c8da`, formatting `e31fdb5d4efaa3dc3960faf6afaeab9b90dbae50`, and analyzer cleanup `e4678431e1a3beccc02deeca41fc59e42e2b2005`. This does not qualify live inference or universal model-family compatibility.


## 2026-12-15 — Desktop native output asset identity uniqueness (DEVELOPER LOCAL PASS)

The Desktop native workflow response validator now enforces uniqueness of transient asset_id values across the returned output entries. Repeated references to one transient asset are rejected with FormatException, preventing the same request-owned asset from being surfaced multiple times as distinct outputs. This identity check does not prohibit multiple independent output assets and does not add model, node, class-type or family allowlists.

Developer-reported local validation: workflow service tests **19/19**, workflow screen tests **15/15**, formatter check **2 files / 0 changed**, and targeted analyzer **No issues found** across four files. The unnecessary cast identified by the first analyzer run was removed in commit 308da287a8961cc5bb7f9d5cf48f606ac6b56417. No post-fix repository diff-check result was supplied. This is Desktop response-contract validation, not live inference or model-family qualification.

## 2026-12-15 — Backend TCP disconnect cancellation regression (DEVELOPER LOCAL VALIDATION PASS)

The native workflow execute endpoint's client-disconnect lifecycle is covered by a loopback TCP integration regression against a real Uvicorn server. The test waits for the fake execution client to start, closes the client socket, observes cancellation of the API-owned execution task, and waits for the request progress record to reach terminal `cancelled` / `client_disconnected`. The bounded wait avoids asserting the terminal record before the parent API coroutine resumes from child-task cancellation. This exercises HTTP/Backend disconnect propagation only; it does not prove that ComfyUI's external process or an in-progress model inference is interrupted.

Developer-reported local validation: focused native Product API suite **28/28**, wildcard ComfyUI suite **251/251**, targeted Ruff passed, targeted compileall completed without diagnostics, Ruff format check reported **2 files already formatted**, and repository-range `git diff --check` emitted no diagnostics. Regression source: `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`; synchronization and import-group correction: `f4b44445e7e1ff374405069b09626faf0eb2f5f9`. The focused suite is included in the wildcard suite; counts are not additive. These are developer-reported local results, not independently executed by the assistant.


## 2026-12-15 — Inline video controller failure fallback regression (LOCAL VALIDATION PENDING)

Added a Conversation Timeline widget regression for the failure path where the inline native video-controller factory throws during setup (for example, an unavailable host codec). The expected contract is that the inline preview becomes unavailable without hiding the explicit **Save / Open video** action, and the per-player temporary staging directory is cleaned exactly once. Test commit: `526f0e2f7194b2e82f56d565848c1592545c7045`. Local Flutter formatting, focused Conversation Timeline tests, targeted analyzer and repository diff-check have not yet been run; no PASS is claimed. This is a Desktop fallback/resource-lifecycle regression, not evidence of native codec playback or ComfyUI model-family compatibility.


### Desktop inline-video fallback regression — harness follow-up (RETEST PENDING)

The first local run exposed a test-harness timeout caused by using `pumpAndSettle` against the continuously animated Conversation Timeline, plus `unnecessary_underscores` analyzer infos. Commit `ba50b4f5959b5129d89c3b9035e4a78381b0ed4c` changes the test to a bounded pump and uses wildcard `_` parameters. Fresh local validation is pending; this does not change the ComfyUI execution contract or prove native codec compatibility.


### 2026-12-15 — Desktop inline video staging testability seam (LOCAL VALIDATION PENDING)

`ConversationTimeline` now accepts an optional `ConversationVideoFileWriter` dependency for the inline player's staging write. When omitted, production behavior remains `File.writeAsBytes(..., flush: true)`; the injected writer exists to make filesystem staging deterministic in widget tests without relying on fake-async scheduling of real file IO. The setup-failure regression uses a synchronous real-file write, then injects a throwing controller factory and verifies fallback/Save-Open/cleanup behavior. Source commit `eb0b29199abd637eb22883a361d2f31f43a25600`; test commit `addc4f947842d626b80ad89ea94fbbb8c8570892`. Local validation is pending; this does not establish native codec playback.

## 2026-12-15 — Native ComfyUI Product API focused validation accepted

The focused native Product API regression suite is developer-locally validated: **33/33 tests passed**. Targeted Ruff passed, compileall completed without diagnostics, both targeted files were already formatted, and repository `git diff --check` completed without diagnostics. The run emitted one non-failing AnyIO pytest-plugin deprecation warning concerning `_pytest.python.CallSpec2`. Exact command and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

This evidence is scoped to the Backend Product API tests and static checks. It does not demonstrate live ComfyUI inference, external ComfyUI process cancellation/termination, or universal model-family compatibility. The user-owned native ComfyUI route remains distinct from the optional managed Driver/catalog path.


 
## 2026-12-15 — Reconcile ComfyUI Desktop asset-download disposal coverage

The earlier note describing direct video-route disposal coverage as a follow-up is superseded. The current screen regression named “defers video asset download until export and closes it on screen disposal” selects the Video task, verifies no eager GET occurs, starts the request to /api/v1/video-generation/assets/{asset_id} only after explicit Export, holds the response pending, disposes the screen and asserts that the screen-owned HTTP client is closed. It also checks request_id and conversation_id query binding.

The regression was committed in 34ee4523180953f6a5e72a76cd05e4ad7f3e8e7f and is present in the Desktop screen suite used by the later 37/37 service/screen local validation. This is widget-level lazy retrieval and transport-disposal evidence only; it does not prove a live Backend disconnect or ComfyUI inference cancellation. The older image-only follow-up note should not be treated as an open implementation gap.

 
## 2026-12-15 — Reconcile Desktop Chat publication and progress-observer validation

The earlier 2026-12-14 entry marking Chat transcript publication/refresh recovery as LOCAL VALIDATION PENDING is superseded by the developer-reported focused workflow-screen run: **15/15 tests passed**, including thrown publication recovery with the original Request ID and refresh-only retry without duplicate publication or workflow execution. The initial targeted analyzer reported five info-level control-flow-brace lints and no errors/warnings; subsequent style commits corrected the formatting/control-flow findings. Later focused Desktop service/screen validation reported **37/37** tests and a clean targeted analyzer.

Native workflow phase projection and the Desktop observer are also locally validated: Backend Product API tests **33/33** and Desktop service/screen tests **40/40** passed; targeted Ruff and Flutter analysis passed. Polling remains observational, conversation-bound and phase-level only.

These validations accept the covered local API/widget contracts. They do not prove live ComfyUI inference, node-level progress, native codec playback or interruption of an external ComfyUI process.

## 2026-12-16 — Batch G Driver-owned Product model resolution validation PASS

Wan and CogVideoX Product Drivers now expose the model-resolution hook consumed by the generic execution registry. The registry delegates resolution to the exact registered Driver, passes an immutable inventory-model mapping, and validates the returned resolution against the Driver descriptor, video-generation task, architecture, artifact format and required artifact roles. The Product API no longer calls the family model resolvers directly; it consumes the registry result and fails closed when resolution is not ready. Runtime qualification, progress/cancellation orchestration, transcoding and transient asset registration remain outside this moved boundary.

Implementation commit: `9ea10cbe0bc9551e6e091a534b2a187a1dcf3707`; capability-fixture correction: `b380387153a07b6a00abc3e2f39dcc74f934afc9`. Developer-reported local validation at source HEAD `af52ec26c7cb09f645fc5e6c4a87b56c859cb149`: **127/127** focused Backend tests passed across the execution contract, composition, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff reported **All checks passed**; targeted compileall and repository-root `git diff --check` completed without diagnostics. Negative-path tests emitted expected logged validation exceptions and the suite completed with `OK`.

This validates the registry model-resolution contract and current Wan/CogVideoX integrations only. It does not qualify real model-backed inference, production Runtime/model/accelerator revisions, actual inference cancellation, or universal compatibility. Batch G remains open.

## 2026-12-16 — Batch G Driver-owned Product Runtime resolution validation PASS

Wan and CogVideoX Product Drivers now own the family-specific Runtime-resolution hook. `VideoGenerationExecutionRegistry.resolve_product_runtime` validates the incoming ready model resolution against the exact registered Driver descriptor (task, architecture, artifact format, supported mode and required artifact roles), delegates to that Driver, and validates returned Driver identity, host target, runtime identity and ready/blocked result invariants. The Product API consumes this registry boundary rather than directly invoking the Runtime resolver. Developer-local validation at source HEAD `f896da42e8f5402beb711d677f729c16c5e4df2c`: **129/129** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics.

This accepts the Runtime-resolution contract and current Wan/CogVideoX test integrations only. It does not prove real model-backed inference, production Runtime/model/accelerator qualification, universal compatibility or actual inference cancellation. Product lifecycle orchestration and preservation of its existing progress/cancellation/transcoding/transient-asset semantics remain open Batch G work.


## 2026-12-16 — Registry-owned managed Product generation lifecycle validation PASS

The managed Product lifecycle now has a registry-level orchestration entry point that sequences the exact registered Driver's request construction, registry execution and Driver-owned Product finalization, returning a validated bundle containing the request, execution result and finalized Product result. Wan and CogVideoX API paths consume this entry point rather than separately orchestrating those three stages.

Developer-reported local validation at source HEAD `53791a3ec44bf969c019b057ccfe66d5df91d516` passed **129/129** focused Backend tests; targeted Ruff, compileall and repository-root `git diff --check` also passed. Expected invalid-parameter negative-path logs did not fail the suite.

The API still owns model/Runtime preflight identity resolution, progress and disconnect monitoring, Wan transcoding and transient-asset registration. Native ComfyUI remains on its separate route. This increment does not prove real model-backed inference, production Runtime/model/accelerator qualification, universal compatibility, or cancellation of underlying inference. Batch G remains open.


## 2026-12-16 — Product request-task lifecycle service validation PASS

The application composition now provides `VideoGenerationProductService` as the owner of the managed Product request-task lifecycle. Wan and CogVideoX execution tasks, together with Wan's output-transcoding task, use the service to poll request disconnection and cancel/reap MYAGENT's pending coroutine. The API maps the service's disconnect signal to the existing HTTP 499 cancellation contract. Native ComfyUI continues to use its independent lifecycle handling.

Developer-reported local validation: **102 passed, 1 non-failing AnyIO pytest deprecation warning, 34 subtests passed**; scoped Ruff, targeted compileall and repository-root `git diff --check` passed. The exact command and source checkpoint are recorded in `docs/history/VALIDATION_LOG.md`.

**Boundary and remaining work:** This service cancels MYAGENT's awaited Driver/client coroutine only; it does not assert that a remote Runtime or external inference process stopped. The API callback inversion and remaining Product orchestration ownership gap are not resolved by this increment. Preserve existing preflight, progress, Wan transcoding, transient-asset behavior and the Native ComfyUI process boundary. Batch G / ADR-144 remains open; real model-backed inference and production Runtime/model/accelerator qualification are not established.


### 2026-12-16 implementation note — Product dispatch service

The application-level `VideoGenerationProductService.execute_generation` now owns dispatch from the managed Wan/CogVideoX API paths into `VideoGenerationExecutionRegistry.execute_product_generation`. The API no longer invokes that registry method directly for these dedicated family paths. The service validates the registry, Driver ID, request-build context and generation profile before dispatch.

The API continues to own family endpoint preflight, progress/disconnect observation, Wan transcoding and transient asset registration. Native ComfyUI remains outside this managed Product service and retains its separate process/task lifecycle. Cancellation still applies to MYAGENT's awaited Driver/client coroutine and does not prove that a remote Runtime or external inference process has stopped.

Focused developer-local validation at source HEAD `b6080f83a5679de3f82f259dceb5a75ea5147b1e` passed: 104 pytest tests and 34 subtests; Ruff, compileall and repository-root diff check passed. One non-failing AnyIO pytest-plugin deprecation warning was reported.

**Open:** The generic `POST /generate/driver` route still has legacy API callback inversion through composition. This service increment therefore does not close Batch G or establish universal model-family compatibility or real model-backed inference qualification.


### 2026-12-16 implementation note — generic Product dispatch service

The generic `POST /generate/driver` handler now delegates registered Product execution to `VideoGenerationProductService.execute_registered_product`. The service validates the registry, Driver ID, common request mapping and normalized parameter mapping before calling the registry's generic Product adapter dispatch. The managed Wan/CogVideoX dedicated routes retain their `execute_generation` service path. Native ComfyUI remains outside this managed Product service.

Developer-reported local validation at source HEAD `26ed0eaabdcf2cf0be9a32bc252345fed8e1fe03` passed: **106 pytest tests, 34 subtests**, with one non-failing AnyIO pytest-plugin deprecation warning; scoped Ruff, targeted compileall and repository-root `git diff --check` also passed. The exact command and result are recorded in `docs/history/VALIDATION_LOG.md`.

**Open:** This moves the generic dispatch call behind the application service but does not remove legacy callback inversion in `main.py` / `VideoGenerationExecutionComposition`, nor fully relocate Product orchestration and lifecycle ownership. Preserve API preflight, progress, cancellation, Wan transcoding, transient-asset behavior and the Native ComfyUI process boundary. Batch G remains open; no real model-backed inference, external inference-process cancellation or universal compatibility is established.

## 2026-12-16 implementation/validation checkpoint — Product-service registration

The generic managed CogVideoX Product API regression and shared Wan fixture now register family orchestrators through `VideoGenerationProductService.register_product_orchestrator`; they no longer call a removed registration method on `VideoGenerationExecutionComposition`. Developer-local focused validation at source HEAD `ff1d7174944efecafe41209c073384b894175c41` passed: 106 tests, 34 subtests, one non-failing AnyIO deprecation warning; Ruff, targeted compileall and repository-root diff-check passed.

This checkpoint validates the focused Product-service registration/dispatch regression slice only. It does **not** close Batch G or ADR-144. The generic callback inversion and remaining application-level orchestration ownership gap are still open. Existing boundaries remain unchanged: Native ComfyUI is independent of managed Wan/CogVideoX Drivers; client-task cancellation does not prove external inference termination; Trusted Local custom-node execution is not represented as sandboxed.


## 2026-12-16 — Product executor registration boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Wan and CogVideoX Product executors are now registered by `VideoGenerationProductService` directly against the shared `VideoGenerationExecutionRegistry`. The service validates exact registered-Driver payload-builder identity and rejects Product registration after its startup seal. The Driver composition still owns Driver admission and its own lifecycle seal. This change does not yet move API-level orchestration functions out of `api/video_generation.py`; preflight, progress, cancellation, Wan transcoding and transient Chat asset behavior are preserved. Native ComfyUI remains independent. No local validation PASS is claimed.


## 2026-12-16 — Batch G Driver-owned Product executor binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed Wan and CogVideoX Product executor registration now binds the strict payload builder and asynchronous Product entrypoint to methods on the exact same registered Driver instance. The application composition no longer imports free-standing family orchestration callbacks. `VideoGenerationProductService.register_product_driver` rejects an executor bound to another Driver instance and rejects unbound callbacks. Wan and CogVideoX expose their Product entrypoint through `execute_product` methods, which delegate to the existing family lifecycle implementation.

This increment removes composition callback inversion while preserving the current dedicated HTTP routes, preflight and signed Runtime fingerprint checks, progress/disconnect monitoring, request-task cancellation semantics, Wan transcoding, transient Chat asset registration and Native ComfyUI separation. The orchestration implementation still imports FastAPI request/error types; removing that remaining transport dependency is a subsequent bounded step. Local validation is pending and no PASS is claimed. Batch G remains open.


## 2026-12-16 — Managed Product dependency injection fail-closed

The Wan and CogVideoX registered Product entrypoints require the typed Product request context and explicit application-composed dependency bundle. They no longer fall back to module-global default dependencies when invoked without composition capabilities. The failure is a typed 503 `VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE`. Native ComfyUI is unaffected and remains on its independent user-owned Product lifecycle. Two Driver regressions were added; local validation is pending.

## 2026-12-16 — Product payload parameter boundary

The API adapter MUST NOT assume that public Product payload field names equal the low-level execution parameter names in VideoGenerationDriverDescriptor. VideoGenerationExecutionRegistry.product_parameter_names(driver_id) returns the validated Driver-owned Product field tuple when supplied, otherwise the descriptor tuple for backward compatibility. The Wan Product schema explicitly owns its profile and output-format fields; CogVideoX currently inherits its descriptor parameter names. Execution descriptor parameter names remain unchanged and continue to validate normalized VideoExecutionRequest parameters. Cross-field family constraints that require stable public error codes (such as CogVideoX's (num_frames - 1) % 4 == 0) belong to Product orchestration, not generic parameter normalization.


### Managed Product API parameter and response contract — 2026-12-16

The managed Wan/CogVideoX Product API separates Driver-owned public Product payload names from low-level execution descriptor parameter names. Driver-declared names control Product payload splitting; descriptor names are only the validated fallback. Cross-field CogVideoX frame-sequence constraints are checked at the Product/API boundary before Provider lookup and retain the typed invalid-frame response. A completed managed generation response exposes the selected registered `driver_id`. Developer-local focused Backend validation at `e6372833076da3bac39b2f88d07a48a48bce3017` passed (127 tests, 34 subtests; Ruff, compileall and repository diff-check clean). This does not assert live inference or universal model-family compatibility.


## 2026-12-16 — Batch G explicit Product request capabilities (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Removed the managed Product orchestration escape hatch to FastAPI/application state. `VideoGenerationProductRequestContext` now carries the validated execution registry, the application-owned progress-record mapping and the disconnect capability explicitly; Wan/CogVideoX orchestration reads those capabilities directly and no longer accesses `request.app.state`. Module-global default Product dependencies were removed, and both family orchestration entrypoints require the explicitly composed dependency bundle. The API adapter now captures application-scoped Product service and transient-asset adapters in the dependency closures while constructing the transport-neutral context.

Added context regressions for explicit registry/progress capabilities, missing or untyped capabilities, absence of an `app_state` escape hatch, and explicit dependency injection. Existing cancellation, progress, model/Runtime resolution, Wan transcoding, transient asset registration and Native ComfyUI paths were intentionally left behaviorally unchanged. Static source review confirms no `request.app_state`/`context.app_state` access or module-global default dependency remains in the managed orchestration module. This is not local test evidence: pytest, Ruff, compileall and `git diff --check` have not been run here. Developer-local validation is required; Batch G remains PARTIAL.


## 2026-12-16 — Developer-local verification follow-up (pytest PASS; Ruff fix pending rerun)

Developer-reported validation at exact HEAD `f285e94106945fcababbd03a55e8864508e8e119`: focused pytest **128 passed, 34 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning; targeted `compileall` and repository-root `git diff --check` completed without diagnostics. Ruff found one `I001` import-order issue in `video_generation_product_orchestration.py`. That import-only correction was committed as `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`. Ruff has not yet been rerun at the corrected HEAD, so lint acceptance remains PENDING. This does not change the scoped pytest result and does not complete Batch G.


## 2026-12-16 — Managed Product dependency-boundary lint follow-up

The developer reran scoped Ruff after pulling the latest `main`; all targeted Product orchestration, API adapter and regression-test files passed. The local checkout SHA was not supplied. This is lint evidence only and does not change the separate user-owned ComfyUI boundary or imply model-backed inference/runtime qualification. The explicit managed Product request-capability slice is lint-clean; overall Batch G remains PARTIAL. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Product request dependency capability requirement

For managed Wan/CogVideoX Product dispatch, VideoGenerationProductRequestContext.product_dependencies is REQUIRED. The API adapter must compose and supply the VideoGenerationProductDependencies bundle before constructing the request context. The bundle must provide callable adapters for storage, Provider store, inventory lookup, transient video assets, Product service, request-task waiting and task cancellation. Invalid adapters are rejected at construction with video_product_dependencies_invalid; a missing or untyped bundle is rejected as video_product_request_context_invalid. Native ComfyUI remains outside this managed Driver context. Local validation is pending.


## 2026-12-16 — Managed ComfyUI Product progress and disconnect contract integration

For the catalogued Managed ComfyUI video endpoint, the API adapter must reserve progress through `VideoGenerationProductService.reserve_progress_record` and await execution through `await_request_task`; typed reservation failures retain their HTTP status/code mapping and client disconnect remains HTTP 499. The separate user-owned Native ComfyUI workflow endpoint must not be routed through this managed Driver Product lifecycle. Output provenance validation and Product result/profile construction are owned by the exact registered ComfyUI Driver through the registry finalization contract. The API still owns request/conversation-scoped transient Chat asset publication and HTTP response mapping.


## 2026-12-16 — Managed ComfyUI Driver-owned Product output finalization

The catalogued Managed ComfyUI Driver MUST implement the synchronous `finalize_product_result(request, result, generation_profile)` extension. It validates the ComfyUI output projection against the managed video Product bounds and derives duration/profile metadata from the exact request, execution result and typed Runtime identity. The registry MUST verify that the live Driver descriptor/runtime still equal the registration-time binding, then validate the selected Driver ID and exact request/result Runtime, model, host, artifact-manifest fingerprint and Runtime identity before calling the finalizer. The returned `VideoGenerationProductResult` MUST preserve the exact output bytes and media metadata of the execution result.

The Managed ComfyUI API consumes this finalized projection and no longer owns output provenance checks or generation-profile assembly. It still owns request/conversation-scoped transient Chat asset publication and HTTP response mapping. This does not alter the separate user-owned Native ComfyUI workflow path and does not imply remote process termination.

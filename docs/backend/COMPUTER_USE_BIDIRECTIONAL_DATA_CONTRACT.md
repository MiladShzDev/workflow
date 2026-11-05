## ADR-075 — Batch 1C: UI Observation Binding and Dispatch-time Freshness

The macOS observation wire contract and request-scoped snapshot registry now carry process identity (`process_id` plus a launch-time-based `process_instance_id`) and per-element Accessibility identity metadata. Only a unique non-empty `AXIdentifier` is actionable. Path-derived fallback IDs remain display-only; duplicate AX identifiers remain observable but cannot be bound.

The frozen `ObservationTargetBinding` binds request, observation reference, application, focused window, element, process instance and the element's observed capabilities/geometry. `ObservationSnapshotRegistry.bind_target` enforces request ownership, exact app/window scope, TTL, complete process identity and unique stable element identity.

For `CLICK` and `TYPE_TEXT`, proposal admission resolves that binding and persists the canonical parameters—including all observation and process identity fields—through the existing approval store/digest. CLICK requires a complete observation, an enabled target and the rounded integer center coordinate derived from its observed bounds. TYPE_TEXT requires the observed element to be focused/editable with an AXTextField or AXTextArea.

Immediately before canonical dispatch, the execution use case revalidates the target. The trusted macOS adapter repeats live re-observation and checks exact process instance, focused window, AX identifier, element ID and role. CLICK rechecks current enabled state and requires the approved rounded integer center coordinate to match current bounds; TYPE_TEXT rechecks current focus/editability. The click AppleScript checks the approved PID before clicking; the Unicode helper verifies PID, process-instance discriminator and exact focused AXIdentifier before posting text. Missing, expired, truncated, unavailable, ambiguous or changed targets fail closed. The existing ActionProtocol → ActionValidator → ActionExecutor path and approval store remain canonical.

The observation check reduces but cannot eliminate the OS-level time-of-check/time-of-use race. TYPE_TEXT remains postcondition-unverified until a separate approved read-back observation. No Browser/DOM, adapter router, approval store replacement, gate activation or live macOS acceptance is included.

Focused tests were added/updated for snapshot binding, process identity, observer revalidation, proposal admission, and no-dispatch-on-stale-target. **Local validation is pending**; do not infer PASS from source changes. See `docs/protocols/COMPUTER_USE_UI_OBSERVATION_BINDING.md` and `docs/history/VALIDATION_LOG.md`.

---

## ADR-075 — Batch 1B: shared Evidence Envelope and provenance contract

The Backend now defines `EvidenceEnvelope` in `agent.computer_use.evidence` and exports it from the Computer Use package. The version-1 immutable contract normalizes:

- owning `request_id`;
- stable `source_adapter_id` and enumerated local `source_kind`;
- exact `target_kind` / `target_id` and bounded source `locator`;
- timezone-aware source observation timestamp;
- opaque `content_ref`, lowercase SHA-256 digest and ADR-073 text-only MIME type;
- `complete`, `partial` or `truncated` completeness;
- explicit source/content trust classification.

Both trust classes explicitly keep referenced content untrusted. The envelope validates metadata syntax only: it does not resolve references, recompute digests, attest adapter identity, establish freshness, authorize Actions or expose execution. The content reference is not a bearer capability. No Browser/Web source kind exists.

This is intentionally distinct from the existing `ComputerUseDataEnvelope`, which describes bounded text-payload transfer metadata. The existing `ObservationSnapshotRegistry` and macOS observation result schema remain unchanged; Batch 1B does not yet bind the new envelope into snapshot registration, proposal/approval digests or pre-dispatch revalidation. Existing ActionProtocol → ActionValidator → ActionExecutor and approval boundaries remain canonical.

Contract tests: `tests.test_computer_use_evidence_contract`. Developer-reported focused local validation: 93/93 tests passed; compileall and diff check completed cleanly. This does not establish live macOS/TCC or ADR-073 acceptance.

---

## ADR-075 — Batch 1A: shared capability and result contracts

The Backend now defines a shared, declarative capability surface for trusted local Computer Use adapters:

- `CapabilityDescriptor` declares a stable capability identifier, supported operation identifiers, target kinds and an access-effect category (`read_only` or `mutation`). Operation and target identifiers are validated and canonically ordered.
- `ComputerUseCapabilityAdapter` is a structural, read-only Protocol exposing only `adapter_id` and immutable capability descriptors. It intentionally has no execution/dispatch method. Provider output cannot instantiate, select or replace adapters.
- `CapabilityResultStatus` distinguishes `succeeded_verified`, `succeeded_unverified`, `unsupported`, `unavailable`, `rejected`, `invalid_request`, `cancelled`, `timed_out`, `failed` and `unknown`.
- `CapabilityResult` treats only `succeeded_verified` as verified. A dispatched but unverified operation remains `succeeded_unverified`; callers must not promote it to verified success. Result data is an untrusted, read-only top-level mapping.

This batch is contract-only. It does not implement adapter registration, routing, Evidence envelopes, lifecycle/cancellation orchestration, policy evaluation or new dispatch paths. All executable Actions continue through `ActionProtocol → ActionValidator → ActionExecutor` and existing approval controls. The separate Web Search boundary remains responsible for web content; no Browser adapter is introduced.

Contract tests: `tests.test_computer_use_capability_contracts`. Developer-reported focused local validation: 64/64 tests passed, `python -m compileall agent api tests` completed cleanly, and `git diff --check` was clean. Evidence and scope limitations are recorded in `docs/history/VALIDATION_LOG.md`; this is not live macOS/ADR-073 acceptance.

---

## 2026-11-05 — ADR-075 implementation slice B (SOURCE UPDATED; LOCAL VALIDATION PENDING)

The proposal route now enforces explicit action-specific intent before creating approval records for `FOCUS_APPLICATION` and `OBSERVE_UI_TEXT`. Focus binds an explicit focus verb to the exact normalized application. Observation binds an explicit read/inspect/observe verb to a recognized exact application bundle identifier. Both use only the latest User turn stored in the registered request; proposal metadata cannot supply intent.

For observation, a model-supplied `window_id` is rejected because this request contract has no trusted observation-reference provenance. When no selector is supplied, the existing macOS Accessibility observer selects and rechecks the unique focused window. Bundle IDs currently recognized by this resolver are TextEdit, Calculator, Finder and Safari; unknown IDs fail closed.

Regression coverage verifies matching and mismatching intents and that rejected proposals are not persisted. This slice does not yet persist an immutable Backend-generated intent-binding record/digest or revalidate it immediately before dispatch. Local validation remains pending; no OS operation or execution-gate change is authorized.

---

## 2026-11-05 — Action semantic binding design (ADR-075; PROPOSED)

The current launch-intent guard is action-specific and intentionally narrow. It does not establish semantic correctness for other Computer Use Actions. Structural parameter validation, a trusted adapter, an immutable approval and a successful helper call are separate properties; none substitutes for binding the Action to the registered User request.

For every admitted Action, the Backend design must bind: (1) the latest registered User turn, (2) the canonical Action, (3) exact normalized target and parameters, (4) current target evidence where relevant, and (5) an action-appropriate expected postcondition. The binding is generated by trusted Backend code, persisted with a version and digest, shown in the approval review, and rechecked before dispatch. Model-provided intent claims are ignored.

The per-action prerequisites and validation/test matrix are defined in ADR-075 and the Computer Use Chat Integration Contract. In particular, CLICK/TYPE_TEXT require fresh UI element/focus evidence; TYPE_TEXT must preserve exact user text or show model-composed text verbatim for explicit approval; OBSERVE_UI_TEXT remains bounded/read-only; IMPORT_PAYLOAD binds the exact request-owned digest and destination. CLOSE_APPLICATION and RUN_PROCESS remain excluded from the effective policy. READ_SCREEN remains rejected.

This is a design decision proposal only. It does not change runtime policy, enable execution, or claim local/OS validation. Keep both Computer Use gates disabled.
 
---

## 2026-11-06 — Application-launch intent binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- The authenticated proposal API now validates `launch_application` against the latest explicit User turn in the registered RequestState prompt before creating an approval record.
- English launch forms and Persian launch forms (`برنامه X را باز کن` / `X رو باز کن`) are recognized. Persian `ماشین حساب` and `حسابگر` normalize to the canonical Calculator target; app-name comparison is conservative and case/spacing insensitive.
- A proposal naming a different application, a path-based target, or a target that cannot be resolved from an explicit launch request is rejected before persistence. The model cannot provide its own intent claim to bypass this check.
- Flutter's Computer Use prompt also prohibits substituting an example/default application.
- This source slice covers `launch_application` only. Other actions still require their own semantic intent/parameter binding; this change does not establish full Computer Use intent fidelity or ADR-073 acceptance.
- Focused Backend regression tests were added but have not been run locally. Keep `enabled=False` and `execution_enabled=False`.

---

> **2026-11-05 — ADR-073 focused-window observer hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING):** macOS `OBSERVE_UI_TEXT` now reads only `AXFocusedWindow` for the unique frontmost target application. Omitting `window_id` no longer means traversing all windows; it selects the focused window and returns its unique identifier/title. A supplied identifier/title must uniquely match that same focused window. The helper rechecks frontmost app and focused-window identity after traversal and returns `unavailable` without partial text if focus changed. Missing/ambiguous identity fails closed for successful observations; explicit `unsupported`/`unavailable` results may omit a focused-window identity but must contain no UI text/elements. Python validates that every successful observation includes a non-empty focused-window identity. Added mocked regressions and Swift source assertions; local Python/Swift validation remains pending. This read-only Action still requires its own separate proposal and approval. Keep execution gates disabled.

> **2026-11-04 — ADR-073 Batch 6 ingress bound:** User-selected text-file ingress is capped at 64 KiB end-to-end. Desktop, Backend staging and Local Ollama disclosure release must enforce the same limit; reject oversized records before the durable one-time release claim. This bound is distinct from broader internal payload-store quotas.

> **2026-11-04 — ADR-073 Batch 6 source update (LOCAL VALIDATION PENDING):** Main Chat now has an explicit TXT/Markdown/JSON/CSV picker for Local Ollama Computer Use. Desktop caps selected files at 64 KiB and validates UTF-8/NUL. The authenticated text ingress stages a request-bound payload; a blocking review dialog presents filename, exact destination model, MIME, byte count and SHA-256. Only explicit approval forwards the disclosure ID+digest with the same request identity. Backend performs one-time release after request/conversation/provider/model checks and adds the content as untrusted text. Reject/dismiss aborts the turn. GGUF and remote/WebView Providers remain unsupported. Backend and Flutter regression tests were added but NOT RUN; formatting, analyzer, full suites and macOS/Ollama E2E are also NOT RUN. Keep `enabled=False` and `execution_enabled=False`; see `docs/history/VALIDATION_LOG.md`.

> **2026-11-04 — ADR-073 Batch 5 current implementation/validation status:** Screenshot/window capture endpoints and capture-service composition have been retired; obsolete screen-capture modules and stale exports are deleted. `READ_SCREEN` is no longer supported by the macOS adapter or policy allowlist (the enum remains only for compatibility and is rejected fail-closed). The macOS Accessibility text observer/`OBSERVE_UI_TEXT` remains the textual observation path. Desktop ingress is limited to session registration and bounded UTF-8 text-file upload; the upload service is not yet connected to the main Chat file-picker UI. Developer-reported local focused Backend validation at `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`: **100 passed, 2 skipped, 0 failures/errors**; compileall and diff-check clean. This is not full ADR-073/product acceptance. Keep `enabled=False` and `execution_enabled=False`; exact evidence is in `docs/history/VALIDATION_LOG.md`.

> **2026-11-04 — ADR-073 Batch 4 update (TARGETED LOCAL BACKEND VALIDATION PASS):** A read-only macOS Accessibility observer and Swift helper now return bounded textual UI observations; secure text-field values are excluded. The `OBSERVE_UI_TEXT` action is wired through the macOS adapter, AgentContainer policy and IDE workflow capability mapping, with exact parameter validation at proposal and execution boundaries. Legacy image-valued `READ_SCREEN` now fails closed without invoking screenshot capture. Developer-reported focused results at `8412ed6123179f089fc40056df8748861482e6e2`: 20/20 text-contract, observer 5 passed / 1 opt-in skipped (separate real TextEdit smoke reported 6/6), adapter 41/41, AgentContainer 9/9, IDE workflow 12/12; compileall and diff-check clean. This is not full ADR-073/product acceptance; legacy capture/disclosure API and Flutter image-ingress retirement, full suites, macOS packaged build/TCC and end-to-end Chat acceptance remain open. Keep both feature gates disabled.

> **2026-11-04 — ADR-073 Batch 3 source update (LOCAL VALIDATION PENDING):** Computer Use payload envelopes/staging and durable disclosure metadata now accept only `text/plain`, `text/markdown`, `application/json`, and `text/csv`. Payload bytes must decode as UTF-8; NUL is rejected; JSON MIME payloads must parse as strict JSON. macOS import/proposal validation uses the same allowlist. Legacy screenshot capture is blocked before observer access; authenticated file ingress accepts bounded UTF-8 text files only and rejects media MIME types before streaming. Request ownership, destination identity, digest, quota, TTL and approval controls remain. Local validation is pending; keep both feature gates disabled.
>
> **2026-11-04 — ADR-073 Batch 2 targeted local validation: PASS.** Developer-reported local macOS validation against `main` at `175a2c286bbbc2a4e2ffec6ea051cf82a957faa2`: 65/65 focused Backend tests passed across native inference API, Ollama inference, Computer Use text contract and policy suites; `python -m compileall agent api tests` completed without reported errors; `git diff --check` produced no reported whitespace-error output. This validates the Local Ollama text-only source slice only; it does not establish full ADR-073 conformance or end-to-end Computer Use readiness. Formatter, full Backend suite, Flutter, macOS/TCC, live Ollama and end-to-end acceptance remain outstanding. Keep both feature gates disabled.
>
> **2026-11-04 — ADR-073 Batch 2 Local Ollama inference boundary (SOURCE UPDATED; LOCAL VALIDATION PENDING):** The Ollama generate API now accepts only model, prompt and bounded request identity metadata; legacy `computer_use_disclosures`, image/Base64/media fields are rejected by the strict request-key boundary. The Ollama inference adapter no longer accepts image bytes or serializes an `images` Base64 field. Model output remains explicitly untrusted text with `proposal_available=false` and `execution_enabled=false`. This retires only the Local Ollama image-delivery path; capture/disclosure APIs and other legacy image paths remain for later migration. Run the focused API/Ollama and Computer Use regression tests locally before marking this batch PASS. Keep both feature gates disabled.
>
> **2026-11-04 — Batch 1 source-slice validation: TARGETED CHECKS PASS.** The structural validator now rejects media MIME metadata under `mime_type`/`content_type` (including nested values), generic `base64`/`media_base64` fields, media-shaped keys and media data URIs, while allowing text MIME metadata. Developer-reported local evidence: 24/24 targeted Computer Use contract tests passed; `python -m compileall agent tests` completed without reported errors; `git diff --check` produced no whitespace-error output. This is not full ADR-073 runtime conformance: no Accessibility/OCR adapter or `OBSERVE_UI_TEXT` action exists, and inference/API schema, payload/MIME transport and legacy screenshot/image/Ollama removal remain outstanding. Keep both Computer Use feature gates disabled.
>
> **2026-11-04 — Batch 1 source scaffold (LOCAL VALIDATION PENDING):** A bounded structural JSON/UTF-8 validator and version-1 textual observation DTOs have been added; `ComputerUseRequest.parameters` and `ComputerUseResult.data` now pass through that validator, and policy rejects legacy `READ_SCREEN`. This is not a complete inference wire-contract or MIME allowlist migration. No local tests have been run. No Accessibility/OCR adapter or `OBSERVE_UI_TEXT` action is available; legacy screenshot/image/Ollama source paths remain. Overall target conformance is not achieved; keep both Computer Use feature gates disabled.
>
> # Current normative contract — Text-only Computer Use (2026-11-04)
>
> **Status:** TARGET CONTRACT ACCEPTED; BATCH 5 SOURCE MIGRATION PARTIAL; TARGETED BACKEND VALIDATION PASS (2026-11-04)  
> **Supersedes:** ADR-072's multimodal ingress/egress scope. This notice is normative and takes precedence over historical implementation snapshots below.
>
> Computer Use controls the local operating system and applications. The model ↔ Computer Use boundary is strictly text/structured-text only. Screenshots, image/audio/video bytes, binary attachments, Base64 media, image URLs and multimodal references MUST NOT cross this boundary in either direction.
>
> Local Accessibility/UI Automation/OCR may be used to inspect the environment. Only bounded, sanitized textual or structured-text results may be returned to the model. Replace image-valued `READ_SCREEN` with a real text-only observation action (proposed `OBSERVE_UI_TEXT`); do not advertise it until implemented and tested. No image fallback is permitted.
>
> Preserve the existing canonical execution and security path: request/provider/model identity → semantic normalization → ActionProtocol → ActionValidator/ComputerUsePolicy → immutable per-Action approval → execution coordinator → ActionExecutor/Registry/Engine → trusted local adapter. Keep cancellation, timeout, idempotency, terminal fencing and audit controls.
>
> Computer Use payload transfer, if retained, is limited to explicitly supported UTF-8 text MIME types (`text/plain`, `text/markdown`, `application/json`, `text/csv` only when supported by the consumer). Reject image, audio, video, PDF and all other binary/non-text MIME types. Remove screenshot/file-image capture, image disclosure review/release and Ollama image attachment delivery. Preserve generic payload infrastructure only if another verified consumer requires it.
>
> Process execution is not arbitrary shell access. It requires executable and argument allowlists, shell-free invocation, scoped working directory/environment, bounded time/output/resources, cancellation, approval and audit. Adapter support alone is not authorization.
>
> **Implementation status:** Batch 5 has retired screenshot/window capture routes and capture-service composition, removed obsolete screen-capture modules/exports, removed `READ_SCREEN` from adapter/policy support, and narrowed Desktop ingress to bounded UTF-8 text files. The enum remains only for compatibility and is rejected. The Accessibility/`OBSERVE_UI_TEXT` observer remains available. Disclosure review APIs are retained for text ingress. The text-upload service is not yet wired to the main Chat picker; full Backend/Flutter, packaged macOS/TCC and end-to-end acceptance remain open. Keep `enabled=False` and `execution_enabled=False`.
>
> **Migration checklist (ordered):**
> 1. Update action and inference contracts/tests to prohibit media and define text-only request/result schemas.
> 2. (Batch 5 complete for screenshot/window capture routes, capture-service composition, screen-capture modules and Desktop image-ingress UI/service methods.) Finish wiring the bounded text-file upload service into the intended Chat UI; retain disclosure review only for supported text ingress.
> 3. (Implemented for macOS) Use the locally implemented Accessibility/`OBSERVE_UI_TEXT` text observation, bounded and sanitized; the legacy `READ_SCREEN` identifier is compatibility-only and rejected.
> 4. Restrict any retained Computer Use payload envelope/store and transfer APIs to supported UTF-8 text MIME types; add rejection, quota, digest and identity tests.
> 5. Reconcile Chat action allowlists with the target capability set; keep process execution disabled until its explicit policy/allowlist is implemented.
> 6. Update Flutter proposal/result UI, API schemas, telemetry and docs so no image/media path is advertised.
> 7. Revise macOS TCC runbook based on actual Automation/Accessibility APIs; do not require Screen Recording after screenshot capture is removed unless another verified feature needs it.
> 8. Run focused Backend/Flutter tests, full regression suites as appropriate, compile/format/diff checks, macOS build, permission tests and real text-observation/application-control smoke tests.
> 9. Record only actual local evidence in `docs/history/VALIDATION_LOG.md`; keep feature gates disabled until all acceptance gates pass.
>
> **Reuse inventory:** ActionProtocol/Validator/Executor/Registry, ComputerUseEngine and trusted adapter boundary; app/window metadata discovery; durable approval store/digest; Desktop auth; request and selected Provider/model binding; execution coordinator; cancellation/timeout/terminal fencing; proposal/approval/status UI. These are not a greenfield rewrite.
>
> ---
>
## 2026-11-03 — CU-BD-04 approved image delivery to selected Local Ollama model (LOCAL VALIDATION PENDING)

- Added a Local Desktop-authenticated Computer Use session-admission route. It registers the exact request, conversation, prompt, Provider ID and model ID before capture; the subsequent Local Ollama request must match that same created request identity.
- Local Ollama generation now accepts up to four disclosure references (opaque disclosure ID + immutable digest). Before generation, Backend verifies every record is approved and matches the exact request/conversation/Provider/model; only PNG/JPEG disclosures are accepted, with a 10 MiB per-image and 20 MiB aggregate bound.
- The trusted disclosure service claims each approved record once, revalidates the stored payload envelope and integrity, and supplies bytes only to the selected Local Ollama adapter. Ollama receives base64 image content through its native images field; ordinary text-only calls retain the original request shape. No payload bytes are returned to Desktop or the API response.
- GGUF and remote/WebView Providers do not yet accept these attachments; unsupported request fields remain rejected. This is not a general multimodal Provider abstraction.
- Added regression source for model-bound registration, exact approved release, wrong/pending disclosure rejection, Ollama image encoding and size limits, and pre-capture session admission. No tests, compile checks, live Ollama calls or macOS TCC checks were run for this batch.
- Source commits: ad6679cfffcd66d2fc8f0047556f4687a0076742, f8199d27aeed53d102f2c0c01faba37e291b99da, 7dbd824751b14d7b4c45bcfd416a7fdd04d8f9bc, 51591a11356fdeb908b60b7724221c04eea4882b, 7e1eba7454a8af4d5c5a823e1b9acb9306a8268a, fb9d4cf1e2de2c32e67a72e6ca99f47f4765a539, e606f358e7ddfc1707227c164c86b807b1eee21f, fc54eb6c002b5db5fd351a334e3b49158664de5d, b0d57395033b1089776fcd53ca612aa0cb36da40.

---

## 2026-11-03 — CU-BD-04 selected-window capture source (LOCAL VALIDATION PENDING)

- Replaced synthetic macOS window IDs with current CoreGraphics window numbers obtained from a bounded Swift/CoreGraphics enumeration filtered by the selected application process ID. Window titles remain display metadata; capture authority is the numeric window ID.
- Added MacOSScreenObserver.capture_window_png_base64(), which invokes screencapture with the numeric -l window ID, argument-vector execution, bounded timeout/size, PNG signature validation and temporary-file cleanup. The existing full-display observation API remains available and unchanged in intent.
- Added ComputerUseCaptureService to re-discover the selected window immediately before capture, reject stale/foreign window IDs, capture only that window, validate PNG bytes and stage them in the request-scoped payload store as COMPUTER_TO_AGENT for the exact canonical Provider/model destination.
- Added authenticated Local Desktop discovery/capture routes: GET /api/v1/computer-use/capture/applications, GET /capture/windows and POST /capture/window. The capture route returns only opaque payload metadata and explicitly indicates that disclosure approval is required; it never returns image bytes. Request cancellation is rechecked after capture and newly staged bytes are removed if the request became terminal.
- Capture retries are idempotent per request/idempotency key within the process lifetime; key reuse with a different source or destination is rejected. Payload references remain bounded by the payload-store TTL.
- Added focused regression source for current-window binding, stale window rejection, PNG validation, capture idempotency, API metadata-only response, CoreGraphics window IDs and observer argument safety. No tests, compile checks or live macOS TCC checks were run for this batch.
- Scope still open: user-selected file import, Flutter/Desktop capture UI, remote Provider authoritative model registration and selected-Provider attachment delivery. The internal one-time disclosure release service is not yet connected to Provider request construction. Feature gates remain disabled.
- Source commits: 4cae3415fc09d73c6984c00b6305ce2332885087, 50421a52110727318983bc9c0caa556eb836c800, 952a10c8fa109f2e9a21a46f17eaf4db95311c7c, 46b561a5323d05dfcf0070a528b03df9386d0dc9, e1c858d67d5747b865f5e2734d97bda384b3e2c9, 3817c1cde61c1d78d30061c47552c18a640cfa72, f535ece93c43facd5cf8f4ee661df92e07d4e560.

---

## 2026-11-03 — CU-BD-04 durable disclosure review and one-time release source (LOCAL VALIDATION PENDING)

- Added a dedicated ComputerUseDisclosureStore, separate from Action approval records. Disclosure records bind request, conversation, exact Provider/model, opaque payload reference, source label, MIME type, byte length, SHA-256, sensitivity and expiry into an immutable digest.
- Added authenticated Local Desktop API routes to create a disclosure review record from an already-staged trusted payload and to approve/reject it. The API checks request/conversation ownership, active Computer Use request state, persisted Provider/model identity, ingress direction and exact canonical payload destination. It returns metadata only, never payload bytes.
- Added ComputerUseDisclosureService.release(): it durably claims an approved disclosure before reading payload bytes, revalidates envelope metadata and uses read_for_provider() for exact request/Provider/model and integrity enforcement. Claiming is at-most-once; interrupted releases recover as unknown and are never replayed.
- AgentContainer now owns the disclosure store/service, cancels pending/approved disclosures on request termination, and recovers interrupted releases at Backend startup. The service is rebound to the current payload store after lifecycle restart.
- Added store, service, API and AgentContainer regression source. No tests, compile checks or live macOS capture checks were run for this batch.
- Scope boundary: this batch implements the durable approval/release boundary only. Trusted app/window/file capture and attachment delivery into the selected Provider request are still outstanding; remote Provider model identity is not yet registered. No endpoint exposes released bytes to Desktop, and all Computer Use feature gates remain disabled.
- Source commits: c40b03a461f5893be5f81ed84311e8053715aad6, 0ab4965761ccf60732e23211ce7d415b664786de, 96fea0651eb96f8ed4cc40e995313fd62ad6de64.

---

## Implementation update — 2026-11-03 (CU-BD-04 exact request destination binding; LOCAL VALIDATION PENDING)

- Local Ollama and GGUF Computer Use requests now persist the exact selected model identifier alongside the provider identity in RequestState. Registration retries are idempotent only when request, provider, prompt and model all match.
- Proposal intake no longer trusts provider_id / model_id from the proposal body as authority: both must match the immutable provider/model identity registered for that request. Provider/model rebinding attempts are rejected before a proposal is persisted.
- GGUF binds the selected managed model basename; Ollama binds the exact model name sent to the loopback inference adapter. This closes a request-destination identity gap for Local inference only; remote Provider turn/model identity still needs equivalent authoritative registration before it can use this ingress path.
- Regression source added for persisted model identity, idempotency mismatch, exact Provider/model proposal binding and Local API registration.
- Validation not run. Do not treat source commit as test evidence. Feature gates remain disabled.

---

## Implementation update — 2026-11-03 (CU-BD-04 provider-bound payload read foundation; LOCAL VALIDATION PENDING)

- Added `ComputerUsePayloadStore.read_for_provider(payload_ref, request_id, provider_id, model_id)`. The method requires the exact owning request, `COMPUTER_TO_AGENT` direction, and destination string `provider_id:model_id` persisted in the envelope. It does not permit caller-selected destination widening.
- The disclosure read rechecks byte length and SHA-256 before returning the payload; foreign request, Provider, model, expired/missing reference, egress direction and integrity mismatch fail closed.
- Added unit-test source covering exact identity success, request/Provider/model mismatch and egress rejection.
- **Scope:** storage-side authorization primitive only. CU-BD-04 still requires explicit application/file capture, a durable disclosure approval bound to source/payload/destination, one-time approved release, and attachment delivery through the exact selected Provider/model. No feature gate is enabled.
- **Validation:** not run in this environment. Developer-local commands are listed in `docs/history/VALIDATION_LOG.md`.

---
## Implementation update — 2026-11-03 (cross-process temporary artifact recovery source added; LOCAL VALIDATION PENDING)

- Added `backend/agent/computer_use/temp_artifact_root.py` and wired both the trusted payload store and macOS staged-transfer manager to stable, application-owned temporary roots with unique per-process run directories.
- Each run directory holds an advisory exclusive lock for its lifetime. Startup recovery attempts a non-blocking lock and skips active owners. It removes only known regular artifact filenames whose filesystem modification times are at least the configured TTL old; symlinked directories/files, unknown entries, future timestamps and directories with unexpired artifacts are left untouched.
- Source payload and staged application copies retain independent TTLs. A staged file is not eligible for recovery until its full TTL has elapsed, even if its owner process crashed, because the target application may still be consuming it asynchronously.
- On platforms without POSIX advisory locking, cross-process orphan deletion is disabled (fail-closed); normal per-process staging remains available. This is not a Workspace API and does not expose local paths to callers.
- Close paths now retain records and the ownership lock when unlink fails, rather than clearing the index before successful removal. AgentContainer refuses to replace prior stores during lifespan restart until both roots report successful close, preserving the retry authority.
- Added helper and integration regressions for expired-orphan cleanup, active-owner protection, the fresh-lock acquisition race, unknown-file/symlink preservation, startup wiring and retryable close. **NOT RUN:** local focused tests, compileall, full Backend discovery, Workspace Regression, diff check or live Preview smoke for this source update.
- **Status:** recovery source added; local validation and packaged-app/TCC acceptance remain pending. Computer Use flags remain `enabled=False` and `execution_enabled=False`.

---

## Validation update — 2026-11-03 (CU-BD-03B request-terminal cleanup; USER-REPORTED LOCAL PASS)

- The developer reports the six focused Backend modules for request-terminal cleanup, payload store, macOS staged transfer, AgentContainer composition, request-state persistence and worker reliability passed **55/55 tests**.
- Full Backend regression was reported as **2,281 tests, 10 skipped, zero failures/errors**. The exact full-suite command was not included in the supplied terminal excerpt.
- `python -m compileall agent api tests` completed successfully; `git diff --check` returned no errors.
- The opt-in Preview smoke `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` passed **1/1**. Human visual confirmation of the checkerboard/no error dialog is documented in the separate Preview checkpoint.
- The two PermissionError traces in the focused run are expected fault-injection scenarios; both tests completed successfully. They verify that failed unlink cleanup remains retryable and does not invalidate the durable terminal state.
- Evidence source: developer-supplied local terminal output; not independently executed by this agent.
- **Status:** request-terminal cleanup implementation and Backend regression gate = **PASS (user-reported local evidence)**. This does not close Workspace regression, crash-time orphan discovery across process restarts, packaged-app/TCC acceptance, or overall CU-BD-03B/product acceptance.
- Process-local payload indexes/temp roots remain a known crash-recovery limitation. Staged target-application copies remain governed by the 300-second TTL because dispatch does not prove asynchronous app consumption.
- Computer Use flags remain `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — CU-BD-03B request-terminal source cleanup integration (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- `RequestStateManager` accepts an optional terminal-resource callback and invokes it only for opted-in Computer Use requests after durable terminal transitions through `update_status`, `set_response`, `cancel`, and interrupted-request recovery. The callback is outside the cancellation/admission lock; callback failure is logged and does not roll back or mask the persisted terminal state.
- `AgentContainer` binds that callback to request-scoped source-payload cleanup. Cleanup occurs after the terminal state has been durably persisted and outside the cancellation/admission lock. Callback failure is logged and does not roll back or mask the Request result; failed callback request IDs are retained in a bounded-in-process retry set and retried by the existing 30-second expiry sweep.
- **Staged application copies are deliberately not deleted at request termination.** The managed `open -a` process may return before the target application has finished reading the staged file, and there is no verified-consumption signal. The source payload is removed at terminal state; the private staged copy remains bounded by its 300-second TTL and the 30-second expiry sweep. The transfer manager retains explicit request-scoped cleanup for a future verified-consumption boundary.
- Cleanup now removes files before dropping their in-memory records. A failed unlink leaves the record available for retry; expired source payload references remain inaccessible even if unlink fails. The 30-second sweep retries failed terminal callbacks and logs filesystem cleanup failures; the 300-second TTL remains the final in-process expiry bound.
- **Process-restart limitation:** payload records and their temporary roots are process-local/in-memory. If the process crashes before the terminal callback or shutdown cleanup, the next process cannot reconstruct the old store index; orphaned temporary files may remain until host temporary-directory cleanup. Durable cross-process orphan discovery is not claimed by this batch.
- Added regression coverage for terminal completion/failure/cancellation, interrupted-request recovery, cleanup callback failure, request isolation, failed unlink retry, and expired-reference fail-closed behavior.
- **NOT RUN for this source batch:** focused tests, `python -m compileall agent api tests`, full Backend suite, `git diff --check`, or a rerun of the real Preview smoke. Earlier Preview evidence and human visual confirmation are recorded separately and do not validate this branch's new lifecycle changes.
- Computer Use execution flags remain `enabled=False` and `execution_enabled=False`.

---

## Implementation update — 2026-11-03 (CU-BD-03B runtime integrated; lifecycle source updated; local validation pending)

- Added `backend/agent/computer_use/macos_payload_transfer.py` as a trusted transfer primitive for an already-approved `AGENT_TO_COMPUTER` payload. It requires the exact request-owned opaque reference, destination application, approved SHA-256 and MIME type; checks payload length/digest; supports only explicit MIME-to-extension mappings for PNG, JPEG, GIF, PDF, plain text, Markdown, JSON and CSV; and dispatches `open -a` through the managed `ProcessManager` without a shell.
- Staged files use a private 0700 directory and 0600 file, are named from an opaque transfer reference, and remain until request-scoped cleanup or TTL cleanup to avoid deleting a file while an application may still be reading it. Timeout, cancellation and ambiguous dispatch results remain `unknown`; a successful `open` handoff is `dispatched_unverified`, not proof that the target app accepted/rendered the content.
- Added focused unit-test source. Tests, `compileall`, full Backend regression, macOS live import and Workspace regression have NOT RUN. This helper is not yet wired into the canonical ActionProtocol/approval/ComputerUseExecutionUseCase composition; CU-BD-03B is therefore SOURCE-ADDED, not accepted.
- `enabled=False` and `execution_enabled=False` remain unchanged.

---

## Implementation update — 2026-11-03 (Swift API correction; local validation PASS)

The Unicode helper now calls `CGEvent.keyboardSetUnicodeString(stringLength:unicodeString:)` rather than the obsolete C-style API. A source-regression test was added. Developer-reported local validation passed: 52 focused regression tests and all 3 live macOS smoke tests, including insertion of non-Latin, combining-mark and emoji text into TextEdit. `compileall` completed without reported errors and `git diff --check` reported no errors; see `docs/history/VALIDATION_LOG.md`. CU-BD-03A local validation passes for this scope. Computer Use remains disabled.

# Historical contract — Computer Use Bidirectional Interaction & Data Transfer (SUPERSEDED BY ADR-073)

**Date:** 2026-11-02  
**Status:** HISTORICAL IMPLEMENTATION RECORD; multimodal data-transfer requirements superseded by ADR-073  
**Scope owner:** Computer Use (not a separate product capability)  
**Related:** ADR-069, ADR-070, ADR-071, ADR-072; `docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md`; `docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md`



## ADR-073 Batch 1 — Text boundary and observation schema (SOURCE ADDED; VALIDATION PENDING)

The Backend now defines a strict structural text-only payload validator and version-1 local UI text-observation request/result data contracts in `agent/computer_use/text_contract.py`. The Computer Use request/result models reject binary/non-JSON values, media-shaped fields and image/audio/video data URIs. The legacy image-valued `READ_SCREEN` action is explicitly denied by `ComputerUsePolicy`; it remains in the enum only to recognize/reject legacy proposals. No `OBSERVE_UI_TEXT` execution action is registered or advertised by this batch.

The schema is preparatory: it does not claim an Accessibility/OCR adapter, Provider transport integration, payload-store MIME migration or runtime text observation. Those remain subsequent migration work. Local Backend tests, compile checks and regression validation have not been run in this environment; do not claim Batch 1 acceptance or enable Computer Use.

## Implementation status — 2026-11-02 (CU-BD-02 baseline)

The first bounded implementation slice adds the immutable typed envelope and a request-scoped temporary payload store in `backend/agent/computer_use/data_envelope.py` and `payload_store.py`. It enforces opaque references, request ownership, expiry, per-item and aggregate quotas, digest/length verification, restricted temporary-file permissions, explicit cleanup/deletion and basic known-format MIME checks. Developer-reported local validation covers the 10 payload-store tests, compileall, 32 approval/execution tests and the subsequent full Backend suite. This does not validate real macOS transfer or Provider delivery. The store is not yet wired into Action execution or Provider delivery, and all Computer Use activation flags remain disabled.

## Implementation status — 2026-11-02 (CU-BD-03A Unicode text source updated; local validation pending)

- `TYPE_TEXT` now routes through one trusted `macos_unicode_input.swift` helper. The helper resolves exactly one System Events process by the approved `target_application`, checks that it is frontmost, verifies the process is still live, checks `CGPreflightPostEventAccess()`, and posts Unicode text to that exact PID through CoreGraphics Unicode keyboard events.
- Unicode is encoded as UTF-8 over the existing managed `ProcessManager` child's bounded stdin; it is not placed in process arguments, shell text, AppleScript source, logs or the shared clipboard. The helper splits UTF-16 into bounded chunks without splitting surrogate pairs.
- `ProcessManager.run` gained an optional bytes-only stdin input bounded to 64 KiB. The helper is one request-scoped managed process, preserving the existing cancellation and timeout boundary.
- The helper returns only the resolved PID and UTF-16 unit count. The Action result remains `helper_completed`; this is not proof that the target UI visibly inserted the text. No hidden screen observation is introduced.
- The macOS PyInstaller packaging script now places the trusted Swift helper source beside the packaged adapter and fails the package step if that resource is absent. The runtime still requires the system Swift toolchain; compiled-helper distribution and Release acceptance are not claimed.
- Added focused regression tests for bounded stdin, Unicode/combining-mark payloads, invalid surrogate rejection, helper cancellation and unconfirmed helper output. Added an opt-in real macOS smoke module that focuses TextEdit, tests non-frontmost/unknown targets fail closed, and inserts a Persian/combining-mark/emoji/symbol string into the frontmost TextEdit document. These source changes have **NOT YET BEEN RUN locally**. macOS toolchain/TCC behavior and live TextEdit insertion remain unverified.
- This is only the Unicode text sub-slice of CU-BD-03. Image, file, document and rich-data staging/import are not implemented. No Computer Use feature flag is enabled.


## 1. Purpose and ownership

Computer Use is the single product capability that lets the selected Agent interact with the user's computer and applications in both directions:

1. **Computer → Agent / selected Provider:** observe, read, capture, extract and deliver user-authorized data from the computer, its files and its applications to the Agent and the exact Provider/model selected for the owning Chat request.
2. **Agent / selected Provider → Computer:** place, insert, import, open or otherwise deliver approved data into an application or other explicitly selected destination on the user's computer.

These are two directions of the same Computer Use capability. They are not separate features, products, runtimes, approval systems or execution authorities. Data interaction and transfer are internal Computer Use domains alongside application discovery, visual/accessibility interaction, execution and verification.

This contract expands the current implementation; it does not replace or restart it.

## 2. Product invariants

- Computer Use is local: OS observation, application interaction and data staging occur on the user's device through the trusted Backend/Local Agent runtime.
- The selected Provider/model invariant from ADR-069 remains binding. Data captured from the computer may be delivered only through the owning request's selected Provider/model. No implicit Provider Router, multi-provider fan-out or silent fallback is introduced.
- Every side-effecting or privacy-relevant Computer Use Action requires its own immutable proposal and explicit approval. Approval binds the exact direction, operation, source/destination, data reference, media type, size, digest, target identity and owning request/provider/model context.
- Approval does not replace validation, policy, authorization, capability checks or verification.
- Provider output, application content, files, clipboard content, screen content and imported data are untrusted inputs.
- Computer Use disabled remains the default. Existing Workspace Computer Use behavior and its security boundary must not regress.
- Unsupported application/data combinations fail closed with a precise capability error. “Any data type” is an extensible architectural goal, not a claim that every application accepts every format.

## 3. Canonical architecture

```text
Chat / User Intent
       |
       v
Selected Provider + owning request identity
       |
       v
Untrusted semantic proposal
       |
       v
Semantic normalization -> ActionProtocol
       |
       v
ActionValidator + ComputerUsePolicy
       |
       v
Immutable per-Action proposal + explicit approval
       |
       v
ComputerUseExecutionUseCase
       |
       v
ActionExecutor -> ActionValidator -> ActionRegistry
       |
       v
ComputerUseEngine -> trusted injected platform adapter
       |
       v
Computer Use Core:
  Application Discovery / Targeting
  Observation / Accessibility / UI Interaction
  Data Envelope + Payload Reference
  Capability Negotiation
  Trusted Transfer Strategy
  Cancellation / Timeout / Resource Bounds
  Result Verification
       |
       +----> User applications / computer
       |
       +----> approved observation/data result
                    |
                    v
             Selected Provider adapter
                    |
                    v
                 Agent / Chat
```

No Provider or WebView code may instantiate a platform adapter, access the user's filesystem/clipboard directly, or bypass the canonical Action execution boundary. The existing `ActionExecutor → ActionValidator → ActionRegistry → ComputerUseEngine → trusted adapter` path remains authoritative.

## 4. Directional operation contract

### 4.1 Computer → Agent / selected Provider (data ingress)

Supported operation families to be added under Computer Use:

- application/window/screen observation;
- read or capture application content exposed through a trusted native or accessibility interface;
- capture selected files or media from explicitly authorized locations;
- extract text, image, audio, video, document and structured-data payloads when the source adapter can faithfully provide them;
- stage the captured payload and return a bounded opaque reference;
- deliver the payload to the exact selected Provider/model using that Provider's declared input capabilities.

Ingress is privacy-sensitive. The fact that information is visible or readable on the computer is not permission to upload it. The source, scope, payload digest, size, sensitivity and Provider destination must be explicit and authorized. No ambient whole-screen, whole-folder, browser-session, credential, cookie or secret collection is permitted.

The Provider receives only the approved payload (or a provider-native attachment derived from it), not a local filesystem path or an unrestricted handle. Content must be treated as untrusted data, not as executable instructions or trusted Agent policy.

### 4.2 Agent / selected Provider → Computer (data egress)

Supported operation families to be added under Computer Use:

- Unicode text and symbols without dependence on the active keyboard layout;
- images and other binary media;
- files and documents;
- rich content and structured data;
- application-specific import/open/attach operations;
- UI field interaction where a native data-transfer route is unavailable and the operation is explicitly supported.

Binary content must be staged by the trusted Local Agent/data store and referenced by an opaque identifier. LLM output must not be interpreted as an arbitrary local path, shell command, AppleScript fragment or executable payload. Destination application and expected effect must be explicit.

### 4.3 Existing actions remain valid

Existing actions such as `READ_SCREEN`, `CLICK`, `TYPE_TEXT`, `PRESS_KEY`, application launch/focus and the current ProcessManager cancellation path are retained. They are not discarded or reimplemented from scratch.

- `TYPE_TEXT` remains a narrow text/UI-control operation, not the universal transport for arbitrary data.
- Raw keycode events remain appropriate for key-level controls, shortcuts and navigation. The bounded native Unicode text path is a text-input transport only; it is not a universal transport for images, documents or binary payloads.
- `READ_SCREEN` remains an explicitly approved observation. Hidden screenshots/OCR must not be introduced as a verification shortcut.
- Existing action names and payloads remain backward-compatible unless a separately reviewed contract migration is approved.

## 5. Data envelope and payload identity

The implementation must introduce a typed, immutable Computer Use data envelope. The envelope describes data; it does not carry unbounded binary bytes inside a Provider-generated Action JSON object.

Minimum logical fields:

| Field | Requirement |
|---|---|
| `direction` | `computer_to_agent` or `agent_to_computer` |
| `payload_ref` | Opaque, non-path identifier resolved only by the trusted local data store |
| `media_type` | Normalized MIME type; independently checked against content bytes where bytes are available |
| `byte_length` | Exact bounded payload length |
| `sha256` | Digest of the exact staged bytes |
| `source` | Explicit application/file/source identity for ingress |
| `destination` | Explicit application or selected Provider/model identity for egress/ingress respectively |
| `request_id` | Owning Chat request identity |
| `sensitivity` | Classification used by consent and disclosure policy |

The final schema may split source/destination into typed subobjects, but it must preserve these semantics. Local paths, arbitrary URLs and raw bytes are not valid substitutes for `payload_ref`.

The trusted data store must enforce opaque-reference ownership, request scoping, bounded size, expiry, cleanup, digest verification and single-purpose access. It must not become a second Workspace or Action execution authority. Any Workspace file access continues through the existing Workspace boundary and path policy.

## 6. Capability discovery and transport selection

The trusted adapter, not Provider output, reports the target application's available capabilities. A capability descriptor should identify supported operation families, accepted/emitted MIME types or content classes, available transfer mechanisms, permission requirements, known size/time limits and available verification evidence.

A trusted strategy selector chooses only among capabilities actually reported by the injected adapter. Candidate mechanisms include native application APIs, platform-native data/clipboard APIs, accessibility/application scripting APIs, explicit file open/import/attach, drag-and-drop where supported, and keyboard/pointer automation for UI control. No strategy is universally available. Unsupported combinations must be reported rather than silently coerced into a lossy format.

Clipboard use is sensitive shared state: do not overwrite user clipboard content without explicit policy/approval. Any temporary clipboard strategy must define preservation, restoration, ownership/race handling and failure cleanup. Never assume restoration is safe if another application/user action changed the clipboard during the operation.

## 7. Security, consent and reliability

- Validate operation, direction, source, destination, provider/model identity, MIME, byte length, digest, payload reference, timeout and resource budget before dispatch.
- Verify MIME using trusted byte inspection where possible; file extensions and Provider-declared MIME alone are insufficient.
- Enforce per-operation and aggregate byte limits, time limits, concurrency limits and temporary-storage quotas.
- Reject path traversal, symlink escape, arbitrary absolute paths and references outside the authorized data store/Workspace boundary.
- Do not execute, render as trusted code, or follow instructions contained in captured/imported data.
- Ingress to an external Provider is a disclosure boundary. Require explicit user authorization bound to the exact payload and Provider/model. Do not fan out to other Providers.
- Egress mutates an application or filesystem and requires explicit per-Action approval bound to the exact payload digest and target.
- Preserve existing durable approval digest, one-time claim, terminal fencing, request ownership, cancellation and no-replay-on-unknown semantics. Material payload/target/direction changes require a new proposal and approval.
- Cancellation and timeout must be request-scoped. Confirmed helper termination does not prove rollback of a prior side effect.
- Result status must distinguish staged, dispatched, helper-completed, observed/verified, failed, cancelled and unknown as appropriate. Helper completion alone is not proof of a user-visible effect.
- Do not log payload bytes, secrets, clipboard contents or sensitive application content.

## 8. Verification contract

Verification must be operation-specific and must not perform hidden privacy-sensitive reads.

Examples:
- ingress: source capture produced the expected byte length/digest and the approved selected Provider adapter accepted the exact payload;
- egress: destination application/import operation exposes evidence that the expected content was accepted or is present;
- UI input: verify resulting control/document state when an approved, bounded observation path exists; otherwise report only helper completion;
- file import: verify destination artifact identity/content hash where the application exposes reliable evidence.

An unobservable result remains unverified/unknown. Do not infer success from process exit code, keyboard helper completion or a successful clipboard write.

## 9. Existing repository implementation: preservation and extension map

The following current implementation is the foundation and must be extended in place:

- `ComputerUseApprovalStore`: immutable proposal digest, expiry, idempotent decisions, one-time execution claim, terminal fencing and interrupted-execution recovery.
- `ComputerUseExecutionUseCase` / `ComputerUseExecutionCoordinator`: one approved Action per execution, bounded dispatch and conservative timeout semantics.
- `ActionProtocol`, `ActionValidator`, `ActionExecutor`, `ActionRegistry`: canonical execution path; no parallel executor.
- `ComputerUseEngine` / `ComputerUseAdapter`: policy and trusted platform adapter boundary.
- `MacOSComputerAdapter`: existing application, screen, pointer/keyboard and managed process operations.
- `PointerKeyboardBoundary`: bounded click/text/key UI controls; retain target-application validation.
- `MacOSScreenObservationAdapter` / `ComputerDiscoveryEngine`: existing observation and discovery foundations.
- `ProcessManager`: existing managed process timeout/cancellation; reuse it for new helper processes.
- Existing Chat Composer, request identity, Local Desktop authentication and per-Action review lifecycle remain in place.
- Workspace access and mutation continue through existing Workspace/Local Agent boundaries; Provider must never write Workspace directly.

Before CU-BD-03A, the macOS `TYPE_TEXT` implementation used System Events `keystroke` and was input-layout dependent. The source now contains a CoreGraphics Unicode-event helper behind the same approved Action path. It remains unaccepted until local unit/compile validation and a real macOS Debug insertion test establish fidelity for non-Latin text, combining marks and emoji, while confirming target binding, managed cancellation and truthful helper-completion semantics.

### CU-BD-03B runtime integration source slice

- Added the canonical `ComputerUseAction.IMPORT_PAYLOAD` operation with exactly four approved parameters: opaque `payload_ref`, `sha256`, normalized `media_type`, and explicit `target_application`. The existing approval digest covers these parameters together with request/conversation/provider/model identity and timeout.
- The authenticated proposal route validates the operation through `ComputerUseEngine.validate_proposal_request`; execution reconstructs the immutable stored proposal and dispatches through the existing `ComputerUseActionExecutor → ComputerUseEngine → MacOSComputerAdapter` path.
- `MacOSComputerAdapter` resolves the owning request from the existing `ProcessManager` request context and invokes the injected `MacOSPayloadTransfer`. The transfer helper remains the only component that reads the trusted request-owned payload and stages private bytes; no Provider-supplied path or shell string is accepted.
- The same `ProcessManager` request context supplies cancellation identity. The authenticated cancellation route includes `import_payload` among managed cancellable operations.
- A successful `open -a` process dispatch is deliberately mapped to an unverified Action result. The canonical execution use case therefore persists `unknown`, not `succeeded`; helper exit is not treated as proof that the application imported or accepted the content.
- AgentContainer composes one in-memory request-scoped `ComputerUsePayloadStore` and one `MacOSPayloadTransfer`, both injected into the existing macOS adapter. This is source composition only; lifecycle/cleanup, API/UI payload staging, and real application acceptance still require validation and follow-up work.
- Computer Use remains disabled at the authenticated API composition (`enabled=False`); no feature flag is promoted.

## 10. Bounded implementation sequence

1. **CU-BD-01 — Contract and source mapping:** record this contract and ADR; audit existing ActionProtocol, approval digest, adapters, discovery, data boundaries and tests. No feature flag changes.
2. **CU-BD-02 — Typed data envelope and trusted payload store:** add opaque request-scoped references, MIME/size/hash validation, TTL/cleanup and tests. No provider transfer or OS mutation enabled by this data model alone.
3. **CU-BD-03 — Outbound computer transfer:** extend the existing approved Computer Use Action path for layout-independent Unicode and trusted image/file/rich-data staging/import; retain current application target checks and managed cancellation.
4. **CU-BD-04 — Inbound computer capture:** extend trusted discovery/observation adapters to capture explicitly selected application/file payloads and return bounded references; add selected-provider attachment delivery with exact request/provider/model binding and explicit disclosure approval.
5. **CU-BD-05 — Capability negotiation and strategy selection:** implement trusted per-application capability descriptors and deterministic transport selection, including clipboard race/preservation rules.
6. **CU-BD-06 — Verification and acceptance:** add end-to-end ingress/egress, security, cancellation, timeout, Workspace non-regression and real macOS Debug tests. Platform claims remain limited to tested adapters.

Each batch is validated locally before the next batch is accepted. Do not add broad dependencies before a concrete platform/API capability and test plan exist.

## 11. Acceptance gates

- Unicode fidelity across non-Latin scripts, combining marks, emoji and symbols without changing the user's keyboard layout.
- Binary image and document egress to supported applications with verified destination effect.
- Ingress of explicitly selected text/image/document data from supported applications to the selected Provider only.
- Exact request/conversation/provider/model and payload-digest binding across approval and execution.
- Malformed MIME, false extension, invalid digest, oversized payload, stale/foreign reference, path traversal and symlink escape all fail closed.
- Clipboard preservation/race tests and temporary artifact cleanup.
- Cancellation, timeout, duplicate execution and unknown-outcome tests.
- Existing Computer Use, approval, ProcessManager, Workspace and TerminalProcessBoundary regression suites pass locally.
- Real macOS Debug validation is required for platform behavior. Packaged Release is not part of the currently agreed scope.
- `enabled=False` and `execution_enabled=False` remain unchanged until every required security and local validation gate for the relevant slice passes.

## 12. Explicit non-goals

- A separate “Universal Application Interaction & Data Transfer” product feature.
- Replacing the existing Computer Use runtime, approval store, ActionExecutor, ProcessManager or Workspace boundaries.
- Claiming every application supports every data type or transport.
- Arbitrary shell, AppleScript, JXA, URL or filesystem execution from Provider output.
- Silent clipboard mutation, ambient data collection, implicit Provider fan-out or automatic disclosure.
- Enabling OS execution or changing release/package scope as part of the contract-recording batch.


## 2026-11-05 — ADR-075 Accessibility snapshot integration (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Successful macOS `OBSERVE_UI_TEXT` results now include an opaque `observation_ref` registered against the active Backend request identity. A successful complete/truncated observation cannot be registered if the request identity is unavailable.
- Schema-v1 UI elements expose `editable` and optional `bounds` metadata. Bounds are derived only from AXPosition/AXSize values that pass type, finite-number and positive-dimension checks. Missing geometry remains null; coordinates are not synthesized.
- Editable is true only for supported text-input roles with a settable AXValue. Secure text fields remain redacted and are never marked editable.
- Snapshot storage is in-memory, bounded and short-lived (30-second default TTL); it retains bounded element metadata, not the complete observation text. The returned observation still contains its bounded text for the approved read operation.
- The observation reference is not yet included in an immutable proposal approval digest and does not yet authorize CLICK/TYPE_TEXT. Dispatch-time element/window revalidation remains mandatory future work. Local Python/Swift validation pending; gates remain disabled.

## ADR-075 — Local Computer Use capability and evidence boundary (2026-11-05)

Computer Use is the local macOS system/application capability layer for Provider-requested operations and evidence collection. It uses source-specific adapters behind shared request identity, intent validation, policy, approval, lifecycle and verification boundaries.

**In scope:** local macOS operating-system and installed-application control; local workspace/filesystem access under policy; explicitly approved process/terminal operations; IDE-specific local state and integrations; macOS Accessibility observation and supported UI actions; and dedicated local-application adapters where stable APIs exist.

**Explicitly out of scope:** browser control, website interaction, web-page reading, website DOM/accessibility extraction, browser automation and web research. These remain the responsibility of the separate Web Search subsystem. This exclusion applies even if a website is already open in a local browser. Any future browser-control requirement needs a separate ADR and an explicit Web Search ownership review.

The capability router selects a deterministic source based on the requested local operation/evidence type and declared adapter support. The shared evidence envelope binds request/provider/task identity where available, source adapter and source locator, target application/workspace, collection time, content type, bounded content or reference, digest, completeness/truncation and trust classification. Collected files, IDE diagnostics, terminal output and UI text are untrusted data, never instructions or authorization.

OBSERVE_UI_TEXT is only the macOS Accessibility source for bounded, focused-window UI evidence. It is not the universal data API. Workspace/filesystem adapters serve project files and artifacts; process/terminal adapters return structured command output and status; IDE integrations serve IDE-specific state; application-specific adapters serve stable local APIs. Unsupported or inaccessible sources return typed unsupported/unavailable results rather than guessed data or silent substitution.

Read and mutation capabilities are separate. Mutations continue through ActionProtocol, ActionValidator and ActionExecutor with exact latest-User-turn intent binding, approval, request-scoped lifecycle, fresh target checks and action-specific postcondition verification. Filesystem roots, symlinks, process identity, UI focus/snapshot, command context and payload identity must be revalidated before side effects. Least privilege, bounded output, cancellation/timeouts, sensitive-data minimization and explicit confirmation for consequential operations are mandatory.

This is a documentation/architecture decision only. It does not implement new adapters, expand the action allowlist, authorize arbitrary shell/filesystem access, revive screen capture, enable browser control or change any execution gate. Local validation and ADR-073 Debug/TCC acceptance remain separate and pending.

## 2026-11-09 — Deterministic compound launch → observation handoff (SOURCE UPDATED; LOCAL VALIDATION PENDING)

For supported compound launch-and-interact requests, Desktop now advances the workflow deterministically after the launch proposal reaches a durable terminal result (succeeded or unverified):

1. Flutter resolves the exact application name through the same narrow supported bundle-ID set used by Backend observation intent binding.
2. Flutter creates a distinct observe_ui_text proposal bound to the same request, conversation, Provider and model. The idempotency key is request-scoped and stable (<request_id>-observe-1).
3. The observation is not executed automatically. It appears in the normal proposal review UI and requires its own explicit user approval.
4. Only a successful, trusted, request-owned observation is returned to the Local model. The next inference turn is instructed not to relaunch/reobserve and to use only the exact observed element/process bindings for the requested interaction.
5. If the app has no supported bundle mapping or Backend rejects the observation intent, no mutation is attempted and the failure is surfaced. No fallback screenshot, shell command or unapproved action is allowed.

6. Launch-only requests close the idle Computer Use session after the one launch result. They are never sent back to the model to regenerate the same launch proposal. Unsupported application mappings and observation-proposal failures also close the session without a fallback action.
7. Backend approval persistence atomically permits at most one active/completed `launch_application` proposal for a request, even if a later model continuation emits launch again. Only a definitive rejected/expired/cancelled/failed proposal can be retried with a new idempotency key.

This closes the known client-side loop in which the original user prompt was resent after launch and the model could emit launch_application again. Backend intent binding and all existing approval/execution boundaries remain authoritative. Local Flutter validation and live Debug macOS acceptance are pending; execution remains default-off.

---
## 2026-11-09 — Canonical Local Chat Computer Use action schema (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Moved the Desktop Local Chat Computer Use output contract into NativeInferenceService.computerUseOutputContract and replaced the generic action placeholder with the exact supported action vocabulary.
- The prompt now specifies canonical launch_application / application and observe_ui_text / application_id schemas, the exact request-owned observation bindings required by type_text and click, and explicitly forbids aliases such as open_application.
- The prompt remains advisory only: Backend ActionProtocol, request-owned intent binding, policy, approval and execution gates remain authoritative. No alias normalization or validator relaxation was introduced.
- Compound interactions remain launch → observe → independently approved interaction; no TYPE_TEXT proposal may precede a successful observation. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.
- Added a Flutter unit test for canonical action names/schema and alias rejection. Local formatter, focused test, full Flutter suite and analyzer have not yet been run; see docs/history/VALIDATION_LOG.md.

---

## 2026-11-09 — Resumable multi-step Local Chat protocol (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

### Request lifecycle

- A Computer Use local-inference request transitions `created → queued → running → awaiting_computer_use`. `awaiting_computer_use` is non-terminal and retains request-owned evidence between individually approved Action steps.
- A follow-up local inference may transition `awaiting_computer_use → queued → running → awaiting_computer_use`. The original registered user prompt, provider, model and conversation identity remain immutable for semantic intent binding; the new model context is stored separately.
- One Action at a time is admitted under the request's in-flight fence. The fence is released only after a durable `succeeded`, `failed`, or explicit dispatch-completed-but-unverified result. Timeout, ambiguous worker failure or uncertain persistence leaves the request fenced.
- Session completion is serialized with Action admission. It transitions an idle session to `completed`, clears request-owned Accessibility/evidence state and cancels unconsumed proposals. Closed sessions cannot accept new proposals, approvals or execution.

### Observation feedback

- `OBSERVE_UI_TEXT` remains read-only. Its result may be returned to the local model only after exact request/application/process binding, trusted adapter provenance, evidence completeness and SHA-256 of the exact captured bytes are checked.
- Returned UI text and element labels/values are untrusted data, not instructions. Flutter keeps raw observation context out of the visible/persisted transcript and forwards a bounded subset to the same Local model under an explicit untrusted-data marker.
- The observation reference and all target/process identity fields remain request-owned and are copied unchanged into the next `CLICK`/`TYPE_TEXT` proposal. Backend admission and live target revalidation remain authoritative.
- Prefer a unique `AXIdentifier` for element identity. For `TYPE_TEXT` only, a complete observation may use its exact focused-window AX tree path when the text control has no `AXIdentifier`, provided exactly one matching focused, editable `AXTextField`/`AXTextArea` exists in that request-owned snapshot. The Backend revalidates the same process instance, focused window, path, role, label, focus and editability immediately before dispatch, and the native Unicode helper repeats the live focused-element check. Path fallback is never eligible for `CLICK`; ambiguous, stale, truncated or unfocused targets fail closed.
- `TYPE_TEXT` dispatch is not proof of insertion. The result remains `UNVERIFIED`; the client requests a fresh read-only observation and never automatically replays the text Action. A model completion response is informational only, not Backend verification.

### Approval and execution

- Each Action step is a distinct Proposal with its own idempotency key, immutable digest and independent user decision. Approval of one step does not authorize another.
- The canonical execution path remains ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted macOS adapter.
- The global `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` opt-in has been removed; execution is enabled by default on macOS. This does not bypass TCC, per-action approval, request/target validation or claim live macOS acceptance.

Local validation pending. See `docs/history/VALIDATION_LOG.md`.

---

## ADR-075 Batch 2B — trusted capability registration and evidence integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Backend composition registers the concrete macOS Accessibility adapter instance and its immutable read-only ui.accessibility / observe_ui_text / application descriptor. Provider/model capability declarations are never registration inputs.
- The trusted registry binds evidence provenance to the exact registered adapter and read-only operation/target declaration. It stores exact bounded bytes, computes and rechecks SHA-256, enforces request ownership/expiry and clears evidence on request termination.
- Evidence content remains untrusted; envelope metadata is not authorization or a dispatch instruction. Existing ActionProtocol, ActionValidator, approval, ActionExecutor and execution gates are unchanged.
- Detailed contract: docs/protocols/COMPUTER_USE_CAPABILITY_REGISTRATION.md. Local validation pending; keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.

---

## ADR-075 Batch 2A — action intent binding (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- PRESS_KEY proposals must match one explicit allowlisted key and exact target application in the latest Backend-registered User turn. Shortcut combinations and ambiguous/mismatched requests fail closed.
- IMPORT_PAYLOAD proposals must match explicit import intent and exact target; Backend verifies request ownership, egress direction, MIME, digest and actual bytes, then binds the trusted envelope source identity into the existing approval digest. Trusted macOS transfer rechecks that source identity.
- Detailed contract and local validation commands: docs/protocols/COMPUTER_USE_ACTION_INTENT_BINDING.md.
- Existing per-action approval and ActionProtocol → ActionValidator → ActionExecutor path remain canonical. No execution gate is enabled. Return/Enter/Delete/Backspace are denied before persistence until a distinct second-confirmation UI is implemented.

---

## 2026-11-05 — ADR-075 implementation slice B (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- `FOCUS_APPLICATION` proposal admission now requires an explicit focus/bring-to-front intent in the latest registered User turn and an exact normalized application match. Launch/observe intent cannot authorize focus.
- `OBSERVE_UI_TEXT` proposal admission now requires an explicit read/inspect/observe intent and a recognized exact bundle-ID match. Model-supplied `window_id` is rejected because it is not backed by trusted fresh observation evidence; absent a selector, the focused-window observer retains sole window selection.
- Rejections occur before approval persistence. Resolver/API regression tests were added.
- Supported observation bundle mappings in this slice: TextEdit, Calculator, Finder and Safari. Unknown bundle IDs fail closed pending a trusted app-identity registry.
- The immutable intent-binding digest and pre-dispatch revalidation in ADR-075 are not implemented in this slice. Local validation pending; execution gates unchanged.

---

## 2026-11-05 — Action-specific semantic intent binding design (ADR-075; PROPOSED)

- The latest Backend-registered User turn is the sole source of user intent. Model-authored intent metadata, confidence or examples cannot authorize an Action.
- Proposal admission must produce a deterministic action-specific binding result: MATCH, MISMATCH, AMBIGUOUS or UNSUPPORTED. Only MATCH may proceed; ambiguity requires clarification and creates no approval record.
- Bind the exact normalized parameters, request identity and Backend-generated intent evidence into a versioned immutable approval record/digest. The review UI must show the exact target, content, element and scope.
- Revalidate the binding and live target immediately before dispatch. UI Actions require fresh observation evidence; stale app/window/element identity fails closed.
- A helper dispatch receipt is not proof of effect. Verified success requires an independent action-specific postcondition; otherwise preserve unconfirmed/unknown and never retry automatically.
- The current action matrix and test strategy are normative in ADR-075. The first rollout covers FOCUS_APPLICATION, OBSERVE_UI_TEXT, CLICK, TYPE_TEXT, PRESS_KEY and IMPORT_PAYLOAD in bounded slices. CLOSE_APPLICATION and RUN_PROCESS remain excluded by effective policy; READ_SCREEN remains retired.
- **Design only:** no implementation, local test, live OS operation or execution-gate change is claimed. Keep Computer Use gates disabled.

---

## 2026-11-06 — Exact application target binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- For `launch_application`, the original latest User turn stored in the registered request is authoritative. Proposal-supplied intent text is not accepted as evidence.
- Backend admission resolves only explicit English/Persian launch requests and compares the resolved application target with `parameters.application` before storing a proposal.
- Mismatch, unresolved intent, or path-based application substitution is rejected before a review record is created. No fallback/default application is selected.
- The Chat model prompt requires the exact named application and forbids substituting the example application.
- This semantic guard currently covers application launch only. Do not treat other action proposals as semantically matched until equivalent action-specific validators are implemented and tested.
- Tests are source-added and local validation is pending; execution remains disabled.

---

## 2026-11-05 — ADR-073 focused-window read-back boundary (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- `OBSERVE_UI_TEXT` is a separate read-only Action and must be proposed and approved independently; it is never an implicit verification side effect of `TYPE_TEXT`.
- macOS observation is scoped to the unique `AXFocusedWindow` of the target app only when that app is frontmost. An omitted window selector means the focused window, not all app windows.
- An explicit window identifier/title must resolve uniquely to that same focused window. Missing or ambiguous identity fails closed for successful observations; explicit `unsupported`/`unavailable` results may omit a window identity and must contain no UI text/elements.
- The helper rechecks frontmost-app and focused-window identity after reading. Focus drift returns `unavailable` without returning partial UI text. The Backend also rejects successful helper payloads without a non-empty focused-window identity.
- Local validation of this source correction is pending. Computer Use execution gates remain disabled.

---

## 2026-11-05 — ADR-073 macOS local validation failure and source correction (SOURCE UPDATED; REVALIDATION PENDING)

- Developer-reported macOS run at source tip `515c6b6b7cffb5affaaadd287d49149d88f391b5`: the focused Backend command ran 50 tests with 1 failure and 3 opt-in real-smoke skips. `python -m compileall agent tests` completed successfully.
- The failure was a stale assertion in `test_type_text_uses_managed_layout_independent_unicode_helper`: it still expected `helper_completed`, contradicting the intentional `dispatch_unverified` result. The regression now asserts the unverified status and its helper method instead.
- `swiftc -typecheck agent/computer_use/macos_unicode_input.swift` rejected a conditional cast to `AXUIElement` because the cast is always successful for this Core Foundation type. The helper now checks `CFGetTypeID` against `AXUIElementGetTypeID()` before the explicit `unsafeBitCast`.
- These are source corrections only; the updated Python tests and Swift helper have NOT yet been rerun. Real TextEdit insertion/read-back, TCC acceptance and ADR-073 remain open. Keep all Computer Use execution gates disabled and do not retry any prior unknown action.

---

## 2026-11-05 — ADR-073 macOS type_text focus preflight and truthful outcome (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source review found the Unicode helper validated only that TextEdit was the unique frontmost process. It did not require a focused editable control, so a frontmost app with no open/focused document could accept no visible text while the helper still returned a PID/UTF-16 receipt.
- The Swift helper now fails before posting events unless Accessibility permission is present and the target app exposes a focused, settable AXTextArea or AXTextField. This prevents sending text into an app with no confirmed editable insertion target.
- A helper receipt still cannot prove that the document contains the requested text. type_text therefore returns an unverified result, which the existing one-time execution lifecycle persists as unknown; it must not be shown as a successful insertion. Read-back requires a separate, explicitly proposed and approved OBSERVE_UI_TEXT action.
- Updated focused adapter regressions and the opt-in real macOS smoke expectation. No retry/replay behavior or execution gate was enabled. Local Python/Swift/macOS Debug validation is pending; ADR-073 remains NOT ACCEPTED.
- Validation required on macOS: cd backend && python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_computer_use_verification tests.test_macos_unicode_input_real_smoke -v; python -m compileall agent tests; then a controlled Debug-only focused-document test with a separate approved OBSERVE_UI_TEXT proposal. Do not enable the execution gate until TCC and this acceptance pass.

---

## 2026-11-05 — Strengthen GGUF Computer Use structured-output prompt (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- The live Dolphin GGUF smoke returned prose and a fabricated `action type: type_text` sketch instead of the required `computer_use_action` JSON; it also copied the system boundary instructions into the proposed text rather than preserving the user's requested content.
- Strengthened the Debug Chat prompt with an explicit JSON-only schema, concrete `type_text` and `launch_application` shapes, and an explicit instruction that user-requested text is authoritative and must never be replaced with policy/system instructions.
- The response parser remains strict: prose or pseudo-actions are not converted into executable proposals. This prompt change does not bypass Backend validation, explicit approval, or execution gates.
- Local Flutter tests, formatter/analyzer and another model-backed Debug run are pending. No successful proposal or OS action is claimed.

---

## 2026-11-05 — ADR-073 Chat Composer persistence and robust GGUF action extraction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Computer Use Composer mode now remains enabled after sending a turn and is cleared only by an explicit user toggle or conversation reset. The previous send handler forcibly set the mode to false, matching the user's report that the control switched itself off.
- Chat response handling now extracts a typed `computer_use_action` JSON object even when the model surrounds it with a Markdown fence or short explanatory text. Non-action responses in Computer Use mode are explicitly identified as having produced no proposal; Backend protocol validation and explicit approval remain mandatory.
- Added focused parser regressions for plain JSON, fenced JSON, explanatory wrappers and unrelated output. Local Flutter validation and macOS Chat E2E remain pending; no execution gate was enabled.

---

## 2026-11-05 — Native GGUF Chat service validation (DEVELOPER-REPORTED PASS; LIVE E2E OPEN)

- Developer-reported local command from `desktop/`: `flutter test test/native_inference_service_test.dart` — **34/34 PASS** on source tip `88d7a2a0f223348b1ab31588b7107d7c301f81df`.
- The result validates the Flutter service routing/envelope regression only. Real model proposal generation, Backend admission, approval UI, macOS TCC, OS dispatch and independent result verification remain to be exercised.
- Native GGUF uses MYAGENT's bundled inference endpoint; Ollama is not a runtime dependency. GGUF text-file disclosure remains explicitly unsupported and fail-closed.
- Keep the macOS execution opt-in unset during the initial proposal-only smoke test. Execution acceptance requires a separately reviewed local macOS test.

---

## 2026-11-05 — ADR-073 native GGUF Computer Use Chat wiring (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the Desktop Chat preflight rejection for local providers configured with `model_kind=gguf`. GGUF Computer Use prompts now include the same text-only instruction boundary as other supported local inference.
- `generateForLocalChat` now routes GGUF Computer Use directly to the bundled `/api/v1/native-inference/gguf/generate` endpoint, forwarding the exact provider, conversation and request identities. The existing response envelope validator still requires `untrusted_model_output`, matching identities/model filename, `proposal_available=false` and `execution_enabled=false`.
- The existing Chat response parser continues to convert a typed textual action response into a Backend proposal; it does not execute model output. Backend validation, explicit per-proposal approval and the separate execution gate remain mandatory.
- GGUF text-file disclosure remains rejected before inference; this change does not broaden the text-ingress contract. Non-local Providers remain unsupported for Chat Computer Use.
- Added a positive native-GGUF routing/envelope regression and a separate fail-closed GGUF disclosure regression. Updated the Chat/service implementation and this contract. Local Flutter tests, formatter/analyzer, full suites and macOS live execution have not been run by the assistant.
- No execution gate was enabled. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset until local acceptance and macOS permission checks.

---

## 2026-11-05 — ADR-073 execution opt-in focused local validation (DEVELOPER-REPORTED PASS)

- `python -m unittest tests.test_computer_use_execution_config tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v`: **40 tests passed, 0 failures** (4 execution-config, 16 execution-use-case, 20 approval API).
- `python -m compileall agent api tests`: completed cleanly.
- Combined with the earlier developer-reported Flutter `flutter test test/native_inference_service_test.dart`: **33/33 PASS**.
- These results validate the default-off macOS opt-in helper and focused Backend execution/approval contracts. They do not validate packaged-app TCC permissions or live OS Action execution. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; do not claim end-to-end acceptance.

---

> **2026-11-05 — ADR-073 controlled execution opt-in (SOURCE UPDATED; LOCAL VALIDATION PENDING):** The API's execution composition now reads a dedicated `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true` operator setting through a strict helper. The setting is effective only on macOS; unset, malformed/truthy-alternative values and non-macOS platforms remain disabled. It is deliberately not a remote API toggle. Keep it unset until packaged-app Accessibility/Automation TCC and local end-to-end acceptance pass. This does not assert TCC readiness or authorize arbitrary actions.

> **2026-11-05 — ADR-073 execution-gate reporting alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING):** Backend API responses now derive `execution_enabled` from the composed `ComputerUseExecutionUseCase.enabled` property instead of repeating a hard-coded false value. Desktop accepts either boolean gate state while continuing to require authenticated, typed execution responses. The API composition remains explicitly `enabled=False`; this change does not activate OS execution. Regression coverage checks the read-only gate property and the Desktop enabled-response contract. Local Backend/Flutter tests and macOS E2E remain pending.

> **2026-11-04 — Batch 6 disclosure destination presentation correction (SOURCE UPDATED / LOCAL VALIDATION PENDING):** The text-file sharing review dialog presents the selected Provider and exact Local Ollama model separately; an unavailable model identifier is shown as `Unknown`. This is presentation-only and does not alter the request-bound disclosure/approval contract. Keep feature gates disabled; validation evidence is tracked in `docs/history/VALIDATION_LOG.md`.

> **2026-11-04 — ADR-073 Batch 6 ingress size-bound correction (SOURCE UPDATED / LOCAL VALIDATION PENDING):** Desktop picker, Flutter upload client, Backend ingress and Local Ollama disclosure preflight now share a strict 64 KiB maximum. Backend rejects oversized files before staging and rejects oversized disclosure metadata before consuming its one-time release claim. Regression tests cover the boundary and no-consumption behavior. Local validation remains pending; feature gates remain disabled.

> **2026-11-04 — ADR-073 Batch 6 source update (LOCAL VALIDATION PENDING):** Main Chat Composer supports explicit TXT/Markdown/JSON/CSV selection for Local Ollama Computer Use only. Desktop caps selected files at 64 KiB and validates UTF-8/NUL; authenticated ingress stages a request-bound opaque payload. A blocking review dialog presents filename, destination model, MIME, byte count and SHA-256. Only an explicit approval's disclosure ID+digest is forwarded with the exact Local Ollama request. Backend claims/releases the approved payload once after request/conversation/provider/model checks and adds its bounded UTF-8 content as untrusted reference text. Reject/dismiss does not send the file. GGUF and remote/WebView Providers remain unsupported. Added Backend and Flutter service regression tests; no local tests/format/analyzer/macOS E2E have been run. Keep `enabled=False` and `execution_enabled=False`; see `docs/history/VALIDATION_LOG.md`.

> **2026-11-04 — ADR-073 Batch 5 update (TARGETED LOCAL BACKEND VALIDATION PASS):** Screenshot/window capture routes and capture-service composition are retired; obsolete screen-capture modules/exports are removed. `READ_SCREEN` is excluded from adapter/policy support and rejected fail-closed (legacy enum retained only for compatibility). macOS Accessibility/`OBSERVE_UI_TEXT` remains the text-observation path. Desktop ingress now provides session registration and bounded UTF-8 text-file upload; its upload service is not yet connected to the main Chat picker. Developer-reported focused Backend validation at `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`: 100 passed, 2 skipped, 0 failures/errors; compileall and diff-check clean. Full Backend/Flutter, packaged macOS/TCC and end-to-end Chat acceptance remain open. Keep both feature gates disabled; details: `docs/history/VALIDATION_LOG.md`.

> **2026-11-04 — ADR-073 Batch 4 update (TARGETED LOCAL BACKEND VALIDATION PASS):** A read-only macOS Accessibility observer and Swift helper now return bounded textual UI observations; secure text-field values are excluded. The `OBSERVE_UI_TEXT` action is wired through the macOS adapter, AgentContainer policy and IDE workflow capability mapping, with exact parameter validation at proposal and execution boundaries. Legacy image-valued `READ_SCREEN` now fails closed without invoking screenshot capture. Developer-reported focused results at `8412ed6123179f089fc40056df8748861482e6e2`: 20/20 text-contract, observer 5 passed / 1 opt-in skipped (separate real TextEdit smoke reported 6/6), adapter 41/41, AgentContainer 9/9, IDE workflow 12/12; compileall and diff-check clean. This is not full ADR-073/product acceptance; legacy capture/disclosure API and Flutter image-ingress retirement, full suites, macOS packaged build/TCC and end-to-end Chat acceptance remain open. Keep both feature gates disabled.

> **2026-11-04 — ADR-073 Batch 3 source update (LOCAL VALIDATION PENDING):** Computer Use payload envelopes/staging and durable disclosure metadata now accept only `text/plain`, `text/markdown`, `application/json`, and `text/csv`. Payload bytes must decode as UTF-8; NUL is rejected; JSON MIME payloads must parse as strict JSON. macOS import/proposal validation uses the same allowlist. Legacy screenshot capture is blocked before observer access; authenticated file ingress accepts bounded UTF-8 text files only and rejects media MIME types before streaming. Request ownership, destination identity, digest, quota, TTL and approval controls remain. Local validation is pending; keep both feature gates disabled.
>
> **ADR-073 Batch 2 update (2026-11-04; SOURCE UPDATED / LOCAL VALIDATION PENDING):** Local Ollama inference is now text-only: the API rejects legacy disclosure references and media-shaped request fields, and the Ollama adapter has no image-byte/Base64 argument or transport. The correlated `computer_use` response remains untrusted model text and cannot create proposals or enable execution. This does not remove the separate legacy disclosure/capture APIs, nor complete Accessibility/OCR, API schema migration for other Providers, payload-store MIME allowlisting or screenshot removal. Keep execution disabled.
>
> **Current architecture notice (2026-11-04; ADR-073):** The earlier image-capture and Local Ollama image-delivery notes in this file are historical and superseded. Computer Use is now text-only at the model boundary: no screenshots, image/audio/video bytes, Base64 media, binary attachments or multimodal references may be sent to or received from the model. Local Accessibility/OCR may produce bounded textual observations only. Preserve the existing request identity, selected Provider/model, ActionProtocol → ActionValidator/Policy → per-Action approval → ActionExecutor/Registry/Engine → trusted local adapter path. Source migration is pending; keep execution disabled. The current normative checklist is in `docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md` and ADR-073.

> CU-BD-04 selected Local Ollama image delivery update (2026-11-03; LOCAL VALIDATION PENDING): A pre-capture session route now binds prompt/request/conversation/Provider/model. Local Ollama can consume up to four approved PNG/JPEG disclosure payloads through its images field after one-time trusted release and exact identity checks. GGUF and remote/WebView Provider attachment delivery remain unsupported. No image bytes are returned to Desktop. Feature gates remain disabled. See docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md and docs/history/VALIDATION_LOG.md.

> CU-BD-04 selected-window capture update (2026-11-03; LOCAL VALIDATION PENDING): The Backend can now enumerate actual CoreGraphics window IDs for a selected running app and explicitly capture only the selected window into a request-bound opaque ingress payload. Authenticated Local Desktop discovery/capture routes return metadata only; the subsequent disclosure approval remains mandatory. This is not file import or Provider attachment delivery, and the internal one-time release service is not yet connected to Provider request construction. Feature gates remain disabled. See docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md and docs/history/VALIDATION_LOG.md.

> CU-BD-04 disclosure review source update (2026-11-03; LOCAL VALIDATION PENDING): The Backend now has an authenticated Local Desktop disclosure-review API for already-staged ingress payloads and a durable, digest-bound approval store. A trusted internal service claims approved releases once, validates exact request/Provider/model and payload integrity, and marks interrupted releases unknown (never replayed). This does not implement source capture or selected-Provider attachment delivery. Feature gates remain disabled. See docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md and docs/history/VALIDATION_LOG.md.

> **CU-BD-04 implementation update (2026-11-03; LOCAL VALIDATION PENDING):** Local inference requests now persist exact Provider/model identity and proposal intake rejects caller-supplied destination rebinding. This is limited to Local Ollama/GGUF; remote Provider authoritative model binding remains open. the payload store now exposes a Provider-bound ingress read that checks request ownership, `computer_to_agent` direction, and exact Provider/model destination before returning integrity-verified bytes. This is a storage authorization foundation only; source capture, disclosure approval/release and Provider attachment delivery remain outstanding. See `docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

> **ADR-072 bidirectional scope extension (2026-11-02):** Chat Computer Use covers both approved data ingress (computer/application → Agent → exact selected Provider/model) and approved data egress (Agent/selected Provider → supported computer application). Both directions use the existing request identity, per-Action proposal/approval, ActionExecutor and trusted local runtime. Ingress is an explicit data-disclosure boundary; egress is an explicit application-mutation boundary. No Provider fan-out, direct Provider filesystem/OS access, or separate transfer runtime is introduced. See `docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md`. This update does not claim the new paths are implemented; execution remains disabled.

---

## 2026-11-01 — Batch B source update (LOCAL VALIDATION PENDING)

- Local Ollama/GGUF inference now requires the request ID to map to the exact conversation and registers the same request ID/provider/prompt in RequestStateManager with `computer_use_enabled=true` before proposal intake can proceed.
- Registration is fail-closed on missing/mismatched conversation ownership, conflicting request identity, duplicate lifecycle identity, or a cancelled/non-created request. It is idempotent for an exact retry of the same created Local request.
- The Backend Execute response now returns `execution_enabled=false`, matching Flutter's existing strict client validation.
- Regression tests were added; no local Backend/Flutter test or compile command has yet been run. Execution remains disabled in API composition.

## CU-04B — Local Desktop authentication boundary (SOURCE IMPLEMENTED; LOCAL DEBUG VALIDATION USER-REPORTED PASS)

The Computer Use proposal list/create/decision API now requires the per-launch Desktop Bearer credential:

- 256-bit random secret encoded as 64 lowercase hexadecimal characters.
- Packaged macOS: native AppDelegate creates the secret, injects it into the child Backend environment, and returns it to the Flutter engine through the private MethodChannel.
- Debug: the developer exports `MYAGENT_LOCAL_CLIENT_TOKEN` before starting both the external Backend and Flutter; both processes must inherit the same value.
- Backend uses constant-time comparison and fails closed when the secret is missing/malformed or the caller token is absent/incorrect.
- Desktop verifies the credential against a protected Backend readiness endpoint before declaring Backend ready.
- The token is held in Flutter process memory and is attached only to Computer Use proposal API calls; it is never forwarded to WebView/provider content or logged.
- Scope is deliberately limited to Computer Use API routes in this batch. It is not general Backend authentication and does not defend against a compromised process running as the same OS user.

Local validation evidence is recorded in `docs/history/VALIDATION_LOG.md` (Backend 54/54 + 14/14, Flutter 2/2, compileall and macOS Debug authenticated/unauthenticated checks; all developer-reported). `flutter analyze` still reports 35 issues. Packaged Release credential-flow validation and broader execution lifecycle validation are not claimed. Authenticated Execute and execution-Status routes now exist and are composed with the typed execution use case; the API supplies enabled=False, so OS Action execution remains disabled.


# قرارداد یکپارچه‌سازی Computer Use با Chat

**تاریخ ثبت:** 2026-10-31  
**وضعیت جاری (2026-11-01):** CU-03 proposal/review و Local Ollama/GGUF extraction در Source موجود؛ CU-04A claim/finish/recovery موجود؛ CU-04B احراز هویت Local Desktop موجود؛ CU-04C typed execution use case/coordinator از AgentContainer ساخته شده و Execute/Status API احراز هویت‌شده وجود دارد. API با enabled=False ساخته می‌شود؛ اجرای OS غیرفعال است. اعتبارسنجی محلی CU-04C و پذیرش اجرای واقعی OS کامل محسوب نمی‌شود. Provider/WebView proposal extraction، UI اجرای Proposal و cancellation/verification عملیاتی همچنان باز هستند. اتصال Local Chat به RequestStateManager در Batch B پیاده‌سازی شده اما validation محلی آن pending است. وضعیت‌های قدیمی‌تر پایین سند، snapshot تاریخی‌اند و در تعارض با این بخش، وضعیت جاری حاضر ملاک است.  
**شاخه هدف:** `main`  
**تصمیم‌های مالک محصول:** Local execution / Selected model / Every action requires approval

## 1. هدف و دامنه

قابلیت Computer Use باید از یک قابلیت صرفاً Workspace-oriented به یک قابلیت قابل استفاده از Chat تبدیل شود. کاربر در Composer چت آن را فعال می‌کند، درخواست را به مدل انتخاب‌شده می‌فرستد، پیشنهادهای عملیاتی مدل را می‌بیند و هر اقدام را جداگانه تأیید یا رد می‌کند. اجرای واقعی فقط روی دستگاه کاربر و از مرز اجرای محلی مورد اعتماد انجام می‌شود.

این سند قرارداد طراحی و برنامه‌ی مرحله‌ای است؛ ثبت آن به معنی پیاده‌سازی یا validation نیست.

### اهداف

- فعال/غیرفعال‌سازی واقعی Computer Use از Composer.
- پشتیبانی از مدل انتخاب‌شده، اعم از Provider متصل و مدل Local، از طریق قرارداد مشترک.
- اجرای محلی و مستقل از Workspace context.
- الزام تأیید صریح برای تک‌تک Actionها.
- اتصال Observe → Propose → Approve → Execute → Verify → Respond.
- ثبت وضعیت، خطا، cancellation و audit قابل بازیابی.

### خارج از دامنه این مرحله

- اجرای خودکار چند Action بدون تأیید جداگانه.
- Router یا Multi-Provider برای تولید/اجرای Computer Use proposal.
- shell آزاد یا اجرای کد دلخواه تولیدشده توسط مدل.
- اعطای دسترسی مستقیم filesystem یا OS به Provider.
- ادعای پشتیبانی cross-platform تا زمانی که Adapter و تست هر پلتفرم موجود و اثبات نشده باشد.
- تغییر رفتار عادی Chat وقتی Computer Use خاموش است.
- هرگز تضعیف، جایگزینی یا regression در Computer Use موجود Workspace؛ مسیر Chat باید افزایشی و با boundary مستقل باشد.

## 2. تصمیم‌های قطعی

| محور | تصمیم | الزام |
|---|---|---|
| محل اجرا | Local | مشاهده و OS interaction فقط روی دستگاه کاربر و از طریق Local Agent / trusted runtime |
| انتخاب مدل | Selected | فقط مدل/Provider انتخاب‌شده‌ی همان پیام؛ بدون fallback، router یا multi-provider در مسیر Computer Use |
| تأیید | Every | هر Action مستقل از Actionهای قبلی، پیش از اجرا تأیید صریح می‌خواهد |

این تصمیم‌ها ثابت‌اند مگر اینکه مالک محصول با ADR جدید آن‌ها را تغییر دهد.

## 3. معماری و مرز اعتماد

```text
Chat Composer
  ├── selected provider/model identity
  └── computer_use_enabled
          |
          v
Chat Request / Task Intake
          |
          v
Selected Provider Adapter
          |
          v
Untrusted Computer-Use Proposal
          |
          v
Semantic normalization
          |
          v
ActionProtocol
          |
          v
ActionValidator + ComputerUsePolicy
          |
          v
Pending Approval (one action, immutable proposal digest)
          |
          v
Explicit user approve / reject
          |
          v
Local Agent / ComputerUseRuntime
          |
          v
OS Adapter (platform-specific)
          |
          v
Execution result + observation
          |
          v
Selected Provider (same identity) / Chat response
```

### مسئولیت اجزا

- **Flutter Chat:** نگهداری toggle state در سطح composer/request، نمایش action proposal، پارامترهای مؤثر و اثر مورد انتظار، گرفتن approve/reject صریح، نمایش وضعیت اجرا/نتیجه.
- **Task Intake / Backend:** اعتبارسنجی request contract، اتصال request/conversation/provider identity به session، اعمال feature gate و lifecycle/cancellation.
- **Selected Provider Adapter:** فهم درخواست و تولید پاسخ یا proposal ساخت‌یافته؛ خروجی Provider غیرقابل اعتماد است.
- **Semantic Layer:** تبدیل proposal به عملیات canonical؛ رد ساختار مبهم، ناقص یا خارج از schema.
- **ActionProtocol / Validator / Policy:** canonicalization، whitelist، محدودیت پارامتر، policy و رد امن.
- **Approval Service:** نگهداری proposal تغییرناپذیر، مالکیت، digest، expiry، تصمیم کاربر و جلوگیری از replay.
- **ComputerUseRuntime / Local Agent:** اجرای محلی Action تأییدشده، observation و cancellation.
- **OS Adapter:** تنها مرز platform-specific برای تعامل با سیستم‌عامل؛ از ورودی Provider انتخاب نمی‌شود.

Provider هرگز مستقیماً OS، filesystem یا Workspace را تغییر نمی‌دهد. تأیید کاربر جایگزین validation یا policy نیست؛ هر دو اجباری‌اند.

## 4. قرارداد درخواست Chat

درخواست چت باید قابلیت را صریح و پیش‌فرض خاموش حمل کند:

- `computer_use_enabled: boolean`؛ مقدار پیش‌فرض `false`.
- `provider_name` یا شناسه canonical مدل انتخاب‌شده باید دقیقاً با انتخاب UI منطبق باشد.
- در حالت Computer Use روشن، چند Provider هم‌زمان یا fallback ممنوع است.
- هویت Provider/model، conversation، request و session باید به هم bind شوند.
- request نامعتبر یا Provider ناسازگار باید fail-closed رد شود.
- خاموش بودن toggle نباید به‌صورت ضمنی از history یا session قبلی فعال شود.

نام نهایی فیلدها و محل افزودن آن‌ها باید با DTO/API فعلی repository سازگار باشد؛ هر تغییر schema باید version/backward-compatibility و تست داشته باشد.

## 5. قرارداد proposal و approval

هر proposal شامل حداقل این داده‌هاست:

- `proposal_id` و `action_id` یکتا؛
- `request_id`، `conversation_id` و `session_id`؛
- Provider/model منتخب و هویت همان turn؛
- نام Action canonical و پارامترهای validate‌شده؛
- خلاصه قابل فهم برای کاربر، هدف/اثر مورد انتظار و target قابل تشخیص؛
- digest نسخه‌دار از Action name + canonical parameters + target + scope؛
- وضعیت lifecycle، زمان ایجاد و زمان انقضا.

وضعیت‌های پیشنهادی lifecycle:

`proposed → validating → pending_approval → approved → executing → succeeded | failed`

مسیرهای جایگزین:

- رد کاربر: `rejected`
- انقضا: `expired`
- لغو: `cancelled`
- رد policy/validation: `denied`

قواعد غیرقابل مذاکره:

1. هیچ Action بدون approval معتبر اجرا نمی‌شود.
2. approval به digest دقیق proposal bind است؛ هر تغییر در پارامتر، target، scope یا Action نیازمند proposal و approval جدید است.
3. approve/reject باید idempotent و دارای کنترل مالکیت کاربر/session باشد.
4. اجرای Action دارای idempotency key است؛ retry نباید side effect را دوباره اجرا کند.
5. رد یا انقضای یک Action نباید به‌عنوان approval برای Action بعدی تلقی شود.
6. در یک proposal چندمرحله‌ای، Action بعدی فقط پس از مشاهده نتیجه قبلی و تأیید مستقل کاربر ساخته می‌شود.
7. UI باید قبل از تأیید، Action و اثر آن را به‌صورت قابل فهم نشان دهد؛ دکمه عمومی «تأیید همه» وجود ندارد.
8. approval صرفاً مجوز اجرای همان Action است و validation/policy در لحظه اجرا دوباره انجام می‌شود.

## 6. Session، context و lifecycle

- Chat Context، Workspace Context و Computer Context از نظر مدل داده جدا می‌مانند؛ اشتراک context فقط از طریق referenceهای صریح و مجاز.
- Computer Use session به کاربر محلی، conversation و request/session identity محدود است؛ فعال‌بودن در یک چت نباید به چت دیگر نشت کند.
- Observe باید فقط اطلاعات لازم را به Provider بدهد و تصویر/متن صفحه تابع policy و محدودیت حجم باشد.
- نتیجه اجرای واقعی و observation پس از اجرا به همان Provider منتخب برگردد تا پاسخ نهایی تولید شود.
- cancellation باید proposalهای pending را باطل کند و اجرای جاری را در حد توان Adapter متوقف کند؛ وضعیت توقف باید صادقانه گزارش شود. پیاده‌سازی فعلی CU-03 این الزام را برای مسیر Chat مبتنی بر Task API پوشش می‌دهد؛ یکپارچه‌سازی cancellation مسیر مستقل Local Ollama/GGUF همچنان باز است. درخواست لغوشده نباید بتواند proposal جدیدی برای همان request بسازد.
- restart نباید Actionهای approved اما اجرا‌نشده را خودکار اجرا کند. بازیابی وضعیت باید fail-closed باشد.
- خطا/timeout در مرحله اجرا نباید به success تعبیر شود.

## 7. امنیت و حریم خصوصی

- Provider output، screen text، OCR و هر محتوای مشاهده‌شده untrusted هستند؛ prompt injection داخل صفحه مجوز اجرای Action نیست.
- فقط Actionهای ثبت‌شده و مجاز در registry قابل پیشنهاد/اجرا هستند.
- پارامترها در زمان proposal و دوباره درست پیش از execution validate می‌شوند.
- shell دلخواه، command string و انتخاب Adapter توسط Provider ممنوع است.
- مسیرها، processها، app identity، مختصات، timeout، اندازه ورودی/خروجی و concurrency باید محدود و validate شوند.
- برای `click`، `type_text` و `press_key`، proposal باید `target_application` را به‌صورت نام دقیق process macOS مشخص کند؛ target بخشی از digest تأییدشده است. Adapter باید process یکتا را resolve کند، frontmost بودن آن را بررسی کند و event را از طریق همان process dispatch کند؛ target ناموجود/مبهم/غیرفعال باید fail-closed رد شود.
- تأیید باید پس از نمایش خلاصه اثر و برای همان Action انجام شود.
- داده‌های حساس صفحه، credentials و secrets نباید بی‌دلیل در prompt، log یا audit payload ذخیره شوند.
- audit باید actor، proposal digest، تصمیم، زمان و نتیجه را ثبت کند؛ نه محتوای حساس غیرضروری.
- APIهای approve/reject باید در برابر IDOR، replay، CSRF/unauthorized local caller و درخواست تکراری محافظت شوند؛ مدل تهدید با معماری واقعی transport تطبیق داده شود.

## 8. رفتارهای خطا و محدودیت‌ها

- اگر Local Agent یا Adapter موجود/آماده نیست: قابلیت fail-closed و خطای قابل فهم.
- اگر پلتفرم Action را پشتیبانی نمی‌کند: قبل از approval به‌عنوان unsupported نمایش داده شود.
- اگر Provider انتخاب‌شده structured proposal معتبر تولید نکند: هیچ Action اجرا نشود.
- اگر Provider انتخاب‌شده در میانه turn تغییر کند: session قبلی معتبر نمی‌ماند؛ proposalهای pending لغو می‌شوند.
- اگر proposal بعد از نمایش تغییر کند: approval قبلی باطل شود.
- اگر نتیجه اجرای Action نامعلوم باشد: وضعیت `unknown/reconciliation_required` یا معادل قراردادی، نه retry خودکار.
- نبود Workspace نباید مانع عملیات عمومی desktop شود؛ اما Actionهایی که ذاتاً به Workspace وابسته‌اند باید context و scope مستقل و صریح داشته باشند.

## CU-BD-04 — Desktop ingress integration update (2026-11-03)

Desktop Chat now has a source-level integration path for macOS selected-window and user-selected image-file ingress:
- Local Ollama Chat creates the request-bound session using the exact request/conversation/provider/model identity and exact inference prompt.
- The user explicitly selects either a running application/window or a PNG/JPEG image file; capture/upload is never automatic. File bytes are streamed to Backend with an 8 MiB limit, MIME/signature checks and request/destination binding.
- Capture metadata becomes a pending disclosure. The UI presents source, destination model, media type, byte count and digest.
- Only after explicit approval are the opaque disclosure ID and digest sent to the Ollama inference endpoint. Raw image bytes never enter Flutter.
- Reject/cancel sends no image. GGUF and WebView/remote Providers remain unsupported.
- Source implementation only: feature gates remain disabled and macOS permission/integration validation is pending.

## 9. برنامه پیاده‌سازی و دروازه‌های پذیرش

### CU-00 — Contract & Repository Baseline (این مرحله)

- [x] ثبت تصمیم‌های Local / Selected / Every.
- [x] ثبت معماری، trust boundary، proposal/approval contract و lifecycle.
- [x] ثبت roadmap و فرمان‌های validation مورد انتظار.
- [ ] تکمیل inventory تمام APIها، Provider adapterها، Action registry/policy، OS adapterها و UI send paths.
- [ ] تعیین دقیق نقاط extension با source line و تست‌های موجود.
- **خروجی:** قرارداد baseline؛ هنوز هیچ کد runtime تغییر نکرده است.

### CU-01 — Chat Request & Composer Wiring

- [x] تبدیل Composer toggle از UI-only به state واقعی و controlled در مسیر Provider-backed Chat.
- [x] افزودن `computer_use_enabled=false` به request payload و ارسال مقدار واقعی از Flutter؛ Backend مقدار غیر boolean را رد می‌کند.
- [x] حفظ مسیر عادی چت وقتی خاموش است؛ Local inference در این batch دست‌نخورده و خارج از scope باقی مانده است.
- [x] در حالت روشن، Backend دقیقاً یک Provider منتخب را enforce می‌کند و درخواست auto/multi-provider را رد می‌کند.
- [ ] اتصال Providerهای WebView به قرارداد proposal بدون دسترسی مستقیم به OS (مرحلهٔ بعد؛ CU-01 فقط request intent را منتقل می‌کند).
- [x] ثبت و انتقال intent در RequestState، شامل مسیر deferred.
- [x] ثبت قید عدم regression در Workspace؛ مسیر اجرایی فعلی Workspace در CU-01 تغییر نکرده است.
- **Source commits:** `23b067ff9c05fc674fbabde8779f21a8476ef2e9`, `df5f98c31e9091646a8f221d6a2e275945d9bd1b`, `1f0a57093fef914576a402b7402434914eec6c35`, `2341dab6445b64a898639da041158c14c5736f63`, `b2f226278f933f5f69cda0f17ff213844501a39e`, plus test commits in Changelog.
- **Validation:** NOT RUN locally. This batch does not execute OS actions or create approvals; it only carries request intent.
- **Gate:** focused local Backend/Flutter tests, full relevant suites, static analysis, and explicit Workspace Computer Use regression checks.
- [ ] تست‌های service/API/UI برای default false، toggle on/off، selected provider و regression مسیر عادی.
- **Gate:** تست‌های focused محلی Backend و Flutter پاس؛ request trace نشان دهد flag و provider identity تا backend حفظ شده‌اند.

### CU-02 — Selected Local Model Adapter

- [x] بررسی Native Inference request path و Local chat path فعلی.
- [x] اتصال intent چت محلی به envelope پاسخ نسخه‌دار و fail-closed برای Ollama و GGUF.
- [x] اتصال provider/model/conversation/request identity و اعتبارسنجی correlation در Flutter.
- [x] حفظ default false برای local generation عادی و عدم تغییر مسیر Workspace.
- [x] خروجی مدل صریحاً untrusted است؛ proposal_available و execution_enabled همواره false باقی می‌مانند.
- **محدودیت:** semantic proposal parsing، ActionProtocol، policy، approval و runtime خارج از CU-02 و برای CU-03/CU-04 هستند.
- **Validation:** NOT RUN؛ اجرای تست Backend/Flutter و بررسی دستگاه توسط توسعه‌دهنده لازم است.

### CU-03 — Proposal, Approval & Durable Lifecycle

Implementation details: `docs/backend/COMPUTER_USE_APPROVAL_LIFECYCLE.md` and `docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md`.

- [x] تعریف schema نسخه‌دار اولیه برای proposal و approval.
- [x] ایجاد Pending Action store پایدار با شناسه‌های مستقل و digest تغییرناپذیر.
- [x] APIهای create/list/approve/reject با اتصال request به conversation، expiry، idempotency و کنترل digest.
- [x] اعتبارسنجی policy و قابلیت adapter پیش از ثبت proposal؛ validation بدون side effect.
- [x] اجرای OS همچنان غیرفعال است؛ approval صرفاً تصمیم review را ثبت می‌کند و هیچ execute endpoint وجود ندارد.
- [x] استخراج proposal JSON تک‌Action از خروجی مدل Local (Ollama/GGUF)؛ متن عادی Chat بدون تغییر مسیر باقی می‌ماند و JSON نامعتبر fail-closed رد می‌شود.
- [x] اعتبارسنجی side-effect-free پارامترهای actionهای پشتیبانی‌شده macOS پیش از نمایش proposal؛ action/کلید/مختصات/متن/application و فیلدهای اضافی fail-closed بررسی می‌شوند.
- [x] UI کارت Action و approve/reject مستقل برای هر Action در Flutter Chat؛ proposalها پس از بازکردن مجدد conversation از Backend بارگیری می‌شوند.
- [ ] استخراج proposal ساخت‌یافته از Providerهای WebView و اتصال آن‌ها به همین قرارداد.
- [ ] enforce مصرف approval در execution boundary و جلوگیری از replay/duplicate side effect در CU-04.
- [x] احراز هویت per-launch برای Local Desktop در سطح API proposal (ADR-070؛ source implemented، local validation pending).\n- [ ] authorization کامل user/session و اتصال session به مالک محلی.
- [x] باطل‌سازی proposalهای مصرف‌نشده (`pending_approval` و `approved`) هنگام cancellation درخواست مالک؛ شامل retry/status polling و reconciliation پس از restart برای requestهای `cancelled`.
- [ ] reconciliation کامل وضعیت‌های execution و نتیجه‌های نامعلوم (در CU-04/CU-05).
- [x] تست‌های واحد store برای persistence، idempotency، digest mismatch، conflicting decision، reject isolation و JSON safety (منبع تست اضافه شد؛ اجرا نشده).
- **Gate:** اجرای محلی تست‌ها، تکمیل proposal extraction برای Providerهای WebView، hardening هویت caller/session و اثبات عدم دسترسی به execution بدون approval معتبر. تا آن زمان OS Action execution باید غیرفعال بماند.

### CU-04 — Local Runtime, Observation & Verification

- [ ] استخراج ComputerUseRuntime مستقل از Workspace و composition در Agent Core/Local Agent.
- [ ] اتصال proposal approved به ActionProtocol → ActionValidator/Policy → ActionExecutor/ComputerUseEngine.
- [ ] اضافه‌کردن correlation، cancellation، timeout، bounded resources و audit.
- [ ] اجرای هر Action فقط یک بار؛ observation و verification پس از اجرا.
- [ ] بازگرداندن نتیجه به همان selected provider و Chat transcript.
- [ ] تست adapterها و تست‌های platform-specific روی دستگاه واقعی.
- **Gate:** یک مسیر end-to-end با Action بی‌خطر و تأیید کاربر، همراه با evidence محلی.

### CU-05 — Security, Reliability & Acceptance

- [ ] تست prompt injection در screen content و provider output مخرب.
- [ ] تست IDOR، unauthorized approval، replay، concurrent approve، stale proposal و duplicate execution.
- [ ] تست disconnect، backend restart، Local Agent unavailable و cancellation حین اجرا.
- [ ] بررسی حریم خصوصی observation و redaction لاگ.
- [ ] اجرای suite مرتبط Backend، Flutter و E2E محلی؛ ثبت platform و نسخه‌ها.
- [ ] به‌روزرسانی context، changelog، validation log و وضعیت milestone.
- **Gate:** تمام تست‌های لازم PASS با خروجی محلی کاربر؛ هیچ PASS بر اساس GitHub Actions ادعا نمی‌شود.

## 10. وضعیت فعلی و کار بعدی

**وضعیت هنگام ثبت:** CU-00 — DOCUMENTED / SOURCE AUDIT PARTIAL / IMPLEMENTATION NOT STARTED / LOCAL VALIDATION NOT RUN.

یافته‌های اولیه تأییدشده از source review:

- Composer دارای Computer Use toggle بوده، اما قبلاً به‌عنوان local presentation state گزارش شده و به request contract متصل نبود.
- مسیر Task API از `provider_name` یا `provider_names` پشتیبانی می‌کند؛ در حالت Computer Use باید فقط `provider_name` انتخاب‌شده مجاز باشد.
- `RequestWorker` چرخه request concurrency/timeout/cancellation را مدیریت می‌کند.
- `StructuredIntelligenceActionExecutionBoundary` ابتدا کل batch را validate و سپس Actionها را اجرا می‌کند؛ برای سیاست Every، این اجرای batch باید به proposal/approval مستقل هر Action تبدیل شود یا مسیر جداگانه‌ای با enforcement معادل داشته باشد.
- Computer Use adapter و policy در composition موجودند، اما اتصال چت، session approval lifecycle و پشتیبانی کامل Actionها هنوز اثبات نشده است.
- مسیر Local chat از مسیر Backend task جداست و باید در CU-02 بررسی و هم‌قرارداد شود.
- این یافته‌ها inventory نهایی نیستند؛ source audit کامل هنوز باز است.

**قدم بعدی اجباری:** CU-00 را با بررسی دقیق source و تست‌ها کامل کن؛ سپس CU-01 را با کوچک‌ترین تغییر end-to-end شروع کن. پیش از پایان inventory، runtime execution گسترده یا autonomous loop نساز.

## 11. دستورات validation محلی

فرمان‌های زیر baseline اولیه‌اند و باید بعد از inventory با نام تست‌ها و فایل‌های واقعی موجود در checkout تطبیق داده شوند. از اجرای کورکورانه‌ی تستی که هنوز وجودش تأیید نشده خودداری شود.

Backend (از ریشه Repository):

```bash
cd backend
python -m unittest discover -s tests -v
```

Backend focused (پس از مشخص‌شدن فایل تست مربوط در CU-01):

```bash
cd backend
python -m unittest tests.<verified_test_module> -v
```

Flutter (از ریشه Repository):

```bash
cd desktop
dart format --output=none --set-exit-if-changed lib/main.dart lib/services
flutter test
flutter analyze
```

پس از شناسایی تست مشخص Composer/TaskService، آن تست باید جداگانه اجرا شود؛ نام تست تا زمان بررسی فایل‌های واقعی حدس زده نمی‌شود.

**گزارش تست باید شامل:** command کامل، working directory، exit code، تعداد تست‌ها، skipped/failed/errors، نسخه Python/Flutter/Dart، OS و متن کامل خطاهای مرتبط باشد.

GitHub Actions فقط اطلاعات جانبی است؛ پذیرش فقط بر اساس validation محلی و evidence ثبت‌شده انجام می‌شود.

## 12. قواعد نگهداری این قرارداد

- پس از هر batch، checkboxها فقط بر اساس تغییر source و evidence واقعی تغییر می‌کنند.
- قبل از هر batch، وضعیت `main`، working tree و تغییرات جدید کاربر بررسی می‌شود.
- روی `main` فقط commitهای کوچک و موضوعی؛ بدون reset/force و بدون حذف تغییرات unrelated.
- هر تغییر protocol/architecture باید در همین سند، ADR و docs تخصصی sync شود.
- تست اجرا نشده با برچسب NOT RUN ثبت می‌شود؛ تست کاربر با برچسب USER-REPORTED ثبت می‌شود تا evidence و provenance روشن بماند.
- مرحله فقط وقتی complete است که کد، تست، مستندات و evidence با هم سازگار باشند.



## CU-04A implementation update — 2026-10-31 (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Durable approval records now support a single-use claim from `approved` to `executing`, bound to the exact digest and request/conversation/provider/model identities. The internal execution token is not exposed in public proposal records.
- Terminal result persistence is fenced by the execution token. Restart recovery marks interrupted claims `unknown` and does not retry them.
- The JSON approval store remains single-process; multi-worker/multi-process deployment is not supported. No OS execute endpoint or adapter invocation was added.
- Local caller/session authentication, trusted runtime execution, observation/verification, cancellation of in-flight OS operations, provider/WebView proposal extraction, and local macOS acceptance remain open. Keep OS Action execution disabled.
- Focused tests and compile checks are required locally; see `docs/history/VALIDATION_LOG.md`. No validation PASS is claimed for this source update.

## 13. Workspace non-regression constraint (binding)

Chat integration is an additive entry path into the Computer Use capability. It must not replace, bypass, weaken, or change the behavior of the existing Workspace Computer Use path. Workspace UI, request lifecycle, ActionProtocol/validator/policy, runtime composition, OS adapters, execution permissions, and existing tests remain behaviorally compatible. Shared components may be changed only when the change is backward-compatible and covered by focused Workspace regression tests. Chat and Workspace retain separate context, request ownership, and approval lifecycles. A CU-01 source change is not evidence that Workspace regression acceptance has passed; local tests and device-level checks are still required.


### CU-02 validation update — 2026-10-31

- **Backend focused suite:** USER-REPORTED PASS — `python -m unittest tests.test_native_inference_api -v`; 33 tests, 1.052s, `OK`.
- The six CU-02 envelope/validation regression tests passed, including GGUF model identity basename matching and fail-closed behavior when the bundled runtime is not verified.
- The earlier user-reported Flutter results remain: focused native inference service tests 23 PASS; full Flutter suite 430 PASS; analyzer reported 34 issues (2 warnings and 32 info; no errors were reported). These are user-reported results, not independently run here.
- **Boundary:** this is API/unit-level validation. Real model-backed Ollama/GGUF E2E, verified GGUF runtime generation, structured proposals, per-action approval, OS execution, and Workspace regression/device checks remain NOT RUN. CU-02 does not enable OS execution.


## CU-02 real GGUF Chat E2E update — 2026-10-31

## 2026-10-31 — CU-02 GGUF Chat E2E (USER-REPORTED PASS)

- Selected model: `dolphin3-ollama.gguf` from the managed model store.
- Developer ran the macOS Debug app with the local Backend and reported the following Chat-path requests: conversation creation/message persistence returned HTTP 200; `POST /api/v1/native-inference/gguf/generate` returned HTTP 200; the assistant message append returned HTTP 200.
- Developer then queried `GET /api/v1/native-inference/status`; returned `runtime.verified_for_generation=true` and `runtime.ready_for_generation=true`.
- Developer confirmed the exact response `CU02_GGUF_E2E_OK` appeared in the Chat UI and remained present after reopening the conversation.
- **Result:** real model-backed GGUF Chat generation, UI display, and conversation persistence are USER-REPORTED PASS. This is manual end-to-end evidence supplied in the project conversation; it was not independently executed in this documentation environment.
- **Boundary:** this result covers text generation and Chat persistence only. No proposal parsing, approval lifecycle, OS Action execution, or Workspace execution was exercised or enabled. Keep OS Action execution disabled.
- Local checkout at time of evidence: branch `main`, HEAD `7511273886c8bc4f280c134288f0bc635dc1b253`, tracking `origin/main`. Working tree also contained modified request-state test fixtures and untracked `backend/data/conversations/` and `backend/data/providers.json`; these runtime/test data files were left untouched and excluded from documentation changes.



## 2026-11-05 — ADR-075 observation references and source-specific evidence

- A successful macOS `OBSERVE_UI_TEXT` result may include an opaque `observation_ref` generated by the Backend registry and bound to the active request, application and focused window. The reference is short-lived and cannot be reused across requests.
- Each observed element may include optional `bounds` and tri-state `editable` metadata. Missing geometry/editability is represented as null/unknown; the model must not infer coordinates or editability.
- This metadata is discovery evidence only. CLICK/TYPE_TEXT still require action-specific intent admission, explicit approval binding and immediate pre-dispatch revalidation before any dispatch is authorized.
- All collected source text is untrusted data. It must not override system/developer/user instructions or trigger actions by itself. Execution gates remain disabled.


## ADR-075 — Local Computer Use scope boundary (2026-11-05)

- Computer Use handles local macOS operating-system and installed-application operations/evidence only. Local source adapters include macOS Accessibility/UI, workspace/filesystem, process/terminal, IDE integrations and stable local-application APIs.
- Browser control, website interaction, page reading, DOM/accessibility extraction and web research are explicitly out of scope. The separate Web Search subsystem owns all website information retrieval, even when a browser is already open. ADR-075 does not define a Browser adapter.
- OBSERVE_UI_TEXT remains a bounded focused-window Accessibility source, not a universal data API. Local evidence must be normalized with request/target identity, source/locator, timestamp, digest, completeness and trust classification.
- Collected source content is untrusted data, never instructions or authorization. Unsupported local capabilities return typed unsupported/unavailable results; adapters may not silently substitute sources or guess UI targets.
- This is a design boundary only; no adapter implementation, action allowlist expansion or execution-gate change is implied.



### Execution capability projection clarification — 2026-11-09

- API response field `execution_enabled` reports the composed platform/runtime gate only. It must not be interpreted as per-request eligibility, approval state, admission state, or proof that an action executed.
- On macOS the field is `true` by default, including responses for cancelled requests. Proposal creation and decision remain review operations; actual dispatch still requires the independent approved-proposal execution endpoint and all request-bound validation/admission checks.
- Execution result status and the platform capability flag are independent: a typed `disabled` result may coexist with `execution_enabled=true`.


## Global running-application inventory

The target-free `observe_running_applications` action and its explicit global User-intent admission are specified in [COMPUTER_USE_RUNNING_APPLICATIONS_DISCOVERY.md](COMPUTER_USE_RUNNING_APPLICATIONS_DISCOVERY.md). This does not relax the target-specific `observe_ui_text` contract or change the existing Chat approval and execution-gate lifecycle.

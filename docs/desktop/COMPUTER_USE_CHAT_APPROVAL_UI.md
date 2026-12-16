## Computer Use model eligibility — 2026-11-30

- The initial Computer Use proposal path accepts an explicitly selected Local Ollama or Local GGUF Provider because both have implemented, correlated text-generation adapters. GGUF is text-only; it does not receive screenshots or visual payloads, and it is not eligible for local visual inference.
- API Providers remain eligible only when their exact protocol/model pair is accepted by the typed API inference adapter. Arbitrary API model IDs and unknown Local adapter kinds remain ineligible.
- Selection preserves the exact Provider/model chosen by the user. No automatic fallback, substitution or fan-out is performed.
- Regression coverage: `flutter test test/computer_use_model_selection_policy_test.dart`. Developer-local test, formatting and analyzer validation are pending; no PASS is claimed.

---

## Current Chat paperclip behavior — 2026-11-16 (ADR-082)

The single paperclip is now the general Chat attachment picker and is visible in ordinary Chat and Computer Use mode. It accepts any file selection, but the send boundary checks the selected Provider/model and mode before dispatch.

- Ordinary Local Chat accepts bounded UTF-8 text/reference files with Local GGUF and Local Ollama, plus JPEG/PNG/WebP images when the selected GGUF/Ollama runtime confirms vision capability.
- Unsupported formats (including PDF/Office/archive/audio/video at this stage) and Providers without an implemented attachment contract remain selectable but return a visible `Not supported` error on send.
- In Computer Use mode, the same paperclip retains the existing text-only disclosure flow and only TXT, Markdown, JSON and CSV are accepted. The authenticated upload, digest-bound review/approval and one-time Backend release are unchanged. No image or binary payload is sent to Computer Use.

The ADR-073 text-file disclosure details below remain the normative description of that Computer Use-only disclosure workflow. General Chat attachment behavior is defined by ADR-082.

---

## 2026-11-15 — CU-A parent Task prompt-context cleanup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The Desktop keeps the original prompt only while a Task Session may require further Operation continuation. Retention is bounded to 32 Requests across Local and API Provider flows.
- After the Backend confirms parent Task cancellation, Desktop removes that exact prompt context. Cancelling an individual Operation does not erase the still-live parent Session context.
- Focused registry tests were added; Flutter test/formatter validation remains pending. No full CU-A or macOS/TCC acceptance is claimed.

## 2026-11-15 — VS Code/Electron title-only AX result fails closed

- Source/test commit directly on `main`: `210d0306eede59daca9a76e958a69b4d1cb603ec`.

- A successful `AXChildren` traversal that yields only the focused-window title/native chrome is no longer surfaced as `status=complete` UI-text evidence. The Backend now downgrades that result to `unsupported` and clears text/elements while retaining the exact window/process identity.
- Added a regression for the observed `myagent`-only tree and a guard that the Swift observer never writes `AXManualAccessibility` or any other target-app AX attribute.
- This is deliberately read-only. Electron documents that its Chromium accessibility tree may be disabled until assistive technology is detected or accessibility is manually enabled; the manual `AXManualAccessibility` path is a write and is excluded from this request. See https://www.electronjs.org/docs/latest/tutorial/accessibility.
- **Validation pending:** run from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py` and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. No local test, Swift type-check, or live VS Code extraction PASS is claimed. A complete VS Code editor-text result remains unproven; CU-A remains PARTIAL and CU-B remains BLOCKED.

---

> **Architecture authority (2026-11-13):** This is a Desktop UI implementation note, not a separate protocol. The current Computer Use contract is [COMPUTER_USE_SESSION_CONTRACT.md](../protocols/COMPUTER_USE_SESSION_CONTRACT.md), and the current decision is [ADR-080](../03_ARCHITECTURE_DECISIONS.md#adr-080--task-level-computer-use-session-and-unified-provider-tool-contract). The implemented Operation approval UI is not evidence that the Task-level Session Orchestrator or Provider Tool Interface exists.

## 2026-11-12 — ADR-076 Batch 7 Desktop semantic interaction orchestration

- `ComputerUseOperationRunner` now has a bounded interaction-parameter resolver seam for semantic CLICK, Tab-only PRESS_KEY and sole-action TYPE_TEXT. It obtains resolved parameters immediately before Backend admission and requires the admission receipt (including idempotent replay) to preserve the exact resolved parameter map. Application identity is bound to the approved Operation. TYPE_TEXT accepts only one exact `ui.type_text` effect and carries a semantic locator rather than plaintext.
- `main.dart` supplies the resolver by obtaining a fresh Backend AX observation before each interaction. It checks the Operation's original provider/model identity and uses only the configured Local provider/model for target-resolution inference. The prompt receives a sanitized projection of AX fields; element values and observed UI text are excluded. `NativeInferenceService` strictly parses the bounded action response.
- Focused local validation on checkout `941af91b8e88fb0af905e3669a4f532befb06ace`: `flutter test test/native_inference_service_test.dart test/services/computer_use_operation_runner_test.dart` — **60 tests passed**.
- This is Desktop orchestration and parser/runner regression evidence only. Backend remains the sole admission/execution authority. The default durable catalogue still enables only Launch/Focus; CLICK/PRESS_KEY/TYPE_TEXT remain unavailable until their Backend catalogue/runtime acceptance gates are met. Live native dispatch, TCC and Desktop/macOS E2E remain open.
- The docs validation command list below is historical guidance and is not a claim that those additional commands were run in this increment.

---

## 2026-11-10 — ADR-076 runner admission failure semantics (SOURCE UPDATED; FOCUSED LOCAL VALIDATION PASS)

- Corrected the Desktop runner's uncertainty classification: a malformed or mismatched durable Action admission response is a pre-dispatch failure and does not by itself imply a possible native side effect. An existing unknown Action ledger entry or an Execute request already attempted remains non-replayable/ambiguous.
- Added a runner regression proving Execute and finalization are not called and mayHaveSideEffects remains false for a malformed admission response.
- Source commit: a7aad8722a0fc348fed73e42fb95dba8d96033aa.
- Developer-reported local validation: runner 7/7, timeline 12/12, Operation transport 8/8 and native inference 43/43 — 70/70 PASS; targeted analyzer had 27 info notices and zero errors/warnings; `git diff --check` completed without errors. Five Desktop files were formatted before testing. The Backend remains authoritative; no Action catalogue or native capability changed. Native macOS/TCC and end-to-end acceptance remain open.

---

## 2026-11-10 — ADR-076 Desktop Operation Action lifecycle (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Source implementation commit: `ffaacc9a055292985c05818dbe8a02daf14e0b41`.
- The local Computer Use output contract emits one `computer_use_operation` envelope only for goals fully expressible by the current Backend catalogue: application launch and/or focus. Other effects remain on the legacy Action proposal path.
- Desktop submits only the untrusted proposal body to the authenticated Backend create API. Backend constructs the canonical envelope and owns request/provider/model binding, workspace identity, digest, policy, approval identity and Action descriptors.
- Conversation Timeline reloads durable Operations by conversation and renders the bounded intent/scope. One pending Operation exposes exactly one Approve and one Reject decision, regardless of its constituent Action count.
- After explicit approval, the Desktop runner admits and executes the bounded Action sequence using the existing authenticated Backend endpoints. It uses the canonical Backend envelope, one exact application target, stable per-sequence idempotency keys and Backend-issued Action IDs. Launch precedes focus when both are in scope.
- A dependent Action is submitted only after the preceding Action reports verified success. After all Actions succeed, Desktop calls independent Operation finalization. The request-scoped Computer Use session is closed only after a terminal Operation result is read.
- A Continue control is shown only for an approved Operation with no Action claims, or an executing Operation whose durable Action ledger is a verified-success prefix. An admitted/unknown Action is never replayed automatically. Continue does not create a second approval; no per-Action approval controls are added.
- Unsupported Action types, multiple application targets, workspace paths, content bindings and visual-capture flags are rejected by the Desktop runner; Backend validation remains authoritative. The runner does not construct descriptors or dispatch native input.
- Existing Operation approval-surface validation is developer-reported at 62/62 focused tests on baseline `313b9ac7b9da62713bd3506cbf3361970e54ba3d`. New runner/widget source tests, formatting and analyzer are **pending local validation**. Native macOS/TCC and end-to-end acceptance remain open.
- The legacy per-Action approval UI remains for effects outside the current Operation descriptor catalogue. No process-wide Execution Gate is permitted.

---

## 2026-11-09 — Multi-step Local Chat execution loop (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Local Ollama and bundled GGUF Chat can now continue one Computer Use request through multiple model turns without changing its Backend request identity or original user-intent binding.
- After each safe terminal Action result, Flutter supplies a bounded action-result context to the same model. Successful `OBSERVE_UI_TEXT` results include the request-owned observation reference, app/window/process identity and selected Accessibility elements; UI text is explicitly marked untrusted and is not persisted as visible conversation content.
- The model may propose only one next Action. Each proposal retains its own immutable digest and requires independent user approval. The UI does not automatically approve or dispatch the next step.
- A `TYPE_TEXT` dispatch is still `UNVERIFIED`; the model is asked to obtain a fresh read-only observation, not to repeat typing. A model completion response is presentation only and does not change Backend execution state.
- Request sessions remain in `awaiting_computer_use` between model/action steps. Explicit completion atomically closes the session, clears request-owned observations/evidence and invalidates unconsumed approvals. Ambiguous dispatch outcomes remain fenced.
- This change does not enable execution. The default-off macOS execution gate, Accessibility/Automation TCC requirements and live packaged-app acceptance remain unchanged. Local tests, formatter, analyzer and TextEdit E2E validation are pending.

---

## 2026-11-08 — Chat intent / observation binding correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause found in the Chat integration: the model prompt previously instructed `type_text` with only `target_application` and `text`, while Backend admission requires a request-owned fresh UI observation binding (`observation_ref`, app/window/element identity and process identity). Such proposals were correctly denied as `ui_observation_binding_missing_expired_or_ambiguous`.
- The prompt now requires launch-first sequencing for compound launch-and-interact requests and forbids fabricated UI binding data. Backend intent binding now recognizes explicit Persian/English compound launch requests and permits `observe_ui_text` as a read-only prerequisite only for an explicitly named app in a supported direct/compound interaction request; the existing bundle allowlist and rejection of model-selected window IDs remain.
- Flutter now preserves Backend `reason` / `message` in proposal rejection errors instead of showing only the generic status. Regression tests were added for compound intent, observation prerequisite binding and surfaced denial reason.
- This is a targeted integration correction, not a rewrite of ADR-075 batches. It does not implement the complete Chat multi-step feedback loop, prove live macOS behavior, or enable OS execution. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset. Local focused tests, Flutter tests, formatting, analyzer and macOS E2E validation are pending; no PASS is claimed.

## 2026-11-06 — Launch target fidelity

- The Chat prompt now requires `launch_application.parameters.application` to name the exact application in the latest user request; examples are schema illustrations only and must never become defaults.
- Backend proposal admission independently checks the target against the registered request. The UI prompt is not a security or semantic authorization boundary.
- This does not enable execution or establish full semantic matching for non-launch actions.

---

## ADR-073 text-only presentation alignment — 2026-11-04

- Proposal execution details are rendered as text only. The Chat card no longer decodes or displays image/Base64 observations.
- The only supported UI observation action is `observe_ui_text`; legacy `read_screen` remains compatibility-only and cannot be executed or cancelled as a managed observation.
- This UI alignment does not enable OS execution. The Backend execution use case remains disabled pending local regression, packaged macOS/TCC and live Local Ollama acceptance.

> **ADR-073 supersession:** Any older image/screenshot attachment or `READ_SCREEN` instructions in this document are historical and must not be used. Computer Use ingress and Provider interaction remain text-only; `OBSERVE_UI_TEXT` is the supported target-specific observation action. The process-wide Execution Gate is removed by ADR-076 Amendment A; explicit per-request enablement, approval, validation, TCC and evidence controls remain mandatory.

## CU-04B — Local Backend credential lifecycle

- Before Backend readiness checks, Flutter obtains a 256-bit token from the native macOS AppDelegate MethodChannel.
- In Debug, AppDelegate requires `MYAGENT_LOCAL_CLIENT_TOKEN` in the Flutter process environment; the separately started Backend must inherit the exact same value.
- In packaged builds, AppDelegate creates a fresh cryptographically random token per app launch, passes it to the child Backend environment and exposes it only to the owning Flutter engine.
- `BackendSupervisor` calls the authenticated `/api/v1/computer-use/auth-check` route before reporting readiness; a different or stale token fails closed.
- NativeInferenceService adds the Bearer header to Computer Use auth-check, proposal list/create/decision, Execute and execution-Status requests. The token is not passed to WebView/provider content and is not logged or persisted in Dart.
- Debug launch command and limitations are documented in `docs/backend/COMPUTER_USE_APPROVAL_LIFECYCLE.md`.

Run from `desktop/`: `dart format lib/services/local_backend_auth.dart lib/services/backend_supervisor.dart lib/services/native_inference_service.dart lib/main.dart test/services/local_backend_auth_test.dart`, then `flutter test test/services/local_backend_auth_test.dart` and `flutter analyze`. Local Flutter tests, macOS build and end-to-end credential validation are pending. This change does not enable OS Action execution.

# Computer Use Chat Approval UI — Desktop

## Scope

The legacy ADR-073 Chat path supports Local Ollama and bundled GGUF. Provider/WebView attachment/proposal integration are not connected. ADR-076 adds the separate bounded Operation path; no process-wide execution gate exists, and approved Actions remain subject to Backend per-request, policy, TCC and evidence controls.

## Proposal envelope

When the Composer Computer Use toggle is enabled for a Local model, the prompt asks for either ordinary assistant text or one JSON object:

```json
{
  "type": "computer_use_action",
  "action": "click",
  "parameters": {"x": 120, "y": 240},
  "timeout_seconds": 30
}
```

The supported action names exposed to the model are `launch_application`, `focus_application`, `observe_ui_text`, `click`, `type_text`, and `press_key`. The Backend applies its own allowlist, policy and macOS parameter validation; client parsing is not a trust boundary. For an explicit global running-application/window-title request, the Backend may canonicalize a legacy targeted `observe_ui_text` proposal to target-free `observe_running_applications`, discarding the model-selected application ID. This does not relax target-specific observation admission. Malformed or rejected proposals fail closed. Plain-text responses remain ordinary Chat responses.

## Identity and persistence

The local user message is persisted with the generated `request_id` before inference. The proposal request carries the same request ID, conversation ID, selected provider ID and model ID. The Backend verifies that the request ID belongs to the specified conversation.

Proposal records are stored separately from the conversation transcript. Flutter reloads them when a saved conversation is opened. This keeps proposal lifecycle state durable without representing approval as assistant-authored transcript text.

## Review controls

Each proposal is rendered as its own card with action name, parameter values, current status and separate Approve/Reject controls. Decisions include the proposal digest and conversation ID. After a decision, Flutter reloads the Backend record.

For the legacy per-Action proposal card, approval records its review decision and execution remains a separate lifecycle call. This CU-03 behavior does not describe the ADR-076 Operation card, whose single approval authorizes only the bounded Operation sequence.

## Local validation

Run from `desktop/`:

```bash
dart format lib/main.dart lib/services/computer_use_operation_runner.dart lib/widgets/conversation_timeline.dart test/services/computer_use_operation_runner_test.dart test/widgets/conversation_timeline_test.dart

flutter test test/services/computer_use_operation_runner_test.dart
flutter test test/widgets/conversation_timeline_test.dart
flutter test test/computer_use_operation_service_test.dart
flutter test test/services/native_inference_service_test.dart

flutter analyze lib/main.dart lib/services/computer_use_operation_runner.dart lib/widgets/conversation_timeline.dart test/services/computer_use_operation_runner_test.dart test/widgets/conversation_timeline_test.dart
```

Then run `git diff --check` from the repository root. Formatting, focused tests and analyzer for the new orchestration source are pending local execution; no PASS is claimed.

Manual macOS acceptance must verify one approval per Operation, launch-before-focus sequencing when both are approved, durable Action ledger outcomes, independent terminal verification, persistence after reopening, and safe refusal to replay an admitted/unknown Action. Confirm that this batch does not introduce click/type/key dispatch, screenshots or remote visual disclosure. macOS TCC and packaged end-to-end acceptance remain separate.


## CU-04C execution client boundary — 2026-11-01 (HISTORICAL; PROCESS-GATE STATE SUPERSEDED BY ADR-076 AMENDMENT A)

At that stage, the legacy per-Action client exposed authenticated Execute and execution-Status calls while the process-wide gate was default-off. ADR-076 Amendment A later removed the process-wide gate. Do not apply the historical `execution_enabled: false` statement as the current runtime rule: current execution remains subject to explicit per-request enablement, approval, Backend policy/admission, cancellation, timeout, adapter/TCC and evidence controls. The durable Operation Action lifecycle is a separate Backend-owned API flow. No Chat Task cancellation path is proof that an already-started OS operation stopped.

## ADR-073 Batch 6 — text-file ingress and disclosure review (2026-11-04)

- The Computer Use text-disclosure path is available only in Computer Use mode with a selected Local Ollama model. It does not describe ordinary Chat attachment support; the general paperclip picker and its capability matrix are defined by ADR-082 and `docs/protocols/CHAT_ATTACHMENT_CONTRACT.md`.
- User-selected extensions are restricted to TXT, Markdown, JSON and CSV. Desktop reads the selected bytes into memory only for the current send, rejects empty/invalid UTF-8/NUL content and caps the selected file at 64 KiB. The Backend ingress contract continues to enforce its independent UTF-8, MIME, filename, request identity and 8 MiB transport ceiling.
- The Chat request first registers the exact local session. The file is then staged through the authenticated text ingress API and converted to a durable disclosure record. No payload bytes are placed in the transcript or sent to the model at this stage.
- A blocking review dialog displays filename, selected Local Ollama destination, MIME type, byte length and SHA-256. Explicit Reject (or dialog dismissal) records rejection and aborts that inference turn; it does not send the file. Approve records the decision against the immutable digest.
- Only after approval does Desktop submit the disclosure ID and digest with the exact Local Ollama request identity. Backend performs a one-time release after verifying request, conversation, provider and model binding, validates UTF-8 and size, then appends the content as untrusted reference text. This is text-only; no Base64/media/image route is used.
- The disclosure is single-use. A failed or uncertain release is not automatically retried. A fresh user selection and new request are required.
- Source status: Batch 6 implementation and regression source are on `main`; local Flutter/Backend tests, formatting, analyzer, packaged macOS/TCC and real Ollama E2E remain NOT RUN. OS execution remains disabled.



## Local validation — 2026-11-10

<em>Developer-reported evidence at checkout `313b9ac7b9da62713bd3506cbf3361970e54ba3d`:</em>

- `native_inference_service_test.dart`: **43/43 PASS**.
- `widgets/conversation_timeline_test.dart`: **11/11 PASS**. The multi-Action Operation approval test now calls `ensureVisible` and `pumpAndSettle` before tapping the single Approve control.
- `computer_use_operation_service_test.dart`: **8/8 PASS**.
- `flutter analyze` over the five touched Desktop source/test files: **0 errors; 3 pre-existing info-level lints** in `native_inference_service.dart` (two `use_null_aware_elements`, one `prefer_interpolation_to_compose_strings`).
- `git diff --check`: no output reported.

The three analyzer findings were compared against the implementation baseline; the service file is unchanged from that baseline. This establishes focused Desktop test PASS only. It does not establish full-suite, native macOS/TCC, OS Action dispatch or end-to-end acceptance. The Operation approval decision remains separate from Action admission/execution; no process-wide Execution Gate was introduced.


## 2026-11-11 — ADR-076 Batch 6 Session orchestration and trusted Action ordering

- The existing `ComputerUseOperationRunner` remains the Desktop sequential coordinator for the approved canonical Operation. It uses the bounded supported launch/focus plan, stable per-sequence idempotency, Backend-issued Action IDs and verified-prefix continuation; Desktop does not become execution authority.
- Backend catalogue metadata declares trusted prior-Action dependencies. Admission checks those dependencies atomically under the durable Operation store lock. When Launch is in the Operation's approved Action scope, Focus is rejected until Launch has a durable succeeded outcome, `outcome_verified=true` and an evidence reference. Focus-only Operations remain supported.
- Compound intent permits Focus only when the latest User turn explicitly requests launch/open and focus of the same application. A generic launch request does not imply focus.
- Developer-reported local focused validation on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`: Backend **131 tests + 48 subtests PASS** and Flutter runner/timeline/Operation-service suites **32/32 PASS**. Exact commands and evidence limitations are in `docs/history/VALIDATION_LOG.md`.
- This closes focused Batch 6 orchestration validation, not full-suite, native macOS/TCC or end-to-end acceptance. Batch 7 retains those gates. No `backend/data/` artifacts were changed.

## 2026-11-14 — ADR-080 terminal global application-inventory Action

- The Desktop prompt now routes a request to list currently running applications / visible window titles to the target-free Backend Action `observe_running_applications`, with empty parameters. It must not synthesize an application target or propose Launch/Focus effects for this read-only system-wide request.
- After dispatch, Desktop treats `observe_running_applications` as a terminal Action and does not call the model for another proposal. This prevents a continuation from inventing an unrelated Operation (for example, launching TextEdit) after the requested inventory has already been captured.
- The inventory payload remains local-source, untrusted data. A completed capture is not a trust promotion and does not authorize actions based on observed titles or application content.
- Developer-reported macOS run: Backend result code `running_application_inventory_captured_untrusted`, status `complete`, source adapter `macos_accessibility`, source kind `macos_accessibility`, completeness `complete`. The subsequent model-generated TextEdit launch Operation was rejected; the new terminal guard prevents that continuation from being requested in the first place.
- Local Flutter validation at checkout `53f826e6c266cab62a37b6e17cb9ddd59e593b5b`: `flutter test test/native_inference_service_test.dart` — **49 passed**. Formatter rerun: `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — **3 files, 0 changed**. Both outputs were supplied by the developer.
- This does not promote inventory content to trusted evidence or establish the full CU-A acceptance criteria. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Targeted read-only UI text observation routing

- A user-reported VS Code observation attempt did not produce an accepted Computer Use Action or Backend completion. The raw model text contained a `computer_use_complete` envelope claiming `completed` and a long repetitive IntelliSense string; Desktop rejected the response. This is not evidence that VS Code was observed.
- Added a highest-precedence prompt rule routing explicitly requested, strictly read-only observation of an already-running named application to the target-free-in-effects `observe_ui_text` Action with the exact user-supplied or trusted-inventory bundle identifier. The model must not emit Completion before a successful Backend observation result, invent captured text, or propose Launch/Focus/mutating actions.
- Local validation at exact checkout `1fb7a330aa6785d0ea93d633fb7208f12926ad48`: `flutter test test/native_inference_service_test.dart` — **49 passed**; `dart format --set-exit-if-changed lib/services/native_inference_service.dart test/native_inference_service_test.dart` — **2 files, 0 changed** on the clean rerun. Developer supplied both outputs.
- The targeted VS Code observation has **not** yet passed. Whether the macOS observer can read its visible UI without activation/focus remains unverified. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — VS Code observation intent binding correction (BACKEND TEST PASS; DEVELOPER-REPORTED)

- The first exact VS Code observe_ui_text proposal was rejected with observation_target_does_not_match_explicit_user_intent. The model had emitted the exact requested Action and bundle ID; no observation ran.
- Root cause: the explicit-observation intent parser did not match the user's “currently visible UI text” wording, did not map com.microsoft.VSCode, and attempted to match the entire multi-paragraph user turn as one directive.
- Corrected the parser to recognize the visible-text wording and explicit VS Code bundle ID, and bind the target from the leading explicit observation directive while retaining fail-closed target matching.
- Added application-intent and proposal API regression coverage. Source commits: 2ba95ee55b82e6c5d3df0f91ea517fb02f4dca3c, 1f9928545d1cf1d9a0ac87906f6d82678c32a775, 92ac0c5d017ff082a5717477aabcf6930bf64630, befd066f8a52cc37dabe3e49310912bf38c3b715, 4ca61a819e8d8af6cab11f71db37a204452f4362.
- Developer-reported local command: pytest -q backend/tests/test_computer_use_application_intent.py backend/tests/test_computer_use_approval_api.py — **79 passed, 27 subtests passed**.
- This validates intent binding and API proposal admission only. The next live test must establish whether macOS can actually capture VS Code text without activating/focusing it. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Live VS Code read-only UI observation (BACKEND CAPTURE COMPLETE; CONTENT SPARSE)

- Developer-reported live execution: `observe_ui_text` with exact target `com.microsoft.VSCode` succeeded; result code `ui_observation_captured_untrusted`, status `complete`, evidence completeness `complete`, source `macos.accessibility` / `macos_accessibility`.
- The captured window identifier/title is `myagent`. Returned text consists only of `myagent` repeated twice. The AX tree contains the window, nested groups and three unlabeled buttons; no editor/document text is present in the supplied result. Therefore this validates target-bound observer execution and a completed traversal, but **not useful/full VS Code editor-text extraction**.
- Evidence target is the exact bundle ID `com.microsoft.VSCode`; the result includes a process ID/instance identity. Source inspection of `macos_accessibility_observer.swift` confirms the observer resolves the running process by bundle ID and reads that process's own `AXFocusedWindow` without calling an application activation/focus API. Returned element flags show `focused: false`. This is consistent with the requested read-only/no-activation behavior, but the output alone is not a system-wide audit of every focus transition.
- Evidence remains explicitly `local_source_untrusted_content`; no trust promotion is implied. Opaque observation ref: `G9dgaLkOUy7IKtQ_em8nYuk9b9KZU1NItNi9jMVHbOI`; content SHA-256: `f014d7e704c38bccc29fe22182453272a47f9aaa598d0656addf8a0b89a9c37f`.
- This live run closes the previous proposal-admission gap and demonstrates a real Backend Observer result. It does not establish complete visible-text fidelity, Desktop/macOS E2E acceptance, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — VS Code AX child-traversal failure visibility (FOCUSED LOCAL VALIDATION PASS)

- Investigation found that the Swift observer treated every unsuccessful AXChildren read or malformed child value as an ordinary leaf. This could silently omit a subtree while still returning traversal completeness complete; the supplied live result does not contain per-node AX status codes, so this is a plausible failure mode, not a confirmed cause of that specific sparse capture.
- Changed the observer to treat .noValue as a normal leaf and mark traversal truncated for other AXChildren errors or malformed child values. This improves completeness reporting; it does not itself recover missing editor text.
- Source/test commits: a1ac289f1ac857ef3c88f2d51d93b99761947e3e, 31c72a5d59ed3d962958eb10e5e934206384c365.
- Developer-reported local validation from backend/: pytest -q tests/test_macos_accessibility_observer.py — 15 passed, 1 skipped; swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift — completed with no reported errors.
- No focus change, click, typing, activation or app-setting mutation was performed; AXEnhancedUserInterface was not enabled. Next gate: repeat the same read-only VS Code observation and inspect its status and captured text. If it remains complete but sparse, investigate successful/empty AX child results without changing app state.
- This validates focused regression tests and Swift type-checking only; it does not establish a fix for editor-text extraction or full CU-A acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Strict read-only UI observation is terminal in Desktop

- Repeated approval prompts were traced to Desktop continuing model inference after a successful `observe_ui_text` Action. The model then proposed the same observation again, producing a second approval and a second real Observer execution.
- Desktop now treats `observe_ui_text` as terminal only when the original user prompt is explicitly strict read-only visible-UI-text observation and prohibits Launch/Activate/Focus/click/type/key/mutation/window switching. The result is shown as final feedback; no follow-up model inference or second Action proposal is issued.
- Ordinary `observe_ui_text` remains eligible for continuation in compound launch-and-interact workflows. `observe_running_applications` retains its existing terminal behavior.
- Source commits: `fff12a0b589ec7fbfd33cc0c7ed232170b5dcbf7`, `5c970c2acc0690401baedb92ae0991fd3f89b3fb`; regression test: `1b6606651520f10bddb848ba3346322ca773dc28`.
- Developer-reported local Flutter test: `flutter test test/native_inference_service_test.dart` — **49 passed**. The subsequent formatter command reported **3 files changed**; this is not a clean no-change formatter check, and the test was not rerun after formatting. Checkout SHA was not supplied.
- Next: rerun the same strict read-only VS Code request and confirm exactly one approval/observation. Editor-text extraction remains a separate open issue; the last supplied live result contained only `myagent` twice. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Post-format Flutter regression rerun (DEVELOPER-REPORTED PASS)

- After the formatter changed the three specified Desktop files, the developer reran `flutter test test/native_inference_service_test.dart` from `desktop/`.
- Supplied terminal result: `00:00 +49: All tests passed!`
- This closes the previously noted post-format focused Flutter-test rerun. The formatter's three local file changes are preserved. No exact checkout SHA was supplied, and this remains focused unit/regression evidence rather than Desktop/macOS E2E or live VS Code AX-content acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## ADR-080 CU-F Workspace Operation approval UI (SOURCE COMMITTED; VALIDATION NOT RUN)

Desktop now has a dedicated `WorkspaceOperationService` for the authenticated `POST /api/v1/computer-use/workspace-operations/list` and exact-digest `/decision` endpoints. `ConversationTimeline` renders Workspace Operation records in a separate approval card, distinct from Computer Use application Operations. The card presents the immutable intent, bounded Action descriptions or fixed Python/pytest target, deadline and status; only `awaiting_user_approval` records expose Approve/Reject. The decision response is checked against the exact Operation, Request, Conversation, digest and requested terminal decision. Approval records consent only: the UI does not dispatch an Action or launch a test process.

Regression source: `desktop/test/workspace_operation_service_test.dart` and `desktop/test/widgets/workspace_operation_approval_test.dart`. Formatting, Flutter tests, analyzer and Desktop runtime validation were NOT RUN. CU-F remains in progress; no PASS is claimed.



## 2026-12-02 — CU-F Desktop Workspace Operation response identity validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

WorkspaceOperationService.list now validates every returned record before exposing it to the conversation UI. The record's Operation ID, Approval ID and digest must have their canonical formats; Request ID and status must be valid; the top-level Conversation ID must equal the requested Conversation; and the immutable envelope must repeat the exact Operation and Conversation identities. The status allowlist includes the persisted terminal cancelled state and rejects unknown future values until the Desktop contract is deliberately updated.

The decision response now passes the same structural/identity validation and must additionally match the exact Operation ID, Request ID, Conversation ID, Approval ID, digest and requested decision. This remains an authenticated approval-ledger transport only; it does not dispatch Workspace Actions or tests.

Regression coverage added for cross-Conversation records, mismatched envelope binding, unknown statuses, accepted cancellation, and mismatched digest/Approval ID in decision responses. Local dart format, Flutter tests and analyzer have NOT RUN in this environment.

Follow-up: immutable envelope validation also requires its Request ID to match the top-level record. A regression now rejects a nested Request mismatch before the record reaches the UI.
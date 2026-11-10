## 2026-11-10 — ADR-076 Operation approval UI implementation (FOCUSED LOCAL VALIDATION PASS)

- The local Computer Use output contract now requests one `computer_use_operation` envelope for goals expressible solely through the current launch/focus Operation descriptor catalogue. Unsupported effects retain the legacy Action proposal path.
- Desktop sends the untrusted proposal body to the authenticated Operation create API; the Backend constructs the canonical envelope and owns all identities/digest/policy checks.
- Conversation Timeline reloads durable Operations by conversation and displays their full bounded intent/scope. One pending Operation has one Approve and one Reject control, regardless of its constituent Action count.
- Approval does not trigger Action admission or native dispatch. Rejection closes the request's Computer Use session. The next batch must implement Action admission/execution orchestration under the approved envelope without repeated approval prompts.
- Focused widget/parser tests were added; local format/test/analyzer validation is pending.
- The previous per-Action approval UI remains for legacy effects outside the current Operation descriptor catalogue.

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

> **ADR-073 supersession:** Any older image/screenshot attachment or `READ_SCREEN` instructions in this document are historical and must not be used. Computer Use ingress and model interaction are text-only; `OBSERVE_UI_TEXT` is the supported observation action. Keep both execution flags disabled.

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

The current ADR-073 Chat path supports Local Ollama and bundled GGUF. Provider/WebView attachment/proposal integration are not connected. The UI is a review surface; OS Action execution remains disabled.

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

The card explicitly states that approval only records a review decision. No action runs after pressing Approve or Reject in CU-03.

## Local validation

Run from `desktop/`:

```bash
dart format lib/main.dart lib/services/native_inference_service.dart lib/services/task_service.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart
flutter test test/widgets/conversation_timeline_test.dart
flutter test test/services/native_inference_service_test.dart
flutter analyze
```

Manual macOS validation must confirm proposal display, separate decisions, persistence after reopening a conversation, and absence of OS interaction.


## CU-04C execution client boundary — 2026-11-01

Flutter now has authenticated service-layer calls for one approved proposal's Execute request and durable execution-Status read. Both enforce the Backend's current fail-closed contract (`execution_enabled: false`). The API/runtime remains disabled; these methods do not grant permission to execute OS actions. No Computer Use execution-cancellation endpoint is exposed; the existing Chat Task cancellation path must not be represented as proof that an already-started OS operation stopped. Proposal-card execution-state presentation and end-to-end wiring remain pending local integration validation.

## ADR-073 Batch 6 — text-file ingress and disclosure review (2026-11-04)

- The Composer attachment control is available for Computer Use with a selected Local Ollama model only. GGUF, remote/WebView Providers and ordinary Chat do not accept this ingress.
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

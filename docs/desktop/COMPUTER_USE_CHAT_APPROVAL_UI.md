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

The current CU-03 Desktop path supports Local Ollama/GGUF Chat only. Provider/WebView proposal extraction is not connected. The feature is a review surface, not an OS execution feature.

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

The supported action names exposed to the model are `launch_application`, `focus_application`, `close_application`, `read_screen`, `click`, `type_text`, and `press_key`. The Backend applies its own allowlist, policy and macOS parameter validation; client parsing is not a trust boundary. Malformed or rejected proposals fail closed. Plain-text responses remain ordinary Chat responses.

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

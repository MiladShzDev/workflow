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

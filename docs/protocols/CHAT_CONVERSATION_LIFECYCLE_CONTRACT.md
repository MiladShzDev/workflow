# Chat Conversation Lifecycle Contract

**Status:** SOURCE COMMITTED; LOCAL VALIDATION PENDING
**Scope:** Ordinary Chat conversation creation, persistence and History visibility.

## 1. Lifecycle

1. Opening the Desktop app loads existing conversations but does not create a new Backend conversation.
2. Selecting **New Chat** resets the active Chat UI to an ephemeral, in-memory draft. It does not call the conversation-create API and does not add an entry to History.
3. Typing a prompt, opening the Composer, selecting/removing an attachment, or changing a model assignment does not create a persisted conversation.
4. The first valid user submission creates the Backend conversation lazily. The created conversation ID is bound to that active draft and the submitted operation is dispatched through the existing Chat path.
5. Subsequent messages reuse the same conversation ID. Opening a saved conversation continues to use its persisted ID and transcript.
6. If creation completes after the user has already navigated to another draft/conversation, the stale newly-created record is deleted rather than attached to the wrong UI state.
7. History lists only conversations with at least one persisted message. Existing empty records are hidden, not destructively deleted.

## 2. Persistence boundary

- Conversation creation is not itself a user operation and must not create a History item.
- A valid submitted message/operation is the persistence boundary. A selected attachment is still transient until the user submits it.
- Existing message append, task correlation, transcript loading, image asset ownership and Computer Use session contracts remain unchanged.
- Failed or rejected attempts must not be represented as successful assistant turns. A conversation with a persisted user turn may remain available as a record of the attempted operation.

## 3. Message copy, edit and regeneration

- Every non-empty user or assistant text message exposes a compact icon-only Copy action beneath its text. The action has no persistent text label; its localized tooltip appears on pointer hover. Copy writes the displayed message text to the system clipboard; internal image-asset markers are not included.
- User text messages with a persisted `message_id` expose a compact icon-only Edit action beneath the message. Its localized tooltip appears on pointer hover; no persistent text label is shown. Editing opens an inline text editor at that message; it does not populate or use the Composer. **Cancel** closes the editor without changing the transcript.
- **Send** first validates that the selected execution route is available, then calls the conversation lifecycle API to truncate the transcript from the selected user message onward. The selected message and every later transcript message are removed atomically; the edited prompt is then submitted as a new user turn through the existing model-routing path.
- The in-memory transcript is truncated to the same prefix before inference, so the regenerated response receives only earlier conversation context plus the edited prompt. Later user and assistant turns are not retained in History.
- Editing is unavailable while a request is running, while a Composer attachment is pending, for attachment-backed text that cannot be reconstructed from the transcript, and for transcript suffixes linked to Computer Use operations/proposals. This prevents accidental attachment loss and repeated Computer Use execution.
- Message truncation does not delete independently owned Chat image assets or Computer Use records. Computer Use-linked ranges are blocked rather than partially deleting their operation history.

## 4. Validation

Desktop validation must verify app startup and New Chat do not create records, and that the first valid submission creates exactly one History entry. Backend store tests must verify empty records are excluded while conversations containing messages remain visible. Local validation and macOS manual verification are pending; see `docs/history/VALIDATION_LOG.md`.

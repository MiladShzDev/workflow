# Local inference request cancellation

**Status:** FOCUSED LOCAL TESTS PASS (USER-REPORTED) · FULL / DEVICE ACCEPTANCE PENDING  
**Current source tip after analyzer follow-up:** `7d228c63d0fffbc9c1f42058434282cc5b93017c`

## Scope

This contract covers cancellation of a single in-flight Desktop Chat request for:
- Provider-backed Chat requests already admitted through the Task API.
- Local Ollama inference.
- Local GGUF inference through the bundled `llama.cpp` process.

It does not enable Computer Use OS Action execution and does not change proposal approval semantics.

## Request identity and lifecycle

1. Desktop creates one opaque request ID for the user turn and persists the user message with that ID in the conversation store.
2. Local Ollama/GGUF generation sends that request ID as `request_id`. Ordinary Local inference sends no Computer Use provider/conversation metadata; the Backend resolves the conversation from the persisted request-message mapping.
3. Backend registers the Local request in the existing `RequestStateManager` as `queued`, then transitions it to `running` before awaiting inference.
4. Desktop cancellation reuses `POST /api/v1/task/{request_id}/cancel`. The Task API transitions the exact request to `cancelled` and signals the active Local inference handler through `LocalInferenceCancellationRegistry`.
5. Completion and cancellation race through the same persisted request lifecycle. A terminal request cannot be cancelled, and a cancelled request cannot later be marked completed by the inference handler.

## Runtime behavior

- Ollama: cancellation cancels the in-flight HTTPX coroutine and closes the request-side connection. It cannot roll back model computation that may already have occurred in the Ollama daemon.
- GGUF: cancellation kills the exact tracked `llama.cpp` child process and awaits process cleanup. No shell is used.
- The registry is request-scoped and removes entries only when the exact registered handler exits.
- Desktop reports cancellation only after the Task API confirms the same request ID is in `cancelled` state. A bounded retry handles the short interval between the UI initiating a Local request and the Backend registering it.
- Late inference results/errors are ignored by the Desktop UI after confirmed cancellation.

## Safety and failure semantics

- Cancellation is best-effort with respect to underlying model computation; it is not rollback.
- Cancellation of a terminal/completed request is rejected.
- An unconfirmed/failed cancellation leaves the UI request active and displays an error; the UI must not claim success.
- The request ID is never treated as a provider instruction or executable authority.
- Computer Use proposal output remains untrusted and separately reviewed. Execution remains disabled by Backend composition.

## Validation

Developer-reported focused local validation passed:
- Backend: **41/41** across `test_local_inference_cancellation`, `test_task_api_cancellation`, and `test_native_inference_api`; Backend `compileall` completed without errors.
- Flutter: **63/63** across NativeInferenceService (26), TaskService (35), and AgentHome cancellation widget (2).

The test evidence establishes the named test modules/targets only. Two additional mocked GGUF tests now cover child kill/reap on coroutine cancellation, including the already-exited-process case; these new tests have NOT yet been run. Unit tests do not independently establish real Ollama daemon interruption or on-device GGUF child-process termination. Those runtime behaviors still require manual macOS acceptance. Flutter analyzer previously reported 34 warning/info findings; a source cleanup was committed afterward, but analyzer and tests have not yet been rerun against that cleanup.

See `docs/history/VALIDATION_LOG.md` for exact commands and scope. Full Backend/Flutter suites, macOS Debug/Release builds, real local-provider cancellation, and Workspace regression remain pending.

# Desktop Task Result Presentation Contract

## Purpose

The task execution viewer presents the final response already persisted by the canonical backend task lifecycle. Desktop is a read-only projection and does not infer or alter execution state.

## Result source

- The viewer reads the result from `request.data.execution.result`, matching the Task API's canonical execution response shape.
- A legacy `request.data.result` string may be displayed when the nested execution result is absent.
- Response-only results are also discovered recursively inside the task lifecycle envelope when `response_completed` or a `chat`/`question` interaction marker is present. This accommodates API wrappers without treating arbitrary nested strings as user-facing output.
- Missing, non-string, or blank result values are omitted rather than replaced with prompt text or inferred content.
- The internal MYAGENT Natural Language Understanding prompt is not user-facing output and must not be displayed as a task result.

## Lifecycle and authority

- Backend RequestStateManager remains authoritative for task status and persisted response.
- Desktop may refresh task details through the existing Task API and render the returned result.
- Rendering a result does not authorize an Action or imply verification.
- Action execution remains behind the canonical ActionProtocol, ActionValidator and ActionExecutor boundaries.

# Desktop response-only envelope fallback — validation record (2026-10-21)

## Scope

Fix the Desktop presentation boundary where a successful Provider CHAT/QUESTION response can be nested under the task lifecycle response envelope and omitted by the task result viewer.

## Source evidence

The user-provided macOS log for request `f3fcf5ab-b78e-4ea3-ada9-17062965b20c` records a completed ChatGPT SSE capture, 12,070 extracted response characters, and `E2E SEMANTIC_ACCEPTED` / `E2E SEMANTIC_DONE`. The user reports the Provider itself displayed the recipe and images, while MYAGENT displayed no answer.

## Changes on main

- `desktop/lib/screens/task_execution_viewer.dart`: recursively detects a response-only envelope and finds its non-empty, non-semantic result when response markers occur on an ancestor object.
- `desktop/test/screens/task_execution_viewer_test.dart`: adds a widget regression for a task-level `response_completed` wrapper with a nested Provider result.
- `docs/desktop/TASK_RESULT_PRESENTATION_CONTRACT.md`: documents the supported nested envelope.
- `docs/history/CHANGELOG.md`: records the implementation and validation status.

Commits:
- Implementation: `a02ffd9208797da232e626f56038022acd321573`
- Regression test: `ee39eed7facfa3267795d52d520b3290d915a2c3`
- Contract: `25eb549f2feb4b1ecc3ef9f5862a38391b2fe909`
- Changelog: `d0aa46459943cbf4474a7860ac4728fff8a7c1f5`

## Validation

- Repository source inspection: PASS (relevant viewer, test, TaskService, ExecutionEngine, and presentation contract reviewed).
- Automated Flutter test: NOT RUN by assistant (no developer-machine Flutter runtime available in this session).
- Dart format / Flutter analyze: NOT RUN by assistant.
- Real macOS Provider → Backend → MYAGENT E2E: NOT YET VERIFIED after this fix.

## Status

**IMPLEMENTED — VALIDATION PENDING.** Do not mark Phase 25.7 accepted. The developer must pull `main`, run the focused widget test, and repeat the same real macOS request to confirm the complete answer is visible in MYAGENT. If the UI remains blank, capture the canonical `GET /api/v1/task/<request-id>` JSON payload (with private response text redacted) to determine whether the backend persistence envelope differs from the supported forms.

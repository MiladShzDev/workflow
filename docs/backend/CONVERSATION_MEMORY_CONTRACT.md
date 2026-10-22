# Conversation Memory Contract

**Status:** Backend persistence/API foundation implemented; provider-loop and Desktop integration pending.

## Boundary

Conversation transcripts are separate from ProjectContext, task history, provider connection sessions, and the existing mission/task/provider memory store. This contract does not create a parallel agent execution path. Existing task execution remains on FastAPI → Agent Core / TaskRunner → Provider Router.

## API

- POST /api/v1/conversations — create a conversation with stable ID.
- GET /api/v1/conversations — list non-archived conversations by default; bounded pagination.
- GET /api/v1/conversations/{id} — explicitly open and return transcript.
- PATCH /api/v1/conversations/{id} — rename.
- POST /api/v1/conversations/{id}/archive — archive/unarchive.
- DELETE /api/v1/conversations/{id} — delete transcript.
- POST /api/v1/conversations/{id}/messages — append user/assistant/system message with status.
- POST /api/v1/conversations/{id}/context — assemble recent completed/partial messages within a character budget.

## Persistence and isolation

Records are stored in data/conversations/{conversation_id}.json. Writes use a temporary file and atomic replacement. IDs are server-generated UUID hex strings and validated before path use. Context is loaded only for the requested conversation ID; there is no implicit cross-conversation or project-context inheritance. Failed/cancelled/pending messages remain in transcript but are excluded from model context. Context assembly takes newest eligible turns first and respects a bounded character budget.

## Remaining integration gate

This is the durable storage/API slice, not yet end-to-end Chat memory. Desktop composer still submits through POST /api/v1/task and does not provide a conversation ID. Provider response lifecycle is not yet connected to append user/assistant turns or call the context assembler. Do not claim Chat remembers follow-up turns until integration and tests are complete.

Before enabling it in Desktop: (1) add optional conversation ID to request correlation for CHAT/QUESTION only; (2) persist user turn and associate it with request ID; (3) persist assistant response exactly once on terminal response, including failure/cancel status; (4) inject only that conversation's bounded history into the response-only Provider interaction, never into operation/project planning by default; (5) test restart persistence, continuity, isolation, budget, deletion, failed/cancelled turns and routing; (6) connect New Chat/history UI. No UI-only fake memory.

## Validation

Focused unit tests were added but not executed. API-level and provider/Desktop end-to-end validation remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

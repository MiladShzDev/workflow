# Chat Context and Memory Audit

**Date:** 2026-10-22  
**Status:** SOURCE AUDIT COMPLETE — CHAT MEMORY NOT IMPLEMENTED / NOT VERIFIED  
**Scope:** Existing Desktop Chat/task-entry path and backend context/memory/session abstractions. No WebView/Bridge changes.

## Finding

The current Desktop surface is not backed by a dedicated conversation/session API. The composer calls `TaskService.queueTask(text)`, which posts `{"task": text}` to `POST /api/v1/task`. It receives a task request ID and follows task lifecycle/status. The UI's “New Chat” action clears the composer and selected task/execution; it does not create a conversation record or restore a conversation transcript.

The backend has context and memory components, but they do not establish persistent per-conversation Chat memory:

- `backend/agent/memory.py` defines typed memory entries and `BoundedMemoryStore`. Supported scopes are `MISSION`, `TASK`, and `PROVIDER`; there is no conversation/chat scope. The provided store is process-memory only and has no durable storage adapter in this module.
- `backend/agent/context/project_context.py` and `backend/agent/storage/context_store.py` persist project-oriented context (project metadata, tasks, decisions, changed files and provider events) to JSON files. This is project/work context, not a chat transcript or cross-turn conversational context.
- `backend/agent/providers/core/session_manager.py` tracks attached provider objects and persists provider connection metadata (provider, connected flag, login time). It does not persist user/assistant turns or a conversation context window.
- `GET /api/v1/task/history` returns task history and metadata. It is execution/task history, not a chat conversation list with turn-level messages. The existing title/annotation/archive metadata does not provide a transcript or conversational continuity.
- The Desktop Chat entry point sends each submitted prompt through the task API. The inspected call path does not pass a conversation ID or explicit chat history/context.

## Conclusion

**There are context/memory mechanisms in the project, but source evidence does not show that the Chat section currently has persistent conversational context memory.** Existing project context, task history, and provider connection state must not be presented as chat memory.

The current `BoundedMemoryStore` should also not be mistaken for durable user memory: it is bounded in-process storage and its scopes do not include conversations. It may support agent-domain work later, but it is not wired as Chat memory by the inspected UI/API path.

## Recommended implementation boundary

Before exposing “memory” as a Chat feature, implement a dedicated conversation contract through the existing FastAPI → Agent Core → Provider Router path (not a parallel execution path):

1. Conversation identity and lifecycle: create/list/open/rename/archive/delete conversation, with stable conversation IDs and ownership/scope rules.
2. Durable turn storage: ordered user/assistant messages, timestamps, response status, and safe handling of partial/failed/cancelled turns.
3. Context assembly: include only the selected conversation's relevant recent turns under an explicit token/size budget; keep Project/Task context separate and include it only through deliberate routing.
4. Optional long-term memory: separate from transcript history, explicit and inspectable facts with source/provenance, scope, confidence, bounded retrieval, and user controls to inspect/correct/delete. Do not silently promote arbitrary chat content into durable memory.
5. Isolation and privacy: new conversation means no inherited prior transcript unless the user explicitly chooses a continuation; prevent context leaking across conversations, projects, or providers.
6. UI: conversation history and new-chat behavior should be wired to real backend persistence. Until then, avoid claiming history or memory functionality.
7. Tests: backend API contract tests for isolation, persistence/reload, truncation/budgeting, deletion, provider routing and failure cases; Desktop tests for loading/empty/error states and switching conversations.

## Validation status

This was a source-level repository audit only. No tests, Flutter analyzer/formatter, database integration checks, or live end-to-end runs were executed as part of this audit. Phase 25.7 remains OPEN / NOT ACCEPTED.

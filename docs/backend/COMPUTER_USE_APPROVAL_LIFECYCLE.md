## CU-04B — Local Desktop caller authentication

Computer Use API routes now depend on `require_local_desktop_client`:

- Header: `Authorization: Bearer <64 lowercase hex chars>`.
- Secret: `MYAGENT_LOCAL_CLIENT_TOKEN`, exactly 256 bits encoded as hex.
- Missing/malformed Backend configuration returns HTTP 503 (`LOCAL_CLIENT_AUTH_NOT_CONFIGURED`).
- Missing/incorrect caller token returns HTTP 401 (`LOCAL_CLIENT_UNAUTHORIZED`); comparison uses `hmac.compare_digest`.
- `GET /auth-check` is protected by the same dependency and is used by Desktop readiness checks.

Packaged macOS launch creates a cryptographically random token in the native AppDelegate, supplies it to the child Backend environment, and returns it to Flutter only over the app's private MethodChannel. The token is kept in Dart process memory and attached only to Computer Use API calls; it is not sent to WebView content or written to logs.

Debug mode continues to use an externally launched Backend. Export one shared token before starting both processes:

```bash
export MYAGENT_LOCAL_CLIENT_TOKEN="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
# Start Backend and Flutter from this shell so both inherit the same environment.
(cd backend && python3 -m uvicorn main:app --host 127.0.0.1 --port 8765) &
BACKEND_PID=$!
(cd desktop && flutter run -d macos)
kill "$BACKEND_PID"
```

This is a Computer Use API caller-authentication boundary, not general authentication for every Backend route. A compromised process running as the same macOS user may be able to interfere with the app or inspect process memory. The JSON approval store remains single-process only. No OS execution endpoint is enabled.

# Computer Use Chat Approval Lifecycle — Backend

## Scope

This document describes the CU-03 review lifecycle and the CU-04A durable approval-consumption state machine. It does not define or enable OS execution.

## API

All routes are under `/api/v1/computer-use`:

- `POST /proposals`: admit one model-proposed action.
- `GET /proposals?conversation_id=...`: list persisted proposals for one conversation.
- `POST /proposals/{proposal_id}/decision`: record `approved` or `rejected`.

Proposal creation requires schema version 1, `computer_use_enabled=true`, a valid conversation, and a `request_id` already persisted on a user message in that conversation. The action is canonicalized through `ActionProtocol.normalize_many_strict`, then checked by `ComputerUseEngine.validate_proposal_request`. This path performs no OS side effects.

A proposal that is actually persisted returns HTTP `201`. A fail-closed non-admission outcome such as `computer_use_disabled` returns the route's normal HTTP `200` response with `success=false`; it must not be represented as a newly created resource.

## Durable record

`ComputerUseApprovalStore` stores one JSON record per proposal under `backend/data/computer_use_approvals`. Writes use temporary files, fsync and atomic replacement. The store is bounded to 5,000 records and 16 KiB of canonical action parameters per proposal.

The version-1 SHA-256 digest binds:

- request and conversation identities;
- selected provider and model identifiers;
- canonical action name and parameters;
- timeout and trusted destructive classification.

The model cannot set the destructive classification. The current policy rejects `close_application`; other supported actions are still subject to the adapter-specific proposal validator and an explicit per-action review decision.

## Lifecycle and concurrency

- New records start as `pending_approval`.
- Approve/reject requires the exact digest and conversation identity.
- Repeating the same decision is idempotent; a conflicting decision is rejected.
- Expired `pending_approval` and `approved` records transition to `expired` and cannot be approved or claimed.
- A request-scoped idempotency key returns the original record only when the digest matches.
- A process-local reentrant lock serializes operations within the single Backend process. Multi-worker/multi-process storage is not supported by this JSON store; do not deploy multiple Backend workers against this approval directory.
- Cancelling the owning Chat request invalidates all of its unconsumed proposals (`pending_approval` and `approved`) as `cancelled`. This hook currently covers the Task API-backed Chat cancellation lifecycle; the separate Local Ollama/GGUF generation cancellation path is not yet unified with Task cancellation. The task-cancel endpoint performs this transition; terminal-status polling and Backend startup reconciliation repeat it idempotently for requests persisted as `cancelled`.
- The decision endpoint independently checks the owning request state and refuses a late approval after cancellation, even if a prior invalidation attempt could not complete. Proposal admission also refuses late submissions for a Task-backed request already marked `cancelled`. It rechecks the owning request after persistence and invalidates the just-created record if cancellation raced admission. Rejected and expired proposals are not rewritten; an approval that has not been consumed is invalidated with its parent request.

## Security boundary and limitations

- Provider output is untrusted and never reaches an execution method directly.
- ActionProtocol, ComputerUsePolicy, adapter capability and macOS proposal parameter checks run before a proposal is stored.
- The current API binds proposal decisions to a conversation and digest, but it does not yet implement a cryptographic local-client/session identity or full caller authentication.
- CU-04A adds a state-only `claim_for_execution` transition (`approved` → `executing`) bound to the exact digest, request, conversation, provider and model identities. The claim returns a private execution token that is omitted from public proposal records. `finish_execution` requires that token and records `succeeded`, `failed` or `unknown`; repeating the same terminal result is idempotent and conflicting outcomes are rejected.
- Backend startup changes leftover `executing` records to `unknown` (`interrupted_by_restart`). Such records are never automatically replayed because the OS side effect may already have occurred before the process stopped.
- Provider/WebView proposal extraction and full local-client/session authentication remain future work. The claim state machine is not yet connected to an OS execution endpoint. Cancellation invalidation is implemented for the owning Task's `cancelled` state; Local Ollama/GGUF cancellation remains a separate integration gap.
- **No execute endpoint exists.** An `approved` record can now be atomically consumed into an `executing` claim, but no caller currently consumes it and no OS adapter is invoked by the store. Keep OS Action execution disabled until local-client/session authorization, trusted runtime integration, observation/verification, cancellation semantics and local acceptance tests are complete.

## Local validation

Run from `backend/`:

```bash
python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_execution_claim tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter tests.test_main_lifespan -v
python -m compileall api
python -m unittest tests.test_computer_use_contract tests.test_computer_use_execution_orchestration tests.test_action_executor_contract -v
python -m compileall agent api
```

These commands are required local validation; source commits alone are not a PASS.

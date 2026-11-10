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

> **Current Source status (2026-11-04):** The router has authenticated proposal and Execute/Status routes; AgentContainer constructs the typed execution use case. Local Ollama Chat registers the Computer Use request identity in RequestStateManager through `register_local_computer_use_request`. However, the API still constructs the use case with `enabled=False`, so an approved proposal cannot dispatch an OS Action. Packaged macOS/TCC, Release entitlement behavior and live Local Ollama Action acceptance remain incomplete. Older statements below that Local request identity registration is absent are superseded. Full audit: `docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md`.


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
- The current API binds proposal decisions to a conversation and digest and requires the authenticated native Desktop caller through `require_local_desktop_client` with the configured 256-bit Bearer token. This is an API caller-authentication boundary, not general Backend authentication or protection from a compromised same-user process.
- CU-04A adds a state-only `claim_for_execution` transition (`approved` → `executing`) bound to the exact digest, request, conversation, provider and model identities. The claim returns a private execution token that is omitted from public proposal records. `finish_execution` requires that token and records `succeeded`, `failed` or `unknown`; repeating the same terminal result is idempotent and conflicting outcomes are rejected.
- Backend startup changes leftover `executing` records to `unknown` (`interrupted_by_restart`). Such records are never automatically replayed because the OS side effect may already have occurred before the process stopped.
- Provider/WebView proposal extraction remains future work. The claim state machine is now consumed by a typed one-Action execution use case exposed through authenticated Execute/Status routes; the route composition keeps that use case disabled. Cancellation invalidation is implemented for the owning Task's `cancelled` state; Local Ollama/GGUF cancellation remains a separate integration gap.
- **Execute/Status endpoints exist but OS execution remains disabled.** The authenticated Execute route delegates to the typed one-Action use case, which is constructed with `enabled=False` in the current API composition. An approved record therefore cannot trigger an OS adapter call through the public route. Keep OS Action execution disabled until request identity integration, trusted runtime/policy composition, observation/verification, adapter cancellation semantics and local macOS acceptance tests are complete.

## Local validation

Run from `backend/`:

```bash
python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_execution_claim tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter tests.test_main_lifespan -v
python -m compileall api
python -m unittest tests.test_computer_use_contract tests.test_computer_use_execution_orchestration tests.test_action_executor_contract -v
python -m compileall agent api
```

These commands are required local validation; source commits alone are not a PASS.


# CU-04C — Trusted single-Action Execution Runtime contract

**Current status (2026-11-01):** The typed single-Action use case/coordinator is composed through AgentContainer. Authenticated Execute and execution-Status routes exist. The API composition passes enabled=False, so these routes cannot dispatch OS Actions. Local Chat request identity is not yet registered as a valid RequestState for execution, and the Flutter conversation UI does not yet provide the complete execution lifecycle. This status supersedes the historical design-only boundary below; historical implementation notes remain evidence of earlier stages.

## Current repository boundary

The current implementation contains the following connected and unconnected pieces:

- `ComputerUseApprovalStore.claim_for_execution()` atomically changes an approved record to `executing`, binds the claim to the proposal digest and request/conversation/provider/model identities, and returns an internal `execution_id`.
- `finish_execution()` fences terminal result writes with that execution ID and supports idempotent same-outcome retries. Startup recovery changes interrupted `executing` records to `unknown`; it never replays them.
- `ComputerUseEngine.execute()` delegates a validated request to the injected platform adapter. `ActionExecutor` is the canonical Action validation/registry boundary.
- backend/api/computer_use_approvals.py exposes authenticated proposal create/list/decision, Execute and execution-Status routes. The Execute route is connected to the typed use case, but the API composition sets enabled=False; no OS Action is dispatched.

The JSON approval store uses a process-local lock and atomic file replacement. It is not a cross-process transactional claim service. Keep the Backend single-process while this storage implementation is in use.

## Required execution flow

`Authenticated Desktop caller → execution admission → persisted request/cancellation check → approval claim → immutable Action reconstruction → ActionExecutor/ActionValidator → ComputerUseEngine → trusted platform adapter → terminal result persistence → response`

1. The caller must pass the existing local Desktop Bearer dependency. WebView/provider content must never receive the credential or call the execution boundary directly.
2. Resolve the proposal server-side. Do not accept action name, parameters, provider/model identity, timeout or destructive classification from the execute request body.
3. Re-check conversation and request identity and reject a cancelled or terminally ineligible parent request. Local Ollama/GGUF cancellation unification and stronger user/session ownership remain separate prerequisites.
4. Claim exactly one proposal using the stored digest and all four stored identities. Persist `executing` before any adapter side effect.
5. Reconstruct exactly one canonical `ActionRequest(name="computer_use")` from the stored record and pass it through the existing `ActionExecutor` validation/registry path. Do not invoke the adapter from the API route.
6. Execute one Action only. Do not pass an approved proposal into `ComputerUseExecutionOrchestrator`, `IDEWorkflowComposer`, or another multi-step workflow: one approval must never authorize subsequent Actions.
7. Persist `succeeded` or `failed` using the exact internal execution ID. If the process loses certainty after claim or side-effect start, persist/retain `unknown`; never automatically retry or replay it.
8. Return a bounded, sanitized result envelope. Do not return the internal execution ID, Bearer token, arbitrary process output, screen bytes or sensitive application content without an explicit product-level data contract.

## Lifecycle and cancellation semantics

- Before claim: cancellation/expiry/rejection prevents execution.
- After claim but before adapter start: cancellation may stop dispatch and record a known non-execution failure only if the runtime can prove no side effect began.
- During adapter execution: cancellation is best-effort. A confirmed stop may be reported as cancelled only after the adapter/process boundary proves termination; otherwise the outcome is `unknown`.
- A timeout does not imply rollback. Side effects may already have occurred; do not re-run the Action.
- Restart while `executing` remains `unknown`, consistent with current recovery behavior.
- A separate observation such as `read_screen` is itself a Computer Use Action and must have its own proposal and approval. Verification must not silently perform unapproved OS reads or inputs.

## Runtime requirements before implementation

- A single bounded execution coordinator with explicit per-action task identity, concurrency limit, total/action deadline and cancellation handle.
- Non-blocking integration with FastAPI. The current synchronous adapter/process calls must not block the event loop; cancellation of an awaiting coroutine must not be mistaken for termination of the underlying OS operation.
- Adapter cancellation must report whether termination is confirmed. The base adapter currently returns `False`; macOS cancellation behavior must be implemented and tested before claiming cancellability.
- One authoritative execution path through `ActionExecutor` → `ComputerUseEngine` → injected adapter. No parallel API-level adapter or ProcessManager authority.
- A result schema that distinguishes completed, failed, cancelled-confirmed and unknown; current approval storage terminal outcomes are only `succeeded`, `failed`, and `unknown`, so any cancelled terminal state requires an explicit schema/state-machine decision before coding.
- Startup recovery, duplicate request handling, concurrent claim races, capacity limits, malformed/corrupt records and partial-write behavior covered by tests.
- Single-process deployment enforcement until the approval store is replaced by a cross-process transactional store.

## Non-goals and safety gates

- No arbitrary shell, arbitrary executable, provider-selected adapter, batch execution, automatic retries, privilege escalation or permission bypass.
- Do not reuse Workspace context as an implicit Computer Use authority. The existing macOS terminal boundary is Workspace-rooted and allowlists only `flutter`/`dart`; it is not a general Chat execution runtime.
- Keep execution disabled until local Backend tests, Flutter/API integration tests, macOS permission/adapter tests and success/failure/cancellation/timeout/restart acceptance all pass.
- This contract is a design baseline only. It adds no endpoint, worker, adapter behavior or execution capability.



## 13. Trusted execution of an admitted Operation Action

The internal `OperationActionExecutionUseCase` consumes only an Action ledger entry already in `admitted` state and the exact persisted `RequestStateManager` Operation/Action fence. It must not accept a Provider/client descriptor or reconstruct scope from caller fields.

Execution requirements for the current application-only slice:

1. Re-load the Operation from the durable store and bind approval ID, Operation digest, request ID and conversation ID.
2. Require the RequestState to remain `awaiting_computer_use`, Computer Use enabled, and the exact Operation ID + Action ID fence to be active.
3. Rebuild the descriptor from the durable Operation, current effective engine policy, trusted request state and canonical User intent; compare every descriptor field to the durable ledger entry before dispatch.
4. Dispatch exactly one canonical `ActionRequest(name="computer_use")` through `ActionExecutor` → `ComputerUseEngine` → the registered platform adapter. The current fixed Action timeout is 30 seconds and the coordinator permits one in-flight execution with no pending queue.
5. After dispatch, independently re-query the target application state through the trusted macOS adapter. The read-only `ui.accessibility/verify_application_state` evidence must be request-owned, complete, locally sourced, digest-checked and fresh; helper success or Provider output is not a postcondition attestation.
6. Persist `succeeded` or `failed` only from a verified postcondition. Missing, stale, malformed or unavailable evidence yields `unknown`.
7. Persist the terminal ledger outcome before releasing the exact Action fence. If the outcome write or fence release fails, retain the remaining fence. An unexpected ActionExecutor exception marks the ledger `unknown` and retains the fence because termination is not proven.
8. A verified Action success leaves the parent Operation `executing`; only a separate Operation-level verifier may call the existing terminal attestation store method.

The AgentContainer factory is internal and defaults `enabled=False`. No HTTP endpoint is exposed by this slice. The process gate remains controlled by explicit local macOS operator opt-in; API/Provider payloads cannot change it. Only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION` are currently executable through this Operation path.


**Idempotent execution retry:** the executor resolves the durable Action ledger entry before requiring a live request Action fence. If that entry is already `succeeded`, `failed` or `unknown`, it returns the stored terminal status as a read-only replay and never dispatches again. A non-terminal `admitted` entry still requires the exact active request fence.


## Durable evidence reference on Operation Action outcomes

Verified Action outcomes now persist their evidence bytes and provenance to the separate Operation evidence store before record_operation_action_outcome commits the verified ledger status. The ledger records the returned opaque evidence_id; the evidence store record is bound to Operation ID/digest, request/conversation, Action ID/digest and exact verifier receipt metadata. This makes the Action evidence resolvable after process restart and allows a future Operation verifier to inspect the complete evidence chain.

If evidence cannot be re-read from the request-owned capability registry, its digest differs, or durable persistence fails, the executor records unknown. A durable evidence record alone never authorizes an Operation success transition. The existing terminal finalizer remains inaccessible to callers and still requires a separate independent Operation-level verifier. See COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md.

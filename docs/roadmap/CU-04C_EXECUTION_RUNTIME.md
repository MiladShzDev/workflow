# CU-04C — Trusted Execution Runtime

**Status:** FIRST BACKEND USE-CASE/COORDINATOR SOURCE ADDED · LOCAL VALIDATION PENDING · OS ACTION EXECUTION DISABLED

## Entry criteria

- [x] CU-04A approval claim / finish / startup recovery source exists.
- [x] CU-04B authenticated local Desktop boundary source exists.
- [x] Developer-reported CU-04B local Debug validation is recorded.
- [x] Repository inventory of approval store, ActionExecutor, ComputerUseEngine, macOS adapter, workflow orchestrator and RequestWorker is documented.
- [x] Execution Runtime contract drafted.
- [ ] Contract review and acceptance criteria approved.\n- [ ] Close the RequestStateManager cancellation/admission race with an atomic lifecycle boundary before enabling dispatch.
- [x] Typed single-action execution request/result, bounded coordinator and disabled-by-default use case source added.\n- [x] Direct Backend tests added for canonical ActionExecutor dispatch, replay, digest/identity checks, cancellation and unknown timeout outcomes.\n- [ ] Local validation of the new direct Backend tests.
- [ ] Authenticated execute/status API implemented.
- [ ] Confirmed macOS cancellation and bounded non-blocking execution implemented.
- [ ] Concurrency, replay, crash/restart and failure tests pass locally.
- [ ] Flutter integration and controlled macOS E2E pass locally.
- [ ] Workspace non-regression evidence recorded.

## Architectural constraints

- Exactly one proposal and one explicit approval authorize exactly one Action.
- Server-side proposal data is authoritative; clients cannot submit executable parameters at execution time.
- Claim before side effects; persist result with execution-ID fencing.
- Unknown outcomes are terminal for automatic retry: never replay.
- Dispatch only through ActionExecutor → ComputerUseEngine → trusted injected adapter.
- Do not reuse multi-step workflow orchestration for per-action Chat approvals.
- Keep the approval JSON store single-process only until a cross-process-safe store exists.
- Keep OS Action execution disabled until local validation and macOS acceptance pass.

## Canonical contract

`docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md`

## Next implementation batch

Next: run the direct Backend test module and the approval-store/ActionExecutor regression suites locally; fix any failures. Then close the RequestStateManager cancellation/admission race and validate crash/restart semantics. Do not expose an execute endpoint in the next batch.


## Current implementation boundary

The first use-case slice is source-only and disabled by default. It is not composed into `AgentContainer` and no API route exposes it. The coordinator reserves bounded capacity before consuming an approval and retains capacity for a timed-out worker until its thread exits. Since the existing RequestStateManager does not offer atomic cancellation-versus-execution admission, a narrow race remains and is an explicit enablement blocker.

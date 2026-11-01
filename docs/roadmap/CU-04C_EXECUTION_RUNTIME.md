# CU-04C — Trusted Execution Runtime

**Status:** DESIGN STARTED · IMPLEMENTATION NOT STARTED · OS ACTION EXECUTION DISABLED

## Entry criteria

- [x] CU-04A approval claim / finish / startup recovery source exists.
- [x] CU-04B authenticated local Desktop boundary source exists.
- [x] Developer-reported CU-04B local Debug validation is recorded.
- [x] Repository inventory of approval store, ActionExecutor, ComputerUseEngine, macOS adapter, workflow orchestrator and RequestWorker is documented.
- [x] Execution Runtime contract drafted.
- [ ] Contract review and acceptance criteria approved.
- [ ] Typed single-action execution use case/coordinator implemented.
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

After contract review, implement only the typed execution use case/coordinator and its direct Backend unit tests. Do not expose the execute endpoint in the same batch until the coordinator and state semantics are validated.

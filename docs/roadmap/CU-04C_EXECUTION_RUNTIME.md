# CU-04C — Trusted Execution Runtime

**Status:** DIRECT BACKEND VALIDATION PASS (USER-REPORTED) · EXECUTION STILL DISABLED

## Entry criteria

- [x] CU-04A approval claim / finish / startup recovery source exists.
- [x] CU-04B authenticated local Desktop boundary source exists.
- [x] Developer-reported CU-04B local Debug validation is recorded.
- [x] Repository inventory of approval store, ActionExecutor, ComputerUseEngine, macOS adapter, workflow orchestrator and RequestWorker is documented.
- [x] Execution Runtime contract drafted.
- [ ] Contract review and acceptance criteria approved.\n- [ ] Close the RequestStateManager cancellation/admission race with an atomic lifecycle boundary before enabling dispatch.
- [x] Typed single-action execution request/result, bounded coordinator and disabled-by-default use case source added.\n- [x] Direct Backend tests added for canonical ActionExecutor dispatch, replay, digest/identity checks, cancellation and unknown timeout outcomes.\n- [x] Local validation of the new direct Backend tests (36/36 PASS; developer-reported, 2026-11-01).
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

Next: close the RequestStateManager cancellation/admission race with an atomic lifecycle boundary, then validate cancellation-versus-dispatch and crash/restart semantics. Do not expose an execute endpoint until those gates pass.


## Current implementation boundary

The first use-case slice is source-only and disabled by default. It is not composed into `AgentContainer` and no API route exposes it. The coordinator reserves bounded capacity before consuming an approval and retains capacity for a timed-out worker until its thread exits. Since the existing RequestStateManager does not offer atomic cancellation-versus-execution admission, a narrow race remains and is an explicit enablement blocker.


## Local validation evidence — 2026-11-01

Developer-reported command from `backend/`:

```bash
python -m unittest tests.test_computer_use_execution_use_case tests.test_computer_use_approval_execution_claim tests.test_computer_use_approval_store tests.test_computer_use_action_integration -v
python -m compileall agent api tests
```

Result: **36/36 tests PASS** (`OK`); compileall completed without reported errors. Evidence is developer-supplied, not independently executed here. This validates only the direct Backend slice. The use case remains disabled and unwired; no execute/status endpoint or OS execution is enabled. The cancellation/admission race remains an enablement blocker.

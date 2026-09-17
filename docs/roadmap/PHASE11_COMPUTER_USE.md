# Phase 11 — Computer Use Execution Boundary

## Scope

Phase 11 adds a guarded Computer Use boundary for controlled desktop interaction. The feature is intentionally split into a platform-neutral contract/policy layer and trusted platform adapters.

## Implemented and merged

- Cross-platform typed Computer Use action contract.
- Explicit allowlist and policy validation before adapter execution.
- Bounded action timeout and destructive-operation confirmation policy.
- Trusted platform adapter abstraction with fail-closed unsupported-platform behavior.
- `ComputerUseEngine` as the policy-enforcing execution boundary.
- macOS application lifecycle adapter:
  - launch application
  - focus application
  - close application
- macOS screen observation through bounded `screencapture` capture and Base64 PNG output.
- Screen Recording permissions are respected; no permission bypass is implemented.
- macOS input automation implementation for:
  - `CLICK`
  - `TYPE_TEXT`
  - `PRESS_KEY`
- Product E2E workflow contract covering bounded project creation and execution flow.
- Request-boundary execution success propagation required by the real Product E2E path.

Relevant merged commits:
- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — cross-platform Computer Use execution boundary.
- `b9009f6103af8ea64450f181879a87fbbb47362a` — trusted macOS application adapter.
- `8e348645bc7906b209210ad76d08d185d8244882` — guarded macOS screen observation.
- `1414a5c5d0b8985d2d1c7dd3c7d5a479a09bdbbd` — Product E2E workflow contract merge.
- `4acf9d2ea78bf81543214172f07ec6e64a271678` — request-boundary execution success propagation.

## PR #42 — Guarded macOS Input Automation

PR #42 adds guarded macOS input automation for:

- `CLICK`
- `TYPE_TEXT`
- `PRESS_KEY`

Current PR #42 head:
- `c7dcb975e6419933f7bc91dadde7ad3c6e417169`

The implementation uses bounded parameters and `osascript` argument-vector execution with `shell=False` semantics. It deliberately excludes arbitrary shell execution, unrestricted shortcuts, OCR, and permission escalation.

Local validation already performed:
- `tests/test_macos_input_automation.py` — **5/5 passed**
- `tests/test_macos_screen_observer.py` — **2/2 passed**
- `tests/test_macos_computer_use_adapter.py` — **4/4 passed**
- `python -m compileall agent` — passed
- `git diff --check` — passed

PR #42 remains open because executable GitHub Actions evidence is unavailable. This is treated as a repository-infrastructure/evidence issue, not application-source failure; local executable validation is the project validation criterion.

## Product E2E Contract

PR #46 has been merged. It adds Product E2E contract coverage for:

`create_directory → create_file → ide → process`

The contract verifies workspace containment, allowlisted Android Studio launch, allowlisted Flutter execution, action ordering, and both stop-on-failure and stop-on-cancellation behavior. Local validation passed all 3 tests. External process calls are recorded deterministically, so the contract does not constitute a real IDE launch.

## Real Product E2E Evidence

A controlled local macOS validation has now exercised the real path:

`RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`

### Success slice

Observed evidence:
- request status: `completed`
- result status: `completed`
- top-level `success=True`
- execution success: `True`
- project directory created
- README created
- real `flutter --version` executed with `return_code=0`
- `cancelled=False`
- `timed_out=False`

This run exposed the missing top-level execution success field at the request boundary. PR #49 fixed that mismatch and is merged.

### Real failure slice

Implementation/test commit:
- `26acd0120ae12236acd4a251650e6dec90ed7b2c`

Validation:
- `python -m unittest tests.test_request_worker_real_process_failure_e2e -v` → **1/1 passed**

The test uses the real RequestWorker, ExecutionEngine, Orchestrator, ProcessAction and ProcessManager path and an allowlisted Flutter command that fails naturally. It verifies failure propagation to the request boundary, `success=False`, non-zero process return code, and cleanup of active processes.

### Real cancellation slice

Implementation/test commit:
- `937eec988e4354c9b629e0ae95d70f1f2c9f2d8a`

Validation:
- `python -m unittest tests.test_request_worker_real_process_cancellation_e2e -v` → **1/1 passed**

The test uses the real RequestWorker, ExecutionEngine, Orchestrator, ProcessAction and ProcessManager path with a long-running allowlisted Dart process. It cancels the request through `RequestWorker.cancel()` and verifies `cancelled` request state, `success=False`, process/task cleanup, and zero active processes after cancellation.

These three slices now provide local executable evidence for real success, failure, and cancellation propagation through the bounded Product E2E request/execution path.

## Security boundary

The canonical flow remains:

`LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`

Computer Use is an execution capability behind a trusted adapter boundary. Provider output does not select or instantiate an arbitrary platform adapter, and unsupported platforms fail closed.

OS-level interaction must remain:

- allowlisted
- parameter validated
- timeout bounded
- cancellation-aware where supported
- non-shell where process invocation is required
- fail-closed on unsupported platform or permission failure

## Validation evidence

Merged Computer Use contract:
- deterministic policy/adapter contract tests passed locally before merge.

macOS application adapter:
- `tests/test_macos_computer_use_adapter.py` — **4/4 passed**.

macOS screen observation:
- `tests/test_macos_screen_observer.py` — **2/2 passed**.
- `python -m compileall agent` — passed.
- `git diff --check` — passed.

PR #42 local validation:
- `tests/test_macos_input_automation.py` — **5/5 passed**.
- `tests/test_macos_screen_observer.py` — **2/2 passed**.
- `tests/test_macos_computer_use_adapter.py` — **4/4 passed**.
- `python -m compileall agent` — passed.
- `git diff --check` — passed.

PR #46 local validation:
- `python -m unittest tests.test_product_e2e_workflow_contract` — **3/3 passed** on commit `29ac3c5e1d5e065791c2693f14cbba2309692ee4`.
- The PR was merged as `1414a5c5d0b8985d2d1c7dd3c7d5a479a09bdbbd`.

PR #49 focused validation:
- `tests.test_execution_engine_action_results_contract`
- `tests.test_request_worker`
- `tests.test_execution_engine_process_lifecycle`
- `tests.test_product_e2e_workflow_contract`
- **28/28 tests passed** on the PR branch.

Real Product E2E local validation:
- success slice: real project/file/process path passed with `flutter --version` return code 0.
- failure slice: `tests.test_request_worker_real_process_failure_e2e` — **1/1 passed**.
- cancellation slice: `tests.test_request_worker_real_process_cancellation_e2e` — **1/1 passed**.

GitHub Actions execution evidence is not used as the validation criterion for these local slices.

## Out of scope for this slice

- arbitrary shell passthrough
- provider-controlled adapter selection
- unrestricted keyboard shortcuts
- OCR or semantic screen understanding
- automatic Accessibility or Screen Recording permission escalation

## Next concrete requirement

1. If Android Studio is available in the controlled macOS environment, capture a real allowlisted IDE launch result separately; the deterministic contract test is not a substitute for that evidence.
2. Review the remaining Phase 11 provider/desktop lifecycle and Product E2E requirements against repository code and local evidence before declaring Phase 11 complete.
3. Append successful validation evidence to `docs/history/VALIDATION_LOG.md` only through a safe full-content update/patch path; do not overwrite the existing log without preserving its full contents.

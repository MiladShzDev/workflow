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

## Pending validation

PR #42 adds guarded macOS input automation for:

- `CLICK`
- `TYPE_TEXT`
- `PRESS_KEY`

Current PR #42 head:
- `c7dcb975e6419933f7bc91dadde7ad3c6e417169`

The implementation uses bounded parameters and `osascript` argument-vector execution with `shell=False` semantics. It deliberately excludes arbitrary shell execution, unrestricted shortcuts, OCR, and permission escalation.

PR #42 remains open because the repository's Backend and Desktop GitHub Actions jobs have repeatedly failed before executable steps with no exposed step/log evidence. This is tracked separately in Issue #43 and is not treated as an application-code failure.

PR #46 has been merged. It adds Product E2E contract coverage for:

`create_directory → create_file → ide → process`

The contract verifies workspace containment, allowlisted Android Studio launch, allowlisted Flutter execution, action ordering, and both stop-on-failure and stop-on-cancellation behavior. Local validation passed all 3 tests. External process calls are recorded deterministically, so the contract does not constitute a real IDE launch.

## Real Product E2E Evidence

A controlled local macOS validation has now exercised the real path:

`RequestWorker → ExecutionEngine → Orchestrator → ProcessManager`

Observed evidence:
- request status: `completed`
- result status: `completed`
- top-level `success`: `True`
- execution success: `True`
- project directory created
- README created
- real `flutter --version` executed with `return_code=0`
- `cancelled=False`
- `timed_out=False`

The run exposed the missing top-level execution success field at the request boundary. PR #49 fixed that mismatch and is merged.

The evidence proves the real create/write/process path. It does not yet prove a real Android Studio launch or separate real cancellation/failure runs. Those remain explicit validation slices.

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

GitHub Actions for these PRs have not provided executable step-level pass evidence; no CI pass is claimed.

## Out of scope for this slice

- arbitrary shell passthrough
- provider-controlled adapter selection
- unrestricted keyboard shortcuts
- OCR or semantic screen understanding
- automatic Accessibility or Screen Recording permission escalation
- declaring generic Computer Use complete without executable validation evidence for the affected PR

## Next concrete requirement

1. Execute a controlled real Product E2E failure slice through `RequestWorker → ExecutionEngine → Orchestrator → ProcessManager` using an allowlisted process that fails naturally.
2. Execute a controlled real cancellation slice through the same path using an allowlisted process that runs long enough to cancel, without arbitrary shell execution.
3. If Android Studio is available in the controlled macOS environment, capture a real allowlisted IDE launch result separately.
4. Obtain executable CI evidence for PR #42 or document the repository-level GitHub Actions infrastructure blocker with sufficient current evidence. Do not infer source failure from pre-step/no-log workflow failures.
5. Append successful validation evidence to `docs/history/VALIDATION_LOG.md` only through a safe full-content update/patch path.

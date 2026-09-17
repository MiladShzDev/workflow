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

Relevant merged commits:
- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — cross-platform Computer Use execution boundary.
- `b9009f6103af8ea64450f181879a87fbbb47362a` — trusted macOS application adapter.
- `8e348645bc7906b209210ad76d08d185d8244882` — guarded macOS screen observation.
- `1414a5c5d0b8985d2d1c7dd3c7d5a479a09bdbbd` — Product E2E workflow contract merge.

## Pending validation

PR #42 (`4dda3eee8f1803f47c46a115174bfc2d8f9f5902`) adds guarded macOS input automation for:

- `CLICK`
- `TYPE_TEXT`
- `PRESS_KEY`

The branch is synchronized with current `main` and is `behind_by=0`, `ahead_by=1`, and mergeable. The synchronization preserved the intended three changed files. The implementation uses bounded parameters and `osascript` argument-vector execution with `shell=False` semantics. It deliberately excludes arbitrary shell execution, unrestricted shortcuts, OCR, and permission escalation.

PR #42 remains open because the repository's Backend and Desktop GitHub Actions jobs continue to fail before executable steps. On the synchronized head, Backend rerun job `105183201702` again failed with `steps=[]` and no exposed step logs; Desktop rerun job `105183177326` was queued at the latest check. This is tracked separately in Issue #43 and is not treated as an application-code failure.

PR #46 (`29ac3c5e1d5e065791c2693f14cbba2309692ee4`) has been merged. It adds Product E2E contract coverage for the bounded project workflow:

`create_directory → create_file → ide → process`

The contract verifies workspace containment, allowlisted Android Studio launch, allowlisted Flutter execution, action ordering, and both stop-on-failure and stop-on-cancellation behavior. Local validation on commit `29ac3c5e1d5e065791c2693f14cbba2309692ee4` passed all 3 tests. It does not claim a real IDE/process E2E run; external process calls are recorded deterministically so the contract can execute without requiring a local IDE installation.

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
- GitHub Actions for the PR #46 head reproduced the repository's pre-step/no-log CI blocker; no CI test pass is claimed.

## Out of scope for this slice

- arbitrary shell passthrough
- provider-controlled adapter selection
- unrestricted keyboard shortcuts
- OCR or semantic screen understanding
- automatic Accessibility or Screen Recording permission escalation
- declaring generic Computer Use complete without executable validation evidence for the affected PR

## Next concrete requirement

Execute a bounded real Product E2E workflow on the controlled macOS environment using the existing Workspace, allowlisted IDE, ProcessManager, observation, and cancellation/failure contracts. The validation must use a temporary workspace, capture concrete process/observation results, verify cancellation and stop-on-failure behavior, and preserve the existing trusted-adapter/no-arbitrary-shell boundary.

Separately, obtain executable CI evidence for PR #42 or document the repository-level GitHub Actions infrastructure blocker with sufficient evidence. Do not infer source failure from pre-step/no-log workflow failures.

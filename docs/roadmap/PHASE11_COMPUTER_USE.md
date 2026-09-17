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

Relevant merged commits:
- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — cross-platform Computer Use execution boundary.
- `b9009f6103af8ea64450f181879a87fbbb47362a` — trusted macOS application adapter.
- `8e348645bc7906b209210ad76d08d185d8244882` — guarded macOS screen observation.

## Pending implementation / validation

PR #42 (`b3f235f9ca549055dcbb6284e2008e2d3770943d`) adds guarded macOS input automation for:

- `CLICK`
- `TYPE_TEXT`
- `PRESS_KEY`

The implementation uses bounded parameters and `osascript` argument-vector execution with `shell=False` semantics. It deliberately excludes arbitrary shell execution, unrestricted shortcuts, OCR, and permission escalation.

PR #42 remains open because the repository's Backend and Desktop GitHub Actions jobs repeatedly fail before their first executable step with no exposed logs. This is tracked separately in Issue #43 and is not treated as an application-code failure.

PR #46 (`29ac3c5e1d5e065791c2693f14cbba2309692ee4`) adds Product E2E contract coverage for the bounded project workflow. It uses the existing Action boundary to exercise:

`create_directory → create_file → ide → process`

The contract verifies workspace containment, allowlisted Android Studio launch, allowlisted Flutter execution, action ordering, and both stop-on-failure and stop-on-cancellation behavior. Local validation on the current head passed all 3 tests. It does not claim a real IDE/process E2E run; external process calls are recorded deterministically so the contract can execute without requiring a local IDE installation.

GitHub Actions for PR #46's current head still reproduce the repository's pre-step/no-log CI blocker; no CI pass is claimed.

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
- GitHub Actions for the same head remain pre-step/no-log failures; no CI test pass is claimed.

## Out of scope for this slice

- arbitrary shell passthrough
- provider-controlled adapter selection
- unrestricted keyboard shortcuts
- OCR or semantic screen understanding
- automatic Accessibility or Screen Recording permission escalation
- declaring generic Computer Use complete without executable validation evidence for the affected PR

## Next concrete requirement

Complete PR #46 integration after its successful local contract validation, then execute a bounded real Product E2E workflow using the existing Workspace, allowlisted IDE, ProcessManager, observation, and cancellation/failure contracts. Keep external OS interaction behind trusted adapters and do not introduce arbitrary shell execution.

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

## Pending implementation

PR #42 (`b4408c14c47905f2e11275798ec7d6bcc0afe3fa`) adds guarded macOS input automation for:

- `CLICK`
- `TYPE_TEXT`
- `PRESS_KEY`

The implementation uses bounded parameters and `osascript` argument-vector execution with `shell=False` semantics. It deliberately excludes arbitrary shell execution, unrestricted shortcuts, OCR, and permission escalation.

PR #42 remains open because the repository's Backend and Desktop GitHub Actions jobs repeatedly fail before their first executable step with no exposed logs. This is tracked separately in Issue #43 and is not treated as an application-code failure.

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

CI evidence for PR #42 is currently non-executable: Backend and Desktop jobs terminate before the first workflow step with `steps=[]` and no exposed logs. See Issue #43.

## Out of scope for this slice

- arbitrary shell passthrough
- provider-controlled adapter selection
- unrestricted keyboard shortcuts
- OCR or semantic screen understanding
- automatic Accessibility or Screen Recording permission escalation
- declaring generic Computer Use complete without executable CI evidence for the affected PR

## Next concrete requirement

Complete the guarded input automation review/CI gate, then integrate Computer Use with the existing action/execution lifecycle only through explicit contracts. Product-level E2E should prove a bounded workflow such as creating a project in the selected Workspace, opening the project in an allowlisted IDE, running an allowlisted process, observing the result, and supporting cancellation/failure without introducing arbitrary shell execution.

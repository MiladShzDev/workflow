# Computer Discovery Contract — Phase 17 Batch 1

## Scope

This contract defines the read-only application/window discovery boundary for Phase 17.

Discovery is separated from ComputerUseAdapter because observation must not inherit mutation semantics.

## Contracts

### ApplicationDescriptor

Immutable application evidence containing a bounded application identity, display name, optional bundle identifier/PID, running state and bounded metadata.

### WindowDescriptor

Immutable window evidence containing application identity, window identity, bounded title, optional bounds, focus state and bounded metadata.

### ComputerDiscoveryAdapter

Trusted platform boundary exposing only:

- list_applications()
- list_windows()

Provider output cannot select or instantiate an adapter.

### ComputerDiscoveryEngine

Validates request shape and timeout bounds before delegating to the trusted adapter. It introduces no launch, focus, close, input, filesystem, process or Workspace side effects.

## Security and reliability

- Discovery is read-only.
- Result counts and text fields are bounded.
- Timeouts are bounded to 1–30 seconds.
- Unsupported platforms fail closed.
- macOS discovery invokes a fixed AppleScript through osascript and passes selectors as argv rather than interpolating untrusted values into executable script text.
- Accessibility/permission failures are surfaced; no permission escalation is attempted.
- No credentials, cookies, tokens or secret material are collected.
- Returned records are deterministically ordered by the adapter.

## Non-goals

- OCR or visual semantic understanding
- arbitrary shell execution
- automatic permission escalation
- IDE-vendor-specific automation
- application/window mutation
- provider selection
- retry/recovery loops
- TaskGraph mutation
- Workspace mutation

## Acceptance

The batch requires local validation of:

- discovery contract validation;
- bounded results;
- malformed request rejection;
- unsupported-platform behavior;
- non-shell/fixed-script macOS invocation;
- regression of the existing Computer Use contract suite.

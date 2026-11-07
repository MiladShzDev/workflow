# macOS Computer Use TCC Preflight Diagnostic

**Status:** Swift type-check and helper/wrapper invocation PASS (developer-reported); live macOS TCC acceptance pending.

## Purpose

The preflight is a developer-invoked diagnostic for the source-checkout macOS acceptance flow. It reports whether the Swift helper process is trusted by macOS Accessibility and captures the helper/parent process identity needed to correlate the process chain with the actual TCC prompt.

It does not decide whether Computer Use execution is enabled and is not an authorization check for an Action.

## Invocation

From `backend/`:

```bash
python -m agent.computer_use.macos_tcc_preflight
```

This is read-only and does not request a permission prompt.

Only when a developer/user explicitly wants macOS to show its Accessibility prompt:

```bash
python -m agent.computer_use.macos_tcc_preflight --request-accessibility
```

The prompt option is opt-in, is never called by Chat or Provider output, and does not modify TCC databases. Granting a permission remains a user-controlled System Settings action.

## Build requirements

The helper imports AppKit for `NSRunningApplication` and uses a fixed 4,096-byte buffer for `proc_pidpath`; the C macro `PROC_PIDPATHINFO_MAXSIZE` is unavailable to Swift as an importable constant. Validate the helper on macOS with:

```bash
/usr/bin/swiftc -typecheck agent/computer_use/macos_tcc_preflight.swift
/usr/bin/swift agent/computer_use/macos_tcc_preflight.swift
```

## Output contract

Schema version 1 reports:
- Swift helper PID and executable path;
- parent PID, executable path and bundle identifier when available;
- helper script path;
- `accessibility_trusted`;
- whether this invocation explicitly requested the Accessibility prompt;
- `automation_status: not_checked`.

Python validates the exact JSON field set, schema version, process identity, bounded paths, prompt binding and the explicit Automation-not-checked state. Helper invocation uses a fixed `/usr/bin/swift` executable, argument-vector execution, `shell=False`, a 15-second default timeout and bounded output.

## Security and interpretation

- The default invocation does not prompt and does not change system permissions.
- The prompt option is a deliberate developer action; never invoke it from an API request, Provider instruction, Action or application startup.
- Accessibility trust is reported for the Swift helper process, not asserted for the Flutter app or Backend process. Parent process metadata is diagnostic context only; it does not prove macOS's responsible-code identity. Confirm the actual app shown by the TCC prompt and in System Settings.
- Apple Events / Automation permission is intentionally not probed. It is target-specific; verify it through the exact System Events operation and inspect the responsible app shown by macOS. The entitlement and `NSAppleEventsUsageDescription` are declarations, not proof of TCC consent.
- This helper does not check bundle signing, designated requirements, effective entitlements, Accessibility trust of other processes, UI operation success or Action postconditions.
- No Screen Recording permission, screenshot, OCR fallback, broad filesystem access, process execution or execution-gate mutation is introduced.

## Validation and acceptance boundary

Developer-reported local validation: focused Python tests 9/9 PASS, compileall PASS, swiftc -typecheck PASS, direct Swift helper invocation PASS, and Python wrapper invocation PASS. The observed trust result was accessibility_trusted=false with no prompt requested; this is not a permission grant. Full evidence is recorded in docs/history/VALIDATION_LOG.md.

A passing preflight is only diagnostic evidence. Batch 2H remains open until the developer records local Backend/Flutter validation, live Debug TCC prompt/responsible-process evidence, harmless real application-control checks, approval/rejection and cancellation/timeout behavior, and the ADR-073 end-to-end evidence described in `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.

Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset throughout this work.

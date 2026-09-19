# Guarded Pointer / Keyboard Interaction Contract

## Purpose

Phase 17 Batch 3 defines the bounded pointer/keyboard interaction boundary above the trusted platform adapter used by Computer Use.

## Contract

PointerKeyboardRequest is immutable and permits only click, type_text and press_key operations.

PointerKeyboardBoundary validates the operation-specific parameters before exactly one delegation to a trusted PointerKeyboardAdapter. It bounds coordinates to 0–10000, text to a non-empty 4096-character maximum and keys to an explicit allowlist. Timeout is bounded to 1–30 seconds.

The boundary is not a second Computer Use execution authority. ComputerUseEngine remains the canonical action execution boundary and invokes the platform adapter through the existing ComputerUseAdapter contract.

## macOS implementation

MacOSPointerKeyboardAdapter uses fixed AppleScript operation templates and subprocess.run with an argument vector, shell=False and the caller's bounded timeout. User-controlled text is escaped as AppleScript string data rather than executable script structure.

The adapter relies on the existing macOS Accessibility permission model and never attempts permission escalation, credential extraction or arbitrary command execution.

## Supported actions

- CLICK — bounded screen coordinates;
- TYPE_TEXT — bounded text input;
- PRESS_KEY — explicit non-character key allowlist.

DOUBLE_CLICK, HOTKEY, SCROLL and DRAG remain unsupported until a later bounded batch defines their contracts.

## Non-goals

- unrestricted UI automation;
- arbitrary AppleScript or shell execution;
- OCR or semantic visual understanding;
- permission escalation;
- IDE-vendor-specific logic;
- retry loops or scheduling;
- Workspace or TaskGraph mutation;
- a second execution authority.

## Acceptance

Local validation must include focused pointer/keyboard contract tests, existing Computer Use regression tests, compileall and git diff --check.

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


## ADR-076 Batch 7 durable Visual CLICK candidate boundary (2026-11-12)

This candidate path is separate from the legacy coordinate-only PointerKeyboardBoundary above; the legacy contract does not authorize durable Operation execution.

- A visual candidate binds a local-only visual evidence reference and image pixel coordinates to a fresh AX observation, exact application/process instance and native/AX window identity.
- Dispatch requires a unique stable enabled AXCheckBox with exact identifier/label and a boolean baseline. The trusted Swift helper hit-tests the mapped pixel and returns the resolved AX target identity.
- The Backend independently verifies a fresh AX checkbox state transition after dispatch. Helper completion/receipt alone is not verification; uncertain post-dispatch outcomes are non-replayable.
- The visual candidate descriptor is not in the production default durable Action catalogue. CLICK remains disabled there, as do PRESS_KEY and TYPE_TEXT.
- **Known blocker:** capture-time window frame is not yet bound into visual evidence. Current-frame coordinate mapping can drift if the window geometry changes after capture. Keep the candidate disabled until geometry binding/revalidation and remaining macOS acceptance evidence are complete.
- Focused regression evidence and exact command: `docs/history/VALIDATION_LOG.md`. Live Quartz/CGEvent, TCC, live cancellation/deadline, packaged-app and Desktop/macOS E2E remain unvalidated.

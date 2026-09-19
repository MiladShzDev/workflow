# Screen Observation Contract

## Purpose

Phase 17 Batch 2 defines the bounded, platform-neutral screen observation boundary above the existing macOS screen capture implementation.

## Contract

ScreenObservationRequest is immutable and bounds timeout to 1–30 seconds and the requested capture size to at most 8 MiB.

ScreenObservation is immutable, exposes only the bounded PNG representation required by the existing Computer Use READ_SCREEN action, and rejects unsupported MIME types or empty payloads.

ScreenObservationAdapter is a trusted platform boundary. Adapter selection remains outside provider/LLM output.

ScreenObservationEngine performs no OS mutation and delegates exactly one validated observation request to the injected trusted adapter.

## macOS implementation

MacOSScreenObservationAdapter delegates to the existing MacOSScreenObserver, which uses Apple's screencapture utility without a shell and respects macOS Screen Recording permission. The adapter does not introduce permission escalation, OCR, semantic visual understanding, application/window mutation or arbitrary command execution.

## Non-goals

- OCR or semantic visual understanding;
- image understanding by the provider;
- arbitrary screenshot command execution;
- permission escalation;
- application/window focus or launch;
- pointer/keyboard input;
- Workspace or TaskGraph mutation;
- retry loops or scheduling;
- a second Computer Use execution authority.

## Acceptance

Local validation must include:

- focused screen-observation contract tests;
- existing Computer Use contract/action/semantic regression tests;
- compileall;
- git diff --check.

Local developer execution is authoritative.

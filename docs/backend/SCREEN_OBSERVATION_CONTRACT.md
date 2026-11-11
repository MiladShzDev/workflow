> **Status (2026-11-12): RETIRED / CLOSED.** This Phase 17 contract is not an active Computer Use contract. Its READ_SCREEN/PNG execution model is superseded by ADR-073's text-only Provider boundary and ADR-076's separately consented, local-only visual evidence contract. Do not implement or revive this document as a parallel authority. ADR-076 in `docs/03_ARCHITECTURE_DECISIONS.md` is the sole normative Computer Use contract.

# Screen Observation Contract — RETIRED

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


## 2026-11-02 — Durable execution result integration (SOURCE UPDATED; LOCAL VALIDATION PENDING)

A successful, separately approved READ_SCREEN Action returns the existing bounded PNG representation in `ActionResult.data`. The execution runtime now persists that result object as `execution_result_data`, fenced by the exact execution ID and bounded to 9 MiB of canonical JSON. The authenticated Execute/Status API can return this stored payload to the local Desktop client, and the conversation proposal card renders the PNG observation.

This does not add implicit verification capture or OCR/semantic interpretation. Screen capture still requires its own READ_SCREEN proposal and approval. The image is sensitive local screen content: do not log it, do not expose it outside the authenticated local Desktop API, and do not interpret its display as proof that a preceding Action succeeded. Local persistence, API transport, Flutter rendering, permission and macOS acceptance remain unvalidated.

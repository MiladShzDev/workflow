
## Visual refinement — neon frame and faster wave

The transparent loading frame includes a 14 logical-pixel rounded border in `MyAgentTokens.primaryBright` with a matching soft neon halo. Dot-matrix wave phase rates are increased by approximately 30%; the monotonic elapsed-time ticker remains unnormalized and does not reset. Glow blur and opacity are increased. This is presentation-only: runtime-derived percentage semantics and request lifecycle are unchanged. Local validation and macOS visual acceptance remain pending.

## Visual refinement — neon frame and faster wave

The transparent loading frame includes a 14 logical-pixel rounded border in `MyAgentTokens.primaryBright` with a matching soft neon halo. Dot-matrix wave phase rates are increased by approximately 30%; the monotonic elapsed-time ticker remains unnormalized and does not reset. Glow blur and opacity are increased. This is presentation-only: runtime-derived percentage semantics and request lifecycle are unchanged. Local validation and macOS visual acceptance remain pending.
# ADR-125 — Authoritative FLUX/MLX-Gen Image-Generation Progress in Chat

**Date:** 2026-11-30  
**Status:** ACCEPTED — source implementation committed; developer-local validation pending  
**Scope:** Ordinary Chat image generation/edit progress from the local MLX-Gen runtime to Flutter Desktop  
**Governing boundaries:** ADR-083, ADR-084, the Multimodal Chat Contract, and the Chat Asset Management Contract

## Context

Ordinary Chat image generation and editing, including the selected FLUX model family supported by the pinned runtime, run through the exact manually selected local MLX-Gen runtime and return a request-owned transient asset. Desktop previously received only a coarse stage label while the long-running request was pending, so it could not render an authoritative percentage.

MLX-Gen 0.38.0 exposes a documented `--json-events` command mode. It writes newline-delimited JSON runtime events to stdout, moves human CLI text to stderr, and provides step-based `progress` values from 0.0 to 1.0 together with phase/step metadata. Runtime events can omit `progress` while still carrying `step` and `total_steps`. The existing generate and edit invocations already use this mode; the Backend adapter previously waited for process completion before consuming stdout.

## Decision

1. **Runtime progress is authoritative.** Do not derive a percentage from elapsed time, expected duration, animation phase or a client-side counter. Only MLX-Gen runtime events may advance the displayed percentage. Prefer normalized `progress`; when absent, derive the fraction from the same event's `step / total_steps`.
2. **Consume the existing JSONL stream incrementally.** Backend reads stdout line-by-line while concurrently draining stderr, forwards only bounded JSON objects with `type=runtime`, and continues to preserve the existing subprocess timeout, cancellation and stderr-size limits. Unknown event fields are ignored.
3. **Keep progress request-scoped and in memory.** Backend maintains a bounded registry (maximum 32 recent requests) keyed by the exact request ID and bound conversation ID. The registry stores only progress/phase/status/step metadata; it does not persist prompts, model output, asset bytes or event logs.
4. **Expose an authenticated read endpoint.** `GET /api/v1/image-generation/progress/{request_id}?conversation_id=...` returns progress only when both opaque identifiers match. The endpoint does not expose progress from another conversation.
5. **Use bounded Desktop polling.** Flutter immediately reads the exact active local-image request, then polls every 350 ms, ignores transient not-yet-registered/network errors, prevents overlapping polls for one request, and cancels polling on completion, failure, cancellation or disposal. The existing generation/edit POST response and transient asset lifecycle remain unchanged.
6. **Preserve honest completion semantics.** Normalize runtime `progress`, or the runtime step ratio when `progress` is omitted, to an integer percentage and keep it monotonic, capped at 99 while the task and asset registration are active. Report 100 only after the Backend has successfully registered and returned the transient image asset. A failure or cancellation never becomes 100%.
7. **Render the glass-native loading field.** Desktop keeps the 1:1, at-most-380-logical-pixel loading area transparent so the conversation's existing glass surface remains visible. It omits the decorative title and renders a 28 × 26 dot matrix in the design-system `primaryBright` cyan-blue with a restrained neon glow and a glass-styled progress pill. The visual wave uses a monotonically increasing elapsed-time ticker rather than a normalized/repeating animation controller; the phase is never reset at a finite cycle boundary. The wave remains decorative and never drives numeric progress. The painter reuses its drawing Paint instances across dots to keep per-frame allocations bounded.

## Rationale

- Reuses the pinned runtime's public machine-readable progress contract instead of parsing human-readable terminal text.
- Preserves the existing POST generation/edit contract and asset ownership; no streaming-response or task-queue redesign is required.
- Request/conversation scoping prevents accidental cross-conversation progress disclosure.
- Monotonic progress and success-only 100% prevent the UI from claiming completion before the generated asset is actually available.
- Bounded in-memory state and polling keep lifecycle and resource usage explicit.

## Consequences

- The percentage can pause during phases for which MLX-Gen does not emit denoise-step progress (for example decode/save/asset registration). The animated dot field continues, but the numeric value does not fabricate movement.
- Progress is process-local and transient. A Backend restart loses in-flight progress; generation itself remains governed by its existing request lifecycle.
- The Desktop adds one small authenticated local GET request every 350 ms while a generation/edit request is active.
- Failure/cancellation/disposal paths must always stop polling. Progress must never be persisted into conversation history or asset metadata.

## Validation

Source regression coverage is added for JSONL runtime-event parsing, request/conversation-scoped progress reads, Desktop response decoding, and the timeline's transparent glass-backed percentage/dot-matrix rendering. The widget test advances the animation beyond the previous 4.2-second cycle and verifies the old title and opaque black frame are absent.

**Developer-local Backend/Flutter tests, formatter, analyzer and manual macOS visual acceptance remain PENDING.** No validation PASS is claimed until the local commands in `docs/history/VALIDATION_LOG.md` are executed and their real output is recorded.

## Related contracts

- `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`
- `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md`
- `docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md`
- `docs/history/VALIDATION_LOG.md`

# Provider Response Contract (Draft v1)

Status: **PROPOSED / IMPLEMENTATION NOT ACCEPTED**  
Scope: provider transport and planner boundary for generic PROJECT admission.  
This contract does not authorize Workspace mutations and does not replace ActionProtocol, ActionValidator, ActionExecutor, or the durable Project lifecycle.

## Problem statement

The current Desktop ChatGPT WebView adapter reconstructs a response from browser-observed SSE events and terminal metadata. Recent real Desktop traces show that the stream can be marked complete while no extractable semantic payload exists. Earlier traces also showed completed non-JSON candidates. These outcomes prove that transport completion and planner acceptance are different facts; they do not, by themselves, prove a single universal root cause.

## Required boundary

The provider adapter returns a transport-neutral result. The planner and lifecycle layers must not depend on SSE framing, browser DOM structure, or provider-specific terminal markers.

Conceptual result fields:

- `request_id`: caller-generated stable identifier, scoped to one logical request.
- `provider_id`: selected provider adapter identifier.
- `outcome`: one of `completed`, `incomplete`, `timeout`, `cancelled`, `transport_error`, `invalid_response`.
- `payload_format`: explicit format such as `application/json`; never infer success from a content-type alone.
- `payload`: present only for a completed response; treated as untrusted input.
- `provider_response_id`: optional provider correlation value, if available.
- `diagnostics`: allowlisted metadata only; never raw prompts, provider output, secrets, or arbitrary exception text.

This is a conceptual contract, not yet a production Python/Dart type. A production implementation must add strict typed models and tests before routing live requests through it.

## Acceptance invariants

1. A completed transport response is not a valid plan until the canonical planner schema and domain invariants validate it.
2. An incomplete/timeout/cancelled/transport-error result cannot be normalized into a plan and cannot create or mutate a Workspace.
3. A request accepts only a result correlated to its own request identity/generation; late responses from older requests are discarded.
4. Retries are bounded and classified. Retrying cannot duplicate plan persistence or execution side effects.
5. Raw provider payloads and private user content are not emitted in logs. Diagnostics use stable allowlisted outcome/error codes and numeric counts.
6. Planner output is validated independently of the provider adapter and then persisted through the existing plan-first lifecycle.
7. The durable lifecycle must reach `PLANNING_REVIEW_REQUIRED` before implementation work is possible. Only an explicit, valid `Resume Build` can delegate to the existing execution application.
8. The provider never mutates Workspace directly. Existing Local Agent and ActionProtocol/Validator/Executor boundaries remain authoritative.

## Migration sequence

### Stage 1 — Contract and source audit

- Record the transport/planner/lifecycle boundaries and evidence gaps.
- Inventory current provider adapter interfaces, planner normalization, request correlation/cancellation, durable plan persistence, and their tests.
- Do not loosen plan validation or claim E2E acceptance.

### Stage 2 — Typed response envelope

- Add transport-neutral typed result/outcome models at the provider boundary.
- Add deterministic unit tests for every outcome, malformed payload, stale request and duplicate completion.
- Keep the current WebView implementation behind an adapter.

### Stage 3 — Planner schema boundary

- Validate provider payload into the canonical versioned plan schema in one location.
- Keep bounded correction/retry policy separate from transport completion.
- Invalid or incomplete payloads produce stable failure categories and no persisted reviewable plan.

### Stage 4 — Durable plan-first lifecycle

- Verify idempotent persistence, restart recovery, review gate and explicit Resume Build handoff.
- Verify no implementation mutation before approval.

### Stage 5 — Alternative transport

- Evaluate a first-party model API only after confirming available credentials, deployment constraints, privacy policy, cost and model requirements.
- Implement it as another adapter conforming to the same result contract; do not assume API access exists.
- Keep the WebView adapter only as a compatibility fallback if product/security policy permits it.

### Stage 6 — Acceptance

- Run provider unit tests, backend planning/lifecycle tests, Flutter tests/analyzer and real Desktop E2E.
- Record exact commands and observed results. Phase 25.7 remains OPEN / NOT ACCEPTED until durable plan, review stop, no pre-approval implementation, explicit Resume Build and resulting artifacts/tests are demonstrated.

## Explicit non-goals

- No multi-agent orchestration in this migration.
- No automatic acceptance of malformed or partial plans.
- No provider-specific marker is a canonical planner success signal.
- No new execution engine or direct provider-to-Workspace write path.
- No claim that switching to an API transport alone solves planner quality or lifecycle correctness.


## Implementation checkpoint — typed boundary started (validation pending)

The first runtime slice now exists in backend/agent/domain/provider_project_planning.py:

- ProviderTransportOutcome defines completed, incomplete, timeout, cancelled, transport_error and invalid_response.
- ProviderTransportResult carries a request_id, outcome, payload and provider correlation metadata.
- ProviderTransportError exposes a stable outcome without embedding provider payloads.
- ProviderProjectPlanningAdapter rejects typed results correlated to another request, non-completed outcomes, and completed results with no payload before planner normalization.
- Regression tests were added for completed typed results, incomplete results that must not trigger planner correction, and stale request IDs.

Compatibility note: legacy adapters that return raw payloads are still accepted temporarily so this first migration slice does not break every existing provider at once. This is an explicit transitional gap; the transport inventory and follow-up migration must convert adapters and remove the raw-payload compatibility path before claiming a fully enforced boundary.

Validation status: tests have NOT been run by the assistant. Do not infer test success from the source changes. Durable plan persistence, review gate, alternative API transport and Desktop E2E are not changed by this checkpoint. Phase 25.7 remains OPEN / NOT ACCEPTED.

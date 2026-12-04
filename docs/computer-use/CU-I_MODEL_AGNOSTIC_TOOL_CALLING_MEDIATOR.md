# ADR-080 — CU-I: Model-Agnostic Tool Calling Compatibility and Optional Mediator

**Status:** PLANNED — contract and task breakdown only. No implementation is authorized by this document.

**Batch type:** bounded architectural batch under ADR-080.  
**Primary goal:** let the user's selected text-capable model participate in Computer Use through one canonical MyAgent Tool contract, preferring native Provider Tool Calling, then an explicitly supported structured-output path, and finally an optional, explicitly configured Tool-capable mediator. The existing trusted Tool execution and approval boundaries remain the only execution path.

## 1. Problem and decision

Tool Calling is a joint capability: a model/Provider must be able to express a valid tool intent, while MyAgent must encode the request, decode the response, correlate it, admit it and route it to a trusted handler. A Provider adapter alone cannot manufacture tool reasoning for a model that cannot emit a usable intent.

CU-I adds a compatibility/orchestration layer; it does **not** create a second Tool Registry, Tool dispatcher, Operation system, Action executor, Workspace executor or Computer Use runtime.

The routing order is deterministic:

1. **Native Tool Calling:** use the existing reviewed request/response adapter pair for the exact selected Provider protocol.
2. **Structured-output compatibility:** only when the exact Provider/model can be configured or proven to emit a strict, schema-constrained canonical Tool-intent envelope. Normalize that envelope into the existing Provider Tool Call contract. Free-form text parsing is not an acceptable substitute.
3. **Optional mediator:** only when explicitly enabled and configured by the user/operator. A separate Tool-capable model receives a bounded, redacted task projection and the exact allowed Tool schemas, then proposes a canonical Tool intent. The mediator is a constrained planner/translator, not an executor or an authorization authority. Its Provider/model identity is separately bound and never replaces the selected primary Provider/model.
4. **No compatible path:** fail closed with a stable, user-visible unsupported-capability reason. Never silently switch Provider or enable a hidden mediator.

The primary model remains the conversation/reasoning destination. Tool results and verified Operation feedback return to the exact primary Provider/Model through the existing Request/Session continuation machinery. The mediator must not become the owner of the conversation or receive unrestricted history, credentials, secrets, filesystem access or arbitrary Workspace content.

## 2. Source inventory — existing components to reuse

The following source has been inspected on `main` for this batch plan:

| Existing component | Current responsibility | CU-I disposition |
|---|---|---|
| `provider_tool_contract.py` | Immutable, versioned Provider Tool Call/Result envelopes | Reuse; extend only through a reviewed versioned contract if actor/provenance binding is required |
| `provider_tool_registry.py` / `provider_tool_definitions.py` | Backend-owned closed Tool schemas | Reuse; do not create a second Registry |
| `provider_tool_request_adapter.py` | Provider-specific Tool declaration projection | Reuse for native Tool Calling |
| `provider_tool_response_adapter.py` | Strict Provider response decoding and canonical call construction | Reuse for native Tool Calling; do not duplicate decoders |
| `provider_tool_adapter_bindings.py` | Closed request/response adapter pairs | Extend only with reviewed pairs/modes; preserve exact pairing |
| `provider_tool_capability_profile_resolver.py` | Exact Provider/Model/Session fingerprint, text capability and protocol eligibility | Reuse; add separate mediator profile resolution rather than weakening primary checks |
| `provider_tool_discovery_adapters.py`, `provider_tool_capability_negotiation.py`, `provider_tool_adapter.py` | Configured capability ceiling and Session-bound capability lease | Reuse; mediator capability must be separately destination-bound |
| `provider_tool_turn.py`, `provider_tool_response_ingress.py` | Turn-bound request projection, strict response ingress and Request-bound admission | Reuse as the canonical ingress/admission path |
| `provider_tool_request_admission.py`, `provider_tool_admission.py` | Durable Request/Session-fenced Tool Call admission and idempotency | Reuse; do not add a parallel admission ledger |
| `provider_tool_interaction_lifecycle.py` | Durable Session iteration/interaction lifecycle | Reuse; define mediator sub-interaction identity without weakening primary identity |
| `trusted_tool_consumer.py` | Post-admission trusted handler dispatch, OperationCoordinator integration and durable result events | Reuse as the sole Tool consumer |
| `observation_tool_handler.py`, `observation_tool_result.py` | Bounded AX observation and untrusted result projection | Reuse; no parallel observation handler |
| `operation_coordinator.py` and existing approval/verification services | Pending Operation creation, explicit approval and independent verification | Reuse unchanged |
| `RequestWorker` | Computer Use Tool turn lifecycle, trusted consumer integration and bounded same-Provider continuation | Extend in place; no second Worker or execution loop |
| `TaskRunner` | Request/Session admission and verified same-Provider feedback continuation | Extend in place for primary continuation; preserve exact Request/Session claims |
| `ProviderBridge` / `DynamicHTTPProvider` | Exact selected Provider transport and typed Tool request/response handling | Extend only at this transport boundary; preserve normal inference behavior |

### Explicit source gaps identified

- Current native Tool transport pairs are OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Local Ollama Chat. Local GGUF and WebView do not have reviewed Backend Tool transport pairs.
- The current Tool request/response adapters implement native Provider Tool wire formats; there is no generic structured-output-to-Tool-intent adapter.
- The current capability discovery is a configured, exact-Provider/model declaration bounded by Backend policy; it is not proof that arbitrary model weights actually follow Tool schemas.
- The current RequestWorker continuation source includes the read-only observation return to the same primary Provider and TaskRunner has verified Operation/approval feedback continuation. This is not yet a general mediator-to-primary Tool Result relay.
- The production Task Tool Registry is application-only. CU-F Workspace Tools remain excluded and Workspace mutation remains gated.
- CU-H and live Provider/macOS acceptance remain separate open gates. Source presence is not runtime acceptance.

## 3. Fixed architectural invariants

1. **One canonical Tool contract:** every route must normalize to the existing versioned `ProviderToolCall` / `ProviderToolResult` contract before admission.
2. **One Registry and one consumer:** all routes resolve the same Backend-owned Tool schemas and dispatch only through `TrustedProviderToolConsumer`.
3. **One execution boundary:** no model, mediator, adapter or parser executes an Action. Existing Operation approval, ActionProtocol, ActionValidator, ActionExecutor and independent verification remain authoritative.
4. **Primary identity is immutable:** the selected primary Provider/Model and fingerprint remain the conversation destination. Mediator identity is an additional explicit role binding; it must never overwrite or impersonate the primary identity.
5. **No free-form command extraction:** natural-language text, markdown, code fences or regex matches cannot directly become executable Tool Calls. Structured-output mode requires strict schema parsing; mediator mode requires an explicit canonical intent envelope.
6. **No hidden fallback:** mediator use is opt-in, visible, configurable and auditable. If it is unavailable or fails, return a bounded failure; do not silently route to another model.
7. **Least-privilege context:** mediator receives only the minimum task text, approved bounded context and exact Tool schemas. No credentials, secrets, unrestricted Conversation history, arbitrary filesystem content or raw screenshot bytes.
8. **No widened authority:** mediator output is untrusted exactly like primary Provider output. It cannot grant consent, approve an Operation, choose an unregistered Tool, widen target scope, authorize an Action or bypass a user approval.
9. **At-most-once and lifecycle safety:** Request deadline, cancellation, Session revision, interaction slots, durable admission, idempotency, resource budgets and ambiguous-outcome/no-replay rules apply to every route.
10. **No universal compatibility claim:** a model without native Tool Calling is eligible only if it can reliably emit the supported strict structured envelope, or an explicitly enabled mediator can produce a valid proposal. Otherwise it remains ineligible for Computer Use.

## 4. Batch tasks

### CU-I.0 — Contract freeze and threat model
- Document the exact primary/mediator roles, route precedence, opt-in configuration, data minimization, trust assumptions and fail-closed behavior.
- Decide whether mediator intent is tied to the primary prompt digest, a dedicated bounded task projection, or both; never accept an unbound mediator proposal.
- Specify the maximum mediator turns, token/context budget, wall-clock deadline, retry policy and cancellation propagation.
- Confirm that no current CU-A through CU-H boundary is silently redefined.

**Deliverable:** reviewed CU-I contract and threat model. No runtime code.

### CU-I.1 — Canonical Tool-intent envelope and provenance
- Inspect `provider_tool_contract.py`, admission events and Session replay before changing schemas.
- Specify a versioned intent/provenance envelope that distinguishes `native_provider`, `structured_output` and `mediator` origins.
- Bind every intent to exact Request, Session, primary Provider/Model fingerprint, active iteration/interaction, Tool schema version and task/prompt digest.
- For mediator-origin calls, additionally bind exact mediator Provider/Model fingerprint and explicit mediator configuration revision.
- Reject missing, stale, cross-role, cross-Request or cross-Session bindings.
- Preserve the existing one-active-Tool-Call constraint unless a separate ADR decision approves a bounded change.

**Deliverable:** contract schema, migration/replay policy and contract tests.

### CU-I.2 — Native Tool Calling route consolidation
- Verify all four existing native adapter pairs end-to-end through ProviderBridge, response ingress, admission and the existing consumer.
- Make native capability the first route; do not add a parallel native request/response implementation.
- Ensure route selection is derived from exact trusted Provider configuration and protocol, not model-name heuristics or Provider-authored claims.
- Preserve exact model/session fingerprint drift rejection and current Tool ceiling narrowing semantics.

**Deliverable:** deterministic native route selection and regression coverage.

### CU-I.3 — Strict structured-output compatibility adapter
- Define a closed, versioned JSON schema for a single Tool intent referencing only a registered Tool and its exact schema version.
- Add request-mode projection only for Provider protocols that have a reviewed strict JSON/schema-constrained output mechanism.
- Decode the entire response strictly: bounded bytes/depth, duplicate-key rejection, no trailing prose/markdown, no unknown fields, no coercion, no multiple calls.
- Normalize accepted envelopes into the existing `ProviderToolCall` contract and send them through the existing response ingress/admission path.
- Treat malformed or unsupported structured output as failure; never fall back to regex or natural-language parsing.
- Add exact-model/protocol capability evidence only where the current Provider contract can support it; configuration alone must not be described as empirical proof of model compliance.

**Deliverable:** one adapter mode integrated into existing Provider turn/ingress, not a second dispatcher.

### CU-I.4 — Optional mediator Provider configuration and identity
- Add explicit opt-in configuration for a separate mediator Provider/Model; default is disabled.
- Validate enabled state, supported runtime/protocol, credentials availability, text/tool capability and immutable Provider fingerprint.
- Keep primary and mediator identities in distinct typed fields and logs; primary Request/Session ownership must not change.
- Define policy for mediator availability, timeout, model removal/configuration drift and consent disclosure.
- Never send mediator credentials or primary Provider secrets in prompts or context.

**Deliverable:** trusted mediator profile/configuration resolver and identity-binding tests.

### CU-I.5 — Constrained mediator orchestration
- Implement a bounded mediator call service that receives only the approved task projection, exact Task Tool Registry schemas and minimum necessary context.
- Require the mediator to return exactly one canonical Tool-intent envelope; no free-form action extraction.
- Revalidate the proposal against the original task digest, active Request/Session, current Tool Registry, application target authorization and existing Task postconditions.
- Keep the mediator proposal untrusted and route it to the same durable Request-bound admission and `TrustedProviderToolConsumer`.
- Do not let the mediator execute Tools, Actions, approvals or follow-up operations directly.
- Enforce turn/token/byte/time limits, cancellation, no hidden retries and no replay after uncertain submission.

**Deliverable:** mediator-to-canonical-intent orchestration with fail-closed regressions.

### CU-I.6 — Tool Result and primary-model continuation
- Reuse the existing RequestWorker lifecycle and TaskRunner continuation/feedback claims.
- Add a narrowly typed continuation path that returns the bounded Tool Result to the exact primary Provider/Model, not the mediator, after the trusted consumer finishes.
- Bind continuation to the same Request, Session, primary Provider fingerprint and verified interaction lifecycle.
- Ensure Operation proposals still wait for explicit user approval; approval/rejection and independently verified outcome continue through existing CU-D/CU-E paths.
- Do not re-run Task intake, switch the primary Provider, duplicate an Operation, replay a Tool Call or widen Action authority.
- Make observation results remain explicitly untrusted and bounded.

**Deliverable:** one same-primary continuation path with durable at-most-once admission/recovery semantics.

### CU-I.7 — Desktop controls, disclosure and diagnostics
- Expose mediator opt-in and exact mediator Provider/Model selection only when the capability profile is compatible.
- Display the active route (Native / Structured Output / Mediator) and a clear reason when Computer Use is unavailable.
- Never imply that a model has native Tool Calling when it is using structured output or a mediator.
- Keep the existing single-primary-model selection rule; mediator is a separate support role, not a second primary chat model.
- Redact prompts, credentials, Tool arguments and sensitive context from diagnostics; log stable route/error codes and correlation IDs only.

**Deliverable:** transparent route controls and UI/service tests.

### CU-I.8 — Regression, local and live acceptance
- Unit tests for route precedence, malformed structured envelopes, duplicate keys, unknown Tools, schema mismatch, stale fingerprints, primary/mediator role confusion, prompt injection, context minimization, cancellation, deadline, resource budgets and idempotency.
- Integration tests proving all three routes terminate in the same ingress → admission → trusted consumer path.
- Tests proving Tool Results return to the primary Provider and never change primary Session identity.
- Negative tests proving mediator failure/disablement never causes silent Provider switching or direct execution.
- Developer-local Backend pytest/Ruff/compile checks and Desktop Flutter tests/analyzer are required.
- Live acceptance must cover at least one native API model, one structured-output-only model (if a reviewed protocol supports it), and one explicitly configured mediator with a primary model lacking native Tool Calling. macOS AX observation and Launch/Focus approval must remain within current allowed scope.
- Record exact commands and developer-reported outputs in `docs/history/VALIDATION_LOG.md`. GitHub Actions is not acceptance evidence.

**Deliverable:** evidence-backed CU-I acceptance report. No PASS without local evidence and live acceptance.

## 5. Acceptance criteria

CU-I is complete only when all are true:

- Native, structured-output and mediator routes have deterministic, explicit precedence and truthful UI disclosure.
- Each route produces the same canonical Tool Call envelope and passes the same Request-bound ingress, durable admission and trusted consumer.
- Primary and mediator identities cannot be confused or substituted.
- Tool Result and verified Operation feedback return only to the exact primary Provider/Model.
- Mediator context is least-privilege, bounded, redacted and opt-in.
- No Tool/Action/Operation/Workspace authority is added by the mediator.
- Cancellation, deadline, stale Session, Provider drift, malformed response and uncertain dispatch all fail closed without duplicate execution.
- Existing CU-A through CU-H tests and contracts remain compatible; any required change is explicitly reviewed and documented.
- Focused local tests, static checks and live runtime acceptance pass on the same frozen source revision.

## 6. Explicit exclusions

- Claiming support for literally every model or every Provider protocol.
- Parsing arbitrary natural-language responses, markdown or code blocks into Tool Calls.
- Silent model/provider fallback or automatic mediator use without explicit opt-in.
- Giving the mediator shell, filesystem, Workspace, screenshot, mouse/keyboard, credential or approval authority.
- Creating a second Tool Registry, admission store, trusted consumer, OperationCoordinator, ActionExecutor, TaskRunner or RequestWorker.
- Enabling CU-F Workspace Tools, arbitrary shell/process execution, CLICK/TYPE_TEXT or screenshot capture.
- Adding Local GGUF or WebView Tool transport without separate reviewed adapters and protocol acceptance.
- Parallel/multiple Tool Calls per response unless separately specified and accepted.
- Treating model/provider metadata or a successful schema parse as proof of semantic correctness.

## 7. Files expected to be reviewed/changed during implementation

Expected initial slice (final list must follow T0 source inspection):

- Backend: existing Provider Tool contract/adapters/bindings/turn/ingress/admission, capability profile/discovery/negotiation, ProviderBridge, RequestWorker, TaskRunner and AgentContainer composition.
- Desktop: Add Model capability display, Computer Use route disclosure and mediator opt-in/configuration only.
- Tests: existing `test_provider_tool_*.py`, ProviderBridge/RequestWorker/TaskRunner/AgentContainer focused tests, new CU-I contract/mediator tests and targeted Desktop selector/service tests.
- Docs: ADR-080, Computer Use Architecture, Computer Use Session Contract, CU-H acceptance matrix, Current Phase, Changelog, Validation Log and root project context.

This list is a review map, not authorization to modify every file. Reuse existing code and keep the implementation bounded to the task that owns each responsibility.

## 8. Current disposition

**PLANNED / NOT IMPLEMENTED.** Source inspection confirms substantial reusable native Tool Calling, canonical contracts, strict adapters, Session-bound capability negotiation, Request-bound admission, trusted consumption, Operation approval and same-primary continuation primitives. The missing work is the structured-output route, explicit mediator role/configuration/orchestration, and the general mediator-result-to-primary continuation, plus integrated validation. No source runtime capability is widened by this planning batch.

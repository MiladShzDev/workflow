## 2026-12-06 — ADR-138 GGUF text-completion amendment

Local GGUF is now a reviewed Backend Tool proposal route using ordinary text completion on the existing unmodified llama-server. The trusted negotiated Tool names and closed argument schemas are projected into bounded prompt text; no engine-side JSON Schema, grammar or constrained decoding is required. The model response is untrusted and must pass the existing OpenAI-compatible response decoder, trusted Tool Schema Registry, Request/Session provenance and ProviderToolResponseIngress Request-bound admission. The existing TrustedProviderToolConsumer, Operation approval and Action execution path remains the only execution route.

This amendment supersedes earlier CU-I text stating that Local GGUF has no Backend Tool transport adapter. It does not enable WebView Tool transport, expand Tool authority, add fallback/retry, or modify llama.cpp. Implementation and live Gemma validation status is tracked by ADR-138 and `docs/protocols/LOCAL_GGUF_INFERENCE.md`; local validation remains pending.

---

## 2026-12-05 — ADR-080 CU-I.8 focused local validation PASS (developer-reported)

The developer ran the five-file Backend regression selection from `backend/`: **39 passed, 9 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`. The five-file targeted Ruff command reports **All checks passed!** after fixing one import-order I001 finding in the mediator orchestrator; targeted compileall completed without diagnostics. Test assertion correction commit: `54431bdec2920c416429eb63fc2dbc3befec99d6`; formatting-only source commit: `1bd4572f315434ef290e0f3124e767e8f9246e60`.

This closes focused local pytest/Ruff/compileall validation for CU-I.8's Native, Structured Output and Mediator ingress convergence regressions. It does not establish live Provider calls, external Provider compatibility, integrated end-to-end execution, or full ADR-080/CU-H acceptance. No new execution or approval authority is introduced.

---

## 2026-12-05 — ADR-080 CU-I.8 shared ingress convergence (SOURCE + REGRESSION COMMITTED; FOCUSED LOCAL VALIDATION PASS)

The mediator no longer calls ProviderToolRequestAdmissionService directly. ProviderToolMediatorOrchestrator now submits its strict, canonical mediator intent to a mediator-only ProviderToolResponseIngress instance. The ingress reconstructs provenance from the trusted mediator profile and current primary Session, checks exact Request/Session/interaction/task/schema/capability bindings, and enters the same canonical intent-validation and Request-bound admission function used by native and structured-output responses. No dispatch, Tool Registry, admission ledger or trusted consumer was added.

Added focused route integration coverage for native, structured-output and mediator paths through real Request-bound admission and TrustedProviderToolConsumer, including primary identity preservation, mediator disablement, profile drift, bounded/redacted projection, deadline, cancellation and uncertain-outcome one-shot behavior. Existing RequestWorker continuation regressions continue to cover exact-primary Tool Result return. Developer-reported local validation is recorded in `docs/history/VALIDATION_LOG.md`: 39 pytest cases, 9 subtests, targeted Ruff and compileall PASS. Live Provider acceptance, integrated remote routing and full ADR-080/CU-H acceptance remain open. CU-I.8 is SOURCE IMPLEMENTED — FOCUSED VALIDATION PASS; it is not full runtime acceptance.

---

## 2026-12-05 — CU-I.7 Request-bound active-route disclosure (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend persists the route actually selected during each RequestWorker Provider interaction and exposes the records through Task status. Each bounded record is correlated to Request, Session, iteration and Provider interaction. It distinguishes native Provider Tool Calling, strict structured output, explicitly configured mediator and fail-closed unavailable outcomes. Unavailable reasons use a fixed allowlist. Primary Provider/model/protocol and the separately selected mediator identity are disclosed; prompts, Tool arguments, credentials and raw Provider responses are excluded.

Desktop Task Execution Viewer renders only the Backend-produced Request records and does not infer active routing from Settings. Source commit: dd796565e579d2bd48a9b8ed466fdd98ab5ef691. Task status projection/test commit: 954c5570f87b6949e38295b88d0a98b9ee28608f. Documentation commit: c71b6363affb9e67dacd63b0f54b7bdd76dc0fa3. Local validation remains pending.

Desktop regression source now includes a Task Execution Viewer widget test for the Backend-selected mediator route and exact mediator identity. Test commit: 7a9c47a5b01d2e9b626cb99745febbc943bb62a7.

Focused Backend regression source covers durable persistence, Task status projection, mediator identity minimization, stable unavailable reasons, duplicate interaction conflict and terminal Request rejection. Local pytest, Ruff, compileall and Flutter validation remain pending. CU-I.7 remains partial; live Provider/integrated routing and full ADR-080/CU-H acceptance are not claimed.

---

## 2026-12-05 — CU-I.7 focused Desktop widget/policy validation PASS (developer-reported)

The developer reran the two focused Desktop test files after the deterministic tall-viewport test fixture change. Result: **8 tests passed**; targeted `flutter analyze` reported **No issues found**; `git diff --check` was clean. The formatter check was not part of the supplied run. This closes the immediate focused Widget-test failure and validates the Desktop settings/policy slice only. CU-I.7 is still partial: Backend Request-bound active-route diagnostics, integrated routing verification and live Provider acceptance remain open; no full ADR-080/CU-H acceptance is claimed.

---

## 2026-12-05 — CU-I.7 widget viewport fixture correction (LOCAL REVALIDATION PENDING)

The injected Provider loader/updater tests still reported offscreen controls as absent. The settings content is hosted by a lazy `ListView`; the default widget-test viewport did not guarantee that the mediator panel and lower load-error message were built. Both tests now use a deterministic 1200×1800 logical viewport and reset the view metrics during teardown. Test-only commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`. This is a test-fixture adjustment only. The local focused Flutter rerun is pending; CU-I.7 remains partial, and Request-bound active-route diagnostics and integrated/live acceptance remain open.

---

## 2026-12-05 — CU-I.7 Desktop widget dependency isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Computer Use route settings screen now exposes narrow optional loader/updater seams for deterministic widget tests. Production behavior continues to use `ProviderDefinitionService`; the widget test no longer mutates its process-global HTTP client and instead supplies in-memory Provider fixtures and captures the persisted configuration. A load-failure regression checks that the screen leaves its loading state and retains a visible recoverable error. Source: `10f86d0e482f4dd5057571cf543f7a4a24d8fb64`; test: `0128dce298ab45e4ce34768a4be7799418064061`. Local Flutter validation remains pending. This is a testability/UI lifecycle correction only: active route diagnostics, Backend Request-bound route evidence and integrated CU-I.7 acceptance remain open.

---

## 2026-12-04 — ADR-080 CU-I.2 focused local pytest PASS (developer-reported)

Developer-reported macOS execution from the `backend/` directory of the seven-file CU-I.2 focused selection:

```bash
python -m pytest \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py -q
```

**Result:** **85 passed, 1 warning, 11 subtests passed in 0.78s**. No test failures or errors. The sole warning is the non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. This records focused pytest evidence only. The later developer Ruff run reported 9 findings; all source corrections are committed on `main`, while targeted Ruff and post-correction pytest reruns remain pending. Repository-wide compileall completed successfully. Full Backend, live Provider, Desktop/macOS runtime and CU-H end-to-end acceptance are not implied.

# ADR-080 — CU-I: Model-Agnostic Tool Calling Compatibility and Optional Mediator

**Status:** CU-I.0 FROZEN; CU-I.1 provenance envelope/native ingress focused local validation reported PASS by developer; CU-I.2 native route consolidation focused local validation reported PASS by developer; CU-I.3 structured-output route focused local validation reported PASS by developer; CU-I.4 mediator profile focused local validation reported PASS by developer; CU-I.5 constrained mediator orchestration is source-wired with developer-reported focused local pytest (83 passed, 11 subtests), targeted Ruff and compileall PASS after the final import-only corrections. CU-I.6 primary Tool Result continuation is source-implemented on main with a durable Session claim and focused regression source; developer-local validation is pending. CU-I.7 Desktop disclosure/integration and full Backend/integrated/live acceptance remain open.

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
**Disposition: FROZEN DESIGN / DOCUMENTATION ONLY.** This task does not add runtime classes, configuration fields, endpoints, database records, Provider adapters or UI. Runtime implementation begins in CU-I.1 and later tasks only after this contract is accepted.

#### A. Roles and authority
- **Primary model:** the exact Provider/Model already bound to the active Request and Session. It owns user-facing reasoning and remains the only destination for normal conversation, Tool Results and verified Operation feedback.
- **Compatibility route:** a Backend-selected mode (native_provider, structured_output, or mediator) that only produces a candidate canonical Tool intent. Route choice never grants authority.
- **Mediator:** a separately configured Provider/Model with the explicit role computer_use_mediator. It may interpret a bounded task projection and propose exactly one registered Tool intent. It is not a conversation owner, trusted Tool consumer, Operation approver or Action executor.
- **Trusted execution plane:** the existing Tool Registry → response ingress → Request-bound admission → TrustedProviderToolConsumer → Operation/approval and ActionProtocol → ActionValidator → ActionExecutor path. This remains the only path capable of causing a Computer Use side effect.

#### B. Route precedence and fallback
1. Select the reviewed native adapter pair for the exact primary Provider type and configured protocol when available.
2. Otherwise select strict structured-output mode only if that exact Provider protocol has a reviewed schema-constrained output mechanism and the selected model has an explicit compatible capability profile.
3. Otherwise select mediator mode only when the user/operator explicitly enabled it and its separately bound profile is valid for this Request.
4. Otherwise return a stable unsupported-capability result.

A route is selected once for a Tool interaction and recorded against its interaction identity. A failure, timeout, malformed response, configuration drift or ambiguous submission MUST NOT silently move the same interaction to another route, Provider or model. A later user-initiated retry is a new interaction under normal Request/Session admission rules; it is not an automatic replay.

#### C. Intent binding — both digests are mandatory
Every candidate intent MUST be cryptographically bound (using the repository's existing canonical digest conventions; algorithm and serialization are finalized in CU-I.1) to:
- the immutable original primary Request prompt/task digest; and
- a versioned, bounded task-projection digest actually sent to the route/mediator.

The binding also includes exact Request ID, Session ID/revision, primary Provider ID, primary Model ID and provider fingerprint, active iteration/interaction ID, route, Tool name and Tool schema version/digest. For mediator route it additionally includes mediator Provider ID, Model ID, provider fingerprint, role, and mediator configuration revision. No digest is accepted as proof that the proposed intent is semantically correct; it proves only which inputs and identities the proposal claims to reference.

The mediator receives the bounded task projection, not the unrestricted original Request record. The original prompt digest is carried as an opaque binding value for correlation and is not permission to retrieve or disclose the original prompt/history. A proposal with missing, mismatched, stale, cross-Request, cross-Session, cross-role or superseded interaction bindings is rejected before the existing admission path.

#### D. Context minimization and disclosure
- Mediator input is allowlist-built by Backend: one task projection, only the minimum bounded application/observation context explicitly required by the active Task, and the exact schemas of currently allowed Tools.
- Exclude credentials, API keys, auth headers, environment variables, unrestricted Conversation history, arbitrary filesystem/Workspace contents, raw screenshots/media, hidden system/developer prompts, local paths and unrelated application data.
- Observation evidence remains the existing bounded, explicitly untrusted projection. It is not promoted to trusted instruction or authority.
- Mediator use is disabled by default, requires explicit configuration and must be disclosed as the active route. The user must be able to distinguish native Tool Calling, structured output and mediator-assisted operation.

#### E. Bounded execution policy
These are CU-I.0 upper bounds, not targets; stricter Request/Provider limits always win:
- At most **one mediator invocation per active Tool interaction**.
- At most **one candidate Tool intent** from that invocation; multiple calls, batches and recursive delegation are rejected.
- At most **8,192 UTF-8 bytes** for the complete mediator input projection, including Tool schemas. Oversize input fails closed; no truncation that changes task meaning.
- At most **2,048 output tokens** (or the closest strictly enforceable Provider output limit); if the Provider cannot enforce a bound, the response byte limit and parser limits remain mandatory and the route may be deemed unsupported.
- A mediator wall-clock deadline of **min(15 seconds, remaining Request deadline)**. No independent extension of the Request deadline is permitted.
- **Zero automatic retries** after timeout, transport uncertainty, cancellation or malformed/partial response. Retry requires a new user-authorized interaction.
- Cancellation propagates from Request/Session to the mediator transport; if the transport cannot provide cancellation, its late result is discarded and cannot enter admission.
- One active Tool Call per Session interaction remains the limit. No parallel Tool Calls or recursive mediator turns.

#### F. Trust assumptions and threat controls
| Threat | Required control / invariant |
|---|---|
| Prompt injection in user task, app text or observation | Treat all task/context/observation and model outputs as untrusted data; mediator has no authority; candidate is revalidated against Backend-owned Tool schemas and Task target authorization |
| Mediator fabricates an unregistered Tool or arguments | Closed Registry, exact schema version/digest, strict canonical envelope validation and existing admission |
| Cross-Request/Session or stale-result replay | Bind Request, Session revision, interaction slot, both digests and provider fingerprints; reject stale/duplicate events; preserve durable idempotency |
| Primary/mediator identity confusion or substitution | Separate typed identities and role; immutable primary Session binding; mediator fingerprint/config revision included in provenance |
| Secret or private-context exfiltration | Allowlist projection, explicit exclusions, no raw screenshot/Workspace/history/credentials, redacted diagnostics |
| Mediator claims user consent or approves an Operation | Consent and approval are external trusted user actions; mediator output cannot represent or satisfy approval |
| Malformed, oversized or parser-ambiguous output | Bounded strict parser, duplicate-key rejection, exact schema, no trailing prose, no coercion; fail closed |
| Duplicate execution after timeout/crash/uncertain transport | One invocation, durable admission/idempotency, ambiguous outcome is not replayed; late responses discarded |
| Provider/model configuration drift | Exact immutable fingerprints and configuration revision checked before dispatch and admission |
| Denial of service / resource exhaustion | One call, bounded input/output/time, Request deadline, cancellation and no retry |
| Silent downgrade to weaker route | Route pinned to interaction and visible; failure terminates the interaction without fallback |
| Mediator bypasses trusted execution plane | Mediator has no tool credentials/OS handles/Action APIs; only canonical proposal may enter existing ingress/admission |

#### G. Compatibility and migration
- Existing native Provider Tool Calling behavior remains the baseline and is not reimplemented.
- CU-I adds no new Tool names, schemas, Action types, Operation permissions, Workspace access or target scope.
- Existing Session event/replay and admission formats remain unchanged in CU-I.0. Any provenance field or durable schema change is CU-I.1 work and requires explicit versioning, backward-compatibility and recovery tests before rollout.
- Existing CU-A through CU-H contracts, including application-only production Tool Registry, AX observation limits, approval, independent verification, cancellation, deadline and no-replay fences, remain in force.
- Existing Sessions created before CU-I have no mediator authority. They cannot acquire it implicitly during recovery or replay.
- If an existing protocol cannot satisfy strict structured-output or mediator constraints, that route remains unsupported; no generic compatibility claim is made.

#### H. CU-I.0 exit checklist
- [x] Primary/mediator roles and authority boundary frozen.
- [x] Native → strict structured output → explicit mediator → fail-closed precedence frozen.
- [x] Original Request digest AND bounded projection digest required.
- [x] Input/output/turn/deadline/retry/cancellation limits frozen.
- [x] Threat model and mitigations documented.
- [x] CU-A through CU-H boundaries explicitly preserved.
- [x] No runtime code or capability change in CU-I.0.

**Deliverable:** frozen contract and threat model. CU-I.0 is documentation/design completion only; no runtime code is in scope.

### CU-I.1 — Canonical Tool-intent envelope and provenance
- Inspect `provider_tool_contract.py`, admission events and Session replay before changing schemas.
- Specify a versioned intent/provenance envelope that distinguishes `native_provider`, `structured_output` and `mediator` origins.
- Bind every intent to exact Request, Session, primary Provider/Model fingerprint, active iteration/interaction, Tool schema version and task/prompt digest.
- For mediator-origin calls, additionally bind exact mediator Provider/Model fingerprint and explicit mediator configuration revision.
- Reject missing, stale, cross-role, cross-Request or cross-Session bindings.
- Preserve the existing one-active-Tool-Call constraint unless a separate ADR decision approves a bounded change.

**Deliverable:** contract schema, migration/replay policy and contract tests.

**Source implementation (2026-12-04):** Added `backend/agent/computer_use/provider_tool_intent.py` with immutable `ProviderToolIntent` envelope v1.0 and focused contract tests. It wraps, rather than changes, the existing `ProviderToolCall` v1 contract. Required provenance includes origin, Request ID, Session ID/revision, primary Provider/Model/fingerprint, active iteration/interaction IDs, both SHA-256 task digests, and exact Tool schema version/digest. Mediator-origin additionally requires a separately bound mediator Provider/Model/fingerprint and explicit configuration revision; mediator fields are forbidden on other origins. `to_dict()` emits an isolated versioned representation; `from_untrusted()` strictly validates its shape; `assert_matches()` checks the active Request/Session identity, revision, interaction slots, immutable task-manifest digest, and authoritative prompt/projection/schema digests.

**Native ingress composition (source implemented):** The existing native response ingress now builds the intent exclusively from the trusted Session snapshot, original task digest frozen in the Session task manifest, exact outbound Provider prompt digest, and Backend-owned Tool schema registry. It validates this envelope before invoking the existing Request-bound admission service. The envelope is returned as in-memory ingress correlation; no durable Session event, ProviderToolCall v1 payload, admission ledger or replay schema was changed.

**Migration/replay policy:** Existing ProviderToolCall v1 envelopes, durable Session event schema v1 and existing event payloads remain readable and unchanged. The new intent envelope is additive and is not retroactively synthesized for historical events or recovered Sessions. Historical/recovered Sessions do not gain mediator authority. The native route remains the only integrated route; structured-output and mediator routing remain disabled until their own reviewed CU-I tasks implement trusted route builders and ingress composition.

**Validation status (2026-12-04):** Source and regression-test changes are committed on `main`. Developer-reported local macOS validation for the current CU-I.1 implementation passed the focused eight-file suite (**104 passed, 1 non-failing AnyIO deprecation warning**), targeted Ruff (**All checks passed**), and targeted compileall (no reported errors). Exact commands and scope limitations are recorded in `docs/history/VALIDATION_LOG.md`. This is focused CU-I.1 validation only; full Backend, Desktop, live Provider and overall ADR-080 acceptance remain open.


### CU-I.2 — Native Tool Calling route consolidation
- Verify all four existing native adapter pairs end-to-end through ProviderBridge, response ingress, admission and the existing consumer.
- Make native capability the first route; do not add a parallel native request/response implementation.
- Ensure route selection is derived from exact trusted Provider configuration and protocol, not model-name heuristics or Provider-authored claims.
- Preserve exact model/session fingerprint drift rejection and current Tool ceiling narrowing semantics.

**Deliverable:** deterministic native route selection and regression coverage.

**Source implementation (2026-12-04):** The production route continues to use `ProviderToolCapabilityProfileResolver` to derive the adapter from the exact enabled Provider definition, Provider type, configured wire protocol, model identity and immutable Session fingerprint. `ProviderToolAdapterRegistry` remains the closed four-pair allowlist; `ProviderToolTurnContext` composes the paired request projector and response ingress; `ProviderBridge` transports the typed request; `ProviderToolResponseIngress` constructs and validates native provenance before existing Request-bound admission; `RequestWorker` forwards only the correlated durable receipt to `TrustedProviderToolConsumer`. No alternate route or execution path was introduced. Regression coverage now runs all four request projectors and corresponding response decoders through provenance-bound ingress/admission; protocol-specific HTTP wire projection and the existing RequestWorker/consumer lifecycle suites remain complementary coverage. This is source/test coverage, not live Provider acceptance or a claim that one test drives all four protocols through a real remote Provider.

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

**PARTIALLY IMPLEMENTED.** CU-I.2 native route consolidation and CU-I.3 structured-output route are source-wired with developer-reported focused local validation PASS. CU-I.4 mediator identity resolution is source-implemented and focused local validation PASS. CU-I.5 constrained mediator orchestration is source-wired through the existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer path with focused local validation PASS. CU-I.6 primary Tool Result continuation is source-implemented and focused local validation PASS. CU-I.7 explicit mediator opt-in, exact separate Provider/Model configuration, closed compatibility filtering, truthful route-precedence disclosure, Request-bound active-route persistence/Task status projection and Desktop Task Execution Viewer disclosure are implemented and focused-locally validated by developer report. CU-I.8 now routes mediator proposals through the same ProviderToolResponseIngress provenance/admission seam as native and structured output; Backend integration regressions exercise all three routes through real Request-bound admission and TrustedProviderToolConsumer, preserve primary identity, and cover disabled mediator, profile drift, timeout, cancellation, one-shot retry prevention and bounded/redacted projection. CU-I.8 source/tests are committed but local validation is pending. Live Provider acceptance and full ADR-080/CU-H acceptance are not claimed.


## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; FOCUSED PYTEST PASS; RUFF/COMPILEALL PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

CU-I.1 native ingress regression coverage now includes an ingress-level test proving that stale task-manifest provenance fails before the existing admission service is called. The test does not enable structured-output or mediator routing. Local revalidation remains pending.


## 2026-12-04 — CU-I.2 focused local validation update

Developer-reported post-correction Backend validation for the seven focused Provider Tool modules: Ruff **All checks passed!**; pytest **85 passed, 11 subtests passed, 1 non-failing AnyIO `PytestRemovedIn10Warning` in 0.71s**; and `python -m compileall -q .` from `backend/` completed without diagnostics. This closes only the focused local source/test/lint/compile gates for the native route consolidation. It does not prove live remote Provider calls, full all-four protocol runtime acceptance, Desktop integration or full CU-I acceptance. Structured-output and mediator routes remain disabled; no execution or approval authority changed.## 2026-12-04 — CU-I.3 structured-output decoder foundation (SOURCE COMMITTED; TRANSPORT WIRING/VALIDATION PENDING)

Added a strict OpenAI Chat Completions JSON-Schema response decoder for one registered Tool intent. The decoder builds a closed, versioned schema from the exact negotiated Tool subset, requires strict-compatible closed argument schemas, bounds the complete response to 8 KiB and nesting to 16 levels, rejects duplicate JSON keys, trailing prose, unknown envelope fields, unknown Tools, schema-version mismatch, invalid Tool arguments and multiple choices, then normalizes to the existing `ProviderToolCall` v1. `ProviderToolResponseIngress` now validates the canonical call against the trusted Registry and derives `structured_output` origin from the trusted decoder implementation before creating the Backend-owned provenance envelope and using existing Request-bound admission. Native adapters retain `native_provider` origin by default.

This is a partial CU-I.3 source slice, not an enabled production route: explicit Provider configuration/capability selection, OpenAI `response_format` request projection through `ProviderToolTransportRequest`/`DynamicHTTPProvider`, and AgentContainer composition remain pending. No automatic fallback or route switching was added. Focused tests were added but have not been run locally; no PASS is claimed.
## 2026-12-04 — CU-I.3 OpenAI strict structured-output route wiring (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

This update supersedes the earlier CU-I.3 decoder-foundation note above. The implementation now binds an explicit trusted computer_use_tool_mode into TrustedProviderToolCapabilityProfile and SessionBoundProviderToolCapabilities; the default remains native. Only structured_output with openai_chat_completions_v1 is accepted. AgentContainer selects the structured decoder only for that explicit mode and binds it to the exact negotiated Tool-name tuple. ProviderToolTurnContext projects the closed versioned JSON Schema into ProviderToolTransportRequest.response_format; DynamicHTTPProvider verifies that the typed transport mode matches the exact Provider configuration, sends OpenAI Chat Completions response_format, and omits native tools in this mode. Native protocol projections remain unchanged.

The decoder requires exactly one assistant choice finishing with stop, rejects refusal/native Tool Calls, limits content to 8 KiB and nesting to 16, rejects duplicate JSON keys/invalid JSON/trailing prose/unknown envelope fields/unnegotiated Tools/schema-version drift, and validates arguments against the trusted Registry before the existing provenance-bound ingress and Request-bound admission. Strict-schema-incompatible registered Tools fail closed during request projection. No regex/free-text fallback, automatic mode switching, new dispatcher, or execution authority was added.

Focused regression coverage now includes strict decoder rejection cases, exact negotiated allowlisting, explicit capability configuration, transport immutability, and OpenAI HTTP request projection. These tests have not been run locally in this environment. CU-I.3 is SOURCE-WIRED — LOCAL VALIDATION PENDING, not PASS; live Provider behavior and full ADR-080 acceptance remain open. CU-I.4 mediator, CU-I.5 fallback/continuation policy and later milestones remain unimplemented.


## 2026-12-04 — ADR-080 CU-I.3 focused local validation PASS

Developer-reported macOS/Python 3.14 validation against current `main` source HEAD `f20b6ff27399c913c969890351569ee5645e2494`:
- Focused CU-I.3/provider regression pytest selection: **121 passed, 42 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.82s).
- Targeted Ruff: **All checks passed!**
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local regression/lint/compile gates for the CU-I.3 source-wired structured-output route. The AnyIO warning originates in the installed AnyIO pytest plugin and did not fail the run. This is not live Provider compatibility or remote-call evidence, and does not close CU-I.4 mediator orchestration, CU-I.5 fallback/continuation, Desktop integration/disclosure, or full ADR-080/CU-H acceptance. No automatic fallback or new execution authority is implied.


## 2026-12-04 — ADR-080 CU-I.4 mediator profile and identity resolver (SOURCE + REGRESSION COMMITTED; FOCUSED LOCAL VALIDATION PASS)

Added `backend/agent/computer_use/provider_tool_mediator_profile.py` and `backend/tests/test_provider_tool_mediator_profile.py`. The resolver treats mediator selection as explicit opt-in in the primary Provider's trusted `computer_use_mediator` configuration. Disabled/absent configuration resolves to no mediator. Enabled configuration requires the exact Provider ID, Model ID and explicit configuration revision.

The immutable profile binds role=`mediator`, the distinct Provider/Model, the independently reconstructed non-secret Provider fingerprint, reviewed text protocol and configuration revision. Resolution rejects same-Provider substitution, missing/disabled/non-dynamic Providers, unsupported Provider types/protocols, local non-Ollama runtimes, model ambiguity/drift, primary Session drift/cancellation and unavailable configured credentials. Credential values are checked ephemerally and are never copied into the profile. The profile resolver performs no network request and does not dispatch, parse, admit, execute or approve anything.

This is the CU-I.4 configuration/identity slice only. No mediator call service, prompt projection, intent construction, admission path, route selection, fallback or Desktop control is enabled. Developer-local focused pytest, Ruff and compileall validation is PASS as recorded below.


### CU-I.4 focused validation — 2026-12-04

Developer-reported local Backend validation: the focused 12-module pytest selection passed **132 tests and 48 subtests**, with one non-failing AnyIO `PytestRemovedIn10Warning`; targeted Ruff for the mediator resolver and its test reported **All checks passed!**; and `python -m compileall -q .` completed without diagnostics. This validates only the trusted mediator profile/configuration and identity-resolution slice. No live mediator call, orchestration, prompt projection, intent/admission, continuation, fallback, Desktop disclosure or full ADR-080 acceptance is claimed.

## 2026-12-04 — ADR-080 CU-I.5 constrained mediator orchestration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a bounded mediator orchestration path and selected it only when the primary Session's trusted capability negotiation returns an empty advertised Tool set and the primary Provider has an explicitly enabled, separately fingerprinted mediator profile. Native and explicitly configured structured-output routes retain precedence; a failed native handshake is not silently converted into mediator use.

The mediator receives only the exact Request Task text, validated Task postconditions, authorized application IDs, and the exact selected Tool schemas from the Backend Registry. Credential-like Task content is rejected before projection. Input/output text is capped at 8 KiB, output tokens at 2,048, and transport time at the lesser of 15 seconds and the Request/Session remaining deadline. OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat use protocol-owned request fields; the transport performs one submission and no retry.

A durable `MediatorInvocationStarted` Session event is committed under the Request cancellation fence before network submission. The event is never rolled back, so timeout/cancellation/uncertain outcome prohibits replay within the same Provider interaction. Responses must contain exactly one completed assistant text result and one strict versioned JSON intent; duplicate keys, extra fields/prose, multiple choices/candidates, refusal, partial completion, unknown Tools and schema mismatch fail closed. Backend constructs the Tool Call ID, idempotency key and mediator provenance, binds a mediator-specific capability lease to the primary Session revision, revalidates Task targets/postconditions and current mediator fingerprint, then uses the existing Request-bound admission and RequestWorker → TrustedProviderToolConsumer path. The mediator does not dispatch Tools, create Operations, approve or execute Actions.

Regression source added for strict envelopes, projection bounds, mediator provenance/identity and durable one-shot claims. **Local pytest, Ruff and compileall have not yet been run on this revision; CU-I.5 is SOURCE-WIRED — VALIDATION PENDING, not PASS.** This does not claim live Provider acceptance, Desktop disclosure, or CU-I.6 primary continuation. Primary providers whose native capability negotiation itself fails remain fail-closed rather than silently switching routes.


## 2026-12-05 — CU-I.5 HTTP transport lint and regression correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Corrected the mediator HTTP transport's missing standard-library `json` import, consolidated its nested asynchronous client/stream context managers without changing the bounded streaming behavior, and changed the non-object decoded response classification to `TypeError`. Added a focused mocked transport regression for streamed JSON decoding. The ProviderBridge's broad ordinary-exception boundary is intentional: all mediator invocation failures are converted to the existing fail-closed/no-replay result, while process-control `BaseException` values continue to propagate; the Ruff suppression documents that boundary.

No routing order, mediator authority, Tool admission, approval, Action execution, replay or fallback semantics changed. Developer-local pytest, Ruff and compileall have not been run on this revision; CU-I.5 remains validation pending.


## 2026-12-05 — CU-I.5 targeted Ruff validation update (DEVELOPER-REPORTED)

After pulling current `main`, the developer applied the two remaining Ruff import-formatting fixes and reran the eight-file targeted Ruff command; result: **All checks passed!** The import-only corrections were pushed to `main` in commit `8c51481094cb2d16ab6d73007882858f93c99a8d`. The focused six-module pytest result (83 passed, 11 subtests, one non-failing AnyIO warning) and targeted compileall success were reported before these final import-only edits and have not been rerun afterward. CU-I.5 therefore has focused local pytest/compile evidence plus post-fix Ruff PASS, but exact-HEAD pytest/compileall reruns, live mediator Provider acceptance and subsequent CU-I slices remain open. No execution or approval authority changed.


## 2026-12-05 — CU-I.5 focused local validation PASS (DEVELOPER-REPORTED)

The developer reran the six-module focused pytest selection after the final import-only source corrections: **83 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.69s). Ruff with `--fix` on HTTP transport/ProviderBridge reported **All checks passed!**; the complete eight-file targeted Ruff selection also reported **All checks passed!**; targeted Backend compileall completed without diagnostics. This closes the focused local pytest/lint/compile gates for the reported CU-I.5 source state. The exact commands and warning detail are recorded in `docs/history/VALIDATION_LOG.md`. No live mediator Provider acceptance, CU-I.6 primary continuation, CU-I.7 Desktop disclosure/integration or full ADR-080/CU-H acceptance is claimed.


## 2026-12-04 — ADR-080 CU-I.6 primary Tool Result continuation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing read-only `observe_application` result path now records a durable `PrimaryToolResultContinuationStarted` Session event before relaying the bounded result to the primary Provider. The event binds the exact Request, Session, iteration, Provider interaction, Tool Call ID, canonical Tool Result SHA-256, and the primary Provider/Model/fingerprint. Session validation rejects stale interaction slots, cancellation, identity drift, malformed IDs/digests and unexpected event fields. The lifecycle service rejects a second claim for the same Tool Call or interaction; the claim is never cleared, so an uncertain Provider submission is not replayed.

RequestWorker now requires the live Request's exact primary Provider/Model/fingerprint to remain present and unchanged, checks the originally selected Provider ID, bounds the serialized Tool Result, and rechecks the same identity before preparing the next primary turn. It continues through the existing RequestWorker → ExecutionEngine → ProviderBridge path, without Task re-intake, mediator continuation, duplicate Operation, or additional execution authority. Observation remains untrusted data; Operation proposals still wait for the existing explicit approval and CU-E feedback paths.

Regression source covers successful claim persistence, duplicate-claim rejection, primary identity drift, and the RequestWorker observation continuation event. **Developer-local pytest, Ruff and compileall have not been run on this revision. CU-I.6 is SOURCE-IMPLEMENTED — LOCAL VALIDATION PENDING, not PASS.** No live Provider, Desktop CU-I.7 or full ADR-080/CU-H acceptance is implied.


### Developer-local validation follow-up (2026-12-04)

Developer-reported focused pytest passed with **85 passed, 1 warning, 11 subtests in 0.75s**, and focused compileall emitted no diagnostics. The subsequent focused Ruff run reported 9 findings; source fixes for those findings have since been committed on `main`. Because those pytest/compileall results predate the Ruff-remediation commits and the corrected Ruff command has not yet been rerun, CU-I.6 remains **SOURCE IMPLEMENTED — REVALIDATION PENDING**, not focused-validation PASS. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-04 — CU-I.6 focused local validation PASS (DEVELOPER-REPORTED)

The developer reran the focused Backend selection after pulling source commit `536639defee6a5e501d1d7ce4a45890004c5016a`: lifecycle/mediator/bridge/runtime/trusted-consumer pytest reported **85 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.70s); targeted Ruff across the Session domain, interaction lifecycle, RequestWorker and lifecycle tests reported **All checks passed!**; targeted compileall for the three changed source modules completed without diagnostics. Ruff's one-file `--fix` removed only a redundant blank line. That whitespace-only cleanup was committed and pushed as `1fcbdb980b82c0bb1a837f410d5f9257af35c980`.

CU-I.6 focused local pytest/lint/compile validation is now **PASS**. This evidence does not establish live Provider compatibility or remote-call behavior, CU-I.7 Desktop integration/disclosure, full Backend acceptance, or full ADR-080/CU-H acceptance. Continuation remains durable at-most-once admission; no exactly-once remote execution or new execution/approval authority is claimed. See `docs/history/VALIDATION_LOG.md` for commands and warning detail.


## 2026-12-04 — ADR-080 CU-I.7 Desktop mediator controls (SOURCE COMMITTED; LOCAL FLUTTER VALIDATION PENDING)

Added a dedicated Settings → Computer Use Tool Calling screen. It lists only enabled primary Providers and mediator Providers whose declared text capability, exact configured model and reviewed API/Ollama protocol satisfy the Desktop-side closed eligibility projection. The UI mirrors the Backend resolver's current protocol/model constraints; Backend remains authoritative and revalidates runtime identity, credentials, configuration fingerprint and Session binding before use.

Mediator opt-in is explicit and defaults off. The selected mediator Provider must be distinct from the selected primary Provider; the exact model ID is copied from that Provider's unambiguous trusted configuration, and a new configuration revision is stored under the primary Provider's existing `computer_use_mediator` configuration key. Unrelated Provider configuration is preserved. The mediator remains a proposal-only support role and receives no approval, Action or Workspace authority.

The UI explains Native → explicitly configured Structured Output → explicitly enabled Mediator → fail-closed precedence. It does **not** label a configured route as the active route: current Backend ingress/mediator provenance is in-memory and is not yet exposed through a Request-bound route-diagnostics response to Desktop. Implementing that diagnostics contract remains an explicit CU-I.7 gap; no route is inferred from Provider settings. Errors shown by this screen are fixed generic messages and do not display prompts, credentials or Tool arguments.

Source files: `desktop/lib/models/computer_use_tool_route_policy.dart`, `desktop/lib/screens/computer_use_tool_route_screen.dart`, `desktop/lib/screens/settings_hub_screen.dart`; regression source: `desktop/test/computer_use_tool_route_policy_test.dart` and `desktop/test/computer_use_tool_route_screen_test.dart`. Developer-local Dart formatting, Flutter tests and analyzer have not been run. CU-I.7 is **PARTIALLY IMPLEMENTED — LOCAL VALIDATION PENDING**, not PASS.


## 2026-12-05 — CU-I.7 Desktop validation feedback and correction (POST-FIX VALIDATION PENDING)

The first developer-local Flutter run on pre-fix checkout `a1ade35807fe116e780927fc82c6936b1e8973b3` reported a Widget test failure: the mediator `SwitchListTile` was under a decorated panel without its own Material surface, and the build exception prevented the opt-in key from appearing. The same run's analyzer reported two info-level deprecation notices for `DropdownButtonFormField.value`.

The source now gives the switch its own transparent Material surface and uses `initialValue` for both dropdowns. The Widget test also asserts the exact provider list URL and `include_disabled=false`. Fix commits are `46a1a5b5069e6440aa409d2eb95a349713a128dc` and `767d4133cf533326ed3fe3bd34aec84f3baa4a39`. No post-fix local validation has been reported; CU-I.7 remains **PARTIAL — VALIDATION PENDING**.

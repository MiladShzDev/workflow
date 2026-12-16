## CPC-001 Desktop transport enforcement — 2026-12-01

The five bundled cloud WebView integrations accept only `execution` and explicit `planning` at the Desktop bridge. `semantic_admission`, `chat`, and `question` are rejected before Provider controller access. This does not remove local semantic/NLU processing or the explicit Project planning interaction. See [Cloud Provider Completion Contract](CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

---

## 2026-11-30 — Retire cloud Provider request classification

This contract's former Provider-first Stage-A classification flow is retired for generic user requests. The cloud Provider is not asked to determine whether the request is CHAT, QUESTION, TASK, PROJECT or AMBIGUOUS, and it is not asked to generate a semantic intent graph. Natural-language request admission no longer invokes a cloud Provider interpreter.

The active generic flow is: local request gate → local bounded Action resolution when an explicit supported local operation is present → otherwise the original user request is sent directly to the selected Provider with the shared output-only prompt contract. Explicit mission: / project: prefixes remain local compatibility commands. They are not inferred by asking the cloud Provider to classify the request.

The output-only contract controls presentation, not execution authority. Code-only, JSON-only, translation-only, document-only and media-only are output-format instructions. They do not authorize Workspace mutation. All mutating Actions still require canonical ActionProtocol validation and Local Agent execution. The code-owned cloud Provider Capability Profiles are documented in docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md.

Media boundary (ADR-127): explicit image-generation requests now have a separate typed cloud-WebView capture and authenticated Chat Asset ingress path for ChatGPT, Gemini, Copilot and Perplexity; Claude remains excluded by its fixed profile. The source path is implemented, but focused local validation and live macOS WebView-to-Chat E2E remain pending. This media path does not alter local multimodal inference, authorize arbitrary remote URLs, or treat a Provider text claim as an image artifact.

Supersedes the earlier two-stage classifier/answer behavior documented below. Earlier entries remain as historical implementation notes, not the current contract. Backend tests, Ruff, formatting, compileall and live WebView/media E2E have NOT been run in this environment; no PASS is claimed.

---

## 2026-11-30 — Safe classifier rejection reason codes

The classifier now includes a bounded, allow-listed rejection reason in the raised admission error (for example `classification_markers_missing`, `intent_class_invalid`, or `confidence_out_of_range`). Provider-controlled free text is never copied into the exception. This makes a future admission failure diagnosable without exposing response content or credentials.

Source: `backend/agent/semantic/nlu.py` — `dae8cba5a50fb6b754591e6e806a13627ff766d0`.
Regression: `backend/tests/test_provider_first_semantic_routing.py` — `61366906bdfc228bed2d1b340a587c2cc96f05bb`.
Validation remains pending; pytest/Ruff/compileall were not run in this environment.

---

## 2026-11-30 — Stage-A classification marker formatting compatibility

The Stage-A classifier response extractor now accepts a narrowly bounded Markdown presentation wrapper around the existing request-specific semantic markers. It still requires exactly one matching BEGIN and END marker for the active request ID, in the correct order. Outside the markers, only blank lines or a single recognized ``` / ```json / ```text fence line are allowed; arbitrary prose, duplicate markers, and markers for another request remain rejected. A JSON fence inside the marker frame is also stripped before normal JSON validation. This is a formatting-compatibility change only: it does not relax the five-value intent-class allow-list, confidence bounds, language/evidence validation, or the fail-closed route.

Regression coverage: `backend/tests/test_provider_first_semantic_routing.py` covers an outer fenced frame, an inner JSON fence, rejection of prose outside the frame, and request-marker mismatch.

Source commit: `2a51de742ce4ba1ea39eee555bb27673f75275d2`.
Test commits: `eae606856111bb7d71d551beb0f6dccafc3c6cf3`, `37b27f5f624768d9c56a7a202ef6dddd30abc0a2`, `fff725c19948dfb24c28cf336168fda325725bb9`.

Backend pytest, Ruff, compileall and diff validation were NOT RUN in this environment. The user-local focused validation is pending; no PASS is claimed.

---

## 2026-11-30 — Stage A transport diagnostics and Stage B route evidence

The classification boundary now emits a metadata-only `SEMANTIC_CLASSIFICATION_PROVIDER_RETURN` event correlated by the outer `request_id`. It records envelope keys, success state, response type/length and parsed response keys; it never records the prompt, response body or credentials. The application boundary emits `SEMANTIC_ADMISSION_START` and `SEMANTIC_ADMISSION_RESPONSE_ONLY_ROUTE` (`stage_b_required=true`) so operators can distinguish successful CHAT/QUESTION admission from later response generation. Existing Desktop `E2E SEMANTIC_CAPTURE`, `E2E SEMANTIC_ACCEPTED` and rejection diagnostics remain the evidence for the WebView extraction boundary.

For `say hello`, Stage A must return CHAT without answering; only Stage B returns the greeting. A correct Stage A classification does not prove Stage B ran or completed. Correlate Desktop, Backend admission and execution logs using the same `request_id`. Do not log full provider prompts/responses or relax marker/schema validation.

Validation status: regression source committed; developer-local validation and live WebView E2E pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Classify rich direct answers as response-only

A request for a recipe, instructions, formatted text, or an accompanying image is CHAT/QUESTION when the deliverable is an answer in the current chat. TASK is reserved for a bounded application operation against a concrete target (for example, a file, command, workspace mutation, or explicitly requested coding operation). Formatting requirements or a requested accompanying image do not by themselves make intent ambiguous. The provider classifier still decides the route; deterministic code does not infer intent from keywords.

## 2026-10-21 — Separate request classification from answer generation

The first Provider interaction is a classification-only conversation. It must return the request type (PROJECT, TASK, CHAT, QUESTION, or AMBIGUOUS) in the bounded internal envelope with request-specific BEGIN/END markers. It must not answer the user or generate requirements, operations, artifacts, or a Project plan.

For CHAT and QUESTION, the classifier interaction is completed and closed before a second, fresh Provider interaction receives the original user request. The second interaction is response-only: it must return the actual answer framed by the request-correlated response markers, and the extractor removes only those markers while preserving answer content. It must not use the semantic JSON schema as the final answer format.

Implementation status: CHAT/QUESTION routes directly from classification to a fresh response-only interaction. PROJECT routes directly to the dedicated project-planning template in a separate interaction, and both textual answer and planning responses require request-correlated framing. TASK still uses a separate structured semantic-resolution interaction. Local tests and live macOS E2E are required before acceptance.

---

## 2026-10-21 — Validate the body without stripping request correlation framing

The follow-up macOS E2E showed the Desktop bridge now retained the complete 1,111-character response, but `network_acceptable=false` caused `semantic_candidate_invalid` and an empty bridge response. Code inspection identified that the Desktop semantic validator tried to JSON-decode the whole framed response. It now checks that the BEGIN/END markers carry the same 20-hex request token and validates the JSON body between them, while leaving the original framed response intact for backend correlation validation. Tests were added for valid and mismatched marker tokens. Commits: `10f82a32c2bf956bb75d87bdbdffe9f8e16bc6de`, `5fd691a62dec38e1268e77dee7618841e93491c3`, `4c6bbc6f342c26daec1b5ae05656af69daff457b`. Local Flutter validation and live macOS E2E are pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-21 — Preserve semantic framing across the Desktop bridge (LOCAL VALIDATION REQUIRED)

Live macOS evidence showed the bridge extracted a 980-character semantic JSON candidate while the response-text extractor reconstructed 1,061 characters; the backend then rejected the response as `semantic_response_markers_missing`. The semantic network-response path had been returning `extractChatGPTJsonFromSse(...)`, which strips the provider's surrounding request-specific BEGIN/END markers before the backend can validate them. The Desktop bridge now returns the complete assistant text for `semantic_admission`, preserving the markers for backend correlation validation. Regression coverage added. Source commit: `5db2bbdd579ad1b70fa969375ef58fcf1accfec6`; test commit: `aa7ec923f07cd96b75604e6a5b51ba8a7ee5dded`. Local Flutter tests and live macOS E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-21 — Preserve semantic framing across the Desktop bridge (LOCAL VALIDATION REQUIRED)

Live macOS evidence showed the bridge extracted a 980-character semantic JSON candidate while the response-only extractor reconstructed 1,061 characters; the backend then rejected the response as `semantic_response_markers_missing`. The semantic network-response path had been returning `extractChatGPTJsonFromSse(...)`, which intentionally strips the provider's surrounding request-specific BEGIN/END markers before the backend can validate them. The Desktop bridge now returns the complete assistant text for `semantic_admission`, preserving the markers for backend correlation validation. Regression coverage added. Source commit: `5db2bbdd579ad1b70fa969375ef58fcf1accfec6`; test commit: `aa7ec923f07cd96b75604e6a5b51ba8a7ee5dded`. Local Flutter tests and live macOS E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-10-21 — Semantic response framing (VALIDATION PENDING)

Stage A prompts now include request-specific begin/end markers. The backend validates the matching markers and strips them before JSON canonicalization; missing or mismatched markers fail closed. Tests and live macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

# Provider-First Semantic Request Contract

Status: ACCEPTED DESIGN / IMPLEMENTATION IN PROGRESS
Owner: Agent Core
Scope: semantic interpretation and routing of user requests before user-facing execution.

## 1. Decision

Every non-empty, non-explicit user request enters the provider-backed semantic admission boundary before application routing. The Provider interprets intent; deterministic application code validates and canonicalizes the result, enforces policy, and routes the request. Keyword/regex heuristics must not be the authority for classifying natural-language intent.

Explicit machine-readable command prefixes such as `mission:` and `project:` remain a backward-compatible, explicit contract. They are not examples of inferred natural-language classification.

## 2. Combined architecture

```text
User
  ↓
Flutter Desktop UI
  ↓
WebView Provider UI
  ↓
Flutter Bridge
  ↓
FastAPI Backend / RequestWorker
  ↓
Task Intake (identity, limits, cancellation, timeout)
  ↓
Provider Semantic Admission (non-executing NLU)
  ↓
Semantic Canonicalizer + Schema/Policy Validation
  ↓
Canonical Intent Router
  ├─ CHAT / QUESTION → Provider Execution → Response Parser → User
  ├─ TASK → Action mapping → ActionProtocol → ActionValidator
  │                                  → ActionExecutor → Workspace
  ├─ PROJECT → Provider Project Planner → durable project/plan materialization
  │                                      → WAIT_FOR_USER_APPROVAL
  │                                      → Resume Build → Task Scheduler/Executor
  └─ AMBIGUOUS / invalid → clarify or fail closed; no side effects
```

Provider interpretation and user-facing response generation are separate interactions under one outer `request_id`. The original user request is preserved and passed to execution; the semantic intent is routing context, not a replacement for the request.

## 3. Semantic envelope (schema version 1)

Provider Stage A returns one JSON object and no prose wrapper:

```json
{
  "schema_version": "1",
  "language": "fa",
  "confidence": 0.98,
  "intent_class": "CHAT",
  "evidence": ["Short factual reason for the classification"],
  "goal": "Canonical description of the user's goal",
  "entities": {},
  "requirements": [],
  "constraints": {},
  "operations": []
}
```

Required fields and constraints:
- `schema_version`: string, currently `"1"`.
- `language`: non-empty language tag or `"unknown"`.
- `confidence`: finite number in [0, 1]. It is advisory; it never grants execution permission.
- `intent_class`: one of `PROJECT`, `TASK`, `CHAT`, `QUESTION`, `AMBIGUOUS`.
- `evidence`: array of short strings; do not include hidden chain-of-thought.
- `goal`: concise user-goal paraphrase; may be empty only when the request is genuinely unclear.
- `entities`, `constraints`: JSON objects.
- `requirements`, `operations`: arrays. Every operation is a proposed semantic step, not an executable capability grant.
- Unknown schema versions, malformed values, invalid operation kinds, and ambiguous conflicting envelopes fail closed.

Compatibility note: the current canonicalizer may accept legacy provider payloads without `schema_version` during migration. New prompts and tests target version 1; strict rejection of legacy payloads requires a separate migration decision.

## 4. Intent routing semantics

- `CHAT`: conversational answer; no Workspace mutation.
- `QUESTION`: answer/research; no Workspace mutation unless a separate, explicit action is authorized by policy.
- `TASK`: bounded operation request; map only validated operations to canonical Actions.
- `PROJECT`: project-planning workflow. Persist the project and plan, then pause for explicit user approval. No implementation task may start before Resume Build.
- `AMBIGUOUS`: ask a focused clarification or return a safe semantic-resolution error. Never guess a destructive action.

Intent class does not itself authorize an Action. Policy is deterministic and remains authoritative after the model decision.

## 5. Trust and execution boundaries

1. Provider output is untrusted data.
2. Semantic admission never executes Actions and never emits the final user-facing completion.
3. Natural-language response bodies may be plain text or supported rich content. They are not required to be JSON Action envelopes.
4. Response parsing and Action parsing are separate contracts. A non-JSON answer is valid for CHAT/QUESTION if it meets the response contract.
5. Any Workspace mutation must follow `Provider Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.
6. Raw HTML, DIL fragments, Markdown, or provider response text must never be treated as filesystem instructions or written to Workspace unless the user explicitly requested that artifact and a validated Action authorizes it.
7. Provider must never directly mutate Workspace, execute commands, or bypass Local Agent.
8. Project creation must persist plan artifacts and remain in review-required state until explicit Resume Build.

## 6. Lifecycle and reliability

- `request_id` identifies the outer user request. `interaction_kind` is explicit and must be one of `semantic_admission` or `execution`; prompt-text inspection is not lifecycle authority.
- Stage A must finish and validate before Stage B begins. No concurrent stages for the same outer request.
- Each stage has a bounded timeout and cancellation propagation.
- Late responses from cancelled, expired, or superseded interactions must not overwrite current request state.
- At most one selected Action graph may be executed for an outer request. Multi-provider fan-out must not duplicate side effects.
- Empty or missing execution output is an execution/capture failure, not a classification failure.
- Invalid semantic output returns a typed `semantic_resolution_failed` outcome instead of waiting for a generic execution timeout.
- Diagnostics may log request ID, stage, response length, parse category and schema failure codes; never log secrets or full provider content.

## 7. Four baseline acceptance examples

| User request | Stage A intent | Expected Stage B behavior | Workspace mutation |
|---|---|---|---|
| `say hello` | CHAT | Return a greeting as ordinary response text | None |
| `print ok` | CHAT if it means reply text; TASK only when an execution target is clear | If ambiguous about a target, clarify; do not assume file output | None unless explicit, validated task |
| `هوای شیراز امروز چطور است؟` | QUESTION | Return an answer/research result as ordinary response content | None |
| `what is the best product of OpenAI?` | QUESTION | Return a comparison/recommendation in ordinary response content | None; never create `DIL.useState` or any other file implicitly |

## 8. Acceptance tests

- CHAT and QUESTION requests must invoke provider semantic admission and route to normal execution without local keyword classification.
- Valid natural-language responses that are not JSON must not be rejected merely for not being Action JSON.
- Missing/empty execution capture must produce a bounded, typed failure; it must not report success.
- A response that contains HTML or a DIL snippet must not cause a Workspace write unless a separately validated create/write Action matches an explicit user request.
- Invalid/ambiguous semantic envelopes must not reach execution or Workspace.
- TASK Actions must be allowlisted and validated by ActionValidator/Executor.
- PROJECT must create durable plan state and stop before implementation until Resume Build.
- Cancellation, timeout, late-response and duplicate-execution regressions must remain covered.

## 9. Rollout

Phase A (this change): publish this contract, record ADR, and add focused regression tests for provider-first routing and non-mutating CHAT/QUESTION admission.
Phase B: reconcile the request entrypoint so all natural-language routes use the same admission boundary; remove only duplicate classification heuristics proven unused.
Phase C: separate response extraction from semantic/action-envelope extraction and fix the observed empty execution capture.
Phase D: real macOS Desktop E2E for the four baseline requests, then the project plan/review/Resume Build scenario.

Phase 25.7 remains OPEN / NOT ACCEPTED until the required real Desktop project-flow evidence passes.


## 2026-10-20 — Semantic admission request-context isolation

Stage A must classify only the current request, not inherited provider conversation context. The prompt now JSON-encodes the current request as untrusted data and explicitly instructs the provider to ignore prior messages, prior goals, and saved context. This is a mitigation, not a hard isolation boundary: the provider UI may still carry conversation history, so acceptance requires both the prompt-isolation regression test and a live E2E proving a simple current request does not inherit an unrelated prior goal. If the mismatch persists, the next architectural step is a dedicated fresh provider conversation/session for semantic admission. Validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-11-30 — Desktop outbound prompt verification diagnostics

The ChatGPT WebView outbound-body gate remains fail-closed and still requires an exact string match for the original Stage-A prompt in the parsed `/backend-api/f/conversation` POST JSON. To diagnose `outbound_prompt_mismatch` without exposing prompt or request content, the bridge now reports only bounded metadata: body source (`init_string` / `request_clone` / `unavailable`), JSON parse state (`parsed` / `invalid_json` / bounded-read state), expected prompt character count, visited string-value count, and longest observed string length. No keys, values, prompt fragments, hashes, cookies, or tokens are logged. A syntactically invalid JSON body is distinguishable from a parsed body that lacks the exact prompt. This is diagnostic instrumentation only; it does not relax verification or change provider routing. Local Flutter validation and live macOS E2E are pending.


## 2026-11-30 — Provider request classification removed

This decision supersedes the earlier Provider-first Semantic Request Admission flow. A Provider must not classify the original user request or return an intent class to authorize routing. The application no longer invokes Provider-backed classify_async / resolve_async from ApplicationIntentIntegrationBoundary.evaluate_async for generic requests; those requests continue to the normal request path unchanged. Explicit local project prefixes retain the existing local admission behavior.

No generic request classification retry is permitted. Request context, when available, is attached locally by TaskRunner and is not used as a Provider classification signal. The Provider-facing prompt contract is output-only and is defined in PROVIDER_CONTRACT.md.

This removal does not grant Provider output execution authority. Provider-generated Actions remain untrusted and must pass the canonical ActionProtocol, ActionValidator and ActionExecutor boundaries. Semantic parsing of a Provider response for the existing Action boundary is distinct from asking the Provider to classify the user's original request.

Validation: local test execution and live WebView E2E are pending; no PASS is claimed.

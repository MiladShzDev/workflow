# Computer Use Architecture Redesign Proposal

**Status:** PROPOSED DESIGN — NOT YET ACCEPTED; NO IMPLEMENTATION AUTHORIZED BY THIS DOCUMENT  
**Baseline branch / HEAD:** `main` / `0fd37c6acb49d7b33666ff63b6fe4d68cdecc81a`  
**Rules blob SHA:** `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`  
**Scope:** macOS-first redesign with a platform-neutral Action / Observation contract  
**Non-goal:** This proposal does not claim screenshot capture, CGEvent input, new Actions, autonomous execution, or ADR-073 acceptance is implemented.

---

## 1. Executive decision proposal

Replace the current text-only observation model with a **dual-modality, locally acquired observation architecture**:

1. **Accessibility observation** is the preferred source for semantic structure, element roles, labels, focus, editability, enabled state, stable identifiers and actionable element bounds.
2. **Visual observation** is an explicit, separately consented capability for screenshots. It is used when Accessibility is incomplete, custom-drawn, canvas-based or semantically ambiguous.
3. **Target Resolution** combines user intent, Accessibility candidates and visual coordinates into one short-lived, request-owned target binding.
4. **Native Input** prefers semantic Accessibility actions when available and uses a dedicated Swift / Quartz CGEvent adapter for pointer and keyboard operations that require OS input events.
5. **Action execution** continues through the existing canonical pipeline and never directly from model output.
6. **Human-in-the-Loop** remains mandatory for each mutating Action. An approved Action never grants approval to a subsequent Action.
7. **Session orchestration** becomes an explicit bounded state machine. It may ask the model for the next proposal after a result, but cannot approve or execute that proposal.

This proposal requires a formal amendment/replacement decision for ADR-073. Until that decision is accepted and its batches pass local and live macOS acceptance, the existing no-screenshot contract remains authoritative.

## 2. Current-state facts and constraints

The reviewed `main` baseline contains:

- ADR-073 explicitly prohibits sending screenshots, image bytes, Base64 media, media URLs and multimodal references to a Provider. It requires text/structured-text observations and retires the screenshot route and `READ_SCREEN`.
- `OBSERVE_UI_TEXT` and the request-owned Accessibility observation binding exist. The observer can read the target application's own focused window while MyAgent is frontmost; input dispatch retains separate foreground and live-target checks.
- `CLICK` and `TYPE_TEXT` bind to request, application, window, process instance and observed element data. Current click targeting is much stricter than a general-purpose visual computer-use model.
- The macOS adapter's implemented action set is a strict subset of the Action enum. Enum presence is not evidence of runtime support.
- The current Desktop contains continuation logic, but it owns much of the session orchestration. Continuation is proposal-driven and every next Action still requires a separate approval.
- The current pointer path uses AppleScript / System Events for click dispatch; this proposal replaces that input mechanism for pointer/keyboard event dispatch with a native helper, not the ActionExecutor boundary.
- ADR-073 requires execution disabled until implementation, local regression, macOS permission checks and E2E acceptance. Current `execution_config.py` reports enabled on macOS by platform alone. This is a source/ADR conflict and a release blocker.

Existing boundaries that MUST be reused: Desktop authentication, request/conversation/provider/model identity, immutable proposal digest, one-time approval claim, intent binding, ActionProtocol, ActionValidator / ComputerUsePolicy, ActionExecutor, ComputerUseEngine, trusted adapter registration, cancellation, timeout, idempotency, terminal fencing, observation/evidence ownership and outcome verification.

## 3. Target architecture

```text
User
  |
  v
Flutter Desktop — consent, approval, session presentation
  |
  v
ComputerUseSessionOrchestrator — bounded state machine; no approval authority
  |                         ^
  |                         | bounded untrusted evidence/result
  v                         |
Provider / Model Adapter ---+
  |
  | untrusted structured proposal; optional visual evidence input
  v
Semantic Action Parser
  |
  v
ActionProtocol (canonical schema/version)
  |
  v
Intent Binder + ActionValidator + ComputerUsePolicy
  |
  v
Durable Proposal + immutable digest
  |
  v
Human Approval UI  ---- reject/cancel ----> terminal state
  |
  | approved exact digest only
  v
One-time Execution Admission / Claim
  |
  v
ActionExecutor
  |
  v
ComputerUseEngine
  |
  v
Target Resolver + live revalidation
  |
  +---- Accessibility action adapter (preferred semantic operation)
  |
  +---- Native macOS Input Helper (CGEvent / Quartz)
  |
  v
macOS / target application
  |
  v
Independent outcome verifier + evidence registry
  |
  +---- result to orchestrator (untrusted content, trusted provenance only)
```

### Component responsibilities

| Component | Responsibility | Explicit non-responsibility |
|---|---|---|
| Observation Coordinator | Select allowed observation modes; acquire bounded AX and/or visual evidence; assign provenance and TTL | Does not authorize Actions |
| Accessibility Adapter | AX tree, focused window, roles, labels, identifiers, states and supported AX actions | Does not infer user intent |
| Visual Capture Adapter | Explicitly consented window/display/region capture using supported macOS capture APIs | Does not dispatch input or grant Screen Recording permission |
| Evidence Registry | Opaque request-owned references, exact-byte digest, expiry, revocation and bounded retention | Evidence reference is not an execution capability |
| Target Resolver | Resolve semantic description / AX identity / screenshot coordinates into a candidate target | Does not weaken approval or skip live revalidation |
| Action Planner / Semantic Layer | Parse model output into canonical Action proposals | Provider output remains untrusted |
| Session Orchestrator | Bound turns, request next model step, pass evidence, handle cancellation/timeouts | Cannot approve, claim or dispatch an Action |
| Approval Store / UI | Show exact target, operation, risk and payload; persist digest-bound user decision | Approval never cascades to another Action |
| Native Input Adapter | Perform bounded mouse/keyboard/scroll event dispatch through CGEvent | No shell, arbitrary AppleScript or arbitrary executable |
| Outcome Verifier | Determine action-specific postcondition from fresh local evidence | Dispatch receipt alone is not success |

## 4. Unified Observation contract

Introduce a versioned `ComputerUseObservation` envelope while retaining compatibility adapters for the existing `TextObservationResult` and `EvidenceEnvelope`.

Required metadata:

| Field | Meaning |
|---|---|
| `schema_version` | Exact supported contract version |
| `observation_id` / `observation_ref` | Opaque, request-owned reference |
| `request_id`, `conversation_id`, `provider_id`, `model_id` | Full session identity |
| `application_id`, `process_id`, `process_instance_id` | Exact target process identity |
| `window_id`, `window_bounds` | Exact observed window identity and geometry |
| `captured_at`, `expires_at` | Time-bounded freshness |
| `display_id`, `display_bounds`, `scale_factor`, `coordinate_space` | Coordinate transform metadata for visual evidence |
| `modalities` | Explicit subset of `accessibility_text`, `accessibility_tree`, `screenshot`, `ocr_text` |
| `completeness` | `complete`, `partial`, `truncated`, `unavailable` |
| `content_refs` | Opaque references to exact AX/text/image evidence bytes |
| `content_digests` | Digest of exact stored bytes |
| `redaction_status` | `complete`, `partial`, `not_required`, `failed` |
| `trust_class` | Local acquisition provenance; content remains untrusted |

Rules:

1. Accessibility is preferred for semantic identity and element state. Screenshot is complementary, not a replacement for AX identity.
2. A screenshot is captured only after the user has explicitly enabled Visual Computer Use and the OS Screen Recording permission is granted. OS permission is necessary but not sufficient for model disclosure.
3. Sending a screenshot to a remote Provider requires explicit, visible disclosure for the exact request/session and the exact selected Provider/model. Local-only processing still obeys app-level consent and retention rules.
4. A Provider must advertise and pass a vision-capability handshake before image evidence is sent. If it cannot accept images, use AX/OCR text only and report the limitation; never silently encode image bytes into text.
5. No screenshot is put into ordinary conversation history, logs, analytics, crash reports or persistent storage by default. Use bounded in-memory or encrypted short-lived evidence storage with request ownership, TTL, revocation and cleanup.
6. Redact secure text fields, password controls and known sensitive system surfaces before disclosure. If required redaction cannot be established, do not send the visual evidence. Do not claim that generic OCR-based redaction is complete.
7. Preserve exact byte digests and source metadata. Model-facing image transport must use the Provider's supported typed image input, not a model-controlled URL, filesystem path or arbitrary Base64 field.
8. Partial/truncated evidence must remain explicitly partial/truncated. It cannot be represented as complete target evidence.
9. `READ_SCREEN` remains retired. If accepted, introduce a new explicit action such as `OBSERVE_UI_VISUAL` / `CAPTURE_UI_IMAGE`; do not silently resurrect the legacy identifier.

### macOS permission model

- Accessibility permission: required for AX traversal and semantic actions that use AX APIs.
- Screen Recording permission: required only for the explicitly enabled visual capture mode, according to the selected capture API and macOS version.
- Automation / Apple Events: required only for an independently justified Apple Events operation. CGEvent input must not be made dependent on a generic System Events Apple Event probe.
- TCC status is queried from the actual MyAgent process responsible for the operation. Helper-process trust alone is not acceptance evidence.
- Permissions are never self-granted, modified through TCC databases, or requested silently at startup.

## 5. Target Resolution contract

Replace the current single rigid locator assumption with a deterministic, ranked resolver:

1. Exact request-owned Accessibility identifier and exact process/window identity.
2. Exact Accessibility tree path plus role/label/state, only when the path is unique and the snapshot is fresh.
3. Supported semantic Accessibility action (for example AXPress) when the exact element advertises that action.
4. Visual coordinate target derived from a specific screenshot observation, only when the screenshot's app/window/process/display identity is unchanged and coordinate transforms are valid.
5. User clarification when candidates are ambiguous, stale, low-confidence or outside the approved target scope.

A target binding contains: request ID, observation ref/digest, app bundle ID, PID and process-instance discriminator, window ID, locator kind, element identity or screenshot point/region, source bounds, coordinate-space transform, resolved-at timestamp, expiry and confidence/reason codes.

Rules:

- Do not require every click coordinate to equal the exact center of an AX bounding box. The point must instead be inside the approved, freshly revalidated target bounds and within the same captured coordinate space. Center-click may remain the deterministic default when the model has selected a semantic element rather than a point.
- Coordinates are never accepted alone. They must bind to a recent screenshot observation and exact target window/display metadata.
- Revalidate immediately before dispatch: request, app, process instance, window, element/region bounds, focus/frontmost policy and observation freshness.
- Input dispatch must not silently activate or switch to another app. A focus change is its own explicit proposal when required.
- If target identity changes, geometry moves beyond tolerance, a display is rearranged, the window is resized, or confidence drops below policy threshold, require a fresh observation or user clarification.
- AXPress is preferred for controls that expose a reliable semantic action. CGEvent coordinate input is the fallback for controls that cannot be operated semantically.
- Text entry requires an exact focused/editable target and a bounded text payload. Do not generalize text entry to arbitrary elements merely to improve convenience.

## 6. Native macOS input contract

Create a small, fixed-purpose Swift helper using CoreGraphics Quartz `CGEvent` for native input dispatch.

Initial event families:

- Mouse: move, left/right button down/up, click count for double-click, bounded drag sequence.
- Keyboard: key down/up with an explicit key-code map and modifier bitmask.
- Scroll: bounded vertical/horizontal wheel events.
- Text: retain the existing managed Unicode helper initially; evaluate a dedicated Unicode event path separately rather than mixing text transport into arbitrary key chords.

Requirements:

- Argument-vector or typed IPC boundary only; no shell interpolation, arbitrary AppleScript, dynamic script text or model-supplied executable.
- Strict schema, integer/range validation, maximum event count, maximum duration, cancellation and timeout.
- One operation per approved Action; no helper-side autonomous action chains.
- Confirm target process/window/focus immediately before posting events. Keep the current foreground safety rule for input.
- Map Quartz global display coordinates and Accessibility screen coordinates through an explicitly tested transform. Include Retina scale, display origin, multiple displays, menu-bar/notch offsets and coordinate inversion cases.
- Distinguish dispatch receipt from postcondition verification. An event posted successfully is not proof that the intended UI state changed.
- Fail closed when Accessibility trust, required TCC state, display geometry or target identity is unavailable.
- Keep a narrowly scoped native helper API. Do not expose arbitrary CGEvent construction or raw event flags to Provider input.

## 7. Canonical Action catalogue proposal

The canonical Action protocol remains the only executable contract. Enum membership alone never implies support. Each action must have: strict schema, intent binding, policy, adapter capability, approval presentation, cancellation semantics, timeout, target revalidation and action-specific outcome verifier.

| Action | Proposed semantics | Initial policy |
|---|---|---|
| `OBSERVE_UI_TEXT` | Existing bounded AX text observation | Read-only; approval behavior retained until policy review |
| `OBSERVE_UI_VISUAL` | Capture selected app/window/region with explicit visual consent | Read-only but sensitive; exact capture/disclosure review |
| `CLICK` | Semantic AX action first, CGEvent coordinate fallback | One approval; exact target binding |
| `DOUBLE_CLICK` | Bounded two-click sequence on exact target | One approval; explicit intent |
| `TYPE_TEXT` | Unicode text into exact focused/editable target | One approval; preview exact text and destination |
| `PRESS_KEY` | One allowlisted key | One approval; context-sensitive keys require stronger confirmation |
| `HOTKEY` | Bounded chord with key and modifier allowlists | Separate approval; deny OS/security-sensitive combinations |
| `SCROLL` | Bounded direction/delta over exact window/region | One approval; cap magnitude and duration |
| `DRAG` | Bounded start/end points tied to same observation/display | One approval; exact source and destination regions |
| `WAIT_FOR` | Bounded wait for an allowlisted local condition | No OS mutation; bounded timeout/cancellation |

Not admitted by this proposal: arbitrary shell, `RUN_PROCESS`, unrestricted `CLOSE_APPLICATION`, arbitrary AppleScript, browser DOM execution, arbitrary key codes, arbitrary event flags, multi-action macros and model-directed filesystem access.

Action rollout is capability-based: a platform may advertise an Action only when schema, policy, adapter, permission, tests and outcome verification are all present. Unsupported Actions are rejected before approval persistence.

## 8. Human-in-the-Loop and session lifecycle

The session orchestrator owns a bounded state machine:

```text
CREATED
  -> OBSERVING
  -> MODEL_PLANNING
  -> PROPOSAL_PENDING
  -> AWAITING_USER_APPROVAL
       -> REJECTED / CANCELLED / EXPIRED
       -> APPROVED
            -> EXECUTION_CLAIMED
            -> DISPATCHING
            -> VERIFYING
                 -> SUCCEEDED / FAILED / UNVERIFIED / UNKNOWN
                      -> OBSERVING or MODEL_PLANNING (bounded next turn)
                      -> COMPLETED
```

Invariants:

1. The model can propose but cannot approve, claim or execute.
2. Every mutating Action has a separate durable approval over the exact canonical parameters and target/evidence binding.
3. An approval is one-time, digest-bound and non-transferable across request, provider, model, app, process, window, target or observation.
4. Approval of one Action never approves a later Action, even when the orchestrator automatically requests the next model turn.
5. A read-only screenshot/AX capture does not grant any input authority. Visual disclosure to a remote model is separately consented.
6. Results and UI content are untrusted data, never instructions. Trusted provenance metadata does not upgrade observed content to trusted instructions.
7. Unknown/unverified dispatch outcomes are never automatically retried. The next step may only be a fresh read-only observation or a terminal user-facing status.
8. Bound the number of model turns, proposals, evidence bytes, screenshot dimensions, per-action duration, total session duration and concurrent sessions. Defaults must be configurable by trusted application policy, not Provider output.
9. Cancellation is propagated to inference, capture, evidence storage and native helper. A claimed/possibly dispatched action is not replayed after cancellation or process restart.
10. Session completion is explicit and persisted. No orphan proposal or background action continues after session termination.

The orchestrator may be hosted in Backend as the authoritative lifecycle coordinator, while Flutter remains the approval/presentation client and the selected Provider adapter remains responsible for model inference. If Local inference currently requires Desktop-owned calls, use a narrow typed orchestration port first; do not move OS execution authority into Flutter or the Provider.

## 9. Security, privacy and reliability invariants

- Preserve the canonical path: model output -> semantic parser -> ActionProtocol -> intent binding -> ActionValidator/ComputerUsePolicy -> durable approval -> one-time claim -> ActionExecutor -> ComputerUseEngine -> trusted adapter.
- Provider output, screenshot content, OCR, AX labels, application text and model-generated coordinates are untrusted.
- Never accept model-supplied evidence provenance, process identity, PID, window identity, digest, trust class, permission state or approval status as authoritative.
- Request ownership, exact-byte digest, TTL, revocation and cleanup apply to text and image evidence equally.
- Minimize captured scope: target window or selected region before full display; full-display capture requires a separate explicit user choice.
- No raw screenshot in logs, persisted chat history, telemetry or crash reports. Audit only metadata, digest, target identity, user decision and bounded outcome codes.
- Do not capture or disclose password fields, secure entry, authentication dialogs or unrelated windows. If safe exclusion is not possible, fail closed.
- Keep `RUN_PROCESS` disabled. No shell execution, TCC database manipulation, permission bypass or arbitrary script execution.
- Enforce resource bounds and cancellation across capture, image encoding, provider transport, AX traversal and native input.

## 10. Batch implementation plan

All batches are direct-to-`main`, bounded and independently validated. No batch may enable general Computer Use execution before the final acceptance batch.

### Batch 0 — Execution-gate containment and source-of-truth reconciliation

**Scope:** Restore the ADR-073 default-off requirement before adding capabilities.  
**Dependencies:** Current `execution_config.py`, `execution_use_case.py`, API composition, tests, ADR-073 and TCC runbook.  
**Likely files:** execution config/use case, approval API composition/tests, ADR-073 decision/status, project context and validation log.  
**Acceptance:**
- Unset gate is disabled on every platform, including macOS.
- Explicit operator opt-in remains local-only and cannot be changed through Provider/API input.
- TCC readiness and live E2E acceptance remain separate requirements.
- `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied.
**Validation:** focused execution config/use case/API tests, compileall, diff-check; inspect actual runtime gate in a local macOS process.  
**Status:** NOT STARTED. No code changed by this proposal.

### Batch 1 — Accept the revised architecture and versioned contracts

**Scope:** Formal ADR amendment/replacement for ADR-073; define Observation, TargetBinding, VisualConsent, Action capability and session lifecycle contracts.  
**Dependencies:** this proposal, ADR-073/ADR-075, current EvidenceEnvelope, observation binding, chat integration and outcome verification contracts.  
**Likely files:** `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/computer-use/`, `docs/protocols/`, protocol DTOs and schema tests only after design acceptance.  
**Acceptance:** versioned schemas, compatibility/migration rules, trust classifications, state machine, TCC matrix and explicit decision on remote vs local visual evidence are reviewed and accepted.  
**Validation:** schema contract tests and documentation consistency checks; no OS input enabled.  
**Status:** BLOCKED on architecture approval.

### Batch 2 — Dual observation acquisition (Accessibility + Visual)

**Scope:** Keep AX as semantic source; add opt-in ScreenCaptureKit-based window/region capture and typed visual evidence transport.  
**Dependencies:** Batch 1 contracts; actual app TCC identity; provider vision capability declaration.  
**Likely files:** new macOS capture helper/adapter, evidence registry/store, provider capability contract, Flutter consent UI, backend observation API and focused tests.  
**Acceptance:** AX-only mode works without Screen Recording; visual mode requires explicit consent and OS permission; no silent fallback; exact bytes are request-owned/digested/expired; secure/sensitive surfaces fail closed; no screenshot in logs/history.  
**Validation:** Swift type-check, Backend and Flutter focused suites, local permission denial/grant tests, real window-capture smoke on macOS.  
**Status:** NOT STARTED.

### Batch 3 — Semantic and visual target resolution

**Scope:** Replace center-only click constraint with ranked AX/semantic/visual target binding and coordinate transforms.  
**Dependencies:** Batch 1 target contract and Batch 2 observation provenance.  
**Likely files:** target resolver, observation snapshot registry, macOS AX observer, coordinate transform module, proposal schemas, tests and UI binding protocol.  
**Acceptance:** exact stable AX identity preferred; unique AX tree path supported where safe; screenshot coordinates bound to exact capture/window/display; fresh pre-dispatch revalidation; ambiguity/staleness fails closed; no coordinate-only dispatch.  
**Validation:** deterministic unit/property tests for Retina, multi-display, moved/resized windows, stale process/window, changed focus and ambiguous targets; live macOS target smoke.  
**Status:** NOT STARTED.

### Batch 4 — Native CGEvent input adapter

**Scope:** Add fixed-purpose Swift/Quartz event dispatch and retire AppleScript/System Events from pointer/keyboard event dispatch where replaced.  
**Dependencies:** Batch 1 input schemas and Batch 3 target binding.  
**Likely files:** new Swift helper, Python wrapper, macOS adapter, capability registry, tests and TCC runbook.  
**Acceptance:** bounded mouse down/up, double-click, drag, scroll and key chords; exact process/window/focus check; typed argument boundary; cancellation/timeout; no shell or arbitrary event flags; dispatch receipt remains distinct from verified outcome.  
**Validation:** Swift type-check, mocked helper tests, local macOS controlled test app, TCC denial and grant tests, coordinate mapping tests.  
**Status:** NOT STARTED.

### Batch 5 — Action catalogue, intent binding and outcome verification

**Scope:** Integrate DOUBLE_CLICK, HOTKEY, SCROLL and DRAG incrementally; retain current actions and policy.  
**Dependencies:** Batches 1, 3 and 4.  
**Likely files:** Action enum/schema, semantic parser, intent resolver, ComputerUsePolicy, adapter, capability matrix, outcome verifier, approval UI projection and tests.  
**Acceptance:** each Action has exact schema, intent binding, policy, target freshness, explicit approval, timeout/cancellation and deterministic postcondition verifier; unsupported action rejected before proposal persistence.  
**Validation:** action-specific unit/integration suites; no Action is advertised before its full slice is accepted.  
**Status:** NOT STARTED.

### Batch 6 — Bounded session orchestrator and model feedback loop

**Scope:** Make the observe -> model -> proposal -> approval -> execute -> verify -> next-model-turn lifecycle explicit and recoverable.  
**Dependencies:** stable contracts and outcome semantics from Batches 1–5.  
**Likely files:** Backend session orchestrator/state store/API, provider adapter port, Flutter approval/presentation integration, lifecycle tests and chat contract.  
**Acceptance:** bounded turns/time/evidence; exactly one outstanding proposal per step; each Action separately approved; no retry after unknown; cancellation/restart recovery; no duplicate execution; explicit completion.  
**Validation:** state-machine tests, concurrency/race tests, timeout/cancellation/restart tests, Desktop integration tests.  
**Status:** NOT STARTED.

### Batch 7 — Security, privacy, UX and full macOS acceptance

**Scope:** End-to-end acceptance for the integrated dual-observation and native-input path.  
**Dependencies:** Batches 0–6.  
**Likely files:** TCC runbook, settings/approval UI, privacy disclosure, test application harness, project context, ADRs, changelog and validation log.  
**Acceptance:**
- Accessibility and Screen Recording permissions attributed to the actual MyAgent process and independently verified.
- Screenshot consent and remote disclosure are visible and revocable.
- Approval preview shows exact app/window/target/action/text/key chord/risk.
- Reject, cancel, timeout, stale target, denied permission and unknown result fail closed.
- Real TextEdit and at least one custom-drawn/non-AX test target are exercised.
- No automatic retry or cross-action approval occurs.
- Only after explicit ADR acceptance may the operator consider enabling execution.
**Validation:** full local Backend and Flutter suites, static/type checks, macOS Debug E2E, manual privacy/TCC acceptance and recorded evidence. GitHub Actions is not the acceptance authority.  
**Status:** NOT STARTED.

## 11. Cross-batch acceptance gates

No batch can claim complete based only on source changes or mocked tests. Every implementation batch records: scope, dependencies, exact files, acceptance criteria, commands, actual local results, tested source SHA, commit SHA and status.

Global acceptance requires:

- ADR-073 revised and accepted; ADR-075 compatible controls preserved.
- Default-off execution gate restored and kept off until final acceptance.
- Accessibility-only and Visual modes both independently tested.
- Screen Recording and Accessibility TCC behavior verified from the actual app process.
- Visual content consent, redaction, retention and deletion tested.
- Coordinate transform and target freshness verified on real displays.
- Native CGEvent dispatch and action-specific outcome verification tested.
- Human approval per mutating Action, no approval chaining, no replay after unknown.
- Backend, Flutter and macOS integration suites locally pass.
- `RUN_PROCESS` remains disabled and no unrestricted shell/AppleScript is introduced.

## 12. Explicit decisions required before Batch 1 implementation

1. Accept dual-modality observation as a product/architecture direction, replacing ADR-073's absolute no-media model boundary.
2. Decide whether visual evidence may be sent to remote Providers, or only to local vision-capable models. Default proposal: remote disclosure is off and requires separate per-session opt-in plus exact request disclosure.
3. Approve ScreenCaptureKit window/region capture as the initial macOS visual acquisition API, subject to deployment target and TCC validation.
4. Approve CGEvent as the native pointer/keyboard dispatch primitive, with Accessibility semantic actions preferred where available.
5. Confirm one independent user approval per mutating Action remains non-negotiable.
6. Confirm `RUN_PROCESS`, unrestricted shell, arbitrary AppleScript and model-side execution authority remain excluded.

## 13. Design-only batch record

- **Batch:** CU-REDESIGN-DESIGN-01
- **Scope:** Repository-grounded architecture proposal and implementation sequencing only.
- **Dependencies:** Project rules, root context, system architecture, ADR-073/ADR-075, current Computer Use contracts, macOS TCC runbook and current code surfaces.
- **Files intended:** this proposal; project index/context; changelog; validation log.
- **Acceptance:** proposal is explicitly marked unaccepted; no source code, Action allowlist, runtime gate, TCC permission or execution behavior is changed.
- **Tests:** documentation/source review only; no runtime tests applicable.
- **Validation:** branch and baseline inspected; local implementation validation not applicable.
- **Status:** DESIGN PROPOSAL RECORDED; IMPLEMENTATION NOT STARTED; ADR-073 REMAINS AUTHORITATIVE UNTIL FORMAL ACCEPTANCE.

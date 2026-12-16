## 2026-12-16 — CU-J.4 operation target-binding reference integrity (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The `operation_binding_v1` strategy previously accepted any string beginning with `semantic-target:v1:` or `visual-target:v1:` and did not bind the prefix to `target_kind`. It now requires an exact versioned prefix plus 64 lowercase hexadecimal digest characters, enforces semantic ↔ `semantic_element` and visual ↔ `visual_point`, and validates `application_id` against the bounded bundle-style identifier grammar used by semantic locators. Added regression cases for short/uppercase digests, mismatched target kinds and path-like application IDs. Commits: source `ae5123b01cf1f154d7e63149c696af29cce4a47c`; tests `d2abee5ab4f398783d46014fa8777d82813e75b0`. Local Ruff/pytest/compileall/diff-check pending. No production action was promoted.

---
## 2026-12-16 — CU-J.4 descriptor-registration invariant hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The trusted ActionDescriptorCatalogue now rejects descriptor specs whose risk class is not one of low/medium/high/critical, whose target parameter is not declared by the exact parameter-key set (unless the explicit $self projection is used), or whose parameter-key set is empty. Tuple members for preconditions, prerequisites and required capabilities are validated before uniqueness checks, so malformed/unhashable values fail with the catalogue's stable ValueError contract rather than leaking TypeError. Candidate and production allowlists are unchanged: production remains Launch/Focus only; semantic checkbox CLICK, Tab-only PRESS_KEY and approved TYPE_TEXT remain candidate-only. Source/test commits: c315133b3c9dbf771cf61ef61e5e58a41d432914, a08e760bde8255494109911d03f883938400b221, 95dceab7f5d14dd838d9964fb67f64250eef08b4, 1990f7c85c15ea1fcff2972cf6f1db3181e7793a. Local Ruff/pytest/compileall/diff validation is pending; no PASS is claimed.

---
## 2026-12-16 — CU-J.4 reviewed semantic input descriptor hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The candidate semantic-input catalogue now declares fixed parameter values and enforces them during descriptor resolution. `PRESS_KEY` is constrained to the only implemented key, `tab`; unsupported keys fail before durable Action admission. The Operation proposal validator now limits semantic `CLICK` targets to `AXCheckBox`, matching the current native dispatcher and independent verifier rather than admitting `AXButton` targets that cannot be verified. The catalogue contract version is now v3. Production authorization remains launch/focus only; semantic click/key/text and visual click remain disabled pending the complete local and live macOS/TCC acceptance gates. Source commit: `a00634bcf8f6552c67f23d55eb6d52ff964c7b3f`. Local pytest/Ruff/compile validation is pending; no PASS is claimed.

---

# CU-J.0 — Source Reconciliation and Contract Freeze

**Status:** SOURCE RECONCILIATION COMPLETE; ONE-APPLICATION INVARIANT CORRECTED IN SOURCE; FOCUSED LOCAL VALIDATION PENDING. \
**Authority:** ADR-139, subordinate to ADR-080. \
**Normative protocol:** docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md (CU-J amendment). \
**Implementation roadmap:** docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md. \
**Frozen inspection baseline:** main at 0adf7ead7fcaa2efe116f429abf0549c6e6ca4c9 (2026-12-09). \
**CU-J.0 source correction:** backend/agent/computer_use/operation_models.py commit a5eb5d13e19136d0f246aa59bbda968c2503fbc3; regression backend/tests/test_computer_use_operation_contract.py commit cb26ee1959e55639e8b875708ee4db5e83e949f2.

## 1. Purpose and freeze result

CU-J.0 reconciles the accepted ADR-139 design against current source, freezes existing component ownership and wire boundaries, distinguishes two Computer Use product paths that must not be conflated, resolves ADR-073/ADR-080 visual-boundary wording, and records implementation/migration rules for CU-J.1–CU-J.8.

**Decision:** CU-J extends ADR-080 and the existing per-Operation runtime. It does not create another Computer Use Agent, Tool Registry, Session store, Operation store, approval system, observation registry, screenshot store, capture service, Action executor, native input authority or Provider transport.

## 2. Two existing product paths — keep them distinct

### 2.1 ADR-080 Task-level Provider Tool path

Canonical source:
- backend/agent/computer_use/provider_tool_definitions.py
- provider_tool_registry.py, provider_tool_contract.py
- provider_tool_request_adapter.py, provider_tool_response_adapter.py, provider_tool_response_ingress.py
- provider_tool_admission.py, trusted_tool_consumer.py, operation_coordinator.py
- observation_tool_handler.py, observation_tool_result.py
- session_domain.py, session_store.py, session_lifecycle.py
- operation_models.py, action_descriptor_catalogue.py, operation_action_admission.py, operation_action_execution.py, operation_feedback.py
- backend/core/agent_container.py composition and the existing RequestWorker/TaskRunner continuation.

Current production Tool contract:
- The reviewed registry exposes observe_application and propose_operation (Workspace Tools are separate CU-F composition and are excluded from the canonical Computer Use Task registry).
- observe_application is read-only and currently obtains a bounded request-owned AX snapshot. It does not itself invoke Desktop ScreenCaptureKit capture.
- propose_operation currently admits exactly one application target, one action type, max_action_count=1, and only LAUNCH_APPLICATION or FOCUS_APPLICATION. Its visual_observation flags are schema-fixed false; content bindings are empty.
- ObservationToolResultAssembler can validate/project an optional Visual Evidence reference and consent metadata without serializing image bytes, but that projection seam does not activate visual capture in the current Provider Tool handler/registry. The production Tool schema remains the controlling allowlist.
- Tool/Action arguments remain untrusted. All mutation continues through the existing Request-bound consumer, OperationCoordinator, explicit approval and trusted Action execution/verification path.

### 2.2 Existing per-Operation Chat/Approval API path

Canonical source:
- backend/api/computer_use_approvals.py
- backend/agent/computer_use/approval_store.py, operation_models.py
- dual_observation_runtime.py, visual_evidence_store.py, observation_snapshot_registry.py
- operation_target_resolution.py, operation_action_admission.py, operation_action_execution.py
- operation_terminal_verification.py, outcome_verification.py
- Desktop Operation services and the existing capture service/ledger.

The API already has distinct per-Operation routes for proposal, decision/consent, observation, API Vision inference, Action admission, Action execution, reconciliation and finalization. It is not the same surface as the ADR-080 Provider Tool schema.

Existing visual behavior:
- OperationDecisionRequest carries separate booleans for capture consent, local-model visual-processing consent and API visual-processing consent.
- OperationObservationRequest accepts a one-shot capture result, exact window ID and capture-time window frame. The Desktop sends the capture result to the Backend; the Backend validates consent/scope and stores the decoded PNG in VisualEvidenceStore.
- MacOSVisualCaptureService invokes the Runner's captureApprovedVisualWindow MethodChannel method. The Runner uses ScreenCaptureKit for one visible target window, checks its own Screen Recording TCC state and has an operation-scoped cancellation path. This is not a continuous screen stream.
- ComputerUseVisualCaptureLedger records at most one capture attempt/reference per Operation on the Desktop side.
- VisualEvidenceStore is the canonical Backend image-byte owner: PNG only; 4 MiB maximum per image; 4,194,304-pixel maximum; 64 entries; 16 MiB aggregate bytes; maximum 30-second retention; one image per Operation; exact Operation/approval/Request/conversation/digest/application/window ownership.
- DualObservationLifecycle tracks AX and visual-capture outcomes independently. Visual failure does not erase a successful AX result.
- infer_with_api_vision is a separate API Vision route bound to the exact approved Operation, evidence reference and configured Provider/model/protocol/destination checks. It is not an ordinary Provider Tool image payload. Local-model consent is separately represented; its actual supported runtime path must be established by CU-G/provider-specific acceptance evidence and must not be inferred from the consent field alone.
- Raw screenshot bytes are not returned in ordinary observation results. ObservationToolResultAssembler emits bounded textual metadata/references and explicitly reports media_bytes_included=false.

### 2.3 Observation and visual-grounding ownership

| Existing owner | Current responsibility | CU-J disposition |
|---|---|---|
| MacOSAccessibilityObserver + Swift AX helper | App/window AX observation, roles/labels/states and bounded text | Reuse as semantic-first source |
| ObservationSnapshotRegistry | Request-owned, expiring AX snapshots and unique target binding | Reuse; no second registry |
| MacOSVisualCaptureService + AppDelegate.swift | Explicit one-shot ScreenCaptureKit capture and Runner TCC boundary | Reuse; no new capture service |
| ComputerUseVisualCaptureLedger | Desktop one-shot capture-attempt/evidence-reference state | Reuse |
| VisualEvidenceStore | Bounded in-memory raw image bytes and ownership/TTL | Sole raw image store |
| DualObservationLifecycle | Independent AX/visual lifecycle states | Reuse and extend only if needed |
| ObservationToolResultAssembler | Session/interaction-correlated bounded AX/visual metadata projection | Reuse; no image bytes in Tool Results |
| OperationTargetResolver | Request/Operation-bound semantic and visual target binding/revalidation | Reuse; no parallel grounding resolver |

**OCR finding:** ADR-073 permits local OCR as an implementation option, but the reviewed active Computer Use path contains no general local OCR adapter. The old MacOSScreenObserver module is retired (its test asserts the module is absent), and a repository search for Apple's VNRecognizeTextRequest returned no implementation. AX text extraction exists; it must not be described as OCR. Local OCR is therefore new CU-J.2 work.

## 3. Mouse/keyboard inventory — primitive support is not Action authorization

### 3.1 Existing bounded legacy input boundary

- input.py::PointerKeyboardBoundary validates bounded click, type_text and press_key requests.
- MacOSPointerKeyboardAdapter in macos_adapter.py implements this older boundary using the existing ProcessManager-managed macOS helper path; the current click uses target-process/foreground checks and a bounded coordinate request. This is not the ADR-080 durable Action catalogue and is not a multi-pointer scheduler.
- This boundary is an existing compatibility surface. CU-J MUST NOT copy it into a second service or treat its low-level operation names as Provider-authorized Actions.

### 3.2 Existing durable Operation native-input path

- MacOSNativeInputAdapter in macos_native_input.py is the Operation-bound native-input implementation composed into the existing runtime.
- It exposes semantic click, semantic Tab key, approved text entry and a visual-click method. Semantic click is restricted to an enabled AX checkbox; Tab is the only admitted key in that helper; text comes from Backend-approved trusted context, not arbitrary Provider text at dispatch.
- The visual-click method requires an exact Operation-bound visual target and unique AX mapping; it is not arbitrary coordinate click.
- The Swift helper is fixed-purpose and is invoked through the trusted ProcessManager boundary. Dispatch receipts are explicitly unverified; independent AX postcondition verification is separate.
- OperationActionRuntimeRegistry requires the existing native methods click_for_operation, press_key_for_operation and type_text_for_operation. A runtime binding is composed only for a trusted ActionDescriptorSpec and matching verifier/capabilities.

### 3.3 Production versus candidate Action descriptors

- DEFAULT_ACTION_DESCRIPTOR_CATALOGUE contains only LAUNCH_APPLICATION and FOCUS_APPLICATION.
- BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE contains candidate CLICK, PRESS_KEY (Tab), and TYPE_TEXT descriptors for tests/local acceptance; it is not production authorization.
- BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE contains candidate visual-click semantics, also not production authorization.
- DOUBLE_CLICK, RIGHT_CLICK, SCROLL, DRAG, arbitrary key chords/hotkeys and independent pointer scheduling are not present in the production descriptor/runtime surface.
- Enum values, helper methods, side-effect classifications and candidate catalogues never grant production capability. A future Action is advertised only when Provider schema, Operation validation, descriptor, policy/intent guard, target binding, trusted adapter, cancellation/deadline and independent verifier all agree.

### 3.4 Multi-pointer status

No Logical Pointer registry, pointer-context lifecycle, resource lock manager, focus arbitration or native-input scheduler was found in the reviewed source. The existing execution coordinator is a bounded Operation execution-capacity primitive; it is not a pointer scheduler. CU-J.6 is new work. Logical pointers are request/session-scoped planning/target contexts; native input remains serialized whenever cursor, keyboard, focus or mutable window state is shared. No simultaneous physical macOS cursor support is assumed.

## 4. Contract reconciliation and frozen invariants

### 4.1 ADR-073 and ADR-080 visual boundary

ADR-073 remains the default: Computer Use model interaction is text/structured-text; local AX/UI observation is permitted; raw screenshots are not an implicit fallback; unrestricted media exchange is prohibited.

ADR-080 Decision 7 is the later, narrower Computer Use-specific amendment: Visual Capture and image processing are separate boundaries; capture requires Operation-scoped consent and Runner Screen Recording TCC; image processing is default-deny and requires exact local/API Provider, model, protocol and destination binding; WebView remains text-only; no fan-out, fallback or hidden injection is allowed.

CU-J therefore treats the ADR-080 consented one-shot visual route as the only exception to ADR-073's text-only default. It does not revive ADR-072's general bidirectional media-transfer contract. In particular:
- capture consent is not image-processing consent;
- local processing and API Provider processing are separate consent/destination decisions;
- Provider Tool schema support is not implied by the existence of the per-Operation API route;
- raw bytes remain in the VisualEvidenceStore and are never included in normal Tool Results, logs or history;
- no continuous capture or background recording is introduced.

### 4.2 Session, Operation and action-plan semantics

- ADR-080 Task Session remains the only Task-level orchestrator and binds the exact Request, Conversation, Provider/Model, iteration and Tool interaction.
- Session may coordinate repeated bounded Operations. A Task that changes application uses separate sequential Operations; it does not gain blanket Task approval.
- A Computer Use Operation remains one-application scoped and separately approved. Its immutable action_plan is ordered and exact; every Action must match the Operation's allowed action/effect scope and be independently verified before dependent Actions proceed.
- The domain Operation model supports a bounded ordered Action plan (maximum action count 64), while the current Provider Tool proposal schema intentionally exposes only one Action (max_action_count=1). These are different capability ceilings, not a contradiction: the Provider surface remains narrower until a reviewed schema amendment is implemented.
- Current production catalogue remains launch/focus only. Candidate interactive Actions remain disabled.

### 4.3 CU-J.0 code correction — one application per Operation

The source model previously accepted more than one application_targets entry when an explicit action_plan was supplied, despite ADR-080's one-application-per-Operation invariant. The action-plan builder bound application Actions and visual points to the first target, making additional targets semantically unused/ambiguous.

CU-J.0 now enforces exactly one application target at ComputerUseOperation.from_proposal and adds a regression asserting that an explicit action plan cannot smuggle an additional application target. This is a validation-boundary correction, not a schema-version or digest-format change.

- Source: backend/agent/computer_use/operation_models.py
- Regression: backend/tests/test_computer_use_operation_contract.py::test_operation_rejects_multiple_application_targets_even_with_exact_action_plan
- Source commit: a5eb5d13e19136d0f246aa59bbda968c2503fbc3
- Test commit: cb26ee1959e55639e8b875708ee4db5e83e949f2
- Local pytest/Ruff/compile validation: pending; no PASS is claimed.

### 4.4 Compatibility and migration rules

1. ADR-080 Session/Tool/Operation identities, schema versions, digest algorithms, approval records, Action IDs, idempotency keys and feedback events remain unchanged by CU-J.0.
2. Do not migrate or rewrite persisted Session, Operation, approval, observation or evidence records to a new format as part of CU-J.0.
3. New Operation creation rejects any proposal with other than exactly one application target. Existing persisted records are never silently widened, rebound or re-digested. Any legacy record found to violate the frozen one-application invariant must be handled through the existing fail-closed reconciliation/rejection path and, if still needed, recreated as a new explicitly approved Operation.
4. Existing observe_application, propose_operation, per-Operation approval/observation/Vision routes and the Action execution endpoints retain their current schemas and route identities until a separately reviewed CU-J task changes them.
5. Existing visual capture bytes remain Desktop→Backend evidence ingress under one-shot consent. CU-J must not introduce another screenshot API, image store or image transport.
6. Existing AX observation refs and visual evidence refs remain opaque, owner-bound and expiring. No model-supplied PID, process-instance ID, evidence digest, TCC state, approval or provenance is trusted.
7. Existing native input helper methods remain implementation primitives; only the production Action catalogue controls what can be proposed/admitted. Candidate test catalogues remain test-only.
8. No persisted pending approval is automatically upgraded to newly added Actions. Any future Action promotion changes the trusted catalogue/policy fingerprint and must use the existing drift/rejection behavior or an explicitly versioned migration decision.
9. Logical pointer state, scheduler queues and lock state are new ephemeral runtime state scoped to the owning Session/Request; they are not added to durable Operation approvals as ambient execution authority.

## 5. Frozen source/test inventory

### Backend source and regression suites

| Concern | Source | Existing regression |
|---|---|---|
| Provider Tool schemas and consumer | provider_tool_definitions.py, trusted_tool_consumer.py, Provider Tool adapter/admission modules | test_computer_use_provider_tool_definitions.py, test_computer_use_trusted_tool_consumer.py, test_provider_tool_route_integration.py |
| Session and feedback lifecycle | session_domain.py, session_store.py, session_lifecycle.py, operation_feedback.py | test_computer_use_session_store.py, test_computer_use_task_session_lifecycle.py, test_task_runner_computer_use_feedback_recovery.py |
| Operation envelope/approval | operation_models.py, approval_store.py, operation_coordinator.py | test_computer_use_operation_contract.py, test_computer_use_operation_store.py, test_computer_use_approval_api.py, test_computer_use_operation_api.py |
| Action catalogue/runtime | action_descriptor_catalogue.py, action_descriptor_builder.py, operation_action_admission.py, operation_action_runtime.py, operation_action_execution.py | test_computer_use_action_descriptor_catalogue.py, test_computer_use_action_descriptor_builder.py, test_computer_use_operation_action_admission.py, test_computer_use_operation_action_runtime.py, test_computer_use_operation_action_execution.py |
| AX observation and target binding | macos_accessibility_observer.py, observation_snapshot_registry.py, observation_tool_handler.py | test_macos_accessibility_observer.py, test_computer_use_observation_snapshot_registry.py, test_computer_use_observation_target_authorization.py |
| Visual evidence and target resolution | visual_evidence_store.py, dual_observation_runtime.py, observation_tool_result.py, operation_target_resolution.py | test_computer_use_visual_evidence_store.py, test_computer_use_dual_observation_runtime.py, test_computer_use_observation_tool_result.py, test_computer_use_operation_target_resolution.py |
| Native input and macOS adapter | input.py, macos_adapter.py, macos_native_input.py, Swift helper | test_macos_computer_use_adapter.py, test_macos_input_automation.py, test_computer_use_macos_native_input.py, test_computer_use_operation_action_execution.py |
| Provider Vision | agent/inference/api_vision.py, Computer Use API Vision route | test_api_vision_inference.py, test_computer_use_operation_api.py |
| Composition | backend/core/agent_container.py | test_agent_container_computer_use_composition.py |

### Desktop and Runner source/tests

| Concern | Source | Existing regression |
|---|---|---|
| Operation workflow | Desktop Computer Use Operation services/runner | desktop/test/services/computer_use_operation_runner_test.dart, desktop/test/computer_use_operation_service_test.dart |
| Visual capture | macos_visual_capture_service.dart, AppDelegate.swift | desktop/test/services/macos_visual_capture_service_test.dart |
| One-shot ledger | computer_use_visual_capture_ledger.dart | desktop/test/services/computer_use_visual_capture_ledger_test.dart |
| AX/TCC permissions | Desktop permission service, Runner TCC implementation | desktop/test/macos_accessibility_permission_service_test.dart, docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md |
| Provider route/UI policy | Desktop Tool route policy and settings/widgets | desktop/test/computer_use_tool_route_policy_test.dart, desktop/test/computer_use_tool_route_screen_test.dart |

The repository has no dedicated RunnerTests directory for the reviewed Computer Use capture/input path. Live Debug Runner TCC/ScreenCaptureKit/Accessibility and Provider acceptance remain host-only gates.

## 6. CU-J implementation dependency freeze

| Future task | Reuse first | New work allowed |
|---|---|---|
| CU-J.1 Visual Evidence Lifecycle Integration | Existing capture service, Runner TCC, ledger, VisualEvidenceStore, DualObservationLifecycle, assembler and per-Operation APIs | Connect policy-approved observation checkpoints to existing flow; no new store/service |
| CU-J.2 Hybrid Perception and Local OCR | Existing AX text, exact CU-G Vision adapters and VisualEvidenceStore ownership | Bounded local OCR adapter and typed perception projection |
| CU-J.3 Semantic-Visual Grounding | Existing OperationTargetResolver, snapshot registry and visual target structs | Coordinate-space metadata/transforms and additional trusted target validation |
| CU-J.4 Action Catalogue | Existing ActionProtocol, policy, descriptor/catalogue, target strategies and verifier registry | Reviewed action specs/schemas only after adapter+verifier readiness |
| CU-J.5 Native Input | Existing MacOSNativeInputAdapter, Swift helper and ProcessManager | Extend same fixed-purpose helper; no parallel input authority |
| CU-J.6 Logical Pointers | Existing Operation execution coordinator for its actual capacity role | New Session-scoped logical pointer contexts and one bounded input scheduler/resource lock |
| CU-J.7 Multi-step Session | Existing ADR-080 Session, Provider Tool, RequestWorker, OperationCoordinator and feedback | Extend existing schema/handlers/iteration only; no second planner/dispatcher |
| CU-J.8 Acceptance | Existing tests, CU-G/H runbooks and TCC acceptance | Additional focused tests and real macOS/provider E2E evidence |

## 7. CU-J.0 exit disposition

- [x] Project rules, root project context and current main revision inspected.
- [x] ADR-073, ADR-080, ADR-139, canonical Session Contract, current architecture overview, CU-H acceptance and historical redesign proposal reconciled.
- [x] Current Provider Tool and per-Operation API surfaces documented separately.
- [x] Existing visual capture/evidence/vision, AX, target-resolution, native-input and test owners mapped.
- [x] No active general local OCR or logical multi-pointer scheduler found; explicitly assigned to future tasks.
- [x] ADR-073 text-only default and ADR-080 narrow consented visual exception reconciled.
- [x] One-application-per-Operation source mismatch corrected and regression added.
- [x] Compatibility/migration and future task dependency rules frozen.
- [ ] Developer-local focused pytest/Ruff/compile validation for the one-application correction.
- [ ] Live macOS TCC/ScreenCaptureKit/Provider acceptance (not a CU-J.0 gate; remains CU-J.8/CU-H acceptance).

**CU-J.0 status:** SOURCE RECONCILIATION AND CONTRACT FREEZE COMPLETE; SOURCE/REGRESSION COMMITTED; LOCAL VALIDATION PENDING. CU-J.1–CU-J.8 remain planned. No visual or input capability is newly enabled by CU-J.0.

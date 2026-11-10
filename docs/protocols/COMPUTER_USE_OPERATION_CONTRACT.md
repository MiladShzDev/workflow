# Computer Use Operation Contract

**Contract ID:** `myagent.computer_use.operation`
**Version:** `1.0.0`
**Status:** ACCEPTED ARCHITECTURE CONTRACT — B1A/B1B SOURCE IMPLEMENTED; TERMINAL VERIFICATION FOCUSED LOCAL VALIDATION PASS; AUTHENTICATED ACTION API SOURCE UPDATED / LOCAL VALIDATION PENDING
**Implementation commit:** `5b326d5b8f94b4f4608145ea04bd18787af94a23`
**Decision:** ADR-076
**Scope:** One Human-in-the-Loop approval for one bounded Computer Use Operation, with multiple validated constituent Actions.

## 1. Normative language and invariants

The terms MUST, MUST NOT, SHOULD and MAY are normative.

1. A `ComputerUseOperation` is the smallest independently meaningful user-authorized unit of work. It is not a session and is not a low-level Action.
2. One explicit user approval authorizes all necessary constituent Actions that remain inside the immutable Operation envelope. Routine Action progression MUST NOT trigger another task-approval prompt.
3. A session may contain multiple Operations. Each new independent user goal requires its own Operation and approval.
4. Provider output is an untrusted proposal. Only the Backend may normalize, validate, persist and digest the canonical Operation.
5. Approval does not bypass ActionProtocol, ActionValidator/ComputerUsePolicy, ActionExecutor, capability checks, target freshness, cancellation, timeout, idempotency or outcome verification.
6. The process execution gate remains default-off. This contract does not enable OS input or relax ADR-073 acceptance.
7. macOS TCC authorization is separate from MyAgent Operation approval. An OS permission prompt may still be required by macOS.

## 2. Operation envelope — schema v1

The following is the canonical logical shape. Runtime DTOs and JSON Schema enforcement are a later implementation task.

```json
{
  "schema_version": "1.0",
  "operation_id": "backend-generated-opaque-id",
  "request_id": "request-owned-id",
  "conversation_id": "conversation-owned-id",
  "provider_binding": {
    "provider_id": "bound-provider",
    "model_id": "bound-model"
  },
  "intent": {
    "goal": "Create one Python file and write the approved source into it",
    "success_conditions": [
      "The exact file exists at the approved destination",
      "The file content matches the approved UTF-8 source digest"
    ]
  },
  "scope": {
    "application_targets": [],
    "workspace_root_id": "trusted-workspace-id",
    "allowed_paths": ["src/main.py"],
    "allowed_effects": ["create_file", "write_exact_content"],
    "allowed_action_types": ["FOCUS_APPLICATION", "OBSERVE_UI_TEXT", "CLICK", "TYPE_TEXT"],
    "max_action_count": 12,
    "deadline_seconds": 180
  },
  "content_bindings": [
    {
      "content_id": "backend-generated-id",
      "media_type": "text/x-python",
      "encoding": "utf-8",
      "byte_length": 1234,
      "sha256": "lowercase-hex-sha256",
      "binding_mode": "exact"
    }
  ],
  "visual_observation": {
    "local_capture_allowed": false,
    "remote_provider_disclosure_allowed": false
  },
  "operation_digest": "backend-generated-sha256"
}
```

### Required semantics

- `operation_id`, request/conversation identity, provider/model binding, normalized intent, scope, content bindings, policy-relevant limits and visual-observation flags are Backend-owned canonical fields.
- Provider-supplied IDs, digest, trust labels, approval status, action count, workspace identity or consent claims MUST be ignored/rejected.
- `allowed_paths` are workspace-relative canonical paths. Absolute paths, traversal, symlink escape and implicit path expansion are forbidden.
- Exact content MUST be bound by digest and byte length; the approval UI MUST display the complete content or a clearly identified content artifact that the user can inspect before approval. A digest alone is not an adequate human-readable disclosure for source text.
- A content constraint such as a template or generated range is permitted only when the constraint itself is deterministic, bounded and fully shown to the user.
- Scope MUST state the permitted effects and Action types. The model cannot add an Action type, target, path, content or effect after approval.
- The action-count and deadline limits are upper bounds, not a promise that all possible Actions are supported.
- A file create/write Operation does not implicitly authorize execution of that file, network access, package installation, terminal use, deletion, overwrite of an existing file or edits to other files.

## 3. Operation approval envelope — schema v1

The Backend creates an immutable approval record after validating the proposed Operation. Its digest covers the canonical Operation plus the contract version and policy version.

```json
{
  "schema_version": "1.0",
  "approval_id": "backend-generated-opaque-id",
  "operation_id": "backend-generated-opaque-id",
  "operation_digest": "sha256-of-canonical-operation",
  "policy_version": "computer-use-policy-version",
  "approval_state": "pending",
  "approval_subject": {
    "goal": "Create src/main.py and write the displayed Python source",
    "targets": ["trusted workspace"],
    "effects": ["create_file", "write_exact_content"],
    "content_digests": ["sha256:..."],
    "limits": {
      "max_action_count": 12,
      "deadline_seconds": 180
    },
    "visual_capture": "not_allowed",
    "remote_visual_disclosure": "not_allowed"
  },
  "decision": null
}
```

A user decision is bound to the exact `approval_id`, `operation_id`, `operation_digest`, request identity and conversation identity. The only valid decisions are `approved` or `rejected`. Approval is one-time, durable and non-replayable.

The approval UI MUST clearly disclose goal, exact targets, workspace/path boundary, permitted effects, exact content or content constraint, meaningful limits, visual-capture status and any risk-relevant side effect. It MUST NOT imply that the user approved anything outside this envelope.

## 4. Constituent Action admission — schema v1

Every low-level Action is admitted under the parent Operation; it is not independently presented as a new user approval request.

```json
{
  "schema_version": "1.0",
  "operation_id": "approved-operation-id",
  "operation_digest": "same-immutable-operation-digest",
  "action_id": "backend-generated-action-id",
  "sequence": 1,
  "action_type": "TYPE_TEXT",
  "target_binding_ref": "fresh-request-owned-target-ref",
  "effect": "write_exact_content",
  "content_binding_ref": "approved-content-id",
  "preconditions": ["target-is-current", "focused-editable-element"],
  "postconditions": ["content-matches-approved-digest"]
}
```

Before each dispatch, the trusted Backend MUST verify:
- parent Operation is approved, active, not expired, cancelled or terminal;
- request, conversation, Provider and model identity still match;
- Operation digest and policy version are unchanged;
- Action type/effect/target/path/content are inside the approved envelope;
- Action parameters pass the canonical ActionProtocol and ComputerUsePolicy;
- target and process/window/element bindings are fresh and exact where relevant;
- the Action count/deadline and resource limits are not exceeded;
- no earlier unknown outcome makes this Action unsafe to continue.

A successful admission MUST NOT create a new user-approval prompt. It MUST create a durable audit/admission record bound to the parent Operation and the Action's canonical parameters.

### Runtime ledger invariants

- The Backend persists a monotonically increasing `sequence` and opaque `action_id` for every admitted Action. The ledger digest binds the canonical Action descriptor to both `operation_id` and the immutable `operation_digest`.
- An Action idempotency key is unique within its Operation. Reuse with the same digest returns the original ledger entry; reuse with a different digest is a conflict.
- The next Action is admitted only after the preceding Action has a trusted, independently verified `succeeded` outcome. `failed` and `unknown` stop dependent admission. An unverified outcome is recorded as `unknown`, never as success.
- A process restart converts any in-flight `admitted` ledger entry to `unknown` and the parent Operation to `unknown`. The entry is never replayed.
- The durable store method accepts only a Backend-prevalidated descriptor and is never a Provider API. The local-Desktop-authenticated Action admission route delegates to the trusted coordinator, which derives that descriptor from ActionProtocol output and Backend-owned request/Operation state; a client-supplied assertion that an Action is prevalidated is never sufficient.
- RequestStateManager serializes the durable ledger claim and request cancellation under its Computer Use admission lock. The matching in-flight Action fence is released only after a trusted terminal outcome; the Operation binding remains until its trusted terminal lifecycle is closed.

## 5. Approval boundary and re-approval rules

**Continue without another approval** when an Action is a necessary implementation step for the same approved goal and all of its parameters and effects are already covered by the envelope. Example: opening the approved editor, observing its current window, creating the approved file, focusing its editor and typing the exact approved source.

**Create a new Operation and request approval** when any of the following occurs:
- a different or additional user goal is introduced;
- target application, workspace, file path or resource boundary changes;
- content changes beyond the exact approved bytes/constraint;
- a new effect or Action type is required;
- the plan requires overwrite, deletion, execution, external communication or another material risk not disclosed in the approval;
- the approved Operation has completed, expired, been cancelled or reached a terminal state.

A model replanning step does not itself require approval if the replacement Actions remain inside the same envelope. It does require fresh deterministic validation. The model cannot self-amend the envelope.

## 6. Failure, cancellation and recovery

- Clarification required before a material scope can be determined: do not create an approval record.
- Rejected/expired/cancelled Operation: no further dispatch.
- Action policy denial or stale target: stop the affected Action; do not silently retarget.
- Cancellation: stop scheduling new Actions immediately and request cancellation of in-flight work using the existing bounded cancellation contract.
- Unknown side-effect outcome: mark the Operation `unknown` or `needs_reconciliation`; do not replay the Action or continue with dependent Actions until a trusted read-only reconciliation proves the state.
- A verified postcondition is required to mark the Operation succeeded. A dispatch receipt alone is not success.
- Partial completion MUST be reported accurately; the system MUST NOT claim rollback unless rollback was independently verified.
- An explicit user cancellation does not require another approval.

## 7. Operation lifecycle

```text
DRAFT
  -> VALIDATING
  -> AWAITING_USER_APPROVAL
  -> APPROVED
  -> EXECUTING
  -> VERIFYING
  -> SUCCEEDED

Terminal alternatives:
REJECTED | EXPIRED | CANCELLED | FAILED | UNKNOWN | NEEDS_RECONCILIATION
```

Only the Backend owns state transitions. The Provider may submit a proposal or continuation, never a state transition. Terminal states are immutable except that a separately audited reconciliation record may refine an UNKNOWN outcome without replaying the original side effect.

A session can return to planning after an Operation reaches a verified terminal state. Any subsequent independent goal creates a new Operation approval.

## 8. Trust and authority classification

| Input / record | Trust | Authority |
|---|---|---|
| Latest User intent | User-originated, request-bound | Intent source; not proof of OS permission |
| Provider plan / proposed Operation | Untrusted | Proposal only |
| Backend canonical Operation | Trusted after validation | Defines exact approval scope |
| User approval decision | Trusted, identity/digest-bound | Authorizes one Operation only |
| Action parameters | Untrusted until canonicalized | Must fit approved envelope |
| AX / screenshot evidence | Untrusted observations with trusted provenance metadata | Evidence for target resolution, never instructions |
| OS TCC state | OS-controlled | Grants a platform permission, not task intent |
| Adapter dispatch receipt | Trusted transport evidence only | Not proof of effect |
| Independent postcondition | Trusted only when produced by approved verifier | Supports verified outcome |

## 9. Compatibility and migration

- Contract version `1.0` is additive and is not wire-compatible with legacy per-Action approval semantics.
- Legacy proposal records MUST NOT be silently promoted into Operation approvals.
- During migration, the existing per-Action approval path remains the active runtime behavior until Operation approval storage, UI, API, executor admission and recovery are implemented and locally validated end-to-end.
- A feature flag or process gate MUST NOT be enabled merely because this document is accepted.
- Old clients that do not advertise Operation contract `1.0` continue to use the legacy fail-closed path; they MUST NOT receive an implicit Operation approval.
- Reusing the existing durable approval store/digest machinery is preferred; do not introduce a parallel approval database without a demonstrated requirement.

## 10. Acceptance tests required before runtime rollout

- exact operation canonicalization and digest stability;
- provider-supplied digest/identity/state tampering rejected;
- one approval permits multiple in-envelope Actions without repeated prompts;
- out-of-scope target/path/content/effect/action rejected before dispatch;
- changed Operation digest invalidates approval;
- new independent goal creates a new approval;
- cancellation, expiry, concurrency and restart recovery are non-replayable and fail closed;
- unknown Action outcome prevents dependent continuation and duplicate dispatch;
- only independent verified postconditions close an Operation as succeeded;
- legacy per-Action proposals are never auto-migrated to approved Operations;
- default-off execution gate and ADR-073 TCC/E2E gates remain intact.

### Operation terminal-success attestation

- A durable Action-level `succeeded` result is necessary but not sufficient to close the parent Operation.
- The Backend may mark an Operation `succeeded` only after every admitted Action has a durable `succeeded` outcome with `outcome_verified=true`, and an independent Operation-level verifier attests to the complete, exact set of canonical `intent.success_conditions`.
- The attestation binds the Operation ID and digest, a Backend verifier identifier, an opaque local evidence reference, the exact verified success-condition list and verification time. The Backend persists a separate attestation digest and terminal timestamp.
- Repeating the same finalization is idempotent. A different verifier/evidence reference or condition set cannot replace an existing terminal attestation. Succeeded Operations are immutable; no Action can be admitted afterward.
- The finalization method is an internal Backend boundary, not a Provider/client endpoint. No caller may construct or submit a success attestation from Provider output. The evidence reference must originate from a trusted local Operation-level verifier.
- Request/Operation scope may be released only after the terminal Operation record is durably persisted. If release persistence fails, retain the binding and fail closed.


## 11. Current Backend descriptor-builder slice — application Actions only

The first internal trusted builder implementation is intentionally limited to `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`. It re-normalizes the supplied `ActionRequest` through ActionProtocol and derives descriptor metadata only from the closed Backend catalogue.

For this limited slice:

- `scope.application_targets` MUST contain the exact application string in the canonical `parameters.application`; no case folding, alias expansion or inferred bundle-ID substitution is performed at this boundary.
- `scope.allowed_action_types` and `scope.allowed_effects` MUST contain the catalogue's exact Action type and effect.
- `intent.success_conditions` MUST contain the exact catalogue postcondition identifier: `application_running` for launch or `application_focused` for focus. Human-readable claims or dispatch receipts do not substitute for this identifier or for later independent evidence.
- The Backend derives an opaque `target_binding_ref` as a SHA-256 reference bound to the Operation ID, Action type and exact approved application string. This reference binds the approved logical application target; it is not an OS process identity or a postcondition attestation.
- `content_binding_ref` is null. The Backend supplies the precondition identifiers and the single catalogue postcondition; Provider-supplied descriptor fields are rejected.
- The builder requires the durable Operation record to be approved and digest-valid, the current effective policy fingerprint to match, the trusted request/conversation/provider/model identity to match, the request to remain in `awaiting_computer_use`, and the existing explicit latest-user-intent guard to pass.

This builder is an internal pure validation/derivation boundary only. It does not persist or dispatch. The future authenticated admission endpoint MUST call it using the trusted Operation store and Backend conversation/request state, then call the durable Action ledger admission method while holding the existing RequestStateManager Computer Use admission/cancellation fence. Do not expose client-supplied descriptors or bypass the fence. All other Action types remain unmapped until their target/content binding and independent verifier semantics are implemented.


## 12. Atomic Backend Action admission coordinator

The internal `operation_action_admission` coordinator is the only intended path for converting an untrusted Action request into a durable Operation ledger admission. It must:

1. Strictly normalize exactly one Action through `ActionProtocol.normalize_many_strict`.
2. Resolve the Operation from the durable Backend store and match its approval ID, request ID, conversation ID and digest to the caller's authenticated Desktop request context.
3. Build the descriptor from the trusted catalogue, effective engine policy/capability projection and immutable request-owned User intent; never accept a client-supplied descriptor.
4. Execute the descriptor build and durable `admit_operation_action` claim inside `RequestStateManager.run_if_operation_action_active`, so request cancellation cannot race between validation and the durable claim/fence.
5. If the durable claim succeeds but persisting the RequestState fence fails, mark that exact ledger entry `unknown`; never dispatch or return it as executable.
6. Treat a terminal idempotent replay as read-only. It must return the original ledger entry without acquiring a new in-flight fence.

An Operation may be in `approved` state for its first Action or `executing` state for a subsequent Action. The durable ledger remains authoritative for sequence, idempotency, deadline/count limits and verified-success dependency ordering. A subsequent Action is not admissible until the preceding ledger entry is independently verified `succeeded` and its exact request fence has been released.

**HTTP exposure is intentionally deferred.** An admission endpoint must not strand an Action in `admitted` with a request fence that no trusted component can close. First integrate a trusted executor and action-specific outcome verifier that always records `succeeded`, `failed` or `unknown` and releases the exact Action fence only after the durable outcome. Only then expose the coordinator through the authenticated Desktop API. Admission itself never dispatches OS input and does not enable the process execution gate.


## 13. Trusted execution of an admitted Operation Action

The internal `OperationActionExecutionUseCase` consumes only an Action ledger entry already in `admitted` state and the exact persisted `RequestStateManager` Operation/Action fence. It must not accept a Provider/client descriptor or reconstruct scope from caller fields.

Execution requirements for the current application-only slice:

1. Re-load the Operation from the durable store and bind approval ID, Operation digest, request ID and conversation ID.
2. Require the RequestState to remain `awaiting_computer_use`, Computer Use enabled, and the exact Operation ID + Action ID fence to be active.
3. Rebuild the descriptor from the durable Operation, current effective engine policy, trusted request state and canonical User intent; compare every descriptor field to the durable ledger entry before dispatch.
4. Dispatch exactly one canonical `ActionRequest(name="computer_use")` through `ActionExecutor` → `ComputerUseEngine` → the registered platform adapter. The current fixed Action timeout is 30 seconds and the coordinator permits one in-flight execution with no pending queue.
5. After dispatch, independently re-query the target application state through the trusted macOS adapter. The read-only `ui.accessibility/verify_application_state` evidence must be request-owned, complete, locally sourced, digest-checked and fresh; helper success or Provider output is not a postcondition attestation.
6. Persist `succeeded` or `failed` only from a verified postcondition. Missing, stale, malformed or unavailable evidence yields `unknown`.
7. Persist the terminal ledger outcome before releasing the exact Action fence. If the outcome write or fence release fails, retain the remaining fence. An unexpected ActionExecutor exception marks the ledger `unknown` and retains the fence because termination is not proven.
8. A verified Action success leaves the parent Operation `executing`; only a separate Operation-level verifier may call the existing terminal attestation store method.

The AgentContainer factory is internal and defaults `enabled=False`. The lifecycle is exposed only through the local-Desktop-authenticated Operation API routes documented below. The process gate remains controlled by explicit local macOS operator opt-in; API/Provider payloads cannot change it. Only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION` are currently executable through this Operation path.


**Idempotent execution retry:** the executor resolves the durable Action ledger entry before requiring a live request Action fence. If that entry is already `succeeded`, `failed` or `unknown`, it returns the stored terminal status as a read-only replay and never dispatches again. A non-terminal `admitted` entry still requires the exact active request fence.


## 14. Durable evidence persistence prerequisite

- Every verified Operation Action outcome produced by the internal executor MUST have a durable evidence record before the Action ledger is written as verified succeeded or failed.
- The ledger stores only an opaque evidence_id; the record itself binds Operation ID/digest, request/conversation, Action ID/digest, verifier/source capability, target, postcondition, observed time, provenance and exact content digest.
- A missing, mismatched, incomplete, untrusted or non-persistable evidence item MUST leave the Action outcome unknown; no dependent Action or Operation finalization may proceed.
- Evidence bytes MUST be re-hashed on durable read. A persisted metadata reference or prior in-memory registry hit is not sufficient proof.
- Operation-level evidence uses a distinct scope and binds the exact canonical success-condition list. The internal terminal-verification slice now produces and consumes this scope for the current application-only condition set; it is not exposed through HTTP.
- The storage contract is COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md. No Provider/client write/read surface is permitted.


## 15. Operation terminal verification and atomic finalization

The internal OperationTerminalVerificationUseCase is the only intended orchestration boundary for closing an Operation. It is composed by AgentContainer and defaults to disabled. No Provider/client/API payload can submit an attestation or select an evidence reference.

The terminal sequence is:

1. Resolve the durable Operation and match its exact Operation digest, request ID and conversation ID. Require the request's active Operation scope and no in-flight Action fence.
2. Require a non-empty Action ledger in which every entry is succeeded, outcome_verified=true and has an opaque durable evidence ID. Re-open each Action evidence record using the full Operation/request/conversation/Action/digest tuple; re-hash the bytes and re-check the exact Action name, approved-parameter digest, application target, capability, postcondition and positive match.
3. Atomically transition the Operation from executing to verifying under the store lock. This closes further Action admission before any Operation-level verifier is invoked. The transition is serialized against request cancellation by RequestStateManager.run_if_operation_scope_active.
4. Invoke the independent read-only Operation verifier outside the request lock. It must evaluate the complete ordered canonical intent.success_conditions set and return a typed attestation bound to the exact Operation/request/conversation and approved application target.
5. The current implementation supports exactly one approved application target and only application_running / application_focused. Unknown conditions, unsupported targets, unavailable helpers, incomplete evidence, mismatched provenance, stale observations or digest errors fail closed.
6. Resolve the attestation's capability through the trusted read-only capability registry, read the exact request-owned source bytes, verify SHA-256 and freshness, then persist an immutable Operation-scope evidence record before any terminal state transition.
7. For complete positive verification, atomically persist the succeeded Operation and its attestation digest through ComputerUseApprovalStore.finalize_operation_success, while holding the request's active-scope guard. A complete, verified condition miss persists failed with its durable failure-evidence reference and exact failed-condition list. Verification/persistence uncertainty persists unknown; it never promotes a partial result to success.
8. Release the request's Operation scope only after the terminal Operation record is durable. If terminal persistence or scope release fails, retain the binding for safe recovery/retry. A repeated terminal request is read-only and never re-runs an Action.

The request-scope guard holds the RequestStateManager admission/cancellation lock only around short durable state transitions; it is never held while an OS helper or verifier runs. If cancellation wins while verification is in progress, the final success/failure commit is rejected and the Operation becomes unknown. A process restart while the Operation is verifying is recovered to unknown, never resumed as a success claim.

The use case remains an internal, single-Backend-process authority and is invoked only through the authenticated local Desktop API route. No Provider access, Action allowlist expansion, OS input dispatch or execution-gate enablement is included. The existing Computer Use process gate and both Action/terminal-verification factory defaults remain disabled.


## 16. Authenticated local Operation Action lifecycle API

The Backend exposes the Operation Action lifecycle only through the existing local Desktop authenticated router. These routes are not Provider endpoints.

- `POST /api/v1/computer-use/operations/{operation_id}/actions` admits one Action. The caller supplies the request/conversation/approval identity, Operation digest, action name/parameters and idempotency key. The Backend constructs the canonical `ActionRequest` envelope and derives the durable descriptor from trusted Operation/request state. Client-supplied descriptor fields, effects, targets, postconditions or evidence references are not accepted.
- `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/execute` consumes only the returned durable Action ID and the exact approval/digest/request/conversation binding. It does not accept Action parameters again.
- `POST /api/v1/computer-use/operations/{operation_id}/finalize` invokes independent read-only Operation verification and atomic terminal finalization. The client cannot submit an attestation or evidence reference.

All routes require local Desktop bearer authentication. The process execution gate is checked before Action admission; when disabled, no durable Action claim or request fence is created. Execution remains disabled by default. The initial descriptor catalogue still permits only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`, with a Backend-owned 30-second Action timeout and non-destructive envelope flags.

Admission and execution remain separate calls so an admitted request fence remains durable until the trusted executor records a verified terminal outcome. A busy executor may be retried only with the same admitted Action ID; terminal replay is read-only and must never redispatch. An interrupted in-flight admission/execution remains fail-closed under the existing restart recovery behavior.

**Follow-up commits:** `a5e005c7821c2ba5997d5b9a5f909ec9cb7e5b9f` moves terminal ledger replay ahead of active-fence validation so completed/failed/unknown Action retries are read-only and never redispatch; `254d26ad2f333cf7da5e555db9139e5a9424429c` adds its regression case. The Operation protocol and Backend execution lifecycle contracts now document this replay rule. Validation remains NOT RUN.

## 2026-11-09 — B1B trusted Operation Action executor and independent outcome verification (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-OPERATION-ACTION-EXECUTION-01  
**Base:** `main` / `55ada8955da6308fe0f60708830551c4fead7144`  
**Source commits:**
- `1133cb87142ea830b6b9d6ef632bddfe5d29c031` — trusted macOS application-state evidence verifier.
- `3e174a50ab0a784e256d67bdd00deb2ed740d63a` — Operation Action executor and independent outcome verification flow.
- `22bf8df5df72d51d6bb7b5aa72214d3bc0b00894` — AgentContainer composition factory.
- `794db213edec98ea302463d44ede7ceb08c26139` — opaque evidence target identity for application names containing spaces.
- `9006852fb6c8c11d3487eb785c7ae1cceac199e7` — retain cancellation fence on unexpected executor unwind.
- `2fd6e48301691c8173e172ef39d89066d1ab984f`, `207a3f509908be3a246af0653f4e4925b0c94479`, `0fa7d72eb435bae45f9ad968c35baff6269089d8`, `fa3c03915b04bc2cd478c0adbeb9df05b2822678`, `fd28e3a110aa3cdd77aa366afc9c4e8e0204fa99` — focused execution, verifier and composition regression tests.

**Files added:**
- `backend/agent/computer_use/operation_action_execution.py`
- `backend/tests/test_computer_use_operation_action_execution.py`

**Files modified:**
- `backend/agent/computer_use/macos_adapter.py`
- `backend/core/agent_container.py`
- `backend/tests/test_macos_computer_use_verification.py`
- `backend/tests/test_agent_container_computer_use_composition.py`

**Implemented boundary:** the internal Operation Action executor requires an existing admitted ledger entry and the exact persisted request/Operation/Action fence. It re-derives the descriptor from the durable Operation and request-owned latest User intent, compares the full canonical descriptor to the stored ledger entry, then dispatches exactly one canonical `ActionRequest` through `ActionExecutor` → `ComputerUseEngine` → the registered adapter. A bounded single-slot execution coordinator is used; Action timeout is fixed at 30 seconds for this initial application-only slice.

After dispatch, the macOS adapter independently re-queries System Events for the exact application state and stores a bounded request-owned evidence envelope in `TrustedCapabilityRegistry`. `ActionOutcomeVerificationService` checks the exact request/action/target/parameter-digest/postcondition binding, trusted read-only capability registration, evidence digest, completeness, provenance and freshness. Only then can the ledger receive verified `succeeded` or `failed`; absent/invalid evidence becomes `unknown`.

The exact Action request fence is released only after the terminal ledger write succeeds. A confirmed failed/unknown Operation releases its Operation scope after the action fence is safely released. If ActionExecutor unexpectedly raises, the ledger is marked `unknown` but the request cancellation fence is retained because worker/OS termination cannot be established. If outcome persistence or fence release fails, the remaining fence is retained. A successful Action leaves the parent Operation in `executing`; Operation-level success attestation is a separate pending step.

**Deliberate non-exposure:** no HTTP route was added and no API/client can invoke this executor in this batch. AgentContainer exposes only a trusted composition factory; its gate defaults to `false`. No invocation or OS Action was performed during this source update. The macOS verifier supports only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; other Action types remain unmapped/denied for Operation execution.

**Validation:** NOT RUN under the standing project instruction. No test, compile, formatter, runtime, diff-check or OS execution command was run. No PASS/FAIL claim is made. Regression tests were added for gate-off behavior, exact fence binding, verified success, confirmed postcondition miss, unavailable verifier and unexpected executor exception/fence retention, plus macOS evidence capture and container composition.  
**Status:** B1B PARTIAL — INTERNAL ACTION EXECUTOR + ACTION-LEVEL OUTCOME VERIFIER SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP admission/execution API, Operation-level terminal verifier/attestation orchestration, cancellation/restart race validation, and live macOS/TCC acceptance remain open. Execution Gate remains default-off and requires explicit local macOS opt-in; `RUN_PROCESS`, `CLOSE_APPLICATION` and `READ_SCREEN` remain unavailable; `backend/data/` untouched.

---

# Batch 1 — Operation Runtime & Approval: Source-Grounded Implementation Specification

**Specification ID:** `CU-B1-OPERATION-RUNTIME`  
**Status:** B1A SOURCE UPDATED — LOCAL VALIDATION NOT RUN; B1B PARTIAL — LOCAL VALIDATION NOT RUN; B1C–B1D NOT STARTED  
**Repository / branch:** `MiladShzDev/workflow` / `main`  
**Inspected baseline HEAD:** `7b4d840bc8798084480aa8682b6ad66bbe3be24b`  
**Project Rules SHA:** `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`  
**Operation Contract SHA:** `195c4df793505841b16074c6d8b3145e923662db`  
**Inspection date:** 2026-11-09  
**Validation:** NOT RUN (source changes and focused tests added; user instruction is not to execute tests).

> Subordinate to ADR-076 and `docs/protocols/COMPUTER_USE_OPERATION_CONTRACT.md`. This spec does not authorize enabling execution or changing the v1 visual-disclosure boundary.

## 1. Objective and boundary

Implement Operation-scoped approval: one explicit human decision authorizes exactly one immutable Backend-canonical Operation envelope. Each constituent Action is admitted against that same envelope without another approval, while remaining subject to policy, identity, target freshness, limits, cancellation, timeout, idempotency and outcome verification.

Batch 1 includes canonical Operation model/digest, durable approval/lifecycle, Action admission ledger, authenticated API, Desktop approval presentation, legacy compatibility and restart/unknown-outcome fencing.

Batch 1 does **not** implement new OS input primitives, screenshot capture, visual target resolution or multi-turn planning/orchestration. Existing dispatch adapters remain unchanged. Batch 6 owns the bounded multi-Action session orchestrator and must consume the Operation/admission interfaces established here.

## 2. Contract requirements

Operation Contract v1 requires:
- Backend-owned immutable canonical envelope; reject/ignore Provider-supplied IDs, digest, trust, state, workspace identity, limits and consent.
- Digest over canonical Operation + contract version + policy version.
- Exact request/conversation/Provider/model binding.
- Explicit workspace/path/target/effect/Action/content scope and Action-count/deadline limits.
- One-time approval bound to approval ID, Operation ID, digest, request and conversation.
- Durable per-Action admission under the parent Operation, without another approval prompt.
- No admission after rejection, expiry, cancellation, terminal state, scope mismatch, exhausted limits or prior unknown outcome.
- Unknown side-effect outcome blocks replay and dependent continuation.
- Verified postconditions—not dispatch receipts—determine Operation success.
- Legacy per-Action records are never silently promoted. Existing per-Action behavior remains active until the complete Operation path is integrated and locally accepted.

## 3. Current implementation — observed facts

### 3.1 Approval storage

Source: `backend/agent/computer_use/approval_store.py` (SHA `6c86c7ff7cd5f0fd3a9d3530b8aea21578a15316`).

- `ComputerUseApprovalStore` stores one proposal per canonical Action: proposal/action IDs, request/conversation/Provider/model identity, one Action + parameters, timeout, destructive flag, digest, idempotency key and proposal status.
- `digest_payload` hashes canonical JSON for one Action; `create` creates a TTL-bound pending proposal; `decide` approves/rejects one proposal.
- `claim_for_execution` atomically claims one approved proposal; `finish_execution` records one terminal outcome; `recover_interrupted_executions` marks in-flight proposal claims unknown and never replays.
- Persistence is JSON + atomic replacement + process-local RLock; it is explicitly single-process. Schema-v1 validation expects the per-Action record shape.

**Conclusion:** current records cannot represent one approval for multiple ordered Actions, Operation scope/lifecycle or Operation-level recovery. Promoting an old proposal would violate the contract.

### 3.2 Execution path

Sources:
- `backend/agent/computer_use/execution_models.py` (SHA `87eadd96897329aec85154c858aabfcd68443ca9`)
- `backend/agent/computer_use/execution_use_case.py` (SHA `fe02f3d50d1a7289c9811c425c1b630886ef916d`)
- `backend/agent/computer_use/execution_coordinator.py` (SHA `4262ab9294af4cb18129d3dc20e8202e3b3faf4c`)

The use case explicitly implements one approved proposal / one Action. It checks proposal identity/digest, parent request and conversation, claims one proposal under request admission, rechecks cancellation and target freshness, dispatches one Action and persists outcome. Observation output is digest/provenance checked. Mutation success requires a verified receipt/postcondition; dispatch alone is not success. Execution defaults disabled.

**Conclusion:** retain this as the legacy compatibility path. Do not change its semantics by merely changing the request model.

### 3.3 Request lifecycle/concurrency

Source: `backend/agent/core/request_state.py` (SHA `0431a726623ce56043ca89723b1faf0cd4def3ae`).

- `register_local_computer_use_request` binds request to Provider/model and preserves original user prompt separately from follow-up model context.
- Conversation ownership is resolved through the conversation store, not solely from RequestState.
- `run_if_computer_use_active` holds a request RLock, validates active state and the `computer_use_execution_admitted` fence, runs a short durable-claim callback and persists the fence. It explicitly must not hold the lock over OS dispatch.
- `release_computer_use_execution_admission` releases the per-Action fence after a durable terminal result so another separately approved Action may be submitted.
- Session completion requires idle request state. Restart recovery fails interrupted requests/admitted work closed.

**Conclusion:** reuse the request manager's atomic cancellation/admission boundary, but do not equate its current per-Action fence with Operation approval. Persist Operation ownership and in-flight Action identity separately. Never hold the request lock during OS dispatch.

### 3.4 API

Source: `backend/api/computer_use_approvals.py` (SHA `794602e27680cbcaa1f5cf9d004a26197350054d`).

Router prefix `/api/v1/computer-use`; all routes require local Desktop authentication. Existing routes cover per-Action session completion, proposal create/list, decision, execute, cancel and execution status. Proposal creation validates request/conversation ownership, active request state, Provider/model against trusted request state, ActionProtocol normalization, explicit user intent, target binding and ComputerUseEngine policy. Decision is review-only; execute calls the one-Action use case. Cancellation does not claim rollback and reports unknown where the side effect is uncertain.

**Conclusion:** add versioned Operation endpoints alongside existing routes. Do not reinterpret the legacy `/proposals` wire contract.

### 3.5 Trusted composition and policy

Source: `backend/core/agent_container.py` (SHA `366d38ca04d8145f0e8da1931e91e11d37cd98de`).

The container composes the existing use case with `max_concurrent=1`, `max_pending=0`, RequestStateManager admission/release and adapter target revalidation. Effective policy is an explicit allowlist; destructive actions are disabled and RUN_PROCESS is not allowed. API composition uses the process-level default-off gate.

**Conclusion:** Operation services must be composed by trusted Backend composition. Provider payloads never control the process gate.

### 3.6 Desktop

- `desktop/lib/services/native_inference_service.dart` (SHA `37c3fef5517ec75ed19379be21d6d44f123a7fea`): local output contract asks for one Action proposal and explicitly says each Action needs separate approval. It conflicts with Operation UX and must be versioned/updated only after the Backend schema is fixed.
- `desktop/lib/widgets/conversation_timeline.dart` (SHA `24bc396ab23135dc668aa67eec984b6ca160d99c`): presentation-only per-Action card with “Approve action” and a separate execute control; it is not a complete Operation preview.
- `desktop/lib/services/computer_use_ingress_service.dart` (SHA `b84d452194febebbfb4e7d7d3aace2bd013e7dc2`): session ingress, text-file ingress and text disclosure; no Operation proposal/decision/admission API client.

**Open mapping item:** the Desktop host/controller that loads proposal records and supplies ConversationTimeline callbacks was not conclusively identified in this source pass. Trace the actual call site/state owner before UI integration. Do not guess a host file or add a disconnected widget/service.

## 4. Storage and migration decision

**Recommended implementation:** retain one durable Computer Use approval storage subsystem, existing storage root and atomic persistence conventions; add an explicit Operation record namespace and methods under the same store ownership/lock. Do not create a second approval database or migrate legacy records.

- Preserve proposal-v1 methods and persisted file semantics.
- Store Operation records in a dedicated `operations/` namespace with an independently versioned strict schema.
- Keep Operation and legacy proposal loaders disjoint; neither record type is parsed or promoted as the other.
- Share the owning store instance's lock and bounded atomic persistence helper so transitions serialize within the Backend process.
- If shared lock/persistence cannot be achieved safely without destabilizing legacy storage, stop and document the concrete constraint; a second independently locked JSON store is not an acceptable shortcut.
- No migration of old per-Action records.

This recommendation follows the current schema and the contract's preference for reuse. Before code changes, verify actual storage path, filesystem guarantees and startup lifecycle.

## 5. Operation record and lifecycle

Canonical payload follows Contract v1. Backend lifecycle/audit metadata may include:
- opaque Operation/approval IDs, contract/schema and policy versions;
- immutable canonical Operation payload and SHA-256 digest;
- request/conversation/Provider/model identities;
- creation, expiry and deadline timestamps;
- approval decision/time and lifecycle state;
- bounded Action ledger: Action ID, sequence, canonical digest, admission state, execution claim, dispatch/verification outcome and timestamps;
- idempotency key and bounded audit metadata.

Digest covers canonical envelope + contract version + policy version, not mutable lifecycle or decision fields. Backend derives identities and policy-sensitive values from trusted state. Provider conflicts are rejected/ignored before canonicalization.

Lifecycle: `DRAFT → VALIDATING → AWAITING_USER_APPROVAL → APPROVED → EXECUTING → VERIFYING → SUCCEEDED`; terminal alternatives: `REJECTED / EXPIRED / CANCELLED / FAILED / UNKNOWN / NEEDS_RECONCILIATION`.

Invariants:
- decision is idempotent only for same decision + exact identity/digest; conflicting decision fails;
- approved Operation cannot be edited; changed scope/content requires a new Operation;
- Action admission has monotonic sequence, bounded count and unique idempotency key;
- at most one in-flight Action per Operation in Batch 1;
- ActionProtocol canonicalization and current policy run for every Action;
- in-envelope Actions do not trigger another human approval;
- no admission after expiry, cancellation, terminal state, deadline, count exhaustion or unknown prior outcome;
- restart during in-flight Action yields UNKNOWN/NEEDS_RECONCILIATION and blocks further admission; never replay;
- dispatch receipt is not verified success; partial completion is reported accurately.

## 6. API and Desktop contract

Add versioned Operation endpoints alongside legacy routes:
- create/validate Operation proposal;
- list/get Operations by conversation;
- approve/reject exact Operation by approval ID + Operation ID + digest + request/conversation binding;
- admit/execute a constituent Action under the approved Operation;
- read Operation/Action status;
- cancel Operation and stop further scheduling.

All endpoints retain local Desktop authentication. Backend resolves request→conversation ownership and Provider/model identity from trusted state. Client-supplied lifecycle state, policy version, digest, workspace identity or consent is never authoritative.

Desktop requirements:
- typed authenticated Operation API client + focused tests;
- versioned local inference schema proposing one bounded Operation;
- approval card shows complete goal, targets/workspace/path, effects, exact content or visible constraints, Action classes/count, deadline, visual-capture status and material side effects;
- new UI says “Approve Operation”; legacy Action card remains for legacy records;
- approval is distinct from execution; unknown/cancellation clearly prohibits replay.

Actual ConversationTimeline host/controller must be found before wiring.

## 7. Source/test file map

### Existing source to preserve/extend

| Path | Batch 1 responsibility |
|---|---|
| `backend/agent/computer_use/approval_store.py` | Isolated Operation namespace/methods; preserve proposal-v1; shared lock/persistence. |
| `backend/agent/computer_use/execution_models.py` | Typed Operation and Action-admission request/result models; retain legacy models. |
| `backend/agent/computer_use/execution_use_case.py` | Preserve legacy use case; add explicit Operation-aware admission boundary, not a semantic rewrite. |
| `backend/api/computer_use_approvals.py` | Versioned Operation API and trusted identity/scope validation; legacy routes intact. |
| `backend/agent/core/request_state.py` | Atomic request/Operation admission and cancellation fence; no lock during dispatch. |
| `backend/core/agent_container.py` | Trusted Operation composition; gate default-off. |
| `desktop/lib/services/native_inference_service.dart` | Version/update local model output contract after Backend schema fixed. |
| `desktop/lib/services/computer_use_ingress_service.dart` or new `computer_use_operation_service.dart` | Typed authenticated Operation API client. |
| `desktop/lib/widgets/conversation_timeline.dart` | Whole-Operation approval projection; keep legacy card. |
| Desktop host/controller (TBD) | Discover actual proposal loading and callbacks before wiring. |

### Existing tests for regression

- `backend/tests/test_computer_use_approval_store.py`
- `backend/tests/test_computer_use_approval_execution_claim.py`
- `backend/tests/test_computer_use_execution_use_case.py`
- `backend/tests/test_computer_use_approval_api.py`
- `backend/tests/test_agent_container_computer_use_composition.py`
- `desktop/test/native_inference_service_test.dart`
- `desktop/test/widgets/conversation_timeline_test.dart`
- `desktop/test/computer_use_ingress_service_test.dart` (only if existing service extended)

### New tests to add

- `backend/tests/test_computer_use_operation_contract.py`
- `backend/tests/test_computer_use_operation_store.py`
- `backend/tests/test_computer_use_operation_api.py`
- `backend/tests/test_computer_use_operation_admission.py`
- `desktop/test/computer_use_operation_service_test.dart`

Coverage: canonicalization/digest stability, tampering, identity spoofing, scope mismatch, exact content binding, one approval for multiple in-scope Actions, duplicate/concurrent admission, cancellation race, expiry/deadline/count, restart-to-unknown, no replay, legacy compatibility and default-off gate. UI tests verify full disclosure and distinguish approval from execution.

## 8. Implementation sequence

1. **B1A — Domain + durable Operation record:** typed models, canonicalization/digest, isolated persistence, lifecycle validation and focused tests.
2. **B1B — Backend API + request admission:** create/list/get/decision and Action admission endpoints; request-manager cancellation fence; API/admission tests.
3. **B1C — Desktop approval contract:** authenticated Operation client, versioned local inference schema, whole-Operation approval card and discovered host/controller wiring; Flutter tests.
4. **B1D — Execution/recovery integration:** connect Operation Action admission to trusted ActionProtocol/validator/executor and independent outcome verification; restart/unknown fencing and compatibility regressions.

B1D does not add the multi-Action planning loop; that remains Batch 6. No OS adapter or capability expansion belongs in Batch 1.

## 9. Acceptance and non-goals

Batch 1 is not accepted until one approval binds one immutable envelope; multiple in-scope Actions are admitted without repeated approval; out-of-scope identity/content/target/effect is rejected before dispatch; expiry/cancel/deadline/count/unknown fences future Actions; restart never replays; legacy records/API/UI remain functional; Desktop shows the complete human-readable envelope; and local Backend/Flutter integration evidence is recorded against the exact commit.

Non-goals: no Execution Gate activation; no RUN_PROCESS/CLOSE_APPLICATION enablement; no new Action or native input; no screenshot capture/Provider media; no Workspace boundary change; no local PASS claim without observed evidence.

## 10. Risks to resolve before/within B1A

1. Verify actual default storage root and app-startup invocation of `recover_interrupted_executions`; method exists but complete startup call chain was not established in this pass.
2. Confirm JSON atomic-write durability and process lifecycle guarantees; current store is single-process.
3. Trace ConversationTimeline host/controller and proposal callbacks before UI changes.
4. Confirm canonical workspace/content identity comes from trusted Backend state, never Provider JSON.
5. Define Operation-vs-request lifecycle so follow-up inference cannot mutate an approved Operation.
6. Finalize versioned API paths/projections without changing old endpoints.
7. Ensure every constituent Action still traverses ActionProtocol, current policy, target revalidation and independent verification.

## 11. Task record

### B1A implementation update — 2026-11-09

- Scope: canonical immutable Operation envelope, isolated durable Operation records in the existing approval-store root, identity/digest-bound approval decision, expiry and restart-to-unknown recovery.
- Runtime files: `backend/agent/computer_use/operation_models.py`, `backend/agent/computer_use/approval_store.py`, `backend/main.py`.
- Focused tests added: `backend/tests/test_computer_use_operation_contract.py`, `backend/tests/test_computer_use_operation_store.py`.
- Legacy per-Action schema and routes remain separate. Operation records use `operations/` under the existing store root and share its owning instance's RLock; no parallel database or migration.
- Startup recovery call chain was verified in `backend/main.py`; Operation recovery is added beside legacy recovery.
- Storage path remains relative (`data/computer_use_approvals`) to Backend process working directory; absolute runtime path was not independently observable from source.
- Tests/validation: NOT RUN by instruction. No PASS/acceptance claim.
- Base HEAD: `7b4d840bc8798084480aa8682b6ad66bbe3be24b`. Commit: `8da64e15d4d3f645aa009292b4e6df9b84c44c83`.

## 11. Task record

- **Files inspected:** source manifest below and relevant contract.
- **Files changed for specification:** this document plus continuity/context/history pointers only.
- **Runtime code changed:** none.
- **Tests:** NOT RUN, by instruction.
- **Batch 1:** specification prepared; runtime NOT STARTED; no acceptance status promoted.
- **Next bounded action:** re-fetch Rules/HEAD and verify storage-root + startup/recovery details, B1A is now committed. Next is B1B (Backend API + request admission), after B1A review and validation authorization. Tests remain unexecuted.

### Source manifest at inspected HEAD

| File | Blob SHA |
|---|---|
| `backend/agent/computer_use/approval_store.py` | `6c86c7ff7cd5f0fd3a9d3530b8aea21578a15316` |
| `backend/agent/computer_use/execution_models.py` | `87eadd96897329aec85154c858aabfcd68443ca9` |
| `backend/agent/computer_use/execution_use_case.py` | `fe02f3d50d1a7289c9811c425c1b630886ef916d` |
| `backend/agent/computer_use/execution_coordinator.py` | `4262ab9294af4cb18129d3dc20e8202e3b3faf4c` |
| `backend/agent/core/request_state.py` | `0431a726623ce56043ca89723b1faf0cd4def3ae` |
| `backend/api/computer_use_approvals.py` | `794602e27680cbcaa1f5cf9d004a26197350054d` |
| `backend/core/agent_container.py` | `366d38ca04d8145f0e8da1931e91e11d37cd98de` |
| `backend/tests/test_computer_use_approval_store.py` | `ce28f0c0ed9628b703f4ff1c6b65bb80bc85df21` |
| `backend/tests/test_computer_use_approval_execution_claim.py` | `7ffa9fb9fcfb1901904862588e3adfd382d4da82` |
| `backend/tests/test_computer_use_execution_use_case.py` | `06adbb36be42b650319a95c7c92a56cc0c256551` |
| `backend/tests/test_computer_use_approval_api.py` | `0c3b022015623759d2bb96bc0fd8db0d5f130892` |
| `backend/tests/test_agent_container_computer_use_composition.py` | `d55c8f50f35a2d7d403ea491a85772e5c657dd50` |
| `desktop/lib/services/native_inference_service.dart` | `37c3fef5517ec75ed19379be21d6d44f123a7fea` |
| `desktop/lib/services/computer_use_ingress_service.dart` | `b84d452194febebbfb4e7d7d3aace2bd013e7dc2` |
| `desktop/lib/widgets/conversation_timeline.dart` | `24bc396ab23135dc668aa67eec984b6ca160d99c` |
| `desktop/test/native_inference_service_test.dart` | `24010b40d1d9c6055464a72495d62a1dad23e56c` |
| `desktop/test/widgets/conversation_timeline_test.dart` | `2d8df4d4849aea756960709d3e0aba975e71d098` |
| `desktop/test/computer_use_ingress_service_test.dart` | `7cece218ca79bff7fc0a4c0c8c88da26dea0e0f9` |
| `docs/protocols/COMPUTER_USE_OPERATION_CONTRACT.md` | `204c708b248ab44abbba1e1ac2f782caa25fd158` |


### B1A review follow-up — Operation identifier path validation (2026-11-09)

- Review found _read_operation relied on callers to validate the Operation ID; get_operation did so, but decide_operation reached the path-building helper without an explicit check.
- Added validation inside _read_operation itself, making the filesystem lookup boundary defensive for all callers.
- Added a focused regression test asserting malformed IDs are rejected before lookup.
- Tests NOT RUN by instruction. B1A remains SOURCE UPDATED — VALIDATION PENDING; no acceptance/PASS claim.


### B1B prerequisite and API foundation — 2026-11-09

- **Scope:** establish Backend-owned persistent Workspace identity and deterministic effective ComputerUsePolicy fingerprint; bind both into the existing canonical Operation envelope/digest; add authenticated Backend Operation create/list/get/decision routes alongside legacy per-Action routes.
- **Workspace identity:** `WorkspaceManager.get_workspace_identity()` stores a generated 128-bit opaque UUID in the existing per-user `workspace.json` registry, keyed by canonical active workspace path. It survives Backend restarts and workspace selection changes. A directory moved to another path intentionally receives a new identity; path changes invalidate old scope rather than silently inheriting it. Config replacement is atomic. The registry is bounded to 256 entries and is Backend-owned.
- **Policy version:** `ComputerUsePolicy.fingerprint` uses canonical JSON and SHA-256 over every declared policy field with format tag `cup1`. `ComputerUseEngine.policy_version` further binds that fingerprint to the trusted adapter platform and supported Action set (`cuep1`). Client-supplied policy versions are not accepted.
- **API foundation:** `POST/GET /api/v1/computer-use/operations`, `GET /operations/{operation_id}` and `POST /operations/{operation_id}/decision` are added. Request→conversation and Provider/model bindings are resolved from trusted Backend state; Workspace identity and policy version are injected by Backend. Requested Action scope is checked against the effective policy/capability allowlist.
- **Cancellation:** completing an idle Computer Use session now cancels unconsumed Operation records as well as legacy proposals. Cancellation is a state transition only; it does not claim rollback.
- **Files:** `backend/agent/workspace.py`, `backend/agent/computer_use/models.py`, `backend/agent/computer_use/engine.py`, `backend/agent/computer_use/approval_store.py`, `backend/api/computer_use_approvals.py`, `backend/tests/test_workspace_manager_defaults.py`, `backend/tests/test_computer_use_policy_fingerprint.py`.
- **Still open in B1B:** durable Action-ledger admission methods/API, atomic Operation-level request/cancellation admission fence, request/Operation ownership reconciliation, and corresponding API/admission concurrency tests. The existing per-Action request fence is not treated as an Operation admission fence.
- **Acceptance:** not claimed. Tests NOT RUN by standing instruction; no local validation evidence.
- **Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Execution gate remains unchanged/default-off.


### B1B Action-ledger and Request admission slice — 2026-11-09

- **Scope:** add durable constituent Action admission/outcome records under the existing Operation store and an Operation-bound RequestStateManager admission/cancellation fence.
- **Dependencies:** B1A Operation canonical envelope/store; Backend-owned Workspace identity and effective policy fingerprint; existing RequestStateManager admission lock.
- **Files:** `backend/agent/computer_use/approval_store.py`, `backend/agent/core/request_state.py`, `backend/tests/test_computer_use_operation_store.py`, `backend/tests/test_request_state_persistence.py`, `docs/protocols/COMPUTER_USE_OPERATION_CONTRACT.md`.
- **Implemented:** sequential opaque Action IDs; per-Operation idempotency; Action digest bound to Operation ID/digest; action/effect/path/application/content scope checks; count/deadline bounds; verified-success prerequisite for dependent Action admission; failed/unknown terminal blocking; restart converts admitted Actions to unknown; RequestStateManager atomically persists the Action admission fence against cancellation and can release only the exact Action fence after trusted outcome.
- **Important boundary:** the store admission method requires a Backend-prevalidated Action descriptor. No public HTTP Action-admission route is added in this slice because existing ActionProtocol, policy and fresh-target validation are still spread across legacy per-Action API logic. Exposing a route before a shared trusted descriptor path exists would accept client-asserted validation and violate the Provider trust boundary.
- **Still open in B1B:** common ActionProtocol/policy/target descriptor builder; authenticated HTTP Action-admission endpoint; trusted executor integration for outcome persistence and fence release; Operation terminal finalization; cancellation/expiry race tests and full API integration tests.
- **Tests added:** operation ledger sequencing/idempotency/scope/unknown/recovery and RequestStateManager cancellation/recovery tests. NOT RUN by standing user instruction.
- **Validation:** NOT RUN. No PASS claim.
- **Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Execution gate unchanged/default-off.

- **B1B Action-ledger/request-fence source commit:** `81f65a58139854604793c58a97d7c3e3350b494e` (tests NOT RUN; acceptance pending).

 
### B1B Operation terminal-success attestation slice — 2026-11-09

- **Scope:** add a durable, Backend-internal finalization boundary for the terminal `succeeded` Operation state.
- **Dependencies:** B1A canonical Operation digest; B1B durable Action ledger/outcome records; an independent local Operation-level verifier and evidence registry (required at the integration caller).
- **Files:** `backend/agent/computer_use/approval_store.py`, `backend/tests/test_computer_use_operation_store.py`, `docs/protocols/COMPUTER_USE_OPERATION_CONTRACT.md` and synchronized state/history/roadmap/context records.
- **Acceptance criteria implemented in source:** finalization binds request/conversation/Operation digest; requires a non-empty Action ledger whose entries are all durably succeeded and independently verified; requires the exact canonical Operation success-condition list; persists verifier ID, opaque evidence reference, verification timestamp, attestation digest and terminal timestamp; same-attestation retry is idempotent; conflicting terminal attestation and post-terminal Action admission are rejected; persisted succeeded records are checked against their Action ledger and attestation on read.
- **Security boundary:** finalization is not exposed as HTTP or Provider API. No Operation success is synthesized from Action dispatch receipts or Provider claims. A trusted local verifier integration remains a prerequisite to calling this method.
- **Tests added:** missing Action outcome, incomplete success-condition set, durable finalization, same-attestation retry, conflicting attestation and post-terminal admission tests. NOT RUN.
- **Validation:** NOT RUN under the standing user instruction; no PASS claim.
- **Remaining B1B:** common trusted Action descriptor builder; authenticated HTTP Action admission; trusted executor + Operation-level verifier integration; request-scope release after durable terminal state; cancellation/expiry races and full API integration.
- **Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Execution Gate unchanged/default-off.

- **B1B terminal-success source commit:** `8ca362a7822f231ede837d7398d88f23c99a361a` (tests NOT RUN; validation pending).

## 2026-11-09 — B1B trusted Action descriptor readiness audit (DESIGN INPUT REQUIRED)

**Batch / task:** B1B-DESCRIPTOR-GATE-01  
**Scope:** source-grounded readiness review for the shared Backend-owned Action descriptor builder; no runtime/API change.  
**Dependencies:** B1A canonical Operation envelope/store; B1B effective ComputerUseEngine policy fingerprint, durable Action ledger, RequestStateManager admission fence and terminal-success attestation; Operation Contract v1; ActionProtocol; existing Computer Use proposal admission path.  
**Base:** `main` / `41ec061435871f9fcea1d1d8706af3f52bb8e898`; Project Rules SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.  

**Inspected implementation:**
- `backend/api/computer_use_approvals.py`: Operation creation derives request/conversation/provider/model identity from Backend state and bounds Action types by the effective engine allowlist. Legacy per-Action admission separately normalizes through `ActionProtocol.normalize_many_strict`, applies action-specific latest-user-intent checks, validates request-owned payload/AX bindings, and calls `ComputerUseEngine.validate_proposal_request`.
- `backend/agent/computer_use/models.py` and `engine.py`: `ComputerUsePolicy` validates action membership, timeout and destructive flags; engine adds trusted adapter support and proposal validation. No canonical effect/target/content/postcondition descriptor is emitted here.
- `backend/agent/computer_use/observation_snapshot_registry.py`: provides request-owned expiring observation and target bindings; CLICK/TYPE_TEXT have specific binding checks in the legacy API. These checks are not yet shared with Operation admission.
- `backend/agent/computer_use/approval_store.py`: `admit_operation_action` deliberately accepts a prevalidated descriptor with exact fields `action_type/effect/target_binding_ref/content_binding_ref/parameters/preconditions/postconditions`, then enforces approved scope, path/content constraints, count/deadline, sequencing and idempotency. It cannot establish that descriptor semantics are true.
- `backend/agent/computer_use/operation_models.py`: proposal scope currently accepts bounded strings for allowed effects and action types; it does not define a canonical Action-to-effect taxonomy or verifier mapping.

**Readiness finding:** the trusted primitives exist in separate modules, but there is no source-backed canonical mapping for (1) each supported Action to its effect label, (2) target identity/reference rules for targetless, application-targeted and AX-element-targeted Actions, (3) content binding resolution for exact versus constrained content, and (4) deterministic preconditions/postconditions plus the independent verifier that can establish them. Existing per-Action intent guards are action-specific and cannot be generalized by treating Provider-supplied effect/target/content/postcondition claims as trusted. Therefore the shared builder and authenticated Action-admission endpoint are intentionally NOT implemented in this task; accepting a guessed descriptor would make the ledger's scope checks syntactic rather than semantic.

**Required design inputs before implementation:**
1. Define a closed, versioned Action descriptor catalogue for the currently supported ComputerUseAction values, including explicit deny entries for `RUN_PROCESS`, `CLOSE_APPLICATION` and legacy image-valued `READ_SCREEN`.
2. For each catalogue entry, specify canonical effect, allowed parameter schema, authoritative target source/reference, whether a fresh AX binding is mandatory, content-binding resolution, preconditions, postconditions and the exact trusted verifier/evidence source.
3. Define how Operation envelope `allowed_effects`, `application_targets`, `allowed_paths`, `content_bindings` and `success_conditions` are compared against those canonical values; no Provider-authored descriptor field may satisfy the comparison by itself.
4. Define fail-closed behavior for Action types whose postconditions cannot currently be independently verified; do not admit them merely because the adapter supports dispatch.

**Acceptance criteria for the next implementation slice:** a single Backend service accepts only canonical ActionProtocol output plus trusted request/Operation context; resolves current policy fingerprint and adapter support; applies the existing explicit intent guards; resolves request-owned fresh target/content references; derives all descriptor fields from closed Backend mappings; proves the descriptor is inside the approved Operation envelope; and returns a typed internal descriptor only. Tests must cover Provider tampering, unsupported/unmapped Action, stale/foreign target, out-of-scope effect/path/content, policy drift and missing verifier mapping. Only after that service exists may an authenticated HTTP admission endpoint call it and persist the result through the existing admission fence.

**Validation:** no tests, compile, or runtime commands run (standing user instruction). Repository source/contract inspection only; no PASS claim.  
**Files changed in this audit:** documentation only — implementation state, B1 runtime specification, changelog, validation log and root project context.  
**Status:** B1B remains PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Trusted descriptor builder and HTTP Action admission remain NOT IMPLEMENTED; no runtime behavior or execution capability changed. Execution Gate remains default-off; `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied; `backend/data/` untouched.

## 2026-11-09 — B1B v1 Action descriptor catalogue (LIMITED METADATA SLICE)

**Batch / task:** B1B-DESCRIPTOR-CATALOGUE-01  
**Scope:** introduce a closed, versioned Backend-owned semantic catalogue for only the two Action types with existing explicit latest-user-intent guards and a trusted local application-state post-action receipt. This is not the descriptor builder or Action admission endpoint.  
**Dependencies:** Operation Contract v1; `ComputerUseAction`; `proposal_matches_launch_intent` / `proposal_matches_focus_intent`; existing `application_running` / `application_focused` postcondition identifiers and trusted macOS application-state receipt.  
**Base:** `main` / `e38c7dd7f32a71b0a44f22b9ae31836940117a8a`; Project Rules SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.  

**Files added:**
- `backend/agent/computer_use/action_descriptor_catalogue.py`
- `backend/tests/test_computer_use_action_descriptor_catalogue.py`

**Catalogue version:** `myagent.computer-use-action-descriptor.v1`.  
**Supported metadata entries:**
- `LAUNCH_APPLICATION` → `application.launch`; exact `application` parameter; explicit launch-intent guard; `application_running`; trusted macOS application-state receipt.
- `FOCUS_APPLICATION` → `application.focus`; exact `application` parameter; explicit focus-intent guard; `application_focused`; trusted macOS application-state receipt.

**Fail-closed behavior:** unknown or unreviewed Actions return no catalogue entry. `RUN_PROCESS`, `CLOSE_APPLICATION` and legacy image-valued `READ_SCREEN` have explicit deny entries. The resolver accepts only exact parameter shape and a bounded normalized application target. Provider-supplied effect, target binding, preconditions, postconditions or verifier metadata are neither accepted nor copied.

**Security/semantic limitation:** this catalogue returns immutable metadata only. It does not validate the registered latest User turn, effective ComputerUsePolicy, adapter support, Operation digest/scope, target freshness, request admission fence or approval state; it does not create a trusted target binding and cannot be used to admit or dispatch an Action. It does not solve Operation success-condition matching. No HTTP/API route, executor behavior, policy, storage, approval or execution gate changed. All other Action types remain unmapped until their trusted target/content and independent verifier semantics are established.

**Acceptance criteria for this slice:** closed two-entry mapping; exact parameter-key and target validation; Provider metadata injection rejected; explicit deny and unknown Action fail-closed; immutable metadata. Focused regression tests added but NOT RUN under standing user instruction.  
**Validation:** NOT RUN; source inspection only; no PASS claim.  
**Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Descriptor builder, authenticated HTTP Action admission, Operation executor/verifier integration and request-scope terminal release remain open. Execution Gate default-off; `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied; `backend/data/` untouched.


## 2026-11-09 — B1B trusted Action descriptor builder (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-TRUSTED-DESCRIPTOR-BUILDER-01  
**Base:** `main` / `68e156f4895ac5ff51f35c6f9ad91a864e65f9a5`  
**Source commits:** `1ea70eb50c7f6d99ab4657f58aec5d13c6d34baf` (builder); `ab8b007b5f82ad7114edb54071c7d2d68f5c997c` (tests).  
**Files added:**
- `backend/agent/computer_use/action_descriptor_builder.py`
- `backend/tests/test_computer_use_action_descriptor_builder.py`

**Implemented boundary:** the internal builder accepts canonical `ActionRequest` output and trusted Backend Operation/request context. It re-normalizes through `ActionProtocol.normalize_many_strict`; accepts only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; checks approved Operation status, Operation digest, current effective policy fingerprint, effective policy/adapter action allowlist, request/conversation/provider/model identity, active Computer Use request state, existing explicit latest-user-intent guard, exact approved action/effect/application target scope and the exact canonical postcondition identifier. Descriptor target references are deterministic opaque hashes bound to Operation ID, Action type and the exact approved application name. Content binding is null for these two Actions; preconditions and postconditions are Backend-derived.

**Fail-closed limits:** unknown/unmapped Actions, Provider-injected descriptor metadata, extra nested parameters, missing canonical success condition, policy drift, identity mismatch, unapproved Operation and intent/scope mismatch are rejected. This builder does not persist the Action, acquire the RequestStateManager admission fence, expose an HTTP endpoint, dispatch OS input or produce a postcondition attestation. The caller must obtain the Operation record from the trusted store, resolve the conversation identity from Backend state, and later serialize builder + durable admission under the existing request cancellation/admission lock. Existing execution gate remains unchanged/default-off; `RUN_PROCESS`, `CLOSE_APPLICATION` and `READ_SCREEN` remain unavailable.

**Validation:** NOT RUN under the standing user instruction. No test, compile, formatter, runtime or diff-check command was executed; no PASS claim. Static source review only.  
**Status:** B1B PARTIAL — BUILDER SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP Action admission, request-scope admission-fence integration, executor/outcome integration and end-to-end/race validation remain open.

---


## 2026-11-09 — B1B atomic Operation Action admission coordinator (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-ATOMIC-ACTION-ADMISSION-01  
**Base:** `main` / `087e05cedd85330ad6fcf64a1cdfb57ae2e8f233`  
**Source commits:**
- `0138980a149e327a58e50b640c682e042625baa5` — internal admission coordinator.
- `ed51f0254e86139838a54615dba3eb704febdd6c` — permit the next sequential Action while the Operation remains `executing`.
- `9dd7ca6ec3eff29dcc2f1d1503ff8505d2300a23` — terminal idempotent replay does not acquire a new request fence.
- `8b58199bbbad21658b8e50b8c6acceed472fb5c1`, `7980458e48ced35b6525958e13f39699b256e4f0`, `b9d01622811957a75f49a7f06045f521252fbfaa` — focused regression tests.

**Files added:**
- `backend/agent/computer_use/operation_action_admission.py`
- `backend/tests/test_computer_use_operation_action_admission.py`

**Files modified:**
- `backend/agent/computer_use/action_descriptor_builder.py`
- `backend/agent/core/request_state.py`
- `backend/tests/test_computer_use_action_descriptor_builder.py`
- `backend/tests/test_request_state_persistence.py`

**Implemented boundary:** the internal coordinator strictly canonicalizes the incoming Action through ActionProtocol, loads the durable Operation, verifies approval/request/conversation identity, derives the descriptor using the trusted builder, and persists the Action ledger claim inside `RequestStateManager.run_if_operation_action_active`. The manager persists the matching Operation/Action fence under the same lock that serializes request cancellation. A request-fence persistence failure converts the already-durable Action claim to `unknown`; it is never returned as executable work. A terminal idempotent replay is read-only and does not reacquire a fence. The builder now permits an approved Operation or an `executing` Operation for a subsequent Action; the durable ledger still enforces that the preceding Action has a verified `succeeded` outcome.

**Deliberate non-exposure:** no HTTP endpoint was added. The admitted Action fence must remain held until a trusted executor produces an independently verified terminal outcome and releases the exact Action token. Exposing a route before that consumer exists would create a durable in-flight claim with no safe completion path. The next integration slice is the trusted executor/outcome-verifier consumer; only after it can reliably close or mark unknown each claim should the authenticated HTTP admission route be exposed.

**Validation:** NOT RUN. The project handoff's standing instruction continues to prohibit running the local test suite in this stage; no compile, formatter, runtime or diff-check command was executed. No PASS/FAIL claim is made. Source and test files were inspected through repository reads only.  
**Status:** B1B PARTIAL — ATOMIC ADMISSION SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP admission endpoint, executor/outcome-verifier integration, trusted terminal Operation attestation orchestration and race/API validation remain open. Execution Gate unchanged/default-off; denied Action types remain denied; `backend/data/` untouched.

---


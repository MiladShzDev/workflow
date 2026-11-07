# Computer Use Action Outcome Verification Contract

**Status:** BACKEND IMPLEMENTATION AND LOCAL VALIDATION COMPLETE (DEVELOPER-REPORTED); LIVE macOS/TCC AND ADR-073 E2E ACCEPTANCE OPEN
**Scope:** ADR-075 Batch 2G — Action Outcome Verification
**Canonical dispatch path:** ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted local adapter
**Default behavior:** Fail closed; dispatch success is not outcome verification
**Execution gate:** Unchanged and disabled

## 1. Purpose

Batch 2G separates an Action's dispatch/adapter return from proof that its intended postcondition occurred.

An ActionResult.success=True, a completed worker future, a provider statement, a transport status, or a dispatch receipt is not proof of the requested effect. ComputerUseExecutionUseCase may persist succeeded / expose SUCCEEDED only after a trusted verifier returns an exact, fresh, complete, request-owned postcondition attestation and the evidence bytes pass registry ownership and SHA-256 checks.

Without a verifier, unsupported action postcondition, unavailable evidence, stale evidence, incomplete evidence, source mismatch, identity mismatch, or digest mismatch, the terminal state is unknown and the public status is UNVERIFIED. This preserves the no-replay rule because an OS side effect may already have happened.

## 2. Verification request

ActionOutcomeVerificationRequest is constructed by the trusted execution use case after the Action dispatch returns successfully. It binds:

- exact parent request_id;
- durable execution_id created by the one-time approval claim;
- canonical approved action;
- target kind and exact application identity (bundle/application ID when available);
- action-specific allowlisted postcondition_id;
- timezone-aware dispatch timestamp;
- SHA-256 of the exact approved parameters.

The expected postcondition is selected by Backend code, not Provider data:

| Action | Postcondition identifier |
|---|---|
| launch_application | application_running |
| focus_application | application_focused |
| click | target_control_state_changed |
| type_text | focused_text_contains_expected |
| press_key | key_effect_observed |
| import_payload | target_document_contains_payload |

Actions without an explicit mapping remain UNVERIFIED; the map is not permission to execute an otherwise denied Action.

## 3. Trusted attestation

The injected verifier is a trusted Backend dependency. It must perform deterministic, action-specific postcondition evaluation against fresh local evidence. It returns an immutable ActionOutcomeAttestation bound to the same request, execution, action, target, parameter digest and postcondition.

The verification service independently requires:

1. Exact request/execution/action/target/parameter/postcondition binding.
2. A capability resolution through the existing TrustedCapabilityRegistry, with READ_ONLY access and exact registered adapter identity.
3. complete evidence and local_source_untrusted_content provenance. Unverified source evidence cannot establish an outcome.
4. A timezone-aware observation strictly later than dispatch, no more than two seconds in the future, and no older than 30 seconds at verification time.
5. Evidence bytes readable only for the owning request and a recomputed SHA-256 equal to the attested digest.
6. A deterministic postcondition result. A complete, valid observation with a false postcondition is FAILED; absent/invalid/ambiguous proof is UNVERIFIED.

The evidence content remains untrusted data. Trusted acquisition metadata does not make observed text or application content trusted instructions. Provider/model output cannot create an attestation, choose its source, set its trust class, or set the verification result.

## 4. Terminal outcome mapping

| Verification/dispatch result | Durable approval outcome | Public execution status |
|---|---|---|
| Fresh exact postcondition confirmed | succeeded | SUCCEEDED |
| Complete exact observation confirms postcondition false | failed | FAILED |
| Dispatch succeeded but no verifier/proof or any proof check fails | unknown | UNVERIFIED |
| Dispatch exception, timeout, or ambiguous adapter result | unknown | UNKNOWN |

No retry or second dispatch is permitted after an uncertain result. The approval remains consumed.

## 5. Composition and current limitations

The execution use case accepts an optional ActionOutcomeVerificationService, whose verifier and capability registry must be injected by trusted Backend composition. In addition, the existing macOS adapter has a narrow trusted local post-action state receipt for LAUNCH_APPLICATION (process exists) and FOCUS_APPLICATION (process is frontmost). The use case accepts only the exact source/action/application/request binding, expected property/value and fresh timestamp from that receipt. This does not generalize to other actions.

No generic verifier is configured by default. For CLICK, TYPE_TEXT, PRESS_KEY and IMPORT_PAYLOAD, dispatch success remains UNVERIFIED unless a reviewed action-specific verifier is injected. The macOS input helper's completion and IMPORT_PAYLOAD open dispatch are not postcondition proof.

This batch establishes the typed verification boundary and execution-result integration. It reuses the existing macOS System Events process-state check only for launch/focus. It does not claim that concrete Accessibility, IDE, Workspace or local-application postcondition matchers are configured, nor that every listed postcondition has a production matcher. Such matchers must be implemented against a reviewed source, exact target binding and action-specific deterministic semantics before that action can return VERIFIED.

No new Action dispatcher, approval mechanism, mutation path, provider trust, browser/DOM source, process launch or execution-gate enablement is introduced. Existing ActionExecutor remains the only dispatch path.

## 6. Tests and local validation

Focused tests:

- backend/tests/test_computer_use_outcome_verification.py
- backend/tests/test_computer_use_execution_use_case.py

Run from backend/:

```bash
python -m unittest tests.test_computer_use_outcome_verification tests.test_computer_use_execution_use_case tests.test_computer_use_execution_orchestration tests.test_computer_use_approval_store tests.test_computer_use_evidence_contract tests.test_computer_use_capability_registry -v
python -m compileall agent api tests
git diff --check
```

Developer-reported local validation: focused suite 72 tests OK; `python -m compileall agent api tests` completed; full Backend suite 2,525 tests OK (11 skipped). The initial diff-check found trailing whitespace in this protocol's metadata lines; those spaces were removed on `main`. After pulling through `44ecb5dc1ec8a68d70542a8d266dd388d53dcfaf`, the developer reran `git diff 5a657d80ac97e3b201cae127a59442e29f46a0ed..HEAD --check` and reported no output. The test/compile checkout SHA was not supplied, so it is not inferred from later documentation-only commits. See `docs/history/VALIDATION_LOG.md` for evidence and scope.

Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset; RUN_PROCESS and CLOSE_APPLICATION remain disabled; READ_SCREEN remains retired; Browser/DOM remains out of scope.

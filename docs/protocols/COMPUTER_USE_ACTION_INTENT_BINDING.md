# Computer Use Action Intent Binding Contract

**Status:** BATCH 2A IMPLEMENTATION + LOCAL REGRESSION VALIDATION COMPLETE (DEVELOPER-REPORTED); ADR-075 OVERALL PARTIAL / IN PROGRESS
**Scope:** ADR-075 Batch 2A — PRESS_KEY and IMPORT_PAYLOAD proposal admission
**Canonical execution path:** ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted macOS adapter
**Approval:** Existing ComputerUseApprovalStore and its canonical parameter digest; no parallel approval path
**Runtime gates:** Unchanged and disabled unless separately configured under the existing operator-only gate

## 1. Trust boundary

The latest Backend-registered User turn in RequestStateManager is the sole natural-language intent source. Provider-authored descriptions, key names, target claims, payload source claims and metadata are untrusted. Both action guards run after request/provider/model identity checks and strict ActionProtocol normalization, but before durable approval creation.

A mismatch, missing intent, ambiguous phrase, unsupported key, foreign/expired payload, or metadata/integrity mismatch is denied without creating an approval record.

## 2. PRESS_KEY

- Only the existing PointerKeyboardBoundary single-key allowlist is accepted: return, enter, tab, escape, space, delete, backspace, arrows, home/end and page-up/page-down.
- The latest User turn must explicitly name exactly one key and one target application (English and the bounded Persian form are supported).
- The proposal key and target application must match that turn. The canonical key spelling is normalized before approval persistence and therefore included in the existing approval digest.
- Shortcut combinations, implicit sequences, missing target applications and ambiguous/multi-target instructions are rejected. Target phrases containing conjunctions (`and`/`or`/`و`), list separators or commas fail closed rather than being normalized as one synthetic application name. No key is inferred from screen content.
- Every accepted key action continues to require its own explicit approval. Return/Enter/Delete/Backspace are classified as context-sensitive and denied before approval persistence until the Desktop approval surface provides a distinct second-confirmation control. This is fail-closed behavior, not an implicit approval.

## 3. IMPORT_PAYLOAD

Provider proposal input remains exactly payload_ref, sha256, media_type and target_application. Before approval persistence, Backend:

1. Resolves an explicit user request to import/open the payload into the exact target application.
2. Calls the existing request-scoped payload store describe and read APIs; a foreign, missing or expired reference is denied.
3. Requires AGENT_TO_COMPUTER direction, exact destination application, exact supported textual MIME type, and exact lowercase SHA-256.
4. Reads the actual bytes through the store's integrity-checked path and independently compares byte length and SHA-256.
5. Obtains source from the trusted immutable envelope, adds it as payload_source to canonical approval parameters, and therefore binds it to the existing approval digest.
6. At trusted macOS dispatch, the adapter requires the approved source identity and the transfer boundary rechecks it against the same request-owned envelope before staging/opening.

No Provider-supplied source or filesystem path is accepted. Payload bytes remain in the existing bounded private store; this change does not create a new transfer mechanism. The open dispatch receipt remains unverified and does not prove target-application import success.

## 4. Files changed

- backend/agent/computer_use/application_intent.py
- backend/api/computer_use_approvals.py
- backend/agent/computer_use/macos_adapter.py
- backend/agent/computer_use/macos_payload_transfer.py
- backend/tests/test_computer_use_application_intent.py
- backend/tests/test_computer_use_approval_api.py
- backend/tests/test_computer_use_payload_import_action_integration.py
- backend/tests/test_macos_payload_transfer.py

## 5. Acceptance and validation

Run from backend/ on the developer's local macOS checkout:

    python -m unittest tests.test_computer_use_application_intent tests.test_computer_use_approval_api tests.test_computer_use_payload_import_action_integration tests.test_macos_payload_transfer tests.test_macos_computer_use_adapter -v

    python -m compileall agent api tests

    git diff --check

Batch 2A local validation is complete based on developer-reported evidence: the focused suite passed 126/126, compileall and diff-check completed cleanly, the post-fixture-fix macOS focused suite passed 59/59, and full Backend discovery passed 2,457 tests with 11 skipped and no failures/errors (14.933s). The full-suite summary did not include the local HEAD SHA or skipped-test reasons. This closes Batch 2A source/regression validation only; it does not close ADR-075, establish live macOS/TCC or ADR-073 acceptance, or verify the IMPORT_PAYLOAD application-side postcondition. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset; no live OS action is required for this proposal-admission batch.

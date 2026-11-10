# Computer Use Operation Evidence Storage Contract

**Status:** B1B EVIDENCE STORE — FOCUSED LOCAL VALIDATION REPORTED PASS; OPERATION TERMINAL VERIFICATION — SOURCE UPDATED / LOCAL VALIDATION PENDING
**Implementation commit:** `5b326d5b8f94b4f4608145ea04bd18787af94a23`
**Scope:** Durable Action evidence plus the internal Operation terminal-verification/finalization slice.

## 1. Purpose and boundary

OperationEvidenceStore persists exact evidence bytes and provenance metadata under the durable Operation identity. It allows a trusted verifier to retrieve and re-hash evidence after Backend process restart. It is a storage boundary only: persistence does not establish truth, authorize an Action, or finalize an Operation.

Evidence content remains untrusted data even when its acquisition metadata identifies a trusted local adapter. Provider/client input must never select evidence paths, create attestations, or write this store.

## 2. Storage layout and durability

The AgentContainer composes the store beside the existing Operation records:

approval_store.base_path/operation_evidence/operations/<operation_id>/<evidence_id>.json

- Operation and evidence IDs are exactly 32 lowercase hexadecimal characters; caller-controlled path fragments are rejected.
- Each record is immutable after creation and is written through a same-directory temporary file, file fsync, atomic replacement and best-effort directory fsync.
- Temporary record files are created with owner-only permissions (0600) where supported.
- AgentContainer shares one OperationEvidenceStore instance per approval-store path between the Action executor and terminal verifier. The implementation serializes writes with an instance-local reentrant lock; separately created store instances or multiple Backend processes sharing one path are not coordinated.
- Each evidence payload is limited to 1 MiB, each serialized record to 1.5 MB, each Operation to 128 evidence records, and the store globally to 10,000 records / 256 MiB.
- Storage roots, Operation directories and evidence files reject symlink substitution.
- Action records additionally preserve the canonical Action name, approved-parameter SHA-256, postcondition-match result and dispatch timestamp; the observation must be strictly later than dispatch.
- The source evidence digest and stored content digest must match. Reads decode the payload and recompute the digest before returning bytes.
- Evidence has no short in-memory TTL. Retention/deletion policy is intentionally not inferred by this storage layer and requires a separate lifecycle decision.

## 3. Record binding

Schema v1 records bind:
- scope (action or operation), Operation ID and canonical Operation digest;
- request and conversation identity;
- for Action evidence, Action ID and durable Action digest;
- trusted verifier/source adapter, capability and operation identifiers;
- exact target kind/identity, source evidence reference and source digest;
- observation time, completeness, trust class and content type;
- Action postcondition or the exact ordered Operation success-condition set;
- stored content digest and exact bytes (base64 encoded inside the bounded record).

Action records are accepted only from a typed ActionOutcomeAttestation with complete, local-source provenance. Operation records require a non-empty unique success-condition list and cannot be bound to a single Action. The store validates shape and digest integrity; the calling trusted verifier remains responsible for semantic verification and freshness.

## 4. Execution ordering

For the current Operation Action executor:
1. The existing independent Action outcome verifier validates exact request/action/target/parameter/postcondition binding, trusted capability registration, freshness, completeness and source bytes.
2. The executor reads the same request-owned bytes and persists them through OperationEvidenceStore.
3. Only after durable evidence persistence succeeds does the approval store record the Action's verified terminal outcome and its evidence_id.
4. If evidence cannot be read, its digest changes, or durable persistence fails, the Action is recorded as unknown; it is not promoted to succeeded or failed.
5. If the later ledger write fails, the evidence record may remain orphaned; it is not sufficient by itself to authorize finalization.

The ledger's evidence_id is an opaque local reference, not evidence content and not an attestation. A future Operation verifier must resolve it using the full Operation/request/Action/digest tuple and re-check the evidence bytes.

## 5. Operation-level evidence and terminal verification

The Operation scope writer/reader persists one immutable evidence record bound to the exact Operation ID/digest, request/conversation, trusted verifier and source capability, target, observation time, provenance and exact ordered canonical success-condition set. It has no Action ID and does not itself establish truth.

The internal OperationTerminalVerificationUseCase now consumes this scope:

1. Re-open and re-hash every Action evidence record referenced by the ledger; verify the complete Operation/request/conversation/Action/digest binding, positive Action postcondition, approved-parameter digest, target and trusted capability metadata.
2. Atomically move the Operation from executing to verifying. This blocks later Action admission.
3. Invoke the independent read-only Operation verifier outside the RequestStateManager lock. The current platform slice supports exactly one approved application target and the allowlisted conditions application_running and application_focused.
4. Revalidate verifier identity, capability registration, exact condition coverage, source bytes, digest, provenance and freshness.
5. Persist Operation-scope evidence before atomically writing the terminal Operation record. Success stores the complete exact verified condition set; a verified miss stores a durable failure-evidence reference and exact failed conditions; uncertainty becomes unknown.
6. Hold RequestStateManager's active-Operation-scope guard only around the short durable verification claim and terminal write. This serializes finalization against request cancellation without holding the lock during OS evidence acquisition.
7. Release the Operation request scope only after the terminal record is durable. If persistence or release fails, keep the binding; terminal replay is read-only.

The macOS verifier uses only the already registered read-only ui.accessibility / verify_application_state capability. It does not dispatch OS input or send evidence to a Provider. The internal factory remains disabled by default and no HTTP route is exposed.

## 6. Explicit non-goals

- No HTTP/API or Provider access.
- No screenshots, image bytes, Base64-to-Provider or remote media path.
- No OS input dispatch, new Action allowlist or execution-gate enablement.
- No modification to backend/data/.
- No claim of multi-process writer coordination or evidence-retention compliance.

## 7. Validation state

Developer-reported local validation after pulling commit 965187bd3834cecb51b5f85fc914beffd1ddc2ed:
- OperationEvidenceStore focused tests: 5/5 passed.
- Previously failing five Action execution/admission regressions: 5/5 passed individually; these cases are included in the 74-test integration selection.
- Integration selection: 74/74 passed.
- This represents 79 distinct tests across the evidence-store suite and integration selection, with 84 total executions including the five individually repeated regressions. Exact shell command strings were not supplied.
- Full Backend suite, compileall, formatter, git diff-check and live macOS/TCC verification were not reported as run.

Developer-reported validation after pulling `9bbe087f8e4e0502b2e6ec0d914f60cf901f6ac3`:
- Terminal verification tests: 9/9 passed.
- Operation store tests: 15/16 passed; `test_operation_success_attestation_is_bound_and_terminal_is_immutable` failed because its successful Action outcome omitted the newly required durable `evidence_id`. The focused store fixture is being corrected to model that required evidence binding.
- Action admission tests: 7/7 passed.
- Container composition tests: 15/15 passed.
- `compileall -q agent core tests` produced no reported errors.
- `git diff ... --check` reported trailing whitespace in this document, `docs/implementation/IMPLEMENTATION_STATE.md`, and `docs/protocols/COMPUTER_USE_OPERATION_CONTRACT.md`; those documentation whitespace issues are being corrected.
- The attempted `cd backend` failed because the shell was already in `backend`; the subsequent test commands nevertheless ran from that directory. `git status` showed generated/modified local `backend/data/` artifacts, which must remain untouched.

The terminal-verification implementation adds focused tests for successful finalization, verified failure, unknown verifier outcome, default-off behavior, cancellation during verification, evidence binding, terminal idempotency, RequestStateManager scope guard and macOS verifier capability behavior. These new tests, compile checks, formatter and diff-check have NOT YET BEEN RUN locally.

**Status:** SOURCE UPDATED — TERMINAL VERIFICATION LOCAL VALIDATION PENDING. Do not mark the terminal-verification slice accepted until the developer runs the requested focused tests and reports the exact result.

### Action verification receipt fields

Action-scope records also persist the canonical Action name, approved-parameter SHA-256, verifier's postcondition-match boolean and dispatch timestamp. The store requires the fresh observation timestamp to be strictly later than dispatch. These fields preserve the complete Action-level verification receipt needed for later Operation-level reconciliation; they do not replace recomputing the approved parameter digest from the durable Action descriptor.

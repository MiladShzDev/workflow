# Computer Use Operation Evidence Storage Contract

**Status:** SOURCE IMPLEMENTED — LOCAL VALIDATION PENDING  
**Scope:** B1B durable evidence persistence prerequisite for Operation terminal verification.

## 1. Purpose and boundary

OperationEvidenceStore persists exact evidence bytes and provenance metadata under the durable Operation identity. It allows a trusted verifier to retrieve and re-hash evidence after Backend process restart. It is a storage boundary only: persistence does not establish truth, authorize an Action, or finalize an Operation.

Evidence content remains untrusted data even when its acquisition metadata identifies a trusted local adapter. Provider/client input must never select evidence paths, create attestations, or write this store.

## 2. Storage layout and durability

The AgentContainer composes the store beside the existing Operation records:

approval_store.base_path/operation_evidence/operations/<operation_id>/<evidence_id>.json

- Operation and evidence IDs are exactly 32 lowercase hexadecimal characters; caller-controlled path fragments are rejected.
- Each record is immutable after creation and is written through a same-directory temporary file, file fsync, atomic replacement and best-effort directory fsync.
- Temporary record files are created with owner-only permissions (0600) where supported.
- The implementation is single-instance and serializes writes with an instance-local reentrant lock. Multiple store instances/processes sharing one path are not coordinated.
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

## 5. Operation-level evidence

Schema v1 also reserves a separate operation scope writer/reader. It binds a trusted verifier ID and the exact Operation success-condition set, without an Action ID. This is a persistence capability only; no Operation-level verifier is composed in this batch, and no Operation-level evidence is currently produced.

## 6. Explicit non-goals

- No HTTP/API or Provider access.
- No automatic Operation finalization or scope release.
- No screenshot, image, Base64-to-Provider or remote media path.
- No OS dispatch and no change to Action allowlists or execution policy.
- No modification to backend/data/.
- No claim of multi-process safety, retention compliance or local validation.

## 7. Validation state

Focused regression tests were added for restart readability, exact identity binding, Operation condition binding and incomplete/untrusted evidence rejection. Tests, compile, formatter, runtime, diff-check and OS execution were NOT RUN under the standing project instruction. Status remains SOURCE UPDATED — VALIDATION PENDING.

### Action verification receipt fields

Action-scope records also persist the canonical Action name, approved-parameter SHA-256, verifier's postcondition-match boolean and dispatch timestamp. The store requires the fresh observation timestamp to be strictly later than dispatch. These fields preserve the complete Action-level verification receipt needed for later Operation-level reconciliation; they do not replace recomputing the approved parameter digest from the durable Action descriptor.

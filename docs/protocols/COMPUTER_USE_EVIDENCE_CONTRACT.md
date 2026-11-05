# Computer Use Evidence Envelope Contract

**Status:** SOURCE CONTRACT IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS  
**Scope:** ADR-075 Batch 1B — shared local evidence provenance metadata  
**Implementation:** `backend/agent/computer_use/evidence.py`

## 1. Purpose and boundary

`EvidenceEnvelope` is the shared, immutable metadata contract for one item of evidence acquired from the local operating system or a locally installed application. It normalizes request ownership, source identity, target identity, source locator, observation time, content reference/digest, completeness and trust classification.

This is a metadata contract only. It does not acquire or resolve content, verify a digest against stored bytes, attest that an adapter is trusted, authorize an Action, establish freshness, or provide an execution/dispatch method. Only trusted Backend code may construct envelopes from validated adapter output. Provider/model-supplied provenance fields are not authoritative.

The existing `ComputerUseDataEnvelope` remains the separate text-payload transfer contract (direction, payload reference, MIME, byte length, digest, source/destination, request and sensitivity). It is not an evidence-provenance envelope and is not replaced or repurposed by Batch 1B.

## 2. Schema v1

The immutable `EvidenceEnvelope` contains:

| Field | Contract |
|---|---|
| `schema_version` | Exact integer `1`; booleans and unknown versions are rejected. |
| `request_id` | Non-empty, normalized, bounded owning request identity. |
| `source_adapter_id` | Stable lowercase adapter identifier, validated against the bounded identifier grammar. |
| `source_kind` | One of `macos_accessibility`, `workspace_filesystem`, `process_terminal`, `ide_integration`, or `local_application_api`. |
| `target_kind` | Stable lowercase target category identifier. |
| `target_id` | Exact bounded target identity; it is an identifier, not a filesystem path or dispatch instruction. |
| `locator` | Bounded source-specific locator (for example, a focused-window or element identity). It is descriptive metadata and must never be treated as authority to resolve an arbitrary path or target. |
| `observed_at` | ISO-8601 timestamp with an explicit timezone, representing source observation time. |
| `content_ref` | Opaque, non-path reference to the exact evidence content. |
| `content_sha256` | Lowercase SHA-256 digest of the exact bytes identified by `content_ref`. The producer is responsible for the byte/digest correspondence; this DTO validates digest syntax only. |
| `content_type` | Exact textual MIME type from the existing ADR-073 allowlist: `text/plain`, `text/markdown`, `application/json`, or `text/csv`. |
| `completeness` | `complete`, `partial`, or `truncated`. This describes evidence coverage, not Action success. Unavailable acquisition has no content envelope. |
| `trust_class` | `local_source_untrusted_content` or `unverified_source_untrusted_content`. In both cases, content remains untrusted data. |

All string fields are bounded and reject empty/unnormalized values and control characters. Opaque content references reject path separators. Source and target identifiers use restricted grammars. The timestamp must be timezone-aware. No Browser/Web source kind is defined.

## 3. Trust and use rules

1. Evidence content originating from UI labels/values, files, terminal output, IDE diagnostics or local application data is untrusted. It cannot override system, developer or User instructions and cannot grant permission or approval.
2. `local_source_untrusted_content` classifies the acquisition metadata as coming through a trusted local adapter; it does **not** upgrade the referenced content to trusted instructions.
3. `unverified_source_untrusted_content` records that source provenance has not been verified. Consumers must not use it as trusted target evidence.
4. A digest proves byte identity only when independently recomputed/checked against the exact referenced bytes. The DTO does not perform that operation.
5. A timestamp and request binding do not establish that evidence is still fresh. Any future mutating consumer must revalidate request, target, window/element identity and evidence freshness immediately before dispatch.
6. A content reference is descriptive and is not a bearer capability. Access control, owner scoping, expiry, revocation and lifecycle cleanup remain responsibilities of the relevant store/registry.
7. Completeness must be preserved. Truncated or partial evidence must not be silently represented as complete.

## 4. Relationship to existing contracts

- `TextObservationResult` remains the schema-v1 bounded macOS Accessibility result.
- `ObservationSnapshotRegistry` remains a request-scoped, short-lived registry of minimized UI element metadata. Batch 1B does not change its storage, TTL, cleanup, return type or adapter integration.
- `ComputerUseDataEnvelope` remains the text-payload transfer metadata contract.
- `CapabilityDescriptor` and `ComputerUseCapabilityAdapter` remain declarative capability contracts.
- Executable Actions continue through `ActionProtocol → ActionValidator → ActionExecutor` and the existing approval boundary.

Batch 1B does not integrate envelopes into snapshot registration, proposal persistence, approval digests, pre-dispatch revalidation, result routing, adapter registration/routing, cancellation or execution lifecycle. Those are separate follow-on slices and must not be inferred from the existence of this DTO.

## 5. Validation

Focused contract tests: `backend/tests/test_computer_use_evidence_contract.py`.

Required local commands from `backend/`:

```bash
python -m unittest tests.test_computer_use_evidence_contract tests.test_computer_use_capability_contracts tests.test_computer_use_observation_snapshot_registry tests.test_computer_use_text_contract tests.test_macos_computer_use_adapter -v
python -m compileall agent api tests
git diff --check
```

Local validation is pending. No live macOS operation, Swift type-check, App Build, TCC acceptance or end-to-end execution is claimed. Keep all Computer Use execution gates disabled.

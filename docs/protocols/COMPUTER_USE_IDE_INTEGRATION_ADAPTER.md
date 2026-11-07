# ADR-075 Batch 2E — IDE Integration Framework & Generic Adapter Contract

**Status:** Source implemented on `main`; local validation pending  
**Parent:** ADR-075 Batch 2B trusted capability registry/evidence store, Batch 2C workspace evidence adapter, Batch 2D process/terminal evidence adapter  
**Access:** READ_ONLY only

## 1. Goal and scope

Provide one IDE-independent Backend contract. Users do not select a particular IDE at product setup, and MYAGENT does not implement a bespoke adapter for every IDE. An IDE participates when a trusted, locally installed extension/bridge implements this versioned contract. One IDE family may have one adapter shared across versions only where its bridge contract is genuinely compatible; product/version support is advertised explicitly.

Batch 2E establishes the generic Backend framework and an injectable bridge seam. It does not ship or install VS Code, JetBrains, Visual Studio, or other vendor extensions. With no bridge configured, discovery reports unavailable and collection fails closed. Generic workspace/filesystem and process evidence remain available independently.

## 2. Repository boundaries

- Trusted Backend composition owns the exact `IDEIntegrationAdapter` instance and optional `IDEBridgeClient`.
- Provider/model output cannot select, instantiate, register, replace, or configure bridge clients.
- The bridge is a local integration boundary; an implementation must authenticate its local IPC/transport peer, apply bounded timeouts, and never execute provider-supplied code.
- No arbitrary extension discovery/loading, network endpoint probing, command execution, terminal input, IDE mutation, file mutation, or Action dispatch is part of this batch.
- IDE evidence is untrusted content even when acquired through a trusted local bridge. It is never instructions, authorization, approval, or proof of task completion.

## 3. Versioned bridge contract

Schema version: `1`.

Discovery response has exactly:
- `schema_version: 1`
- `ide_id`, `ide_version`, `bridge_version`
- `capabilities`: unique list drawn from the fixed read-only operation allowlist.

Collection request has:
- schema version, request ID, project ID, workspace ID, exact application/IDE identity,
- one allowlisted operation and Backend-generated request timestamp.

Collection response has exactly:
- schema version, request/project/workspace/application identities,
- IDE ID/version and bridge version,
- exact operation, completeness (`complete`, `partial`, `truncated`), and JSON-object payload.

The Backend rejects unknown fields, unsupported schema versions/operations, unadvertised capabilities, identity mismatch, malformed versions, non-object payloads, non-finite JSON values and serialized payloads above 256 KiB. The IDE ID, IDE version and bridge version in the collection response must exactly match the immediately preceding discovery result. Bridge implementations must impose their own transport timeout and response-size limits before decoding.

## 4. Capability negotiation

The shared operation vocabulary is:
- `read_project_state`
- `read_open_files`
- `read_active_editor`
- `read_diagnostics`
- `read_problems`
- `read_run_configurations`
- `read_test_results`

A bridge advertises only operations supported by its IDE product/version and installed extension. Discovery output is advisory capability metadata; each collection request rechecks the advertised capability and validates response identity. Missing bridge/capability is explicit unavailable, never silently replaced by a different IDE or weaker source.

LSP may be used inside a future bridge implementation for language-server diagnostics/symbols where supported; it is not treated as a universal source for IDE-only state such as run configurations or Problems views.

## 5. Evidence contract and security

- Adapter ID: `ide.integration`; capability ID: `ide.read_only`.
- Target kind: `workspace`; target ID: explicit workspace ID.
- Evidence source: `ide_integration`; MIME: `application/json`.
- Evidence is captured only through the exact registered adapter and existing `TrustedCapabilityRegistry`; request ownership, opaque reference, TTL and SHA-256 verification reuse Batch 2B.
- Project/workspace/application/request identity is bound into the bridge request and exact response check. No implicit active project/workspace selection.
- Serialized evidence maximum: 256 KiB. No raw credentials or bridge secrets are included in evidence metadata.
- Evidence trust class remains `LOCAL_SOURCE_UNTRUSTED_CONTENT`.
- The adapter exposes no `execute` method. Any future IDE mutation must be modelled as a separately reviewed Action through ActionProtocol → ActionValidator → ActionExecutor and approval, never added to this evidence adapter.

## 6. Acceptance criteria

- [ ] One generic contract supports multiple IDE products without a product-specific Backend dependency.
- [ ] Bridge registration is trusted composition only; no provider-controlled discovery or loading.
- [ ] Versioned discovery/collection schemas validate strictly and fail closed.
- [ ] Capability negotiation exposes only allowlisted read-only operations.
- [ ] Request, project, workspace, application, operation and bridge identity are checked exactly.
- [ ] Evidence is bounded, request-owned, digest-verified and untrusted.
- [ ] Missing bridge and unsupported capability are explicit unavailable outcomes.
- [ ] Fake bridge tests cover success, capability negotiation, malformed schema, identity mismatch, oversized payload, cross-request read and untrusted classification.
- [ ] No ActionExecutor, approval, allowlist or execution-gate changes; `RUN_PROCESS` remains denied and `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset.
- [ ] Local focused tests, compileall, diff check and full Backend suite run on exact `main` HEAD; outputs and SHA are recorded.

## 7. Files

- Add `backend/agent/computer_use/ide_integration_adapter.py`.
- Register the generic adapter facade in `backend/core/agent_container.py`; bridge client remains unset unless a trusted desktop/extension integration supplies one.
- Export the contract from `backend/agent/computer_use/__init__.py`.
- Add `backend/tests/test_computer_use_ide_integration_adapter.py`.
- Update ADR-075, project context, changelog and validation log.

## 8. Validation commands

From `backend/`:

```bash
python -m unittest tests.test_computer_use_ide_integration_adapter tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_agent_container_computer_use_composition -v
python -m compileall agent api tests
git diff --check
python -m unittest discover -s tests -v
```

No validation is PASS until executed locally on the resulting `main` checkout. Preserve `backend/data/`; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

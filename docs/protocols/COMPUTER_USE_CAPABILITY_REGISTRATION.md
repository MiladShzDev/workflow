# Trusted Computer Use Capability Registration and Evidence Integration

**Status:** SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING  
**Scope:** ADR-075 Batch 2B only

## Trust boundary

The registry is populated from concrete adapter instances created by trusted Backend code. Provider/model data is never an adapter, descriptor, source identity, or trust decision. Capability declarations are immutable metadata, not authorization or dispatch. Unknown, duplicate or changed declarations fail closed.

## Registration

Each adapter exposes a stable Backend-assigned adapter ID and an immutable tuple of CapabilityDescriptor values. Resolution requires an exact capability ID, operation and target kind. Evidence acquisition additionally requires READ_ONLY. The registry returns registration metadata only and exposes no dispatch method.

## Evidence

Evidence capture requires the exact registered adapter object and a matching read-only capability/operation/target tuple. The registry stores bounded exact bytes under an opaque reference, computes SHA-256 over those bytes, verifies the digest again on read, scopes access to the owning request, expires records and supports request cleanup.

The trust class means acquisition passed through a trusted local adapter; it does not make UI text, file contents, terminal output, diagnostics or other content trusted instructions. A content reference is not a bearer capability.

## Current integration and exclusions

The macOS Accessibility adapter registers ui.accessibility / observe_ui_text / application as read-only. Successful observations attach a schema-v1 EvidenceEnvelope. The existing ObservationSnapshotRegistry remains separate and continues to own actionable UI target bindings.

Only macOS Accessibility is registered in this batch. Workspace/filesystem, process/terminal, IDE and local-application adapters are deferred. Browser/DOM/web evidence remains excluded.

Executable Actions continue through ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted adapter. No action allowlist, approval store/digest or execution gate is changed.

## Validation

Required from backend/:
- python -m unittest tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_macos_computer_use_adapter tests.test_agent_container_computer_use_composition -v
- python -m compileall agent api tests
- git diff --check
- python -m unittest discover -s tests -v

This implementation session has not run these commands. No PASS is claimed. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve backend/data/ artifacts.

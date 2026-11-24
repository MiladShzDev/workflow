# Universal Runtime Extension & Management Platform — Roadmap

**Architecture authority:** ADR-111. **Descriptor authority:** docs/protocols/RUNTIME_EXTENSION_CONTRACT.md.

## Batch 1 — Descriptor contract foundation

Implemented; developer-reported local validation PASS (13/13 tests, targeted Ruff, targeted compileall). Strict bounded Descriptor v1 parser, typed immutable records, dependency declarations, schema tests, ADR and gap analysis.

## Batch 2 — Dynamic source registry and host/dependency planning

Source implemented; local validation pending. Runtime-ID-independent registry for explicitly injected trusted-core connectors, bounded source selection and result counts, source-kind/origin binding, unverified discovery state, host capability evaluation, exact target selection and deterministic dependency-first planning.

Acceptance: a Runtime absent from the compiled application list can be discovered by an injected connector and receives a host-specific plan; missing requirements block, optional missing dependencies warn, and required dependency cycles fail closed.

This batch provides registry interfaces and planning primitives, not production network connectors or third-party connector loading. Connector implementations are trusted-core injections until Batch 3 provides a signed sandboxed Extension Host.

## Batch 3 — Signed sandboxed Extension Host and inference protocol host

Implement signed extension packages, publisher/trust/revocation policy, ABI and capability grants, resource/network/filesystem sandboxing, lifecycle and standard inference protocol adapters. Unknown behavior must be delivered by an accepted signed Extension, never by descriptor code or arbitrary shell.

## Batch 4 — UMRMP v2 integration and dynamic Desktop

Map verified descriptor/artifact/dependency closure to the existing signed Manifest v2 candidate and reuse consent, installer, registry, activation, signed probes, rollback and recovery. Add dynamic Desktop review of requirements, dependencies, grants and lifecycle states.

## Production gate

Managed installation remains blocked until production trust roots, signed catalog/descriptors, signed Manifest v2 packages, artifact hosting/digests, dependency closure and signed probe policies are provisioned and verified. No placeholder trust material or fabricated artifact metadata is permitted.

# Universal Runtime Extension & Management Platform

**Status:** Batch 1 and Batch 2 source implemented; focused local validation PASS (developer-reported). This roadmap supersedes the assumption that the approved four engines form a fixed product catalog.

## Product objective

MYAGENT must support Runtime engines discovered from official sources without requiring a hardcoded Runtime entry or a core application release for every new engine, provided the Runtime conforms to an existing trusted source, installer, inference and probe contract.

The core remains responsible for policy, trust, host assessment, installation orchestration, Registry, activation, probes and lifecycle. Runtime-specific facts and supported behaviors are supplied through signed, versioned descriptors and, only when necessary, signed sandboxed extensions.

The target is an extensible platform, not an unrestricted executor. Unknown or unsupported installation semantics must fail closed and request a compatible Extension; they must never fall back to arbitrary shell execution.

## Core architecture

1. Runtime Catalog & Source Registry: discover descriptors from configured official/trusted registries; preserve publisher identity, source identity, version and trust state.
2. Descriptor Contract: describe targets, artifacts, requirements, dependencies, installer operations, inference protocol, formats/tasks and probes.
3. Trust & Provenance: verify publisher signatures and trust-domain origin policy; bind immutable artifact digests and dependency closure into the signed UMRMP Manifest v2.
4. Host Capability Inventory: collect OS, architecture, ABI, CPU features, GPU/device, driver versions, RAM/VRAM and storage with bounded, privacy-aware probes.
5. Requirement & Dependency Resolver: evaluate version constraints and dependency graphs deterministically; isolate Python/Conda/OCI environments where declared; report missing, conflicting and unsupported prerequisites.
6. Install Plan Compiler: compile only allowlisted declarative operations into a reviewable plan. Each operation has explicit inputs, outputs, bounds, cancellation semantics and required capabilities.
7. Extension Host: load only signed, versioned, ABI-compatible extensions in a sandbox with explicit capability grants. No arbitrary shell, dynamic imports from descriptors or unrestricted filesystem/network access.
8. Inference Protocol Host: provide standard protocol adapters and sandboxed extension adapters. Capability claims are not readiness evidence.
9. UMRMP Lifecycle: reuse signed Manifest v2 review, consent, downloader, installer, inactive Registry publication, activation, signed probes, rollback and recovery.
10. Desktop Management UI: render descriptor and plan data dynamically; distinguish discovered, verified, compatible, installable, installed, active and ready states.

## Non-negotiable invariants

- Discovery is not trust; trust is not compatibility; compatibility is not installability; installation is not activation; activation is not readiness.
- Descriptor and extension metadata are untrusted until cryptographically verified against configured trust roots.
- No descriptor-supplied arbitrary command, script, executable path, URL or environment variable is executed.
- Artifact and dependency identity must be immutable and digest-verified; publisher claims are not local verification.
- Runtime packages are installed under Runtime Storage; registry, consent, replay and operation state remain under Application State.
- Runtime registration and activation occur only through the existing UMRMP transaction/lifecycle boundaries.
- Every operation is bounded by timeout, output, disk, memory and concurrency policy and supports cancellation/recovery.
- Unsupported OS, ABI, accelerator, protocol or dependency constraints are explicit outcomes, never guessed.
- New Runtime descriptors should work without changing the core when their behavior is expressible by already implemented operations and protocols.

## Batch plan

### Batch 1 — Descriptor Contract & Runtime Catalog Foundation
- Define Descriptor v1 and strict bounded parser.
- Define trust-state separation: untrusted metadata vs verified publisher descriptor vs signed UMRMP install candidate.
- Record the code gap analysis against current discovery, source installer, static catalog, inference registry, dependency resolver, Manifest v2 lifecycle and Desktop.
- Add parser fixtures and validation.
- Current delivery: contract and parser source plus tests added; remote catalog synchronization and signature integration remain open.

### Batch 2 — Dynamic Source Connectors & Host/Dependency Resolver
- Replace static source lookup with a registry of source connector implementations and signed source metadata.
- Support bounded source metadata resolution for official GitHub releases and package registries.
- Build host capability inventory and declarative requirement evaluation.
- Resolve dependency graphs and produce deterministic install plans.
- Preserve exact source origin allowlists and immutable artifact identities.
- Acceptance: a Runtime not compiled into the app is discovered and gets a correct host-specific plan, without executing installation.

### Batch 3 — Sandboxed Extension Host & Standard Inference Protocols
- Define signed Extension package/manifest, ABI, capabilities, revocation and sandbox lifecycle.
- Implement standard inference adapters (OpenAI-compatible HTTP first; additional protocols only with real fixtures).
- Allow a trusted Extension to contribute source/installer/inference behavior without importing arbitrary code into Backend process.
- Acceptance: a Runtime with a previously unknown protocol can be supported by installing a signed Extension, without core code changes.

### Batch 4 — UMRMP Integration & Dynamic Desktop
- Map verified descriptor + extension + artifact/dependency closure to signed Manifest v2.
- Reuse review, consent, durable install operations, installer, inactive Registry, activation, signed probes, rollback and recovery.
- Add dynamic UI for requirements, dependencies, operation plan, extension grants and lifecycle states.
- Acceptance: install a new Runtime absent from compiled catalogs, register/activate/probe it, run a compatible model, update it and rollback it without direct Registry mutation.

## Acceptance matrix

| Capability | Required proof |
|---|---|
| Dynamic discovery | Runtime identity and descriptor supplied by trusted catalog, not a compiled list |
| Dynamic requirements | Unknown requirement values evaluated from descriptor against host inventory |
| Dynamic dependencies | Dependency closure and conflicts resolved deterministically |
| Dynamic installation | Reviewable plan and bounded allowlisted operations; no shell fallback |
| Dynamic adapter | Standard protocol or separately signed sandboxed Extension |
| Managed lifecycle | Signed Manifest v2 candidate and existing UMRMP path |
| Readiness | Signed runtime probes plus model-specific inference smoke test |
| Extensibility | New Runtime accepted without modifying core source catalogs |

## Dependencies and blockers

Production managed installation remains blocked until real trust roots, signed descriptor/catalog, signed Manifest v2 package, artifact hosting/digests, dependency closure and signed probe policies are provisioned. The empty Release acquisition configuration is not a trust root. No signing material or production values are generated by this roadmap.

See docs/protocols/RUNTIME_EXTENSION_CONTRACT.md and docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md.


## Implementation status update — 2026-11-24

- Batch 1 Descriptor v1 parser: developer-reported focused validation PASS (13/13 tests, Ruff, compileall).
- Batch 2 source registry and host/dependency planning primitives: source committed; local validation pending.
- Batch 2 is an interface/planning foundation. Production network connector implementations and third-party connector loading are not included; source connectors are trusted-core injected until the signed sandboxed Extension Host in Batch 3.

 
## Implementation status update — 2026-11-24

- Batch 1 Descriptor v1 parser: focused local validation PASS (13/13 tests; targeted Ruff and compileall).
- Batch 2 dynamic source registry and host/dependency planning: focused local validation PASS (combined 24/24 tests; targeted Ruff and compileall).
- Batch 3 is the next implementation phase: signed Extension package verification, trust/revocation policy, capability grants and sandbox boundary, lifecycle management, and standard inference protocol host. It must not enable arbitrary shell execution or bypass the existing signed UMRMP v2 lifecycle.

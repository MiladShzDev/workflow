# ADR-123 — Two-Phase Runtime Adapter and Provisioning Boundary (2026-11-27)

**Status:** ACCEPTED ARCHITECTURE; DOCUMENTATION SYNC ONLY; IMPLEMENTATION/LOCAL VALIDATION NOT CLAIMED

## Context

The 30-entry Local AI Setup catalog contains heterogeneous upstream projects. Existing roadmaps mixed inference-driver implementation with release acquisition, installation and Desktop install integration. This made it possible to interpret “adapter implemented” as “Runtime can be installed” or to couple an inference driver to a downloader.

## Decision

 Separate native inference adapter implementation from Runtime artifact acquisition and installation. This decision governs the 30-entry Local AI Setup catalog and takes precedence over any roadmap wording that combines driver work with installation work. It does not remove or disable existing acquisition code.

## Phase I — Adapter Implementation (current implementation focus)

Implement the adapter contract and source-specific inference drivers for the 30 catalog identities in the existing `ManagedRuntimeInferenceAdapterRegistry`. This phase covers:

- Shared adapter lifecycle, runtime health/readiness, stable failure taxonomy, bounded deadlines, cancellation and cleanup.
- Explicit per-runtime format/task support, exact OS/architecture/ABI/backend compatibility, version and dependency requirements, resource constraints and source identity.
- Concrete local inference execution through a fixed native-process contract or a trusted in-process library, with source-specific validation and tests.
- Fail-closed declarations for projects that do not yet have a real inference path. A catalog identity or declared task is not an implemented adapter and must never be reported as supported.
- Compatibility with the existing llama.cpp adapter and registry APIs.

**Phase-I prohibition:** Adapter construction, registration, compatibility probing and inference dispatch must not download Runtime executables/packages, extract archives, install/update packages or dependencies, create/provision Runtime environments, write to managed installation roots, publish installed Runtime records, or activate/rollback a Runtime. Adapter code must not call acquisition/installer APIs. It may inspect the host and already-present, trusted Runtime state through the existing host/lifecycle boundary.

Phase-I tests may use controlled fake executables/libraries. A real inference smoke is valid only when a Runtime is already present on the developer host; it must not install one as part of the test. Report driver implementation, host compatibility, Runtime installation, activation, health and model readiness as independent facts.

## Phase II — Runtime Acquisition & Installation (deferred execution phase)

Implement or complete the source-specific provisioning path invoked by an explicit Install decision. It owns:

1. Exact official publisher/repository/package identity and host-specific release resolution.
2. Immutable candidate review and explicit user consent.
3. Bounded HTTPS acquisition, redirect restrictions, provenance and artifact size/digest/signature verification as required by the accepted trust model.
4. Complete dependency closure and isolated environment provisioning where required.
5. Safe staging/extraction, installation, inactive Registry publication, activation, health/capability probes, rollback and recovery.
6. Durable operation state, progress, cancellation and failure reporting through the existing managed Runtime lifecycle.

Phase II must reuse the existing UMRP/managed Runtime Registry, consent, provenance and activation boundaries. It must not create a parallel installer or weaken signed Manifest v2 or the accepted direct-upstream provenance rules. A downloaded artifact is not an installed Runtime; Installed, Active, Healthy, Model-Ready and Inference-Verified remain distinct states.

## Cross-phase invariants

- One adapter registry remains authoritative; no parallel registry.
- Adapter support and installability are independent. An adapter may be implemented while no supported install candidate exists; a Runtime may be downloadable while no inference adapter exists.
- No universal installer or generic shell-script execution is permitted. Each distribution path is source- and host-specific, allowlisted, bounded and fail-closed.
- The 30 catalog records remain unchanged identity/presentation metadata. Do not change Desktop UI, cards, labels, Install affordances or catalog data as part of this contract split.
- Not every catalog project is necessarily a standalone, locally installable inference Runtime. Framework, library, training, workflow and distributed entries require a concrete local inference path; otherwise they remain explicitly unsupported/deferred.
- Phase II may reuse already-committed acquisition/provenance work, but that work does not change Phase I's no-install boundary and does not imply operational installation support.


## Consequences

Adapter implementation and Runtime provisioning are independently deliverable and independently testable. Existing download/review/provenance code remains intact but is Phase II scope. No UI or catalog change is authorized by this decision.

## Status

Accepted as the governing phase boundary. This ADR records an architecture/documentation decision only; no code implementation or local validation is claimed.


**Decision:** Separate native inference adapter implementation from Runtime artifact acquisition and installation. This decision governs the 30-entry Local AI Setup catalog and takes precedence over any roadmap wording that combines driver work with installation work. It does not remove or disable existing acquisition code.

## Phase I — Adapter Implementation (current implementation focus)

Implement the adapter contract and source-specific inference drivers for the 30 catalog identities in the existing `ManagedRuntimeInferenceAdapterRegistry`. This phase covers:

- Shared adapter lifecycle, runtime health/readiness, stable failure taxonomy, bounded deadlines, cancellation and cleanup.
- Explicit per-runtime format/task support, exact OS/architecture/ABI/backend compatibility, version and dependency requirements, resource constraints and source identity.
- Concrete local inference execution through a fixed native-process contract or a trusted in-process library, with source-specific validation and tests.
- Fail-closed declarations for projects that do not yet have a real inference path. A catalog identity or declared task is not an implemented adapter and must never be reported as supported.
- Compatibility with the existing llama.cpp adapter and registry APIs.

**Phase-I prohibition:** Adapter construction, registration, compatibility probing and inference dispatch must not download Runtime executables/packages, extract archives, install/update packages or dependencies, create/provision Runtime environments, write to managed installation roots, publish installed Runtime records, or activate/rollback a Runtime. Adapter code must not call acquisition/installer APIs. It may inspect the host and already-present, trusted Runtime state through the existing host/lifecycle boundary.

Phase-I tests may use controlled fake executables/libraries. A real inference smoke is valid only when a Runtime is already present on the developer host; it must not install one as part of the test. Report driver implementation, host compatibility, Runtime installation, activation, health and model readiness as independent facts.

## Phase II — Runtime Acquisition & Installation (deferred execution phase)

Implement or complete the source-specific provisioning path invoked by an explicit Install decision. It owns:

1. Exact official publisher/repository/package identity and host-specific release resolution.
2. Immutable candidate review and explicit user consent.
3. Bounded HTTPS acquisition, redirect restrictions, provenance and artifact size/digest/signature verification as required by the accepted trust model.
4. Complete dependency closure and isolated environment provisioning where required.
5. Safe staging/extraction, installation, inactive Registry publication, activation, health/capability probes, rollback and recovery.
6. Durable operation state, progress, cancellation and failure reporting through the existing managed Runtime lifecycle.

Phase II must reuse the existing UMRP/managed Runtime Registry, consent, provenance and activation boundaries. It must not create a parallel installer or weaken signed Manifest v2 or the accepted direct-upstream provenance rules. A downloaded artifact is not an installed Runtime; Installed, Active, Healthy, Model-Ready and Inference-Verified remain distinct states.

## Cross-phase invariants

- One adapter registry remains authoritative; no parallel registry.
- Adapter support and installability are independent. An adapter may be implemented while no supported install candidate exists; a Runtime may be downloadable while no inference adapter exists.
- No universal installer or generic shell-script execution is permitted. Each distribution path is source- and host-specific, allowlisted, bounded and fail-closed.
- The 30 catalog records remain unchanged identity/presentation metadata. Do not change Desktop UI, cards, labels, Install affordances or catalog data as part of this contract split.
- Not every catalog project is necessarily a standalone, locally installable inference Runtime. Framework, library, training, workflow and distributed entries require a concrete local inference path; otherwise they remain explicitly unsupported/deferred.
- Phase II may reuse already-committed acquisition/provenance work, but that work does not change Phase I's no-install boundary and does not imply operational installation support.

## Acceptance gates

**Phase I:** each identity is classified; concrete adapters have explicit supported task/format and exact host matrix; unsupported entries fail closed; lifecycle/deadline/cancellation/error behavior is tested; llama.cpp compatibility is preserved; no acquisition or installation side effect occurs.

**Phase II:** each supported distribution has a reviewed immutable source candidate, consent, verified artifact and dependency closure, managed installation, Registry/activation/rollback integration, bounded health/capability checks and host-local operational evidence. No universal claim is made for unsupported targets.

**Status:** Architecture boundary approved. Phase I is the active implementation focus. Phase II is deferred as a separate delivery phase; existing acquisition code is retained and classified under Phase II. This documentation change does not claim that all 30 adapters, all installers, or any new operational acceptance have been completed.

---


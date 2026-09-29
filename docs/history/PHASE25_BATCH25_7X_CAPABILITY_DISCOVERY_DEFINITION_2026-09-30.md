# Phase 25.7.x — Evidence-Based Provider Capability Discovery & Routing Readiness

**Date:** 2026-09-30  
**Parent acceptance batch:** Phase 25.7 — Real Desktop E2E & Product Acceptance  
**Branch:** `phase25-reconciliation-2026-09-29`  
**Status:** DEFINED — IMPLEMENTATION NOT STARTED

## 1. Purpose

Batch 25.7.x is a bounded prerequisite slice for the real Desktop acceptance of Batch 25.7.

The current production composition already contains Provider Intelligence and TaskRouter contracts, but capability evidence is not yet discovered/persisted and production routing currently derives its runtime profile directly from `ProviderDefinition.capabilities`. A newly registered provider can therefore be connected and authenticated while remaining non-routable when no capabilities are declared.

This batch closes that composition gap without introducing a new router, scheduler, executor, verifier, recovery engine or Workspace mutation authority.

## 2. Canonical Boundary

```
Provider Registration
        ↓
Capability Discovery Boundary
        ├── provider-native metadata / self-description
        ├── trusted official provider metadata
        └── bounded controlled runtime probe
        ↓
CapabilityEvidence
        ↓
CapabilityProfileBuilder
        ↓
Persisted Capability Evidence / Profile
        ↓
Existing TaskRouter
        ↓
Existing ProjectExecutionLoop
```

The boundary ends at routing readiness. It does not execute a Project and does not mutate Workspace.

## 3. Architectural Rules

### 3.1 No manual capability requirement

Users MUST NOT be required to know or manually enter Provider capabilities merely to make a registered Provider routable.

Existing `ProviderDefinition.capabilities` may remain as declarative metadata/legacy input, but it MUST NOT be treated as an unconditional source of truth when stronger discovered evidence is available.

### 3.2 Evidence is provenance-bearing

Every discovered capability signal MUST carry:

- provider identity;
- capability identity;
- evidence source;
- confidence;
- observation timestamp;
- stable evidence identifier;
- source/probe metadata sufficient for audit without storing secrets.

Provider self-description is evidence, not truth.

### 3.3 Discovery sources

The discovery boundary MAY consume only bounded sources:

1. provider-native metadata/self-description;
2. a trusted official-provider metadata adapter;
3. a controlled runtime probe through the existing Provider boundary.

Arbitrary third-party websites MUST NOT become capability truth.

Official-source resolution MUST validate provider identity/domain and remain credential-free.

### 3.4 Controlled probe

A probe MUST be:

- capability-scoped;
- bounded in time and resource use;
- executed only through the existing Provider runtime/bridge boundary;
- free of Workspace mutation;
- free of credential extraction;
- represented as evidence rather than an authoritative assertion.

Probe failure MUST NOT invent capabilities.

### 3.5 Capability versus performance

Discovery MUST keep these dimensions separate:

- capability;
- specialization confidence;
- modality;
- context capacity;
- reliability;
- latency.

Performance observations MUST come from evidence; they MUST NOT be inferred from provider name, endpoint or model branding.

### 3.6 Conflict handling

Conflicting metadata, official-source and probe evidence MUST remain source-tagged and be resolved deterministically through the existing capability-profile machinery.

No ad-hoc provider-specific precedence or hard-coded capability mapping may be introduced.

Existing `CapabilityProfileBuilder` source weights remain the canonical baseline unless a separately documented contract change is required.

### 3.7 Fail closed

A provider with no trusted capability evidence MUST NOT become eligible for a capability-constrained Task.

Stale, invalid, malformed or contradictory evidence MUST NOT silently create eligibility.

The system MUST distinguish:

- discovered and routable;
- discovered but insufficient/uncertain;
- unknown/not routable.

### 3.8 Persistence

Capability evidence/profile state MUST survive application restart.

Persisted state MUST preserve provenance and timestamps and MUST reject malformed or cross-provider evidence.

### 3.9 Production composition

Production Project routing MUST consume the discovered `CapabilityProfile` path rather than fabricating a profile directly from `ProviderDefinition.capabilities`.

The existing `TaskRouter`, health/quota signals and `ProjectExecutionLoop` remain authoritative.

## 4. Scope

Implementation includes:

- canonical discovery request/result contracts;
- provider-native metadata/self-description adapter boundary;
- trusted official-source adapter boundary;
- bounded controlled-probe contract;
- evidence validation and provenance;
- deterministic evidence-to-profile composition;
- persistence/reload;
- registration-to-discovery lifecycle integration;
- production routing integration;
- focused regression coverage.

## 5. Non-Goals

This batch MUST NOT:

- add a new scheduler;
- add a new router;
- add a new executor;
- add a new ProjectExecutionLoop;
- add a new verifier/recovery/reconciliation engine;
- allow Provider direct Workspace mutation;
- scrape arbitrary websites;
- send credentials to discovery services;
- hard-code vendor capability maps as runtime truth;
- require manual capability entry in Desktop;
- claim successful Desktop E2E acceptance.

## 6. Acceptance Criteria

- **AC-1:** Provider registration can enter a bounded capability-discovery lifecycle.
- **AC-2:** Provider-native metadata/self-description is normalized into evidence.
- **AC-3:** Trusted official-source evidence has explicit identity/trust validation and no credential flow.
- **AC-4:** Controlled probes are bounded, provider-boundary-only and non-mutating.
- **AC-5:** Evidence has provider/capability/source/confidence/timestamp/evidence identity.
- **AC-6:** Conflicting evidence produces deterministic, auditable profile state.
- **AC-7:** Evidence/profile persists and reloads across a fresh runtime instance.
- **AC-8:** Production routing consumes the discovered profile.
- **AC-9:** No capability is invented for an unknown provider.
- **AC-10:** Unknown/no-trusted-evidence providers fail closed for capability-constrained routing.
- **AC-11:** Provider isolation and the existing Action mutation boundary remain unchanged.
- **AC-12:** Existing provider-routing, health/quota and ProjectExecutionLoop regressions remain green.
- **AC-13:** The connected `openai` runtime can only become routable after producing valid evidence; authentication alone is insufficient.
- **AC-14:** No Phase 25.7 Desktop acceptance criterion is marked complete by this batch alone.

## 7. Required Validation Evidence

Developer-machine validation is authoritative and MUST include:

- focused discovery/evidence/profile tests;
- persistence/restart tests;
- production routing tests;
- provider isolation regressions;
- `python -m compileall agent tests`;
- `git diff --check`;
- `git diff main...HEAD --check`;
- clean working-tree verification.

The validation record MUST distinguish newly executed commands from historical evidence.

## 8. Completion Rule

Batch 25.7.x closes only after the above validation passes and the implementation/documentation are committed with the real commit SHA.

After closure, Batch 25.7 may proceed to the real Desktop E2E acceptance. Phase 25 remains OPEN until Batch 25.7 itself is accepted.

**Phase 26 remains undefined until Phase 25 is fully closed.**

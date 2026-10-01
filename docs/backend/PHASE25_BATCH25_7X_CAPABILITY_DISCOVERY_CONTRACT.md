# Phase 25.7.x — Provider Capability Discovery Contract

## 1. Contract Boundary

This contract defines the deterministic boundary between Provider registration and capability-aware routing.

```
ProviderDefinition
  → CapabilityDiscovery
  → CapabilityEvidence[]
  → CapabilityProfile
  → TaskRouter
```

No component in this contract may mutate Workspace or execute a Project Task.

## 2. Discovery Request

A discovery request MUST identify:

- provider_id;
- provider definition/runtime identity;
- discovery attempt identifier;
- requested discovery sources;
- bounded timeout/resource policy.

Credentials, cookies, tokens and secret values MUST NOT be serialized into the discovery contract.

## 3. Evidence

Each `CapabilityEvidence` MUST preserve:

| Field | Requirement |
|---|---|
| provider_id | exact registered Provider identity |
| capability | normalized non-empty capability identifier |
| source | METADATA / PROBE / TASK_OUTCOME / VERIFICATION / HISTORY |
| confidence | bounded deterministic value |
| observed_at | observation timestamp |
| evidence_id | stable unique evidence identity |
| provenance | source-specific non-secret metadata |

Discovery adapters may produce METADATA or PROBE evidence. TASK_OUTCOME, VERIFICATION and HISTORY remain downstream evidence sources and MUST continue to use their existing semantics.

## 4. Source Trust

### Provider-native metadata

Provider-native self-description is untrusted external input. It MUST be schema-validated and retained with its source provenance.

### Trusted official metadata

Official-source evidence MUST come through a bounded adapter whose configured identity/domain is explicitly associated with the Provider definition.

The adapter MUST:

- avoid credential submission;
- reject unexpected identity/domain;
- return normalized evidence only;
- avoid arbitrary crawling/scraping;
- expose source provenance.

### Controlled probe

A probe MUST run through the existing Provider runtime/bridge boundary.

It MUST:

- have a finite timeout;
- have bounded input/output;
- request only capability-relevant behavior;
- produce evidence rather than execute Workspace actions;
- preserve the Provider identity.

## 5. Profile Construction

The existing `CapabilityProfileBuilder` remains the canonical profile-construction authority.

Discovery MUST feed evidence into that authority rather than implementing a second scoring system.

Existing source weights remain the baseline:

- METADATA: 0.50
- PROBE: 0.80
- TASK_OUTCOME: 1.00
- VERIFICATION: 1.20
- HISTORY: 0.70

Capabilities remain subject to the existing profile threshold and validation rules.

## 6. Conflict Resolution

Conflicting observations MUST NOT be flattened into an undocumented boolean.

The resulting profile MUST preserve the fact that evidence was conflicting and expose the deterministic profile result through the existing profile fields/provenance.

No provider-specific exception or vendor mapping is permitted.

## 7. Routing Readiness

A Provider is routing-eligible for a capability-constrained Task only when:

1. the Provider is enabled/available under existing routing rules;
2. a valid CapabilityProfile exists;
3. the required capability is present in that profile;
4. any required modality is present;
5. specialization confidence is greater than zero under the existing router rules;
6. health/quota/availability constraints permit assignment.

A Provider with no trusted/discovered profile MUST fail closed.

## 8. Persistence

Persisted evidence/profile records MUST:

- retain Provider identity;
- preserve evidence provenance;
- preserve observation timestamps;
- validate schema/version;
- reject malformed or cross-provider records;
- reload deterministically into the routing path.

Persistence MUST NOT persist credentials or secret values.

## 9. Lifecycle

The intended lifecycle is:

```
Register / Update / Enable
        ↓
Materialize durable CapabilityProfile record
        ↓
Profile-aware bounded discovery (non-blocking CRUD path)
        ↓
Runtime-ready/authenticated lifecycle re-triggers only when profile is missing/empty
        ↓
Collect zero-or-more evidence
        ↓
Build / persist profile
        ↓
Expose routing readiness
```

A failed discovery attempt MUST leave the Provider in an explicitly non-ready/unknown capability state rather than inventing capabilities. A transient empty retry MUST NOT erase a previously valid non-empty persisted profile. A non-empty durable profile is the idempotency boundary: application restart/runtime registration MUST NOT re-run discovery merely because the Provider WebView was restored.

## 10. Failure Semantics

| Condition | Required result |
|---|---|
| malformed provider metadata | reject evidence |
| official source identity mismatch | reject evidence |
| probe timeout | no probe capability evidence |
| probe/provider failure | no invented capability |
| no valid evidence | no capability-constrained eligibility |
| stale/invalid persisted evidence | ignored/rejected according to persistence contract |
| conflicting evidence | deterministic profile with provenance |
| credential exposure attempt | reject/fail closed |

## 11. Architectural Invariants

- Provider does not mutate Workspace.
- Provider output is untrusted.
- ActionProtocol → ActionValidator → ActionExecutor remains the only Workspace mutation path.
- TaskRouter remains the only provider-selection authority.
- ProjectExecutionLoop remains the only Project execution authority.
- Capability discovery does not become an execution or scheduling authority.

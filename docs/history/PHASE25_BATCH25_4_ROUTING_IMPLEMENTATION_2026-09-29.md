# Phase 25.4 — Capability / Modality-aware Task Routing Integration — Implementation Record

## Status

**IMPLEMENTED — LOCAL VALIDATION PENDING**

- Issue: #269
- Branch: `phase25-batch25-4-capability-modality-routing`
- Base: `main` at `d29f32d6b0f671bdc332f034736a8db10323d67f`

## Repository Audit Finding

The repository already contains the canonical routing authorities established by earlier phases:

- `TaskRouter` performs deterministic capability/modality/health/quota/availability filtering and ranking.
- `ProviderRoutingCoordinator` creates only bounded provider-session state from the router decision.
- `ProviderHealthTracker` and `ProviderQuotaTracker` own availability/cooldown inputs.
- `ProjectTaskRoutingRequirements` preserves exact TaskGraph-scoped routing requirements.
- `ProjectTaskCapabilityRoutingBoundary` delegates Project task routing to the existing provider routing authority.

The missing Phase 25 composition seam was the direct handoff from a validated generic provider-backed Project plan to that existing routing boundary.

## Implementation

Added:

- `backend/agent/domain/generic_project_task_routing.py`
  - accepts `ValidatedProviderProjectPlan`;
  - validates Project/Workspace/Plan/TaskGraph routing and executable-operation identity;
  - delegates to the existing `ProjectTaskCapabilityRoutingBoundary`;
  - introduces no provider-specific heuristic;
  - performs no Task execution;
  - performs no Workspace mutation;
  - creates no scheduler, executor or second routing authority.

Added focused tests:

- `backend/tests/test_generic_project_task_routing.py`

Coverage includes:

- capability + modality matching;
- rate-limit compatible failover;
- quota exhaustion and modality mismatch exclusion;
- deterministic assignment and auditable candidate/session evidence;
- Task identity fail-closed behavior.

## Architectural Boundary

```
ValidatedProviderProjectPlan
        ↓
GenericProjectTaskRoutingBoundary
        ↓
Existing ProjectTaskCapabilityRoutingBoundary
        ↓
Existing ProviderRoutingCoordinator
        ↓
Existing TaskRouter + Provider Intelligence
        ↓
Provider assignment/session evidence
```

No execution or Workspace mutation occurs at this boundary.

## Validation

Developer-machine validation is **pending**. No local PASS is claimed by this record yet.

Required commands are defined by:

`docs/history/PHASE25_BATCH25_4_ROUTING_DEFINITION_2026-09-29.md`

The batch may be closed only after the user supplies successful focused/regression validation, compileall, diff checks and clean-tree evidence.

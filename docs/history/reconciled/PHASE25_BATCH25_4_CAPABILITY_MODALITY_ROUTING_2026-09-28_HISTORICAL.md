> Historical evidence preserved from `phase25-generic-autonomous-project-orchestration`. This artifact is retained for auditability and does not override the current R1 contracts or implementation.

# Phase 25 Batch 25.4 — Capability / Modality-aware Task Routing Integration

**Date:** 2026-09-28

**Status:** CLOSED — PASS

## Objective

Connect the generic Phase 25 provider-backed TaskGraph to the existing capability/modality-aware provider routing authority without creating a second router, scheduler, executor, or provider execution authority.

## Existing Authorities Reused

- `agent.providers.routing.TaskRouter`
- `agent.providers.orchestration.ProviderRoutingCoordinator`
- `agent.providers.intelligence.CapabilityProfile`
- `agent.providers.health.ProviderHealthTracker`
- `agent.providers.quota.ProviderQuotaTracker`
- `agent.domain.project_task_routing.ProjectTaskCapabilityRoutingBoundary`

## Integration Boundary

`ValidatedGenericProjectPlan → Generic Task Routing Requirements → ProjectTaskCapabilityRoutingBoundary → ProviderRoutingCoordinator → TaskRouter`

The generic adapter is responsible only for translating validated provider-plan task metadata into the existing routing contract and preserving task/project/plan identity. It must not execute a Task, mutate Workspace state, select providers outside `TaskRouter`, or implement a second failover mechanism.

## Contract

For every executable generic planned Task:

1. `capabilities` MUST become `TaskRoutingRequirements.required_capabilities`.
2. `modality` MUST be preserved exactly when present.
3. task identity MUST match the canonical `ProjectExecutionModel.task_graph`.
4. every Task in the canonical TaskGraph MUST have exactly one routing requirement.
5. provider eligibility MUST remain delegated to existing health/quota/capability checks.
6. bounded failover MUST remain delegated to existing `ProviderRuntimeCoordinator` / orchestration authority.
7. no Workspace or Task execution side effect may occur during routing.

## Acceptance

- capability mismatch prevents provider selection;
- modality mismatch prevents provider selection;
- unavailable/rate-limited/exhausted providers are excluded by existing health/quota authorities;
- a compatible provider remains selectable when another candidate is excluded;
- routing evidence remains explicit and task/provider identity-bound;
- no duplicate Task execution authority is introduced;
- generic routing remains domain-neutral.

## Validation Gate

Focused Batch 25.4 tests MUST pass before closure, followed by:

```text
python -m compileall agent tests
git diff --check
git diff main...HEAD --check
```

The batch remains OPEN until local evidence is supplied and documentation is synchronized with the actual validated commit.


## Closure — 2026-09-28

Batch 25.4 is closed after developer-machine focused and relevant routing regression validation.

### Validated implementation

- Generic adapter: `backend/agent/domain/generic_project_task_routing.py`.
- Focused tests: `backend/tests/test_generic_project_task_routing.py`.
- Validated implementation head: `fe63f687f5d6fb270d8accdce9cf8443f464cd72`.
- The final test correction only fixed the modality-mismatch fixture so that no provider advertised the required `image` modality; production routing code was unchanged by that correction.

### Local validation evidence

Focused Batch 25.4:
- **5/5 tests PASS** — `python -m unittest tests.test_generic_project_task_routing`.

Relevant routing regression:
- **39/39 tests PASS** across:
  - `tests.test_generic_project_task_routing`
  - `tests.test_project_task_routing`
  - `tests.test_provider_routing`
  - `tests.test_provider_routing_integration`
  - `tests.test_provider_intelligence_health_quota`

Repository validation:
- `python -m compileall agent tests` — **PASS**.
- `git diff --check` — **PASS**.
- `git diff main...HEAD --check` — **PASS**.
- `git status --short` contained only the previously known unrelated developer/runtime changes; none were modified, reset, stashed or committed by Batch 25.4.

### Acceptance conclusion

The evidence proves that generic Task capability/modality metadata is translated into the existing Project routing contract while provider selection remains delegated to the existing routing authorities. Capability mismatch, modality mismatch and provider health/quota constraints remain fail-closed through the existing routing stack. No second scheduler, Task executor, provider failover authority or Workspace mutation authority was introduced.

**Status: PASS — Batch 25.4 CLOSED.**

**Next: Batch 25.5 — Generic Project Execution Composition.**

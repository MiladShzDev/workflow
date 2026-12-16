# Software Factory Application Preparation-to-Invocation Contract

## Purpose

This boundary composes the canonical Batch 28 evidence-preparation boundary with the existing Batch 27 application invocation adapter.

## Canonical flow

```text
Mission / Project / ProjectPlan / TaskGraph evidence
    → SoftwareFactoryApplicationPreparationBoundary
    → SoftwareFactoryApplicationUseCaseInput
    → SoftwareFactoryApplicationInvocationAdapter
    → existing application invocation chain
```

## Contract

`run(...)` must:

1. Invoke preparation exactly once.
2. Propagate preparation failures without invoking the adapter.
3. Require a `SoftwareFactoryApplicationUseCaseInput` result from preparation.
4. Pass the exact prepared object to the invocation adapter unchanged.
5. Return the adapter result unchanged.
6. Propagate invocation failures unchanged.

The boundary performs composition only. It does not interpret raw task text, execute tasks, mutate workspaces, route providers, create planners, or introduce new persistence, scheduling, retry, failover, verification, diagnosis, recovery, artifact, completion, HTTP, or desktop authority.

## API

```python
async def run(
    *,
    run_id_prefix: str,
    mission: Mission,
    project: Project,
    project_plan: ProjectPlan,
    task_inputs: Mapping[str, Mapping[str, object]],
) -> SoftwareFactoryApplicationResult
```

The existing legacy `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged.

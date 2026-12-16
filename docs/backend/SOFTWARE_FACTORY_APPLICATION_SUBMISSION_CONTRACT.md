# Software Factory Application Submission Contract

## Purpose

Batch 30 exposes the existing Batch 29 preparation-to-invocation composition as one bounded application-facing submission consumer.

## Canonical flow

```text
Mission / Project / ProjectPlan / TaskGraph evidence
    → SoftwareFactoryApplicationSubmissionBoundary.submit(...)
    → SoftwareFactoryApplicationPreparationInvocationBoundary
    → SoftwareFactoryApplicationPreparationBoundary
    → SoftwareFactoryApplicationUseCaseInput
    → existing application invocation chain
    → SoftwareFactoryApplicationResult
```

## Contract

`submit(...)` must:

1. Delegate exactly once to the existing preparation-to-invocation boundary.
2. Preserve the exact Mission, Project and ProjectPlan evidence identities supplied by the caller.
3. Pass the complete TaskGraph-keyed task inputs unchanged to the existing preparation-to-invocation boundary.
4. Return the exact `SoftwareFactoryApplicationResult` object produced by that boundary.
5. Propagate dependency failures unchanged.

The submission boundary is a consumer/composition seam only. It does not validate or reinterpret raw task text, execute tasks, mutate workspaces, route providers, create planners, or introduce new persistence, scheduling, retry, failover, verification, diagnosis, recovery, artifact, completion, HTTP, or desktop authority.

## API

```python
async def submit(
    *,
    run_id_prefix: str,
    mission: Mission,
    project: Project,
    project_plan: ProjectPlan,
    task_inputs: Mapping[str, Mapping[str, object]],
) -> SoftwareFactoryApplicationResult
```

The existing legacy `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged.

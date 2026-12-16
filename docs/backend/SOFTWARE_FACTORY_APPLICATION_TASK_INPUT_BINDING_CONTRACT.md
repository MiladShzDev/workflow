# Software Factory Application Task Input Binding Contract

## Purpose

Batch 31 closes the application-to-runtime input binding gap by providing one bounded boundary that derives canonical per-task application inputs from an already-admitted ProjectPlan.task_graph.

## Canonical flow

Mission / Project / ProjectPlan / TaskGraph
    → SoftwareFactoryApplicationTaskInputBindingBoundary
    → task-id keyed runtime inputs
    → SoftwareFactoryApplicationSubmissionBoundary.submit_project(...)
    → existing preparation/invocation chain
    → SoftwareFactoryRuntimeBoundary
    → Project E2E composition

## Contract

SoftwareFactoryApplicationTaskInputBindingBoundary.bind(...) must:

1. Consume only an existing ProjectPlan and a caller-supplied task input factory.
2. Validate that the supplied Mission, Project and ProjectPlan are the exact admitted identities, and that the ProjectPlan references those same Mission and Project objects.
3. Traverse the admitted TaskGraph in deterministic topological order.
4. Invoke the factory exactly once for each admitted task.
5. Reject unknown or non-mapping factory output.
6. Reject identity substitution when supplied inputs reference task, mission, project, or project_plan.
7. Return exactly one mapping entry for every admitted TaskGraph task id.
8. Perform no provider routing, Action execution, process execution, verification, recovery, artifact registration, completion, persistence, scheduling, or Workspace mutation.

SoftwareFactoryApplicationSubmissionBoundary.submit_project(...) must:

1. Bind the TaskGraph inputs through the canonical binding boundary.
2. Delegate exactly once to the existing submit(...) path.
3. Preserve Mission / Project / ProjectPlan identity.
4. Preserve the exact bound input mappings.
5. Return the existing SoftwareFactoryApplicationResult unchanged.

## Determinism and safety

The binding boundary uses TaskGraph.topological_order() and does not introduce parallelism, retries, mutation, or TaskGraph growth. It does not interpret raw natural-language task content.

The existing preparation boundary remains responsible for validating that the final task-input key set exactly matches the admitted TaskGraph.

## Non-goals

- new planner or ProjectPlan builder;
- new TaskGraph scheduler;
- provider selection or provider execution;
- Action or process execution;
- verification, diagnosis, recovery, artifact or completion authority;
- HTTP or Desktop integration;
- persistence or Workspace mutation.

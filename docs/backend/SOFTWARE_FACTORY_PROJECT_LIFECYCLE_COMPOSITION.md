# Phase 18 — Project Lifecycle Composition Contract

## Scope

This batch composes the completed canonical Action execution boundary into one bounded Phase 16 project lifecycle operation.

Canonical composition:

```
SoftwareFactoryActionExecutionResult
        ↓
ProjectLifecycleState (READY)
        ↓
ProjectLifecycleComposer
        ↓
ProjectLifecycleExecutor
        ↓
canonical ActionExecutor → ProcessManager
        ↓
ProjectLifecycleOperation result
        ↓
SoftwareFactoryRun.PROJECT_LIFECYCLE evidence
```

## Authority

The batch does not create a new project execution authority.

- `ProjectLifecycleComposer` remains the Phase 16 composition authority.
- `ProjectLifecycleExecutor` remains responsible for one bounded BUILD/TEST/LINT/FORMAT operation.
- `ActionExecutor` remains the canonical Action execution authority.
- `ProcessManager` remains the process execution authority.
- `SoftwareFactoryProjectLifecycleBoundary` only translates the existing operation result into the immutable Phase 18 run envelope.

## Preconditions

A lifecycle operation may start only when:

1. the input is a `SoftwareFactoryActionExecutionResult`;
2. the Action execution task matches the supplied Task;
3. the run is not terminal;
4. the latest Phase 18 stage is successful `ACTION_EXECUTION`;
5. the lifecycle identity matches the Task/Project;
6. the lifecycle workspace identity matches the Project workspace;
7. the lifecycle state is `READY`;
8. the requested operation is an existing `ProjectLifecycleOperation`.

## Semantics

Exactly one existing project lifecycle operation is delegated to `ProjectLifecycleComposer.execute(...)`.

A successful operation appends `SoftwareFactoryStage.PROJECT_LIFECYCLE` with `success=True`.

A failed operation appends the same stage with terminal `FAILED` evidence. No later Phase 18 stage may follow that terminal result.

The boundary does not itself execute shell commands, mutate Workspace paths, or update lifecycle persistence.

## Non-goals

This batch does not introduce:

- a scheduler;
- a new process executor;
- a second Action execution authority;
- provider selection or retry/failover;
- verification execution;
- recovery/replan loops;
- artifact persistence;
- TaskGraph/ProjectPlan mutation;
- direct Workspace/filesystem mutation.

## Acceptance direction

The batch is accepted only after developer-local validation demonstrates:

- successful Action execution can advance into one real lifecycle operation boundary;
- failed lifecycle operations become terminal Phase 18 evidence;
- failed Action execution cannot advance;
- non-READY lifecycle state is rejected;
- full backend regression, compileall and git diff checks remain clean.

The next Phase 18 boundary must be selected from fresh repository/code/contract inspection after this batch is locally validated.

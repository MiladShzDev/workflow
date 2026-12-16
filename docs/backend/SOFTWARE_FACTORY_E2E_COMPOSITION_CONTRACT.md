# Software Factory E2E Composition Contract

## Purpose

Define the smallest bounded Phase 18 Batch 12 composition boundary that connects the existing per-task Software Factory stage boundaries without introducing a new scheduler, executor, retry loop, persistence authority, or Workspace authority.

## Current Gap

The repository contains bounded composition boundaries for bootstrap, routing, provider execution, canonical Action execution, project lifecycle, verification, diagnosis, recovery, artifact registration, and completion. There is no single bounded composition contract proving that an already-admitted task can traverse the existing boundaries as one canonical E2E slice.

## Canonical Slice

```
SoftwareFactoryBootstrapResult
  → existing RoutingBoundary
  → existing ProviderExecutionBoundary
  → existing ActionExecutionBoundary
  → existing ProjectLifecycleBoundary
  → existing VerificationBoundary
  → existing Diagnosis/Recovery boundaries where applicable
  → existing ArtifactBoundary
  → existing CompletionBoundary
```

The composition is for **one Task** only.

## Authority Rule

The Batch 12 boundary is an orchestration/composition adapter only.

It MUST:
- consume existing boundary inputs and immutable result objects;
- preserve canonical stage order;
- pass identity and evidence between existing boundaries;
- reject incompatible stage/result identities before crossing downstream boundaries.

It MUST NOT:
- implement routing, provider execution, Action execution, lifecycle, verification, diagnosis, recovery, artifact registration, or completion policy;
- add scheduling, looping, retry, failover, persistence, or Workspace mutation authority.

## Recovery Semantics

Recovery is not a loop owned by Batch 12. A recoverable failed VERIFICATION may cross the existing Diagnosis and Recovery boundaries to produce recovery intent/integration evidence. Batch 12 MUST NOT automatically repeat the task or synthesize a second execution attempt. A terminal BLOCKED/FAILED/CANCELLED result stops the slice.

## Preconditions

1. Valid `SoftwareFactoryBootstrapResult`.
2. One Task belonging to its canonical TaskGraph.
3. Routing requirements matching that Task.
4. Concrete dependencies required by existing boundaries.
5. No terminal state before each downstream crossing.
6. Each downstream result extends the previous run by exactly its expected stage.

## Successful Output

```
MISSION
PROJECT
TASK_GRAPH
ROUTING
PROVIDER_EXECUTION
ACTION_EXECUTION
PROJECT_LIFECYCLE
VERIFICATION
ARTIFACT
COMPLETION
```

Diagnosis is an evidence side-path before recovery and creates no separate canonical stage.

## Recoverable Verification Output

```
... → VERIFICATION(recoverable)
    → Diagnosis evidence
    → RECOVERY
```

The composition stops there and does not automatically restart execution.

## Batch 12 Acceptance Gate

Implementation may proceed only if the real constructor/input contracts of all existing boundaries can be wired without changing production semantics, duplicating authority, introducing a hidden loop, inventing synthetic domain objects, or weakening validation.

The first implementation slice is therefore a thin composition adapter plus focused contract tests, not a new runtime.

## Explicit Non-Goals

- scheduler
- new executor
- autonomous execution loop
- retry engine
- failover engine
- persistence layer
- Workspace abstraction
- provider-specific logic
- new recovery engine
- new verification engine
- new artifact manager


## Implemented Boundary

`SoftwareFactoryE2ECompositionBoundary` is a thin asynchronous composition adapter. It accepts one already-admitted `Task`, calls the existing boundaries in canonical order, and returns immutable evidence through `SoftwareFactoryE2ECompositionResult`.

The successful path is:

`Bootstrap → Routing → Provider Execution → Action Execution → Project Lifecycle → Verification → Artifact → Completion`

The recoverable path is:

`... → Verification(recoverable) → Diagnosis → Recovery → STOP`

The adapter returns immediately after a terminal result and never invokes an earlier boundary a second time. Recovery integration may produce retry/replan intent, but this composition boundary does not execute that intent.

## Wireability Evidence

The implementation uses the real constructor/input contracts of the existing boundaries:
- `SoftwareFactoryBootstrapBoundary.bootstrap`
- `SoftwareFactoryRoutingBoundary.route_task`
- `SoftwareFactoryProviderExecutionBoundary.execute_task`
- `SoftwareFactoryActionExecutionBoundary.execute_task`
- `SoftwareFactoryProjectLifecycleBoundary.execute_operation`
- `SoftwareFactoryVerificationBoundary.verify_task`
- `SoftwareFactoryDiagnosisBoundary.diagnose_task`
- `SoftwareFactoryRecoveryBoundary.recover_task`
- `SoftwareFactoryArtifactBoundary.register_artifact`
- `SoftwareFactoryCompletionBoundary.complete`

No downstream authority was reimplemented by the adapter.

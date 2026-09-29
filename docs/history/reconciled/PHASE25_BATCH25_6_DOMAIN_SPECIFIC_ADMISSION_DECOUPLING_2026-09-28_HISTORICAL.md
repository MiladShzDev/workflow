> Historical evidence preserved from `phase25-generic-autonomous-project-orchestration`. This artifact is retained for auditability and does not override the current R1 contracts or implementation.

# Phase 25 — Batch 25.6 — Removal of Domain-specific Production Admission Dependencies

## Status

**CLOSED — PASS**

## 1. Purpose

Batch 25.6 removes domain-specific production admission/execution coupling that prevents the generic Phase 25 control-plane from remaining domain-independent.

The target is the production composition boundary, not the canonical ProjectExecutionLoop, ActionProtocol, ActionValidator/ActionExecutor, verification, recovery or revision authorities.

The generic Project path must be able to admit and execute a provider-backed Project whose TaskGraph and executable Action bindings are not recognized by Flutter, Android Studio, `counter`, or another hard-coded product/domain workflow.

## 2. Repository Inspection Findings

The current production execution composition still contains legacy domain-specific assumptions in `backend/agent/runtime/project_execution_application.py`:

- `_ProductionTaskExecutor._request_for()` maps `PROJECT_BOOTSTRAP` to `flutter create`.
- `PROJECT_VERIFICATION` maps to `flutter analyze`.
- `IDE_OPEN` maps to Android Studio.
- `APPLICATION_RUN` maps to `flutter run --device-id macos --no-resident`.
- `TEST_VERIFICATION` maps to `flutter test`.
- `_project_name()` returns the literal project name `counter`.
- `_ProductionTaskVerifier.verify()` derives a literal `counter` project root.
- `_operation_kinds()` requires exactly five tasks and assigns the canonical five-task workflow.
- `_execution_model_from_plan()` requires exactly five tasks.
- `_profiles()` currently derives provider profiles generically, but the production routing fallback in `run()` still defaults every task to `coding` / `text` when canonical routing is not supplied.

These are the primary Batch 25.6 targets.

## 3. Architectural Boundary

Batch 25.6 SHALL preserve:

```
Generic Intent
  → Provider-backed Planning
  → Generic Materialization
  → Generic Capability/Modality Routing
  → Generic Execution Composition
  → ProjectExecutionApplicationBoundary
  → ProjectExecutionLoop
  → DurableOperationExecutionBoundary
  → ActionProtocol / ActionValidator / ActionExecutor
  → Workspace
  → Existing Verification / Recovery / Revision
```

Batch 25.6 SHALL NOT introduce:

- a second scheduler;
- a second Project execution loop;
- a second Task executor authority;
- a second Workspace mutation boundary;
- a second verification engine;
- a second recovery/revision authority;
- provider filesystem access.

## 4. Decoupling Contract

### C25.6.1 — Generic Operation Admission

Production execution SHALL accept canonical `ProjectExecutableOperationBinding` values for generic Tasks without requiring a fixed number of Tasks or a fixed operation-kind sequence.

### C25.6.2 — No Flutter Admission Dependency

A generic Project SHALL NOT require Flutter commands, Flutter project structure, or Flutter-specific recognition to reach ProjectExecutionLoop.

### C25.6.3 — No Android Studio Admission Dependency

A generic Project SHALL NOT require Android Studio or a fixed IDE operation to reach ProjectExecutionLoop.

### C25.6.4 — No Literal Project Identity

Production generic execution SHALL derive project/workspace identity from canonical Project state and binding, not from a literal `counter` project name.

### C25.6.5 — Generic Action Execution

For `ACTION_EXECUTION`, the canonical ActionRequest carried by the operation binding SHALL be the executable input after ActionProtocol normalization. No domain-specific action resolver SHALL be required for generic execution.

### C25.6.6 — Verification Genericity

Generic Action-backed Tasks SHALL be verified from canonical task/operation evidence and Workspace evidence without assuming a Flutter project root or a fixed application lifecycle.

### C25.6.7 — Canonical Routing Preservation

When canonical routing requirements are supplied by Batch 25.4/25.5, production execution SHALL use them unchanged. A domain-specific fallback capability/modality policy SHALL NOT override generic routing.

### C25.6.8 — Explicit Legacy Adapter Boundary

Any remaining Flutter/Android Studio-specific workflow, if still required for an acceptance scenario, SHALL live behind an explicitly named domain-specific adapter/composition boundary and SHALL NOT be the generic admission path.

### C25.6.9 — Existing Execution Authority

All admitted generic operations SHALL continue through the existing `ProjectExecutionLoop` and existing durable operation execution boundary.

### C25.6.10 — Backward Compatibility

Existing domain-specific acceptance behavior may be retained only through an explicit compatibility adapter whose use is opt-in and whose assumptions cannot affect generic Project admission.

## 5. Implementation Scope

Expected primary implementation surface:

- `backend/agent/runtime/project_execution_application.py`
- targeted production composition tests
- any narrowly scoped domain-specific adapter module required to preserve legacy Flutter/Android Studio behavior
- Phase 25 protocol/architecture documentation

The implementation MUST prefer removal of hard-coded assumptions over adding conditionals to the generic path.

## 6. Acceptance Criteria

### AC-25.6.1
A generic Project with a non-five-task TaskGraph reaches execution without a canonical five-task workflow error.

### AC-25.6.2
A generic Project with only `ACTION_EXECUTION` operations executes through the existing ProjectExecutionLoop.

### AC-25.6.3
Generic execution does not invoke Flutter commands or Android Studio.

### AC-25.6.4
Generic execution does not reference or derive the literal `counter` project identity.

### AC-25.6.5
Generic ActionRequests are normalized and executed only through the canonical Action boundary.

### AC-25.6.6
Generic filesystem evidence is verified against the actual Workspace, not a fixed domain project root.

### AC-25.6.7
Canonical Batch 25.4 routing requirements are preserved without replacement by a hard-coded `coding/text` fallback.

### AC-25.6.8
Existing domain-specific behavior, if retained, is isolated behind an explicit compatibility adapter and covered by its own tests.

### AC-25.6.9
Resume/crash-recovery/revision behavior remains owned by the existing durable Project lifecycle.

### AC-25.6.10
No duplicate execution, scheduler, verification, recovery, revision or Workspace mutation authority is introduced.

### AC-25.6.11
Direct production tests and relevant regression tests pass locally.

### AC-25.6.12
Documentation, Validation Log, Changelog and Project Context are synchronized only after successful validation.

## 7. Non-goals

- Rewriting `ProjectExecutionLoop`.
- Replacing `ActionProtocol`, `ActionValidator` or `ActionExecutor`.
- Replacing verification/recovery/revision control planes.
- Implementing a new provider routing engine.
- Implementing a new generic scheduler.
- Removing valid domain-specific product integrations entirely when they can be isolated behind an explicit adapter.
- Making Flutter or Android Studio the generic architecture.

## 8. Required Validation

At minimum:

```
python -m unittest \
  tests.test_project_execution_application \
  tests.test_generic_project_execution_composition \
  tests.test_project_task_routing \
  tests.test_project_execution_loop

python -m compileall agent tests

git diff --check
git diff main...HEAD --check
```

Additional direct Batch 25.6 tests SHALL be added for every removed production assumption.

## 9. Closure Rule

Batch 25.6 is CLOSED only when:

1. all AC-25.6.1 through AC-25.6.12 have evidence;
2. local validation is PASS;
3. unrelated working-tree changes remain untouched;
4. architecture/protocol/roadmap/context/history are synchronized;
5. a real commit SHA is recorded;
6. the generic path is demonstrably independent of Flutter/Android Studio/`counter` admission assumptions.


## 10. Inspection Checkpoint

Repository/Contract Inspection completed before implementation.

Verified production seam:

`GenericProjectExecutionComposer → ProjectExecutionApplicationBoundary → ProjectExecutionLoop`.

Verified legacy coupling is concentrated in the production application composition and verifier, especially fixed operation-kind mapping, Flutter/Android Studio Action construction and the `counter` workspace assumption.

Implementation MUST remove these assumptions from the generic path rather than creating a parallel execution authority.


## 11. Implementation Checkpoint

Initial implementation completed:

- Added `backend/agent/runtime/project_execution_legacy_compatibility.py`.
- Moved Flutter / Android Studio / `counter` operation construction and legacy evidence rules behind the explicit compatibility adapter.
- Removed Flutter / Android Studio / `counter` literals from `project_execution_application.py`.
- Generic `ACTION_EXECUTION` continues to normalize and execute its canonical bound `ActionRequest` directly.
- Legacy compatibility is now explicitly injectable; the generic execution composition does not require it.
- Existing legacy tests were updated to opt into the compatibility adapter.

Local validation completed successfully on the developer machine.

Final validation evidence:

```text
python -m unittest \
  tests.test_project_execution_application \
  tests.test_generic_project_execution_composition \
  tests.test_project_task_routing \
  tests.test_project_execution_loop \
  tests.test_task_runner_project_execution_composition

python -m compileall agent tests

git diff --check
git diff main...HEAD --check
git status --short
```

Result:

- **34/34 tests PASS**
- `python -m compileall agent tests`: **PASS**
- `git diff --check`: **PASS**
- `git diff main...HEAD --check`: **PASS**
- Known unrelated working-tree changes remained untouched.
- Final implementation correction removing the remaining fixed five-task admission was committed at `ee77a416818c782ac008b37f169aa04a1f2c2a33`.


## 12. Closure Evidence — 2026-09-28

Batch 25.6 is **CLOSED — PASS**.

The final implementation removes the remaining fixed five-task execution-model admission from the generic production path by delegating `_execution_model_from_plan()` to the generic `_model_from_plan()` composition.

The generic path now requires canonical execution context (execution model, operation binding and routing requirements) and does not synthesize domain-specific operation/routing semantics. Legacy Flutter/Android Studio/`counter` behavior remains behind the explicit `LegacyProjectExecutionCompatibilityAdapter`.

Acceptance evidence:
- AC-25.6.1: generic non-five-task model construction is generic; the former fixed five-task guard was removed.
- AC-25.6.2: generic ACTION_EXECUTION composition is covered by the generic execution composition test and delegates to the existing ProjectExecutionLoop.
- AC-25.6.3: Flutter/Android Studio operation construction is isolated in the explicit legacy adapter.
- AC-25.6.4: generic verification uses the actual Project Workspace; literal `counter` identity is isolated to the legacy adapter.
- AC-25.6.5: bound ACTION_EXECUTION ActionRequest is normalized through ActionProtocol before execution.
- AC-25.6.6: generic filesystem evidence is evaluated against the actual Workspace.
- AC-25.6.7: supplied canonical routing requirements are preserved; absent canonical context fails closed unless the explicit legacy adapter is opted in.
- AC-25.6.8: retained domain-specific behavior is isolated behind `LegacyProjectExecutionCompatibilityAdapter`.
- AC-25.6.9: ProjectExecutionLoop and durable operation execution remain the execution authorities.
- AC-25.6.10: no duplicate scheduler, execution, verification, recovery, revision or Workspace mutation authority was introduced.
- AC-25.6.11: final local validation is PASS with 34/34 tests.
- AC-25.6.12: this history, roadmap, Validation Log, Changelog and Project Context are synchronized after validation.

**Validated implementation head:** `ee77a416818c782ac008b37f169aa04a1f2c2a33`.

**Next bounded batch:** Batch 25.7 — Real Desktop E2E & Product Acceptance.

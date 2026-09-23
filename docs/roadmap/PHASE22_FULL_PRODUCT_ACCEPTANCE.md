# Phase 22 — Batch 22.1 Runtime Probe & Acceptance Boundary Audit

## Status

**COMPLETED — repository/runtime audit performed against `main` after Phase 21.10 closure.**

This batch is audit-only. No production code was changed.

## Audit objective

Determine whether the Phase 21 execution architecture is actually wired into the production application/runtime path, and identify the smallest remaining production composition gap required before a real product-construction acceptance can be attempted.

## Evidence matrix

| Boundary | Repository evidence | Production wiring | Finding |
|---|---|---|---|
| FastAPI application entry | `backend/main.py` | Yes | Application exposes the canonical `/api/v1/task` route. |
| Task intake | `backend/api/task.py` → `TaskRunner.run()` | Yes | Real application requests enter `TaskRunner`. |
| Intent recognition / intelligence | `backend/agent/runtime/application_intent_integration.py` | Yes | Explicit mission/project and allowlisted Flutter + Android Studio counter workflow are admitted. |
| Mission / Project / ProjectPlan materialization | `ApplicationIntentIntegrationBoundary` | Yes | Deterministic materialization exists and is reached from the production TaskRunner path. |
| Project workspace bootstrap | `ProjectMissionInitializationBoundary` → `ProjectBootstrapIntegrator` | Yes | Production request creates the project-scoped workspace and bootstrap metadata. |
| Software Factory application boundary | `backend/agent/runtime/software_factory_application*.py` | Composed in `AgentContainer` | **Not invoked by `TaskRunner` after project initialization.** |
| ProjectExecutionModel / ProjectExecutionState | `backend/agent/domain/project_execution_*.py` | Test/composition boundary | **No production TaskRunner/API handoff was found.** |
| ProjectExecutionLoop | `backend/agent/domain/project_execution_loop.py` | Test-driven / injectable | **No production composition root invocation was found.** |
| Task → Executable Operation | `project_executable_operation.py` | Available | Binding contract exists, but production request path does not materialize/use it. |
| Capability routing | `project_task_routing.py` / provider routing contracts | Available | Routing boundary exists, but Phase 22 production path does not invoke the ProjectExecutionLoop with it. |
| Canonical Action execution | `ActionExecutor`, `ActionValidator`, `ActionRegistry` | Yes for ordinary task path | Available as a real authority; Phase 21.10 proves it in an injected acceptance composition. |
| Real process execution | `ProcessAction` → `ProcessManager` | Yes | Whitelisted `flutter` / `dart` processes execute with `shell=False`, bounded timeout/output, workspace containment and cancellation. |
| Project lifecycle build/test/lint/format | `ProjectLifecycleExecutor` | Available | Real `flutter build`, `flutter test`, `flutter analyze`, and `dart format` operations exist. |
| Project creation | `ProjectExecutableOperationKind.PROJECT_BOOTSTRAP` | Not implemented as a corresponding production executable operation | **Gap.** Workspace creation exists, but Flutter project materialization is not an executable project operation. |
| IDE open | `ProjectExecutableOperationKind.IDE_OPEN` | Computer Use capability exists | **No production ProjectExecutionLoop binding/execution was found.** |
| Application run | `ProjectExecutableOperationKind.APPLICATION_RUN` | Process/Computer Use primitives exist | **No corresponding ProjectLifecycleExecutor operation or production ProjectExecutionLoop path was found.** |
| Verification | `VerificationEngine`, recovery/verification loop, project E2E composition | Available | **Production project request does not reach project verification.** |
| Recovery / Replan | `ProjectExecutionLoop` + recovery boundaries | Available in composed loop | **Not reachable from the production project request path.** |
| Persistent project execution state | `ProjectExecutionStateStore` | Available | **Not created/advanced by `TaskRunner.run()` project path.** |
| Terminal product completion | Project/Mission completion admission/finalization | Available in Software Factory composition | **Not reachable from the production project request path.** |
| Desktop → Backend | Flutter desktop task flow targets backend task API | Existing application path | **Not independently accepted for autonomous product construction in this batch.** |

## Critical production gap

The current production path is:

`/api/v1/task` → `TaskRunner` → Intent/Intelligence → Mission/Project/ProjectPlan → `ProjectMissionInitializationBoundary` → Project Workspace + bootstrap metadata → **returns `project_initialized` / execution pending**

The composed Software Factory path exists in `AgentContainer`, but it is not the next production step from `TaskRunner`.

Therefore Phase 21.10's acceptance is correctly classified as **composition acceptance**, not full production product acceptance: it proves canonical execution can mutate and verify a real temporary workspace when execution and verification boundaries are injected, but it does not prove the real application entry point drives those boundaries.

## Secondary execution gap

The supported Phase 20 project workflow is explicitly:

- Flutter
- Android Studio
- counter project
- create
- open IDE
- run application

The repository contains typed operation kinds for bootstrap, IDE open and application run, but the concrete `ProjectLifecycleExecutor` currently maps only:

- `BUILD` → `flutter build`
- `TEST` → `flutter test`
- `LINT` → `flutter analyze`
- `FORMAT` → `dart format`

This means Phase 22 cannot honestly accept the existing supported workflow merely by calling the current lifecycle executor. A bounded production composition must first define how the admitted project task graph maps to real executable operations, including project creation and application run, while preserving the existing Action/Workspace/Computer Use security boundaries.

## Batch 22.1 decision

No production implementation is added in this audit batch.

The smallest next implementation boundary is **Batch 22.2 — Production Composition Gap Closure**:

1. connect the admitted production project request to the canonical Software Factory / ProjectExecutionLoop composition;
2. materialize deterministic ProjectExecutionModel + executable-operation binding + routing requirements from the admitted project plan;
3. provide production execution/verifier adapters using existing authorities rather than test doubles;
4. add the minimum real executable operations needed by the supported project workflow;
5. preserve fail-closed behavior and persistent execution evidence.

Only after 22.2 is complete should Batch 22.3 attempt real product construction/build/run acceptance.

## Repository evidence reviewed

- `backend/main.py`
- `backend/api/task.py`
- `backend/core/agent_container.py`
- `backend/agent/task_runner.py`
- `backend/agent/runtime/application_intent_integration.py`
- `backend/agent/runtime/software_factory_application.py`
- `backend/agent/runtime/software_factory_application_submission.py`
- `backend/agent/runtime/software_factory_runtime.py`
- `backend/agent/domain/project_workflow_intent.py`
- `backend/agent/domain/project_executable_operation.py`
- `backend/agent/domain/project_execution_loop.py`
- `backend/agent/project/project_mission_initialization.py`
- `backend/agent/project/project_bootstrap_integrator.py`
- `backend/agent/project/project_lifecycle_executor.py`
- `backend/agent/actions/process.py`
- `backend/agent/process_manager.py`
- `backend/tests/test_phase21_real_product_construction_acceptance.py`
- `docs/roadmap/PHASE21_AUTONOMOUS_PROJECT_EXECUTION.md`
- `MYAGENT_PROJECT_RULES.md`

## Validation

Repository inspection completed against the current `main` state. No local test command was claimed or substituted for this audit; local runtime validation remains a developer-machine responsibility for implementation batches.

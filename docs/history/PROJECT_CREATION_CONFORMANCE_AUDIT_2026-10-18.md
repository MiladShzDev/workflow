# Project Creation Conformance Audit — 2026-10-18

Status: SOURCE IMPLEMENTATION UPDATED; NOT VALIDATED. Phase 25.7 remains OPEN / NOT ACCEPTED.

## Intended product behavior

1. An unprefixed natural-language request is classified as a generic Project request without depending on a domain-specific phrase or explicit `project:` prefix.
2. Provider-backed planning validates the Project, Mission, TaskGraph, Phase/Batch grouping, technology selections, documentation intents, routing requirements, and output contracts.
3. MYAGENT initializes the project Workspace under the configured `myagentworkspace` root, persists the canonical control-plane plan and reviewable files, and stops with `planning_review_required`. No implementation Task executes during this submission.
4. The user reviews the plan in Desktop and explicitly selects Resume Build.
5. Resume Build reloads and reconciles the durable plan, preserves the validated Phase/Batch execution model, and delegates to the existing ProjectExecutionApplication and ProjectExecutionLoop. Task dependencies, provider capability/modality routing, ActionProtocol/Validator/Executor, Workspace mutation, verification, and recovery remain under their existing authorities.
6. Desktop presents canonical lifecycle, plan, task, routing, execution, verification, and activity evidence; unknown data stays unknown.

## Source findings

- `backend/agent/task_runner.py` now stops generic provider-backed Project submissions at `planning_review_required` and exposes an explicit Resume Build path.
- `backend/agent/project/project_control_plane_materializer.py` persists validated plan state through ProjectManager and calls WorkspaceManager to create immutable review-file projections.
- `backend/agent/workspace.py` materializes project-plan, requirements, architecture, technology decisions, phases, batches, tasks/dependencies, routing, verification, and technology-specific implementation roots.
- `backend/api/project.py`, `desktop/lib/services/project_service.dart`, and `desktop/lib/screens/project_overview.dart` expose Project details and the Resume Build command.
- Resume Build previously passed only ProjectPlan to the execution application, which reconstructed Phase/Batch grouping. The current source passes the validated ProjectExecutionModel and the application boundary validates plan/project/TaskGraph identity before using it. Persisted active revision models remain authoritative for revised-execution resume.
- `desktop/lib/services/project_service.dart` previously flattened only the nested Project context and dropped the API's top-level plan, TaskGraph, task, execution, lifecycle, and verification fields. It now preserves the complete canonical detail payload. The Desktop overview test fixture now uses the actual API response shape and asserts that plan/lifecycle and Resume Build are visible while missing verification remains explicitly unavailable.
- Focused tests now cover the Resume Build execution-model handoff and Desktop canonical detail projection. These tests and the broader relevant suites have not been run in this environment.

## Remaining acceptance gap

Source presence and unit tests do not prove real provider planning, filesystem materialization, Desktop presentation, execution, or verification. Real developer-machine Desktop E2E evidence is still required for Phase 25.7. Do not mark Phase 25.7 PASS or ACCEPTED without that evidence.

## Implementation checkpoint — 2026-10-18

Source tracing confirmed the initial lifecycle mismatch: `backend/agent/task_runner.py` previously allowed provider-backed generic Project planning to continue directly into implementation during the same submission. The current generic provider-plan branch instead initializes the project, persists the validated control-plane plan and review files, and returns `planning_review_required` without starting implementation. `TaskRunner.resume_project()` reloads and reconciles the durable plan, changes lifecycle state and delegates to the existing execution application. The Project API and Desktop Project Overview expose lifecycle/task details and a Resume Build action.

A further source-level defect was identified in Resume Build: the runner passed only `validated.plan`, while `ProjectExecutionApplicationBoundary` rebuilt Phase/Batch grouping from TaskGraph order. The boundary now accepts the validated `ProjectExecutionModel`, checks plan/project/TaskGraph identity, and uses that model for base-plan execution. Durable revised-execution resume continues to use its existing persisted active model. Resume Build now passes the durable model through.

The focused TaskRunner test was updated to assert that the exact validated execution model reaches the existing execution boundary. The source and contract changes are **IMPLEMENTED IN SOURCE / NOT VALIDATED**. Tests, formatting, analyzer, and real provider/Desktop E2E have **NOT RUN** in this environment. Phase 25.7 remains **OPEN / NOT ACCEPTED** until real Desktop evidence is recorded.

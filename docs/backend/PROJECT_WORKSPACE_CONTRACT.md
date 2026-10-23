# Project Workspace Contract — Phase 21.2

## Purpose

Batch 21.2 promotes project workspace handling from the legacy single-current-workspace model to an explicit project-scoped lifecycle without removing backward compatibility from `WorkspaceManager.get_workspace()/set_workspace()`.

## Contract

A `ProjectWorkspace` carries:

- `project_id`
- `workspace_id`
- deterministic `root_path`
- lifecycle state
- project metadata path
- architecture directory
- planning directory
- rules directory
- project execution state directory

The deterministic layout is:

```text
<project-workspaces-root>/
└── <project_id>/
    └── .myagent/
        ├── project.json
        ├── architecture/
        ├── planning/
        ├── rules/
        └── state/
```

The project workspace root is independent from the legacy current workspace.

## Identity and containment

- Project and workspace identifiers are required to be non-empty strings, limited to 128 characters.
- Identifiers cannot be `.`, `..`, or contain `/` or `\\`.
- Project workspace paths are derived only from the validated project identity under the configured project-workspaces root.
- Symlink components in the project-workspaces root/parent chain are rejected, except the existing trusted macOS platform aliases already supported by `WorkspaceManager`.
- A project workspace root must be a real directory, not a symlink or non-directory.
- Workspace metadata must be a regular file and must contain matching project/workspace identity.

## Creation semantics

`create_project_workspace(project_id, workspace_id)` is deterministic and idempotent for the same identity pair.

If the deterministic root already exists:

- matching metadata identity returns the existing `ProjectWorkspace`;
- missing/invalid identity metadata fails closed;
- a different workspace identity raises a collision error.

Creation does not select or mutate the legacy current workspace.

## Bootstrap integration

When `ProjectBootstrapPlan.create_workspace` is true, `ProjectBootstrapIntegrator.initialize_project()` creates/resolves the dedicated project workspace and persists its path in project metadata.

When the flag is false, project metadata may still be initialized, but no dedicated project workspace is created or selected.

`ProjectMissionInitializationBoundary` requests dedicated workspace creation for admitted project initialization.

## Non-goals

Batch 21.2 does not introduce:

- architecture/technology planning;
- project Phase/Batch/Task execution grouping;
- persistent project execution state semantics;
- Task → Executable Operation binding;
- capability/modality routing;
- autonomous project execution loop;
- provider Workspace mutation authority.

## Validation

The contract is enforced by:

- `tests.test_project_workspace_contract`
- `tests.test_phase21_batch21_1_project_mission_initialization`
- `tests.test_project_bootstrap_integrator`
- `tests.test_application_intent_integration`

Final local Batch 21.2 validation on 2026-09-23:

- **25/25 tests PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- one non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup.


## Project management API extension — 2026-10-23

The canonical project JSON record and the project workspace filesystem are separate resources.

- `PUT /api/v1/project/{project_id}` accepts only `name` and `objective`; both must be non-empty strings. Project identity, workspace identity, lifecycle and execution state are not editable through this endpoint.
- `DELETE /api/v1/project/{project_id}` removes only the canonical project JSON record.
- Delete responses explicitly report `workspace_files_deleted: false`. Project workspace directories and user files are preserved; filesystem deletion is not implied by deleting a record.
- Desktop edit/delete actions require user interaction; deletion includes a confirmation dialog explaining that workspace files remain.
- The Projects sidebar shows a `MyAgentWorkspace` root label. The actual root path remains controlled by the persisted default workspace setting.
- Settings exposes a directory picker for the default workspace. Changing that path changes configuration only; it does not move or delete existing files.

Validation status: implementation source and regression test added; local test execution, Flutter formatting/analyzer, and UI acceptance remain pending.

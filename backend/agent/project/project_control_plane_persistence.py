from __future__ import annotations

import json
from pathlib import Path

from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.project.project_architecture_plan_persistence import ProjectArchitecturePlanPersistence
from agent.workspace import ProjectWorkspace


class ProjectControlPlanePersistence:
    """Persist the project control plane inside the project workspace."""

    SCHEMA_VERSION = 1

    @classmethod
    def update_execution_state(cls, workspace: ProjectWorkspace, execution_state) -> Path:
        if not isinstance(workspace, ProjectWorkspace):
            raise ValueError("workspace must be a ProjectWorkspace")
        state_path = workspace.state_path / "project-state.json"
        state_path.write_text(json.dumps({
            "schema_version": cls.SCHEMA_VERSION,
            "plan_id": execution_state.plan_id,
            "project": {
                "id": execution_state.project_id,
                "workspace_id": execution_state.workspace_id,
            },
            "status": execution_state.status.value,
            "verification_status": execution_state.verification_status.value,
            "verification_reason": execution_state.verification_reason,
            "recovery_attempts": execution_state.recovery_attempts,
            "replan_attempts": execution_state.replan_attempts,
            "tasks": [
                {
                    "task_id": task.task_id,
                    "status": task.status.value,
                    "attempt_count": task.attempt_count,
                    "last_error": task.last_error,
                    "verification_status": task.verification_status.value,
                    "verification_reason": task.verification_reason,
                }
                for task in execution_state.tasks
            ],
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return state_path

    @classmethod
    def save(
        cls,
        workspace: ProjectWorkspace,
        *,
        plan: ProjectPlan,
        execution_model: ProjectExecutionModel,
    ) -> tuple[Path, ...]:
        if not isinstance(workspace, ProjectWorkspace):
            raise ValueError("workspace must be a ProjectWorkspace")
        if not isinstance(plan, ProjectPlan):
            raise ValueError("plan must be a ProjectPlan")
        if not isinstance(execution_model, ProjectExecutionModel):
            raise ValueError("execution_model must be a ProjectExecutionModel")
        if plan.project.id != workspace.project_id or plan.project.workspace_id != workspace.workspace_id:
            raise ValueError("project plan does not match workspace identity")
        if execution_model.plan_id != plan.plan_id or execution_model.project_id != plan.project.id:
            raise ValueError("execution model does not match project plan")

        ProjectArchitecturePlanPersistence.save(workspace, plan.architecture_plan) if plan.architecture_plan else None

        planning = workspace.planning_path
        rules = workspace.rules_path
        state = workspace.state_path
        for path in (planning, rules, state):
            path.mkdir(parents=True, exist_ok=True)

        mission_path = planning / "mission.json"
        overview_path = planning / "PROJECT_PLAN.md"
        task_graph_path = planning / "task-graph.json"
        execution_model_path = planning / "execution-model.json"
        rules_path = rules / "project-rules.json"
        state_path = state / "project-state.json"

        mission_path.write_text(json.dumps({
            "schema_version": cls.SCHEMA_VERSION,
            "mission": {
                "id": plan.mission.id,
                "project_id": plan.mission.project_id,
                "title": plan.mission.title,
                "objective": plan.mission.objective,
                "acceptance_criteria": list(plan.mission.acceptance_criteria),
                "status": plan.mission.status.value,
            },
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        overview_path.write_text(
            "# Project Plan\\n\\n"
            f"## Mission\\n\\n**{plan.mission.title}**\\n\\n{plan.mission.objective}\\n\\n"
            "## Architecture\\n\\n"
            + "\\n".join(f"- {rule}" for rule in plan.architecture_rules)
            + "\\n\\n## Phases\\n\\n"
            + "\\n".join(f"- Phase {phase.order}: {phase.id}" for phase in execution_model.phases)
            + "\\n\\n## Batches\\n\\n"
            + "\\n".join(f"- {batch.id} → {', '.join(batch.task_ids)}" for batch in execution_model.batches)
            + "\\n\\n## Tasks\\n\\n"
            + "\\n".join(
                f"- {task.id}: {task.title} — capabilities={', '.join(task.required_capabilities)}"
                for task in plan.task_graph.tasks
            )
            + "\\n",
            encoding="utf-8",
        )

        task_graph_path.write_text(json.dumps({
            "schema_version": cls.SCHEMA_VERSION,
            "plan_id": plan.plan_id,
            "task_graph": {
                "id": plan.task_graph.id,
                "mission_id": plan.task_graph.mission_id,
                "project_id": plan.task_graph.project_id,
                "max_parallelism": plan.task_graph.max_parallelism,
                "tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "description": task.description,
                        "acceptance_criteria": list(task.acceptance_criteria),
                        "depends_on": list(task.depends_on),
                        "required_capabilities": list(task.required_capabilities),
                        "modality": task.modality,
                        "status": task.status.value,
                    }
                    for task in plan.task_graph.tasks
                ],
            },
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        execution_model_path.write_text(json.dumps({
            "schema_version": cls.SCHEMA_VERSION,
            "plan_id": execution_model.plan_id,
            "phases": [
                {"id": phase.id, "order": phase.order, "batch_ids": list(phase.batch_ids)}
                for phase in execution_model.phases
            ],
            "batches": [
                {"id": batch.id, "phase_id": batch.phase_id, "order": batch.order, "task_ids": list(batch.task_ids)}
                for batch in execution_model.batches
            ],
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        rules_path.write_text(json.dumps({
            "schema_version": cls.SCHEMA_VERSION,
            "architecture_rules": list(plan.architecture_rules),
            "required_capabilities": list(plan.architecture_plan.required_capabilities) if plan.architecture_plan else [],
            "verification_expectations": list(plan.architecture_plan.verification_expectations) if plan.architecture_plan else [],
            "replan_policy": {
                "max_attempts": plan.replan_policy.max_attempts,
                "max_task_additions": plan.replan_policy.max_task_additions,
            },
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        state_path.write_text(json.dumps({
            "schema_version": cls.SCHEMA_VERSION,
            "project": {
                "id": plan.project.id,
                "name": plan.project.name,
                "workspace_id": plan.project.workspace_id,
                "status": plan.project.status.value,
            },
            "plan_id": plan.plan_id,
            "phase_count": len(execution_model.phases),
            "batch_count": len(execution_model.batches),
            "task_count": len(plan.task_graph.tasks),
            "status": "planned",
        }, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        return overview_path, mission_path, task_graph_path, execution_model_path, rules_path, state_path

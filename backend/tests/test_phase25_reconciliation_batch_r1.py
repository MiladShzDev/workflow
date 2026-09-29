from __future__ import annotations

import inspect
import unittest
from unittest.mock import AsyncMock

from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_executable_operation import ProjectExecutableOperationBinding, ProjectExecutableOperationKind
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.providers.routing import TaskRoutingRequirements
from agent.project.generic_project_execution_composition import GenericProjectExecutionApplicationAdapter
from agent.runtime.generic_project_orchestration import GenericProjectOrchestrationBoundary
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.providers.registry import ProviderRegistry
from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager


class Phase25ReconciliationBatchR1Tests(unittest.IsolatedAsyncioTestCase):
    async def test_canonical_execution_adapter_delegates_without_creating_execution_authority(self):
        application = ProjectExecutionApplicationBoundary(
            workspace_manager=WorkspaceManager(),
            process_manager=ProcessManager(),
            provider_registry=ProviderRegistry(),
        )
        expected = object()
        application.run = AsyncMock(return_value=expected)
        adapter = GenericProjectExecutionApplicationAdapter(application)
        mission = Mission(id="mission-r1", project_id="project-r1", title="R1", objective="generic", acceptance_criteria=("complete",), status=MissionStatus.ACTIVE)
        project = Project(id="project-r1", name="generic", workspace_id="workspace-r1")
        task = Task(id="task-r1", mission_id=mission.id, project_id=project.id, title="artifact", description="artifact", acceptance_criteria=("complete",))
        plan = ProjectPlan.from_tasks(plan_id="plan-r1", mission=mission, project=project, tasks=(task,))
        model = ProjectExecutionApplicationBoundary._model_from_plan(plan)
        binding = ProjectExecutableOperationBinding.from_model(model=model, workspace_id=project.workspace_id, operation_kinds={task.id: ProjectExecutableOperationKind.ACTION_EXECUTION})
        routing = ProjectTaskRoutingRequirements.from_model(model=model, workspace_id=project.workspace_id, requirements={
            task.id: TaskRoutingRequirements(
                task_id=task.id,
                required_capabilities=("coding",),
                modality="text",
            )
        })
        result = await adapter.run(plan=plan, request_id="request-r1", execution_model=model, operation_binding=binding, routing_requirements=routing)
        self.assertIs(result, expected)
        application.run.assert_awaited_once_with(plan=plan, request_id="request-r1", resume_plan_revision_id=None, execution_model=model, operation_binding=binding, routing_requirements=routing)

    def test_generic_orchestration_has_no_independent_execution_loop_or_composer(self):
        source = inspect.getsource(GenericProjectOrchestrationBoundary)
        self.assertNotIn("ProjectExecutionLoop", source)
        self.assertNotIn("GenericProjectExecutionComposer", source)


if __name__ == "__main__":
    unittest.main()

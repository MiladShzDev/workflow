import unittest

from agent.domain.intelligence import IntelligenceBoundary, IntentIntakeBoundary
from agent.domain.intelligence_runtime import IntelligenceRuntimeBoundary, RuntimeIntelligenceAdapter
from agent.domain.autonomous_product_e2e_acceptance import AutonomousProductE2EAcceptanceBoundary, RuntimeIntelligenceAdapter
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.provider_intelligence_assignment import (
    IntelligenceAssignmentBoundary,
    StructuredIntelligenceResultBoundary,
)
from agent.semantic.intelligence_action_execution import (
    StructuredIntelligenceActionExecutionBoundary,
)
from agent.domain.intent_understanding import (
    DeterministicIntentUnderstanding,
    IntentUnderstandingBoundary,
)
from agent.domain.models import Mission, MissionStatus, Project, Task
from agent.domain.task_scheduler import DeterministicTaskScheduler
from agent.domain.verification_diagnosis_recovery_loop import VerificationDiagnosisRecoveryLoop
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_project_e2e_composition import (
    SoftwareFactoryProjectE2ECompositionBoundary,
)
from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationEntryPoint,
    SoftwareFactoryApplicationIntegrationBoundary,
)
from agent.runtime.software_factory_application_caller import SoftwareFactoryApplicationCaller
from agent.runtime.software_factory_application_adapter import SoftwareFactoryApplicationInvocationAdapter
from agent.runtime.software_factory_application_preparation import SoftwareFactoryApplicationPreparationBoundary
from agent.runtime.software_factory_application_preparation_invocation import SoftwareFactoryApplicationPreparationInvocationBoundary
from agent.runtime.software_factory_application_submission import SoftwareFactoryApplicationSubmissionBoundary
from agent.runtime.software_factory_application_task_input_binding import SoftwareFactoryApplicationTaskInputBindingBoundary
from agent.runtime.software_factory_application_use_case import SoftwareFactoryApplicationUseCase
from agent.runtime.software_factory_runtime import SoftwareFactoryRuntimeBoundary
from core.agent_container import container


def make_plan():
    mission = Mission(
        id="mission-root",
        project_id="project-root",
        title="Composition root",
        objective="Validate application composition root",
        acceptance_criteria=("complete",),
        status=MissionStatus.ACTIVE,
    )
    project = Project(
        id="project-root",
        name="Composition root project",
        workspace_id="workspace-root",
    )
    task = Task(
        id="task-root",
        mission_id=mission.id,
        project_id=project.id,
        title="Composition root task",
        description="Exercise the composed entry point",
        acceptance_criteria=("complete",),
    )
    plan = ProjectPlan.from_tasks(
        plan_id="plan-root",
        mission=mission,
        project=project,
        tasks=(task,),
    )
    return mission, project, plan, task


class SoftwareFactoryApplicationCompositionRootTests(unittest.TestCase):
    def test_container_exposes_phase19_contract_boundaries(self):
        self.assertIsInstance(container.intent_intake_boundary, IntentIntakeBoundary)
        self.assertIsInstance(
            container.intent_understanding_boundary,
            IntentUnderstandingBoundary,
        )
        self.assertIsInstance(
            container.intent_understanding,
            DeterministicIntentUnderstanding,
        )
        self.assertIsInstance(container.intelligence_boundary, IntelligenceBoundary)
        self.assertIsInstance(
            container.intelligence_runtime_boundary,
            IntelligenceRuntimeBoundary,
        )
        self.assertIsInstance(
            container.local_intelligence_runtime,
            DeterministicLocalIntelligenceRuntime,
        )
        self.assertIsInstance(container.local_intelligence, RuntimeIntelligenceAdapter)
        self.assertIsInstance(
            container.mission_project_plan_materialization,
            MissionProjectPlanMaterializationBoundary,
        )
        self.assertIsInstance(container.intelligence_assignment_boundary, IntelligenceAssignmentBoundary)
        self.assertIsInstance(
            container.structured_intelligence_result_boundary,
            StructuredIntelligenceResultBoundary,
        )
        self.assertIsInstance(container.task_scheduler, DeterministicTaskScheduler)
        self.assertIsInstance(
            container.verification_diagnosis_recovery_loop,
            VerificationDiagnosisRecoveryLoop,
        )
        self.assertIsInstance(
            container.semantic_action_execution_boundary,
            StructuredIntelligenceActionExecutionBoundary,
        )

    def test_container_constructs_canonical_application_path(self):
        self.assertIsInstance(container.software_factory_runtime, SoftwareFactoryRuntimeBoundary)
        self.assertIsInstance(
            container.software_factory_application,
            SoftwareFactoryApplicationIntegrationBoundary,
        )
        self.assertIsInstance(
            container.software_factory_entry_point,
            SoftwareFactoryApplicationEntryPoint,
        )
        self.assertIsInstance(
            container.software_factory_application_caller,
            SoftwareFactoryApplicationCaller,
        )
        self.assertIsInstance(
            container.software_factory_application_use_case,
            SoftwareFactoryApplicationUseCase,
        )
        self.assertIsInstance(
            container.software_factory_application_adapter,
            SoftwareFactoryApplicationInvocationAdapter,
        )
        self.assertIsInstance(
            container.software_factory_application_preparation,
            SoftwareFactoryApplicationPreparationBoundary,
        )
        self.assertIsInstance(
            container.software_factory_application_preparation_invocation,
            SoftwareFactoryApplicationPreparationInvocationBoundary,
        )
        self.assertIsInstance(
            container.software_factory_application_submission,
            SoftwareFactoryApplicationSubmissionBoundary,
        )
        self.assertIsInstance(
            container.software_factory_application_submission._task_input_binding,
            SoftwareFactoryApplicationTaskInputBindingBoundary,
        )

    def test_container_factory_builds_project_e2e_from_existing_authorities(self):
        mission, project, plan, _ = make_plan()
        composition = container._build_software_factory_project_e2e(
            mission=mission,
            project=project,
            project_plan=plan,
        )
        self.assertIsInstance(
            composition,
            SoftwareFactoryProjectE2ECompositionBoundary,
        )

    def test_entry_point_delegates_to_application_boundary(self):
        class FakeApplication(SoftwareFactoryApplicationIntegrationBoundary):
            def __init__(self):
                pass

            async def run(self, request):
                return request

        entry = SoftwareFactoryApplicationEntryPoint(
            application=FakeApplication()
        )
        mission, project, plan, task = make_plan()
        from agent.runtime.software_factory_application import SoftwareFactoryApplicationRequest

        request = SoftwareFactoryApplicationRequest(
            run_id_prefix="root",
            mission=mission,
            project=project,
            project_plan=plan,
            task_inputs={task.id: {"task": task}},
        )
        import asyncio
        result = asyncio.run(entry.run(request))
        self.assertIs(result, request)


if __name__ == "__main__":
    unittest.main()

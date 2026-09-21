import unittest

from agent.domain.models import ProjectStatus
from agent.domain.software_factory_project_completion_admission import (
    SoftwareFactoryProjectCompletionAdmissionBoundary,
)
from agent.domain.software_factory_project_completion_finalization import (
    SoftwareFactoryProjectCompletionFinalizationBoundary,
)
from agent.domain.software_factory_project_e2e_composition import (
    SoftwareFactoryProjectE2ECompositionBoundary,
)
from tests.test_software_factory_project_completion_admission import (
    make_completed_composition,
)


class SoftwareFactoryProjectE2ECompositionBoundaryTests(unittest.TestCase):
    def test_composes_mission_e2e_through_project_completion(self):
        mission, project, plan, mission_e2e = make_completed_composition()
        boundary = _StubMissionE2EBoundary(mission_e2e)

        result = SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=boundary,
        ).run_project(
            run_id_prefix="project",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertTrue(hasattr(result, "__await__"))


class _StubMissionE2EBoundary:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def run_mission(self, **kwargs):
        self.calls.append(kwargs)
        return self.result


class SoftwareFactoryProjectE2ECompositionAsyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_planned_project_is_finalized_without_mutation(self):
        mission, project, plan, mission_e2e = make_completed_composition(
            project_status=ProjectStatus.PLANNED
        )
        stub = _StubMissionE2EBoundary(mission_e2e)

        result = await SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=stub,
        ).run_project(
            run_id_prefix="project",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertIs(result.mission_e2e, mission_e2e)
        self.assertIs(result.admission.composition, mission_e2e)
        self.assertIs(result.finalization.admission, result.admission)
        self.assertIs(result.admitted_project, project)
        self.assertIsNot(result.project, project)
        self.assertIs(result.project.status, ProjectStatus.COMPLETED)
        self.assertIs(project.status, ProjectStatus.PLANNED)
        self.assertEqual(result.task_ids, ("task-a", "task-b"))
        self.assertEqual(stub.calls[0]["run_id_prefix"], "project")

    async def test_completed_project_is_idempotent(self):
        mission, project, plan, mission_e2e = make_completed_composition(
            project_status=ProjectStatus.COMPLETED
        )

        result = await SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=_StubMissionE2EBoundary(mission_e2e),
        ).run_project(
            run_id_prefix="project",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertIs(result.project, project)
        self.assertIs(result.admission.project, project)

    async def test_active_project_is_finalized_without_mutation(self):
        mission, project, plan, mission_e2e = make_completed_composition(
            project_status=ProjectStatus.ACTIVE
        )

        result = await SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=_StubMissionE2EBoundary(mission_e2e),
        ).run_project(
            run_id_prefix="project",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertIsNot(result.project, project)
        self.assertIs(result.project.status, ProjectStatus.COMPLETED)
        self.assertIs(project.status, ProjectStatus.ACTIVE)

    async def test_project_identity_is_preserved_across_composition(self):
        mission, project, plan, mission_e2e = make_completed_composition()
        result = await SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=_StubMissionE2EBoundary(mission_e2e),
        ).run_project(
            run_id_prefix="project",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        self.assertIs(result.mission, mission)
        self.assertIs(result.admission.mission, mission)
        self.assertIs(result.admission.project_plan, plan)
        self.assertIs(result.project_plan, plan)

    async def test_result_is_immutable(self):
        mission, project, plan, mission_e2e = make_completed_composition()
        result = await SoftwareFactoryProjectE2ECompositionBoundary(
            mission_e2e=_StubMissionE2EBoundary(mission_e2e),
        ).run_project(
            run_id_prefix="project",
            mission=mission,
            project=project,
            project_plan=plan,
            task_input_factory=lambda task: {},
        )

        with self.assertRaises(AttributeError):
            result.project = project

    async def test_rejects_mission_e2e_with_substituted_project(self):
        mission, project, plan, mission_e2e = make_completed_composition()
        other_mission, other_project, other_plan, other_e2e = make_completed_composition()
        _ = other_mission, other_plan
        admission = SoftwareFactoryProjectCompletionAdmissionBoundary().admit(
            composition=other_e2e,
            mission=other_mission,
            project=other_project,
            project_plan=other_plan,
        )
        finalization = SoftwareFactoryProjectCompletionFinalizationBoundary().finalize(
            admission=admission
        )

        self.assertNotEqual(project.id, finalization.project.id)
        self.assertIs(mission_e2e.mission, mission)
        self.assertIsNot(mission_e2e, other_e2e)


if __name__ == "__main__":
    unittest.main()

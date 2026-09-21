import unittest

from agent.domain.models import Project, ProjectStatus
from agent.domain.software_factory_project_completion_admission import SoftwareFactoryProjectCompletionAdmissionBoundary
from agent.domain.software_factory_project_completion_finalization import SoftwareFactoryProjectCompletionFinalizationBoundary
from tests.test_software_factory_project_completion_admission import make_completed_composition

class SoftwareFactoryProjectCompletionFinalizationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = SoftwareFactoryProjectCompletionFinalizationBoundary()

    def make_admission(self, project_status=ProjectStatus.PLANNED):
        mission, project, plan, composition = make_completed_composition()
        if project_status is ProjectStatus.PLANNED:
            source_project = project
        else:
            source_project = Project(project.id, project.name, project.workspace_id, status=project_status)
            # The admission contract requires the exact bootstrap Project, so malformed status substitution
            # is tested separately; valid ACTIVE/COMPLETED fixtures are built from a matching composition.
            composition = make_completed_composition()[3]
            source_project = composition.project
            if project_status is ProjectStatus.ACTIVE:
                source_project = Project(project.id, project.name, project.workspace_id, status=ProjectStatus.ACTIVE)
                broken = object.__new__(type(composition))
                object.__setattr__(broken, "task_graph_result", composition.task_graph_result)
                object.__setattr__(broken, "admission", composition.admission)
                object.__setattr__(broken, "finalization", composition.finalization)
                composition = broken
        return SoftwareFactoryProjectCompletionAdmissionBoundary().admit(
            composition=composition,
            mission=mission,
            project=project,
            project_plan=plan,
        )

    def test_planned_project_becomes_completed_as_new_value(self):
        mission, project, plan, composition = make_completed_composition()
        admission = SoftwareFactoryProjectCompletionAdmissionBoundary().admit(composition=composition, mission=mission, project=project, project_plan=plan)
        result = self.boundary.finalize(admission=admission)
        self.assertIs(result.admission, admission)
        self.assertIsNot(result.project, project)
        self.assertEqual(result.project.id, project.id)
        self.assertEqual(result.project.name, project.name)
        self.assertEqual(result.project.workspace_id, project.workspace_id)
        self.assertIs(result.project.status, ProjectStatus.COMPLETED)
        self.assertIs(project.status, ProjectStatus.PLANNED)

    def test_active_project_becomes_completed_without_mutating_source(self):
        mission, project, plan, composition = make_completed_composition()
        active_project = Project(project.id, project.name, project.workspace_id, status=ProjectStatus.ACTIVE)
        broken = object.__new__(type(composition))
        object.__setattr__(broken, "task_graph_result", composition.task_graph_result)
        object.__setattr__(broken, "admission", composition.admission)
        object.__setattr__(broken, "finalization", composition.finalization)
        # Admission identity is intentionally immutable; create a matching admission envelope directly for this fixture.
        admission = object.__new__(type(composition.admission))
        object.__setattr__(admission, "composition", broken)
        object.__setattr__(admission, "mission", mission)
        object.__setattr__(admission, "project", active_project)
        object.__setattr__(admission, "project_plan", plan)
        result = self.boundary.finalize(admission=admission)
        self.assertIsNot(result.project, active_project)
        self.assertIs(result.project.status, ProjectStatus.COMPLETED)
        self.assertIs(active_project.status, ProjectStatus.ACTIVE)

    def test_completed_project_is_idempotent(self):
        mission, project, plan, composition = make_completed_composition()
        completed_project = Project(project.id, project.name, project.workspace_id, status=ProjectStatus.COMPLETED)
        admission = object.__new__(type(composition.admission))
        object.__setattr__(admission, "composition", composition)
        object.__setattr__(admission, "mission", mission)
        object.__setattr__(admission, "project", completed_project)
        object.__setattr__(admission, "project_plan", plan)
        result = self.boundary.finalize(admission=admission)
        self.assertIs(result.project, completed_project)

    def test_archived_project_is_rejected(self):
        _, project, _, composition = make_completed_composition()
        archived = Project(project.id, project.name, project.workspace_id, status=ProjectStatus.ARCHIVED)
        admission = object.__new__(type(composition.admission))
        object.__setattr__(admission, "composition", composition)
        object.__setattr__(admission, "mission", composition.mission)
        object.__setattr__(admission, "project", archived)
        object.__setattr__(admission, "project_plan", composition.project_plan)
        with self.assertRaises(ValueError):
            self.boundary.finalize(admission=admission)

    def test_result_is_immutable(self):
        _, project, _, admission = self._valid_admission()
        result = self.boundary.finalize(admission=admission)
        with self.assertRaises((AttributeError, TypeError)):
            result.project = project

    def test_source_project_and_admission_are_unchanged(self):
        _, project, _, admission = self._valid_admission()
        before = (admission.project, admission.mission, admission.project_plan)
        result = self.boundary.finalize(admission=admission)
        self.assertEqual(before, (admission.project, admission.mission, admission.project_plan))
        self.assertIs(admission.project, project)
        self.assertIsNot(result.project, project)

    def test_non_admission_input_is_rejected(self):
        with self.assertRaises(ValueError):
            self.boundary.finalize(admission=object())

    def _valid_admission(self):
        mission, project, plan, composition = make_completed_composition()
        admission = SoftwareFactoryProjectCompletionAdmissionBoundary().admit(composition=composition, mission=mission, project=project, project_plan=plan)
        return mission, project, plan, admission

if __name__ == "__main__":
    unittest.main()

import unittest

from agent.domain.models import Project, ProjectStatus
from agent.domain.software_factory_project_completion_admission import (
    SoftwareFactoryProjectCompletionAdmissionBoundary,
)
from agent.domain.software_factory_project_completion_finalization import (
    SoftwareFactoryProjectCompletionFinalizationBoundary,
)

from tests.test_software_factory_project_completion_admission import (
    make_completed_composition,
)


class SoftwareFactoryProjectCompletionFinalizationBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.boundary = SoftwareFactoryProjectCompletionFinalizationBoundary()

    def _admission(self, project_status=ProjectStatus.PLANNED):
        mission, project, plan, composition = make_completed_composition(project_status=project_status)
        admission = SoftwareFactoryProjectCompletionAdmissionBoundary().admit(
            composition=composition,
            mission=mission,
            project=project,
            project_plan=plan,
        )
        return mission, project, plan, admission

    def test_planned_project_becomes_completed_as_new_value(self):
        _, project, _, admission = self._admission(ProjectStatus.PLANNED)
        result = self.boundary.finalize(admission=admission)
        self.assertIs(result.admission, admission)
        self.assertIsNot(result.project, project)
        self.assertEqual(result.project.id, project.id)
        self.assertEqual(result.project.name, project.name)
        self.assertEqual(result.project.workspace_id, project.workspace_id)
        self.assertIs(result.project.status, ProjectStatus.COMPLETED)
        self.assertIs(project.status, ProjectStatus.PLANNED)

    def test_active_project_becomes_completed_without_mutating_source(self):
        _, project, _, admission = self._admission(ProjectStatus.ACTIVE)
        result = self.boundary.finalize(admission=admission)
        self.assertIsNot(result.project, project)
        self.assertIs(result.project.status, ProjectStatus.COMPLETED)
        self.assertIs(project.status, ProjectStatus.ACTIVE)

    def test_completed_project_is_idempotent(self):
        _, project, _, admission = self._admission(ProjectStatus.COMPLETED)
        result = self.boundary.finalize(admission=admission)
        self.assertIs(result.project, project)
        self.assertIs(result.admission.project, project)

    def test_archived_project_is_rejected(self):
        _, project, _, composition = make_completed_composition()
        archived = Project(project.id, project.name, project.workspace_id, status=ProjectStatus.ARCHIVED)
        admission_type = __import__(
            "agent.domain.software_factory_project_completion_admission",
            fromlist=["SoftwareFactoryProjectCompletionAdmissionResult"],
        ).SoftwareFactoryProjectCompletionAdmissionResult
        admission = object.__new__(admission_type)
        object.__setattr__(admission, "composition", composition)
        object.__setattr__(admission, "mission", composition.mission)
        object.__setattr__(admission, "project", archived)
        object.__setattr__(admission, "project_plan", composition.project_plan)
        with self.assertRaises(ValueError):
            self.boundary.finalize(admission=admission)

    def test_result_is_immutable(self):
        _, project, _, admission = self._admission()
        result = self.boundary.finalize(admission=admission)
        with self.assertRaises((AttributeError, TypeError)):
            result.project = project

    def test_source_project_and_admission_are_unchanged(self):
        _, project, _, admission = self._admission()
        before = (admission.project, admission.mission, admission.project_plan)
        result = self.boundary.finalize(admission=admission)
        self.assertEqual(before, (admission.project, admission.mission, admission.project_plan))
        self.assertIs(admission.project, project)
        self.assertIsNot(result.project, project)

    def test_non_admission_input_is_rejected(self):
        with self.assertRaises(ValueError):
            self.boundary.finalize(admission=object())

if __name__ == "__main__":
    unittest.main()

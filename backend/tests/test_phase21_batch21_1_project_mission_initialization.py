import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, Mock

from agent.domain.models import Mission, Project, Task, TaskStatus
from agent.domain.planner import ProjectPlan
from agent.domain.project_lifecycle import ProjectLifecycleStage
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_lifecycle_executor import ProjectLifecycleExecutor
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.project.project_manager import ProjectManager
from agent.project.project_mission_initialization import ProjectMissionInitializationBoundary
from agent.project.project_verification_integrator import ProjectVerificationIntegrator
from agent.task_runner import TaskRunner
from agent.workspace import WorkspaceManager

class InMemoryCheckpointStore(ProjectLifecycleCheckpointStore):
    def __init__(self): self.records = {}
    def save(self, checkpoint): self.records[(checkpoint.identity.project_id, checkpoint.identity.workspace_id)] = checkpoint
    def load(self, identity): return self.records.get((identity.project_id, identity.workspace_id))
    def delete(self, identity): return self.records.pop((identity.project_id, identity.workspace_id), None) is not None
    def exists(self, identity): return (identity.project_id, identity.workspace_id) in self.records

def make_plan() -> ProjectPlan:
    mission = Mission('mission-1', 'project-1', 'Counter', 'Build a counter', ('project exists',))
    project = Project('project-1', 'counter', 'workspace-1')
    task = Task('task-1', mission.id, project.id, 'Create project', 'Create the project', ('project exists',), status=TaskStatus.READY)
    return ProjectPlan.from_tasks(plan_id='plan-1', mission=mission, project=project, tasks=(task,))

class ProjectMissionInitializationBoundaryTests(unittest.TestCase):
    def _boundary(self, root: Path):
        composer = ProjectLifecycleComposer(executor=Mock(spec=ProjectLifecycleExecutor), checkpoint_store=InMemoryCheckpointStore(), verification_integrator=ProjectVerificationIntegrator())
        integrator = ProjectBootstrapIntegrator(WorkspaceManager(project_workspaces_root=str(root / 'workspaces')), ProjectManager(base_path=str(root / 'projects')), composer)
        return ProjectMissionInitializationBoundary(integrator)

    def test_initializes_metadata_and_ready_lifecycle_with_dedicated_workspace(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            result = self._boundary(root).initialize(plan=make_plan())
            self.assertTrue(result.succeeded)
            self.assertTrue(result.project_initialized)
            self.assertEqual(result.lifecycle_state.stage, ProjectLifecycleStage.READY)
            self.assertTrue(result.workspace_path)
            self.assertTrue(result.workspace_created)
            workspace = Path(result.workspace_path)
            self.assertEqual(workspace, root / 'workspaces' / 'project-1')
            self.assertTrue((workspace / '.myagent' / 'project.json').exists())
            self.assertTrue((workspace / '.myagent' / 'architecture').is_dir())
            self.assertTrue((workspace / '.myagent' / 'planning').is_dir())
            self.assertTrue((workspace / '.myagent' / 'rules').is_dir())
            self.assertTrue((workspace / '.myagent' / 'state').is_dir())
            project_file = root / 'projects' / 'project-1.json'
            self.assertTrue(project_file.exists())
            payload = project_file.read_text(encoding='utf-8')
            self.assertIn('"workspace_id": "workspace-1"', payload)
            self.assertIn('"mission_id": "mission-1"', payload)
            self.assertIn('"workspace_path": "', payload)

    def test_repeated_initialization_is_metadata_idempotent(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            boundary = self._boundary(root)
            first = boundary.initialize(plan=make_plan())
            second = boundary.initialize(plan=make_plan())
            self.assertTrue(first.succeeded)
            self.assertTrue(second.succeeded)
            self.assertEqual(first.project_id, second.project_id)
            self.assertEqual(first.workspace_id, second.workspace_id)
            self.assertEqual(first.lifecycle_state.stage, ProjectLifecycleStage.READY)
            self.assertEqual(second.lifecycle_state.stage, ProjectLifecycleStage.READY)
            self.assertEqual(len(list((root / 'projects').glob('*.json'))), 1)
            self.assertEqual(len(list((root / 'workspaces').glob('*'))), 1)

    def test_rejects_identity_substitution_before_persistence(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            plan = make_plan()
            bad_project = Project('project-2', 'counter', 'workspace-2')
            bad_plan = make_plan()
            object.__setattr__(bad_plan, 'project', bad_project)
            with self.assertRaises(ValueError): self._boundary(root).initialize(plan=bad_plan)
            self.assertFalse((root / 'projects' / 'project-2.json').exists())

class TaskRunnerProjectInitializationTests(unittest.IsolatedAsyncioTestCase):
    async def test_admitted_project_is_initialized_before_execution_is_pending(self):
        plan = make_plan()
        integration = Mock()
        integration.evaluate_async = AsyncMock(return_value=Mock(handled=True, kind='propose', plan=plan, provider_plan=None))
        integration.summarize.return_value = {'handled': True, 'decision': 'propose', 'project': {'id': plan.project.id}}
        initialization = Mock()
        initialization.initialize.return_value = Mock(succeeded=True, project_id=plan.project.id, workspace_id=plan.project.workspace_id, project_initialized=True, lifecycle_state=Mock(stage=ProjectLifecycleStage.READY))
        request_manager = Mock()
        request_manager.get.return_value = {'created_at': '2026-09-23T00:00:00', 'response': {}}
        runner = TaskRunner(workspace_manager=Mock(), orchestrator=Mock(), planner=Mock(), request_worker=Mock(), context=Mock(), request_manager=request_manager, intent_integration=integration, project_mission_initialization=initialization)
        result = await runner.run('project: counter')
        initialization.initialize.assert_called_once_with(plan=plan)
        self.assertTrue(result['success'])
        self.assertEqual(result['status'], 'project_initialized')
        self.assertEqual(result['data']['project']['id'], plan.project.id)
        self.assertEqual(result['data']['project']['lifecycle_stage'], 'ready')

    async def test_initialization_failure_is_terminal_for_submission(self):
        plan = make_plan()
        integration = Mock()
        integration.evaluate_async = AsyncMock(return_value=Mock(handled=True, kind='propose', plan=plan))
        integration.summarize.return_value = {'handled': True, 'decision': 'propose'}
        initialization = Mock()
        initialization.initialize.return_value = Mock(succeeded=False, project_id=plan.project.id, workspace_id=plan.project.workspace_id, project_initialized=False, failure_reason='metadata persistence failed', lifecycle_state=Mock(stage=ProjectLifecycleStage.FAILED))
        request_manager = Mock()
        request_manager.get.return_value = {'created_at': '2026-09-23T00:00:00', 'response': {}}
        request_worker = Mock()
        runner = TaskRunner(workspace_manager=Mock(), orchestrator=Mock(), planner=Mock(), request_worker=request_worker, context=Mock(), request_manager=request_manager, intent_integration=integration, project_mission_initialization=initialization)
        result = await runner.run('project: counter')
        self.assertFalse(result['success'])
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(result['message'], 'metadata persistence failed')
        request_worker.submit.assert_not_called()

if __name__ == '__main__': unittest.main()

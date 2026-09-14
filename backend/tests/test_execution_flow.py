import tempfile
import unittest
from pathlib import Path

from agent.actions.models import ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.actions.executor import ActionExecutor
from agent.workspace import WorkspaceManager

class MockAction:

    name = "create_file"

    def execute(
        self,
        request,
    ):
        return ActionResult(
            success=True,
            message="created",
            data={
                "path": request.parameters.get("path")
            },
        )

class ExecutionFlowTests(unittest.TestCase):

  def test_action_execution_flow(self):

    registry = ActionRegistry()

    registry.register(
        MockAction()
    )

    workspace_manager = WorkspaceManager()

    executor = ActionExecutor(
        registry,
        workspace_manager,
    )

    result = executor.execute(
        ActionRequest(
            name="create_file",
            parameters={
                "path": "test.txt",
                "content": "hello",
            },
        )
    )

    self.assertTrue(
        result.success
    )

    self.assertEqual(
        result.data["path"],
        "test.txt",
    )

class PipelineExecutionFlowTests(unittest.TestCase):

  def test_pipeline_to_action_execution_flow(self):

    from agent.response.pipeline import ResponsePipeline
    from agent.planner.planner import ActionPlanner

    pipeline = ResponsePipeline()
    planner = ActionPlanner()

    response = """
    فایل test_pipeline.txt را بساز

    content:
    hello pipeline
    """

    pipeline_result = pipeline.process(
        response
    )

    actions = planner.plan(
        pipeline_result["actions"]
    )

    self.assertEqual(
        len(actions),
        1,
    )

    self.assertEqual(
        actions[0].name,
        "create_file",
    )

    self.assertEqual(
        actions[0].parameters["path"],
        "test_pipeline.txt",
    )

class ExecutionEngineFlowTests(unittest.IsolatedAsyncioTestCase):

  async def test_execution_engine_local_pipeline_flow(self):

    from agent.execution.execution_engine import ExecutionEngine
    from agent.context.project_context import ProjectContext
    from agent.orchestrator import Orchestrator
    from agent.planner.planner import ActionPlanner

    class MockAction:

        name = "create_file"

        def execute(
            self,
            request,
        ):
            return ActionResult(
                success=True,
                message="created",
                data={
                    "path": request.parameters.get(
                        "path"
                    )
                },
            )

    registry = ActionRegistry()

    registry.register(
        MockAction()
    )

    workspace_manager = WorkspaceManager()

    executor = ActionExecutor(
        registry,
        workspace_manager,
    )

    planner = ActionPlanner()

    orchestrator = Orchestrator(
        executor,
        planner,
    )

    engine = ExecutionEngine(
        orchestrator,
        ProjectContext(
            "test_execution_engine"
        ),
    )

    result = await engine.execute(
        project_id="test_execution_engine",
        capability="coding",
        task="فایل test_engine.txt را بساز content: hello",
        request_id="1",
    )

    self.assertEqual(
        result["status"],
        "completed",
    )

    self.assertEqual(
        result["provider"],
        "local",
    )

    self.assertEqual(
        result["execution"]["actions"][0]["name"],
        "create_file",
    )

class SemanticFilesystemE2ETests(
unittest.TestCase
):

   def test_persian_task_creates_file_in_workspace(self):

    from agent.actions.create_file import CreateFileAction
    from agent.actions.protocol import ActionProtocol
    from agent.response.pipeline import ResponsePipeline
    from agent.semantic.action_mapper import ActionMapper
    from agent.orchestrator import Orchestrator
    from agent.planner.planner import ActionPlanner
    from agent.filesystem import FileSystemManager

    with tempfile.TemporaryDirectory() as temp_dir:

        workspace_manager = WorkspaceManager()

        workspace_manager.set_workspace(
            Path(temp_dir)
        )

        filesystem = FileSystemManager(
            workspace_manager
        )

        registry = ActionRegistry()

        registry.register(
            CreateFileAction(
                filesystem
            )
        )

        executor = ActionExecutor(
            registry,
            workspace_manager,
        )

        orchestrator = Orchestrator(
            executor,
            ActionPlanner(),
        )

        pipeline = ResponsePipeline()

        task = """
        فایل semantic_e2e.txt را بساز

        content:
        hello semantic e2e
        """

        pipeline_result = pipeline.process(
            task
        )

        semantic_intent = (
            pipeline_result["intent"]
        )

        self.assertTrue(
            semantic_intent.requires_execution
        )

        actions = ActionProtocol.normalize_many(
            pipeline_result["actions"]
        )

        self.assertEqual(
            len(actions),
            1,
        )

        self.assertEqual(
            actions[0].name,
            "create_file",
        )

        mapped_actions = ActionMapper().map(
            semantic_intent
        )

        self.assertEqual(
            len(mapped_actions),
            1,
        )

        self.assertEqual(
            mapped_actions[0].name,
            "create_file",
        )

        results = orchestrator.execute(
            mapped_actions
        )

        self.assertEqual(
            len(results),
            1,
        )

        self.assertTrue(
            results[0].result.success
        )

        created_file = (
            Path(temp_dir)
            / "semantic_e2e.txt"
        )

        self.assertTrue(
            created_file.exists()
        )

        self.assertEqual(
            created_file.read_text(
                encoding="utf-8"
            ),
            "hello semantic e2e",
        )

   def test_multi_action_semantic_task_creates_multiple_files(self):

      from agent.actions.create_file import CreateFileAction
      from agent.actions.protocol import ActionProtocol
      from agent.response.pipeline import ResponsePipeline
      from agent.semantic.action_mapper import ActionMapper
      from agent.orchestrator import Orchestrator
      from agent.planner.planner import ActionPlanner
      from agent.filesystem import FileSystemManager

      with tempfile.TemporaryDirectory() as temp_dir:

         workspace_manager = WorkspaceManager()

         workspace_manager.set_workspace(
            Path(temp_dir)
         )

         filesystem = FileSystemManager(
            workspace_manager
         )

         registry = ActionRegistry()

         registry.register(
            CreateFileAction(
               filesystem
            )
         )

         executor = ActionExecutor(
            registry,
            workspace_manager,
         )

         orchestrator = Orchestrator(
            executor,
            ActionPlanner(),
         )

         pipeline = ResponsePipeline()

         task = """
         فایل first_semantic.txt را بساز

         content:
         first semantic file

         فایل second_semantic.txt را بساز

         content:
         second semantic file
         """

         pipeline_result = pipeline.process(
            task
         )

         semantic_intent = (
            pipeline_result["intent"]
         )

         self.assertTrue(
            semantic_intent.requires_execution
         )

         self.assertEqual(
            len(semantic_intent.operations),
            2,
         )

         mapped_actions = ActionMapper().map(
            semantic_intent
         )

         mapped_actions = (
            ActionProtocol.normalize_many(
               mapped_actions
            )
         )

         self.assertEqual(
            len(mapped_actions),
            2,
         )

         self.assertEqual(
            [
               action.name
               for action in mapped_actions
            ],
            [
               "create_file",
               "create_file",
            ],
         )

         self.assertEqual(
            [
               action.parameters["path"]
               for action in mapped_actions
            ],
            [
               "first_semantic.txt",
               "second_semantic.txt",
            ],
         )

         self.assertEqual(
            [
               action.parameters["content"]
               for action in mapped_actions
            ],
            [
               "first semantic file",
               "second semantic file",
            ],
         )

         results = orchestrator.execute(
            mapped_actions
         )

         self.assertEqual(
            len(results),
            2,
         )

         first_file = (
            Path(temp_dir)
            / "first_semantic.txt"
         )

         second_file = (
            Path(temp_dir)
            / "second_semantic.txt"
         )

         self.assertTrue(
            first_file.exists()
         )

         self.assertTrue(
            second_file.exists()
         )

         self.assertEqual(
            first_file.read_text(
               encoding="utf-8"
            ),
            "first semantic file",
         )

         self.assertEqual(
            second_file.read_text(
               encoding="utf-8"
            ),
            "second semantic file",
         )
if __name__ == "__main__":
    unittest.main()

class ProviderExecutionFilesystemE2ETests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_provider_response_executes_file_action_in_workspace(
        self,
    ):

        from agent.execution.execution_engine import ExecutionEngine
        from agent.context.project_context import ProjectContext
        from agent.orchestrator import Orchestrator
        from agent.planner.planner import ActionPlanner
        from agent.actions.create_file import CreateFileAction
        from agent.filesystem import FileSystemManager
        from agent.router.provider_registry import init_registry

        class MockProvider:

            name = "mock_provider"

            def status(self):
                return {
                    "connected": True
                }

            async def send(
                self,
                prompt,
                request_id,
            ):
                return {
                    "result": """```json
{
  "action": "create_file",
  "path": "provider_e2e.txt",
  "content": "provider e2e success"
}
```"""
                }

        class MockManager:

            def __init__(self):
                self.providers = {
                    "mock_provider": MockProvider()
                }

            def get(
                self,
                name,
            ):
                return self.providers.get(name)

        with tempfile.TemporaryDirectory() as temp_dir:

            workspace_manager = WorkspaceManager()

            workspace_manager.set_workspace(
                Path(temp_dir)
            )

            filesystem = FileSystemManager(
                workspace_manager
            )

            registry = ActionRegistry()

            registry.register(
                CreateFileAction(
                    filesystem
                )
            )

            executor = ActionExecutor(
                registry,
                workspace_manager,
            )

            orchestrator = Orchestrator(
                executor,
                ActionPlanner(),
            )

            init_registry(
                MockManager()
            )

            engine = ExecutionEngine(
                orchestrator,
                ProjectContext(
                    "provider_execution_e2e"
                ),
            )

            result = await engine.execute(
                project_id="provider_execution_e2e",
                capability="coding",
                task="create provider e2e file",
                request_id="provider-e2e-1",
                provider_name="mock_provider",
            )

            self.assertEqual(
                result["status"],
                "completed",
            )

            self.assertEqual(
                result["provider"],
                "mock_provider",
            )

            self.assertTrue(
                result["execution"]["success"]
            )

            self.assertEqual(
                len(result["execution"]["actions"]),
                1,
            )

            self.assertEqual(
                result["execution"]["actions"][0]["name"],
                "create_file",
            )

            created_file = (
                Path(temp_dir)
                / "provider_e2e.txt"
            )

            self.assertTrue(
                created_file.exists()
            )

            self.assertEqual(
                created_file.read_text(
                    encoding="utf-8"
                ),
                "provider e2e success",
            )

class ProviderMultiActionExecutionFilesystemE2ETests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_provider_response_executes_multiple_file_actions(
        self,
    ):

        from agent.execution.execution_engine import ExecutionEngine
        from agent.context.project_context import ProjectContext
        from agent.orchestrator import Orchestrator
        from agent.planner.planner import ActionPlanner
        from agent.actions.create_file import CreateFileAction
        from agent.filesystem import FileSystemManager
        from agent.router.provider_registry import init_registry

        class MockProvider:

            name = "mock_multi_provider"

            def status(self):
                return {
                    "connected": True
                }

            async def send(
                self,
                prompt,
                request_id,
            ):
                return {
                    "result": """```json
{
  "actions": [
    {
      "action": "create_file",
      "path": "provider_first_e2e.txt",
      "content": "first provider file"
    },
    {
      "action": "create_file",
      "path": "provider_second_e2e.txt",
      "content": "second provider file"
    }
  ]
}
```"""
                }

        class MockManager:

            def __init__(self):
                self.providers = {
                    "mock_multi_provider": MockProvider()
                }

            def get(
                self,
                name,
            ):
                return self.providers.get(name)

        with tempfile.TemporaryDirectory() as temp_dir:

            workspace_manager = WorkspaceManager()

            workspace_manager.set_workspace(
                Path(temp_dir)
            )

            filesystem = FileSystemManager(
                workspace_manager
            )

            registry = ActionRegistry()

            registry.register(
                CreateFileAction(
                    filesystem
                )
            )

            executor = ActionExecutor(
                registry,
                workspace_manager,
            )

            orchestrator = Orchestrator(
                executor,
                ActionPlanner(),
            )

            init_registry(
                MockManager()
            )

            engine = ExecutionEngine(
                orchestrator,
                ProjectContext(
                    "provider_multi_execution_e2e"
                ),
            )

            result = await engine.execute(
                project_id="provider_multi_execution_e2e",
                capability="coding",
                task="create two provider e2e files",
                request_id="provider-multi-e2e-1",
                provider_name="mock_multi_provider",
            )

            self.assertEqual(
                result["status"],
                "completed",
            )

            self.assertEqual(
                result["provider"],
                "mock_multi_provider",
            )

            self.assertTrue(
                result["execution"]["success"]
            )

            self.assertEqual(
                len(result["execution"]["actions"]),
                2,
            )

            self.assertEqual(
                [
                    action["name"]
                    for action in result["execution"]["actions"]
                ],
                [
                    "create_file",
                    "create_file",
                ],
            )

            first_file = (
                Path(temp_dir)
                / "provider_first_e2e.txt"
            )

            second_file = (
                Path(temp_dir)
                / "provider_second_e2e.txt"
            )

            self.assertTrue(
                first_file.exists()
            )

            self.assertTrue(
                second_file.exists()
            )

            self.assertEqual(
                first_file.read_text(
                    encoding="utf-8"
                ),
                "first provider file",
            )

            self.assertEqual(
                second_file.read_text(
                    encoding="utf-8"
                ),
                "second provider file",
            )


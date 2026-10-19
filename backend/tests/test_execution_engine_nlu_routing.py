from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from agent.actions.create_file import CreateFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.filesystem import FileSystemManager
from agent.planner.planner import ActionPlanner
from agent.workspace import WorkspaceManager

from agent.actions.models import ActionExecutionResult, ActionResult
from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator
from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.nlu import NaturalLanguageIntent, NaturalLanguageIntentResolver, Phase25IntentKind


class _FakeInterpreter:
    async def interpret(self, *, text: str, request_id: str):
        return {
            "language": "en",
            "confidence": 0.99,
            "goal": "CREATE_FILE",
            "entities": {},
            "requirements": [],
            "constraints": {},
            "operations": [
                {
                    "kind": "create_file",
                    "parameters": {
                        "path": "acceptance_probe.txt",
                        "content": "MYAGENT_ACCEPTANCE_OK",
                    },
                    "constraints": {},
                    "depends_on": [],
                }
            ],
        }


class _Context:
    def __init__(self) -> None:
        self.data = {"tasks": [], "provider_history": [], "files_changed": []}

    def add_task(self, task: str) -> None:
        self.data["tasks"].append({"task": task})

    def add_provider_event(self, provider: str, event: str) -> None:
        self.data["provider_history"].append((provider, event))

    def add_file_change(self, file: str, action: str) -> None:
        self.data["files_changed"].append((file, action))

    def add_decision(self, value: str) -> None:
        pass

    def update_task(self, task_index, status, message, result, actions) -> None:
        self.data["tasks"][task_index].update(
            status=status,
            message=message,
            result=result,
            actions=actions,
        )

    def get_context(self):
        return self.data


class _Orchestrator:
    def __init__(self) -> None:
        self.received = []

    def execute(self, actions, request_id=None):
        self.received.extend(actions)
        return [
            ActionExecutionResult(
                request=actions[0],
                result=ActionResult(
                    success=True,
                    message="accepted",
                    data={"path": actions[0].parameters["path"]},
                ),
                request_id=request_id,
            )
        ]


class ExecutionEngineNaturalLanguageRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_explicit_provider_does_not_disable_safe_local_intent_execution(self) -> None:
        context = _Context()
        orchestrator = _Orchestrator()
        engine = ExecutionEngine(
            orchestrator=orchestrator,
            context=context,
            semantic_analyzer=SemanticAnalyzer(
                resolver=NaturalLanguageIntentResolver(interpreter=_FakeInterpreter())
            ),
        )
        engine.bridge.execute = AsyncMock(
            side_effect=AssertionError("provider execution must not be used")
        )

        result = await engine.execute(
            project_id="project-test",
            capability="coding",
            task='create a file named acceptance_probe.txt containing exactly the text "MYAGENT_ACCEPTANCE_OK"',
            request_id="request-nlu-routing",
            provider_name="openai",
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(orchestrator.received), 1)
        self.assertEqual(
            orchestrator.received[0].parameters,
            {
                "path": "acceptance_probe.txt",
                "content": "MYAGENT_ACCEPTANCE_OK",
            },
        )
        engine.bridge.execute.assert_not_awaited()

    async def test_pre_resolved_intent_is_not_resolved_again(self) -> None:
        context = _Context()
        engine = ExecutionEngine(
            orchestrator=None,
            context=context,
            semantic_analyzer=SemanticAnalyzer(
                resolver=NaturalLanguageIntentResolver(
                    interpreter=type(
                        "_FailingInterpreter",
                        (),
                        {
                            "interpret": lambda self, **kwargs: (_ for _ in ()).throw(
                                AssertionError("semantic resolver must not run twice")
                            )
                        },
                    )()
                )
            ),
        )
        engine.bridge.respond = AsyncMock(
            return_value={
                "success": True,
                "provider": "openai",
                "request_id": "request-pre-resolved",
                "result": "hello",
                "actions": [],
                "metadata": {},
                "raw": None,
                "semantic": {
                    "intent": "explanation_only",
                    "requires_execution": False,
                },
            }
        )
        engine.bridge.execute = AsyncMock(
            side_effect=AssertionError("response-only intent must not enter execution")
        )
        resolved = NaturalLanguageIntent(
            kind="ambiguous",
            language="en",
            confidence=0.99,
            parameters={},
            operations=(),
            goal="send a greeting",
            entities={},
            requirements=(),
            constraints={},
            phase25_kind=Phase25IntentKind.CHAT,
            evidence=("simple greeting",),
        )

        result = await engine.execute(
            project_id="project-test",
            capability="text-generation",
            task="say hello",
            request_id="request-pre-resolved",
            provider_name="openai",
            semantic_intent=resolved,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "response_completed")
        self.assertEqual(result["response"]["result"], "hello")
        engine.bridge.respond.assert_awaited_once_with(
            "openai",
            "say hello",
            "request-pre-resolved",
            interaction_kind="chat",
        )
        engine.bridge.execute.assert_not_awaited()

    async def test_provider_nlu_create_file_reaches_real_workspace_executor(self) -> None:
        context = _Context()
        workspace_root = Path(tempfile.mkdtemp())
        workspace_manager = WorkspaceManager()
        workspace_manager.set_workspace(str(workspace_root))
        filesystem = FileSystemManager(workspace_manager)

        registry = ActionRegistry()
        registry.register(CreateFileAction(filesystem))
        action_executor = ActionExecutor(registry, workspace_manager)
        orchestrator = Orchestrator(action_executor, ActionPlanner())
        engine = ExecutionEngine(
            orchestrator=orchestrator,
            context=context,
            semantic_analyzer=SemanticAnalyzer(
                resolver=NaturalLanguageIntentResolver(interpreter=_FakeInterpreter())
            ),
        )
        engine.bridge.execute = AsyncMock(
            side_effect=AssertionError("provider execution must not be used after NLU resolution")
        )

        result = await engine.execute(
            project_id="project-test",
            capability="coding",
            task='create a file named acceptance_probe.txt containing exactly the text "MYAGENT_ACCEPTANCE_OK"',
            request_id="request-real-workspace",
            provider_name="openai",
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")
        target = workspace_root / "acceptance_probe.txt"
        self.assertTrue(target.is_file())
        self.assertEqual(target.read_text(encoding="utf-8"), "MYAGENT_ACCEPTANCE_OK")
        engine.bridge.execute.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()

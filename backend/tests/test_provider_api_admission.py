import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from api import providers


class FakeRequestManager:
    def __init__(self):
        self.created = []
        self.memory_owner_scopes = []
        self.responses = {}

    def create(
        self,
        request_id,
        provider,
        prompt,
        *,
        memory_owner_scope=None,
    ):
        self.created.append((request_id, provider, prompt))
        self.memory_owner_scopes.append(memory_owner_scope)

    def set_response(self, request_id, response):
        self.responses[request_id] = response
        return True

    def get(self, request_id):
        response = self.responses.get(request_id)
        return {"response": response, "status": "failed"} if response else {"status": "created"}


class ProviderApiAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.request_manager = FakeRequestManager()
        self.worker = SimpleNamespace(submit=AsyncMock(return_value=True))
        self.integration = SimpleNamespace(evaluate_async=AsyncMock())
        self.project_creation = SimpleNamespace(
            admit=Mock(return_value=SimpleNamespace(
                project_id="project-test",
                workspace_id="workspace-test",
                workspace_path="/tmp/project-test",
                plan_id="plan-test",
                created=True,
                lifecycle_status="planning_review_required",
            ))
        )
        self.patches = [
            patch.object(providers, "request_manager", self.request_manager),
            patch.object(providers, "request_worker", self.worker),
            patch.object(providers.container, "application_intent_integration", self.integration),
            patch.object(providers.container, "project_creation_admission", self.project_creation),
        ]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    async def test_ambiguous_admission_is_not_queued(self):
        self.integration.evaluate_async.return_value = SimpleNamespace(
            handled=True,
            decision=SimpleNamespace(reason="ambiguous"),
            provider_plan=None,
            plan=None,
            kind="REJECT",
        )

        result = await providers.send_prompt("mock", providers.PromptRequest(prompt="unclear request"))

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["reason"], "ambiguous")
        self.worker.submit.assert_not_awaited()

    async def test_validated_project_plan_is_persisted_and_paused_for_review(self):
        validated_plan = object()
        self.integration.evaluate_async.return_value = SimpleNamespace(
            handled=True,
            decision=None,
            provider_plan=validated_plan,
            plan=object(),
            kind="PROPOSE",
        )

        result = await providers.send_prompt("mock", providers.PromptRequest(prompt="build a project"))

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "planning_review_required")
        self.assertEqual(result["project_id"], "project-test")
        self.assertFalse(result["execution_queued"])
        self.project_creation.admit.assert_called_once_with(validated_plan)
        self.worker.submit.assert_not_awaited()

    async def test_project_admission_failure_is_fail_closed(self):
        self.integration.evaluate_async.return_value = SimpleNamespace(
            handled=True,
            decision=None,
            provider_plan=object(),
            plan=object(),
            kind="PROPOSE",
        )
        self.project_creation.admit.side_effect = RuntimeError("persistence failure")

        result = await providers.send_prompt("mock", providers.PromptRequest(prompt="build a project"))

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "project_creation_failed")
        self.assertFalse(result.get("execution_queued", False))
        self.worker.submit.assert_not_awaited()

    async def test_admission_exception_fails_closed(self):
        self.integration.evaluate_async.side_effect = RuntimeError("resolver unavailable")

        result = await providers.send_prompt("mock", providers.PromptRequest(prompt="hello"))

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(
            result["reason"],
            "Semantic admission failed; request was not queued",
        )
        self.worker.submit.assert_not_awaited()
        self.assertIn(result["request_id"], self.request_manager.responses)
        self.assertEqual(len(self.request_manager.memory_owner_scopes), 1)
        self.assertEqual(
            self.request_manager.memory_owner_scopes[0].to_dict(),
            {"kind": "ephemeral", "owner_id": None},
        )

    async def test_chat_and_question_intents_are_forwarded_unchanged(self):
        for kind in ("CHAT", "QUESTION"):
            with self.subTest(kind=kind):
                intent = SimpleNamespace(phase25_kind=kind)
                self.integration.evaluate_async.return_value = SimpleNamespace(
                    handled=False,
                    decision=None,
                    provider_plan=None,
                    plan=None,
                    resolved_intent=intent,
                    execution_intent=None,
                    kind=kind,
                )
                self.worker.submit.reset_mock()

                result = await providers.send_prompt(
                    "mock",
                    providers.PromptRequest(prompt="Please respond in text"),
                )

                self.assertTrue(result["success"])
                self.worker.submit.assert_awaited_once()
                self.assertIs(
                    self.worker.submit.await_args.kwargs["semantic_intent"],
                    intent,
                )

    async def test_admitted_intent_is_forwarded_to_worker(self):
        intent = object()
        self.integration.evaluate_async.return_value = SimpleNamespace(
            handled=False,
            decision=None,
            provider_plan=None,
            plan=None,
            resolved_intent=intent,
            execution_intent=None,
            kind=None,
        )

        result = await providers.send_prompt("mock", providers.PromptRequest(prompt="hello"))

        self.assertTrue(result["success"])
        self.worker.submit.assert_awaited_once()
        self.assertIs(self.worker.submit.await_args.kwargs["semantic_intent"], intent)


if __name__ == "__main__":
    unittest.main()

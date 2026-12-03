import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from agent.core.request_state import RequestStateManager
from agent.execution.request_worker import RequestWorker
from tests.request_store_isolation import RequestStoreIsolationMixin


class ControlledEngine:

    def __init__(self, delay: float = 0.0):
        self.delay = delay
        self.started = asyncio.Event()
        self.cancelled = False
        self.cancel_calls = []
        self.latch_calls = []
        self.active = 0
        self.max_active = 0
        self.calls = []
        self.provider_names = []

    def latch_cancellation(self, request_id):
        self.latch_calls.append(request_id)
        return True

    async def cancel(self, request_id):
        self.cancel_calls.append(request_id)
        return True

    async def execute(
        self,
        project_id,
        capability,
        task,
        request_id,
        provider_name=None,
        provider_names=None,
        **_kwargs,
    ):
        self.calls.append(request_id)
        self.provider_names.append(provider_names)
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        self.started.set()
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            else:
                await asyncio.sleep(0)
            return {
                "success": True,
                "status": "completed",
                "request_id": request_id,
                "provider": provider_name,
                "providers": provider_names,
            }
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        finally:
            self.active -= 1


class ExplodingEngine(ControlledEngine):

    async def execute(
        self,
        project_id,
        capability,
        task,
        request_id,
        provider_name=None,
        provider_names=None,
        **_kwargs,
    ):
        self.calls.append(request_id)
        self.started.set()
        raise RuntimeError("engine exploded")


class ResponseRaceManager(RequestStateManager):

    def __init__(self):
        super().__init__()
        self.inject_race = True

    def set_response(self, request_id, response):
        if self.inject_race:
            self.inject_race = False
            self.cancel(request_id, "cancelled during response persistence")
        return super().set_response(request_id, response)


class CancellationSchedulingEngine(ControlledEngine):

    def __init__(self):
        super().__init__()
        self.pending_cancellation = None

    def cancel(self, request_id):
        self.cancel_calls.append(request_id)
        self.pending_cancellation = self._cancel_impl()
        return self.pending_cancellation

    async def _cancel_impl(self):
        return True


class RequestWorkerLifecycleTests(RequestStoreIsolationMixin, unittest.IsolatedAsyncioTestCase):

    def _create(self, manager, request_id):
        manager.create(request_id, "auto", "test prompt")

    async def test_running_cancellation_is_terminal_and_cleans_task(self):
        manager = RequestStateManager()
        engine = ControlledEngine(delay=1.0)
        worker = RequestWorker(engine)
        request_id = "worker-cancel-running"
        self._create(manager, request_id)

        self.assertTrue(await worker.submit(request_id, "default", "coding", "test prompt", manager))
        task = worker._tasks[request_id]
        await engine.started.wait()

        self.assertTrue(worker.cancel(request_id, manager))
        with self.assertRaises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0)

        self.assertEqual(manager.get(request_id)["status"], "cancelled")
        self.assertEqual(manager.get(request_id)["response"]["status"], "cancelled")
        self.assertTrue(engine.cancelled)
        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertEqual(engine.latch_calls, [request_id])
        self.assertEqual(engine.active, 0)
        self.assertFalse(worker.is_running(request_id))

    async def test_queued_cancellation_never_starts_engine(self):
        manager = RequestStateManager()
        engine = ControlledEngine(delay=0.2)
        worker = RequestWorker(engine, max_concurrent_requests=1)
        first_id = "worker-queued-first"
        second_id = "worker-queued-second"
        self._create(manager, first_id)
        self._create(manager, second_id)

        self.assertTrue(await worker.submit(first_id, "default", "coding", "first", manager))
        first_task = worker._tasks[first_id]
        await engine.started.wait()

        self.assertTrue(await worker.submit(second_id, "default", "coding", "second", manager))
        second_task = worker._tasks[second_id]
        self.assertEqual(manager.get(second_id)["status"], "queued")

        self.assertTrue(worker.cancel(second_id, manager))
        with self.assertRaises(asyncio.CancelledError):
            await second_task
        await first_task
        await asyncio.sleep(0)

        self.assertEqual(manager.get(second_id)["status"], "cancelled")
        self.assertNotIn(second_id, engine.calls)
        self.assertEqual(engine.cancel_calls, [second_id])
        self.assertEqual(engine.max_active, 1)
        self.assertEqual(engine.active, 0)

    async def test_non_finite_request_timeout_is_rejected(self):
        for timeout in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                RequestWorker(ControlledEngine(), timeout_seconds=timeout)

    async def test_expired_computer_use_request_never_dispatches_engine(self):
        manager = RequestStateManager()
        manager.create(
            "worker-cu-expired", "provider-api", "inspect screen",
            computer_use_enabled=True, computer_use_deadline_seconds=0.01,
        )
        await asyncio.sleep(0.02)
        engine = ControlledEngine()
        worker = RequestWorker(engine)
        self.assertTrue(await worker.submit(
            "worker-cu-expired", "default", "text-generation", "inspect screen", manager,
        ))
        result = await worker._tasks["worker-cu-expired"]
        self.assertEqual(result["status"], "failed")
        self.assertEqual(manager.get("worker-cu-expired")["status"], "failed")
        self.assertEqual(engine.calls, [])
        self.assertEqual(engine.cancel_calls, [])

    async def test_queue_wait_consumes_computer_use_request_deadline(self):
        manager = RequestStateManager()
        engine = ControlledEngine(delay=0.12)
        worker = RequestWorker(engine, max_concurrent_requests=1)
        self._create(manager, "worker-cu-queue-holder")
        self.assertTrue(await worker.submit(
            "worker-cu-queue-holder", "default", "coding", "holder", manager,
        ))
        holder = worker._tasks["worker-cu-queue-holder"]
        await engine.started.wait()

        manager.create(
            "worker-cu-queued", "provider-api", "inspect screen",
            computer_use_enabled=True, computer_use_deadline_seconds=0.025,
        )
        self.assertTrue(await worker.submit(
            "worker-cu-queued", "default", "text-generation", "inspect screen", manager,
        ))
        queued = worker._tasks["worker-cu-queued"]
        result = await queued
        await holder
        self.assertEqual(result["status"], "failed")
        self.assertNotIn("worker-cu-queued", engine.calls)
        self.assertEqual(manager.get("worker-cu-queued")["status"], "failed")
        self.assertNotIn("worker-cu-queued", engine.cancel_calls)

    async def test_malformed_computer_use_deadline_fails_closed(self):
        manager = RequestStateManager()
        manager.create(
            "worker-cu-malformed", "provider-api", "inspect screen",
            computer_use_enabled=True,
        )
        manager.requests["worker-cu-malformed"].pop("deadline_at")
        engine = ControlledEngine()
        worker = RequestWorker(engine)
        self.assertTrue(await worker.submit(
            "worker-cu-malformed", "default", "text-generation", "inspect screen", manager,
        ))
        result = await worker._tasks["worker-cu-malformed"]
        self.assertEqual(result["status"], "failed")
        self.assertEqual(engine.calls, [])

    async def test_request_timeout_is_terminal_and_cleans_engine(self):
        manager = RequestStateManager()
        engine = ControlledEngine(delay=1.0)
        worker = RequestWorker(engine, timeout_seconds=0.01)
        request_id = "worker-timeout"
        self._create(manager, request_id)

        self.assertTrue(await worker.submit(request_id, "default", "coding", "timeout", manager))
        task = worker._tasks[request_id]
        result = await task
        await asyncio.sleep(0)

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(manager.get(request_id)["status"], "failed")
        self.assertIn("timed out", manager.get(request_id)["response"]["reason"])
        self.assertTrue(engine.cancelled)
        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertEqual(engine.active, 0)
        self.assertFalse(worker.is_running(request_id))

    async def test_timeout_response_persistence_race_returns_terminal_manager_state(self):
        manager = ResponseRaceManager()
        engine = ControlledEngine(delay=1.0)
        worker = RequestWorker(engine, timeout_seconds=0.01)
        request_id = "worker-timeout-response-race"
        self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "timeout response race",
                manager,
            )
        )
        result = await worker._tasks[request_id]

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(result["reason"], "cancelled during response persistence")
        self.assertEqual(manager.get(request_id)["status"], "cancelled")

    async def test_exception_response_persistence_race_returns_terminal_manager_state(self):
        manager = ResponseRaceManager()
        engine = ExplodingEngine()
        worker = RequestWorker(engine)
        request_id = "worker-exception-response-race"
        self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "exception response race",
                manager,
            )
        )
        result = await worker._tasks[request_id]

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(result["reason"], "cancelled during response persistence")
        self.assertEqual(manager.get(request_id)["status"], "cancelled")

    async def test_request_concurrency_is_bounded_across_requests(self):
        manager = RequestStateManager()
        engine = ControlledEngine(delay=0.03)
        worker = RequestWorker(engine, max_concurrent_requests=1)
        request_ids = ["worker-concurrency-a", "worker-concurrency-b"]
        for request_id in request_ids:
            self._create(manager, request_id)
            self.assertTrue(await worker.submit(request_id, "default", "coding", request_id, manager))

        tasks = [worker._tasks[request_id] for request_id in request_ids]
        await asyncio.gather(*tasks)

        self.assertEqual(engine.max_active, 1)
        self.assertEqual(engine.active, 0)
        for request_id in request_ids:
            self.assertEqual(manager.get(request_id)["status"], "completed")

    async def test_pending_request_limit_rejects_resource_exhaustion(self):
        manager = RequestStateManager()
        engine = ControlledEngine(delay=1.0)
        worker = RequestWorker(
            engine,
            max_concurrent_requests=1,
            max_pending_requests=2,
        )
        request_ids = [
            "worker-capacity-a",
            "worker-capacity-b",
            "worker-capacity-c",
        ]
        for request_id in request_ids:
            self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_ids[0],
                "default",
                "coding",
                request_ids[0],
                manager,
            )
        )
        await engine.started.wait()
        self.assertTrue(
            await worker.submit(
                request_ids[1],
                "default",
                "coding",
                request_ids[1],
                manager,
            )
        )
        self.assertFalse(
            await worker.submit(
                request_ids[2],
                "default",
                "coding",
                request_ids[2],
                manager,
            )
        )
        self.assertEqual(manager.get(request_ids[2])["status"], "created")
        self.assertEqual(len(worker._tasks), 2)

        self.assertTrue(worker.cancel(request_ids[1], manager))
        with self.assertRaises(asyncio.CancelledError):
            await worker._tasks[request_ids[1]]
        await worker._tasks[request_ids[0]]

        self.assertEqual(engine.max_active, 1)
        self.assertEqual(engine.active, 0)
        self.assertEqual(manager.get(request_ids[0])["status"], "completed")
        self.assertEqual(manager.get(request_ids[1])["status"], "cancelled")
        self.assertEqual(manager.get(request_ids[2])["status"], "created")
        self.assertFalse(worker.is_running(request_ids[0]))
        self.assertFalse(worker.is_running(request_ids[1]))

    def _prepare_computer_use_feedback_claim(self, manager, request_id):
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        operation_id = "a" * 32
        feedback_digest = "d" * 64
        self.assertTrue(manager.prepare_computer_use_feedback(
            request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
        ))
        return operation_id, feedback_digest

    async def test_prequeued_submission_requires_exact_durable_feedback_claim(self):
        manager = RequestStateManager()
        request_id = "worker-feedback-claim-fence"
        operation_id, feedback_digest = self._prepare_computer_use_feedback_claim(
            manager, request_id,
        )
        worker = RequestWorker(ControlledEngine())
        worker.process = AsyncMock(return_value={"success": True, "status": "completed"})

        missing_claim = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
        )
        mismatched_claim = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
            computer_use_feedback_operation_id=operation_id,
            computer_use_feedback_digest="e" * 64,
        )

        self.assertFalse(missing_claim)
        self.assertFalse(mismatched_claim)
        self.assertFalse(worker.is_running(request_id))
        worker.process.assert_not_awaited()

        missing_session_guard = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
            computer_use_feedback_operation_id=operation_id,
            computer_use_feedback_digest=feedback_digest,
        )
        self.assertFalse(missing_session_guard)
        self.assertEqual(manager.get(request_id)["status"], "failed")

        accepted_manager = RequestStateManager()
        accepted_request_id = "worker-feedback-claim-accepted"
        accepted_operation_id, accepted_digest = self._prepare_computer_use_feedback_claim(
            accepted_manager, accepted_request_id,
        )
        submitted = await worker.submit(
            accepted_request_id, "default", "text-generation", "continuation", accepted_manager,
            already_queued=True,
            computer_use_feedback_operation_id=accepted_operation_id,
            computer_use_feedback_digest=accepted_digest,
            computer_use_feedback_session_guard=lambda _state: True,
        )
        self.assertTrue(submitted)
        await worker._tasks[accepted_request_id]
        worker.process.assert_awaited_once()

    async def test_prequeued_submission_rejects_string_subclass_claim_identifiers(self):
        class StringSubclass(str):
            pass

        manager = RequestStateManager()
        request_id = "worker-feedback-exact-built-in-strings"
        operation_id, feedback_digest = self._prepare_computer_use_feedback_claim(
            manager, request_id,
        )
        worker = RequestWorker(ControlledEngine())
        worker.process = AsyncMock(return_value={"success": True, "status": "completed"})

        invalid_calls = (
            {
                "request_id": StringSubclass(request_id),
                "computer_use_feedback_operation_id": operation_id,
                "computer_use_feedback_digest": feedback_digest,
            },
            {
                "request_id": request_id,
                "computer_use_feedback_operation_id": StringSubclass(operation_id),
                "computer_use_feedback_digest": feedback_digest,
            },
            {
                "request_id": request_id,
                "computer_use_feedback_operation_id": operation_id,
                "computer_use_feedback_digest": StringSubclass(feedback_digest),
            },
        )
        for arguments in invalid_calls:
            submitted = await worker.submit(
                arguments["request_id"],
                "default",
                "text-generation",
                "continuation",
                manager,
                already_queued=True,
                computer_use_feedback_operation_id=arguments[
                    "computer_use_feedback_operation_id"
                ],
                computer_use_feedback_digest=arguments[
                    "computer_use_feedback_digest"
                ],
                computer_use_feedback_session_guard=lambda _state: True,
            )
            self.assertFalse(submitted)

        self.assertFalse(worker.is_running(request_id))
        self.assertEqual(manager.get(request_id)["status"], "queued")
        self.assertEqual(
            manager.get(request_id)["computer_use_feedback_operation_id"],
            operation_id,
        )
        worker.process.assert_not_awaited()

    async def test_prequeued_feedback_session_guard_rejection_creates_no_task(self):
        manager = RequestStateManager()
        request_id = "worker-feedback-session-guard"
        operation_id, feedback_digest = self._prepare_computer_use_feedback_claim(
            manager, request_id,
        )
        worker = RequestWorker(ControlledEngine())
        worker.process = AsyncMock(return_value={"success": True, "status": "completed"})

        submitted = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
            computer_use_feedback_operation_id=operation_id,
            computer_use_feedback_digest=feedback_digest,
            computer_use_feedback_session_guard=lambda _state: False,
        )

        self.assertFalse(submitted)
        self.assertFalse(worker.is_running(request_id))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "computer_use_feedback_session_admission_rejected",
        )
        self.assertEqual(state["computer_use_feedback_operation_id"], operation_id)
        self.assertEqual(state["computer_use_feedback_digest"], feedback_digest)
        self.assertEqual(state["computer_use_feedback_state"], "queued")
        worker.process.assert_not_awaited()

    async def test_prequeued_feedback_session_guard_exception_fails_closed(self):
        manager = RequestStateManager()
        request_id = "worker-feedback-session-guard-error"
        operation_id, feedback_digest = self._prepare_computer_use_feedback_claim(
            manager, request_id,
        )
        worker = RequestWorker(ControlledEngine())
        worker.process = AsyncMock(return_value={"success": True, "status": "completed"})

        def fail_guard(_state):
            raise OSError("session store unavailable")

        submitted = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
            computer_use_feedback_operation_id=operation_id,
            computer_use_feedback_digest=feedback_digest,
            computer_use_feedback_session_guard=fail_guard,
        )

        self.assertFalse(submitted)
        self.assertFalse(worker.is_running(request_id))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "computer_use_feedback_session_admission_rejected",
        )
        self.assertEqual(state["computer_use_feedback_operation_id"], operation_id)
        self.assertEqual(state["computer_use_feedback_state"], "queued")
        worker.process.assert_not_awaited()

    async def test_prequeued_feedback_task_is_registered_before_cancellation_can_win(self):
        manager = RequestStateManager()
        request_id = "worker-feedback-claim-cancel-race"
        operation_id, feedback_digest = self._prepare_computer_use_feedback_claim(
            manager, request_id,
        )
        worker = RequestWorker(ControlledEngine())
        worker.process = AsyncMock(return_value={"success": True, "status": "completed"})

        submitted = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
            computer_use_feedback_operation_id=operation_id,
            computer_use_feedback_digest=feedback_digest,
            computer_use_feedback_session_guard=lambda _state: True,
        )
        self.assertTrue(submitted)
        task = worker._tasks[request_id]

        self.assertTrue(worker.cancel(request_id, manager))
        with self.assertRaises(asyncio.CancelledError):
            await task

        self.assertEqual(manager.get(request_id)["status"], "cancelled")
        worker.process.assert_not_awaited()
        self.assertFalse(worker.is_running(request_id))

    async def test_prequeued_admission_exception_after_task_registration_is_accepted(self):
        manager = RequestStateManager()
        request_id = "worker-feedback-admission-uncertain"
        operation_id, feedback_digest = self._prepare_computer_use_feedback_claim(
            manager, request_id,
        )
        worker = RequestWorker(ControlledEngine())
        worker.process = AsyncMock(return_value={"success": True, "status": "completed"})
        original_admission = manager.run_computer_use_feedback_dispatch_admission

        def admit_then_raise(
            admitted_request_id,
            *,
            operation_id,
            feedback_digest,
            admission,
            terminalize_on_rejection=False,
        ):
            original_admission(
                admitted_request_id,
                operation_id=operation_id,
                feedback_digest=feedback_digest,
                admission=admission,
                terminalize_on_rejection=terminalize_on_rejection,
            )
            raise RuntimeError("post-registration outcome is uncertain")

        manager.run_computer_use_feedback_dispatch_admission = admit_then_raise

        submitted = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
            computer_use_feedback_operation_id=operation_id,
            computer_use_feedback_digest=feedback_digest,
            computer_use_feedback_session_guard=lambda _state: True,
        )

        self.assertTrue(submitted)
        task = worker._tasks[request_id]
        await task
        state = manager.get(request_id)
        self.assertEqual(state["status"], "queued")
        self.assertEqual(state["computer_use_feedback_operation_id"], operation_id)
        self.assertEqual(state["computer_use_feedback_digest"], feedback_digest)
        worker.process.assert_awaited_once()

    async def test_prequeued_submission_rejects_non_computer_use_request(self):
        manager = RequestStateManager()
        request_id = "worker-feedback-claim-non-cu"
        manager.create(request_id, "provider-a", "ordinary request")
        self.assertTrue(manager.update_status(request_id, "queued"))
        worker = RequestWorker(ControlledEngine())

        submitted = await worker.submit(
            request_id, "default", "text-generation", "continuation", manager,
            already_queued=True,
            computer_use_feedback_operation_id="a" * 32,
            computer_use_feedback_digest="d" * 64,
        )

        self.assertFalse(submitted)
        self.assertFalse(worker.is_running(request_id))

    async def test_submit_task_creation_failure_is_terminal_and_truthful(self):
        manager = RequestStateManager()
        engine = ControlledEngine()
        worker = RequestWorker(engine)
        request_id = "worker-submit-create-task-failure"
        self._create(manager, request_id)

        with patch(
            "agent.execution.request_worker.asyncio.create_task",
            side_effect=RuntimeError("event loop unavailable"),
        ):
            submitted = await worker.submit(
                request_id,
                "default",
                "coding",
                "submission failure",
                manager,
            )

        state = manager.get(request_id)
        self.assertFalse(submitted)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Request execution task could not be created: event loop unavailable",
        )
        self.assertEqual(state["response"]["status"], "failed")
        self.assertFalse(worker.is_running(request_id))

    async def test_prequeued_feedback_task_creation_failure_hides_exception_details(self):
        manager = RequestStateManager()
        request_id = "worker-feedback-task-create-failure"
        operation_id, feedback_digest = self._prepare_computer_use_feedback_claim(
            manager, request_id,
        )
        worker = RequestWorker(ControlledEngine())
        worker.process = AsyncMock(return_value={"success": True, "status": "completed"})

        with (
            patch(
                "agent.execution.request_worker.asyncio.create_task",
                side_effect=RuntimeError("sensitive provider payload and local path"),
            ),
            patch.object(worker._logger, "error") as safe_log,
        ):
            submitted = await worker.submit(
                request_id, "default", "text-generation", "continuation", manager,
                already_queued=True,
                computer_use_feedback_operation_id=operation_id,
                computer_use_feedback_digest=feedback_digest,
                computer_use_feedback_session_guard=lambda _state: True,
            )

        state = manager.get(request_id)
        self.assertFalse(submitted)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Computer Use feedback continuation could not be queued",
        )
        self.assertNotIn("sensitive provider payload", str(state["response"]))
        safe_log.assert_called_once_with(
            "REQUEST_WORKER_FEEDBACK_TASK_REGISTRATION_FAILED request_id=%s error_type=%s",
            request_id,
            "RuntimeError",
        )
        worker.process.assert_not_awaited()
        self.assertFalse(worker.is_running(request_id))

    async def test_engine_cancellation_task_creation_failure_closes_coroutine(self):
        manager = RequestStateManager()
        engine = CancellationSchedulingEngine()
        worker = RequestWorker(engine)
        request_id = "worker-engine-cancel-create-task-failure"
        self._create(manager, request_id)
        self.assertTrue(manager.update_status(request_id, "queued"))

        with patch(
            "agent.execution.request_worker.asyncio.create_task",
            side_effect=RuntimeError("event loop unavailable"),
        ):
            self.assertTrue(worker.cancel(request_id, manager))

        self.assertEqual(manager.get(request_id)["status"], "cancelled")
        self.assertEqual(engine.cancel_calls, [request_id])
        self.assertIsNotNone(engine.pending_cancellation)
        self.assertIsNone(engine.pending_cancellation.cr_frame)
        self.assertFalse(worker._engine_cancellations)

    def test_invalid_pending_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            RequestWorker(
                ControlledEngine(),
                max_concurrent_requests=2,
                max_pending_requests=1,
            )

    async def test_provider_names_are_forwarded_to_execution_engine(self):
        manager = RequestStateManager()
        engine = ControlledEngine()
        worker = RequestWorker(engine)
        request_id = "worker-provider-names"
        self._create(manager, request_id)
        providers = ["chatgpt_web", "claude_web"]

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "multi provider",
                manager,
                provider_names=providers,
            )
        )
        await worker._tasks[request_id]

        self.assertEqual(engine.provider_names, [providers])
        self.assertEqual(manager.get(request_id)["status"], "completed")

    async def test_terminal_response_cannot_overwrite_cancelled_state(self):
        manager = RequestStateManager()
        request_id = "worker-terminal-regression"
        self._create(manager, request_id)
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.cancel(request_id, "cancelled by test"))

        self.assertFalse(
            manager.set_response(
                request_id,
                {"success": True, "status": "completed"},
            )
        )
        self.assertEqual(manager.get(request_id)["status"], "cancelled")
        self.assertEqual(
            manager.get(request_id)["response"]["reason"],
            "cancelled by test",
        )

    async def test_response_persistence_race_returns_terminal_manager_state(self):
        manager = ResponseRaceManager()
        engine = ControlledEngine()
        worker = RequestWorker(engine)
        request_id = "worker-response-race"
        self._create(manager, request_id)

        self.assertTrue(
            await worker.submit(
                request_id,
                "default",
                "coding",
                "response race",
                manager,
            )
        )
        task = worker._tasks[request_id]
        result = await task

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(
            result["reason"],
            "cancelled during response persistence",
        )
        self.assertEqual(manager.get(request_id)["status"], "cancelled")
        self.assertEqual(
            manager.get(request_id)["response"]["reason"],
            "cancelled during response persistence",
        )


if __name__ == "__main__":
    unittest.main()

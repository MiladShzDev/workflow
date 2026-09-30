from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from agent.domain.models import TaskStatus
from agent.domain.planner import ProjectPlan, ReplanPolicy
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.project_executable_operation import ProjectExecutableOperationKind
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.runtime.project_execution_legacy_compatibility import LegacyProjectExecutionCompatibilityAdapter
from agent.workspace import WorkspaceManager

from tests.test_phase23_6_9_production_revised_execution_acceptance import (
    _ProductionProcessManager,
    _ReplanPlanner,
    _SecondGenerationProcessManager,
    Phase2369ProductionRevisedExecutionAcceptanceTests,
)


class Phase23611ProductionMultiGenerationRestartAcceptanceTests(
    unittest.IsolatedAsyncioTestCase
):
    def make_plan(self) -> ProjectPlan:
        fixture = Phase2369ProductionRevisedExecutionAcceptanceTests()
        base = fixture.make_plan()
        return ProjectPlan.from_tasks(
            plan_id=base.plan_id,
            mission=base.mission,
            project=base.project,
            tasks=base.task_graph.tasks,
            max_tasks=8,
            replan_policy=ReplanPolicy(max_attempts=2, max_task_additions=2),
        )

    @staticmethod
    def registry():
        return Phase2369ProductionRevisedExecutionAcceptanceTests.registry()

    @staticmethod
    def revised_action_request(task):
        return Phase2369ProductionRevisedExecutionAcceptanceTests.revised_action_request(task)

    async def test_real_revision_one_admission_survives_process_recreation_and_replans_to_revision_two(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace_manager = WorkspaceManager(
                project_workspaces_root=root / "workspaces"
            )
            workspace_manager.create_project_workspace(
                "project-production-replan",
                "workspace-production-replan",
            )
            parent_plan = self.make_plan()
            initial_model = ProjectExecutionApplicationBoundary._model_from_plan(parent_plan)
            initial_state = ProjectExecutionState.initial(
                initial_model,
                workspace_id="workspace-production-replan",
            )
            Phase2369ProductionRevisedExecutionAcceptanceTests.seed_paused_checkpoint(
                root,
                parent_plan.project,
                "phase23611-generation-one",
                initial_state.execution_lineage_id,
            )
            Phase2369ProductionRevisedExecutionAcceptanceTests.seed_active_project_version(
                root,
                parent_plan.project,
                "project-version-initial",
                "project-revision-initial",
            )
            Phase2369ProductionRevisedExecutionAcceptanceTests.bind_execution_state_to_project_version(
                root,
                initial_model,
                initial_state.workspace_id,
                "project-version-initial",
                "project-revision-initial",
            )

            # Generation 1 is admitted and durably activated by the real
            # production application boundary. No revision object is seeded.
            first_planner = _ReplanPlanner()
            first_boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=_ProductionProcessManager(),
                provider_registry=self.registry(),
                replan_planner=first_planner,
                revised_action_request_resolver=self.revised_action_request,
                legacy_compatibility=LegacyProjectExecutionCompatibilityAdapter(),
            )
            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
                first_result = await first_boundary.run(
                    plan=parent_plan,
                    request_id="phase23611-generation-one",
                )

            first_state = first_result.execution.state
            self.assertEqual(first_planner.calls, 1)
            self.assertEqual(first_state.replan_attempts, 1)
            self.assertEqual(first_state.active_revision.revision_number, 1)
            first_revision_id = first_state.active_revision.revision_id
            first_plan_id = first_state.plan_id
            self.assertEqual(first_state.plan_id, first_result.model.plan_id)

            # Model a process boundary after the durable Revision 1 activation:
            # completed/verified evidence remains authoritative, while the
            # newly admitted task is the explicit resumable frontier.
            task_states = tuple(
                replace(
                    task_state,
                    status=(
                        TaskStatus.READY
                        if task_state.task_id == "task-5"
                        else task_state.status
                    ),
                    verification_status=(
                        ProjectExecutionVerificationStatus.NOT_STARTED
                        if task_state.task_id == "task-5"
                        else task_state.verification_status
                    ),
                    attempt_count=(
                        0 if task_state.task_id == "task-5" else task_state.attempt_count
                    ),
                    last_error=(
                        None if task_state.task_id == "task-5" else task_state.last_error
                    ),
                    verification_reason=(
                        None
                        if task_state.task_id == "task-5"
                        else task_state.verification_reason
                    ),
                )
                for task_state in first_state.tasks
            )
            restart_state = replace(
                first_state,
                status=ProjectExecutionStatus.PAUSED,
                active_task_id=None,
                tasks=task_states,
            )
            store = ProjectExecutionStateStore(
                workspace_manager.get_project_workspace(
                    parent_plan.project.id,
                    parent_plan.project.workspace_id,
                )
            )
            store.save(
                restart_state,
                model=first_result.model,
                operation_binding=first_result.operation_binding,
            )

            # A fresh production boundary represents process recreation. It
            # receives only the original parent plan and the durable Revision 1
            # identity; the active revised plan/model must be rehydrated.
            second_planner = _ReplanPlanner(second_generation=True)
            # Replanning is admitted only from a durable lifecycle PAUSED
            # checkpoint. The first revision activation consumes the original
            # checkpoint, so the simulated process recreation must persist the
            # new paused frontier before requesting Revision 2.
            Phase2369ProductionRevisedExecutionAcceptanceTests.seed_paused_checkpoint(
                root,
                parent_plan.project,
                "phase23611-generation-two-after-restart",
                first_state.execution_lineage_id,
            )
            second_process_manager = _SecondGenerationProcessManager()
            second_boundary = ProjectExecutionApplicationBoundary(
                workspace_manager=workspace_manager,
                process_manager=second_process_manager,
                provider_registry=self.registry(),
                replan_planner=second_planner,
                revised_action_request_resolver=self.revised_action_request,
                legacy_compatibility=LegacyProjectExecutionCompatibilityAdapter(),
            )
            with patch("agent.actions.ide.platform.system", return_value="Darwin"):
                second_result = await second_boundary.run(
                    plan=parent_plan,
                    request_id="phase23611-generation-two-after-restart",
                    resume_plan_revision_id=first_revision_id,
                )

            state = second_result.execution.state
            self.assertEqual(second_planner.calls, 1)
            self.assertEqual(state.replan_attempts, 2)
            self.assertEqual(state.active_revision.revision_number, 2)
            self.assertEqual(
                state.active_revision.parent_revision_id,
                first_revision_id,
            )
            self.assertEqual(
                state.active_revision.parent_plan_id,
                first_plan_id,
            )
            self.assertEqual(
                state.execution_lineage_id,
                first_state.execution_lineage_id,
            )
            self.assertEqual(
                second_result.model.plan_id,
                state.plan_id,
            )
            self.assertIn("task-6", second_result.model.task_graph.task_ids)
            self.assertEqual(
                second_result.operation_binding.resolve(
                    second_result.model.task_graph.get_task("task-6")
                ).kind,
                ProjectExecutableOperationKind.ACTION_EXECUTION,
            )
            self.assertEqual(
                state.task_state("task-0").verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )
            self.assertEqual(
                state.task_state("task-4").verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )
            self.assertEqual(
                state.task_state("task-6").status,
                TaskStatus.COMPLETED,
                msg=(
                    "second-generation execution did not complete task-6: "
                    f"scheduling={second_result.execution.scheduling.status.value}, "
                    f"task-5={state.task_state('task-5').status.value}/"
                    f"{state.task_state('task-5').verification_status.value}, "
                    f"task-6={state.task_state('task-6').status.value}/"
                    f"{state.task_state('task-6').verification_status.value}, "
                    f"dart_calls={second_process_manager.dart_calls}, "
                    f"events={[f"{event.task_id}:{event.status.value}:{event.recovery.strategy.value}:{event.recovery.budget_consumption.recovery_attempts}/{event.recovery.budget_consumption.retry_attempts}/{event.recovery.budget_consumption.replan_attempts}" for event in second_result.execution.recovery_events]}"
                ),
            )
            self.assertEqual(
                state.task_state("task-6").verification_status,
                ProjectExecutionVerificationStatus.VERIFIED,
            )

            # The durable store must now expose Revision 2, proving that the
            # second generation was durably activated rather than only returned
            # in memory.
            durable_state = store.load()
            durable_model = store.load_active_plan_model()
            durable_binding = store.load_active_operation_binding()
            self.assertIsNotNone(durable_state)
            self.assertIsNotNone(durable_model)
            self.assertIsNotNone(durable_binding)
            self.assertEqual(durable_state.plan_revision_id, state.plan_revision_id)
            self.assertEqual(durable_state.active_revision.revision_number, 2)
            self.assertEqual(durable_model.plan_id, state.plan_id)
            self.assertIn("task-6", durable_model.task_graph.task_ids)
            self.assertTrue(
                durable_binding.matches_model(
                    durable_model,
                    parent_plan.project.workspace_id,
                )
            )


if __name__ == "__main__":
    unittest.main()

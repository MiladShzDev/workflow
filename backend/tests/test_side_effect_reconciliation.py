from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from agent.actions.models import ActionRequest
from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_outcome import OperationOutcome, OperationOutcomeStatus
from agent.domain.side_effect_reconciliation import (
    EffectClassification,
    DirectoryPrecondition,
    FilePrecondition,
    FilesystemSideEffectReconciler,
    MovePrecondition,
    OperationIdentity,
    PostconditionSideEffectReconciler,
    ReconciliationError,
)
from agent.filesystem import FileSystemManager
from agent.side_effect_classification import SideEffectClassification
from agent.workspace import WorkspaceManager


class SideEffectReconciliationTests(unittest.TestCase):
    def _intent(self, action: str, parameters: dict, operation_id: str = "operation-1") -> OperationIntent:
        return OperationIntent.from_request(
            project_id="project-1",
            workspace_id="workspace-1",
            task_id="task-1",
            plan_id="plan-1",
            plan_revision_id="revision-1",
            execution_lineage_id="lineage-1",
            operation_id=operation_id,
            request=ActionRequest(name=action, parameters=parameters),
            attempt=1,
        )

    def _unknown(self, intent: OperationIntent) -> OperationOutcome:
        return OperationOutcome(
            project_id=intent.project_id,
            workspace_id=intent.workspace_id,
            task_id=intent.task_id,
            plan_id=intent.plan_id,
            plan_revision_id=intent.plan_revision_id,
            execution_lineage_id=intent.execution_lineage_id,
            operation_id=intent.operation_id,
            action_name=intent.action_name,
            parameters_fingerprint=intent.parameters_fingerprint,
            attempt=intent.attempt,
            side_effect_classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            status=OperationOutcomeStatus.UNKNOWN,
            reason="crash",
        )

    def _reconciler(self, directory: str):
        manager = WorkspaceManager()
        manager.set_workspace(directory)
        return FilesystemSideEffectReconciler(FileSystemManager(manager))

    def test_identity_is_exact_and_result_is_immutable(self) -> None:
        intent = self._intent("write_file", {"path": "a.txt", "content": "x"})
        outcome = self._unknown(intent)
        reconciler = self._reconciler(tempfile.gettempdir())
        result = reconciler.reconcile(
            intent=intent,
            outcome=outcome,
            precondition=FilePrecondition(existed=False),
        )
        self.assertEqual(result.identity, OperationIdentity.from_intent(intent))
        with self.assertRaises(Exception):
            result.effect = EffectClassification.EFFECT_PRESENT

    def test_create_present_requires_absent_precondition_and_exact_content(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "created.txt"
            intent = self._intent("create_file", {"path": "created.txt", "content": "hello"})
            outcome = self._unknown(intent)
            path.write_text("hello", encoding="utf-8")
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=outcome,
                precondition=FilePrecondition(existed=False),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_PRESENT)

    def test_create_absent_when_target_remains_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            intent = self._intent("create_file", {"path": "created.txt", "content": "hello"})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=FilePrecondition(existed=False),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_ABSENT)

    def test_existing_target_change_is_attributed_only_with_precondition(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "a.txt"
            path.write_text("old", encoding="utf-8")
            old_hash = hashlib.sha256(b"old").hexdigest()
            intent = self._intent("write_file", {"path": "a.txt", "content": "new"})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=FilePrecondition(existed=True, sha256=old_hash, size=3),
            )
            path.write_text("new", encoding="utf-8")
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=FilePrecondition(existed=True, sha256=old_hash, size=3),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_PRESENT)

    def test_existing_target_without_durable_precondition_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "a.txt"
            path.write_text("new", encoding="utf-8")
            intent = self._intent("write_file", {"path": "a.txt", "content": "new"})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=None,
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_delete_present_and_absent_are_distinguished(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "a.txt"
            path.write_text("old", encoding="utf-8")
            precondition = FilePrecondition(
                existed=True,
                sha256=hashlib.sha256(b"old").hexdigest(),
                size=3,
            )
            intent = self._intent("delete_file", {"path": "a.txt"})
            outcome = self._unknown(intent)
            self.assertEqual(
                self._reconciler(directory).reconcile(intent=intent, outcome=outcome, precondition=precondition).effect,
                EffectClassification.EFFECT_ABSENT,
            )
            path.unlink()
            self.assertEqual(
                self._reconciler(directory).reconcile(intent=intent, outcome=outcome, precondition=precondition).effect,
                EffectClassification.EFFECT_PRESENT,
            )

    def test_move_present_and_absent_are_distinguished(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.txt"
            destination = Path(directory) / "destination.txt"
            source.write_text("move-me", encoding="utf-8")
            source_hash = hashlib.sha256(b"move-me").hexdigest()
            intent = self._intent("move_file", {"source": "source.txt", "destination": "destination.txt"})
            precondition = MovePrecondition(
                source=FilePrecondition(existed=True, sha256=source_hash, size=7),
                destination=FilePrecondition(existed=False),
            )
            reconciler = self._reconciler(directory)
            self.assertEqual(
                reconciler.reconcile(intent=intent, outcome=self._unknown(intent), precondition=precondition).effect,
                EffectClassification.EFFECT_ABSENT,
            )
            source.rename(destination)
            self.assertEqual(
                reconciler.reconcile(intent=intent, outcome=self._unknown(intent), precondition=precondition).effect,
                EffectClassification.EFFECT_PRESENT,
            )

    def test_move_with_preexisting_identical_destination_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.txt"
            destination = Path(directory) / "destination.txt"
            source.write_text("same", encoding="utf-8")
            destination.write_text("same", encoding="utf-8")
            digest = hashlib.sha256(b"same").hexdigest()
            intent = self._intent(
                "move_file",
                {"source": "source.txt", "destination": "destination.txt"},
            )
            precondition = MovePrecondition(
                source=FilePrecondition(existed=True, sha256=digest, size=4),
                destination=FilePrecondition(existed=True, sha256=digest, size=4),
            )
            source.unlink()
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=precondition,
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_touch_present_requires_absent_precondition(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "created.txt"
            intent = self._intent("command", {"command": "touch created.txt", "cwd": "."})
            outcome = self._unknown(intent)
            reconciler = self._reconciler(directory)

            self.assertEqual(
                reconciler.reconcile(
                    intent=intent,
                    outcome=outcome,
                    precondition=FilePrecondition(existed=False),
                ).effect,
                EffectClassification.EFFECT_ABSENT,
            )
            path.touch()
            result = reconciler.reconcile(
                intent=intent,
                outcome=outcome,
                precondition=FilePrecondition(existed=False),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_PRESENT)

    def test_touch_with_preexisting_target_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "existing.txt"
            path.write_text("existing", encoding="utf-8")
            intent = self._intent("command", {"command": "touch existing.txt", "cwd": "."})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=FilePrecondition(
                    existed=True,
                    sha256=hashlib.sha256(b"existing").hexdigest(),
                    size=8,
                ),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_mkdir_present_requires_absent_directory_precondition(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "created-dir"
            intent = self._intent("command", {"command": "mkdir created-dir", "cwd": "."})
            outcome = self._unknown(intent)
            reconciler = self._reconciler(directory)

            self.assertEqual(
                reconciler.reconcile(
                    intent=intent,
                    outcome=outcome,
                    precondition=DirectoryPrecondition(existed=False),
                ).effect,
                EffectClassification.EFFECT_ABSENT,
            )
            path.mkdir()
            result = reconciler.reconcile(
                intent=intent,
                outcome=outcome,
                precondition=DirectoryPrecondition(existed=False),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_PRESENT)

    def test_mkdir_with_preexisting_directory_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "existing-dir"
            path.mkdir()
            intent = self._intent("command", {"command": "mkdir existing-dir", "cwd": "."})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=DirectoryPrecondition(existed=True),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_unsupported_command_effect_remains_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            intent = self._intent("command", {"command": "ls .", "cwd": "."})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=None,
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_touch_existing_directory_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "target").mkdir()
            intent = self._intent("command", {"command": "touch target", "cwd": "."})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=FilePrecondition(existed=False),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_mkdir_existing_file_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "target").write_text("file", encoding="utf-8")
            intent = self._intent("command", {"command": "mkdir target", "cwd": "."})
            result = self._reconciler(directory).reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=DirectoryPrecondition(existed=False),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_process_postcondition_is_evidence_only(self) -> None:
        intent = self._intent("process", {"executable": "flutter", "arguments": [], "cwd": "."})
        outcome = self._unknown(intent)
        reconciler = PostconditionSideEffectReconciler()
        self.assertEqual(
            reconciler.reconcile(intent=intent, outcome=outcome, postcondition_present=None).effect,
            EffectClassification.EFFECT_UNKNOWN,
        )
        self.assertEqual(
            reconciler.reconcile(intent=intent, outcome=outcome, postcondition_present=True).effect,
            EffectClassification.EFFECT_PRESENT,
        )
        self.assertEqual(
            reconciler.reconcile(intent=intent, outcome=outcome, postcondition_present=False).effect,
            EffectClassification.EFFECT_ABSENT,
        )

    def test_command_unknown_fails_closed_without_postcondition(self) -> None:
        intent = self._intent("command", {"command": "touch", "cwd": "."})
        outcome = self._unknown(intent)
        result = PostconditionSideEffectReconciler().reconcile(
            intent=intent,
            outcome=outcome,
            postcondition_present=None,
        )
        self.assertEqual(result.effect, EffectClassification.EFFECT_UNKNOWN)

    def test_identity_mismatch_and_non_unknown_are_rejected(self) -> None:
        intent = self._intent("write_file", {"path": "a.txt", "content": "x"})
        outcome = self._unknown(intent)
        mismatched = self._intent("write_file", {"path": "a.txt", "content": "y"})
        with self.assertRaises(Exception):
            self._reconciler(tempfile.gettempdir()).reconcile(
                intent=mismatched,
                outcome=outcome,
                precondition=FilePrecondition(existed=False),
            )
        succeeded = OperationOutcome(
            project_id=intent.project_id,
            workspace_id=intent.workspace_id,
            task_id=intent.task_id,
            plan_id=intent.plan_id,
            plan_revision_id=intent.plan_revision_id,
            execution_lineage_id=intent.execution_lineage_id,
            operation_id=intent.operation_id,
            action_name=intent.action_name,
            parameters_fingerprint=intent.parameters_fingerprint,
            attempt=intent.attempt,
            side_effect_classification=SideEffectClassification.RECONCILIATION_REQUIRED,
            status=OperationOutcomeStatus.SUCCEEDED,
        )
        with self.assertRaises(ReconciliationError):
            self._reconciler(tempfile.gettempdir()).reconcile(
                intent=intent,
                outcome=succeeded,
                precondition=FilePrecondition(existed=False),
            )

    def test_reconciliation_never_invokes_observer_or_mutates_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "a.txt"
            path.write_text("x", encoding="utf-8")
            intent = self._intent("write_file", {"path": "a.txt", "content": "x"})
            observer = Mock()
            manager = WorkspaceManager()
            manager.set_workspace(directory)
            reconciler = FilesystemSideEffectReconciler(FileSystemManager(manager), observer=observer)
            before = path.read_bytes()
            result = reconciler.reconcile(
                intent=intent,
                outcome=self._unknown(intent),
                precondition=FilePrecondition(existed=False),
            )
            self.assertEqual(result.effect, EffectClassification.EFFECT_PRESENT)
            self.assertEqual(path.read_bytes(), before)
            observer.assert_not_called()

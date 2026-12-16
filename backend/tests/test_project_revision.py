import unittest
from datetime import datetime, timezone

from agent.domain.project_revision import (
    ProjectChangeRequest,
    ProjectRevisionTargetKind,
    ProjectTarget,
    TargetResolutionStatus,
    TargetResolver,
)


class _Catalog:
    def __init__(self, *targets):
        self.targets = targets

    def lookup(self, *, project_id, kind, reference):
        return tuple(
            target
            for target in self.targets
            if target.project_id == project_id
            and target.kind is kind
            and target.reference == reference
        )


class _CrossProjectCatalog:
    def lookup(self, **_):
        return (
            ProjectTarget(
                project_id="other-project",
                workspace_id="workspace-1",
                kind=ProjectRevisionTargetKind.TASK,
                reference="task-1",
                project_version="v1",
            ),
        )


def _request(**overrides):
    values = dict(
        request_id="request-1",
        project_id="project-1",
        target_kind=ProjectRevisionTargetKind.TASK,
        target_reference="task-1",
        requested_change="change task",
        constraints={"priority": "normal"},
        expected_scope="downstream",
        base_project_version="v1",
        created_at=datetime(2026, 9, 28, tzinfo=timezone.utc),
        idempotency_key="idem-1",
        actor_id="user-1",
    )
    values.update(overrides)
    return ProjectChangeRequest(**values)


class ProjectChangeRequestTests(unittest.TestCase):
    def test_request_is_immutable_and_normalizes_constraints(self):
        request = _request(constraints={"z": "last", "a": "first"})
        self.assertEqual(request.constraints, (("a", "first"), ("z", "last")))
        with self.assertRaises(Exception):
            request.request_id = "changed"

    def test_required_revision_binding_is_validated(self):
        with self.assertRaises(ValueError):
            _request(base_project_version="")
        with self.assertRaises(ValueError):
            _request(idempotency_key="")


class TargetResolverTests(unittest.TestCase):
    def _target(self, **overrides):
        values = dict(
            project_id="project-1",
            workspace_id="workspace-1",
            kind=ProjectRevisionTargetKind.TASK,
            reference="task-1",
            project_version="v1",
        )
        values.update(overrides)
        return ProjectTarget(**values)

    def test_resolves_only_exact_current_target(self):
        resolver = TargetResolver(_Catalog(self._target()))
        result = resolver.resolve(
            _request(),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.RESOLVED)
        self.assertEqual(result.target.reference, "task-1")

    def test_not_found_is_explicit(self):
        resolver = TargetResolver(_Catalog())
        result = resolver.resolve(
            _request(),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.NOT_FOUND)

    def test_ambiguity_is_explicit(self):
        resolver = TargetResolver(
            _Catalog(self._target(), self._target())
        )
        result = resolver.resolve(
            _request(),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.AMBIGUOUS)

    def test_cross_project_is_fail_closed(self):
        resolver = TargetResolver(_CrossProjectCatalog())
        result = resolver.resolve(
            _request(),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.CROSS_PROJECT)

    def test_workspace_boundary_is_enforced(self):
        resolver = TargetResolver(_Catalog(self._target(workspace_id="workspace-2")))
        result = resolver.resolve(
            _request(),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.OUTSIDE_WORKSPACE)

    def test_stale_target_version_is_explicit(self):
        resolver = TargetResolver(_Catalog(self._target(project_version="v0")))
        result = resolver.resolve(
            _request(),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.STALE_REFERENCE)

    def test_stale_request_base_version_is_explicit(self):
        resolver = TargetResolver(_Catalog(self._target()))
        result = resolver.resolve(
            _request(base_project_version="v0"),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.STALE_REFERENCE)

    def test_relative_target_path_rejects_workspace_escape(self):
        with self.assertRaises(ValueError):
            self._target(relative_path="../outside.py")

    def test_resolver_does_not_fuzzy_match(self):
        resolver = TargetResolver(_Catalog(self._target(reference="task-10")))
        result = resolver.resolve(
            _request(target_reference="task-1"),
            workspace_id="workspace-1",
            current_project_version="v1",
        )
        self.assertEqual(result.status, TargetResolutionStatus.NOT_FOUND)


if __name__ == "__main__":
    unittest.main()

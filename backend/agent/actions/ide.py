from __future__ import annotations

import platform
from pathlib import Path

from agent.actions.models import Action, ActionRequest, ActionResult
from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager


class IdeAction(Action):
    """Launch an allowlisted IDE for a workspace project on macOS."""

    name = "ide"
    _ALLOWED_IDES = frozenset({"android_studio"})
    _OPEN_EXECUTABLE = "/usr/bin/open"
    _ANDROID_STUDIO_APP = "Android Studio"
    _MAX_TIMEOUT_SECONDS = 60

    def __init__(
        self,
        process_manager: ProcessManager,
        workspace_manager: WorkspaceManager,
    ):
        self._process_manager = process_manager
        self._workspace_manager = workspace_manager

    def execute(self, request: ActionRequest) -> ActionResult:
        ide = request.parameters.get("ide")
        project_path = request.parameters.get("project_path", ".")
        timeout = request.parameters.get("timeout", 30)

        if ide not in self._ALLOWED_IDES:
            return ActionResult(False, "IDE is not allowed")
        if platform.system() != "Darwin":
            return ActionResult(False, "IDE launch is supported only on macOS")
        if not isinstance(project_path, str) or not project_path.strip():
            return ActionResult(False, "IDE project path must be a string")
        if (
            not isinstance(timeout, int)
            or isinstance(timeout, bool)
            or timeout <= 0
            or timeout > self._MAX_TIMEOUT_SECONDS
        ):
            return ActionResult(False, "Invalid IDE launch timeout")

        workspace = self._workspace_manager.get_workspace()
        if workspace is None:
            return ActionResult(False, "Workspace is not configured")

        root = Path(workspace).expanduser().resolve()
        lexical_target = root / project_path
        try:
            self._workspace_manager._reject_symlink_components(lexical_target)
            target = lexical_target.resolve()
            target.relative_to(root)
        except (OSError, ValueError):
            return ActionResult(False, "IDE project path is outside workspace")

        if not target.exists() or not target.is_dir():
            return ActionResult(False, "IDE project path is not a directory")

        result = self._process_manager.run(
            self._OPEN_EXECUTABLE,
            ["-a", self._ANDROID_STUDIO_APP, str(target)],
            root,
            timeout,
        )
        return ActionResult(
            result.success,
            result.message,
            {
                "ide": ide,
                "project_path": str(target),
                "executable": self._OPEN_EXECUTABLE,
                "arguments": ["-a", self._ANDROID_STUDIO_APP, str(target)],
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.return_code,
                "timed_out": result.timed_out,
                "cancelled": result.cancelled,
            },
        )

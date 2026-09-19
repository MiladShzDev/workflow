"""Bounded terminal/process interaction boundary for Computer Use.

ProcessManager remains the sole local-process execution authority.
This boundary validates Computer Use intent and delegates exactly once.
"""

from __future__ import annotations

from pathlib import Path

from agent.process_manager import ProcessManager, ProcessResult
from agent.workspace import WorkspaceManager


class TerminalProcessRequest:
    """Validated input for a bounded local process operation."""

    __slots__ = ("executable", "arguments", "cwd", "timeout_seconds")

    def __init__(
        self,
        executable: str,
        arguments: list[str] | None = None,
        cwd: str = ".",
        timeout_seconds: int = 120,
    ) -> None:
        self.executable = executable
        self.arguments = list(arguments or [])
        self.cwd = cwd
        self.timeout_seconds = timeout_seconds


class TerminalProcessBoundary:
    """Validate terminal/process intent before delegating to ProcessManager."""

    _ALLOWED_EXECUTABLES = frozenset({"flutter", "dart"})
    _MAX_TIMEOUT_SECONDS = ProcessManager.MAX_TIMEOUT_SECONDS

    def __init__(
        self,
        process_manager: ProcessManager,
        workspace_manager: WorkspaceManager,
    ) -> None:
        self._process_manager = process_manager
        self._workspace_manager = workspace_manager

    def execute(self, request: TerminalProcessRequest) -> ProcessResult:
        if not isinstance(request.executable, str) or request.executable not in self._ALLOWED_EXECUTABLES:
            return self._failure("Process executable is not allowed")
        if not isinstance(request.arguments, list) or not all(
            isinstance(argument, str) for argument in request.arguments
        ):
            return self._failure("Process arguments must be a list of strings")
        if not isinstance(request.cwd, str) or not request.cwd.strip():
            return self._failure("Process cwd must be a string")
        if (
            not isinstance(request.timeout_seconds, int)
            or isinstance(request.timeout_seconds, bool)
            or request.timeout_seconds <= 0
            or request.timeout_seconds > self._MAX_TIMEOUT_SECONDS
        ):
            return self._failure("Invalid process timeout")

        workspace = self._workspace_manager.get_workspace()
        if workspace is None:
            return self._failure("Workspace is not configured")

        root = Path(workspace).expanduser().resolve()
        lexical_target = root / request.cwd
        try:
            self._workspace_manager._reject_symlink_components(lexical_target)
            target = lexical_target.resolve()
            target.relative_to(root)
        except (OSError, ValueError):
            return self._failure("Process working directory is outside workspace")

        if not target.exists() or not target.is_dir():
            return self._failure("Process working directory is not a directory")

        return self._process_manager.run(
            request.executable,
            list(request.arguments),
            target,
            request.timeout_seconds,
        )

    @staticmethod
    def _failure(message: str) -> ProcessResult:
        return ProcessResult(False, message, "", "", None)

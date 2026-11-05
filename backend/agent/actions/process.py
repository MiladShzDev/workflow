from pathlib import Path

from agent.actions.models import Action, ActionRequest, ActionResult
from agent.process_manager import ProcessManager
from agent.workspace import WorkspaceManager


class ProcessAction(Action):
    name = "process"
    _ALLOWED_EXECUTABLES = frozenset({"flutter", "dart"})

    def __init__(self, process_manager: ProcessManager, workspace_manager: WorkspaceManager):
        self._process_manager = process_manager
        self._workspace_manager = workspace_manager

    def execute(self, request: ActionRequest) -> ActionResult:
        executable = request.parameters.get("executable")
        arguments = request.parameters.get("arguments", [])
        cwd = request.parameters.get("cwd", ".")
        timeout = request.parameters.get("timeout", 120)
        if executable not in self._ALLOWED_EXECUTABLES:
            return ActionResult(False, "Process executable is not allowed")
        if not isinstance(arguments, list) or not all(isinstance(arg, str) for arg in arguments):
            return ActionResult(False, "Process arguments must be a list of strings")
        if not isinstance(cwd, str):
            return ActionResult(False, "Process cwd must be a string")
        if not isinstance(timeout, int) or isinstance(timeout, bool):
            return ActionResult(False, "Invalid process timeout")
        workspace = self._workspace_manager.get_workspace()
        if workspace is None:
            return ActionResult(False, "Workspace is not configured")
        root = Path(workspace).expanduser().resolve()
        lexical_target = root / cwd
        try:
            self._workspace_manager._reject_symlink_components(lexical_target)
        except ValueError as exc:
            return ActionResult(False, str(exc))
        target = lexical_target.resolve()
        try:
            target.relative_to(root)
        except ValueError:
            return ActionResult(False, "Process working directory is outside workspace")
        if not target.exists() or not target.is_dir():
            return ActionResult(False, "Process working directory is not a directory")
        capture_run = getattr(
            self._process_manager, "run_with_terminal_evidence", None
        )
        if callable(capture_run):
            result = capture_run(executable, arguments, target, timeout)
        else:
            # Non-ProcessManager test doubles retain the original run() contract;
            # only the trusted ProcessManager wrapper can opt into evidence capture.
            result = self._process_manager.run(executable, arguments, target, timeout)
        return ActionResult(
            result.success,
            result.message,
            {
                "executable": executable,
                "arguments": list(arguments),
                "cwd": str(target),
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.return_code,
                "timed_out": result.timed_out,
                "cancelled": result.cancelled,
            },
        )

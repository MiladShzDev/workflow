import shlex
import subprocess
from pathlib import Path


class CommandExecutor:

    ALLOWED_COMMANDS = {
        "ls",
        "pwd",
        "echo",
        "printf",
        "cat",
        "mkdir",
        "touch",
        "find",
        "grep",
    }

    BLOCKED_COMMANDS = {
        "rm",
        "sudo",
        "shutdown",
        "reboot",
        "mkfs",
        "dd",
        "chmod",
        "chown",
    }

    BLOCKED_TOKENS = {
        ";",
        "&&",
        "||",
        "|",
        ">",
        ">>",
        "<",
        "<<",
        "`",
    }

    BLOCKED_ARGUMENTS = {
        "-delete",
        "-exec",
        "-execdir",
        "-ok",
        "-okdir",
    }

    def is_allowed(
        self,
        command: str,
    ) -> bool:

        command = command.strip()

        if not command:
            return False

        if any(
            token in command
            for token in self.BLOCKED_TOKENS
        ):
            return False

        if "$(" in command or "${" in command:
            return False

        try:
            parts = shlex.split(command)
        except ValueError:
            return False

        if not parts:
            return False

        executable = parts[0]

        if executable in self.BLOCKED_COMMANDS:
            return False

        if executable not in self.ALLOWED_COMMANDS:
            return False

        if any(
            argument in self.BLOCKED_ARGUMENTS
            for argument in parts[1:]
        ):
            return False

        return True

    def validate_workspace_arguments(
        self,
        command: str,
        workspace: Path,
    ) -> bool:
        """Validate command arguments against the configured workspace.

        This is intentionally separate from ``is_allowed`` because command
        allowlisting is independent from the runtime workspace boundary.
        """
        if not workspace.is_absolute():
            return False

        try:
            workspace = workspace.resolve()
            parts = shlex.split(command.strip())
        except (OSError, ValueError):
            return False

        if not parts:
            return False

        executable = parts[0]
        arguments = parts[1:]

        if executable in {"pwd", "echo", "printf"}:
            return True

        if executable in {"ls", "cat", "touch", "mkdir"}:
            return all(
                self._is_workspace_path_argument(argument, workspace)
                for argument in arguments
                if not argument.startswith("-")
            )

        if executable == "find":
            return self._validate_find_arguments(arguments, workspace)

        if executable == "grep":
            return self._validate_grep_arguments(arguments, workspace)

        return False

    @staticmethod
    def _is_workspace_path_argument(
        argument: str,
        workspace: Path,
    ) -> bool:
        if not argument or argument.startswith("-"):
            return True

        try:
            requested = (workspace / argument).resolve()
            requested.relative_to(workspace)
        except (OSError, ValueError):
            return False

        return True

    @classmethod
    def _validate_find_arguments(
        cls,
        arguments: list[str],
        workspace: Path,
    ) -> bool:
        for argument in arguments:
            if argument in cls.BLOCKED_ARGUMENTS:
                return False

            if argument.startswith("-"):
                break

            if not cls._is_workspace_path_argument(argument, workspace):
                return False

        return True

    @classmethod
    def _validate_grep_arguments(
        cls,
        arguments: list[str],
        workspace: Path,
    ) -> bool:
        # grep's first non-option argument is normally the pattern, so only
        # path-like arguments are boundary-checked here. Absolute paths and
        # traversal syntax are rejected regardless of whether they are used as
        # a pattern or a file operand.
        for argument in arguments:
            if argument in {"-e", "--regexp", "-f", "--file"}:
                continue

            if argument.startswith("/"):
                return False

            if argument == ".." or argument.startswith("../"):
                return False

        if not arguments:
            return True

        # Resolve existing relative file operands to catch symlink escapes.
        for argument in arguments[1:]:
            if argument.startswith("-"):
                continue

            if not cls._is_workspace_path_argument(argument, workspace):
                return False

        return True

    def execute(
        self,
        command: str,
        cwd: str | None = None,
        timeout: int = 30,
    ) -> dict:

        command = command.strip()

        if not command:
            return {
                "success": False,
                "message": "Command cannot be empty",
                "stdout": "",
                "stderr": "",
                "return_code": None,
            }

        if not self.is_allowed(command):
            return {
                "success": False,
                "message": "Command is not allowed",
                "stdout": "",
                "stderr": "",
                "return_code": None,
            }

        try:
            parts = shlex.split(command)

            process = subprocess.run(
                parts,
                shell=False,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )

            return {
                "success": process.returncode == 0,
                "message": (
                    "Command executed successfully"
                    if process.returncode == 0
                    else "Command execution failed"
                ),
                "stdout": process.stdout,
                "stderr": process.stderr,
                "return_code": process.returncode,
            }

        except subprocess.TimeoutExpired as exc:
            return {
                "success": False,
                "message": "Command execution timed out",
                "stdout": exc.stdout or "",
                "stderr": exc.stderr or "",
                "return_code": None,
            }

        except OSError as exc:
            return {
                "success": False,
                "message": str(exc),
                "stdout": "",
                "stderr": "",
                "return_code": None,
            }

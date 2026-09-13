import shlex
import subprocess
from pathlib import Path


class CommandExecutor:

    ALLOWED_COMMANDS = {
        "ls", "pwd", "echo", "printf", "cat", "mkdir", "touch", "find", "grep",
    }

    BLOCKED_COMMANDS = {
        "rm", "sudo", "shutdown", "reboot", "mkfs", "dd", "chmod", "chown",
    }

    BLOCKED_TOKENS = {
        ";", "&&", "||", "|", ">", ">>", "<", "<<", "`",
    }

    BLOCKED_ARGUMENTS = {
        "-delete", "-exec", "-execdir", "-ok", "-okdir",
    }

    def is_allowed(self, command: str) -> bool:
        command = command.strip()
        if not command:
            return False
        if any(token in command for token in self.BLOCKED_TOKENS):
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
        if executable in self.BLOCKED_COMMANDS or executable not in self.ALLOWED_COMMANDS:
            return False
        if any(argument in self.BLOCKED_ARGUMENTS for argument in parts[1:]):
            return False
        return True

    def validate_workspace_arguments(self, command: str, workspace: Path) -> bool:
        """Validate command arguments against the configured workspace."""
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
    def _is_workspace_path_argument(argument: str, workspace: Path) -> bool:
        if not argument or argument.startswith("-"):
            return True
        try:
            requested = (workspace / argument).resolve()
            requested.relative_to(workspace)
        except (OSError, ValueError):
            return False
        return True

    @classmethod
    def _validate_find_arguments(cls, arguments: list[str], workspace: Path) -> bool:
        for argument in arguments:
            if argument in cls.BLOCKED_ARGUMENTS:
                return False
            if argument.startswith("-"):
                break
            if not cls._is_workspace_path_argument(argument, workspace):
                return False
        return True

    @classmethod
    def _validate_grep_arguments(cls, arguments: list[str], workspace: Path) -> bool:
        for argument in arguments:
            if argument in {"-e", "--regexp", "-f", "--file"}:
                continue
            if argument.startswith("/"):
                return False
            if argument == ".." or argument.startswith("../"):
                return False

        if not arguments:
            return True

        for argument in arguments[1:]:
            if argument.startswith("-"):
                continue
            if not cls._is_workspace_path_argument(argument, workspace):
                return False
        return True

    @staticmethod
    def _validate_cwd(cwd: str | None, workspace: Path) -> str | None:
        workspace = workspace.resolve()
        target = workspace if cwd is None else Path(cwd)
        if not target.is_absolute():
            target = workspace / target
        try:
            target = target.resolve()
            target.relative_to(workspace)
        except (OSError, ValueError):
            raise ValueError("Command working directory is outside workspace")

        current = workspace
        try:
            relative = target.relative_to(workspace)
        except ValueError as exc:
            raise ValueError("Command working directory is outside workspace") from exc
        for component in relative.parts:
            current = current / component
            if current.is_symlink():
                raise ValueError("Command working directory cannot use symlinks")

        if not target.exists() or not target.is_dir():
            raise ValueError("Command working directory is not a directory")
        return str(target)

    def execute(
        self,
        command: str,
        cwd: str | None = None,
        timeout: int = 30,
        workspace: Path | None = None,
    ) -> dict:
        command = command.strip()
        if not command:
            return {
                "success": False, "message": "Command cannot be empty",
                "stdout": "", "stderr": "", "return_code": None,
            }

        if not self.is_allowed(command):
            return {
                "success": False, "message": "Command is not allowed",
                "stdout": "", "stderr": "", "return_code": None,
            }

        execution_cwd = cwd
        if workspace is not None:
            try:
                workspace = workspace.resolve()
                if not self.validate_workspace_arguments(command, workspace):
                    raise ValueError("Command path is outside workspace")
                execution_cwd = self._validate_cwd(cwd, workspace)
            except (OSError, ValueError) as exc:
                return {
                    "success": False, "message": str(exc),
                    "stdout": "", "stderr": "", "return_code": None,
                }

        try:
            parts = shlex.split(command)
            process = subprocess.run(
                parts,
                shell=False,
                cwd=execution_cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return {
                "success": process.returncode == 0,
                "message": "Command executed successfully" if process.returncode == 0 else "Command execution failed",
                "stdout": process.stdout,
                "stderr": process.stderr,
                "return_code": process.returncode,
            }
        except subprocess.TimeoutExpired as exc:
            return {
                "success": False, "message": "Command execution timed out",
                "stdout": exc.stdout or "", "stderr": exc.stderr or "", "return_code": None,
            }
        except OSError as exc:
            return {
                "success": False, "message": str(exc),
                "stdout": "", "stderr": "", "return_code": None,
            }

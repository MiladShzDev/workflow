import shlex
import subprocess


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
        "-exec",
        "-execdir",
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

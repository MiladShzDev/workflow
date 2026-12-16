"""Fail-closed macOS Seatbelt boundary for offline Diffusers package execution.

This runner is deliberately separate from the general Runtime subprocess runner.
It is only suitable for the macOS offline bundle path and refuses to execute
anything unless the OS sandbox preflight succeeds for the exact private staging
directory. A sandbox startup failure is a hard installation blocker.
"""
from __future__ import annotations

import os
import signal
import stat
import subprocess
import sys
import sysconfig
import threading
import time
from collections.abc import Callable
from pathlib import Path


class DiffusersOfflineIsolationError(RuntimeError):
    """The required no-network package-execution boundary is unavailable."""

    def __init__(
        self,
        reason: str,
        *,
        returncode: int | None = None,
        stderr_excerpt: str | None = None,
    ) -> None:
        super().__init__(reason)
        self.reason = reason
        self.returncode = returncode
        self.signal_name = (
            signal.Signals(-returncode).name
            if isinstance(returncode, int) and returncode < 0
            else None
        )
        self.stderr_excerpt = stderr_excerpt


_SANDBOX_EXEC = Path("/usr/bin/sandbox-exec")
_TRUE = Path("/usr/bin/true")
_MAX_TIMEOUT_SECONDS = 600
_MAX_PREFLIGHT_STDERR_BYTES = 8192


def _bounded_stderr_excerpt(value: bytes | str | None) -> str | None:
    """Retain a small diagnostic excerpt without exposing unbounded output."""
    if value is None:
        return None
    raw = value.encode("utf-8", errors="replace") if isinstance(value, str) else value
    if not isinstance(raw, bytes) or not raw:
        return None
    return raw[:_MAX_PREFLIGHT_STDERR_BYTES].decode("utf-8", errors="replace")


def _validated_stage_root(value: str | os.PathLike[str]) -> Path:
    stage = Path(value)
    if not stage.is_absolute() or stage.is_symlink() or not stage.is_dir():
        raise DiffusersOfflineIsolationError("diffusers_offline_isolation_stage_unsafe")
    try:
        resolved = stage.resolve(strict=True)
        metadata = resolved.stat()
    except (OSError, RuntimeError) as exc:
        raise DiffusersOfflineIsolationError(
            "diffusers_offline_isolation_stage_unsafe"
        ) from exc
    if not stat.S_ISDIR(metadata.st_mode) or metadata.st_mode & 0o077:
        raise DiffusersOfflineIsolationError("diffusers_offline_isolation_stage_permissions")
    return resolved


def _normalize_staging_path(value: str, stage_root: Path) -> str:
    """Use the canonical staging path for absolute paths contained by staging."""
    candidate = Path(value)
    if not candidate.is_absolute():
        return value
    try:
        resolved = candidate.resolve(strict=False)
        resolved.relative_to(stage_root)
    except (OSError, RuntimeError, ValueError):
        return value
    return str(resolved)


def _symlink_components(value: str | os.PathLike[str]) -> tuple[Path, ...]:
    """Return exact symlink vnode paths in an absolute path's component chain."""
    path = Path(os.path.abspath(value))
    current = Path(path.anchor)
    symlinks: list[Path] = []
    for component in path.parts[1:]:
        current = current / component
        try:
            metadata = current.lstat()
        except OSError:
            continue
        if stat.S_ISLNK(metadata.st_mode):
            symlinks.append(current)
    return tuple(symlinks)


def _verified_homebrew_opt_bin_executable(
    base_prefix: Path,
    base_executable: Path,
    resolved_base_executable: Path,
) -> Path | None:
    """Return Homebrew's exact opt/bin alias only when it targets base Python."""
    # Derive the Homebrew formula from the resolved executable, not
    # base_prefix: CPython may retain the lexical /opt/... prefix even though
    # the executable itself resolves into Cellar.
    parents = resolved_base_executable.parents
    cellar_index = next(
        (index for index, parent in enumerate(parents) if parent.name == "Cellar"),
        None,
    )
    if cellar_index is None or cellar_index < 2 or cellar_index + 1 >= len(parents):
        return None

    formula_name = parents[cellar_index - 1].name
    formula_root = parents[cellar_index - 2]
    resolved_formula_root = formula_root

    # Preserve the caller's lexical Homebrew prefix for the public alias.
    # macOS may canonicalize /var/... to /private/var/... during resolve();
    # that must not rewrite the alias path returned to the sandbox profile.
    base_prefix_parents = base_prefix.parents
    opt_index = next(
        (index for index, parent in enumerate(base_prefix_parents) if parent.name == "opt"),
        None,
    )
    if opt_index is not None and opt_index > 0:
        homebrew_prefix = base_prefix_parents[opt_index].parent
        prefix_formula = base_prefix_parents[opt_index - 1].name
        if prefix_formula != formula_name:
            return None
        formula_alias = homebrew_prefix / "opt" / formula_name
    else:
        lexical_parents = base_executable.parents
        lexical_cellar_index = next(
            (
                index
                for index, parent in enumerate(lexical_parents)
                if parent.name == "Cellar"
            ),
            None,
        )
        if (
            lexical_cellar_index is None
            or lexical_cellar_index < 2
            or lexical_cellar_index + 1 >= len(lexical_parents)
            or lexical_parents[lexical_cellar_index - 1].name != formula_name
        ):
            return None
        homebrew_prefix = lexical_parents[lexical_cellar_index + 1]
        formula_alias = homebrew_prefix / "opt" / formula_name

    if not formula_alias.is_symlink():
        return None
    try:
        resolved_prefix = base_prefix.resolve(strict=True)
        resolved_prefix.relative_to(resolved_formula_root)
        resolved_formula = formula_alias.resolve(strict=True)
        if resolved_formula != resolved_formula_root:
            return None
        candidate = formula_alias / "bin" / base_executable.name
        if not candidate.is_absolute():
            return None
        if candidate.resolve(strict=True) != resolved_base_executable:
            return None
    except (OSError, RuntimeError, ValueError):
        return None
    return candidate


def _profile(stage_root: Path, *, include_host_python: bool = False) -> str:
    """Deny by default; permit system/runtime reads and writes only under staging."""
    read_roots = [
        Path("/System"),
        Path("/usr"),
        Path("/Library/Apple/System/Library"),
        Path("/Library/Apple"),
        Path("/Library/Filesystems/NetFSPlugins"),
        Path("/Library/Preferences/Logging"),
        Path("/private/var/db/DarwinDirectory/local/recordStore.data"),
        Path("/private/var/db/timezone"),
        Path("/Library/Preferences"),
        Path("/var/db"),
        Path("/private/var/db"),
        Path("/etc"),
        Path("/private/etc"),
        stage_root,
    ]
    host_executable_paths: list[Path] = []
    host_executable_files: list[Path] = []
    host_executable_read_files: list[Path] = []
    host_executable_metadata_paths: set[Path] = set()
    host_executable_file_metadata_paths: set[Path] = set()
    # Seatbelt must permit directory metadata traversal to the private stage;
    # this grants no reads of directory contents and no writes outside stage.
    host_executable_metadata_paths.update(stage_root.parents)
    if include_host_python:
        # Keep both the lexical launcher path (which execvp traverses, and
        # which may be a venv symlink) and its resolved target readable.
        lexical_executable = Path(os.path.abspath(sys.executable))
        host_executable_files.append(lexical_executable)
        host_executable_paths.extend(
            (lexical_executable, lexical_executable.parent)
        )
        host_executable_metadata_paths.update(lexical_executable.parents)
        try:
            resolved_executable = lexical_executable.resolve(strict=True)
            host_executable_files.append(resolved_executable)
            host_executable_paths.extend(
                (resolved_executable, resolved_executable.parent)
            )
            host_executable_metadata_paths.update(resolved_executable.parents)
        except (OSError, RuntimeError) as exc:
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_python_path_unavailable"
            ) from exc

        # venv copies sys._base_executable, which may be a Homebrew opt
        # symlink distinct from sys.executable. Allow only that exact file
        # and its resolved target, not the surrounding Homebrew tree.
        base_executable_value = getattr(sys, "_base_executable", None)
        if isinstance(base_executable_value, str) and base_executable_value:
            base_executable = Path(os.path.abspath(base_executable_value))
            try:
                resolved_base_executable = base_executable.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise DiffusersOfflineIsolationError(
                    "diffusers_offline_isolation_python_path_unavailable"
                ) from exc
            host_executable_file_metadata_paths.update(
                (lexical_executable, resolved_executable, base_executable, resolved_base_executable)
            )
            for candidate_path in (
                lexical_executable,
                resolved_executable,
                base_executable,
                resolved_base_executable,
            ):
                host_executable_file_metadata_paths.update(
                    _symlink_components(candidate_path)
                )
            for exact_file in (base_executable, resolved_base_executable):
                if exact_file not in host_executable_files:
                    host_executable_files.append(exact_file)
                if exact_file not in host_executable_read_files:
                    host_executable_read_files.append(exact_file)
            host_executable_metadata_paths.update(base_executable.parents)
            host_executable_metadata_paths.update(resolved_base_executable.parents)

            # CPython's venv bootstrap may use either sysconfig's BINDIR
            # executable or Homebrew's formula-prefix/bin alias. Admit only
            # exact paths that resolve to this already verified base binary.
            configured_executables: list[Path] = []
            bindir_value = sysconfig.get_config_var("BINDIR")
            if isinstance(bindir_value, str) and bindir_value:
                bindir = Path(bindir_value)
                if bindir.is_absolute():
                    configured_executables.append(bindir / base_executable.name)

            homebrew_opt_bin = _verified_homebrew_opt_bin_executable(
                Path(sys.base_prefix),
                base_executable,
                resolved_base_executable,
            )
            if homebrew_opt_bin is not None:
                configured_executables.append(homebrew_opt_bin)

            for configured_executable in dict.fromkeys(configured_executables):
                try:
                    resolved_configured = configured_executable.resolve(strict=True)
                except (OSError, RuntimeError):
                    continue
                if resolved_configured != resolved_base_executable:
                    continue
                host_executable_files.append(configured_executable)
                host_executable_read_files.append(configured_executable)
                host_executable_file_metadata_paths.add(configured_executable)
                # Exact symlink vnodes need metadata grants in addition to
                # directory-only ancestor traversal. Never grant their subtrees.
                host_executable_file_metadata_paths.update(
                    _symlink_components(configured_executable)
                )
                host_executable_metadata_paths.update(configured_executable.parents)

                if (
                    homebrew_opt_bin is not None
                    and configured_executable == homebrew_opt_bin
                ):
                    # The opt alias resolves first to the formula root, where
                    # Homebrew's bin/python is a second symlink to the
                    # framework executable. Seatbelt checks that intermediate
                    # vnode during venv --copies, so allow only this exact,
                    # independently verified path and its parent metadata.
                    formula_executable = (
                        configured_executable.parent.parent.resolve(strict=True)
                        / "bin"
                        / base_executable.name
                    )
                    if (
                        formula_executable.resolve(strict=True)
                        == resolved_base_executable
                    ):
                        host_executable_read_files.append(formula_executable)
                        host_executable_file_metadata_paths.add(
                            formula_executable
                        )
                        host_executable_file_metadata_paths.update(
                            _symlink_components(formula_executable)
                        )
                        host_executable_metadata_paths.update(
                            formula_executable.parents
                        )

        for candidate in (Path(sys.prefix), Path(sys.base_prefix), *host_executable_paths):
            try:
                resolved = candidate.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise DiffusersOfflineIsolationError(
                    "diffusers_offline_isolation_python_path_unavailable"
                ) from exc
            if candidate not in read_roots:
                read_roots.append(candidate)
            if resolved not in read_roots:
                read_roots.append(resolved)
    read_rules = ['(literal "/dev/null")']
    read_rules.extend(
        '(literal "' + str(path).replace("\\\\", "\\\\\\\\").replace('"', '\\"') + '")'
        for path in host_executable_read_files
    )
    for root in read_roots:
        escaped_root = str(root).replace("\\", "\\\\").replace('"', '\\"')
        read_rules.append(f'(subpath "{escaped_root}")')
    escaped_stage = str(stage_root).replace("\\", "\\\\").replace('"', '\\"')
    host_executable_map_rules = " ".join(
        '(literal "' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '")'
        for path in host_executable_files
    )
    host_executable_metadata_rules = " ".join(
        '(literal "' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '")'
        for path in sorted(host_executable_metadata_paths)
    )
    host_executable_file_metadata_rules = " ".join(
        '(literal "' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '")'
        for path in sorted(host_executable_file_metadata_paths)
    )
    return (
        "(version 1)\n"
        "(deny default)\n"
        "(allow process*)\n"
        "(allow process-exec "
        + f'(subpath "{escaped_stage}") '
        + (host_executable_map_rules + " " if include_host_python else "")
        + '(literal "/usr/bin/true"))\n'
        f"(allow file-read* {' '.join(read_rules)})\n"
        + (
            "(allow file-read-metadata (vnode-type DIRECTORY) "
            + host_executable_metadata_rules
            + ")\n"
            + (
                "(allow file-read-metadata "
                + host_executable_file_metadata_rules
                + ")\n"
                if host_executable_file_metadata_rules
                else ""
            )
            if include_host_python
            else ""
        )
        + '(allow file-read* file-test-existence (literal "/"))\n'
        "(allow file-map-executable "
        f'(subpath "{escaped_stage}") '
        + (host_executable_map_rules + " " if include_host_python else "")
        + '(subpath "/Library/Apple/System/Library/Frameworks") '
        '(subpath "/Library/Apple/System/Library/PrivateFrameworks") '
        '(subpath "/Library/Apple/usr/lib") '
        '(subpath "/System/Library/Extensions") '
        '(subpath "/System/Library/Frameworks") '
        '(subpath "/System/Library/PrivateFrameworks") '
        '(subpath "/System/Library/SubFrameworks") '
        '(subpath "/usr/lib"))\n'
        f'(allow file-write* (subpath "{escaped_stage}") (literal "/dev/null"))\n'
        "(allow sysctl-read)\n"
        "(deny network*)\n"
    )


def _validate_command_executable(command: list[str], stage_root: Path) -> None:
    """Allow only the host interpreter or a non-symlink interpreter inside staging."""
    executable = Path(command[0])
    if not executable.is_absolute():
        raise DiffusersOfflineIsolationError(
            "diffusers_offline_isolation_command_invalid"
        )

    host_executable = Path(os.path.abspath(sys.executable))
    lexical_executable = Path(os.path.abspath(executable))
    if lexical_executable == host_executable:
        return

    try:
        if lexical_executable.is_symlink():
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_command_invalid"
            )
        resolved_executable = lexical_executable.resolve(strict=True)
        resolved_executable.relative_to(stage_root)
        metadata = resolved_executable.stat()
    except DiffusersOfflineIsolationError:
        raise
    except (OSError, RuntimeError, ValueError) as exc:
        raise DiffusersOfflineIsolationError(
            "diffusers_offline_isolation_command_invalid"
        ) from exc

    if not stat.S_ISREG(metadata.st_mode) or not os.access(resolved_executable, os.X_OK):
        raise DiffusersOfflineIsolationError(
            "diffusers_offline_isolation_command_invalid"
        )


class DiffusersOfflineSandboxRunner:
    """Run trusted bootstrap and untrusted wheel code under network-denying Seatbelt."""

    @classmethod
    def preflight(cls, stage_root: str | os.PathLike[str]) -> None:
        stage = _validated_stage_root(stage_root)
        if (
            sys.platform != "darwin"
            or os.name != "posix"
            or not _SANDBOX_EXEC.is_file()
            or not os.access(_SANDBOX_EXEC, os.X_OK)
            or not _TRUE.is_file()
            or not os.access(_TRUE, os.X_OK)
        ):
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_unavailable"
            )
        try:
            completed = subprocess.run(
                [
                    str(_SANDBOX_EXEC),
                    "-p",
                    # Preflight the exact read policy used for package commands;
                    # a weaker profile would not validate the real execution boundary.
                    _profile(stage, include_host_python=True),
                    str(_TRUE),
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                env={"PATH": os.defpath, "HOME": str(stage), "TMPDIR": str(stage)},
                shell=False,
                check=False,
                timeout=10,
                cwd=stage,
            )
        except subprocess.TimeoutExpired as exc:
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_preflight_failed",
                stderr_excerpt=_bounded_stderr_excerpt(exc.stderr),
            ) from exc
        except OSError as exc:
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_preflight_failed"
            ) from exc
        if completed.returncode != 0:
            # Preserve the stable failure code and signal while retaining a
            # bounded sandbox-exec diagnostic for local investigation.
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_preflight_failed",
                returncode=completed.returncode,
                stderr_excerpt=_bounded_stderr_excerpt(completed.stderr),
            )

    @classmethod
    def run(
        cls,
        command: list[str],
        *,
        stage_root: str | os.PathLike[str],
        env: dict[str, str],
        timeout_seconds: int,
        cancelled: Callable[[], bool] | None = None,
        capture_stderr: bool = False,
    ) -> None:
        if (
            not isinstance(command, list)
            or not command
            or any(
                not isinstance(item, str) or not item or "\\x00" in item
                for item in command
            )
            or type(capture_stderr) is not bool
            or not isinstance(env, dict)
            or not set(env).issubset({
                "PATH", "HOME", "TMPDIR", "PIP_CONFIG_FILE", "PIP_NO_INDEX",
                "PIP_DISABLE_PIP_VERSION_CHECK", "PYTHONNOUSERSITE", "PYTHONPATH",
                "LC_ALL", "VIRTUAL_ENV",
            })
            or any(
                not isinstance(key, str) or not isinstance(value, str)
                for key, value in env.items()
            )
            or isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, int)
            or not 1 <= timeout_seconds <= _MAX_TIMEOUT_SECONDS
        ):
            raise DiffusersOfflineIsolationError("diffusers_offline_isolation_command_invalid")
        stage = _validated_stage_root(stage_root)
        _validate_command_executable(command, stage)
        # Normalize only absolute paths that resolve inside the private stage.
        # macOS commonly exposes temporary directories through /var -> /private/var;
        # passing the alias to Python makes it traverse a path not covered by the
        # canonical Seatbelt vnode metadata rules.
        command_to_execute = [
            _normalize_staging_path(item, stage) for item in command
        ]
        host_executable = Path(os.path.abspath(sys.executable))
        if Path(os.path.abspath(command[0])) == host_executable:
            # Execute the resolved target directly. Seatbelt's execvp path
            # traversal through a venv launcher symlink can be denied even
            # when the launcher and target are individually allowlisted.
            command_to_execute[0] = str(host_executable.resolve(strict=True))
        env_to_execute = dict(env)
        for key in ("HOME", "TMPDIR", "VIRTUAL_ENV"):
            value = env_to_execute.get(key)
            if value is not None:
                env_to_execute[key] = _normalize_staging_path(value, stage)
        cls.preflight(stage)
        stderr_pipe = subprocess.PIPE if capture_stderr else subprocess.DEVNULL
        try:
            process = subprocess.Popen(
                [
                    str(_SANDBOX_EXEC),
                    "-p",
                    _profile(stage, include_host_python=True),
                    *command_to_execute,
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=stderr_pipe,
                env=env_to_execute,
                shell=False,
                start_new_session=True,
                cwd=stage,
            )
        except OSError as exc:
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_process_start_failed"
            ) from exc

        stderr_bytes = bytearray()
        stderr_thread = None
        if capture_stderr and process.stderr is not None:
            def drain_stderr() -> None:
                while True:
                    chunk = process.stderr.read(1024)
                    if not chunk:
                        return
                    remaining = 8192 - len(stderr_bytes)
                    if remaining > 0:
                        stderr_bytes.extend(chunk[:remaining])

            stderr_thread = threading.Thread(target=drain_stderr, daemon=True)
            stderr_thread.start()

        def finish_stderr_capture() -> str | None:
            if stderr_thread is None:
                return None
            stderr_thread.join(timeout=1)
            if stderr_thread.is_alive():
                return None
            if process.stderr is not None:
                process.stderr.close()
            return bytes(stderr_bytes).decode("utf-8", errors="replace")

        deadline = time.monotonic() + timeout_seconds
        while process.poll() is None:
            if cancelled is not None:
                try:
                    should_cancel = cancelled() is True
                except Exception as exc:
                    cls._kill_process(process)
                    finish_stderr_capture()
                    raise DiffusersOfflineIsolationError(
                        "diffusers_offline_isolation_cancellation_check_failed"
                    ) from exc
                if should_cancel:
                    cls._kill_process(process)
                    finish_stderr_capture()
                    raise DiffusersOfflineIsolationError(
                        "diffusers_offline_isolation_cancelled"
                    )
            if time.monotonic() >= deadline:
                cls._kill_process(process)
                finish_stderr_capture()
                raise DiffusersOfflineIsolationError(
                    "diffusers_offline_isolation_command_timeout"
                )
            time.sleep(0.1)
        stderr_excerpt = finish_stderr_capture()
        if process.returncode != 0:
            raise DiffusersOfflineIsolationError(
                "diffusers_offline_isolation_command_failed",
                returncode=process.returncode,
                stderr_excerpt=stderr_excerpt,
            )

    @staticmethod
    def _kill_process(process: subprocess.Popen) -> None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        process.wait()

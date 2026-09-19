from __future__ import annotations

import platform
import subprocess

from agent.computer_use.discovery import (
    ApplicationDescriptor,
    ApplicationDiscoveryRequest,
    ComputerDiscoveryAdapter,
    DiscoveryLimits,
    WindowDescriptor,
    WindowDiscoveryRequest,
)


class MacOSComputerDiscoveryAdapter(ComputerDiscoveryAdapter):
    @property
    def platform(self) -> str:
        return "macos"

    def list_applications(self, request: ApplicationDiscoveryRequest, limits: DiscoveryLimits, timeout_seconds: int) -> tuple[ApplicationDescriptor, ...]:
        self._require_macos()
        script = 'on run argv\nset wantedName to item 1 of argv\nset wantedBundle to item 2 of argv\ntell application "System Events"\nset rows to {}\nrepeat with p in application processes\nset n to name of p\nset b to bundle identifier of p\nif (wantedName is "" or n is wantedName) and (wantedBundle is "" or b is wantedBundle) then set end of rows to n & tab & b & tab & (unix id of p as text)\nend repeat\nend tell\nset AppleScript\'s text item delimiters to linefeed\nreturn rows as text\nend run'
        output = self._run(script, [request.name or "", request.bundle_id or ""], timeout_seconds)
        result = []
        for index, row in enumerate(output.splitlines()):
            parts = row.split("\\t")
            if len(parts) < 3:
                continue
            name = parts[0].strip()
            bundle_id = parts[1].strip()
            try:
                pid = int(parts[2].strip())
            except ValueError:
                continue
            if request.name and name != request.name:
                continue
            if request.bundle_id and bundle_id != request.bundle_id:
                continue
            result.append(ApplicationDescriptor(
                application_id=bundle_id or f"pid:{pid}",
                name=name[:limits.max_text_length],
                bundle_id=bundle_id[:limits.max_text_length] or None,
                pid=pid,
                running=True,
            ))
            if len(result) >= limits.max_applications:
                break
        result.sort(key=lambda item: (item.name.casefold(), item.application_id))
        return tuple(result)

    def list_windows(self, request: WindowDiscoveryRequest, limits: DiscoveryLimits, timeout_seconds: int) -> tuple[WindowDescriptor, ...]:
        self._require_macos()
        if not request.application_id:
            raise ValueError("Application id is required")
        if request.focused_only:
            raise ValueError("Focused-window filtering is not supported by the macOS discovery boundary")
        script = 'on run argv\nset wantedBundle to item 1 of argv\ntell application "System Events"\nrepeat with p in application processes\nif bundle identifier of p is wantedBundle then return (name of p) & tab & (unix id of p as text)\nend if\nend repeat\nend tell\nreturn ""\nend run'
        process_output = self._run(script, [request.application_id], timeout_seconds)
        if not process_output.strip():
            return ()
        rows = []
        for line in process_output.splitlines():
            parts = line.split("\\t")
            if len(parts) >= 2:
                rows.append((parts[0].strip(), parts[1].strip()))
        result = []
        for process_name, pid_text in rows[:1]:
            try:
                pid = int(pid_text)
            except ValueError:
                continue
            window_script = 'tell application "System Events" to get name of every window of application process id ' + str(pid)
            output = self._run(window_script, [], timeout_seconds)
            for index, title in enumerate(output.splitlines()):
                title = title.strip()
                if request.title and title != request.title:
                    continue
                if not title:
                    continue
                result.append(WindowDescriptor(
                    window_id=f"{request.application_id}:pid:{pid}:index:{index}",
                    application_id=request.application_id,
                    title=title[:limits.max_text_length],
                    metadata={"pid": pid, "application_name": process_name[:limits.max_text_length]},
                ))
                if len(result) >= limits.max_windows:
                    break
        result.sort(key=lambda item: (item.title.casefold(), item.window_id))
        return tuple(result)

    @staticmethod
    def _require_macos() -> None:
        if platform.system() != "Darwin":
            raise RuntimeError("macOS discovery is available only on macOS")

    @staticmethod
    def _run(script: str, arguments: list[str], timeout_seconds: int) -> str:
        try:
            completed = subprocess.run(
                ["osascript", "-e", script, "--", *arguments],
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("macOS discovery timed out") from exc
        except OSError as exc:
            raise RuntimeError(f"macOS discovery failed: {exc}") from exc
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            raise RuntimeError(detail or "macOS discovery failed")
        return completed.stdout

    @staticmethod
    def _escape_literal(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')

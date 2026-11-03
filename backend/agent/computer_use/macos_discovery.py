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
        script = 'on run argv\nset wantedName to item 1 of argv\nset wantedBundle to item 2 of argv\ntell application "System Events"\nset rows to {}\nrepeat with p in application processes\nset n to name of p\nset b to bundle identifier of p\nif (wantedName is "" or n is wantedName) and (wantedBundle is "" or b is wantedBundle) then set end of rows to n & tab & b & tab & (unix id of p as text)\nend repeat\nend tell\nset AppleScript\\'s text item delimiters to linefeed\nreturn rows as text\nend run'
        output = self._run(script, [request.name or "", request.bundle_id or ""], timeout_seconds)
        result = []
        for row in output.splitlines():
            parts = row.split("\t")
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
        result.sort(key=lambda item: (item.name.casefold(), item.application_id))
        return tuple(result[:limits.max_applications])

    def list_windows(self, request: WindowDiscoveryRequest, limits: DiscoveryLimits, timeout_seconds: int) -> tuple[WindowDescriptor, ...]:
        self._require_macos()
        if request.focused_only:
            raise ValueError("Focused-window filtering is not supported by the macOS discovery boundary")
        script = 'on run argv\ntell application "System Events"\nrepeat with p in application processes\nif bundle identifier of p is (item 1 of argv) then return (unix id of p as text)\nend if\nend repeat\nend tell\nreturn ""\nend run'
        process_output = self._run(script, [request.application_id], timeout_seconds)
        try:
            pid = int(process_output.strip())
        except ValueError:
            return ()
        swift = r'''
import Foundation
import CoreGraphics
let wantedPID = Int32(CommandLine.arguments.last ?? "") ?? -1
let options: CGWindowListOption = [.optionOnScreenOnly, .excludeDesktopElements]
let rows = CGWindowListCopyWindowInfo(options, kCGNullWindowID) as? [[String: Any]] ?? []
for row in rows {
    guard let owner = (row[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value,
          owner == wantedPID,
          let number = (row[kCGWindowNumber as String] as? NSNumber)?.uint32Value,
          let layer = (row[kCGWindowLayer as String] as? NSNumber)?.intValue,
          layer == 0 else { continue }
    let title = (row[kCGWindowName as String] as? String) ?? "Untitled Window"
    let safeTitle = title.replacingOccurrences(of: "\n", with: " ")
        .replacingOccurrences(of: "\t", with: " ")
    print("\(number)\t\(safeTitle)")
}
'''
        output = self._run_swift(swift, [str(pid)], timeout_seconds)
        result = []
        for row in output.splitlines():
            parts = row.split("\t", 1)
            if len(parts) != 2:
                continue
            window_id = parts[0].strip()
            title = parts[1].strip()
            if not window_id.isdigit() or not title:
                continue
            if request.title and title != request.title:
                continue
            result.append(WindowDescriptor(
                window_id=window_id,
                application_id=request.application_id,
                title=title[:limits.max_text_length],
                metadata={"pid": pid},
            ))
        result.sort(key=lambda item: (item.title.casefold(), int(item.window_id)))
        return tuple(result[:limits.max_windows])

    @staticmethod
    def _require_macos() -> None:
        if platform.system() != "Darwin":
            raise RuntimeError("macOS discovery is available only on macOS")

    @staticmethod
    def _run(script: str, arguments: list[str], timeout_seconds: int) -> str:
        try:
            completed = subprocess.run(
                ["osascript", "-e", script, "--", *arguments],
                check=False, capture_output=True, text=True,
                timeout=timeout_seconds, shell=False,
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
    def _run_swift(script: str, arguments: list[str], timeout_seconds: int) -> str:
        try:
            completed = subprocess.run(
                ["swift", "-e", script, *arguments],
                check=False, capture_output=True, text=True,
                timeout=timeout_seconds, shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("macOS window enumeration timed out") from exc
        except OSError as exc:
            raise RuntimeError(f"macOS window enumeration failed: {exc}") from exc
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            raise RuntimeError(detail or "macOS window enumeration failed")
        return completed.stdout

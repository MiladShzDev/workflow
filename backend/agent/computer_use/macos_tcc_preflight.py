"""Opt-in macOS TCC diagnostics for the Computer Use acceptance runbook.

The probe checks Accessibility trust in the Swift helper process. It never
requests Automation permission and never prompts unless the caller explicitly
sets request_accessibility_prompt=True.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import platform
from pathlib import Path
import subprocess
import sys
from typing import Callable, Sequence


_HELPER = Path(__file__).with_name("macos_tcc_preflight.swift")
_SWIFT = Path("/usr/bin/swift")
_TIMEOUT_SECONDS = 15
_EXPECTED_FIELDS = {
    "schema_version",
    "pid",
    "parent_pid",
    "process_path",
    "parent_process_path",
    "parent_bundle_identifier",
    "helper_script_path",
    "accessibility_trusted",
    "prompt_requested",
    "automation_status",
}


@dataclass(frozen=True, slots=True)
class MacOSTCCPreflightResult:
    pid: int
    parent_pid: int
    process_path: str | None
    parent_process_path: str | None
    parent_bundle_identifier: str | None
    helper_script_path: str
    accessibility_trusted: bool
    prompt_requested: bool
    automation_status: str


def inspect_macos_tcc(
    *,
    request_accessibility_prompt: bool = False,
    timeout_seconds: int = _TIMEOUT_SECONDS,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> MacOSTCCPreflightResult:
    """Inspect helper-process Accessibility trust without probing Apple Events."""
    if platform.system() != "Darwin":
        raise RuntimeError("macOS TCC preflight is available only on macOS")
    if type(request_accessibility_prompt) is not bool:
        raise ValueError("request_accessibility_prompt must be a boolean")
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 30:
        raise ValueError("timeout_seconds must be between 1 and 30")
    if _HELPER.is_symlink() or not _HELPER.is_file():
        raise RuntimeError("Trusted macOS TCC preflight helper is unavailable")
    if not _SWIFT.is_file():
        raise RuntimeError("The macOS Swift runtime is unavailable")

    command: list[str] = [str(_SWIFT), str(_HELPER)]
    if request_accessibility_prompt:
        command.append("--request-accessibility")
    try:
        completed = runner(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("macOS TCC preflight timed out") from exc
    except OSError as exc:
        raise RuntimeError("macOS TCC preflight helper could not be started") from exc
    if completed.returncode != 0:
        raise RuntimeError("macOS TCC preflight helper failed")
    if not isinstance(completed.stdout, str) or len(completed.stdout.encode("utf-8")) > 16_384:
        raise RuntimeError("macOS TCC preflight returned an invalid output size")
    try:
        payload = json.loads(completed.stdout)
    except (TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError("macOS TCC preflight returned invalid JSON") from exc
    if not isinstance(payload, dict) or set(payload) != _EXPECTED_FIELDS:
        raise RuntimeError("macOS TCC preflight returned an invalid result shape")
    if type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
        raise RuntimeError("macOS TCC preflight returned an unsupported schema version")

    for name in ("pid", "parent_pid"):
        if type(payload.get(name)) is not int or payload[name] <= 0:
            raise RuntimeError("macOS TCC preflight returned an invalid process identity")
    if (
        not isinstance(payload.get("process_path"), str)
        or not payload["process_path"]
        or len(payload["process_path"]) > 4096
    ):
        raise RuntimeError("macOS TCC preflight could not identify its helper process path")
    if payload.get("parent_process_path") is not None and (
        not isinstance(payload["parent_process_path"], str)
        or not payload["parent_process_path"]
        or len(payload["parent_process_path"]) > 4096
    ):
        raise RuntimeError("macOS TCC preflight returned an invalid parent process path")
    bundle_id = payload.get("parent_bundle_identifier")
    if bundle_id is not None and (
        not isinstance(bundle_id, str) or not bundle_id or len(bundle_id) > 256
    ):
        raise RuntimeError("macOS TCC preflight returned an invalid parent bundle identifier")
    if (
        not isinstance(payload.get("helper_script_path"), str)
        or payload["helper_script_path"] != str(_HELPER)
        or type(payload.get("accessibility_trusted")) is not bool
        or type(payload.get("prompt_requested")) is not bool
        or payload["prompt_requested"] is not request_accessibility_prompt
        or payload.get("automation_status") != "not_checked"
    ):
        raise RuntimeError("macOS TCC preflight returned inconsistent permission metadata")

    return MacOSTCCPreflightResult(
        pid=payload["pid"],
        parent_pid=payload["parent_pid"],
        process_path=payload["process_path"],
        parent_process_path=payload["parent_process_path"],
        parent_bundle_identifier=bundle_id,
        helper_script_path=payload["helper_script_path"],
        accessibility_trusted=payload["accessibility_trusted"],
        prompt_requested=payload["prompt_requested"],
        automation_status=payload["automation_status"],
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect macOS Computer Use TCC readiness.")
    parser.add_argument(
        "--request-accessibility",
        action="store_true",
        help="Explicitly ask macOS to show its Accessibility permission prompt.",
    )
    args = parser.parse_args(argv)
    try:
        result = inspect_macos_tcc(
            request_accessibility_prompt=args.request_accessibility
        )
    except (RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps({
        "pid": result.pid,
        "parent_pid": result.parent_pid,
        "process_path": result.process_path,
        "parent_process_path": result.parent_process_path,
        "parent_bundle_identifier": result.parent_bundle_identifier,
        "helper_script_path": result.helper_script_path,
        "accessibility_trusted": result.accessibility_trusted,
        "prompt_requested": result.prompt_requested,
        "automation_status": result.automation_status,
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

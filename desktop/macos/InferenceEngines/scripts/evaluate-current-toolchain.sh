#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LOCK_FILE="${MYAGENT_ENGINE_BUILD_LOCK:-${SCRIPT_DIR}/../build-lock.json}"
REPORT_DIR="${MYAGENT_ENGINE_EVALUATION_ROOT:-${SCRIPT_DIR}/../../../../build/macos-arm64-inference-evaluation}"
REPORT_FILE="${REPORT_DIR}/toolchain-report.json"

command -v python3 >/dev/null 2>&1 || {
  echo "ERROR: python3 is required to produce a structured toolchain report." >&2
  exit 2
}
[[ -f "${LOCK_FILE}" ]] || { echo "ERROR: missing build lock: ${LOCK_FILE}" >&2; exit 2; }
mkdir -p "${REPORT_DIR}"

python3 - "${LOCK_FILE}" "${REPORT_FILE}" <<'PY'
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

lock_path, report_path = map(Path, sys.argv[1:])

with lock_path.open(encoding="utf-8") as handle:
    lock = json.load(handle)

def command_output(args):
    try:
        result = subprocess.run(
            args, check=True, capture_output=True, text=True, timeout=20
        )
        return result.stdout.strip() or result.stderr.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return None

def first_line(value):
    return value.splitlines()[0].strip() if value else None

def collect(name, args, expected=None, normalizer=None):
    resolved = shutil.which(args[0])
    output = command_output(args) if resolved else None
    actual = first_line(output)
    normalized = normalizer(output) if output and normalizer else actual
    status = "missing" if not resolved else ("match" if expected is not None and normalized == expected else "drift")
    item = {
        "command": args,
        "resolved_path": resolved,
        "actual": actual,
        "normalized": normalized,
        "expected_baseline": expected,
        "status": status,
    }
    print(f"{status.upper():7} {name}: actual={actual!r}; expected={expected!r}; path={resolved!r}")
    return item

tc = lock["toolchain"]
checks = {}
checks["cmake"] = collect("cmake", ["cmake", "--version"], f"cmake version {tc['cmake']}")
checks["ninja"] = collect("ninja", ["ninja", "--version"], tc["ninja"])
checks["git"] = collect("git", ["git", "--version"], f"git version {tc['git']}")
checks["python"] = collect("python3", ["python3", "--version"], f"Python {tc['python']}")
checks["llvm"] = collect("llvm-config", ["llvm-config", "--version"], tc["llvm"])

xcode_output = command_output(["xcodebuild", "-version"])
xcode_lines = xcode_output.splitlines() if xcode_output else []
xcode_actual = " / ".join(xcode_lines[:2]) if xcode_lines else None
xcode_expected = tc["xcode"]
xcode_version, _, xcode_build = xcode_expected.partition(" (")
xcode_build = xcode_build.rstrip(")")
xcode_match = len(xcode_lines) >= 2 and xcode_lines[0] == f"Xcode {xcode_version}" and xcode_lines[1] == f"Build version {xcode_build}"
checks["xcode"] = {
    "command": ["xcodebuild", "-version"],
    "resolved_path": shutil.which("xcodebuild"),
    "actual": xcode_actual,
    "expected_baseline": xcode_expected,
    "status": "missing" if not shutil.which("xcodebuild") else ("match" if xcode_match else "drift"),
}
print(f"{checks['xcode']['status'].upper():7} Xcode: actual={xcode_actual!r}; expected={xcode_expected!r}")

sdk_output = command_output(["xcrun", "--sdk", "macosx", "--show-sdk-version"])
sdk_actual = first_line(sdk_output)
sdk_expected = lock["target"]["sdk"].removeprefix("macOS ")
checks["sdk"] = {
    "command": ["xcrun", "--sdk", "macosx", "--show-sdk-version"],
    "resolved_path": shutil.which("xcrun"),
    "actual": sdk_actual,
    "expected_baseline": sdk_expected,
    "status": "missing" if not shutil.which("xcrun") or not sdk_actual else ("match" if sdk_actual == sdk_expected else "drift"),
}
print(f"{checks['sdk']['status'].upper():7} macOS SDK: actual={sdk_actual!r}; expected={sdk_expected!r}")

checks["clang"] = {
    "command": ["xcrun", "--find", "clang"],
    "resolved_path": shutil.which("xcrun"),
    "actual": first_line(command_output(["xcrun", "--find", "clang"])),
    "expected_baseline": "Apple Clang selected by pinned Xcode",
    "status": "available" if command_output(["xcrun", "--find", "clang"]) else "missing",
}
checks["host"] = {
    "os": platform.system(),
    "architecture": platform.machine(),
    "macos_version": first_line(command_output(["sw_vers", "-productVersion"])),
    "xcode_select_path": first_line(command_output(["xcode-select", "-p"])),
    "status": "match" if platform.system() == "Darwin" and platform.machine() == "arm64" else "unsupported_host",
}
print(f"{checks['host']['status'].upper():7} host: os={checks['host']['os']}; arch={checks['host']['architecture']}; macOS={checks['host']['macos_version']}")

drift = [name for name, item in checks.items() if item.get("status") in {"missing", "drift", "unsupported_host"}]
report = {
    "schema_version": 1,
    "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    "purpose": "read-only comparison; does not modify or promote the pinned baseline",
    "baseline_lock": str(lock_path),
    "lock_status": lock.get("status", "unknown"),
    "host": checks["host"],
    "checks": checks,
    "baseline_differences": drift,
    "baseline_match": not drift,
    "decision": "DO_NOT_PROMOTE_BASELINE; build and smoke-test every engine before any lock change",
}
report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"\nReport: {report_path}")
print("This evaluation does not install tools, compile engines, or validate runtime artifacts.")
print("Baseline remains unchanged. A candidate toolchain must pass real builds and smoke tests before promotion.")
PY

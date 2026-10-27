#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LOCK_FILE="${MYAGENT_ENGINE_BUILD_LOCK:-${SCRIPT_DIR}/../build-lock.json}"

command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 is required." >&2; exit 2; }
[[ -f "${LOCK_FILE}" ]] || { echo "ERROR: missing build lock: ${LOCK_FILE}" >&2; exit 2; }

python3 - "${LOCK_FILE}" <<'PY'
import json
import platform
import subprocess
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    lock = json.load(handle)

def run(*args):
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"FAIL: could not run {' '.join(args)}: {exc}")

if platform.system() != "Darwin":
    raise SystemExit(f"FAIL: native macOS build required; host is {platform.system()}")
if platform.machine() != "arm64":
    raise SystemExit(f"FAIL: Apple Silicon arm64 host required; host is {platform.machine()}")

toolchain = lock["toolchain"]
checks = [
    ("cmake", ["cmake", "--version"], f"cmake version {toolchain['cmake']}"),
    ("ninja", ["ninja", "--version"], toolchain["ninja"]),
    ("git", ["git", "--version"], f"git version {toolchain['git']}"),
    ("python", ["python3", "--version"], f"Python {toolchain['python']}"),
    ("llvm", ["llvm-config", "--version"], toolchain["llvm"]),
]
for name, command, expected in checks:
    actual = run(*command).splitlines()[0]
    if actual != expected:
        raise SystemExit(f"FAIL: {name} mismatch; expected '{expected}', got '{actual}'")
    print(f"PASS {name}: {actual}")

xcode = run("xcodebuild", "-version").splitlines()
expected_xcode = toolchain["xcode"]
version, build = expected_xcode.split(" (", 1)
build = build.rstrip(")")
if not xcode or xcode[0] != f"Xcode {version}":
    raise SystemExit(f"FAIL: Xcode mismatch; expected {expected_xcode!r}, got {xcode!r}")
if len(xcode) < 2 or xcode[1] != f"Build version {build}":
    raise SystemExit(f"FAIL: Xcode build mismatch; expected {expected_xcode!r}, got {xcode!r}")

sdk = run("xcrun", "--sdk", "macosx", "--show-sdk-version")
expected_sdk = lock["target"]["sdk"].removeprefix("macOS ")
if sdk != expected_sdk:
    raise SystemExit(f"FAIL: macOS SDK mismatch; expected {expected_sdk}, got {sdk}")
print(f"PASS Xcode: {'; '.join(xcode)}")
print(f"PASS macOS SDK: {sdk}")
print("PASS host: macOS arm64")
PY

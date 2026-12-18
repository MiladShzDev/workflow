#!/bin/bash
# Sign the pinned, app-bundled CPython runtime so the sandboxed Offline Runtime
# Worker can launch it.
#
# The Worker runs with App Sandbox + com.apple.security.inherit and spawns the
# bundled interpreter as a child process. macOS only lets a sandboxed parent run
# a child when the child's own signature carries exactly app-sandbox + inherit,
# and (library validation) every Mach-O it loads is signed by the same identity.
# The upstream python-build-standalone files are unsigned/ad-hoc, so without this
# step the child is killed at launch and the Worker's Python probe fails.
#
# Usage: sign_managed_cpython_macos.sh <managed-cpython-dir> <entitlements.plist> [<xpc-bundle>]
# When <xpc-bundle> is given, the bundle that now contains the runtime is
# re-sealed after the files are signed (its existing entitlements, identifier,
# flags and requirements are preserved; the nested Worker is not re-signed).
# Environment (set by Xcode build phases):
#   EXPANDED_CODE_SIGN_IDENTITY  signing identity (required unless CODE_SIGNING_ALLOWED=NO)
#   CODE_SIGNING_ALLOWED         "NO" skips signing with a warning
#   CONFIGURATION                "Release" enables a secure timestamp
#   ENABLE_HARDENED_RUNTIME      "YES" adds --options runtime
set -euo pipefail

MANAGED_ROOT="${1:?managed-cpython directory is required}"
ENTITLEMENTS="${2:?interpreter entitlements plist is required}"
SERVICE_BUNDLE="${3:-}"
PYTHON_VERSION="${4:-3.14}"
PYTHON_ROOT="$MANAGED_ROOT/python"
if [[ "$PYTHON_VERSION" != "3.13" && "$PYTHON_VERSION" != "3.14" ]]; then
  echo "ERROR: unsupported managed CPython version: $PYTHON_VERSION" >&2
  exit 1
fi
INTERPRETER="$PYTHON_ROOT/bin/python$PYTHON_VERSION"
CODESIGN=/usr/bin/codesign

if [[ "${CODE_SIGNING_ALLOWED:-YES}" == "NO" ]]; then
  echo "warning: CODE_SIGNING_ALLOWED=NO; managed CPython stays unsigned and the Worker probe will fail" >&2
  exit 0
fi

IDENTITY="${EXPANDED_CODE_SIGN_IDENTITY:-}"
if [[ -z "$IDENTITY" || "$IDENTITY" == "-" ]]; then
  echo "ERROR: a Team signing identity is required to sign managed CPython (ad-hoc is not accepted)" >&2
  exit 1
fi
if [[ -L "$MANAGED_ROOT" || -L "$PYTHON_ROOT" || ! -d "$PYTHON_ROOT" || ! -x "$INTERPRETER" ]]; then
  echo "ERROR: managed CPython layout is missing or symlinked: $MANAGED_ROOT" >&2
  exit 1
fi
if [[ -L "$ENTITLEMENTS" || ! -f "$ENTITLEMENTS" ]]; then
  echo "ERROR: interpreter entitlements file is missing or symlinked: $ENTITLEMENTS" >&2
  exit 1
fi

COMMON_FLAGS=(--force --sign "$IDENTITY")
if [[ "${CONFIGURATION:-Debug}" == "Release" ]]; then
  COMMON_FLAGS+=(--timestamp)
else
  COMMON_FLAGS+=(--timestamp=none)
fi
if [[ "${ENABLE_HARDENED_RUNTIME:-NO}" == "YES" ]]; then
  COMMON_FLAGS+=(--options runtime)
fi

# Apple's secure timestamp authority can fail transiently even when the same
# identity and signing command work moments later. Retry only recognized
# timestamp-service failures; never fall back to an unsigned timestamp.
# All Release signatures must still carry a secure timestamp.
sign_with_timestamp_retry() {
  local attempt=1
  local max_attempts=3
  local status=1
  local output=""

  while (( attempt <= max_attempts )); do
    if output="$("$CODESIGN" "${COMMON_FLAGS[@]}" "$@" 2>&1)"; then
      if [[ -n "$output" ]]; then
        printf '%s\n' "$output"
      fi
      return 0
    else
      status=$?
    fi

    printf '%s\n' "$output" >&2
    if [[ "${CONFIGURATION:-Debug}" != "Release" ]] ||
      [[ "$output" != *"A timestamp was expected but was not found."* &&
         "$output" != *"timestamp service is not available"* ]]; then
      return "$status"
    fi

    if (( attempt == max_attempts )); then
      echo "ERROR: secure timestamp failed after $max_attempts attempts; refusing to sign without a timestamp" >&2
      return "$status"
    fi

    echo "warning: Apple secure timestamp request failed (attempt $attempt/$max_attempts); retrying without weakening signing policy" >&2
    /bin/sleep "$((attempt * 2))"
    attempt=$((attempt + 1))
  done

  return "$status"
}

is_macho() {
  /usr/bin/file -b "$1" | /usr/bin/grep -q "Mach-O"
}

# Candidates are real files only (symlinks are never followed). Libraries and
# extension modules by extension; everything under bin/ is checked by content.
LIBRARIES=()
while IFS= read -r -d '' candidate; do
  if [[ "$candidate" != "$INTERPRETER" ]] && is_macho "$candidate"; then
    LIBRARIES+=("$candidate")
  fi
done < <(/usr/bin/find "$PYTHON_ROOT" -type f \
  \( -name '*.dylib' -o -name '*.so' -o -path "$PYTHON_ROOT/bin/*" \) -print0)

# Dependencies first, then the interpreter that loads them.
for library in ${LIBRARIES[@]+"${LIBRARIES[@]}"}; do
  sign_with_timestamp_retry "$library"
done
sign_with_timestamp_retry --entitlements "$ENTITLEMENTS" "$INTERPRETER"

# Verify: strict signatures everywhere, and the interpreter carries exactly the
# two sandbox entitlements (any extra entitlement makes an inheriting child crash).
for library in ${LIBRARIES[@]+"${LIBRARIES[@]}"}; do
  "$CODESIGN" --verify --strict "$library"
done
"$CODESIGN" --verify --strict "$INTERPRETER"
/usr/bin/python3 - "$INTERPRETER" <<'PY'
import plistlib
import subprocess
import sys

raw = subprocess.run(
    ["/usr/bin/codesign", "-d", "--entitlements", "-", "--xml", sys.argv[1]],
    check=True, capture_output=True,
).stdout
entitlements = plistlib.loads(raw)
expected = {"com.apple.security.app-sandbox": True, "com.apple.security.inherit": True}
if entitlements != expected:
    raise SystemExit(f"ERROR: managed CPython entitlements are not exactly {sorted(expected)}")
PY

if [[ -n "$SERVICE_BUNDLE" ]]; then
  if [[ -L "$SERVICE_BUNDLE" || ! -d "$SERVICE_BUNDLE/Contents/MacOS" ]]; then
    echo "ERROR: XPC bundle to re-seal is missing or symlinked: $SERVICE_BUNDLE" >&2
    exit 1
  fi
  sign_with_timestamp_retry \
    --preserve-metadata=entitlements,identifier,flags,requirements \
    "$SERVICE_BUNDLE"
  "$CODESIGN" --verify --strict "$SERVICE_BUNDLE"
  echo "Re-sealed XPC Service bundle: $SERVICE_BUNDLE"
fi

echo "Signed managed CPython: interpreter + ${#LIBRARIES[@]} Mach-O libraries/tools"

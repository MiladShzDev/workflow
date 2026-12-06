#!/usr/bin/env bash
set -Eeuo pipefail

# Start the development Backend against the exact macOS app bundle whose
# bundled llama.cpp executable will be verified by /api/v1/native-inference.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd -- "${BACKEND_ROOT}/.." && pwd)"

APP_BUNDLE="${MYAGENT_APP_BUNDLE_PATH:-}"
if [[ -z "$APP_BUNDLE" ]]; then
  for candidate in "$REPO_ROOT/desktop/build/macos/Build/Products/Debug/desktop.app" "$REPO_ROOT/desktop/build/macos/Build/Products/Release/desktop.app"; do
    if [[ -x "$candidate/Contents/Frameworks/InferenceEngines/llama-cli" && -f "$candidate/Contents/Resources/InferenceEngines/candidate-build-metadata.json" && -f "$candidate/Contents/Resources/InferenceEngines/staged-engine-payload.json" ]]; then
      APP_BUNDLE="$candidate"
      break
    fi
  done
fi

if [[ -z "$APP_BUNDLE" || "$APP_BUNDLE" != /* || -L "$APP_BUNDLE" || ! -d "$APP_BUNDLE/Contents" ]]; then
  echo "ERROR: set MYAGENT_APP_BUNDLE_PATH to the absolute path of the built desktop.app." >&2
  exit 2
fi

LLAMA_CLI="$APP_BUNDLE/Contents/Frameworks/InferenceEngines/llama-cli"
INVENTORY="$APP_BUNDLE/Contents/Resources/InferenceEngines/staged-engine-payload.json"
CANDIDATE="$APP_BUNDLE/Contents/Resources/InferenceEngines/candidate-build-metadata.json"
if [[ ! -x "$LLAMA_CLI" || ! -f "$INVENTORY" || ! -f "$CANDIDATE" ]]; then
  echo "ERROR: this app bundle has no complete staged llama.cpp payload." >&2
  echo "Build/stage the pinned Debug candidate first; do not install or download a runtime manually." >&2
  exit 2
fi

export MYAGENT_APP_BUNDLE_PATH="$APP_BUNDLE"

# Mirror the exact signed XPC capability inputs that the packaged Runner passes
# to its Backend child. Debug source-checkout Backend runs do not inherit Runner's
# childEnvironment, so derive them from this exact app bundle instead.
INFO_PLIST="$APP_BUNDLE/Contents/Info.plist"
TEAM_IDENTIFIER="$(/usr/libexec/PlistBuddy -c 'Print :MyAgentExpectedTeamIdentifier' "$INFO_PLIST" 2>/dev/null || true)"
APP_GROUP_IDENTIFIER="$(/usr/libexec/PlistBuddy -c 'Print :MyAgentOfflineRuntimeAppGroupIdentifier' "$INFO_PLIST" 2>/dev/null || true)"
if [[ ! "$TEAM_IDENTIFIER" =~ ^[A-Z0-9]{10}$ ]]; then
  echo "ERROR: the selected app bundle has no valid MyAgentExpectedTeamIdentifier." >&2
  exit 2
fi
EXPECTED_APP_GROUP_IDENTIFIER="${TEAM_IDENTIFIER}.dev.miladshz.myagent.offline-runtime"
if [[ "$APP_GROUP_IDENTIFIER" != "$EXPECTED_APP_GROUP_IDENTIFIER" ]]; then
  echo "ERROR: the selected app bundle has an unexpected Offline Runtime App Group identifier." >&2
  exit 2
fi

OFFLINE_RUNTIME_CLIENT="$APP_BUNDLE/Contents/MacOS/OfflineRuntimeClient"
APP_GROUP_PATH="$HOME/Library/Group Containers/$APP_GROUP_IDENTIFIER"
if [[ ! -f "$OFFLINE_RUNTIME_CLIENT" || -L "$OFFLINE_RUNTIME_CLIENT" || ! -x "$OFFLINE_RUNTIME_CLIENT" ]]; then
  echo "ERROR: the signed OfflineRuntimeClient is missing or unsafe in the selected app bundle." >&2
  exit 2
fi
if [[ ! -d "$APP_GROUP_PATH" || -L "$APP_GROUP_PATH" ]]; then
  echo "ERROR: the Offline Runtime App Group container is unavailable; launch this app bundle once to provision it." >&2
  exit 2
fi

export MYAGENT_EXPECTED_TEAM_IDENTIFIER="$TEAM_IDENTIFIER"
export MYAGENT_OFFLINE_RUNTIME_CLIENT_PATH="$OFFLINE_RUNTIME_CLIENT"
export MYAGENT_OFFLINE_RUNTIME_APP_GROUP_PATH="$APP_GROUP_PATH"
cd "$BACKEND_ROOT"

PYTHON_BIN="${PYTHON:-}"
if [[ -z "$PYTHON_BIN" && -x "$BACKEND_ROOT/.venv/bin/python" ]]; then
  PYTHON_BIN="$BACKEND_ROOT/.venv/bin/python"
fi
if [[ -z "$PYTHON_BIN" ]]; then
  PYTHON_BIN="$(command -v python3 || true)"
fi
if [[ -z "$PYTHON_BIN" ]]; then
  echo "ERROR: Python 3 is required (or set PYTHON to the project interpreter)." >&2
  exit 2
fi

# Bind the Backend's signed-catalog resolver to the exact app version under test.
APP_VERSION="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP_BUNDLE/Contents/Info.plist" 2>/dev/null || true)"
if [[ ! "$APP_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([+-][A-Za-z0-9.-]+)?$ ]]; then
  echo "ERROR: the selected desktop.app has no valid CFBundleShortVersionString." >&2
  exit 2
fi
export MYAGENT_APP_VERSION="$APP_VERSION"

# Never inherit arbitrary Production/Debug trust JSON into this developer Backend.
# Only an explicitly selected external config is accepted, through the same
# bounded loader used by the Batch 06 Debug acceptance harness.
DEBUG_CONFIG_PATH="${MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH:-}"
if [[ -n "$DEBUG_CONFIG_PATH" ]]; then
  if ! ACQUISITION_CONFIG="$("$PYTHON_BIN" - "$DEBUG_CONFIG_PATH" "$APP_BUNDLE" <<'PY'
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scripts.runtime_batch06_debug_acceptance import (  # noqa: E402
    load_debug_acquisition_config_text,
)

try:
    text = load_debug_acquisition_config_text(
        Path(sys.argv[1]),
        outside_bundle=Path(sys.argv[2]),
    )
except Exception as exc:
    print(f"Invalid Debug Runtime acquisition config ({type(exc).__name__}).", file=sys.stderr)
    raise SystemExit(2) from None
sys.stdout.write(text)
PY
  )"; then
    echo "ERROR: Debug Runtime acquisition config was rejected; Backend not started." >&2
    exit 2
  fi
  export MYAGENT_RUNTIME_DEBUG_MODE=1
  export MYAGENT_RUNTIME_ACQUISITION_CONFIG="$ACQUISITION_CONFIG"
  unset ACQUISITION_CONFIG
  echo "Development Runtime trust config loaded for trust-domain validation."
else
  unset MYAGENT_RUNTIME_DEBUG_MODE MYAGENT_RUNTIME_ACQUISITION_CONFIG
  echo "Development Runtime acquisition is disabled (no Debug trust config path supplied)."
fi

# Never inherit a raw Extension trust document. Debug trust is accepted only
# from an explicitly selected external file validated by the Backend policy.
unset MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG
DEBUG_EXTENSION_CONFIG_PATH="${MYAGENT_DEBUG_RUNTIME_EXTENSION_TRUST_CONFIG_PATH:-}"
if [[ -n "$DEBUG_EXTENSION_CONFIG_PATH" ]]; then
  if ! EXTENSION_CONFIG="$("$PYTHON_BIN" - "$DEBUG_EXTENSION_CONFIG_PATH" "$APP_BUNDLE" <<'PY'
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from agent.inference.runtime_extension_release import (  # noqa: E402
    load_debug_runtime_extension_trust_config,
)

try:
    text = load_debug_runtime_extension_trust_config(
        Path(sys.argv[1]),
        outside_bundle=Path(sys.argv[2]),
    )
except Exception as exc:
    print(f"Invalid Debug Runtime Extension trust config ({type(exc).__name__}).", file=sys.stderr)
    raise SystemExit(2) from None
sys.stdout.write(text)
PY
  )"; then
    echo "ERROR: Debug Runtime Extension trust config was rejected; Backend not started." >&2
    exit 2
  fi
  export MYAGENT_RUNTIME_DEBUG_MODE=1
  export MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG="$EXTENSION_CONFIG"
  unset EXTENSION_CONFIG
  echo "Development Runtime Extension trust config loaded for isolated trust-domain validation."
else
  echo "Development Runtime Extension trust is disabled (no Debug trust config path supplied)."
fi

echo "Starting development Backend with bundled runtime from: $APP_BUNDLE"
exec "$PYTHON_BIN" -m uvicorn main:app --host "${MYAGENT_BACKEND_HOST:-127.0.0.1}" --port "${MYAGENT_BACKEND_PORT:-8765}"

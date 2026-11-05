#!/usr/bin/env bash
set -Eeuo pipefail

# Start the development Backend against the exact macOS app bundle whose
# bundled llama.cpp executable will be verified by /api/v1/native-inference.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd -- "${BACKEND_ROOT}/.." && pwd)"

APP_BUNDLE="${MYAGENT_APP_BUNDLE_PATH:-}"
if [[ -z "$APP_BUNDLE" ]]; then
  for candidate in \
    "$REPO_ROOT/desktop/build/macos/Build/Products/Debug/desktop.app" \
    "$REPO_ROOT/desktop/build/macos/Build/Products/Release/desktop.app"; do
    if [[ -x "$candidate/Contents/Frameworks/InferenceEngines/llama-cli" \
       && -f "$candidate/Contents/Resources/InferenceEngines/candidate-build-metadata.json" \
       && -f "$candidate/Contents/Resources/InferenceEngines/staged-engine-payload.json" ]]; then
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

echo "Starting development Backend with bundled runtime from: $APP_BUNDLE"
exec "$PYTHON_BIN" -m uvicorn main:app --host "${MYAGENT_BACKEND_HOST:-127.0.0.1}" --port "${MYAGENT_BACKEND_PORT:-8765}"

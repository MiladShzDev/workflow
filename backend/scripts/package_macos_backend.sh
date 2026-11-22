#!/bin/bash
set -euo pipefail

: "${SRCROOT:?Xcode SRCROOT is required}"
: "${TARGET_BUILD_DIR:?Xcode TARGET_BUILD_DIR is required}"
: "${FULL_PRODUCT_NAME:?Xcode FULL_PRODUCT_NAME is required}"
: "${DERIVED_FILE_DIR:?Xcode DERIVED_FILE_DIR is required}"

REPO_ROOT="$(cd "$SRCROOT/../.." && pwd)"
PYTHON="$REPO_ROOT/backend/.venv/bin/python"
APP_PATH="$TARGET_BUILD_DIR/$FULL_PRODUCT_NAME"
RESOURCES_PATH="$APP_PATH/Contents/Resources"
DESTINATION="$RESOURCES_PATH/backend"
PACKAGE_ROOT="$DERIVED_FILE_DIR/myagent-backend-package"
DIST_ROOT="$PACKAGE_ROOT/dist"
WORK_ROOT="$PACKAGE_ROOT/work"
SPEC_ROOT="$PACKAGE_ROOT/spec"
EXPECTED_DESTINATION="$APP_PATH/Contents/Resources/backend"

if [[ "$DESTINATION" != "$EXPECTED_DESTINATION" || "$DESTINATION" == "/" ]]; then
  echo "ERROR: refusing unexpected backend packaging destination: $DESTINATION" >&2
  exit 1
fi
if [[ ! -x "$PYTHON" ]]; then
  echo "ERROR: backend virtualenv Python is missing: $PYTHON" >&2
  echo "Create backend/.venv and install backend/requirements.txt before building the macOS app." >&2
  exit 1
fi
if ! "$PYTHON" -m PyInstaller --version >/dev/null 2>&1; then
  echo "ERROR: PyInstaller is missing from backend/.venv." >&2
  echo "Run: backend/.venv/bin/python -m pip install -r backend/requirements-macos-packaging.txt" >&2
  exit 1
fi
if [[ ! -f "$REPO_ROOT/backend/main.py" || ! -d "$REPO_ROOT/backend/data" ]]; then
  echo "ERROR: backend source or data directory is missing from $REPO_ROOT/backend" >&2
  exit 1
fi

rm -rf "$PACKAGE_ROOT"
mkdir -p "$DIST_ROOT" "$WORK_ROOT" "$SPEC_ROOT" "$RESOURCES_PATH"

"$PYTHON" -m PyInstaller \
  --noconfirm \
  --clean \
  --onedir \
  --name myagent-backend \
  --paths "$REPO_ROOT/backend" \
  --distpath "$DIST_ROOT" \
  --workpath "$WORK_ROOT" \
  --specpath "$SPEC_ROOT" \
  --collect-submodules agent \
  --collect-submodules api \
  --collect-submodules core \
  --hidden-import scripts.runtime_batch06_preflight \
  --hidden-import scripts.runtime_batch06_acceptance \
  --add-data "$REPO_ROOT/backend/data:backend/data" \
  --add-data "$REPO_ROOT/backend/agent/computer_use/macos_unicode_input.swift:agent/computer_use" \
  "$REPO_ROOT/backend/packaged_entrypoint.py"

PACKAGED_EXECUTABLE="$DIST_ROOT/myagent-backend/myagent-backend"
if [[ ! -x "$PACKAGED_EXECUTABLE" ]]; then
  echo "ERROR: PyInstaller completed without the expected executable: $PACKAGED_EXECUTABLE" >&2
  exit 1
fi

PACKAGED_UNICODE_HELPER="$DIST_ROOT/myagent-backend/_internal/agent/computer_use/macos_unicode_input.swift"
if [[ ! -f "$PACKAGED_UNICODE_HELPER" || -L "$PACKAGED_UNICODE_HELPER" ]]; then
  echo "ERROR: packaged macOS Unicode input helper is missing or unsafe: $PACKAGED_UNICODE_HELPER" >&2
  exit 1
fi

# This destination is owned by the current Xcode build product. Recreate it
# deterministically so stale files from an older PyInstaller build cannot remain.
if [[ -L "$DESTINATION" ]]; then
  echo "ERROR: refusing symlinked backend destination: $DESTINATION" >&2
  exit 1
fi
rm -rf "$DESTINATION"
mkdir -p "$DESTINATION"
 /usr/bin/ditto "$DIST_ROOT/myagent-backend" "$DESTINATION"
 /usr/bin/ditto "$REPO_ROOT/backend/data" "$DESTINATION/data"

if [[ ! -x "$DESTINATION/myagent-backend" || ! -d "$DESTINATION/_internal" ]]; then
  echo "ERROR: packaged backend layout is incomplete at $DESTINATION" >&2
  exit 1
fi

echo "Packaged MYAGENT backend: $DESTINATION/myagent-backend"

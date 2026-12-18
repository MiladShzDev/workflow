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

# PyInstaller's macOS binary processing rewrites Mach-O signatures. Keep the
# package's pinned FFmpeg payload outside that transformation by restoring the
# exact wheel-provided executable after collection and before app signing.
EXPECTED_FFMPEG_SHA256="591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e"
SOURCE_FFMPEG="$("$PYTHON" -c 'from importlib.resources import files; from imageio_ffmpeg._definitions import FNAME_PER_PLATFORM; print(files("imageio_ffmpeg.binaries").joinpath(FNAME_PER_PLATFORM["macos-aarch64"]))')"
if [[ ! -f "$SOURCE_FFMPEG" || -L "$SOURCE_FFMPEG" || ! -x "$SOURCE_FFMPEG" ]]; then
  echo "ERROR: pinned source macOS arm64 FFmpeg binary is missing or unsafe: $SOURCE_FFMPEG" >&2
  exit 1
fi
SOURCE_FFMPEG_SHA256="$(/usr/bin/shasum -a 256 "$SOURCE_FFMPEG" | /usr/bin/awk '{print $1}')"
if [[ "$SOURCE_FFMPEG_SHA256" != "$EXPECTED_FFMPEG_SHA256" ]]; then
  echo "ERROR: source FFmpeg digest mismatch: $SOURCE_FFMPEG_SHA256" >&2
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
  --collect-all imageio_ffmpeg \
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

PACKAGED_FFMPEG="$DESTINATION/_internal/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v9.0"
if [[ ! -d "$(dirname "$PACKAGED_FFMPEG")" || -L "$(dirname "$PACKAGED_FFMPEG")" || -L "$PACKAGED_FFMPEG" ]]; then
  echo "ERROR: packaged imageio-ffmpeg binary directory or target is missing or unsafe" >&2
  exit 1
fi
# Restore the original pinned Mach-O after PyInstaller's collection/signing
# pass. This preserves the runtime digest contract instead of accepting a
# rewritten executable or weakening the integrity check.
/bin/cp -p "$SOURCE_FFMPEG" "$PACKAGED_FFMPEG"
if [[ ! -x "$PACKAGED_FFMPEG" || -L "$PACKAGED_FFMPEG" ]]; then
  echo "ERROR: restored macOS arm64 FFmpeg binary is missing or unsafe: $PACKAGED_FFMPEG" >&2
  exit 1
fi
if ! /usr/bin/cmp -s "$SOURCE_FFMPEG" "$PACKAGED_FFMPEG"; then
  echo "ERROR: packaged FFmpeg differs from the verified source payload" >&2
  exit 1
fi
ACTUAL_FFMPEG_SHA256="$(/usr/bin/shasum -a 256 "$PACKAGED_FFMPEG" | /usr/bin/awk '{print $1}')"
if [[ "$ACTUAL_FFMPEG_SHA256" != "$EXPECTED_FFMPEG_SHA256" ]]; then
  echo "ERROR: packaged FFmpeg digest mismatch: $ACTUAL_FFMPEG_SHA256" >&2
  exit 1
fi

echo "Packaged MYAGENT backend: $DESTINATION/myagent-backend"
echo "Verified bundled FFmpeg 9.0 SHA-256: $ACTUAL_FFMPEG_SHA256"


# Bundle a dedicated, pinned CPython runtime for the future no-network XPC
# installer worker. This is not the Backend's PyInstaller bootloader.
PBS_RELEASE="20261124"
PBS_ASSET="cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz"
PBS_ASSET_ID="788331023"
PBS_ASSET_SIZE="27090882"
PBS_ASSET_SHA256="4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420"
PBS_URL="https://github.com/astral-sh/python-build-standalone/releases/download/20261124/cpython-3.14.10%2B20261124-aarch64-apple-darwin-install_only.tar.gz"
# Keep the verified archive outside PACKAGE_ROOT: that directory is
# deliberately recreated on every packaging invocation.
PBS_CACHE_ROOT="$DERIVED_FILE_DIR/managed-cpython-download-cache"
PBS_CACHE="$PBS_CACHE_ROOT/$PBS_ASSET"
PBS_DOWNLOAD=""
PBS_STAGE="$PACKAGE_ROOT/managed-cpython"
# The runtime must live inside the XPC Service bundle: the sandboxed Worker
# inherits the Service's App Sandbox, which can open its own bundle but not the
# host app's Contents/Resources.
SERVICE_BUNDLE="$APP_PATH/Contents/XPCServices/OfflineRuntimeService.xpc"
PBS_DESTINATION="$SERVICE_BUNDLE/Contents/Resources/managed-cpython"
EXPECTED_PBS_DESTINATION="$APP_PATH/Contents/XPCServices/OfflineRuntimeService.xpc/Contents/Resources/managed-cpython"
LEGACY_PBS_DESTINATION="$RESOURCES_PATH/managed-cpython"

if [[ "$PBS_DESTINATION" != "$EXPECTED_PBS_DESTINATION" || "$PBS_DESTINATION" == "/" ]]; then
  echo "ERROR: refusing unexpected managed CPython destination: $PBS_DESTINATION" >&2
  exit 1
fi
if [[ -L "$PBS_DESTINATION" || -L "$SERVICE_BUNDLE" || -L "$SERVICE_BUNDLE/Contents" ]]; then
  echo "ERROR: refusing symlinked managed CPython destination: $PBS_DESTINATION" >&2
  exit 1
fi
if [[ ! -d "$SERVICE_BUNDLE/Contents/MacOS" ]]; then
  echo "ERROR: Offline Runtime XPC Service is not embedded yet: $SERVICE_BUNDLE" >&2
  echo "The Embed XPC Services phase must run before Package Python Backend." >&2
  exit 1
fi
# Earlier builds placed the runtime in the host app's Resources; remove it so a
# stale, unreadable copy cannot remain in the product.
if [[ ! -L "$LEGACY_PBS_DESTINATION" ]]; then
  rm -rf "$LEGACY_PBS_DESTINATION"
fi

mkdir -p "$PACKAGE_ROOT"
if [[ -L "$PBS_CACHE_ROOT" ]]; then
  echo "ERROR: refusing symlinked managed CPython download cache: $PBS_CACHE_ROOT" >&2
  exit 1
fi
mkdir -p "$PBS_CACHE_ROOT"
if [[ -L "$PBS_CACHE_ROOT" || ! -d "$PBS_CACHE_ROOT" ]]; then
  echo "ERROR: managed CPython download cache is not a real directory" >&2
  exit 1
fi
if [[ -L "$PBS_CACHE" || ( -e "$PBS_CACHE" && ! -f "$PBS_CACHE" ) ]]; then
  echo "ERROR: refusing non-regular managed CPython cache entry: $PBS_CACHE" >&2
  exit 1
fi
if [[ ! -f "$PBS_CACHE" || "$(stat -f %z "$PBS_CACHE" 2>/dev/null || echo 0)" != "$PBS_ASSET_SIZE" || "$(/usr/bin/shasum -a 256 "$PBS_CACHE" 2>/dev/null | /usr/bin/awk '{print $1}')" != "$PBS_ASSET_SHA256" ]]; then
  # A unique same-directory temporary file avoids collisions between concurrent
  # Xcode invocations. The verified archive is atomically published by rename.
  PBS_DOWNLOAD="$(/usr/bin/mktemp "$PBS_CACHE_ROOT/$PBS_ASSET.download.XXXXXX")"
  if ! /usr/bin/curl --fail --location --silent --show-error --proto '=https' --tlsv1.2 \
    --output "$PBS_DOWNLOAD" "$PBS_URL"; then
    echo "ERROR: managed CPython asset download failed" >&2
    rm -f "$PBS_DOWNLOAD"
    exit 1
  fi
  if [[ -L "$PBS_DOWNLOAD" || ! -f "$PBS_DOWNLOAD" || "$(stat -f %z "$PBS_DOWNLOAD")" != "$PBS_ASSET_SIZE" ]]; then
    echo "ERROR: downloaded CPython asset size/type mismatch" >&2
    rm -f "$PBS_DOWNLOAD"
    exit 1
  fi
  if [[ "$(/usr/bin/shasum -a 256 "$PBS_DOWNLOAD" | /usr/bin/awk '{print $1}')" != "$PBS_ASSET_SHA256" ]]; then
    echo "ERROR: downloaded CPython asset SHA-256 mismatch" >&2
    rm -f "$PBS_DOWNLOAD"
    exit 1
  fi
  /bin/mv -f "$PBS_DOWNLOAD" "$PBS_CACHE"
  PBS_DOWNLOAD=""
fi

# Validate the complete tar member table before writing any member. Extraction
# is manual: reject traversal, duplicate paths, hardlinks and special files;
# create symlinks only after regular files so they cannot redirect extraction.
rm -rf "$PBS_STAGE"
mkdir -m 700 "$PBS_STAGE"
"$PYTHON" - "$PBS_CACHE" "$PBS_STAGE" "$PBS_RELEASE" "$PBS_ASSET" "$PBS_ASSET_ID" "$PBS_ASSET_SIZE" "$PBS_ASSET_SHA256" <<'PY'
import hashlib
import json
import os
import posixpath
import shutil
import stat
import sys
import tarfile
from pathlib import Path, PurePosixPath

archive_path, destination, release, asset, asset_id, expected_size, expected_digest = sys.argv[1:]
archive = Path(archive_path)
root = Path(destination)
if archive.is_symlink() or not archive.is_file():
    raise SystemExit("ERROR: CPython archive is not a regular file")
if archive.stat().st_size != int(expected_size):
    raise SystemExit("ERROR: CPython archive size changed after verification")
digest = hashlib.sha256()
with archive.open("rb") as stream:
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
if digest.hexdigest() != expected_digest:
    raise SystemExit("ERROR: CPython archive digest changed after verification")

members = []
seen = set()
total_size = 0
with tarfile.open(archive, mode="r:gz") as tar:
    for member in tar:
        raw = member.name
        normalized = raw[:-1] if raw.endswith("/") else raw
        parts = normalized.split("/")
        if (not normalized or normalized.startswith("/") or "\\" in normalized
                or any(part in ("", ".", "..") for part in parts)
                or parts[0] != "python"):
            raise SystemExit("ERROR: unsafe CPython archive member path")
        if normalized in seen:
            raise SystemExit("ERROR: duplicate CPython archive member")
        seen.add(normalized)
        if len(seen) > 20000:
            raise SystemExit("ERROR: CPython archive member limit exceeded")
        if not (member.isdir() or member.isfile() or member.issym()):
            raise SystemExit("ERROR: unsupported CPython archive member type")
        if member.isfile():
            if member.size < 0:
                raise SystemExit("ERROR: invalid CPython archive member size")
            total_size += member.size
            if total_size > 256 * 1024 * 1024:
                raise SystemExit("ERROR: CPython expanded-size limit exceeded")
        if member.issym():
            target = member.linkname
            if not target or target.startswith("/") or "\\" in target:
                raise SystemExit("ERROR: unsafe CPython symlink target")
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(normalized), target))
            if resolved == ".." or resolved.startswith("../") or not resolved.startswith("python/"):
                raise SystemExit("ERROR: CPython symlink escapes runtime root")
        members.append(member)

for member in members:
    if not member.issym():
        continue
    normalized = member.name.rstrip("/")
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(normalized), member.linkname))
    if resolved not in seen and not any(name.startswith(resolved.rstrip("/") + "/") for name in seen):
        raise SystemExit("ERROR: CPython symlink target is absent from archive")

if not any(m.name.rstrip("/") == "python/bin/python3.14" and m.isfile() for m in members):
    raise SystemExit("ERROR: bundled CPython executable is missing")
# install_only archives may omit explicit directory entries. Validate actual
# standard-library payload files here; extraction below creates parent
# directories from validated file paths, and the post-extraction is_dir()
# check verifies the resulting runtime layout.
stdlib_files = {
    m.name.rstrip("/")
    for m in members
    if m.isfile() and m.name.startswith("python/lib/python3.14/")
}
if not {
    "python/lib/python3.14/LICENSE.txt",
    "python/lib/python3.14/__future__.py",
}.issubset(stdlib_files):
    raise SystemExit("ERROR: bundled CPython standard library payload is incomplete")
if not any(m.name.rstrip("/") == "python/lib/libpython3.14.dylib" and m.isfile() for m in members):
    raise SystemExit("ERROR: bundled CPython shared library is missing")

for member in members:
    if member.isdir():
        path = root.joinpath(*PurePosixPath(member.name.rstrip("/")).parts)
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
with tarfile.open(archive, mode="r:gz") as tar:
    for member in members:
        if not member.isfile():
            continue
        path = root.joinpath(*PurePosixPath(member.name).parts)
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        source = tar.extractfile(member)
        if source is None:
            raise SystemExit("ERROR: CPython archive member stream unavailable")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(path, flags, 0o600)
        with source, os.fdopen(fd, "wb") as output:
            shutil.copyfileobj(source, output, length=1024 * 1024)
        os.chmod(path, member.mode & 0o755)
for member in members:
    if not member.issym():
        continue
    path = root.joinpath(*PurePosixPath(member.name).parts)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise SystemExit("ERROR: CPython symlink collides with extracted path")
    os.symlink(member.linkname, path)

runtime = root / "python"
interpreter = runtime / "bin/python3.14"
if not interpreter.is_file() or interpreter.is_symlink() or not os.access(interpreter, os.X_OK):
    raise SystemExit("ERROR: extracted CPython executable failed layout checks")
if not (runtime / "lib/python3.14").is_dir():
    raise SystemExit("ERROR: extracted CPython standard library failed layout checks")
license_file = runtime / "lib/python3.14/LICENSE.txt"
if not license_file.is_file():
    raise SystemExit("ERROR: CPython license notice missing from archive")
provenance = {
    "schema_version": 1,
    "upstream": "astral-sh/python-build-standalone",
    "release": release,
    "asset": asset,
    "asset_id": asset_id,
    "asset_size_bytes": int(expected_size),
    "asset_sha256": expected_digest,
    "python_version": "3.14.10",
    "target": "macos-arm64",
    "gil_enabled": True,
    "verification": "sha256_verified_before_extraction",
}
(root / "PROVENANCE.json").write_text(
    json.dumps(provenance, sort_keys=True, indent=2) + "\n", encoding="utf-8"
)
PY

if [[ ! -x "$PBS_STAGE/python/bin/python3.14" || ! -f "$PBS_STAGE/PROVENANCE.json" ]]; then
  echo "ERROR: managed CPython staging layout is incomplete" >&2
  exit 1
fi
rm -rf "$PBS_DESTINATION"
mkdir -p "$PBS_DESTINATION"
/usr/bin/ditto "$PBS_STAGE" "$PBS_DESTINATION"
if [[ ! -x "$PBS_DESTINATION/python/bin/python3.14" || ! -f "$PBS_DESTINATION/PROVENANCE.json" ]]; then
  echo "ERROR: managed CPython runtime copy failed layout verification" >&2
  exit 1
fi
echo "Packaged pinned managed CPython runtime: $PBS_DESTINATION/python/bin/python3.14"

# The sandboxed Worker can only spawn this interpreter if it and its Mach-O
# dependencies are signed with the build identity and the interpreter carries
# exactly app-sandbox + sandbox inheritance. Adding files to the already-signed
# XPC Service invalidates its seal, so the script also re-seals the bundle.
# Must run before Xcode seals the app.
/bin/bash "$SRCROOT/../../backend/scripts/sign_managed_cpython_macos.sh" \
  "$PBS_DESTINATION" \
  "$SRCROOT/OfflineRuntimeWorker/ManagedPython.entitlements" \
  "$SERVICE_BUNDLE" \
  "3.14"

# ComfyUI's audited macOS wheelhouse currently targets CPython 3.13. Keep that
# interpreter in the same sandboxed Worker bundle and sign it with the same
# Team identity as the existing managed CPython 3.14 runtime.
PBS13_RELEASE="20261124"
PBS13_VERSION="3.13.18"
PBS13_ASSET="cpython-3.13.18+20261124-aarch64-apple-darwin-install_only.tar.gz"
PBS13_ASSET_ID="788328707"
PBS13_ASSET_SIZE="25656016"
PBS13_ASSET_SHA256="ae7030747b3daddea6925f4e270918c5d977f0347fe5d03adae94ce3a630ed74"
PBS13_URL="https://github.com/astral-sh/python-build-standalone/releases/download/20261124/cpython-3.13.18%2B20261124-aarch64-apple-darwin-install_only.tar.gz"
PBS13_CACHE="$PBS_CACHE_ROOT/$PBS13_ASSET"
PBS13_STAGE="$PACKAGE_ROOT/managed-cpython-3.13"
PBS13_DESTINATION="$SERVICE_BUNDLE/Contents/Resources/managed-cpython-3.13"
EXPECTED_PBS13_DESTINATION="$APP_PATH/Contents/XPCServices/OfflineRuntimeService.xpc/Contents/Resources/managed-cpython-3.13"
PBS13_DOWNLOAD=""

if [[ "$PBS13_DESTINATION" != "$EXPECTED_PBS13_DESTINATION" || "$PBS13_DESTINATION" == "/" ]]; then
  echo "ERROR: refusing unexpected managed CPython 3.13 destination: $PBS13_DESTINATION" >&2
  exit 1
fi
if [[ -L "$PBS13_DESTINATION" || -L "$SERVICE_BUNDLE" || -L "$SERVICE_BUNDLE/Contents" ]]; then
  echo "ERROR: refusing symlinked managed CPython 3.13 destination: $PBS13_DESTINATION" >&2
  exit 1
fi
if [[ -L "$PBS13_CACHE" || ( -e "$PBS13_CACHE" && ! -f "$PBS13_CACHE" ) ]]; then
  echo "ERROR: refusing non-regular managed CPython 3.13 cache entry: $PBS13_CACHE" >&2
  exit 1
fi
if [[ ! -f "$PBS13_CACHE" || "$(stat -f %z "$PBS13_CACHE" 2>/dev/null || echo 0)" != "$PBS13_ASSET_SIZE" || "$(/usr/bin/shasum -a 256 "$PBS13_CACHE" 2>/dev/null | /usr/bin/awk '{print $1}')" != "$PBS13_ASSET_SHA256" ]]; then
  PBS13_DOWNLOAD="$(/usr/bin/mktemp "$PBS_CACHE_ROOT/$PBS13_ASSET.download.XXXXXX")"
  if ! /usr/bin/curl --fail --location --silent --show-error --proto '=https' --tlsv1.2 \
    --output "$PBS13_DOWNLOAD" "$PBS13_URL"; then
    echo "ERROR: managed CPython 3.13 asset download failed" >&2
    rm -f "$PBS13_DOWNLOAD"
    exit 1
  fi
  if [[ -L "$PBS13_DOWNLOAD" || ! -f "$PBS13_DOWNLOAD" || "$(stat -f %z "$PBS13_DOWNLOAD")" != "$PBS13_ASSET_SIZE" ]]; then
    echo "ERROR: downloaded CPython 3.13 asset size/type mismatch" >&2
    rm -f "$PBS13_DOWNLOAD"
    exit 1
  fi
  if [[ "$(/usr/bin/shasum -a 256 "$PBS13_DOWNLOAD" | /usr/bin/awk '{print $1}')" != "$PBS13_ASSET_SHA256" ]]; then
    echo "ERROR: downloaded CPython 3.13 asset SHA-256 mismatch" >&2
    rm -f "$PBS13_DOWNLOAD"
    exit 1
  fi
  /bin/mv -f "$PBS13_DOWNLOAD" "$PBS13_CACHE"
  PBS13_DOWNLOAD=""
fi

"$PYTHON" "$SRCROOT/../../backend/scripts/package_managed_cpython_archive.py" \
  --archive "$PBS13_CACHE" \
  --destination "$PBS13_STAGE" \
  --release "$PBS13_RELEASE" \
  --asset "$PBS13_ASSET" \
  --asset-id "$PBS13_ASSET_ID" \
  --asset-size "$PBS13_ASSET_SIZE" \
  --asset-sha256 "$PBS13_ASSET_SHA256" \
  --python-version "$PBS13_VERSION"

if [[ ! -x "$PBS13_STAGE/python/bin/python3.13" || ! -f "$PBS13_STAGE/PROVENANCE.json" ]]; then
  echo "ERROR: managed CPython 3.13 staging layout is incomplete" >&2
  exit 1
fi
rm -rf "$PBS13_DESTINATION"
mkdir -p "$PBS13_DESTINATION"
/usr/bin/ditto "$PBS13_STAGE" "$PBS13_DESTINATION"
if [[ ! -x "$PBS13_DESTINATION/python/bin/python3.13" || ! -f "$PBS13_DESTINATION/PROVENANCE.json" ]]; then
  echo "ERROR: managed CPython 3.13 runtime copy failed layout verification" >&2
  exit 1
fi
echo "Packaged pinned managed CPython 3.13 runtime: $PBS13_DESTINATION/python/bin/python3.13"

/bin/bash "$SRCROOT/../../backend/scripts/sign_managed_cpython_macos.sh" \
  "$PBS13_DESTINATION" \
  "$SRCROOT/OfflineRuntimeWorker/ManagedPython.entitlements" \
  "$SERVICE_BUNDLE" \
  "3.13"

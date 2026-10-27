#!/usr/bin/env bash
set -Eeuo pipefail

# Prepare pinned user-local build tools without Homebrew changes or sudo.
# Xcode/SDK, Git and Python are deliberately not installed by this script.
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../../.." && pwd)"
TOOL_ROOT="${MYAGENT_ENGINE_TOOLCHAIN_ROOT:-${ROOT_DIR}/build/macos-arm64-inference-toolchain}"
DOWNLOADS="${TOOL_ROOT}/downloads"
VENV="${TOOL_ROOT}/venv"
LLVM_ROOT="${TOOL_ROOT}/llvm-19.1.7"
mkdir -p "${DOWNLOADS}" "${TOOL_ROOT}"

fail() { echo "ERROR: $*" >&2; exit 2; }
need() { command -v "$1" >/dev/null 2>&1 || fail "Required command missing: $1"; }
need curl
need shasum
need unzip
need tar
need python3

[[ "$(uname -s)" == "Darwin" ]] || fail "Native macOS host required."
[[ "$(uname -m)" == "arm64" ]] || fail "Apple Silicon arm64 host required."

# PyPI universal2 wheel; SHA-256 from the PyPI release metadata.
CMAKE_WHEEL="cmake-3.31.6-py3-none-macosx_10_10_universal2.whl"
CMAKE_URL="https://files.pythonhosted.org/packages/$(python3 -c 'print("")')"
# Resolve the stable PyPI file URL through the release JSON API, then pin the digest
# before accepting any downloaded wheel. The API response is only used to obtain URL;
# its digest must match the checked-in constant below.
CMAKE_SHA256="da9d4fd9abd571fd016ddb27da0428b10277010b23bb21e3678f8b9e96e1686e"
CMAKE_JSON="${DOWNLOADS}/cmake-3.31.6-pypi.json"
curl --fail --location --silent --show-error "https://pypi.org/pypi/cmake/3.31.6/json" -o "${CMAKE_JSON}"
CMAKE_URL="$(python3 - "${CMAKE_JSON}" "${CMAKE_WHEEL}" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    data = json.load(f)
matches = [x for x in data["urls"] if x["filename"] == sys.argv[2]]
if len(matches) != 1:
    raise SystemExit("Could not resolve exactly one CMake universal2 wheel")
if matches[0]["digests"]["sha256"] != "da9d4fd9abd571fd016ddb27da0428b10277010b23bb21e3678f8b9e96e1686e":
    raise SystemExit("PyPI CMake wheel digest differs from pinned SHA-256")
print(matches[0]["url"])
PY
)"
CMAKE_FILE="${DOWNLOADS}/${CMAKE_WHEEL}"
curl --fail --location --silent --show-error "${CMAKE_URL}" -o "${CMAKE_FILE}"
echo "${CMAKE_SHA256}  ${CMAKE_FILE}" | shasum -a 256 -c -

NINJA_ZIP="${DOWNLOADS}/ninja-mac-1.12.1.zip"
NINJA_URL="https://github.com/ninja-build/ninja/releases/download/v1.12.1/ninja-mac.zip"
NINJA_SHA256="89a287444b5b3e98f88a945afa50ce937b8ffd1dcc59c555ad9b1baf855298c9"
if [[ ! -f "${NINJA_ZIP}" ]]; then curl --fail --location --silent --show-error "${NINJA_URL}" -o "${NINJA_ZIP}"; fi
echo "${NINJA_SHA256}  ${NINJA_ZIP}" | shasum -a 256 -c -

LLVM_ARCHIVE="${DOWNLOADS}/LLVM-19.1.7-macOS-ARM64.tar.xz"
LLVM_URL="https://github.com/llvm/llvm-project/releases/download/llvmorg-19.1.7/LLVM-19.1.7-macOS-ARM64.tar.xz"
LLVM_SHA256="d93bf12952d89fe4ec7501c40475718b722407da6a8d651f05c995863468e570"
if [[ ! -f "${LLVM_ARCHIVE}" ]]; then curl --fail --location --silent --show-error "${LLVM_URL}" -o "${LLVM_ARCHIVE}"; fi
echo "${LLVM_SHA256}  ${LLVM_ARCHIVE}" | shasum -a 256 -c -

python3 -m venv "${VENV}"
"${VENV}/bin/python" -m pip install --disable-pip-version-check --no-deps "${CMAKE_FILE}"

mkdir -p "${TOOL_ROOT}/bin"
unzip -o -q "${NINJA_ZIP}" -d "${TOOL_ROOT}/bin"
chmod 755 "${TOOL_ROOT}/bin/ninja"

if [[ ! -x "${LLVM_ROOT}/bin/llvm-config" ]]; then
  mkdir -p "${LLVM_ROOT}"
  tar -xJf "${LLVM_ARCHIVE}" -C "${LLVM_ROOT}" --strip-components=1
fi

ENV_FILE="${TOOL_ROOT}/activate.sh"
cat > "${ENV_FILE}" <<EOF
# Source this file from the repository root to use the locally staged tools.
export MYAGENT_ENGINE_TOOLCHAIN_ROOT="${TOOL_ROOT}"
export PATH="${VENV}/bin:${TOOL_ROOT}/bin:${LLVM_ROOT}/bin:\$PATH"
export CMAKE_BIN="${VENV}/bin/cmake"
export NINJA_BIN="${TOOL_ROOT}/bin/ninja"
export LLVM_CONFIG_BIN="${LLVM_ROOT}/bin/llvm-config"
EOF

echo
echo "Pinned local tools prepared:"
"${VENV}/bin/cmake" --version | head -n 1
"${TOOL_ROOT}/bin/ninja" --version
"${LLVM_ROOT}/bin/llvm-config" --version
echo "Activation file: ${ENV_FILE}"
echo
echo "NOTE: this does not install or pin Xcode/SDK, Git, or Python itself."
echo "NOTE: it does not change build-lock.json and does not validate engine builds."

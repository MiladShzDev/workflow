#!/usr/bin/env bash
set -Eeuo pipefail

# Build only the two CMake engines whose build profiles are fully specified in
# the current lock. This creates local, unsigned candidate artifacts only; it
# never stages into a .app or changes the readiness manifest.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../../.." && pwd)"
LOCK_FILE="${MYAGENT_ENGINE_BUILD_LOCK:-${SCRIPT_DIR}/../build-lock.json}"
SOURCE_ROOT="${MYAGENT_ENGINE_SOURCE_ROOT:-${REPO_ROOT}/build/macos-arm64-inference-sources}"
OUTPUT_ROOT="${MYAGENT_ENGINE_ARTIFACT_ROOT:-${REPO_ROOT}/build/macos-arm64-inference-artifacts}"
BUILD_ROOT="${OUTPUT_ROOT}/build"
STAGE_ROOT="${OUTPUT_ROOT}/candidate"
LOG_ROOT="${OUTPUT_ROOT}/logs"

fail() { echo "ERROR: $*" >&2; exit 2; }
need() { command -v "$1" >/dev/null 2>&1 || fail "required command missing: $1"; }

[[ -f "${LOCK_FILE}" ]] || fail "missing build lock: ${LOCK_FILE}"
need python3
need git
need cmake
need ninja
need lipo
need otool
need shasum
need file

# The exact release toolchain is a hard gate. This script intentionally does not
# downgrade that gate just because candidate builds may work with newer tools.
MYAGENT_ENGINE_BUILD_LOCK="${LOCK_FILE}" bash "${SCRIPT_DIR}/check-toolchain.sh"

if [[ -d "${STAGE_ROOT}" ]] && find "${STAGE_ROOT}" -mindepth 1 -print -quit | grep -q .; then
  fail "candidate staging directory is not empty; choose a new MYAGENT_ENGINE_ARTIFACT_ROOT to avoid mixing or overwriting artifacts"
fi
mkdir -p "${BUILD_ROOT}" "${STAGE_ROOT}" "${LOG_ROOT}"

# Resolve immutable source pins directly from the checked-in lock, then refuse
# missing, wrong-origin, wrong-revision, dirty, or incomplete source trees.
python3 - "${LOCK_FILE}" "${SOURCE_ROOT}" <<'PY'
import json, pathlib, subprocess, sys
lock_path, root = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
lock = json.loads(lock_path.read_text(encoding="utf-8"))
keys = {
    "llama.cpp": "llama.cpp",
    "whisper.cpp": "whisper.cpp",
}
for engine, key in keys.items():
    spec = lock["sources"][key]
    checkout = root / engine
    if not (checkout / ".git").exists():
        raise SystemExit(f"FAIL: source checkout missing: {checkout}")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args], text=True).strip()
    if git("remote", "get-url", "origin") != spec["repository"]:
        raise SystemExit(f"FAIL: {engine} origin does not match build-lock.json")
    if git("rev-parse", "HEAD") != spec["commit"]:
        raise SystemExit(f"FAIL: {engine} HEAD does not match locked commit {spec['commit']}")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise SystemExit(f"FAIL: {engine} source tree is dirty; refusing to build it")
    submodules = git("submodule", "status", "--recursive")
    if any(line.startswith(("-", "+", "U")) for line in submodules.splitlines()):
        raise SystemExit(f"FAIL: {engine} recursive submodules are missing or differ from gitlinks")
    print(f"PASS source pin: {engine} {spec['commit']}")
PY

# Resolve tools from the activation script when present, without assuming that
# it exists or silently installing any dependency.
CMAKE_BIN="${CMAKE_BIN:-$(command -v cmake)}"
NINJA_BIN="${NINJA_BIN:-$(command -v ninja)}"
APPLE_CLANG="$(xcrun --find clang)"
APPLE_CLANGXX="$(xcrun --find clang++)"
[[ -x "${CMAKE_BIN}" ]] || fail "CMAKE_BIN is not executable: ${CMAKE_BIN}"
[[ -x "${NINJA_BIN}" ]] || fail "NINJA_BIN is not executable: ${NINJA_BIN}"
[[ -x "${APPLE_CLANG}" && -x "${APPLE_CLANGXX}" ]] || fail "Apple Clang from the selected Xcode toolchain is unavailable"

build_cmake_engine() {
  local engine="$1"
  local source="${SOURCE_ROOT}/${engine}"
  local build="${BUILD_ROOT}/${engine}"
  local log="${LOG_ROOT}/${engine}.build.log"

  echo "==> Configure ${engine}"
  local -a args=(
    -S "${source}" -B "${build}" -G Ninja
    "-DCMAKE_MAKE_PROGRAM=${NINJA_BIN}"
    -DCMAKE_BUILD_TYPE=Release
    -DCMAKE_OSX_ARCHITECTURES=arm64
    -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0
    "-DCMAKE_C_COMPILER=${APPLE_CLANG}"
    "-DCMAKE_CXX_COMPILER=${APPLE_CLANGXX}"
    -DCMAKE_INSTALL_PREFIX="${STAGE_ROOT}/${engine}"
  )

  if [[ "${engine}" == "llama.cpp" ]]; then
    args+=(
      -DGGML_METAL=ON
      -DGGML_METAL_EMBED_LIBRARY=ON
      -DGGML_NATIVE=OFF
      -DLLAMA_BUILD_TESTS=OFF
      -DLLAMA_BUILD_EXAMPLES=ON
      # In this pinned llama.cpp revision, tools/cli links llama-server-impl,
      # and tools/CMakeLists.txt only defines that target when server tools are enabled.
      # Disable the unified app, which otherwise links server-impl while it is absent.
      -DLLAMA_BUILD_SERVER=ON
      -DLLAMA_BUILD_APP=OFF
      -DLLAMA_OPENSSL=OFF
      -DGGML_OPENMP=OFF
      -DBUILD_SHARED_LIBS=OFF
    )
  else
    args+=(
      -DWHISPER_COREML=ON
      # The encoder .mlmodelc is a separate model artifact. Keep Core ML enabled,
      # but permit ggml Metal/CPU execution when that optional encoder is absent.
      -DWHISPER_COREML_ALLOW_FALLBACK=ON
      -DWHISPER_CURL=OFF
      -DWHISPER_SDL2=OFF
      -DWHISPER_BUILD_TESTS=OFF
      -DWHISPER_BUILD_EXAMPLES=ON
      -DWHISPER_BUILD_SERVER=OFF
      -DGGML_METAL=ON
      -DGGML_NATIVE=OFF
      -DGGML_OPENMP=OFF
      -DBUILD_SHARED_LIBS=OFF
    )
  fi

  # Never delete a build directory. If an existing cache belongs to a different
  # source/toolchain/profile, stop instead of reusing or overwriting it.
  if [[ -f "${build}/CMakeCache.txt" ]]; then
    python3 - "${build}/CMakeCache.txt" "${source}" "${APPLE_CLANG}" "${APPLE_CLANGXX}" <<'PY'
import pathlib, sys
cache = pathlib.Path(sys.argv[1]).read_text(errors="replace")
source = str(pathlib.Path(sys.argv[2]).resolve())
required = [
    f"CMAKE_HOME_DIRECTORY:INTERNAL={source}",
    "CMAKE_BUILD_TYPE:STRING=Release",
    "CMAKE_OSX_ARCHITECTURES:STRING=arm64",
    "CMAKE_OSX_DEPLOYMENT_TARGET:STRING=15.0",
    f"CMAKE_C_COMPILER:FILEPATH={sys.argv[3]}",
    f"CMAKE_CXX_COMPILER:FILEPATH={sys.argv[4]}",
]
if "llama.cpp" in source:
    required += [
        "GGML_METAL:BOOL=ON", "GGML_METAL_EMBED_LIBRARY:BOOL=ON",
        "GGML_NATIVE:BOOL=OFF", "LLAMA_BUILD_TESTS:BOOL=OFF",
        "LLAMA_BUILD_SERVER:BOOL=ON", "LLAMA_BUILD_APP:BOOL=OFF",
        "LLAMA_OPENSSL:BOOL=OFF", "GGML_OPENMP:BOOL=OFF",
        "BUILD_SHARED_LIBS:BOOL=OFF",
    ]
else:
    required += [
        "WHISPER_COREML:BOOL=ON", "WHISPER_COREML_ALLOW_FALLBACK:BOOL=ON",
        "WHISPER_CURL:BOOL=OFF", "WHISPER_SDL2:BOOL=OFF",
        "WHISPER_BUILD_TESTS:BOOL=OFF", "WHISPER_BUILD_SERVER:BOOL=OFF",
        "GGML_METAL:BOOL=ON", "GGML_NATIVE:BOOL=OFF",
        "GGML_OPENMP:BOOL=OFF", "BUILD_SHARED_LIBS:BOOL=OFF",
    ]
for expected in required:
    if expected not in cache:
        raise SystemExit(f"FAIL: existing CMake cache conflicts with required profile: {expected}; use a new MYAGENT_ENGINE_ARTIFACT_ROOT")
PY
  fi

  "${CMAKE_BIN}" "${args[@]}" 2>&1 | tee "${LOG_ROOT}/${engine}.configure.log"
  "${CMAKE_BIN}" --build "${build}" --parallel 2>&1 | tee "${log}"

  local -a expected=()
  if [[ "${engine}" == "llama.cpp" ]]; then
    expected=("${build}/bin/llama-cli" "${build}/bin/llama-server" "${build}/bin/llama-gguf")
  else
    expected=("${build}/bin/whisper-cli")
  fi
  for artifact in "${expected[@]}"; do
    [[ -f "${artifact}" && -x "${artifact}" ]] || fail "${engine} expected executable missing: ${artifact}"
    local desc arch deps
    desc="$(file -b "${artifact}")"
    [[ "${desc}" == *"Mach-O"* ]] || fail "not a Mach-O executable: ${artifact} (${desc})"
    arch="$(lipo -archs "${artifact}")"
    [[ " ${arch} " == *" arm64 "* ]] || fail "artifact lacks arm64: ${artifact} (${arch})"
    deps="$(otool -L "${artifact}")"
    if grep -E '/(opt/homebrew|usr/local/(Cellar|opt))/' <<<"${deps}" >/dev/null; then
      fail "developer/Homebrew runtime dependency found in ${artifact}"
    fi
    echo "PASS candidate binary: ${artifact} [${arch}]"
  done

  mkdir -p "${STAGE_ROOT}/${engine}/bin"
  for artifact in "${expected[@]}"; do
    cp -p "${artifact}" "${STAGE_ROOT}/${engine}/bin/"
  done
}

build_cmake_engine "llama.cpp"
build_cmake_engine "whisper.cpp"

python3 - "${LOCK_FILE}" "${SOURCE_ROOT}" "${STAGE_ROOT}" "${OUTPUT_ROOT}" <<'PY'
import datetime, hashlib, json, pathlib, platform, subprocess, sys
lock_path, source_root, stage_root, output_root = map(pathlib.Path, sys.argv[1:])
lock = json.loads(lock_path.read_text(encoding="utf-8"))
files = sorted(p for p in stage_root.rglob("*") if p.is_file() and p.name != "candidate-build-metadata.json")
artifacts = []
for path in files:
    artifacts.append({
        "path": str(path.relative_to(stage_root)),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
    })
metadata = {
    "schema_version": 1,
    "status": "unsigned_local_candidate_not_packaged",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "target": {"os": "macos" if platform.system() == "Darwin" else platform.system().lower(), "architecture": platform.machine(), "minimum_macos": lock["target"]["minimum_macos"]},
    "source_revisions": {
        key: subprocess.check_output(["git", "-C", str(source_root / key), "rev-parse", "HEAD"], text=True).strip()
        for key in ("llama.cpp", "whisper.cpp")
    },
    "toolchain": lock["toolchain"],
    "build_profiles": {
        "llama.cpp": {
            "ggml_metal": True,
            "ggml_metal_embed_library": True,
            "ggml_native": False,
            "ggml_openmp": False,
        },
        "whisper.cpp": {
            "whisper_coreml": True,
            "whisper_coreml_allow_fallback": True,
            "ggml_metal": True,
            "ggml_native": False,
            "ggml_openmp": False,
        },
    },
    "artifacts": artifacts,
    "acceptance": {
        "app_packaged": False,
        "signed_for_distribution": False,
        "notarized": False,
        "smoke_tested": False,
        "ready": False,
    },
    "limitations": [
        "This candidate contains only llama.cpp and whisper.cpp.",
        "ONNX Runtime with its Core ML Execution Provider and MLC LLM are not built by this script.",
        "The Whisper Core ML encoder (.mlmodelc) is a separate model artifact and is not generated by this script; ggml Metal/CPU fallback is enabled.",
        "No model-based smoke test, app staging, distribution signing, or notarization is performed.",
        "Do not update bundled_engines_manifest.json from this metadata.",
    ],
}
path = stage_root / "candidate-build-metadata.json"
path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
print(f"Wrote candidate metadata: {path}")
print(f"Candidate binaries: {len(artifacts)}")
PY

echo
echo "BUILD CANDIDATES CREATED (NOT ACCEPTED): ${STAGE_ROOT}"
echo "Logs: ${LOG_ROOT}"
echo "No app bundle or readiness manifest was modified."

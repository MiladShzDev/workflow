#!/usr/bin/env bash
set -Eeuo pipefail

# Read-only preflight for locally built CMake candidates. This verifies recorded
# hashes, Mach-O architecture/linkage, and that the text, server and Whisper CLI entrypoints start.
# It is not a model-backed inference/transcription smoke test and never changes
# the bundle manifest or candidate acceptance flags.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../../.." && pwd)"
OUTPUT_ROOT="${MYAGENT_ENGINE_ARTIFACT_ROOT:-${REPO_ROOT}/build/macos-arm64-inference-artifacts}"
CANDIDATE_ROOT="${MYAGENT_ENGINE_CANDIDATE_ROOT:-${OUTPUT_ROOT}/candidate}"
LOG_ROOT="${OUTPUT_ROOT}/logs/candidate-preflight"

fail() { echo "FAIL: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "required command missing: $1"; }

[[ -d "${CANDIDATE_ROOT}" ]] || fail "candidate directory missing: ${CANDIDATE_ROOT}"
need python3
need file
need lipo
need otool
need shasum
mkdir -p "${LOG_ROOT}"

METADATA="${CANDIDATE_ROOT}/candidate-build-metadata.json"
[[ -f "${METADATA}" ]] || fail "candidate metadata missing: ${METADATA}"

# Verify the metadata is explicitly an unsigned candidate and every recorded
# artifact exists at its declared relative path with the exact SHA-256/size.
python3 - "${CANDIDATE_ROOT}" "${METADATA}" <<'PY'
import hashlib, json, pathlib, sys
root, metadata_path = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2])
data = json.loads(metadata_path.read_text(encoding="utf-8"))
profiles = data.get("build_profiles")
expected_profiles = {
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
}
if profiles != expected_profiles:
    raise SystemExit("FAIL: candidate build profile is missing or differs from the required Metal/Core ML fallback profile")
if data.get("status") != "unsigned_local_candidate_not_packaged":
    raise SystemExit("FAIL: metadata status is not an unsigned local candidate")
acceptance = data.get("acceptance")
expected_false = ("app_packaged", "signed_for_distribution", "notarized", "smoke_tested", "ready")
if not isinstance(acceptance, dict) or any(acceptance.get(k) is not False for k in expected_false):
    raise SystemExit("FAIL: candidate acceptance flags are missing or not explicitly false")
artifacts = data.get("artifacts")
if not isinstance(artifacts, list) or not artifacts:
    raise SystemExit("FAIL: metadata contains no artifact inventory")
required = {"llama.cpp/bin/llama-cli", "llama.cpp/bin/llama-server", "llama.cpp/bin/llama-gguf", "whisper.cpp/bin/whisper-cli"}
seen = set()
for item in artifacts:
    rel = item.get("path")
    digest = item.get("sha256")
    if not isinstance(rel, str) or pathlib.PurePosixPath(rel).is_absolute() or ".." in pathlib.PurePosixPath(rel).parts:
        raise SystemExit(f"FAIL: unsafe artifact path in metadata: {rel!r}")
    path = (root / rel).resolve()
    if root not in path.parents or not path.is_file():
        raise SystemExit(f"FAIL: artifact missing or escapes candidate root: {rel}")
    if not isinstance(digest, str) or len(digest) != 64 or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"FAIL: artifact SHA-256 mismatch: {rel}")
    if item.get("size_bytes") != path.stat().st_size:
        raise SystemExit(f"FAIL: artifact size mismatch: {rel}")
    seen.add(rel)
missing = required - seen
if missing:
    raise SystemExit("FAIL: required candidate binaries absent from metadata: " + ", ".join(sorted(missing)))
print(f"PASS candidate metadata and SHA-256: {len(artifacts)} artifacts")
PY

for rel in \
  "llama.cpp/bin/llama-cli" \
  "llama.cpp/bin/llama-server" \
  "llama.cpp/bin/llama-gguf" \
  "whisper.cpp/bin/whisper-cli"; do
  artifact="${CANDIDATE_ROOT}/${rel}"
  [[ -x "${artifact}" ]] || fail "candidate executable missing/not executable: ${rel}"
  description="$(file -b "${artifact}")"
  [[ "${description}" == *"Mach-O"* ]] || fail "not a Mach-O executable: ${rel} (${description})"
  archs="$(lipo -archs "${artifact}")" || fail "cannot inspect architecture: ${rel}"
  [[ " ${archs} " == *" arm64 "* ]] || fail "arm64 slice missing: ${rel} (${archs})"
  deps="$(otool -L "${artifact}")" || fail "cannot inspect dynamic linkage: ${rel}"
  if grep -E '/(opt/homebrew|usr/local/(Cellar|opt))/' <<<"${deps}" >/dev/null; then
    fail "Homebrew developer-path linkage found in ${rel}"
  fi
  printf '%s\n' "${deps}" > "${LOG_ROOT}/$(basename "${artifact}").otool.txt"
  echo "PASS binary audit: ${rel} [${archs}]"
done

# CLI startup checks only. No model is loaded, so these do not count as a
# generation/transcription smoke test or establish CoreML/Metal execution.
for spec in \
  "llama.cpp/bin/llama-cli" \
  "llama.cpp/bin/llama-server" \
  "whisper.cpp/bin/whisper-cli"; do
  rel="${spec}"
  name="$(basename "${rel}")"
  log="${LOG_ROOT}/${name}.help.log"
  if ! "${CANDIDATE_ROOT}/${rel}" --help >"${log}" 2>&1; then
    cat "${log}" >&2
    fail "CLI startup/help check failed: ${rel} --help (see ${log})"
  fi
  [[ -s "${log}" ]] || fail "CLI help output is empty: ${rel}"
  echo "PASS CLI startup: ${rel} --help"
done

echo
echo "CANDIDATE PREFLIGHT PASS (NOT ENGINE ACCEPTANCE)"
echo "Candidate: ${CANDIDATE_ROOT}"
echo "Logs: ${LOG_ROOT}"
echo "No model-backed inference/transcription, CoreML/Metal execution, packaging, signing, notarization, or readiness promotion was performed."

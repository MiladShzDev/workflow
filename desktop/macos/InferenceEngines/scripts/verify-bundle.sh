#!/usr/bin/env bash
set -Eeuo pipefail

# Read-only acceptance audit for a built macOS app. This script never changes the
# source manifest or marks an engine ready. It exits non-zero on any missing or
# unverified artifact so a release cannot accidentally treat a source checkout as
# a packaged runtime.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../../.." && pwd)"
MANIFEST="${REPO_ROOT}/desktop/assets/inference_engines/bundled_engines_manifest.json"
APP_PATH="${1:-}"

fail() { echo "FAIL: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "required command missing: $1"; }

[[ -n "${APP_PATH}" ]] || fail "usage: $0 /absolute/path/to/desktop.app"
[[ -d "${APP_PATH}/Contents" ]] || fail "not a macOS .app bundle: ${APP_PATH}"
[[ -f "${MANIFEST}" ]] || fail "missing repository manifest: ${MANIFEST}"
need python3
need codesign
need lipo
need otool
need shasum
need file

APP_PATH="$(cd -- "${APP_PATH}" && pwd -P)"
BUNDLE_MANIFEST="${APP_PATH}/Contents/Resources/InferenceEngines/bundled_engines_manifest.json"
BUILD_METADATA="${APP_PATH}/Contents/Resources/InferenceEngines/build-metadata.json"
HASH_FILE="${APP_PATH}/Contents/Resources/InferenceEngines/artifacts.sha256"
SBOM="${APP_PATH}/Contents/Resources/InferenceEngines/sbom.cdx.json"
NOTICES="${APP_PATH}/Contents/Resources/InferenceEngines/THIRD_PARTY_NOTICES.txt"

for file in "${BUNDLE_MANIFEST}" "${BUILD_METADATA}" "${HASH_FILE}" "${SBOM}" "${NOTICES}"; do
  [[ -f "${file}" ]] || fail "required bundle evidence missing: ${file#"${APP_PATH}/"}"
done

python3 - "${MANIFEST}" "${BUNDLE_MANIFEST}" "${BUILD_METADATA}" <<'PY'
import json, pathlib, sys
source_path, bundle_path, metadata_path = map(pathlib.Path, sys.argv[1:])
source = json.loads(source_path.read_text(encoding="utf-8"))
bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
expected = {e["id"]: e for e in source.get("engines", [])}
actual = {e.get("id"): e for e in bundle.get("engines", [])}
if not expected or set(actual) != set(expected):
    raise SystemExit("FAIL: bundled engine inventory does not exactly match the source contract")
for engine_id, source_engine in expected.items():
    item = actual[engine_id]
    if item.get("source_revision") != source_engine.get("source_revision"):
        raise SystemExit(f"FAIL: source revision mismatch for {engine_id}")
    if item.get("package_status") != "packaged":
        raise SystemExit(f"FAIL: {engine_id} package_status is not packaged")
    if not all(item.get(k) is True for k in ("signature_verified", "digest_verified", "smoke_test_passed", "ready")):
        raise SystemExit(f"FAIL: {engine_id} lacks signature/digest/smoke/readiness evidence")
    integrity = item.get("integrity", {})
    if not isinstance(integrity.get("artifact_sha256"), str) or len(integrity["artifact_sha256"]) != 64:
        raise SystemExit(f"FAIL: {engine_id} has no concrete artifact SHA-256")
if metadata.get("target", {}).get("os") != "macos" or metadata.get("target", {}).get("architecture") != "arm64":
    raise SystemExit("FAIL: build metadata target is not macOS arm64")
if not metadata.get("source_revisions") or not metadata.get("toolchain"):
    raise SystemExit("FAIL: build metadata lacks source revisions or toolchain evidence")
print("PASS: bundle inventory, source revisions, and declared readiness evidence are structurally consistent.")
PY

# Validate the signature of the outer app first; each nested Mach-O is separately
# checked below. Signature verification does not replace notarization or smoke tests.
codesign --verify --strict --verbose=2 "${APP_PATH}" >/dev/null 2>&1 || fail "outer app code signature invalid"

while IFS= read -r -d '' file; do
  description="$(file -b "${file}")"
  [[ "${description}" == *Mach-O* ]] || continue
  archs="$(lipo -archs "${file}" 2>/dev/null)" || fail "cannot inspect architecture: ${file#"${APP_PATH}/"}"
  [[ " ${archs} " == *" arm64 "* ]] || fail "Mach-O lacks arm64 slice: ${file#"${APP_PATH}/"} (${archs})"
  codesign --verify --strict --verbose=2 "${file}" >/dev/null 2>&1 || fail "nested code signature invalid: ${file#"${APP_PATH}/"}"
  deps="$(otool -L "${file}" 2>/dev/null)" || fail "cannot inspect linkage: ${file#"${APP_PATH}/"}"
  if grep -E '/(opt/homebrew|usr/local/(Cellar|opt))/' <<<"${deps}" >/dev/null; then
    fail "developer/Homebrew linkage found in ${file#"${APP_PATH}/"}"
  fi
done < <(find "${APP_PATH}/Contents/Frameworks/InferenceEngines" -type f -print0 2>/dev/null)

(
  cd "${APP_PATH}"
  shasum -a 256 -c "${HASH_FILE#"${APP_PATH}/"}"
) || fail "artifact hash verification failed"

echo "PASS: app signature, nested arm64 code, declared linkages, and artifact hashes verified."
echo "NOTE: this audit does not perform inference; smoke-test evidence must come from the release test run."

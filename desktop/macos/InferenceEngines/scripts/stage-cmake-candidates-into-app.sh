#!/usr/bin/env bash
set -Eeuo pipefail

# Stage locally built, pinned CMake candidates into an already-built .app.
# This signs nested executable code with the active Xcode identity but does not
# sign/notarize the outer app or mark engines ready. Xcode signs the app after this phase.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../../.." && pwd)"
CANDIDATE_ROOT="${MYAGENT_ENGINE_CANDIDATE_ROOT:-${REPO_ROOT}/build/macos-arm64-inference-artifacts/candidate}"
APP_PATH="${MYAGENT_MACOS_APP_PATH:-${REPO_ROOT}/desktop/build/macos/Build/Products/Release/desktop.app}"

fail() { echo "FAIL: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "required command missing: $1"; }

[[ -d "$APP_PATH/Contents" ]] || fail "macOS .app not found: $APP_PATH (set MYAGENT_MACOS_APP_PATH)"
[[ -f "$CANDIDATE_ROOT/candidate-build-metadata.json" ]] || fail "candidate metadata missing: $CANDIDATE_ROOT"
need python3
need shasum
need file
need lipo
need codesign

# Never overwrite an existing engine payload: it may contain user/test artifacts.
DEST="$APP_PATH/Contents/Frameworks/InferenceEngines"
[[ ! -e "$DEST/llama.cpp" && ! -e "$DEST/whisper.cpp" ]] || fail "legacy nested engine payload found; rebuild a clean .app before staging"
[[ ! -e "$DEST/llama-cli" && ! -e "$DEST/llama-server" && ! -e "$DEST/llama-gguf" && ! -e "$DEST/whisper-cli" ]] || fail "engine payload already exists; use a fresh .app build"
python3 - "$CANDIDATE_ROOT" <<'PY'
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1]).resolve(strict=True)
data = json.loads((root / "candidate-build-metadata.json").read_text(encoding="utf-8"))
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
    raise SystemExit("FAIL: candidate is not explicitly marked unsigned/unpackaged")
flags = data.get("acceptance")
if not isinstance(flags, dict) or any(flags.get(k) is not False for k in ("app_packaged", "signed_for_distribution", "notarized", "smoke_tested", "ready")):
    raise SystemExit("FAIL: candidate acceptance flags are not explicitly false")
required = {
    "llama.cpp/bin/llama-cli",
    "llama.cpp/bin/llama-server",
    "llama.cpp/bin/llama-gguf",
    "whisper.cpp/bin/whisper-cli",
}
seen = set()
for item in data.get("artifacts", []):
    rel = item.get("path")
    if not isinstance(rel, str) or pathlib.PurePosixPath(rel).is_absolute() or ".." in pathlib.PurePosixPath(rel).parts:
        raise SystemExit(f"FAIL: unsafe artifact path: {rel!r}")
    path = (root / rel).resolve(strict=True)
    if root not in path.parents or not path.is_file():
        raise SystemExit(f"FAIL: artifact missing/outside candidate root: {rel}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != item.get("sha256") or path.stat().st_size != item.get("size_bytes"):
        raise SystemExit(f"FAIL: candidate artifact digest/size mismatch: {rel}")
    seen.add(rel)
if not required.issubset(seen):
    raise SystemExit("FAIL: required llama.cpp/whisper.cpp binaries missing from candidate metadata")
print("PASS: candidate metadata and artifact digests")
PY

mkdir -p "$DEST" "$APP_PATH/Contents/Resources/InferenceEngines"
# Keep Mach-O files as direct children of the code-signing directory.
install -m 755 "$CANDIDATE_ROOT/llama.cpp/bin/llama-cli" "$DEST/llama-cli"
install -m 755 "$CANDIDATE_ROOT/llama.cpp/bin/llama-server" "$DEST/llama-server"
install -m 755 "$CANDIDATE_ROOT/llama.cpp/bin/llama-gguf" "$DEST/llama-gguf"
install -m 755 "$CANDIDATE_ROOT/whisper.cpp/bin/whisper-cli" "$DEST/whisper-cli"
cp "$CANDIDATE_ROOT/candidate-build-metadata.json" "$APP_PATH/Contents/Resources/InferenceEngines/candidate-build-metadata.json"

# Sign nested executables before Xcode signs the outer application bundle.
SIGN_IDENTITY="${EXPANDED_CODE_SIGN_IDENTITY:-${CODE_SIGN_IDENTITY:--}}"
for rel in "llama-cli" "llama-server" "llama-gguf" "whisper-cli"; do
  path="$DEST/$rel"
  codesign --force --sign "$SIGN_IDENTITY" --options runtime --timestamp=none "$path"
  codesign --verify --strict --verbose=2 "$path"
done

# Generate a fresh payload inventory from the staged files. Hashes are evidence
# of byte identity only; readiness remains false until signature and model smoke
# tests pass on the final signed .app.
python3 - "$APP_PATH" <<'PY'
import hashlib, json, pathlib, platform, sys
app = pathlib.Path(sys.argv[1]).resolve(strict=True)
frameworks = app / "Contents/Frameworks/InferenceEngines"
resources = app / "Contents/Resources/InferenceEngines"
candidate_metadata = json.loads((resources / "candidate-build-metadata.json").read_text(encoding="utf-8"))
artifacts = []
for rel in ("llama-cli", "llama-server", "llama-gguf", "whisper-cli"):
    path = frameworks / rel
    if not path.is_file():
        raise SystemExit(f"FAIL: staged artifact missing: {path}")
    artifacts.append({"path": str(path.relative_to(app)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "size_bytes": path.stat().st_size})
manifest = {
    "schema_version": 1,
    "status": "staged_unsigned_not_ready",
    "target": {"os": "macos", "architecture": platform.machine()},
    "build_profiles": candidate_metadata["build_profiles"],
    "artifacts": artifacts,
    "engines": {
        "llama.cpp": {"packaged": True, "signature_verified": False, "digest_verified": True, "smoke_test_passed": False, "ready": False},
        "whisper.cpp": {"packaged": True, "signature_verified": False, "digest_verified": True, "smoke_test_passed": False, "ready": False},
        "ONNX Runtime": {"packaged": False, "signature_verified": False, "digest_verified": False, "smoke_test_passed": False, "ready": False},
        "MLC LLM": {"packaged": False, "signature_verified": False, "digest_verified": False, "smoke_test_passed": False, "ready": False},
    },
    "generation_enabled": False,
    "limitations": ["Staging is not signing or notarization.", "Digest checks do not prove code-signature trust.", "Do not enable inference until final-bundle signature verification and a real model-backed generation smoke test pass.", "ONNX Runtime and MLC LLM are not included by the current candidate build."],
}
(resources / "staged-engine-payload.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(f"Wrote staged inventory: {resources / 'staged-engine-payload.json'}")
PY

for rel in "llama-cli" "llama-server" "llama-gguf" "whisper-cli"; do
  path="$DEST/$rel"
  desc="$(file -b "$path")"
  [[ "$desc" == *"Mach-O"* ]] || fail "staged artifact is not Mach-O: $rel"
  archs="$(lipo -archs "$path")"
  [[ " $archs " == *" arm64 "* ]] || fail "staged artifact lacks arm64: $rel ($archs)"
  echo "PASS staged artifact: $rel [$archs]"
done

echo
echo "STAGING COMPLETE (NOT ENGINE ACCEPTANCE)"
echo "App: $APP_PATH"
echo "Payload: $DEST"
echo "Next: Xcode signs the outer app; then run verify-bundle.sh, a text GGUF smoke test and a Gemma vision smoke test."

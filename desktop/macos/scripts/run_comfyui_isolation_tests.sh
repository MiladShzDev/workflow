#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
PROJECT="$ROOT/desktop/macos/Runner.xcodeproj"
DERIVED_DATA="${DERIVED_DATA_PATH:-$ROOT/build/comfyui-isolation-derived}"
ARCHIVE="${PRODUCTION_ARCHIVE_PATH:-$ROOT/build/comfyui-production-release.xcarchive}"
TEST_SERVICE="$DERIVED_DATA/Build/Products/Release/desktop.app/Contents/XPCServices/ComfyUIHostService.xpc"
PRODUCTION_SERVICE="$ARCHIVE/Products/Applications/desktop.app/Contents/XPCServices/ComfyUIHostService.xpc"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

command -v xcodebuild >/dev/null
command -v codesign >/dev/null
command -v plutil >/dev/null
command -v strings >/dev/null

xcodebuild \
  -project "$PROJECT" \
  -scheme ComfyUIIsolationTests \
  -configuration Release \
  -destination 'platform=macOS' \
  -derivedDataPath "$DERIVED_DATA" \
  test \
  ENABLE_TESTABILITY=YES \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS='$(inherited) COMFYUI_ISOLATION_PROBE'

# XCTest signs nested host services with test-runner entitlements (including
# broad temporary filesystem access). Rebuild the probe-enabled Release app
# outside the test action so the artifact inspected below carries only the
# service target's declared production entitlements.
xcodebuild \
  -project "$PROJECT" \
  -scheme Runner \
  -configuration Release \
  -destination 'generic/platform=macOS' \
  -derivedDataPath "$DERIVED_DATA" \
  build \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS='$(inherited) COMFYUI_ISOLATION_PROBE'

test -d "$TEST_SERVICE"

xcodebuild \
  -project "$PROJECT" \
  -target ComfyUIHostService \
  -configuration Release \
  -showBuildSettings \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS='$(inherited) COMFYUI_ISOLATION_PROBE' > "$TMP/test-build-settings.txt"
xcodebuild \
  -project "$PROJECT" \
  -target ComfyUIHostService \
  -configuration Release \
  -showBuildSettings \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS= > "$TMP/production-build-settings.txt"

for setting in CODE_SIGN_ENTITLEMENTS CODE_SIGN_INJECT_BASE_ENTITLEMENTS CODE_SIGN_STYLE CODE_SIGN_IDENTITY CODE_SIGNING_REQUIRED CODE_SIGNING_ALLOWED DEVELOPMENT_TEAM INFOPLIST_FILE PRODUCT_BUNDLE_IDENTIFIER PRODUCT_NAME MACOSX_DEPLOYMENT_TARGET SWIFT_VERSION SKIP_INSTALL; do
  grep -E "^[[:space:]]*$setting = " "$TMP/test-build-settings.txt" | sed 's/^[[:space:]]*//' | sort -u > "$TMP/test-$setting.txt"
  grep -E "^[[:space:]]*$setting = " "$TMP/production-build-settings.txt" | sed 's/^[[:space:]]*//' | sort -u > "$TMP/production-$setting.txt"
  diff -u "$TMP/production-$setting.txt" "$TMP/test-$setting.txt"
done

xcodebuild \
  -project "$PROJECT" \
  -scheme Runner \
  -configuration Release \
  -destination 'generic/platform=macOS' \
  -derivedDataPath "$DERIVED_DATA" \
  -archivePath "$ARCHIVE" \
  archive \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS=

test -d "$PRODUCTION_SERVICE"
TEST_EXECUTABLE="$TEST_SERVICE/Contents/MacOS/ComfyUIHostService"
PRODUCTION_EXECUTABLE="$PRODUCTION_SERVICE/Contents/MacOS/ComfyUIHostService"
test -x "$TEST_EXECUTABLE"
test -x "$PRODUCTION_EXECUTABLE"

codesign --verify --strict --verbose=2 "$TEST_SERVICE"
codesign --verify --strict --verbose=2 "$PRODUCTION_SERVICE"

codesign -d --entitlements :- "$TEST_SERVICE" > "$TMP/test-entitlements.plist" 2>/dev/null
codesign -d --entitlements :- "$PRODUCTION_SERVICE" > "$TMP/production-entitlements.plist" 2>/dev/null
plutil -convert xml1 -o "$TMP/test-entitlements.xml" "$TMP/test-entitlements.plist"
plutil -convert xml1 -o "$TMP/production-entitlements.xml" "$TMP/production-entitlements.plist"
diff -u "$TMP/production-entitlements.xml" "$TMP/test-entitlements.xml"

codesign -dr - "$TEST_SERVICE" 2>&1 | sed -n 's/^designated => //p' > "$TMP/test-requirement.txt"
codesign -dr - "$PRODUCTION_SERVICE" 2>&1 | sed -n 's/^designated => //p' > "$TMP/production-requirement.txt"
test -s "$TMP/test-requirement.txt"
test -s "$TMP/production-requirement.txt"
diff -u "$TMP/production-requirement.txt" "$TMP/test-requirement.txt"

codesign -dv --verbose=4 "$TEST_SERVICE" 2>&1 | awk -F= '/^Identifier=/{print $2}' > "$TMP/test-identifier.txt"
codesign -dv --verbose=4 "$PRODUCTION_SERVICE" 2>&1 | awk -F= '/^Identifier=/{print $2}' > "$TMP/production-identifier.txt"
codesign -dv --verbose=4 "$TEST_SERVICE" 2>&1 | awk -F= '/^TeamIdentifier=/{print $2}' > "$TMP/test-team.txt"
codesign -dv --verbose=4 "$PRODUCTION_SERVICE" 2>&1 | awk -F= '/^TeamIdentifier=/{print $2}' > "$TMP/production-team.txt"
diff -u "$TMP/production-identifier.txt" "$TMP/test-identifier.txt"
diff -u "$TMP/production-team.txt" "$TMP/test-team.txt"
grep -Fxq 'dev.miladshz.myagent.ComfyUIHostService' "$TMP/test-identifier.txt"
test -s "$TMP/test-team.txt"

for key in CFBundleIdentifier CFBundlePackageType XPCService:ServiceType; do
  # PlistBuddy uses colon-delimited paths for nested dictionaries.
  safe_key="${key//:/-}"
  /usr/libexec/PlistBuddy -c "Print :$key" "$TEST_SERVICE/Contents/Info.plist" > "$TMP/test-$safe_key.txt"
  /usr/libexec/PlistBuddy -c "Print :$key" "$PRODUCTION_SERVICE/Contents/Info.plist" > "$TMP/production-$safe_key.txt"
  diff -u "$TMP/production-$safe_key.txt" "$TMP/test-$safe_key.txt"
done
echo "PASS: signed XPC Info.plist metadata matches."

if strings "$PRODUCTION_EXECUTABLE" | grep -Fq 'runIsolationProbeEvidence'; then
  echo "production Release archive unexpectedly contains the test-only XPC selector" >&2
  exit 1
fi

echo "PASS: clean probe-enabled Release and production XPC service signed entitlements and identity metadata match."
echo "LIMIT: this does not prove network denial, filesystem confinement, child inheritance or sandbox-attributed denials."

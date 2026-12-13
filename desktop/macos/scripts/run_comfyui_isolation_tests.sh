#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
PROJECT="$ROOT/desktop/macos/Runner.xcodeproj"
DERIVED_DATA="${DERIVED_DATA_PATH:-$ROOT/build/comfyui-isolation-derived}"
ARCHIVE="${PRODUCTION_ARCHIVE_PATH:-$ROOT/build/comfyui-production-release.xcarchive}"
TEST_APP="$DERIVED_DATA/Build/Products/Release/desktop.app"
TEST_SERVICE="$TEST_APP/Contents/XPCServices/ComfyUIHostService.xpc"
PRODUCTION_SERVICE="$ARCHIVE/Products/Applications/desktop.app/Contents/XPCServices/ComfyUIHostService.xpc"
TMP="$(mktemp -d)"
LISTENER_PID=""
cleanup() {
  if [[ -n "$LISTENER_PID" ]]; then
    kill "$LISTENER_PID" 2>/dev/null || true
    wait "$LISTENER_PID" 2>/dev/null || true
  fi
  rm -rf "$TMP"
}
trap cleanup EXIT

command -v xcodebuild >/dev/null
command -v codesign >/dev/null
command -v plutil >/dev/null
command -v strings >/dev/null
command -v python3 >/dev/null
command -v log >/dev/null

# An unsandboxed, fixed loopback listener provides a live positive control.
# The XPC service probe uses the same fixed address/port and must never connect.
python3 -u - "$TMP" > "$TMP/tcp-listener.log" 2>&1 <<'PY' &
import pathlib
import socket
import sys

root = pathlib.Path(sys.argv[1])
listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
listener.bind(("127.0.0.1", 43821))
listener.listen(4)
listener.settimeout(0.2)
(root / "tcp-listener.ready").write_text("ready", encoding="utf-8")
events = root / "tcp-listener.events"
while True:
    try:
        connection, _ = listener.accept()
    except socket.timeout:
        continue
    with connection:
        connection.settimeout(0.5)
        try:
            payload = connection.recv(128)
        except socket.timeout:
            payload = b""
    event = "CONTROL" if payload == b"MYAGENT_SANDBOX_POSITIVE_CONTROL" else "UNEXPECTED"
    with events.open("a", encoding="utf-8") as stream:
        stream.write(event + chr(10))
    print(event, flush=True)
PY
LISTENER_PID=$!
for _ in $(seq 1 50); do
  [[ -f "$TMP/tcp-listener.ready" ]] && break
  kill -0 "$LISTENER_PID" 2>/dev/null || {
    cat "$TMP/tcp-listener.log" >&2
    echo "ERROR: fixed TCP positive-control listener failed to start." >&2
    exit 1
  }
  sleep 0.1
done
test -f "$TMP/tcp-listener.ready"
python3 -c 'import socket; s=socket.create_connection(("127.0.0.1", 43821), timeout=2); s.sendall(b"MYAGENT_SANDBOX_POSITIVE_CONTROL"); s.close()'
for _ in $(seq 1 30); do
  grep -Fxq "CONTROL" "$TMP/tcp-listener.events" 2>/dev/null && break
  sleep 0.1
done
grep -Fxq "CONTROL" "$TMP/tcp-listener.events"
echo "PASS: external IPv4 TCP listener positive control is active."

set -o pipefail
xcodebuild \
  -project "$PROJECT" \
  -scheme ComfyUIIsolationTests \
  -configuration Release \
  -destination 'platform=macOS' \
  -derivedDataPath "$DERIVED_DATA" \
  test \
  ENABLE_TESTABILITY=YES \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS='$(inherited) COMFYUI_ISOLATION_PROBE' \
  2>&1 | tee "$TMP/xcodebuild-test.log"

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
TEST_APP_EXECUTABLE="$TEST_APP/Contents/MacOS/desktop"
test -x "$TEST_APP_EXECUTABLE"

# Run the probe-enabled Release app directly, outside XCTest. The embedded
# service is therefore launched with its own declared Release entitlements.
LOG_START="$(date '+%Y-%m-%d %H:%M:%S')"
if ! "$TEST_APP_EXECUTABLE" --comfyui-isolation-probe > "$TMP/probe-run.log" 2>&1; then
  cat "$TMP/probe-run.log" >&2
  echo "ERROR: clean Release XPC probe launcher failed." >&2
  exit 1
fi
cat "$TMP/probe-run.log"
SERVICE_PID="$(sed -n 's/^MYAGENT_COMFYUI_PROBE_PID=//p' "$TMP/probe-run.log" | tail -n 1)"
PEER_PID="$(sed -n 's/^MYAGENT_COMFYUI_PROBE_PEER_PID=//p' "$TMP/probe-run.log" | tail -n 1)"
SOCKET_ERRNO="$(sed -n 's/^MYAGENT_COMFYUI_TCP_SOCKET_ERRNO=//p' "$TMP/probe-run.log" | tail -n 1)"
CONNECT_ERRNO="$(sed -n 's/^MYAGENT_COMFYUI_TCP_CONNECT_ERRNO=//p' "$TMP/probe-run.log" | tail -n 1)"
[[ "$SERVICE_PID" =~ ^[1-9][0-9]*$ ]]
[[ "$PEER_PID" == "$SERVICE_PID" ]]
[[ "$SOCKET_ERRNO" == "0" ]]
[[ "$CONNECT_ERRNO" == "1" || "$CONNECT_ERRNO" == "13" ]]

sleep 0.25
kill "$LISTENER_PID"
wait "$LISTENER_PID" 2>/dev/null || true
LISTENER_PID=""
[[ "$(grep -c '^CONTROL$' "$TMP/tcp-listener.events")" -eq 1 ]]
if grep -Fxq "UNEXPECTED" "$TMP/tcp-listener.events"; then
  echo "ERROR: the sandboxed XPC service reached the TCP positive-control listener." >&2
  exit 1
fi
echo "PASS: XPC service did not reach the active IPv4 TCP listener."

# A syscall errno is insufficient; require a kernel sandbox denial correlated
# to the independently verified live XPC service PID.
log show --start "$LOG_START" --style compact \
  --predicate 'eventMessage CONTAINS[c] "ComfyUIHostService" AND eventMessage CONTAINS[c] "deny"' \
  > "$TMP/sandbox-denials.log"
if ! grep -E 'ComfyUIHostService\('"$SERVICE_PID"'\).*deny\([0-9]+\).*network-(outbound|inbound|bind)' "$TMP/sandbox-denials.log"; then
  echo "ERROR: no sandbox network-denial record correlated to XPC PID $SERVICE_PID." >&2
  echo "The syscall result is inconclusive without independent sandbox attribution." >&2
  exit 1
fi
echo "PASS: sandbox denial log is correlated to the live XPC service PID and network operation."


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
echo "LIMIT: this proves only one IPv4 loopback TCP denial in the XPC service; it does not prove IPv6, UDP, DNS, raw sockets, child inheritance, filesystem confinement or lifecycle cleanup."
 "$TMP/tcp-listener.events")" -eq 1 ]]
if grep -Fxq "UNEXPECTED" "$TMP/tcp-listener.events"; then
  echo "ERROR: the sandboxed XPC service reached the TCP positive-control listener." >&2
  exit 1
fi
echo "PASS: XPC service did not reach the active IPv4 TCP listener."

# A syscall errno is insufficient; require a kernel sandbox denial correlated
# to the independently verified live XPC service PID.
log show --start "$LOG_START" --style compact \
  --predicate 'eventMessage CONTAINS[c] "ComfyUIHostService" AND eventMessage CONTAINS[c] "deny"' \
  > "$TMP/sandbox-denials.log"
if ! grep -E "ComfyUIHostService\\(${SERVICE_PID}\\).*deny\\([0-9]+\\).*network-(outbound|inbound|bind)" "$TMP/sandbox-denials.log"; then
  echo "ERROR: no sandbox network-denial record correlated to XPC PID ${SERVICE_PID}." >&2
  echo "The syscall result is inconclusive without independent sandbox attribution." >&2
  exit 1
fi
echo "PASS: sandbox denial log is correlated to the live XPC service PID and network operation."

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
echo "LIMIT: this proves only one IPv4 loopback TCP denial in the XPC service; it does not prove IPv6, UDP, DNS, raw sockets, child inheritance, filesystem confinement or lifecycle cleanup."

# Computer Use macOS TCC acceptance runbook

**Status:** source readiness updated; local macOS build and TCC validation NOT RUN.

## Scope and security boundary

The current macOS pointer/keyboard adapter sends Apple Events to **System Events** through `osascript`. The selected-window capture path invokes the system `screencapture` utility. These are separate macOS privacy boundaries:

- **Automation / Apple Events:** the Debug/Profile app sandbox must allow Apple Events to the System Events bundle, and the app must declare `NSAppleEventsUsageDescription`.
- **Screen Recording:** the user must grant the app/process responsible for the selected-window capture permission in macOS Privacy & Security.
- **Accessibility:** grant only if macOS requests it for the actual responsible app. Do not grant unrelated apps or disable macOS security controls to work around a denial.
- **File import:** the existing user-selected-file entitlement and explicit file picker remain the access path; no broad filesystem entitlement is added.

The source review found that both macOS entitlements files enable App Sandbox, while the shared Info.plist had no Apple Events usage description and Debug/Profile had no System Events Apple Events exception. The current adapter explicitly targets System Events. The Debug/Profile entitlement now grants only the required System Events bundle identifier; it does not grant Apple Events to arbitrary target applications directly.

Apple's App Sandbox documentation distinguishes scripting-targets from the temporary Apple Events exception. System Events does not expose a scripting access group for the UI input operations used here, so the current System Events adapter requires the narrowly named target exception. See:
- https://developer.apple.com/documentation/BundleResources/Entitlements/com.apple.security.automation.apple-events
- https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/AppSandboxTemporaryExceptionEntitlements.html

**Distribution caveat:** the temporary Apple Events exception is present only in `DebugProfile.entitlements` for local Debug/Profile acceptance. `Release.entitlements` is intentionally unchanged. Do not copy this exception into Release or claim packaged Release acceptance until the distribution target (Developer ID/direct distribution versus Mac App Store) and entitlement review are resolved. Apple notes that temporary Apple Events exceptions can be subject to App Review restrictions.

## Source changes in this batch

- `desktop/macos/Runner/Info.plist`: added an explicit, user-facing `NSAppleEventsUsageDescription`.
- `desktop/macos/Runner/DebugProfile.entitlements`: added `com.apple.security.temporary-exception.apple-events = com.apple.systemevents`.
- `desktop/test/macos_permission_manifest_test.dart`: added a regression test that guards the Debug permission manifest.
- Source commits: `d78da28329de80514052d102a7cdf9882985cd77`, `753e58c2999f2faab0885622060d380d499ef508`, `fe293ba3d7cdc0c1e4a730af7e5083847f43e4f7`.

## Local validation sequence

Run each command on the macOS development machine. These commands are not considered passed until their actual output is recorded.

### 1. Dart formatting and manifest regression

From `desktop/`:

```bash
dart format lib/main.dart lib/services test/macos_permission_manifest_test.dart
dart format --output=none --set-exit-if-changed lib/main.dart lib/services test/macos_permission_manifest_test.dart
flutter test test/macos_permission_manifest_test.dart
flutter analyze
```

Then run the complete Flutter suite:

```bash
flutter test
```

### 2. Build and inspect the actual Debug app bundle

From `desktop/`:

```bash
flutter build macos --debug
APP="build/macos/Build/Products/Debug/desktop.app"
test -d "$APP"
plutil -lint "$APP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c 'Print :NSAppleEventsUsageDescription' "$APP/Contents/Info.plist"
codesign -d --entitlements :- "$APP" 2>/dev/null
```

Confirm the signed bundle contains:
- `com.apple.security.app-sandbox = true`
- `com.apple.security.temporary-exception.apple-events = com.apple.systemevents`
- `NSAppleEventsUsageDescription` with the expected user-facing reason.

Do not infer the signed entitlements from the source plist alone.

### 3. TCC permission acceptance

1. Launch the built Debug app and the source-checkout Backend using the existing Debug startup instructions in `docs/backend/COMPUTER_USE_APPROVAL_LIFECYCLE.md`.
2. In a Local Ollama Chat request, enable Computer Use and select one running application and one of its windows.
3. Trigger the selected-window capture. When macOS asks, grant Screen Recording to the responsible MYAGENT app/process. If Automation asks, allow MYAGENT to control **System Events**. Grant Accessibility only if the actual prompt or Settings entry requires it.
4. Retry capture after granting permission. Confirm a PNG capture succeeds and the UI receives only opaque payload metadata, not image bytes.
5. Reject the disclosure. Confirm no Ollama generation request is sent.
6. Repeat with a new request, approve the disclosure, and confirm the selected Local Ollama model receives the approved image. The response must be correlated to the same request, conversation, Provider and model.
7. Repeat the flow with an explicitly selected PNG/JPEG file. Confirm the 8 MiB limit and approval step.
8. Revoke each permission in System Settings and repeat the corresponding operation. The operation must fail closed with a clear error; it must not silently fall back to full-screen capture, a different Provider, or another transport.

### 4. Live Ollama image test prerequisites

- Ollama must already be running on loopback.
- Use an already-installed **vision-capable** model. A text-only model is not valid evidence for image understanding.
- Record the exact `ollama --version`, model identifier and `ollama list` output.
- Use a non-sensitive test image with a known visual fact, and verify the response reflects that fact.
- Do not use private screen content for the first smoke test.

### 5. Evidence to return

Provide the complete terminal output for:
- the two Dart format commands;
- focused manifest test, full Flutter tests and `flutter analyze`;
- `flutter build macos --debug`;
- `plutil` and `codesign` inspection.

For the manual run, report macOS version, app bundle identifier, whether Screen Recording / Automation / Accessibility prompts appeared, which app was listed as the responsible app in System Settings, capture success/failure, rejection behavior, approved Ollama model and whether the known visual fact was recognized.

## Acceptance status

This source update only prepares the Debug/Profile TCC declaration. It does **not** establish:
- a successful macOS build;
- that TCC attributes child `screencapture` / `osascript` processes to the expected app;
- Screen Recording, Automation or Accessibility permission acceptance;
- live Ollama image understanding;
- end-to-end approval/rejection correctness on macOS;
- Release signing, notarization or Mac App Store compatibility.

Computer Use feature gates remain disabled until those local checks and the remaining CU-BD contract gates pass.

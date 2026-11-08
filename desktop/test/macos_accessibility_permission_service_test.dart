import 'package:desktop/services/macos_accessibility_permission_service.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');

  tearDown(() {
    debugDefaultTargetPlatformOverride = null;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
  });

  test('reads Accessibility trust from the native app bridge', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      expect(call.method, 'getAccessibilityAuthorizationStatus');
      return true;
    });

    expect(
      await MacOSAccessibilityPermissionService.isTrusted(),
      isTrue,
    );
  });

  test('requests Accessibility prompt only through explicit service call', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    var requestCalled = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      expect(call.method, 'requestAccessibilityAuthorization');
      requestCalled = true;
      return false;
    });

    expect(
      await MacOSAccessibilityPermissionService.requestAccess(),
      isFalse,
    );
    expect(requestCalled, isTrue);
  });

  test('does not expose macOS Accessibility APIs on other platforms', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.linux;

    await expectLater(
      MacOSAccessibilityPermissionService.requestAccess(),
      throwsUnsupportedError,
    );
  });
}

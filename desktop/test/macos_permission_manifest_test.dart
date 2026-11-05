import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('Debug and Release declare sandboxed System Events automation', () {
    final infoPlist = File('macos/Runner/Info.plist').readAsStringSync();
    final debugEntitlements =
        File('macos/Runner/DebugProfile.entitlements').readAsStringSync();
    final releaseEntitlements =
        File('macos/Runner/Release.entitlements').readAsStringSync();

    expect(infoPlist, contains('<key>NSAppleEventsUsageDescription</key>'));
    expect(
      infoPlist,
      contains(
        'MYAGENT uses System Events to perform computer interactions only when you explicitly request and approve them.',
      ),
    );

    for (final entitlements in [debugEntitlements, releaseEntitlements]) {
      expect(
        entitlements,
        matches(
          RegExp(
            r'<key>com.apple.security.app-sandbox</key>\s*<true/>',
          ),
        ),
      );
      expect(
        entitlements,
        matches(
          RegExp(
            r'<key>com.apple.security.automation.apple-events</key>\s*<true/>',
          ),
        ),
      );
      expect(
        entitlements,
        isNot(contains('com.apple.security.temporary-exception.apple-events')),
      );
    }
  });
}

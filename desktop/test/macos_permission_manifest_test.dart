import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('Debug macOS app declares explicit System Events automation access', () {
    final infoPlist = File('macos/Runner/Info.plist').readAsStringSync();
    final debugEntitlements =
        File('macos/Runner/DebugProfile.entitlements').readAsStringSync();

    expect(infoPlist, contains('<key>NSAppleEventsUsageDescription</key>'));
    expect(
      infoPlist,
      contains(
        'MYAGENT uses System Events to perform computer interactions only when you explicitly request and approve them.',
      ),
    );
    expect(
      debugEntitlements,
      contains(
        '<key>com.apple.security.temporary-exception.apple-events</key>',
      ),
    );
    expect(
      debugEntitlements,
      contains('<string>com.apple.systemevents</string>'),
    );
  });
}

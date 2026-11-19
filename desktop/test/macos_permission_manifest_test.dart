import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('uses the canonical MyAgent bundle identifier and configurable local signing', () {
    final appConfig = File('macos/Runner/Configs/AppInfo.xcconfig').readAsStringSync();
    final project = File('macos/Runner.xcodeproj/project.pbxproj').readAsStringSync();
    final infoPlist = File('macos/Runner/Info.plist').readAsStringSync();

    expect(appConfig, contains('PRODUCT_BUNDLE_IDENTIFIER = dev.miladshz.myagent'));
    expect(appConfig, contains('MYAGENT_MACOS_SIGNING_IDENTITY = -'));
    expect(infoPlist, contains('<key>CFBundleDisplayName</key>\n\t<string>MyAgent</string>'));
    expect(project, contains('CODE_SIGN_IDENTITY = "\$(MYAGENT_MACOS_SIGNING_IDENTITY)"'));
    expect(project, isNot(contains('com.example.desktop')));
  });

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
        matches(
          RegExp(
            r'<key>com.apple.security.files.user-selected.read-write</key>\s*<true/>',
          ),
        ),
      );
      expect(
        entitlements,
        isNot(contains('com.apple.security.temporary-exception.apple-events')),
      );
    }
  });

  test('native model-storage access validates the selected root and releases scope', () {
    final appDelegate = File('macos/Runner/AppDelegate.swift').readAsStringSync();

    expect(appDelegate, contains('beginManagedModelStorageAccess'));
    expect(appDelegate, contains('endManagedModelStorageAccess'));
    expect(appDelegate, contains('startAccessingSecurityScopedResource()'));
    expect(appDelegate, contains('stopAccessingSecurityScopedResource()'));
    expect(appDelegate, contains('selectedPath == expectedURL.path'));
    expect(appDelegate, contains('managedModelStorageAccesses.removeAll()'));
    final scopeStart = appDelegate.indexOf(
      'selectedURL.startAccessingSecurityScopedResource()',
    );
    final storageProbe = appDelegate.indexOf(
      'FileManager.default.fileExists(\n            atPath: selectedURL.path',
    );
    expect(scopeStart, greaterThanOrEqualTo(0));
    expect(storageProbe, greaterThan(scopeStart));
  });
}

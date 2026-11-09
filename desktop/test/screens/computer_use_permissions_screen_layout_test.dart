import 'package:desktop/screens/computer_use_permissions_screen.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');

  tearDown(() async {
    debugDefaultTargetPlatformOverride = null;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
    await TestWidgetsFlutterBinding.ensureInitialized()
        .window
        .clearPhysicalSizeTestValue();
    TestWidgetsFlutterBinding.ensureInitialized()
        .window
        .clearDevicePixelRatioTestValue();
  });

  testWidgets(
    'permissions screen remains scrollable without overflow in a short window',
    (tester) async {
      debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
      tester.view.physicalSize = const Size(900, 600);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, (call) async {
        switch (call.method) {
          case 'getAccessibilityAuthorizationStatus':
          case 'getScreenRecordingAuthorizationStatus':
            return false;
          default:
            fail('Unexpected native method: ${call.method}');
        }
      });

      await tester.pumpWidget(
        const MaterialApp(home: ComputerUsePermissionsScreen()),
      );
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.byType(SingleChildScrollView), findsOneWidget);

      await tester.scrollUntilVisible(
        find.text('Request access'),
        240,
        scrollable: find.descendant(
          of: find.byType(SingleChildScrollView),
          matching: find.byType(Scrollable),
        ).first,
      );
      expect(find.text('Request access'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}

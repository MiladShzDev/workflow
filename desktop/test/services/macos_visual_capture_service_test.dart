import 'dart:typed_data';

import 'package:desktop/services/macos_visual_capture_service.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
  });

  test('requests one bounded capture for the exact approved application', () async {
    final bytes = Uint8List.fromList([0x89, 0x50, 0x4e, 0x47, ...List<int>.filled(32, 1)]);
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      expect(call.method, 'captureApprovedVisualWindow');
      expect(call.arguments, {'applicationId': 'com.example.editor'});
      return {
        'image': bytes,
        'window_id': 42,
        'window_frame': {'x': 10.0, 'y': 20.0, 'width': 800.0, 'height': 600.0},
      };
    });
    final result = await MacOSVisualCaptureService.captureOneVisibleWindow(
      applicationId: 'com.example.editor',
    );
    expect(result.bytes, bytes);
    expect(result.windowId, 42);
    expect(result.windowFrame, {
      'x': 10.0, 'y': 20.0, 'width': 800.0, 'height': 600.0,
    });
  });

  test('rejects invalid capture-time geometry', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async => {
      'image': Uint8List.fromList([0x89, 0x50, 0x4e, 0x47, ...List<int>.filled(32, 1)]),
      'window_id': 42,
      'window_frame': {'x': 0.0, 'y': 0.0, 'width': double.nan, 'height': 600.0},
    });
    await expectLater(
      MacOSVisualCaptureService.captureOneVisibleWindow(applicationId: 'com.example.editor'),
      throwsFormatException,
    );
  });

  test('rejects malformed application scope before native invocation', () async {
    var invoked = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      invoked = true;
      return Uint8List(40);
    });
    await expectLater(
      MacOSVisualCaptureService.captureOneVisibleWindow(
        applicationId: '../outside',
      ),
      throwsArgumentError,
    );
    expect(invoked, isFalse);
  });

  test('rejects invalid or oversized native image bytes', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async => {
      'image': Uint8List(40),
      'window_id': 42,
      'window_frame': {'x': 0.0, 'y': 0.0, 'width': 800.0, 'height': 600.0},
    });
    await expectLater(
      MacOSVisualCaptureService.captureOneVisibleWindow(
        applicationId: 'com.example.editor',
      ),
      throwsFormatException,
    );
  });
}

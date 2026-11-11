import 'dart:typed_data';

import 'package:flutter/services.dart';

/// Local-only ScreenCaptureKit result for one exact native window.

class MacOSVisualCapture {
  const MacOSVisualCapture({required this.bytes, required this.windowId});

  final Uint8List bytes;
  final int windowId;
}

/// The native Runner checks its own Screen Recording TCC grant and requires
/// exactly one visible window for the approved application. No disk writes,
/// continuous stream, audio, or cursor capture are used.
class MacOSVisualCaptureService {
  MacOSVisualCaptureService._();

  static const MethodChannel _channel =
      MethodChannel('com.myagent/backend-supervisor');

  static Future<MacOSVisualCapture> captureOneVisibleWindow({
    required String applicationId,
  }) async {
    if (applicationId.trim().isEmpty ||
        applicationId.length > 255 ||
        !RegExp(r'^[A-Za-z0-9.-]+$').hasMatch(applicationId)) {
      throw ArgumentError('Invalid approved application identity.');
    }
    final result = await _channel.invokeMapMethod<String, dynamic>(
      'captureApprovedVisualWindow',
      {'applicationId': applicationId},
    ).timeout(const Duration(seconds: 15));
    final bytes = result?['image'];
    final windowId = result?['window_id'];
    if (bytes is! Uint8List ||
        bytes.length < 33 ||
        bytes.length > 4 * 1024 * 1024 ||
        bytes[0] != 0x89 ||
        bytes[1] != 0x50 ||
        bytes[2] != 0x4e ||
        bytes[3] != 0x47 ||
        windowId is! int ||
        windowId < 0 ||
        windowId > 0xffffffff) {
      throw const FormatException('Native Visual Capture returned invalid bounded PNG or window identity.');
    }
    return MacOSVisualCapture(bytes: bytes, windowId: windowId);
  }
}

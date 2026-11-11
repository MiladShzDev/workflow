import 'dart:typed_data';

import 'package:flutter/services.dart';

/// One-shot, local-only macOS ScreenCaptureKit bridge.
///
/// The native Runner checks its own Screen Recording TCC grant and requires
/// exactly one visible window for the approved application. No disk writes,
/// continuous stream, audio, or cursor capture are used.
class MacOSVisualCaptureService {
  MacOSVisualCaptureService._();

  static const MethodChannel _channel =
      MethodChannel('com.myagent/backend-supervisor');

  static Future<Uint8List> captureOneVisibleWindow({
    required String applicationId,
  }) async {
    if (applicationId.trim().isEmpty ||
        applicationId.length > 255 ||
        !RegExp(r'^[A-Za-z0-9.-]+$').hasMatch(applicationId)) {
      throw ArgumentError('Invalid approved application identity.');
    }
    final result = await _channel.invokeMethod<Uint8List>(
      'captureApprovedVisualWindow',
      {'applicationId': applicationId},
    ).timeout(const Duration(seconds: 15));
    if (result == null ||
        result.length < 33 ||
        result.length > 4 * 1024 * 1024 ||
        result[0] != 0x89 ||
        result[1] != 0x50 ||
        result[2] != 0x4e ||
        result[3] != 0x47) {
      throw const FormatException('Native Visual Capture returned invalid bounded PNG data.');
    }
    return result;
  }
}

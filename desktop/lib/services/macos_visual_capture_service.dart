import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/services.dart';

/// Local-only ScreenCaptureKit result for one exact native window.

class MacOSVisualCapture {
  const MacOSVisualCapture({
    required this.bytes,
    required this.windowId,
    required this.windowFrame,
  });

  final Uint8List bytes;
  final int windowId;
  final Map<String, double> windowFrame;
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
    required String operationId,
  }) async {
    if (applicationId.trim().isEmpty ||
        applicationId.length > 255 ||
        !RegExp(r'^[A-Za-z0-9.-]+
    final bytes = result?['image'];
    final windowId = result?['window_id'];
    final rawFrame = result?['window_frame'];
    if (bytes is! Uint8List ||
        bytes.length < 33 ||
        bytes.length > 4 * 1024 * 1024 ||
        bytes[0] != 0x89 ||
        bytes[1] != 0x50 ||
        bytes[2] != 0x4e ||
        bytes[3] != 0x47 ||
        windowId is! int ||
        windowId < 0 ||
        windowId > 0xffffffff ||
        rawFrame is! Map ||
        rawFrame.length != 4 ||
        !rawFrame.keys.toSet().containsAll(const ['x', 'y', 'width', 'height']) ||
        !rawFrame.values.every((value) => value is num && value.toDouble().isFinite) ||
        (rawFrame['width'] as num).toDouble() <= 0 ||
        (rawFrame['height'] as num).toDouble() <= 0) {
      throw const FormatException('Native Visual Capture returned invalid bounded PNG, window identity, or capture-time frame.');
    }
    final frame = <String, double>{
      for (final key in const ['x', 'y', 'width', 'height'])
        key: (rawFrame[key] as num).toDouble(),
    };
    if (frame.values.any((value) => value.abs() > 100000)) {
      throw const FormatException('Native Visual Capture frame is outside the supported coordinate bounds.');
    }
    return MacOSVisualCapture(bytes: bytes, windowId: windowId, windowFrame: frame);
  }

  /// Cancels an in-flight native capture for this exact Operation.
  ///
  /// ScreenCaptureKit may not interrupt an already-running system capture;
  /// the Runner still checks Task cancellation after every awaited operation
  /// and suppresses the image result.
  static Future<bool> cancelCapture(String operationId) async {
    if (!RegExp(r'^[A-Za-z0-9_-]{32,128}
).hasMatch(applicationId) ||
        !RegExp(r'^[A-Za-z0-9_-]{32,128}
    final bytes = result?['image'];
    final windowId = result?['window_id'];
    final rawFrame = result?['window_frame'];
    if (bytes is! Uint8List ||
        bytes.length < 33 ||
        bytes.length > 4 * 1024 * 1024 ||
        bytes[0] != 0x89 ||
        bytes[1] != 0x50 ||
        bytes[2] != 0x4e ||
        bytes[3] != 0x47 ||
        windowId is! int ||
        windowId < 0 ||
        windowId > 0xffffffff ||
        rawFrame is! Map ||
        rawFrame.length != 4 ||
        !rawFrame.keys.toSet().containsAll(const ['x', 'y', 'width', 'height']) ||
        !rawFrame.values.every((value) => value is num && value.toDouble().isFinite) ||
        (rawFrame['width'] as num).toDouble() <= 0 ||
        (rawFrame['height'] as num).toDouble() <= 0) {
      throw const FormatException('Native Visual Capture returned invalid bounded PNG, window identity, or capture-time frame.');
    }
    final frame = <String, double>{
      for (final key in const ['x', 'y', 'width', 'height'])
        key: (rawFrame[key] as num).toDouble(),
    };
    if (frame.values.any((value) => value.abs() > 100000)) {
      throw const FormatException('Native Visual Capture frame is outside the supported coordinate bounds.');
    }
    return MacOSVisualCapture(bytes: bytes, windowId: windowId, windowFrame: frame);
  }
}
).hasMatch(operationId)) {
      throw ArgumentError('Invalid approved visual capture scope.');
    }
    final Map<String, dynamic>? result;
    try {
      result = await _channel.invokeMapMethod<String, dynamic>(
        'captureApprovedVisualWindow',
        {'applicationId': applicationId, 'operationId': operationId},
      ).timeout(const Duration(seconds: 15));
    } on TimeoutException {
      try {
        await cancelCapture(operationId);
      } catch (_) {
        // The native task may already have completed or the channel may be
        // shutting down. The timed-out capture is never accepted by this call.
      }
      rethrow;
    }
    final bytes = result?['image'];
    final windowId = result?['window_id'];
    final rawFrame = result?['window_frame'];
    if (bytes is! Uint8List ||
        bytes.length < 33 ||
        bytes.length > 4 * 1024 * 1024 ||
        bytes[0] != 0x89 ||
        bytes[1] != 0x50 ||
        bytes[2] != 0x4e ||
        bytes[3] != 0x47 ||
        windowId is! int ||
        windowId < 0 ||
        windowId > 0xffffffff ||
        rawFrame is! Map ||
        rawFrame.length != 4 ||
        !rawFrame.keys.toSet().containsAll(const ['x', 'y', 'width', 'height']) ||
        !rawFrame.values.every((value) => value is num && value.toDouble().isFinite) ||
        (rawFrame['width'] as num).toDouble() <= 0 ||
        (rawFrame['height'] as num).toDouble() <= 0) {
      throw const FormatException('Native Visual Capture returned invalid bounded PNG, window identity, or capture-time frame.');
    }
    final frame = <String, double>{
      for (final key in const ['x', 'y', 'width', 'height'])
        key: (rawFrame[key] as num).toDouble(),
    };
    if (frame.values.any((value) => value.abs() > 100000)) {
      throw const FormatException('Native Visual Capture frame is outside the supported coordinate bounds.');
    }
    return MacOSVisualCapture(bytes: bytes, windowId: windowId, windowFrame: frame);
  }
}
).hasMatch(operationId)) {
      throw ArgumentError('Invalid Computer Use Operation identity.');
    }
    return await _channel.invokeMethod<bool>(
          'cancelApprovedVisualWindow',
          {'operationId': operationId},
        ) ??
        false;
  }
}
).hasMatch(applicationId) ||
        !RegExp(r'^[A-Za-z0-9_-]{32,128}
    final bytes = result?['image'];
    final windowId = result?['window_id'];
    final rawFrame = result?['window_frame'];
    if (bytes is! Uint8List ||
        bytes.length < 33 ||
        bytes.length > 4 * 1024 * 1024 ||
        bytes[0] != 0x89 ||
        bytes[1] != 0x50 ||
        bytes[2] != 0x4e ||
        bytes[3] != 0x47 ||
        windowId is! int ||
        windowId < 0 ||
        windowId > 0xffffffff ||
        rawFrame is! Map ||
        rawFrame.length != 4 ||
        !rawFrame.keys.toSet().containsAll(const ['x', 'y', 'width', 'height']) ||
        !rawFrame.values.every((value) => value is num && value.toDouble().isFinite) ||
        (rawFrame['width'] as num).toDouble() <= 0 ||
        (rawFrame['height'] as num).toDouble() <= 0) {
      throw const FormatException('Native Visual Capture returned invalid bounded PNG, window identity, or capture-time frame.');
    }
    final frame = <String, double>{
      for (final key in const ['x', 'y', 'width', 'height'])
        key: (rawFrame[key] as num).toDouble(),
    };
    if (frame.values.any((value) => value.abs() > 100000)) {
      throw const FormatException('Native Visual Capture frame is outside the supported coordinate bounds.');
    }
    return MacOSVisualCapture(bytes: bytes, windowId: windowId, windowFrame: frame);
  }
}
).hasMatch(operationId)) {
      throw ArgumentError('Invalid approved visual capture scope.');
    }
    final Map<String, dynamic>? result;
    try {
      result = await _channel.invokeMapMethod<String, dynamic>(
        'captureApprovedVisualWindow',
        {'applicationId': applicationId, 'operationId': operationId},
      ).timeout(const Duration(seconds: 15));
    } on TimeoutException {
      try {
        await cancelCapture(operationId);
      } catch (_) {
        // The native task may already have completed or the channel may be
        // shutting down. The timed-out capture is never accepted by this call.
      }
      rethrow;
    }
    final bytes = result?['image'];
    final windowId = result?['window_id'];
    final rawFrame = result?['window_frame'];
    if (bytes is! Uint8List ||
        bytes.length < 33 ||
        bytes.length > 4 * 1024 * 1024 ||
        bytes[0] != 0x89 ||
        bytes[1] != 0x50 ||
        bytes[2] != 0x4e ||
        bytes[3] != 0x47 ||
        windowId is! int ||
        windowId < 0 ||
        windowId > 0xffffffff ||
        rawFrame is! Map ||
        rawFrame.length != 4 ||
        !rawFrame.keys.toSet().containsAll(const ['x', 'y', 'width', 'height']) ||
        !rawFrame.values.every((value) => value is num && value.toDouble().isFinite) ||
        (rawFrame['width'] as num).toDouble() <= 0 ||
        (rawFrame['height'] as num).toDouble() <= 0) {
      throw const FormatException('Native Visual Capture returned invalid bounded PNG, window identity, or capture-time frame.');
    }
    final frame = <String, double>{
      for (final key in const ['x', 'y', 'width', 'height'])
        key: (rawFrame[key] as num).toDouble(),
    };
    if (frame.values.any((value) => value.abs() > 100000)) {
      throw const FormatException('Native Visual Capture frame is outside the supported coordinate bounds.');
    }
    return MacOSVisualCapture(bytes: bytes, windowId: windowId, windowFrame: frame);
  }
}

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

class MacOSAccessibilityPermissionService {
  static const MethodChannel _channel =
      MethodChannel('com.myagent/backend-supervisor');

  static Future<bool> isTrusted() async {
    _requireMacOS();
    return await _channel.invokeMethod<bool>(
          'getAccessibilityAuthorizationStatus',
        ) ??
        false;
  }

  static Future<bool> requestAccess() async {
    _requireMacOS();
    return await _channel.invokeMethod<bool>(
          'requestAccessibilityAuthorization',
        ) ??
        false;
  }

  /// Reads Screen Recording TCC state from the actual MyAgent Runner process.
  static Future<bool> isScreenRecordingTrusted() async {
    _requireMacOS();
    return await _channel.invokeMethod<bool>(
          'getScreenRecordingAuthorizationStatus',
        ) ??
        false;
  }

  /// Requests Screen Recording TCC only after an explicit user action.
  /// This OS grant is separate from per-Operation visual-capture consent.
  static Future<bool> requestScreenRecordingAccess() async {
    _requireMacOS();
    return await _channel.invokeMethod<bool>(
          'requestScreenRecordingAuthorization',
        ) ??
        false;
  }

  static Future<String> requestAutomationAccess() async {
    _requireMacOS();
    final response = await _channel.invokeMapMethod<String, dynamic>(
      'requestAutomationAuthorization',
    );
    final status = response?['status'];
    if (status is! String ||
        !const {'authorized', 'denied', 'unavailable', 'error'}
            .contains(status)) {
      throw PlatformException(
        code: 'invalid_automation_authorization_response',
        message: 'MyAgent received an invalid macOS Automation response.',
      );
    }
    return status;
  }

  static void _requireMacOS() {
    if (defaultTargetPlatform != TargetPlatform.macOS) {
      throw UnsupportedError(
        'Accessibility authorization is available only on macOS.',
      );
    }
  }
}

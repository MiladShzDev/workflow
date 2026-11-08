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

  static void _requireMacOS() {
    if (defaultTargetPlatform != TargetPlatform.macOS) {
      throw UnsupportedError(
        'Accessibility authorization is available only on macOS.',
      );
    }
  }
}

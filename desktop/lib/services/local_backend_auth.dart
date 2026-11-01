import 'package:flutter/services.dart';

/// Holds the short-lived credential delivered by the native macOS host.
/// The token is never persisted in Dart, logged, or exposed to WebView content.
class LocalBackendAuth {
  LocalBackendAuth._();

  static const MethodChannel _channel = MethodChannel(
    'com.myagent/backend-supervisor',
  );
  static String? _token;

  static bool get isReady => _token != null;

  static Future<bool> initialize() async {
    try {
      final token = await _channel.invokeMethod<String>('getLocalClientToken');
      if (token == null || !RegExp(r'^[0-9a-f]{64}$').hasMatch(token)) {
        _token = null;
        return false;
      }
      _token = token;
      return true;
    } on PlatformException {
      _token = null;
      return false;
    } on MissingPluginException {
      _token = null;
      return false;
    }
  }

  static Map<String, String> headers([Map<String, String>? additional]) {
    final token = _token;
    if (token == null) {
      throw StateError('Local Desktop authentication is not initialized.');
    }
    return <String, String>{
      if (additional != null) ...additional,
      'Authorization': 'Bearer $token',
    };
  }
}

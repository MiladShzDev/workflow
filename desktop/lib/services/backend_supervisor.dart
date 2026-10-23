import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

/// Starts the packaged macOS backend only when a healthy MyAgent backend is
/// not already available. Development sessions can keep using an explicitly
/// launched local backend; this service never downloads or installs anything.
class BackendSupervisor {
  BackendSupervisor._();

  static const MethodChannel _channel = MethodChannel(
    'com.myagent/backend-supervisor',
  );
  static final Uri _healthUri = Uri.parse('http://127.0.0.1:8765/health');

  static Future<BackendSupervisorResult> ensureStarted({
    http.Client? client,
    Duration readinessTimeout = const Duration(seconds: 15),
  }) async {
    if (defaultTargetPlatform != TargetPlatform.macOS) {
      return const BackendSupervisorResult('unsupported_platform');
    }

    final ownsClient = client == null;
    final healthClient = client ?? http.Client();
    try {
      if (await _isHealthy(healthClient)) {
        return const BackendSupervisorResult('already_running');
      }

      try {
        await _channel.invokeMethod<void>('startBackend');
      } on PlatformException catch (error) {
        return BackendSupervisorResult(error.code);
      } on MissingPluginException {
        return const BackendSupervisorResult('supervisor_unavailable');
      }

      final deadline = DateTime.now().add(readinessTimeout);
      while (DateTime.now().isBefore(deadline)) {
        await Future<void>.delayed(const Duration(milliseconds: 300));
        if (await _isHealthy(healthClient)) {
          return const BackendSupervisorResult('started');
        }
      }
      return const BackendSupervisorResult('backend_readiness_timeout');
    } finally {
      if (ownsClient) healthClient.close();
    }
  }

  static Future<bool> _isHealthy(http.Client client) async {
    try {
      final response = await client
          .get(_healthUri)
          .timeout(const Duration(milliseconds: 800));
      if (response.statusCode != 200) return false;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> &&
          decoded['status'] == 'ok' &&
          decoded['service'] == 'myagent-agent';
    } catch (_) {
      return false;
    }
  }
}

class BackendSupervisorResult {
  const BackendSupervisorResult(this.code);

  final String code;

  bool get isReady => code == 'already_running' || code == 'started';
}

import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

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

    if (!await LocalBackendAuth.initialize()) {
      return const BackendSupervisorResult('local_client_auth_unavailable');
    }

    final ownsClient = client == null;
    final healthClient = client ?? http.Client();
    try {
      // Debug development deliberately uses a separately launched source backend.
      // Never ask the macOS host to spawn Python/Uvicorn from Flutter in Debug.
      if (kDebugMode) {
        final deadline = DateTime.now().add(readinessTimeout);
        do {
          if (await _healthyMyAgentBackend(healthClient)) {
            return await _authenticatedBackend(healthClient)
                ? const BackendSupervisorResult('external_backend_ready')
                : const BackendSupervisorResult('backend_auth_mismatch');
          }
          if (!DateTime.now().isBefore(deadline)) break;
          await Future<void>.delayed(const Duration(milliseconds: 300));
        } while (DateTime.now().isBefore(deadline));
        return const BackendSupervisorResult('backend_not_running');
      }

      final expectedBundlePath = await _channel.invokeMethod<String>('getAppBundlePath');
      if (expectedBundlePath == null || expectedBundlePath.isEmpty) {
        return const BackendSupervisorResult('app_bundle_path_unavailable');
      }
      final initialHealth = await _healthIdentity(healthClient, expectedBundlePath);
      if (initialHealth == true) {
        return await _authenticatedBackend(healthClient)
            ? const BackendSupervisorResult('already_running')
            : const BackendSupervisorResult('backend_auth_mismatch');
      }
      if (initialHealth == false) {
        return const BackendSupervisorResult('backend_identity_mismatch');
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
        final health = await _healthIdentity(healthClient, expectedBundlePath);
        if (health == true) {
          return await _authenticatedBackend(healthClient)
              ? const BackendSupervisorResult('started')
              : const BackendSupervisorResult('backend_auth_mismatch');
        }
        if (health == false) {
          return const BackendSupervisorResult('backend_identity_mismatch');
        }
      }
      return const BackendSupervisorResult('backend_readiness_timeout');
    } finally {
      if (ownsClient) healthClient.close();
    }
  }

  static Future<bool> _authenticatedBackend(http.Client client) async {
    try {
      final response = await client.get(
        Uri.parse('http://127.0.0.1:8765/api/v1/computer-use/auth-check'),
        headers: LocalBackendAuth.headers(),
      ).timeout(const Duration(milliseconds: 800));
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> _healthyMyAgentBackend(http.Client client) async {
    try {
      final response = await client.get(_healthUri).timeout(const Duration(milliseconds: 800));
      if (response.statusCode != 200) return false;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> &&
          decoded['status'] == 'ok' &&
          decoded['service'] == 'myagent-agent';
    } catch (_) {
      return false;
    }
  }

  /// true: this app's backend; false: healthy backend from another bundle;
  /// null: no healthy MyAgent backend responded.
  static Future<bool?> _healthIdentity(http.Client client, String expectedBundlePath) async {
    try {
      final response = await client.get(_healthUri).timeout(const Duration(milliseconds: 800));
      if (response.statusCode != 200) return null;
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic> ||
          decoded['status'] != 'ok' ||
          decoded['service'] != 'myagent-agent') {
        return null;
      }
      return decoded['app_bundle_path'] == expectedBundlePath;
    } catch (_) {
      return null;
    }
  }
}

class BackendSupervisorResult {
  const BackendSupervisorResult(this.code);

  final String code;

  bool get isReady =>
      code == 'already_running' ||
      code == 'started' ||
      code == 'external_backend_ready';
}

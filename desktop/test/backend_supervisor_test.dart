import 'dart:convert';

import 'package:desktop/services/backend_supervisor.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');

  tearDown(() {
    debugDefaultTargetPlatformOverride = null;
    channel.setMockMethodCallHandler(null);
  });

  test('reuses a healthy MyAgent backend without starting another process', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    channel.setMockMethodCallHandler((call) async => '/Applications/MyAgent.app');
    final client = MockClient((request) async {
      expect(request.url.path, '/health');
      return http.Response(
        jsonEncode({'status': 'ok', 'service': 'myagent-agent', 'app_bundle_path': '/Applications/MyAgent.app'}),
        200,
      );
    });

    final result = await BackendSupervisor.ensureStarted(client: client);

    expect(result.code, 'already_running');
    expect(result.isReady, isTrue);
    client.close();
  });

  test('does not treat an unrelated HTTP 200 service as MyAgent', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    channel.setMockMethodCallHandler((call) async {
      if (call.method == 'getAppBundlePath') return '/Applications/MyAgent.app';
      throw MissingPluginException();
    });
    final client = MockClient((_) async => http.Response(
      jsonEncode({'status': 'ok', 'service': 'other-service'}),
      200,
    ));

    // The channel can report the bundle path but cannot start a backend, so the
    // service must fail closed instead of claiming readiness.
    final result = await BackendSupervisor.ensureStarted(
      client: client,
      readinessTimeout: const Duration(milliseconds: 1),
    );

    expect(result.code, 'supervisor_unavailable');
    expect(result.isReady, isFalse);
    client.close();
  });
  test('rejects a healthy backend launched outside the current app bundle', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    channel.setMockMethodCallHandler((_) async => '/Applications/MyAgent.app');
    final client = MockClient((_) async => http.Response(
      jsonEncode({'status': 'ok', 'service': 'myagent-agent', 'app_bundle_path': null}),
      200,
    ));
    final result = await BackendSupervisor.ensureStarted(client: client);
    expect(result.code, 'backend_identity_mismatch');
    expect(result.isReady, isFalse);
    client.close();
  });
}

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
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
  });

  test('accepts a healthy external MyAgent backend in Debug', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
      channel,
      (call) async => '/Applications/MyAgent.app',
    );
    final client = MockClient((request) async {
      expect(request.url.path, '/health');
      return http.Response(
        jsonEncode({'status': 'ok', 'service': 'myagent-agent', 'app_bundle_path': '/Applications/MyAgent.app'}),
        200,
      );
    });

    final result = await BackendSupervisor.ensureStarted(client: client);

    expect(result.code, 'external_backend_ready');
    expect(result.isReady, isTrue);
    client.close();
  });

  test('does not start a backend when Debug has no healthy external backend', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    var startBackendCalled = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      if (call.method == 'startBackend') startBackendCalled = true;
      if (call.method == 'getAppBundlePath') return '/Applications/MyAgent.app';
      throw MissingPluginException();
    });
    final client = MockClient((_) async => http.Response(
      jsonEncode({'status': 'ok', 'service': 'other-service'}),
      200,
    ));

    final result = await BackendSupervisor.ensureStarted(
      client: client,
      readinessTimeout: const Duration(milliseconds: 1),
    );

    expect(result.code, 'backend_not_running');
    expect(result.isReady, isFalse);
    expect(startBackendCalled, isFalse);
    client.close();
  });

  test('accepts a manually launched source backend without bundle identity in Debug', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    var channelCalled = false;
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (_) async {
      channelCalled = true;
      throw MissingPluginException();
    });
    final client = MockClient((_) async => http.Response(
      jsonEncode({'status': 'ok', 'service': 'myagent-agent', 'app_bundle_path': null}),
      200,
    ));
    final result = await BackendSupervisor.ensureStarted(client: client);
    expect(result.code, 'external_backend_ready');
    expect(result.isReady, isTrue);
    expect(channelCalled, isFalse);
    client.close();
  });
}

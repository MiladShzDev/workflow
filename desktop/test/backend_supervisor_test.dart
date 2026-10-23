import 'dart:convert';

import 'package:desktop/services/backend_supervisor.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  tearDown(() {
    debugDefaultTargetPlatformOverride = null;
  });

  test('reuses a healthy MyAgent backend without starting another process', () async {
    debugDefaultTargetPlatformOverride = TargetPlatform.macOS;
    final client = MockClient((request) async {
      expect(request.url.path, '/health');
      return http.Response(
        jsonEncode({'status': 'ok', 'service': 'myagent-agent'}),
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
    final client = MockClient((_) async => http.Response(
      jsonEncode({'status': 'ok', 'service': 'other-service'}),
      200,
    ));

    // No native channel handler is installed, so the service must fail closed
    // with a stable supervisor-unavailable result instead of claiming ready.
    final result = await BackendSupervisor.ensureStarted(
      client: client,
      readinessTimeout: const Duration(milliseconds: 1),
    );

    expect(result.code, 'supervisor_unavailable');
    expect(result.isReady, isFalse);
    client.close();
  });
}

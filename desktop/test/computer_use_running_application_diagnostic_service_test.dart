import 'dart:convert';
import 'package:desktop/services/computer_use_running_application_diagnostic_service.dart';
import 'package:desktop/services/local_backend_auth.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');
  setUp(() async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      if (call.method == 'getLocalClientToken') return 'a' * 64;
      return null;
    });
    expect(await LocalBackendAuth.initialize(), isTrue);
  });
  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
  });
  test('posts an authenticated empty diagnostic request and validates the response', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/computer-use/diagnostics/running-applications');
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      expect(request.body, '{}');
      return http.Response(jsonEncode({'success': true, 'diagnostic': {
        'schema_version': 'myagent.running-application-diagnostic.v2',
        'diagnostic_id': 'd' * 32, 'observed_at': '2026-11-10T10:00:00+00:00',
        'status': 'complete', 'truncation_reasons': [], 'applications': [
          {'bundle_id': 'com.example.App', 'name': 'Example App', 'window_titles': ['Main'],
           'accessibility_status': 'available'},
        ],
        'counts': {'applications': 1, 'window_titles': 1},
        'diagnostic_digest': {'algorithm': 'sha256', 'value': 'a' * 64},
      }}), 200);
    });
    final result = await ComputerUseRunningApplicationDiagnosticService.discover(client: client);
    expect(result['status'], 'complete');
    expect(result['truncation_reasons'], isEmpty);
    expect((result['applications'] as List).single['accessibility_status'], 'available');
  });
  test('rejects an application with an unknown accessibility status', () async {
    final client = MockClient((_) async => http.Response(jsonEncode({'success': true, 'diagnostic': {
      'schema_version': 'myagent.running-application-diagnostic.v2',
      'diagnostic_id': 'd' * 32, 'observed_at': '2026-11-10T10:00:00+00:00',
      'status': 'complete', 'truncation_reasons': [],
      'applications': [{'bundle_id': 'com.example.App', 'name': 'Example',
        'window_titles': [], 'accessibility_status': 'unknown'}],
      'counts': {'applications': 1, 'window_titles': 0},
      'diagnostic_digest': {'algorithm': 'sha256', 'value': 'a' * 64},
    }}), 200));
    await expectLater(
      ComputerUseRunningApplicationDiagnosticService.discover(client: client),
      throwsFormatException,
    );
  });
  test('rejects failed responses without accepting inventory', () async {
    final client = MockClient((_) async => http.Response(jsonEncode({'detail': {'code': 'observer_unavailable_or_invalid'}}), 503));
    await expectLater(ComputerUseRunningApplicationDiagnosticService.discover(client: client), throwsFormatException);
  });
}

import 'dart:convert';

import 'package:desktop/services/native_inference_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';
import 'package:http/http.dart' as http;

void main() {
  test('returns native inference status when backend contract is valid', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/status');
      return http.Response(
        jsonEncode({
          'runtime': {'supported': false, 'reason_code': 'RUNTIME_NOT_INSTALLED'},
          'system': {'os_name': 'macOS', 'architecture': 'arm64'},
          'generation_enabled': false,
          'runtime_acquisition_enabled': false,
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });

    final result = await NativeInferenceService.getStatus(client: client);
    expect((result['runtime'] as Map)['reason_code'], 'RUNTIME_NOT_INSTALLED');
    expect(result['runtime_acquisition_enabled'], isFalse);
  });

  test('rejects non-success status responses', () async {
    final client = MockClient((_) async => http.Response('unavailable', 503));
    await expectLater(
      NativeInferenceService.getStatus(client: client),
      throwsA(isA<Exception>()),
    );
  });

  test('rejects malformed status payloads', () async {
    final client = MockClient((_) async => http.Response('{}', 200));
    await expectLater(
      NativeInferenceService.getStatus(client: client),
      throwsA(isA<FormatException>()),
    );
  });
}

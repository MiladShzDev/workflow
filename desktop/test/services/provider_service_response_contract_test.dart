import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/provider_service.dart';

void main() {
  tearDown(ProviderService.resetHttpClient);

  test('sendPrompt fails closed when accepted response status is missing', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request_id":"request-1"}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.sendPrompt('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('sendPrompt fails closed when accepted response status is not queued', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request_id":"request-1","status":"running"}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.sendPrompt('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('getRequestStatus fails closed when status is missing', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"id":"request-1"}}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.getRequestStatus('request-1'),
      throwsA(isA<Exception>()),
    );
  });

  test('getRequestStatus fails closed on unknown status', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"id":"request-1","status":"unknown"}}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.getRequestStatus('request-1'),
      throwsA(isA<Exception>()),
    );
  });

  test('getRequestStatus accepts every canonical lifecycle status', () async {
    for (final status in <String>[
      'created',
      'queued',
      'running',
      'completed',
      'failed',
      'cancelled',
    ]) {
      ProviderService.setHttpClient(
        MockClient(
          (_) async => http.Response(
            '{"success":true,"request":{"request_id":"request-1","status":"$status"}}',
            200,
          ),
        ),
      );

      final result = await ProviderService.getRequestStatus('request-1');
      expect(result['status'], status);
    }
  });
}

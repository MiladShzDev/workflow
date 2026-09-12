import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/event_client.dart';

class _FakeClient extends http.BaseClient {
  _FakeClient(this.handler);

  final Future<http.Response> Function(http.BaseRequest request) handler;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final response = await handler(request);
    return http.StreamedResponse(
      Stream.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

void main() {
  tearDown(EventClient.resetHttpClientForTesting);

  test('accepts successful event publish response', () async {
    EventClient.setHttpClientForTesting(
      _FakeClient((request) async {
        final sentRequest = request as http.Request;
        expect(sentRequest.url, EventClient.endpoint);
        expect(sentRequest.method, 'POST');
        expect(sentRequest.headers['content-type'], 'application/json');
        expect(sentRequest.body, contains('execution_completed'));
        return http.Response('{"success":true}', 200);
      }),
    );

    await expectLater(
      EventClient.send({
        'type': 'execution_completed',
        'request_id': 'request-1',
        'provider': 'chatgpt_web',
        'data': {'response': 'done'},
      }),
      completes,
    );
  });

  test('rejects non-200 event publish response', () async {
    EventClient.setHttpClientForTesting(
      _FakeClient((_) async => http.Response('{"success":false}', 500)),
    );

    await expectLater(
      EventClient.send({}),
      throwsA(isA<StateError>()),
    );
  });

  test('rejects application-level event publish failure', () async {
    EventClient.setHttpClientForTesting(
      _FakeClient((_) async => http.Response('{"success":false}', 200)),
    );

    await expectLater(
      EventClient.send({}),
      throwsA(isA<StateError>()),
    );
  });

  test('rejects malformed event publish response', () async {
    EventClient.setHttpClientForTesting(
      _FakeClient((_) async => http.Response('not-json', 200)),
    );

    await expectLater(
      EventClient.send({}),
      throwsA(isA<FormatException>()),
    );
  });
}

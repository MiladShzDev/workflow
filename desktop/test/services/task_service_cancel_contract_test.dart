import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/task_service.dart';

class _FakeHttpClient extends http.BaseClient {
  _FakeHttpClient(this._responses);

  final List<http.Response> _responses;
  final List<http.BaseRequest> requests = [];

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);
    if (_responses.isEmpty) {
      throw StateError('Unexpected HTTP request');
    }
    final response = _responses.removeAt(0);
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

http.Response _jsonResponse(Map<String, dynamic> payload) => http.Response(
      jsonEncode(payload),
      200,
      headers: {'content-type': 'application/json'},
    );

void main() {
  tearDown(TaskService.resetHttpClient);

  test('cancelTask accepts only a matching cancelled request', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {'id': 'request-1', 'status': 'cancelled'},
      }),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('request-1'), true);
    expect(client.requests.single.url.path, '/api/v1/task/request-1/cancel');
  });

  test('cancelTask rejects success without request payload', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': true}),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('request-1'), false);
  });

  test('cancelTask rejects mismatched request identity', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {'id': 'other-request', 'status': 'cancelled'},
      }),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('request-1'), false);
  });

  test('cancelTask rejects success with non-cancelled status', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {'id': 'request-1', 'status': 'running'},
      }),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('request-1'), false);
  });

  test('cancelTask fails closed on application-level rejection', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': false,
        'request': {'id': 'request-1', 'status': 'completed'},
      }),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('request-1'), false);
  });

  test('cancelTask rejects empty request identity without HTTP call', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('   '), false);
    expect(client.requests, isEmpty);
  });
}

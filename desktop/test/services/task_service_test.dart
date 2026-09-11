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
      throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
    }

    final response = _responses.removeAt(0);
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      reasonPhrase: response.reasonPhrase,
      request: request,
    );
  }
}

http.Response _jsonResponse(Map<String, dynamic> payload) {
  return http.Response(
    jsonEncode(payload),
    200,
    headers: {'content-type': 'application/json'},
  );
}

void main() {
  tearDown(TaskService.resetHttpClient);

  test('rejected task never enters polling lifecycle', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': false,
        'id': 'rejected-id',
        'status': 'failed',
        'message': 'Task could not be queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('queue saturation');

    expect(result?['success'], false);
    expect(result?['status'], 'failed');
    expect(client.requests, hasLength(1));
    expect(client.requests.single.method, 'POST');
  });

  test('accepted task polls status until completion', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'id': 'request-1',
        'status': 'queued',
      }),
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-1',
          'status': 'completed',
          'message': 'Task completed',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('complete task');

    expect(result?['id'], 'request-1');
    expect(result?['status'], 'completed');
    expect(client.requests, hasLength(2));
    expect(client.requests[0].method, 'POST');
    expect(client.requests[1].method, 'GET');
  });

  test('accepted task without request id does not poll', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'status': 'queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('missing id');

    expect(result?['success'], true);
    expect(result?['status'], 'queued');
    expect(client.requests, hasLength(1));
  });

  test('malformed submit payload does not enter polling lifecycle', () async {
    final client = _FakeHttpClient([
      http.Response('[]', 200, headers: {'content-type': 'application/json'}),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('malformed');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('status success false is converted to failed request state', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': false,
        'message': 'Request not found',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('missing-request');

    expect(result, isNotNull);
    expect(result?['id'], 'missing-request');
    expect(result?['status'], 'failed');
    expect(result?['message'], 'Request not found');
    expect(client.requests, hasLength(1));
  });

  test('malformed status payload does not produce false completion', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': [],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('request-1');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });
}

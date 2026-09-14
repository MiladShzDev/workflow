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

  test('history rejects negative count', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': -1,
        'offset': 0,
        'limit': 10,
        'tasks': [],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(limit: 10);

    expect(result.success, false);
    expect(result.error, 'Invalid history pagination payload');
    expect(client.requests, hasLength(1));
  });

  test('history rejects response offset mismatch', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 0,
        'offset': 10,
        'limit': 10,
        'tasks': [],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(limit: 10, offset: 0);

    expect(result.success, false);
    expect(result.error, 'Invalid history pagination payload');
    expect(client.requests, hasLength(1));
  });

  test('history rejects response limit mismatch', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 0,
        'offset': 0,
        'limit': 10,
        'tasks': [],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(limit: 20);

    expect(result.success, false);
    expect(result.error, 'Invalid history pagination payload');
    expect(client.requests, hasLength(1));
  });

  test('history rejects count mismatch with returned task list length', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 2,
        'offset': 0,
        'limit': 10,
        'tasks': [
          {
            'id': 'request-1',
            'task': 'historical task',
            'status': 'completed',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(limit: 10);

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Invalid history pagination payload');
    expect(client.requests, hasLength(1));
  });

  test('history accepts count matching returned task list length', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': [
          {
            'id': 'request-1',
            'task': 'historical task',
            'status': 'completed',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(limit: 10);

    expect(result.success, true);
    expect(result.count, 1);
    expect(result.tasks, hasLength(1));
    expect(client.requests, hasLength(1));
  });
}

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
      throw StateError(
        'Unexpected HTTP request: ${request.method} ${request.url}',
      );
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

  test('status with non-string request id fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 12345,
          'status': 'completed',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('12345');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('cancelTask rejects non-string request id', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 12345,
          'status': 'cancelled',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('12345'), false);
    expect(client.requests, hasLength(1));
  });

  test('status rejects blank request id before HTTP', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('   ');

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('waitForCompletion rejects blank request id before polling', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    await expectLater(
      TaskService.waitForCompletion('  '),
      throwsA(isA<ArgumentError>()),
    );

    expect(client.requests, isEmpty);
  });

  test('history rejects task entries with non-string ids', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': [
          {
            'id': 12345,
            'task': 'invalid identity',
            'status': 'completed',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, isFalse);
    expect(result.tasks, isEmpty);
  });

  test('history rejects task entries with blank ids', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': [
          {
            'id': '   ',
            'task': 'invalid identity',
            'status': 'completed',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, isFalse);
    expect(result.tasks, isEmpty);
  });
}

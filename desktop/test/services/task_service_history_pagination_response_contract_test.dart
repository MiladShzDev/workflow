import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/task_service.dart';

class _FakeHttpClient extends http.BaseClient {
  _FakeHttpClient(this._responses);

  final List<http.Response> _responses;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (_responses.isEmpty) {
      throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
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

http.Response _jsonResponse(Map<String, dynamic> payload) {
  return http.Response(
    jsonEncode(payload),
    200,
    headers: {'content-type': 'application/json'},
  );
}

void main() {
  tearDown(TaskService.resetHttpClient);

  test('history rejects negative response count', () async {
    TaskService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': -1,
        'offset': 0,
        'limit': 10,
        'tasks': [],
      }),
    ]));

    final result = await TaskService.getTaskHistory(limit: 10, offset: 0);

    expect(result.success, false);
    expect(result.error, 'Invalid history pagination payload');
  });

  test('history rejects response offset mismatch', () async {
    TaskService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 0,
        'offset': 20,
        'limit': 10,
        'tasks': [],
      }),
    ]));

    final result = await TaskService.getTaskHistory(limit: 10, offset: 10);

    expect(result.success, false);
    expect(result.error, 'Invalid history pagination payload');
  });

  test('history rejects response limit mismatch', () async {
    TaskService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 0,
        'offset': 10,
        'limit': 20,
        'tasks': [],
      }),
    ]));

    final result = await TaskService.getTaskHistory(limit: 10, offset: 10);

    expect(result.success, false);
    expect(result.error, 'Invalid history pagination payload');
  });
}

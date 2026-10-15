import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/task_service.dart';

class _ProgressHttpClient extends http.BaseClient {
  _ProgressHttpClient(this._responses);

  final List<http.Response> _responses;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (_responses.isEmpty) {
      throw StateError('Unexpected request: ${request.method} ${request.url}');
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
    headers: const {'content-type': 'application/json'},
  );
}

void main() {
  tearDown(TaskService.resetHttpClient);

  test('waitForCompletion forwards live progress updates and terminal clear', () async {
    TaskService.setHttpClient(
      _ProgressHttpClient([
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'progress-request',
            'task': 'Progress task',
            'status': 'running',
            'progress': [
              {'id': 'task-a', 'label': 'در حال ساخت پروژه...'},
              {'id': 'task-b', 'label': 'در حال اجرای تست‌ها...'},
            ],
          },
        }),
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'progress-request',
            'task': 'Progress task',
            'status': 'completed',
            'progress': [],
          },
        }),
      ]),
    );

    final updates = <Map<String, dynamic>>[];
    final result = await TaskService.waitForCompletion(
      'progress-request',
      onUpdate: updates.add,
    );

    expect(result['status'], 'completed');
    expect(updates, hasLength(2));
    expect(updates.first['progress'], hasLength(2));
    expect(updates.last['progress'], isEmpty);
  });
}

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

  test('getTaskStatus accepts canonical request status', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-1',
          'status': 'running',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('request-1');

    expect(result?['id'], 'request-1');
    expect(result?['status'], 'running');
    expect(client.requests, hasLength(1));
  });

  test('getTaskStatus rejects unknown request status', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-1',
          'status': 'unknown',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('request-1');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('getTaskStatus rejects blank request status', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-1',
          'status': '   ',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('request-1');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('getTaskStatus rejects non-string request status', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-1',
          'status': 200,
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('request-1');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });
}

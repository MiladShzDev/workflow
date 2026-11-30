import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/task_service.dart';

class _FakeHttpClient extends http.BaseClient {
  final List<http.Response> responses;
  final List<http.BaseRequest> requests = [];

  _FakeHttpClient(this.responses);

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);
    if (responses.isEmpty) {
      throw StateError('Unexpected HTTP request');
    }
    final response = responses.removeAt(0);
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

  test('queueTask rejects blank task before sending HTTP request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask('   ');

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('queueTask rejects empty task before sending HTTP request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask('');

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('queueTask rejects empty providerNames before sending HTTP request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      'run task',
      providerNames: <String>[],
    );

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('queueTask rejects blank provider name before sending HTTP request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      'run task',
      providerNames: <String>['   '],
    );

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('queueTask rejects a providerNames list containing a blank name', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      'run task',
      providerNames: <String>['provider-a', ''],
    );

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('queueTask still sends valid providerNames unchanged', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'id': 'request-1',
        'status': 'queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      '  run task  ',
      providerNames: <String>['provider-a', 'provider-b'],
    );

    expect(result?['id'], 'request-1');
    expect(client.requests, hasLength(1));
    final request = client.requests.single as http.Request;
    expect(jsonDecode(request.body), {
      'task': '  run task  ',
      'provider_names': ['provider-a', 'provider-b'],
      'computer_use_enabled': false,
    });
  });

  test('queueTask rejects a blank providerName before sending HTTP request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      'run task',
      providerName: '   ',
    );

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('queueTask rejects conflicting single and multi-provider selections', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      'run task',
      providerName: 'chatgpt',
      providerNames: <String>['provider-a', 'provider-b'],
    );

    expect(result, isNull);
    expect(client.requests, isEmpty);
  });

  test('queueTask sends one selected provider through provider_name', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'id': 'request-single-provider',
        'status': 'queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      'say hello',
      providerName: 'chatgpt',
    );

    expect(result?['id'], 'request-single-provider');
    expect(client.requests, hasLength(1));
    final request = client.requests.single as http.Request;
    expect(jsonDecode(request.body), {
      'task': 'say hello',
      'provider_name': 'chatgpt',
      'computer_use_enabled': false,
    });
  });

  test('queueTask still sends a valid task unchanged', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'id': 'request-1',
        'status': 'queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask('  run task  ');

    expect(result?['id'], 'request-1');
    expect(client.requests, hasLength(1));
    final request = client.requests.single as http.Request;
    expect(jsonDecode(request.body), {
      'task': '  run task  ',
      'computer_use_enabled': false,
    });
  });
}

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/workspace_service.dart';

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

http.Response _jsonResponse(
  Map<String, dynamic> payload, {
  int statusCode = 200,
}) {
  return http.Response(
    jsonEncode(payload),
    statusCode,
    headers: {'content-type': 'application/json'},
  );
}

void main() {
  tearDown(WorkspaceService.resetHttpClient);

  test('scanWorkspace consumes the backend files field', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'workspace': '/tmp/workspace',
        'count': 2,
        'files': [
          {'path': 'README.md', 'type': 'file'},
          {'path': 'lib', 'type': 'directory'},
        ],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    final result = await WorkspaceService.scanWorkspace();

    expect(result, hasLength(2));
    expect(result[0]['path'], 'README.md');
    expect(result[1]['type'], 'directory');
    expect(client.requests, hasLength(1));
    expect(client.requests.single.url.path, '/api/v1/workspace/scan');
  });

  test('scanWorkspace fails closed on malformed payload', () async {
    final client = _FakeHttpClient([
      http.Response(
        jsonEncode({'entries': []}),
        200,
        headers: {'content-type': 'application/json'},
      ),
    ]);
    WorkspaceService.setHttpClient(client);

    final result = await WorkspaceService.scanWorkspace();

    expect(result, isEmpty);
  });

  test('readFile rejects non-string content', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'content': 42}),
    ]);
    WorkspaceService.setHttpClient(client);

    final result = await WorkspaceService.readFile('README.md');

    expect(result, isNull);
  });
}

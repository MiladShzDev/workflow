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
    if (_responses.isEmpty) throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
    final response = _responses.removeAt(0);
    return http.StreamedResponse(Stream<List<int>>.value(response.bodyBytes), response.statusCode, headers: response.headers, reasonPhrase: response.reasonPhrase, request: request);
  }
}

http.Response _jsonResponse(Map<String, dynamic> payload, {int statusCode = 200}) => http.Response(jsonEncode(payload), statusCode, headers: {'content-type': 'application/json'});

void main() {
  tearDown(WorkspaceService.resetHttpClient);

  test('scanWorkspace consumes the backend files field', () async {
    final client = _FakeHttpClient([_jsonResponse({'workspace': '/tmp/workspace', 'count': 2, 'files': [{'path': 'README.md', 'type': 'file'}, {'path': 'lib', 'type': 'directory'}]})]);
    WorkspaceService.setHttpClient(client);
    final result = await WorkspaceService.scanWorkspace();
    expect(result, hasLength(2));
    expect(result[0]['path'], 'README.md');
    expect(result[1]['type'], 'directory');
    expect(client.requests.single.url.path, '/api/v1/workspace/scan');
  });

  test('scanWorkspace requests the selected relative directory', () async {
    final client = _FakeHttpClient([_jsonResponse({'workspace': '/tmp/workspace', 'count': 1, 'files': [{'path': 'Batch25Acceptance/README.md', 'type': 'file'}]})]);
    WorkspaceService.setHttpClient(client);
    final result = await WorkspaceService.scanWorkspace(path: 'Batch25Acceptance');
    expect(result, hasLength(1));
    expect(client.requests.single.url.path, '/api/v1/workspace/scan');
    expect(client.requests.single.url.queryParameters, {'path': 'Batch25Acceptance'});
  });

  test('scanWorkspace fails closed on malformed payload', () async {
    WorkspaceService.setHttpClient(_FakeHttpClient([http.Response(jsonEncode({'entries': []}), 200, headers: {'content-type': 'application/json'})]));
    expect(await WorkspaceService.scanWorkspace(), isEmpty);
  });

  test('readFile rejects non-string content', () async {
    WorkspaceService.setHttpClient(_FakeHttpClient([_jsonResponse({'content': 42})]));
    expect(await WorkspaceService.readFile('README.md'), isNull);
  });

  test('createFile posts explicit content to create endpoint', () async {
    final client = _FakeHttpClient([_jsonResponse({'success': true, 'path': 'new.txt'})]);
    WorkspaceService.setHttpClient(client);
    expect(await WorkspaceService.createFile('new.txt', 'hello'), isTrue);
    final request = client.requests.single as http.Request;
    expect(request.url.path, '/api/v1/workspace/file/create');
    expect(jsonDecode(request.body), {'path': 'new.txt', 'content': 'hello'});
  });

  test('writeFile posts editor content to write endpoint', () async {
    final client = _FakeHttpClient([_jsonResponse({'success': true, 'path': 'new.txt'})]);
    WorkspaceService.setHttpClient(client);
    expect(await WorkspaceService.writeFile('new.txt', 'updated'), isTrue);
    final request = client.requests.single as http.Request;
    expect(request.url.path, '/api/v1/workspace/file/write');
    expect(jsonDecode(request.body), {'path': 'new.txt', 'content': 'updated'});
  });
}

import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/workspace_explorer.dart';
import 'package:desktop/services/workspace_service.dart';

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
  tearDown(WorkspaceService.resetHttpClient);

  testWidgets('loads files through WorkspaceService and opens a file', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'workspace': '/workspace',
        'count': 2,
        'files': [
          {'path': 'README.md', 'type': 'file'},
          {'path': 'lib', 'type': 'directory'},
        ],
      }),
      _jsonResponse({
        'content': '# MyAgent',
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    String? openedPath;
    String? openedContent;

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(
            onFileOpen: (path, content) {
              openedPath = path;
              openedContent = content;
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('README.md'), findsOneWidget);
    expect(find.text('lib'), findsOneWidget);
    expect(client.requests, hasLength(1));
    expect(client.requests.single.method, 'GET');
    expect(client.requests.single.url.path, '/api/v1/workspace/scan');

    await tester.tap(find.text('README.md'));
    await tester.pumpAndSettle();

    expect(openedPath, 'README.md');
    expect(openedContent, '# MyAgent');
    expect(client.requests, hasLength(2));
    expect(client.requests[1].method, 'POST');
    expect(client.requests[1].url.path, '/api/v1/workspace/file/read');
  });

  testWidgets('does not open directories', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'files': [
          {'path': 'lib', 'type': 'directory'},
        ],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(),
        ),
      ),
    );

    await tester.pumpAndSettle();
    await tester.tap(find.text('lib'));
    await tester.pumpAndSettle();

    expect(client.requests, hasLength(1));
  });
}

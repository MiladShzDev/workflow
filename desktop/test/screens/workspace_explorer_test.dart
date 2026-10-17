import 'dart:async';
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

class _ControlledHttpClient extends http.BaseClient {
  final List<http.BaseRequest> requests = [];
  final List<Completer<http.Response>> _responses = [];

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);
    final completer = Completer<http.Response>();
    _responses.add(completer);
    final response = await completer.future;

    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      reasonPhrase: response.reasonPhrase,
      request: request,
    );
  }

  void complete(int index, http.Response response) {
    _responses[index].complete(response);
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

  testWidgets('opens a directory without trying to read it as a file', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'files': [
          {'path': 'lib', 'type': 'directory'},
        ],
      }),
      _jsonResponse({
        'files': [
          {'path': 'lib/main.dart', 'type': 'file'},
        ],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: WorkspaceExplorer())),
    );

    await tester.pumpAndSettle();
    await tester.tap(find.text('lib'));
    await tester.pumpAndSettle();

    expect(client.requests, hasLength(2));
    expect(client.requests[1].method, 'GET');
    expect(client.requests[1].url.queryParameters, {'path': 'lib'});
    expect(find.text('lib/main.dart'), findsOneWidget);
  });

  testWidgets('opens a directory and navigates back to its parent', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance', 'type': 'directory'},
        ],
      }),
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance/README.md', 'type': 'file'},
        ],
      }),
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance', 'type': 'directory'},
        ],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: WorkspaceExplorer())),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Batch25Acceptance'));
    await tester.pumpAndSettle();

    expect(find.text('Batch25Acceptance/README.md'), findsOneWidget);
    expect(client.requests[1].url.queryParameters, {'path': 'Batch25Acceptance'});

    await tester.tap(find.byTooltip('Back'));
    await tester.pumpAndSettle();

    // The header and the directory row both display this name at the parent.
    expect(find.text('Batch25Acceptance'), findsNWidgets(2));
    expect(
      find.ancestor(
        of: find.text('Batch25Acceptance').last,
        matching: find.byType(ListTile),
      ),
      findsOneWidget,
    );
    expect(client.requests[2].url.queryParameters, {'path': '.'});
  });

  testWidgets('ignores stale scan response after a newer refresh', (tester) async {
    final client = _ControlledHttpClient();
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(),
        ),
      ),
    );
    await tester.pump();

    expect(client.requests, hasLength(1));
    expect(client.requests.single.url.path, '/api/v1/workspace/scan');

    await tester.tap(find.byIcon(Icons.refresh));
    await tester.pump();
    expect(client.requests, hasLength(2));

    client.complete(
      1,
      _jsonResponse({
        'files': [
          {'path': 'new.txt', 'type': 'file'},
        ],
      }),
    );
    await tester.pump();

    expect(find.text('new.txt'), findsOneWidget);

    client.complete(
      0,
      _jsonResponse({
        'files': [
          {'path': 'stale.txt', 'type': 'file'},
        ],
      }),
    );
    await tester.pump();

    expect(find.text('new.txt'), findsOneWidget);
    expect(find.text('stale.txt'), findsNothing);
  });

  testWidgets('reloads workspace when the parent refresh token changes', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({'files': []}),
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance', 'type': 'directory'},
        ],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(refreshToken: 0),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(client.requests, hasLength(1));
    expect(find.text('Batch25Acceptance'), findsNothing);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(refreshToken: 1),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(client.requests, hasLength(2));
    expect(find.text('Batch25Acceptance'), findsOneWidget);
  });

  testWidgets('ignores stale file response after a newer file selection', (tester) async {
    final client = _ControlledHttpClient();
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
    await tester.pump();

    client.complete(
      0,
      _jsonResponse({
        'files': [
          {'path': 'first.txt', 'type': 'file'},
          {'path': 'second.txt', 'type': 'file'},
        ],
      }),
    );
    await tester.pumpAndSettle();

    expect(find.text('first.txt'), findsOneWidget);
    expect(find.text('second.txt'), findsOneWidget);

    await tester.tap(find.text('first.txt'));
    await tester.pump();
    await tester.tap(find.text('second.txt'));
    await tester.pump();

    expect(client.requests, hasLength(3));
    expect(client.requests[1].url.path, '/api/v1/workspace/file/read');
    expect(client.requests[2].url.path, '/api/v1/workspace/file/read');

    client.complete(
      2,
      _jsonResponse({'content': 'second'}),
    );
    await tester.pumpAndSettle();

    expect(openedPath, 'second.txt');
    expect(openedContent, 'second');

    client.complete(
      1,
      _jsonResponse({'content': 'first'}),
    );
    await tester.pumpAndSettle();

    expect(openedPath, 'second.txt');
    expect(openedContent, 'second');
  });

  testWidgets('backs off workspace visibility polling when no challenge is pending', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({'files': []}),
      _jsonResponse({'success': true, 'status': 'not_pending'}),
      _jsonResponse({'success': true, 'status': 'not_pending'}),
      _jsonResponse({'success': true, 'status': 'not_pending'}),
    ]);
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(body: WorkspaceExplorer(requestId: 'request-idle')),
      ),
    );
    await tester.pump(const Duration(milliseconds: 50));
    expect(client.requests, hasLength(2));

    // The first empty challenge result backs off from 750 ms to 1.5 s.
    await tester.pump(const Duration(seconds: 1));
    expect(client.requests, hasLength(2));

    await tester.pump(const Duration(milliseconds: 600));
    await tester.pump(const Duration(milliseconds: 50));
    expect(client.requests, hasLength(3));
  });

  test('loads a request-correlated visibility challenge from Backend', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'status': 'pending',
        'challenge': {
          'request_id': 'request-visibility',
          'token': 'opaque-token',
          'paths': ['Batch25Acceptance/README.md'],
          'reported_paths': [],
        },
      }),
      _jsonResponse({
        'success': true,
        'status': 'verified',
        'accepted_paths': ['Batch25Acceptance/README.md'],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    final challenge = await WorkspaceService.getVisibilityChallenge('request-visibility');
    expect(challenge?['request_id'], 'request-visibility');
    expect(challenge?['token'], 'opaque-token');
    expect(challenge?['paths'], ['Batch25Acceptance/README.md']);
    expect(client.requests.single.method, 'GET');
    expect(
      client.requests.single.url.path,
      '/api/v1/task/request-visibility/workspace-visibility',
    );

    final report = await WorkspaceService.reportVisibilityEvidence(
      requestId: 'request-visibility',
      token: 'opaque-token',
      renderedPaths: ['Batch25Acceptance/README.md'],
    );
    expect(report?['status'], 'verified');
    expect(client.requests[1].method, 'POST');
    expect(
      jsonDecode((client.requests[1] as http.Request).body),
      {
        'token': 'opaque-token',
        'rendered_paths': ['Batch25Acceptance/README.md'],
      },
    );
  });

  test('does not expose a malformed visibility challenge', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'status': 'pending',
        'challenge': [],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    expect(
      await WorkspaceService.getVisibilityChallenge('request-visibility'),
      isNull,
    );
  });


  testWidgets('reports only expected paths present in a rendered Workspace listing', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance', 'type': 'directory'},
        ],
      }),
      _jsonResponse({
        'success': true,
        'status': 'pending',
        'challenge': {
          'request_id': 'request-visibility',
          'token': 'opaque-token',
          'paths': [
            'Batch25Acceptance/README.md',
            'Batch25Acceptance/acceptance.txt',
          ],
          'reported_paths': [],
        },
      }),
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance/README.md', 'type': 'file'},
          {'path': 'Batch25Acceptance/acceptance.txt', 'type': 'file'},
        ],
      }),
      _jsonResponse({
        'success': true,
        'status': 'verified',
        'accepted_paths': [
          'Batch25Acceptance/README.md',
          'Batch25Acceptance/acceptance.txt',
        ],
      }),
    ]);
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(requestId: 'request-visibility'),
        ),
      ),
    );

    for (var i = 0; i < 30 && client.requests.length < 4; i++) {
      await tester.pump(const Duration(milliseconds: 20));
    }

    expect(client.requests.length, 4);
    expect(client.requests[2].method, 'GET');
    expect(client.requests[2].url.queryParameters, {'path': 'Batch25Acceptance'});
    expect(find.text('Batch25Acceptance/README.md'), findsOneWidget);
    expect(find.text('Batch25Acceptance/acceptance.txt'), findsOneWidget);
    expect(client.requests[3].method, 'POST');
    expect(
      jsonDecode((client.requests[3] as http.Request).body),
      {
        'token': 'opaque-token',
        'rendered_paths': [
          'Batch25Acceptance/README.md',
          'Batch25Acceptance/acceptance.txt',
        ],
      },
    );

    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('ignores an in-flight visibility challenge after request becomes terminal', (tester) async {
    final client = _ControlledHttpClient();
    WorkspaceService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(requestId: 'request-visibility'),
        ),
      ),
    );
    await tester.pump();

    expect(client.requests, hasLength(2));
    expect(client.requests[0].url.path, '/api/v1/workspace/scan');
    expect(
      client.requests[1].url.path,
      '/api/v1/task/request-visibility/workspace-visibility',
    );

    client.complete(
      0,
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance', 'type': 'directory'},
        ],
      }),
    );
    await tester.pump();

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: WorkspaceExplorer(requestId: null),
        ),
      ),
    );

    client.complete(
      1,
      _jsonResponse({
        'success': true,
        'status': 'pending',
        'challenge': {
          'request_id': 'request-visibility',
          'token': 'opaque-token',
          'paths': ['Batch25Acceptance/README.md'],
          'reported_paths': [],
        },
      }),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(client.requests, hasLength(2));
    expect(
      client.requests.where((request) => request.method == 'POST'),
      isEmpty,
    );
  });


  testWidgets('does not overflow the narrow Workspace Explorer header', (tester) async {
    tester.view.physicalSize = const Size(331, 700);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final client = _FakeHttpClient([
      _jsonResponse({
        'files': [
          {'path': 'Batch25Acceptance', 'type': 'directory'},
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

    expect(tester.takeException(), isNull);
  });


}

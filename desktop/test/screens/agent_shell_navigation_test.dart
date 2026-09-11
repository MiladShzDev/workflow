import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/main.dart' show AgentSidebar;
import 'package:desktop/screens/agent_shell_navigation.dart';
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
  tearDown(TaskService.resetHttpClient);

  testWidgets('desktop shell exposes task history entry point', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: AgentShellNavigation(
          child: const Scaffold(
            body: Text('Agent shell'),
          ),
        ),
      ),
    );

    expect(find.text('Agent shell'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('task-history-button')), findsOneWidget);
    expect(find.byIcon(Icons.history_rounded), findsOneWidget);
  });

  testWidgets(
    'shell history navigation opens exact execution detail',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-shell-history-1',
              'task': 'Shell historical task',
              'status': 'completed',
              'message': 'History entry',
              'created_at': '2026-09-11T10:00:00Z',
            },
          ],
          'count': 1,
          'offset': 0,
          'limit': 10,
        }),
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'request-shell-history-1',
            'task': 'Shell historical task',
            'status': 'completed',
            'message': 'Detailed completion',
            'actions': [
              {
                'type': 'write_file',
                'path': 'lib/example.dart',
              },
            ],
          },
        }),
      ]);

      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        MaterialApp(
          home: AgentShellNavigation(
            child: const Scaffold(
              body: Text('Agent shell'),
            ),
          ),
        ),
      );

      await tester.tap(
        find.byKey(const ValueKey<String>('task-history-button')),
      );
      await tester.pumpAndSettle();

      expect(find.text('Task History'), findsOneWidget);
      expect(find.text('Shell historical task'), findsOneWidget);

      await tester.tap(find.text('Shell historical task'));
      await tester.pumpAndSettle();

      expect(find.text('TASK EXECUTION'), findsOneWidget);
      expect(find.text('Shell historical task'), findsOneWidget);
      expect(find.text('completed'), findsOneWidget);
      expect(find.textContaining('write_file'), findsOneWidget);

      expect(client.requests, hasLength(2));
      expect(client.requests[0].method, 'GET');
      expect(client.requests[0].url.path, '/api/v1/task');
      expect(client.requests[1].method, 'GET');
      expect(
        client.requests[1].url.path,
        '/api/v1/task/request-shell-history-1',
      );
    },
  );

  testWidgets(
    'shell history failure does not open execution detail',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-shell-history-2',
              'task': 'Shell failed detail',
              'status': 'failed',
              'message': 'History entry',
            },
          ],
          'count': 1,
          'offset': 0,
          'limit': 10,
        }),
        _jsonResponse(
          {
            'success': false,
            'message': 'Request not found',
          },
          statusCode: 404,
        ),
      ]);

      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        MaterialApp(
          home: AgentShellNavigation(
            child: const Scaffold(
              body: Text('Agent shell'),
            ),
          ),
        ),
      );

      await tester.tap(
        find.byKey(const ValueKey<String>('task-history-button')),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Shell failed detail'));
      await tester.pumpAndSettle();

      expect(find.text('Failed to load task details'), findsOneWidget);
      expect(find.text('TASK EXECUTION'), findsNothing);
      expect(find.text('Shell failed detail'), findsOneWidget);
      expect(client.requests, hasLength(2));
      expect(
        client.requests[1].url.path,
        '/api/v1/task/request-shell-history-2',
      );
    },
  );

  testWidgets(
    'recent task sidebar preserves the exact request id for selection',
    (tester) async {
      String? selectedRequestId;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AgentSidebar(
              workspace: 'No workspace selected',
              onNewChat: () {},
              onOpenWorkspace: () {},
              workspaceEntries: const [],
              tasks: const [
                {
                  'id': 'request-recent-1',
                  'task': 'Recent historical task',
                  'status': 'completed',
                },
              ],
              onSelectTask: (requestId) => selectedRequestId = requestId,
              onOpenFile: (_) {},
            ),
          ),
        ),
      );

      await tester.tap(find.text('Recent historical task'));
      await tester.pump();

      expect(selectedRequestId, 'request-recent-1');
    },
  );

  testWidgets(
    'recent task sidebar does not invent a request id when missing',
    (tester) async {
      var selectionCount = 0;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: AgentSidebar(
              workspace: 'No workspace selected',
              onNewChat: () {},
              onOpenWorkspace: () {},
              workspaceEntries: const [],
              tasks: const [
                {
                  'task': 'Recent task without identity',
                  'status': 'completed',
                },
              ],
              onSelectTask: (_) => selectionCount++,
              onOpenFile: (_) {},
            ),
          ),
        ),
      );

      await tester.tap(find.text('Recent task without identity'));
      await tester.pump();

      expect(selectionCount, 0);
    },
  );
}

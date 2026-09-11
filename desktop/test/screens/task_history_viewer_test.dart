import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_history_viewer.dart';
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

Map<String, dynamic> _historyResponse({
  required List<Map<String, dynamic>> tasks,
  int count = 0,
  int offset = 0,
  int limit = 10,
}) {
  return {
    'success': true,
    'tasks': tasks,
    'count': count == 0 ? tasks.length : count,
    'offset': offset,
    'limit': limit,
  };
}

Map<String, dynamic> _historyTask({
  required String id,
  required String title,
  String status = 'completed',
}) {
  return {
    'id': id,
    'task': title,
    'status': status,
    'message': 'History entry',
    'created_at': '2026-09-11T10:00:00Z',
  };
}

void main() {
  tearDown(TaskService.resetHttpClient);

  testWidgets(
    'selecting history task loads exact request detail',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(
              id: 'request-history-1',
              title: 'Historical task',
            ),
          ],
        )),
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'request-history-1',
            'task': 'Historical task',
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

      Map<String, dynamic>? selectedTask;

      await tester.pumpWidget(
        MaterialApp(
          home: TaskHistoryViewer(
            onSelectTask: (task) {
              selectedTask = task;
            },
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Historical task'), findsOneWidget);

      await tester.tap(find.text('Historical task'));
      await tester.pumpAndSettle();

      expect(selectedTask, isNotNull);
      expect(selectedTask?['id'], 'request-history-1');
      expect(selectedTask?['status'], 'completed');
      expect(selectedTask?['message'], 'Detailed completion');

      expect(client.requests, hasLength(2));
      expect(client.requests[0].method, 'GET');
      expect(client.requests[0].url.path, '/api/v1/task');
      expect(client.requests[0].url.queryParameters['limit'], '10');
      expect(client.requests[0].url.queryParameters['offset'], '0');

      expect(client.requests[1].method, 'GET');
      expect(
        client.requests[1].url.path,
        '/api/v1/task/request-history-1',
      );
    },
  );

  testWidgets(
    'history selection does not claim detail when status request fails',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(
              id: 'request-history-2',
              title: 'Failed detail lookup',
            ),
          ],
        )),
        http.Response(
          jsonEncode({
            'success': false,
            'message': 'Request not found',
          }),
          404,
          headers: {'content-type': 'application/json'},
        ),
      ]);

      TaskService.setHttpClient(client);

      Map<String, dynamic>? selectedTask;

      await tester.pumpWidget(
        MaterialApp(
          home: TaskHistoryViewer(
            onSelectTask: (task) {
              selectedTask = task;
            },
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Failed detail lookup'), findsOneWidget);

      await tester.tap(find.text('Failed detail lookup'));
      await tester.pumpAndSettle();

      expect(selectedTask, isNull);
      expect(find.text('Failed to load task details'), findsOneWidget);
      expect(client.requests, hasLength(2));
      expect(
        client.requests[1].url.path,
        '/api/v1/task/request-history-2',
      );
    },
  );

  testWidgets(
    'history selection remains fail-closed when API returns success false with HTTP 200',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(
              id: 'request-history-3',
              title: 'Application failure detail lookup',
            ),
          ],
        )),
        _jsonResponse({
          'success': false,
          'status': 'not_found',
          'message': 'Task not found',
        }),
      ]);

      TaskService.setHttpClient(client);

      Map<String, dynamic>? selectedTask;

      await tester.pumpWidget(
        MaterialApp(
          home: TaskHistoryViewer(
            onSelectTask: (task) {
              selectedTask = task;
            },
          ),
        ),
      );

      await tester.pumpAndSettle();
      await tester.tap(find.text('Application failure detail lookup'));
      await tester.pumpAndSettle();

      expect(selectedTask, isNull);
      expect(find.text('Failed to load task details'), findsOneWidget);
      expect(client.requests, hasLength(2));
      expect(
        client.requests[1].url.path,
        '/api/v1/task/request-history-3',
      );
    },
  );

  testWidgets(
    'history selection remains fail-closed when detail request identity mismatches',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(
              id: 'request-history-4',
              title: 'Mismatched detail identity',
            ),
          ],
        )),
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'different-request-id',
            'task': 'Wrong detail',
            'status': 'completed',
            'message': 'Should not be accepted',
          },
        }),
      ]);

      TaskService.setHttpClient(client);

      Map<String, dynamic>? selectedTask;

      await tester.pumpWidget(
        MaterialApp(
          home: TaskHistoryViewer(
            onSelectTask: (task) {
              selectedTask = task;
            },
          ),
        ),
      );

      await tester.pumpAndSettle();
      await tester.tap(find.text('Mismatched detail identity'));
      await tester.pumpAndSettle();

      expect(selectedTask, isNull);
      expect(find.text('Failed to load task details'), findsOneWidget);
      expect(client.requests, hasLength(2));
      expect(
        client.requests[1].url.path,
        '/api/v1/task/request-history-4',
      );
    },
  );

  testWidgets(
    'history viewer returns exact detail when used as a navigation route',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(
              id: 'request-history-route-1',
              title: 'Route navigation task',
              status: 'cancelled',
            ),
          ],
        )),
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'request-history-route-1',
            'task': 'Route navigation task',
            'status': 'cancelled',
            'message': 'Detailed cancelled state',
            'actions': [],
          },
        }),
      ]);

      TaskService.setHttpClient(client);

      Map<String, dynamic>? result;

      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => ElevatedButton(
              onPressed: () async {
                result = await Navigator.push<Map<String, dynamic>>(
                  context,
                  MaterialPageRoute(
                    builder: (_) => const TaskHistoryViewer(),
                  ),
                );
              },
              child: const Text('Open history'),
            ),
          ),
        ),
      );

      await tester.tap(find.text('Open history'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Route navigation task'));
      await tester.pumpAndSettle();

      expect(result, isNotNull);
      expect(result?['id'], 'request-history-route-1');
      expect(result?['status'], 'cancelled');
      expect(result?['message'], 'Detailed cancelled state');
      expect(client.requests, hasLength(2));
      expect(
        client.requests[1].url.path,
        '/api/v1/task/request-history-route-1',
      );
    },
  );

  testWidgets(
    'selecting a status filter resets history and sends the exact status',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(id: 'all-1', title: 'All tasks'),
          ],
        )),
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(
              id: 'completed-1',
              title: 'Completed task',
            ),
          ],
        )),
      ]);

      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(
          home: TaskHistoryViewer(),
        ),
      );

      await tester.pumpAndSettle();
      expect(find.text('All tasks'), findsOneWidget);

      await tester.tap(find.text('completed'));
      await tester.pumpAndSettle();

      expect(find.text('Completed task'), findsOneWidget);
      expect(find.text('All tasks'), findsNothing);
      expect(client.requests, hasLength(2));
      expect(client.requests[0].url.queryParameters['offset'], '0');
      expect(client.requests[0].url.queryParameters['status'], isNull);
      expect(client.requests[1].url.queryParameters['status'], 'completed');
      expect(client.requests[1].url.queryParameters['limit'], '10');
      expect(client.requests[1].url.queryParameters['offset'], '0');
    },
  );

  testWidgets(
    'loading more history uses the next offset and appends the page',
    (tester) async {
      final firstPage = List<Map<String, dynamic>>.generate(
        10,
        (index) => _historyTask(
          id: 'page-1-$index',
          title: 'Page one task $index',
        ),
      );
      final secondPage = <Map<String, dynamic>>[
        _historyTask(id: 'page-2-0', title: 'Page two task 0'),
      ];

      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: firstPage,
          count: 11,
        )),
        _jsonResponse(_historyResponse(
          tasks: secondPage,
          count: 11,
          offset: 10,
        )),
      ]);

      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(
          home: TaskHistoryViewer(),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Page one task 0'), findsOneWidget);
      expect(find.text('Page one task 9'), findsOneWidget);
      expect(find.text('Load more'), findsOneWidget);

      await tester.tap(find.text('Load more'));
      await tester.pumpAndSettle();

      expect(find.text('Page one task 0'), findsOneWidget);
      expect(find.text('Page one task 9'), findsOneWidget);
      expect(find.text('Page two task 0'), findsOneWidget);
      expect(find.text('Load more'), findsNothing);
      expect(client.requests, hasLength(2));
      expect(client.requests[0].url.queryParameters['offset'], '0');
      expect(client.requests[0].url.queryParameters['limit'], '10');
      expect(client.requests[1].url.queryParameters['offset'], '10');
      expect(client.requests[1].url.queryParameters['limit'], '10');
    },
  );

  testWidgets(
    'refresh history resets pagination to the first page',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(id: 'refresh-1', title: 'Initial task'),
          ],
        )),
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(id: 'refresh-2', title: 'Refreshed task'),
          ],
        )),
      ]);

      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(
          home: TaskHistoryViewer(),
        ),
      );

      await tester.pumpAndSettle();
      expect(find.text('Initial task'), findsOneWidget);

      await tester.tap(find.byTooltip('Refresh history'));
      await tester.pumpAndSettle();

      expect(find.text('Initial task'), findsNothing);
      expect(find.text('Refreshed task'), findsOneWidget);
      expect(client.requests, hasLength(2));
      expect(client.requests[0].url.queryParameters['offset'], '0');
      expect(client.requests[1].url.queryParameters['offset'], '0');
      expect(client.requests[1].url.queryParameters['limit'], '10');
    },
  );

  testWidgets(
    'empty history renders the empty state without a retry action',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse(_historyResponse(tasks: const [])),
      ]);

      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(
          home: TaskHistoryViewer(),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('No tasks found'), findsOneWidget);
      expect(find.text('Retry'), findsNothing);
      expect(find.byTooltip('Refresh history'), findsOneWidget);
      expect(client.requests, hasLength(1));
    },
  );

  testWidgets(
    'history API failure renders error state and retry reloads the first page',
    (tester) async {
      final client = _FakeHttpClient([
        http.Response(
          jsonEncode({
            'success': false,
            'message': 'History unavailable',
          }),
          500,
          headers: {'content-type': 'application/json'},
        ),
        _jsonResponse(_historyResponse(
          tasks: [
            _historyTask(id: 'retry-1', title: 'Recovered task'),
          ],
        )),
      ]);

      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(
          home: TaskHistoryViewer(),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('History request failed (HTTP 500)'), findsOneWidget);
      expect(find.text('Retry'), findsOneWidget);

      await tester.tap(find.text('Retry'));
      await tester.pumpAndSettle();

      expect(find.text('History request failed (HTTP 500)'), findsNothing);
      expect(find.text('Recovered task'), findsOneWidget);
      expect(client.requests, hasLength(2));
      expect(client.requests[0].url.queryParameters['offset'], '0');
      expect(client.requests[1].url.queryParameters['offset'], '0');
    },
  );
}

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

void main() {
  tearDown(TaskService.resetHttpClient);

  testWidgets(
    'selecting history task loads exact request detail',
    (tester) async {
      final client = _FakeHttpClient([
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-history-1',
              'task': 'Historical task',
              'status': 'completed',
              'message': 'Completed',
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
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-history-2',
              'task': 'Failed detail lookup',
              'status': 'completed',
              'message': 'History entry',
            },
          ],
          'count': 1,
          'offset': 0,
          'limit': 10,
        }),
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
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-history-3',
              'task': 'Application failure detail lookup',
              'status': 'completed',
              'message': 'History entry',
            },
          ],
          'count': 1,
          'offset': 0,
          'limit': 10,
        }),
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
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-history-4',
              'task': 'Mismatched detail identity',
              'status': 'completed',
              'message': 'History entry',
            },
          ],
          'count': 1,
          'offset': 0,
          'limit': 10,
        }),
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
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-history-route-1',
              'task': 'Route navigation task',
              'status': 'cancelled',
              'message': 'Cancelled',
            },
          ],
          'count': 1,
          'offset': 0,
          'limit': 10,
        }),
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
}

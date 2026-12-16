import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_history_viewer.dart';
import 'package:desktop/services/task_service.dart';

class _ControlledHttpClient extends http.BaseClient {
  final List<http.BaseRequest> requests = [];
  final Map<String, Completer<http.Response>> _pendingDetails = {};

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);

    if (request.url.path == '/api/v1/task') {
      return _streamed(
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-context-race-1',
              'task': 'Context race task',
              'status': 'completed',
            },
          ],
          'count': 1,
          'offset': 0,
          'limit': 10,
        }),
        request,
      );
    }

    const prefix = '/api/v1/task/';
    if (request.url.path.startsWith(prefix)) {
      final requestId = request.url.path.substring(prefix.length);
      final completer = Completer<http.Response>();
      _pendingDetails[requestId] = completer;
      return _streamed(await completer.future, request);
    }

    throw StateError('Unexpected request: ${request.method} ${request.url}');
  }

  void completeDetail(String requestId) {
    final completer = _pendingDetails.remove(requestId);
    if (completer == null || completer.isCompleted) {
      throw StateError('No pending detail request for $requestId');
    }

    completer.complete(
      _jsonResponse({
        'success': true,
        'request': {
          'id': requestId,
          'task': 'Context race task',
          'status': 'completed',
          'actions': [],
        },
      }),
    );
  }

  static Future<http.StreamedResponse> _streamed(
    http.Response response,
    http.BaseRequest request,
  ) async {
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
    'history context change invalidates pending task detail selection',
    (tester) async {
      final client = _ControlledHttpClient();
      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(
          home: TaskHistoryViewer(),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Context race task'));
      await tester.pump();

      expect(
        client.requests.where(
          (request) => request.url.path == '/api/v1/task/request-context-race-1',
        ),
        hasLength(1),
      );

      await tester.tap(find.text('failed'));
      await tester.pump();

      client.completeDetail('request-context-race-1');
      await tester.pumpAndSettle();

      expect(find.text('Task History'), findsOneWidget);
      expect(find.text('TASK EXECUTION'), findsNothing);
      expect(
        client.requests.where((request) => request.url.path == '/api/v1/task'),
        hasLength(2),
      );
    },
  );
}

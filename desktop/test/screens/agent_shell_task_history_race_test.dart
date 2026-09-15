import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/main.dart' show AgentShell;
import 'package:desktop/services/task_service.dart';

class _TaskHistoryRaceClient extends http.BaseClient {
  final List<http.BaseRequest> requests = [];
  final List<Completer<http.Response>> historyRequests = [];

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);

    if (request.method == 'GET' && request.url.path == '/api/v1/task') {
      final completer = Completer<http.Response>();
      historyRequests.add(completer);
      final response = await completer.future;
      return _streamed(response, request);
    }

    if (request.method == 'POST' && request.url.path == '/api/v1/task') {
      return _streamed(
        _jsonResponse({
          'success': true,
          'id': 'request-history-race-task',
          'status': 'queued',
        }),
        request,
      );
    }

    if (request.method == 'GET' &&
        request.url.path == '/api/v1/task/request-history-race-task') {
      return _streamed(
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'request-history-race-task',
            'task': 'Trigger history refresh',
            'status': 'completed',
            'actions': [],
          },
        }),
        request,
      );
    }

    throw StateError(
      'Unexpected HTTP request: ${request.method} ${request.url}',
    );
  }

  void completeHistory(int index, String task) {
    if (index >= historyRequests.length) {
      throw StateError('No pending history request at index $index');
    }

    final completer = historyRequests[index];
    if (completer.isCompleted) {
      throw StateError('History request $index is already completed');
    }

    completer.complete(
      _jsonResponse({
        'success': true,
        'tasks': [
          {
            'id': 'history-$index',
            'task': task,
            'status': 'completed',
          },
        ],
        'count': 1,
        'offset': 0,
        'limit': 10,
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

  testWidgets(
    'stale task history response cannot overwrite a newer refresh',
    (tester) async {
      final client = _TaskHistoryRaceClient();
      final view = tester.view;
      final originalPhysicalSize = view.physicalSize;
      final originalDevicePixelRatio = view.devicePixelRatio;
      addTearDown(() {
        view.physicalSize = originalPhysicalSize;
        view.devicePixelRatio = originalDevicePixelRatio;
      });
      view.physicalSize = const Size(1400, 900);
      view.devicePixelRatio = 1.0;

      TaskService.setHttpClient(client);

      await tester.pumpWidget(const MaterialApp(home: AgentShell()));
      await tester.pump();

      expect(client.historyRequests, hasLength(1));

      await tester.enterText(
        find.byType(TextField),
        'Trigger history refresh',
      );
      await tester.tap(find.text('Run task'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1));

      expect(client.historyRequests, hasLength(2));

      client.completeHistory(1, 'Newer history');
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1));

      expect(find.text('Newer history'), findsOneWidget);

      client.completeHistory(0, 'Stale history');
      await tester.pumpAndSettle();

      expect(find.text('Newer history'), findsOneWidget);
      expect(find.text('Stale history'), findsNothing);
    },
  );
}

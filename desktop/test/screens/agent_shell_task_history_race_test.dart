import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_history_viewer.dart';
import 'package:desktop/services/task_service.dart';

class _TaskHistoryRaceClient extends http.BaseClient {
  final List<Completer<http.Response>> historyRequests = [];

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request.method == 'GET' && request.url.path == '/api/v1/task') {
      final completer = Completer<http.Response>();
      historyRequests.add(completer);
      return _streamed(await completer.future, request);
    }
    throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
  }

  void completeHistory(int index, String task) {
    if (index >= historyRequests.length || historyRequests[index].isCompleted) {
      throw StateError('No pending history request at index $index');
    }
    historyRequests[index].complete(_jsonResponse({
      'success': true,
      'tasks': [
        {'id': 'history-$index', 'task': task, 'status': 'completed'},
      ],
      'count': 1,
      'offset': 0,
      'limit': 10,
    }));
  }

  static Future<http.StreamedResponse> _streamed(
    http.Response response,
    http.BaseRequest request,
  ) async => http.StreamedResponse(
    Stream<List<int>>.value(response.bodyBytes),
    response.statusCode,
    headers: response.headers,
    reasonPhrase: response.reasonPhrase,
    request: request,
  );
}

http.Response _jsonResponse(Map<String, dynamic> payload) => http.Response(
  jsonEncode(payload),
  200,
  headers: {'content-type': 'application/json'},
);

void main() {
  tearDown(TaskService.resetHttpClient);

  testWidgets(
    'stale task history response cannot overwrite a newer refresh',
    (tester) async {
      final client = _TaskHistoryRaceClient();
      TaskService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(home: TaskHistoryViewer()),
      );
      await tester.pump();

      expect(client.historyRequests, hasLength(1));
      client.completeHistory(0, 'Initial history');
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1));
      expect(find.text('Initial history'), findsOneWidget);

      await tester.tap(find.byTooltip('Refresh history'));
      await tester.pump();
      expect(client.historyRequests, hasLength(2));

      await tester.tap(find.byTooltip('Refresh history'));
      await tester.pump();
      expect(client.historyRequests, hasLength(3));

      client.completeHistory(2, 'Newer history');
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1));
      expect(find.text('Newer history'), findsOneWidget);

      client.completeHistory(1, 'Stale history');
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 1));

      expect(find.text('Newer history'), findsOneWidget);
      expect(find.text('Stale history'), findsNothing);
      expect(tester.takeException(), isNull);
    },
  );
}

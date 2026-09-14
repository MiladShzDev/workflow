import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_history_viewer.dart';
import 'package:desktop/services/task_service.dart';

class _IdentityHttpClient extends http.BaseClient {
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final body = request.url.path == '/api/v1/task'
        ? <String, dynamic>{
            'success': true,
            'tasks': <Map<String, dynamic>>[
              <String, dynamic>{
                'id': 'selected-request',
                'task': 'Selected task',
                'title': 'Selected task',
                'status': 'completed',
              },
            ],
            'count': 1,
            'offset': 0,
            'limit': 10,
          }
        : <String, dynamic>{
            'success': true,
            'request': <String, dynamic>{
              'id': 'different-request',
              'task': 'Different task',
              'title': 'Different task',
              'status': 'completed',
            },
          };

    final response = http.Response(
      jsonEncode(body),
      200,
      headers: <String, String>{'content-type': 'application/json'},
    );

    return http.StreamedResponse(
      Stream<List<int>>.fromIterable(<List<int>>[response.bodyBytes]),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

void main() {
  tearDown(TaskService.resetHttpClient);

  testWidgets(
    'fails closed when task detail identity differs from selected history request',
    (tester) async {
      TaskService.setHttpClient(_IdentityHttpClient());

      await tester.pumpWidget(
        const MaterialApp(home: TaskHistoryViewer()),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Selected task'));
      await tester.pumpAndSettle();

      expect(find.text('Failed to load task details'), findsOneWidget);
      expect(find.text('Different task'), findsNothing);
    },
  );
}

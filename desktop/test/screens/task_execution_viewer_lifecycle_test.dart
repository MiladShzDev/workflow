import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_execution_viewer.dart';
import 'package:desktop/services/metrics_service.dart';

class _FakeHttpClient extends http.BaseClient {
  _FakeHttpClient(this.response);

  final http.Response response;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      reasonPhrase: response.reasonPhrase,
      request: request,
    );
  }
}

http.Response _metricsResponse() {
  return http.Response(
    jsonEncode({
      'success': true,
      'metrics': {
        'total_requests': 1,
        'completed_requests': 1,
        'failed_requests': 0,
        'cancelled_requests': 0,
        'queued_requests': 0,
        'running_requests': 0,
        'average_duration_seconds': 1.0,
      },
    }),
    200,
    headers: {'content-type': 'application/json'},
  );
}

void main() {
  tearDown(MetricsService.resetHttpClient);

  testWidgets(
    'updates displayed execution when parent supplies a new selected task',
    (tester) async {
      MetricsService.setHttpClient(_FakeHttpClient(_metricsResponse()));

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: TaskExecutionViewer(
              execution: {
                'id': 'request-first',
                'task': 'First selected task',
                'status': 'completed',
                'actions': [],
              },
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('First selected task'), findsOneWidget);
      expect(find.text('completed'), findsOneWidget);

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: TaskExecutionViewer(
              execution: {
                'id': 'request-second',
                'task': 'Second selected task',
                'status': 'failed',
                'actions': [],
              },
            ),
          ),
        ),
      );
      await tester.pump();

      expect(find.text('Second selected task'), findsOneWidget);
      expect(find.text('failed'), findsOneWidget);
      expect(find.text('First selected task'), findsNothing);
    },
  );
}

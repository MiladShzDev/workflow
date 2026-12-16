import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_history_viewer.dart';
import 'package:desktop/services/task_service.dart';

class _ControlledHttpClient extends http.BaseClient {
  _ControlledHttpClient(this.responses);

  final Map<String, Future<http.Response>> responses;
  final List<Uri> requests = <Uri>[];

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request.url);
    final response = await responses[request.url.path]!;
    return http.StreamedResponse(
      Stream<List<int>>.fromIterable(<List<int>>[response.bodyBytes]),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

Map<String, dynamic> _task(String id, String title) => <String, dynamic>{
      'id': id,
      'task': title,
      'title': title,
      'status': 'completed',
      'created_at': '2026-01-01T00:00:00Z',
    };

http.Response _json(Map<String, dynamic> body) => http.Response(
      jsonEncode(body),
      200,
      headers: <String, String>{'content-type': 'application/json'},
    );

void main() {
  tearDown(TaskService.resetHttpClient);

  testWidgets(
    'stale task history detail cannot replace a newer selection',
    (tester) async {
      final firstDetail = Completer<http.Response>();
      final secondDetail = Completer<http.Response>();
      final client = _ControlledHttpClient({
        '/api/v1/task': Future.value(
          _json(<String, dynamic>{
            'success': true,
            'tasks': <Map<String, dynamic>>[
              _task('first-request', 'First history task'),
              _task('second-request', 'Second history task'),
            ],
            'count': 2,
            'offset': 0,
            'limit': 10,
          }),
        ),
        '/api/v1/task/first-request': firstDetail.future,
        '/api/v1/task/second-request': secondDetail.future,
      });
      TaskService.setHttpClient(client);

      Map<String, dynamic>? selected;
      await tester.pumpWidget(
        MaterialApp(
          home: TaskHistoryViewer(
            onSelectTask: (task) => selected = task,
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('First history task'));
      await tester.pump();
      await tester.tap(find.text('Second history task'));
      await tester.pump();

      secondDetail.complete(
        _json(<String, dynamic>{
          'success': true,
          'request': _task('second-request', 'Second history task'),
        }),
      );
      await tester.pump();

      expect(selected?['id'], 'second-request');

      firstDetail.complete(
        _json(<String, dynamic>{
          'success': true,
          'request': _task('first-request', 'First history task'),
        }),
      );
      await tester.pump();

      expect(selected?['id'], 'second-request');
      expect(selected?['task'], 'Second history task');
      expect(client.requests.where((uri) => uri.path.contains('/first-request')).length, 1);
      expect(client.requests.where((uri) => uri.path.contains('/second-request')).length, 1);
    },
  );
}

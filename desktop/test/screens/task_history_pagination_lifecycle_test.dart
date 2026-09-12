import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_history_viewer.dart';
import 'package:desktop/services/task_service.dart';

class _FakeHttpClient extends http.BaseClient {
  _FakeHttpClient(this.handler);

  final Future<http.Response> Function(http.Request request) handler;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final response = await handler(http.Request(request.method, request.url));
    return http.StreamedResponse(
      Stream<List<int>>.fromIterable(<List<int>>[response.bodyBytes]),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

class _ControlledHttpClient extends http.BaseClient {
  _ControlledHttpClient(this.responses);

  final Map<String, Future<http.Response>> responses;

  String _key(Uri url) =>
      '${url.path}?limit=${url.queryParameters['limit']}&offset=${url.queryParameters['offset']}'
      '${url.queryParameters['status'] == null ? '' : '&status=${url.queryParameters['status']}'}';

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final response = await responses[_key(request.url)]!;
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
      'status': 'completed',
      'created_at': '2026-01-01T00:00:00Z',
    };

Map<String, dynamic> _history({
  required List<Map<String, dynamic>> tasks,
  int count = 20,
  int offset = 0,
}) => <String, dynamic>{
      'success': true,
      'tasks': tasks,
      'count': count,
      'offset': offset,
      'limit': 10,
    };

http.Response _response(Map<String, dynamic> body) => http.Response(
      jsonEncode(body),
      200,
      headers: <String, String>{'content-type': 'application/json'},
    );

String _key({int offset = 0, String? status}) =>
    '/api/v1/task?limit=10&offset=$offset${status == null ? '' : '&status=$status'}';

List<Map<String, dynamic>> _page(String prefix) => List<Map<String, dynamic>>.generate(
      10,
      (index) => _task('$prefix-$index', '$prefix task $index'),
    );

void main() {
  tearDown(TaskService.resetHttpClient);

  testWidgets('load-more failure preserves pagination and exposes retry', (tester) async {
    var loadMoreAttempts = 0;
    final client = _FakeHttpClient((request) async {
      final offset = request.url.queryParameters['offset'];
      if (offset == '0') {
        return _response(_history(tasks: _page('first')));
      }
      loadMoreAttempts += 1;
      if (loadMoreAttempts == 1) {
        return http.Response('failure', 503);
      }
      return _response(_history(
        tasks: <Map<String, dynamic>>[
          _task('second-1', 'Second page task'),
        ],
        offset: 10,
      ));
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    final scrollable = find.byType(Scrollable).last;
    await tester.scrollUntilVisible(
      find.text('Load more'),
      500,
      scrollable: scrollable,
    );
    await tester.tap(find.text('Load more'));
    await tester.pumpAndSettle();

    expect(find.text('History request failed (HTTP 503)'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
    expect(find.text('first task 0'), findsOneWidget);

    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();

    expect(find.text('Second page task'), findsOneWidget);
    expect(loadMoreAttempts, 2);
  });

  testWidgets('filter reset clears in-flight pagination state', (tester) async {
    final loadMoreResponse = Completer<http.Response>();
    final client = _ControlledHttpClient({
      _key(): Future.value(_response(_history(tasks: _page('first')))),
      _key(offset: 10): loadMoreResponse.future,
      _key(status: 'completed'): Future.value(
        _response(_history(
          tasks: <Map<String, dynamic>>[
            _task('filtered', 'Filtered task'),
          ],
          count: 1,
        )),
      ),
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    final scrollable = find.byType(Scrollable).last;
    await tester.scrollUntilVisible(
      find.text('Load more'),
      500,
      scrollable: scrollable,
    );
    await tester.tap(find.text('Load more'));
    await tester.pump();

    await tester.tap(find.widgetWithText(ChoiceChip, 'completed'));
    await tester.pumpAndSettle();

    expect(find.text('Filtered task'), findsOneWidget);
    expect(find.text('Load more'), findsNothing);

    loadMoreResponse.complete(
      _response(_history(
        tasks: <Map<String, dynamic>>[
          _task('stale', 'Stale page'),
        ],
        offset: 10,
      )),
    );
    await tester.pumpAndSettle();

    expect(find.text('Filtered task'), findsOneWidget);
    expect(find.text('Stale page'), findsNothing);
  });
}

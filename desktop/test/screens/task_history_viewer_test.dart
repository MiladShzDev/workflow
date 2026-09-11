import 'dart:async';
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
      throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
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

class _ControlledHttpClient extends http.BaseClient {
  _ControlledHttpClient(this._responsesByKey);

  final Map<String, Future<http.Response>> _responsesByKey;
  final List<http.BaseRequest> requests = [];

  String _key(Uri url) =>
      '${url.path}?limit=${url.queryParameters['limit']}&offset=${url.queryParameters['offset']}'
      '${url.queryParameters['status'] == null ? '' : '&status=${url.queryParameters['status']}'}';

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);
    final responseFuture = _responsesByKey.remove(_key(request.url));
    if (responseFuture == null) {
      throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
    }
    final response = await responseFuture;
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      reasonPhrase: response.reasonPhrase,
      request: request,
    );
  }
}

http.Response _jsonResponse(Map<String, dynamic> payload) => http.Response(
      jsonEncode(payload),
      200,
      headers: {'content-type': 'application/json'},
    );

Map<String, dynamic> _historyResponse({
  required List<Map<String, dynamic>> tasks,
  int count = 0,
  int offset = 0,
  int limit = 10,
}) => {
      'success': true,
      'tasks': tasks,
      'count': count == 0 ? tasks.length : count,
      'offset': offset,
      'limit': limit,
    };

Map<String, dynamic> _historyTask({
  required String id,
  required String title,
  String status = 'completed',
}) => {
      'id': id,
      'task': title,
      'status': status,
      'message': 'History entry',
      'created_at': '2026-09-11T10:00:00Z',
    };

String _historyKey({String? status, int offset = 0}) =>
    '/api/v1/task?limit=10&offset=$offset${status == null ? '' : '&status=$status'}';

void main() {
  tearDown(TaskService.resetHttpClient);

  testWidgets('selecting history task loads exact request detail', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'request-history-1', title: 'Historical task')])),
      _jsonResponse({'success': true, 'request': {
        'id': 'request-history-1', 'task': 'Historical task', 'status': 'completed',
        'message': 'Detailed completion', 'actions': [{'type': 'write_file', 'path': 'lib/example.dart'}],
      }}),
    ]);
    TaskService.setHttpClient(client);
    Map<String, dynamic>? selected;
    await tester.pumpWidget(MaterialApp(home: TaskHistoryViewer(onSelectTask: (task) => selected = task)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Historical task'));
    await tester.pumpAndSettle();
    expect(selected?['id'], 'request-history-1');
    expect(selected?['message'], 'Detailed completion');
    expect(client.requests, hasLength(2));
    expect(client.requests[0].url.path, '/api/v1/task');
    expect(client.requests[0].url.queryParameters['limit'], '10');
    expect(client.requests[0].url.queryParameters['offset'], '0');
    expect(client.requests[1].url.path, '/api/v1/task/request-history-1');
  });

  testWidgets('history selection does not claim detail when status request fails', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'request-history-2', title: 'Failed detail lookup')])),
      http.Response(jsonEncode({'success': false, 'message': 'Request not found'}), 404,
          headers: {'content-type': 'application/json'}),
    ]);
    TaskService.setHttpClient(client);
    Map<String, dynamic>? selected;
    await tester.pumpWidget(MaterialApp(home: TaskHistoryViewer(onSelectTask: (task) => selected = task)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Failed detail lookup'));
    await tester.pumpAndSettle();
    expect(selected, isNull);
    expect(find.text('Failed to load task details'), findsOneWidget);
    expect(client.requests[1].url.path, '/api/v1/task/request-history-2');
  });

  testWidgets('history selection remains fail-closed when API returns success false with HTTP 200', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'request-history-3', title: 'Application failure detail lookup')])),
      _jsonResponse({'success': false, 'message': 'Task not found'}),
    ]);
    TaskService.setHttpClient(client);
    Map<String, dynamic>? selected;
    await tester.pumpWidget(MaterialApp(home: TaskHistoryViewer(onSelectTask: (task) => selected = task)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Application failure detail lookup'));
    await tester.pumpAndSettle();
    expect(selected, isNull);
    expect(find.text('Failed to load task details'), findsOneWidget);
  });

  testWidgets('history selection remains fail-closed when detail request identity mismatches', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'request-history-4', title: 'Mismatched detail identity')])),
      _jsonResponse({'success': true, 'request': {
        'id': 'different-request-id', 'task': 'Wrong detail', 'status': 'completed',
      }}),
    ]);
    TaskService.setHttpClient(client);
    Map<String, dynamic>? selected;
    await tester.pumpWidget(MaterialApp(home: TaskHistoryViewer(onSelectTask: (task) => selected = task)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Mismatched detail identity'));
    await tester.pumpAndSettle();
    expect(selected, isNull);
    expect(find.text('Failed to load task details'), findsOneWidget);
  });

  testWidgets('history viewer returns exact detail when used as a navigation route', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'request-history-route-1', title: 'Route navigation task', status: 'cancelled')])),
      _jsonResponse({'success': true, 'request': {
        'id': 'request-history-route-1', 'task': 'Route navigation task', 'status': 'cancelled',
        'message': 'Detailed cancelled state', 'actions': [],
      }}),
    ]);
    TaskService.setHttpClient(client);
    Map<String, dynamic>? result;
    await tester.pumpWidget(MaterialApp(home: Builder(builder: (context) => ElevatedButton(
      onPressed: () async {
        result = await Navigator.push<Map<String, dynamic>>(context, MaterialPageRoute(builder: (_) => const TaskHistoryViewer()));
      },
      child: const Text('Open history'),
    ))));
    await tester.tap(find.text('Open history'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Route navigation task'));
    await tester.pumpAndSettle();
    expect(result?['id'], 'request-history-route-1');
    expect(result?['status'], 'cancelled');
    expect(result?['message'], 'Detailed cancelled state');
  });

  testWidgets('selecting a status filter resets history and sends the exact status', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'all-1', title: 'All tasks')])),
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'completed-1', title: 'Completed task')])),
    ]);
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();
    expect(find.text('All tasks'), findsOneWidget);
    await tester.tap(find.widgetWithText(ChoiceChip, 'completed'));
    await tester.pumpAndSettle();
    expect(find.text('Completed task'), findsOneWidget);
    expect(find.text('All tasks'), findsNothing);
    expect(client.requests, hasLength(2));
    expect(client.requests[0].url.queryParameters['status'], isNull);
    expect(client.requests[0].url.queryParameters['offset'], '0');
    expect(client.requests[1].url.queryParameters['status'], 'completed');
    expect(client.requests[1].url.queryParameters['limit'], '10');
    expect(client.requests[1].url.queryParameters['offset'], '0');
  });

  testWidgets('loading more history uses the next offset and appends the page', (tester) async {
    final firstPage = List<Map<String, dynamic>>.generate(
      10,
      (index) => _historyTask(id: 'page-1-$index', title: 'Page one task $index'),
    );
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: firstPage, count: 11)),
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'page-2-0', title: 'Page two task 0')], count: 11, offset: 10)),
    ]);
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();
    final scrollable = find.byType(Scrollable).last;
    await tester.scrollUntilVisible(find.text('Load more'), 500, scrollable: scrollable);
    expect(find.text('Load more'), findsOneWidget);
    await tester.tap(find.text('Load more'));
    await tester.pumpAndSettle();
    expect(find.text('Page two task 0'), findsOneWidget);
    expect(client.requests, hasLength(2));
    expect(client.requests[0].url.queryParameters['offset'], '0');
    expect(client.requests[1].url.queryParameters['offset'], '10');
    expect(client.requests[1].url.queryParameters['limit'], '10');
  });

  testWidgets('refresh history resets pagination to the first page', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'refresh-1', title: 'Initial task')])),
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'refresh-2', title: 'Refreshed task')])),
    ]);
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Refresh history'));
    await tester.pumpAndSettle();
    expect(find.text('Initial task'), findsNothing);
    expect(find.text('Refreshed task'), findsOneWidget);
    expect(client.requests[0].url.queryParameters['offset'], '0');
    expect(client.requests[1].url.queryParameters['offset'], '0');
  });

  testWidgets('empty history renders the empty state without a retry action', (tester) async {
    final client = _FakeHttpClient([_jsonResponse(_historyResponse(tasks: const []))]);
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();
    expect(find.text('No tasks found'), findsOneWidget);
    expect(find.text('Retry'), findsNothing);
    expect(find.byTooltip('Refresh history'), findsOneWidget);
    expect(client.requests, hasLength(1));
  });

  testWidgets('history API failure renders error state and retry reloads the first page', (tester) async {
    final client = _FakeHttpClient([
      http.Response(jsonEncode({'success': false, 'message': 'History unavailable'}), 500,
          headers: {'content-type': 'application/json'}),
      _jsonResponse(_historyResponse(tasks: [_historyTask(id: 'retry-1', title: 'Recovered task')])),
    ]);
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();
    expect(find.text('History request failed (HTTP 500)'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);
    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();
    expect(find.text('Recovered task'), findsOneWidget);
    expect(client.requests, hasLength(2));
    expect(client.requests[0].url.queryParameters['offset'], '0');
    expect(client.requests[1].url.queryParameters['offset'], '0');
  });

  testWidgets('stale initial history response cannot overwrite a newer filter response', (tester) async {
    final initialResponse = Completer<http.Response>();
    final client = _ControlledHttpClient({
      _historyKey(): initialResponse.future,
      _historyKey(status: 'completed'): Future.value(
        _jsonResponse(_historyResponse(
          tasks: [_historyTask(id: 'completed-race', title: 'Completed race result')],
        )),
      ),
    });
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pump();

    await tester.tap(find.widgetWithText(ChoiceChip, 'completed'));
    await tester.pumpAndSettle();
    expect(find.text('Completed race result'), findsOneWidget);

    initialResponse.complete(
      _jsonResponse(_historyResponse(
        tasks: [_historyTask(id: 'stale-all', title: 'Stale all result')],
      )),
    );
    await tester.pumpAndSettle();

    expect(find.text('Completed race result'), findsOneWidget);
    expect(find.text('Stale all result'), findsNothing);
    expect(client.requests, hasLength(2));
  });

  testWidgets('stale load-more response cannot overwrite a newer filter response', (tester) async {
    final loadMoreResponse = Completer<http.Response>();
    final firstPage = List<Map<String, dynamic>>.generate(
      10,
      (index) => _historyTask(id: 'race-page-1-$index', title: 'Race page one $index'),
    );
    final client = _ControlledHttpClient({
      _historyKey(): Future.value(_jsonResponse(_historyResponse(tasks: firstPage, count: 20))),
      _historyKey(offset: 10): loadMoreResponse.future,
      _historyKey(status: 'completed'): Future.value(
        _jsonResponse(_historyResponse(
          tasks: [_historyTask(id: 'filtered-race', title: 'Filtered race result')],
        )),
      ),
    });
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    final scrollable = find.byType(Scrollable).last;
    await tester.scrollUntilVisible(find.text('Load more'), 500, scrollable: scrollable);
    await tester.tap(find.text('Load more'));
    await tester.pump();

    await tester.tap(find.widgetWithText(ChoiceChip, 'completed'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.text('Filtered race result'), findsOneWidget);

    loadMoreResponse.complete(
      _jsonResponse(_historyResponse(
        tasks: [_historyTask(id: 'stale-page-2', title: 'Stale page two result')],
        count: 20,
        offset: 10,
      )),
    );
    await tester.pumpAndSettle();

    expect(find.text('Filtered race result'), findsOneWidget);
    expect(find.text('Stale page two result'), findsNothing);
    expect(client.requests, hasLength(3));
  });

  testWidgets('duplicate load-more taps issue only one pagination request', (tester) async {
    final loadMoreResponse = Completer<http.Response>();
    final firstPage = List<Map<String, dynamic>>.generate(
      10,
      (index) => _historyTask(id: 'duplicate-page-1-$index', title: 'Duplicate page one $index'),
    );
    final client = _ControlledHttpClient({
      _historyKey(): Future.value(_jsonResponse(_historyResponse(tasks: firstPage, count: 20))),
      _historyKey(offset: 10): loadMoreResponse.future,
    });
    TaskService.setHttpClient(client);
    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    final scrollable = find.byType(Scrollable).last;
    await tester.scrollUntilVisible(find.text('Load more'), 500, scrollable: scrollable);
    await tester.tap(find.text('Load more'));
    await tester.pump();
    expect(find.text('Load more'), findsNothing);
    expect(client.requests.where((request) => request.url.queryParameters['offset'] == '10'), hasLength(1));

    loadMoreResponse.complete(
      _jsonResponse(_historyResponse(
        tasks: [_historyTask(id: 'duplicate-page-2-0', title: 'Duplicate page two 0')],
        count: 20,
        offset: 10,
      )),
    );
    await tester.pumpAndSettle();
    expect(find.text('Duplicate page two 0'), findsOneWidget);
    expect(client.requests, hasLength(2));
  });
}

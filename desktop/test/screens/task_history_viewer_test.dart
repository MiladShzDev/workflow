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
  final List<Uri> requests = <Uri>[];

  String _key(Uri url) =>
      '${url.path}?limit=${url.queryParameters['limit']}&offset=${url.queryParameters['offset']}'
      '${url.queryParameters['status'] == null ? '' : '&status=${url.queryParameters['status']}'}';

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request.url);
    final response = await responses[_key(request.url)]!;
    return http.StreamedResponse(
      Stream<List<int>>.fromIterable(<List<int>>[response.bodyBytes]),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

Map<String, dynamic> _historyTask({required String id, required String title}) =>
    <String, dynamic>{
      'id': id,
      'task': title,
      'title': title,
      'status': 'completed',
      'created_at': '2026-01-01T00:00:00Z',
    };

Map<String, dynamic> _historyResponse({
  required List<Map<String, dynamic>> tasks,
  int? count,
  int? offset,
}) => <String, dynamic>{
      'success': true,
      'tasks': tasks,
      'count': count ?? tasks.length,
      'offset': offset ?? 0,
      'limit': 10,
    };

http.Response _jsonResponse(Map<String, dynamic> body) => http.Response(
      jsonEncode(body),
      200,
      headers: <String, String>{'content-type': 'application/json'},
    );

String _historyKey({int offset = 0, String? status}) =>
    '/api/v1/task?limit=10&offset=$offset${status == null ? '' : '&status=$status'}';

void main() {
  tearDown(() {
    TaskService.resetHttpClient();
  });

  testWidgets('loads task history and renders tasks', (tester) async {
    final client = _FakeHttpClient((request) async {
      expect(request.url.path, '/api/v1/task');
      expect(request.url.queryParameters['limit'], '10');
      expect(request.url.queryParameters['offset'], '0');
      return _jsonResponse(_historyResponse(
        tasks: <Map<String, dynamic>>[
          _historyTask(id: 'task-1', title: 'First task'),
          _historyTask(id: 'task-2', title: 'Second task'),
        ],
      ));
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    expect(find.text('Task History'), findsOneWidget);
    expect(find.text('First task'), findsOneWidget);
    expect(find.text('Second task'), findsOneWidget);
  });

  testWidgets('renders empty state when no tasks exist', (tester) async {
    final client = _FakeHttpClient((request) async {
      return _jsonResponse(_historyResponse(tasks: <Map<String, dynamic>>[]));
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    expect(find.text('No tasks found'), findsOneWidget);
  });

  testWidgets('renders request error and retry action', (tester) async {
    var requests = 0;
    final client = _FakeHttpClient((request) async {
      requests += 1;
      if (requests == 1) {
        return http.Response('failure', 500);
      }
      return _jsonResponse(_historyResponse(
        tasks: <Map<String, dynamic>>[
          _historyTask(id: 'retry-task', title: 'Retry task'),
        ],
      ));
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    expect(find.text('History request failed (HTTP 500)'), findsOneWidget);
    expect(find.text('Retry'), findsOneWidget);

    await tester.tap(find.text('Retry'));
    await tester.pumpAndSettle();

    expect(find.text('Retry task'), findsOneWidget);
    expect(requests, 2);
  });

  testWidgets('filters history by selected status', (tester) async {
    final client = _FakeHttpClient((request) async {
      final status = request.url.queryParameters['status'];

      if (status == null) {
        return _jsonResponse(_historyResponse(
          tasks: <Map<String, dynamic>>[
            _historyTask(id: 'initial-task', title: 'Initial task'),
          ],
        ));
      }

      expect(status, 'failed');
      return _jsonResponse(_historyResponse(
        tasks: <Map<String, dynamic>>[
          <String, dynamic>{
            ..._historyTask(id: 'failed-task', title: 'Failed task'),
            'status': 'failed',
          },
        ],
      ));
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(ChoiceChip, 'failed'));
    await tester.pumpAndSettle();

    expect(find.text('Failed task'), findsOneWidget);
  });

  testWidgets('paginates history when load more is tapped', (tester) async {
    final firstPage = List<Map<String, dynamic>>.generate(
      10,
      (index) => _historyTask(id: 'page-1-$index', title: 'Page one $index'),
    );
    final secondPage = <Map<String, dynamic>>[
      _historyTask(id: 'page-2-1', title: 'Page two 1'),
    ];
    var requestCount = 0;
    final client = _FakeHttpClient((request) async {
      requestCount += 1;
      if (requestCount == 1) {
        return _jsonResponse(_historyResponse(tasks: firstPage, count: 20));
      }
      expect(request.url.queryParameters['offset'], '10');
      return _jsonResponse(_historyResponse(
        tasks: secondPage,
        count: 20,
        offset: 10,
      ));
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    expect(find.text('Page one 0'), findsOneWidget);

    final scrollable = find.byType(Scrollable).last;
    await tester.scrollUntilVisible(
      find.text('Load more'),
      500,
      scrollable: scrollable,
    );
    await tester.tap(find.text('Load more'));
    await tester.pumpAndSettle();

    expect(find.text('Page two 1'), findsOneWidget);
    expect(requestCount, 2);
  });

  testWidgets('displays task details when a history item is selected', (tester) async {
    Map<String, dynamic>? selected;

    final client = _FakeHttpClient((request) async {
      if (request.url.path == '/api/v1/task') {
        return _jsonResponse(_historyResponse(
          tasks: <Map<String, dynamic>>[
            _historyTask(id: 'detail-task', title: 'Detail task'),
          ],
        ));
      }
      expect(request.url.path, '/api/v1/task/detail-task');
      return _jsonResponse(<String, dynamic>{
        'success': true,
        'request': _historyTask(id: 'detail-task', title: 'Detail task'),
      });
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(MaterialApp(
      home: TaskHistoryViewer(
        onSelectTask: (task) => selected = task,
      ),
    ));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Detail task'));
    await tester.pumpAndSettle();

    expect(selected?['id'], 'detail-task');
    expect(selected?['task'], 'Detail task');
  });

  testWidgets('does not open task when history item has no id', (tester) async {
    var detailRequests = 0;
    final client = _FakeHttpClient((request) async {
      if (request.url.path == '/api/v1/task') {
        return _jsonResponse(_historyResponse(
          tasks: <Map<String, dynamic>>[
            <String, dynamic>{
              'task': 'Missing id task',
              'title': 'Missing id task',
              'status': 'completed',
            },
          ],
        ));
      }
      detailRequests += 1;
      return _jsonResponse(<String, dynamic>{});
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Missing id task'));
    await tester.pump();

    expect(detailRequests, 0);
  });

  testWidgets('shows detail failure snackbar when task lookup fails', (tester) async {
    final client = _FakeHttpClient((request) async {
      if (request.url.path == '/api/v1/task') {
        return _jsonResponse(_historyResponse(
          tasks: <Map<String, dynamic>>[
            _historyTask(id: 'missing-detail', title: 'Missing detail'),
          ],
        ));
      }
      return http.Response('not found', 404);
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Missing detail'));
    await tester.pump();

    expect(find.text('Failed to load task details'), findsOneWidget);
  });

  testWidgets('uses callback instead of popping when task is selected', (tester) async {
    Map<String, dynamic>? selected;
    final client = _FakeHttpClient((request) async {
      if (request.url.path == '/api/v1/task') {
        return _jsonResponse(_historyResponse(
          tasks: <Map<String, dynamic>>[
            _historyTask(id: 'callback-task', title: 'Callback task'),
          ],
        ));
      }
      return _jsonResponse(<String, dynamic>{
        'success': true,
        'request': _historyTask(id: 'callback-task', title: 'Callback task'),
      });
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(MaterialApp(
      home: TaskHistoryViewer(
        onSelectTask: (task) => selected = task,
      ),
    ));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Callback task'));
    await tester.pumpAndSettle();

    expect(selected?['id'], 'callback-task');
    expect(find.byType(TaskHistoryViewer), findsOneWidget);
  });

  testWidgets('stale initial history response cannot overwrite a newer filter response', (tester) async {
    final initialResponse = Completer<http.Response>();
    final client = _ControlledHttpClient({
      _historyKey(): initialResponse.future,
      _historyKey(status: 'completed'): Future.value(
        _jsonResponse(_historyResponse(
          tasks: <Map<String, dynamic>>[
            _historyTask(id: 'filtered-task', title: 'Filtered task'),
          ],
        )),
      ),
    });
    TaskService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: TaskHistoryViewer()));
    await tester.pump();

    await tester.tap(find.widgetWithText(ChoiceChip, 'completed'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Filtered task'), findsOneWidget);

    initialResponse.complete(
      _jsonResponse(_historyResponse(
        tasks: <Map<String, dynamic>>[
          _historyTask(id: 'stale-task', title: 'Stale task'),
        ],
      )),
    );
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Filtered task'), findsOneWidget);
    expect(find.text('Stale task'), findsNothing);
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
          tasks: <Map<String, dynamic>>[
            _historyTask(id: 'filtered-race', title: 'Filtered race result'),
          ],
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
        tasks: <Map<String, dynamic>>[
          _historyTask(id: 'stale-page-2', title: 'Stale page two result'),
        ],
        count: 20,
        offset: 10,
      )),
    );
    await tester.pump(const Duration(milliseconds: 100));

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
    await tester.scrollUntilVisible(
      find.text('Load more'),
      500,
      scrollable: scrollable,
    );

    final loadMoreButton = find.text('Load more');
    final loadMoreCenter = tester.getCenter(loadMoreButton);

    // Dispatch two interactions against the same button before the widget
    // tree is rebuilt. The second invocation must be rejected by the
    // production loadingMore guard.
    await tester.tapAt(loadMoreCenter);
    await tester.tapAt(loadMoreCenter);
    await tester.pump();

    expect(client.requests, hasLength(2));
    expect(find.text('Load more'), findsNothing);

    loadMoreResponse.complete(
      _jsonResponse(_historyResponse(
        tasks: <Map<String, dynamic>>[
          _historyTask(id: 'duplicate-page-2', title: 'Duplicate page two'),
        ],
        count: 20,
        offset: 10,
      )),
    );
    await tester.pumpAndSettle();

    expect(find.text('Duplicate page two'), findsOneWidget);
  });
}

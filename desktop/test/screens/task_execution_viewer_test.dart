import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_execution_viewer.dart';
import 'package:desktop/services/metrics_service.dart';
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

class _BlockingHttpClient extends http.BaseClient {
  _BlockingHttpClient(this.response);

  final http.Response response;
  final List<http.BaseRequest> requests = [];
  final Completer<void> release = Completer<void>();

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);
    await release.future;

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
  tearDown(() {
    MetricsService.resetHttpClient();
    TaskService.resetHttpClient();
  });

  testWidgets(
    'never displays malformed semantic admission payload as the final answer',
    (tester) async {
      MetricsService.setHttpClient(_FakeHttpClient([
        _jsonResponse({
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
      ]));

      const semanticPayload = r'**Result**\\&#xA;** "schema_version": "1", '
          r'"language": "fa", "confidence": 0.99, "intent_class": "CHAT", '
          r'"evidence": ["recipe request"], "goal": "Provide a recipe"';

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: TaskExecutionViewer(
              execution: {
                'id': 'request-malformed-semantic',
                'task': 'دستور پخت کیک شکلاتی',
                'status': 'completed',
                'data': {
                  'execution': {'result': semanticPayload},
                  'response': {
                    'result': semanticPayload,
                    'interaction_kind': 'chat',
                  },
                },
                'actions': [],
              },
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();

      expect(find.text('Result'), findsNothing);
      expect(find.textContaining('schema_version'), findsNothing);
      expect(find.textContaining('intent_class'), findsNothing);
    },
  );

  testWidgets('preserves exact CHAT response including transport-looking text and whitespace',
      (tester) async {
    MetricsService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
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
    ]));

    const providerResponse = r'مرحله اول\\&#xA;مواد خشک را مخلوط کنید.&#x20; ';
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-escaped-chat',
              'task': 'پاسخ را عیناً نمایش بده.',
              'status': 'completed',
              'data': {
                'status': 'response_completed',
                'response': {
                  'result': providerResponse,
                  'interaction_kind': 'chat',
                  'actions': [],
                },
              },
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    final displayed = tester.widget<SelectableText>(find.byType(SelectableText));
    expect(displayed.data, providerResponse);
  });

  testWidgets('discloses the Backend-selected Computer Use route', (tester) async {
    MetricsService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
        'success': true,
        'metrics': {
          'total_requests': 1,
          'completed_requests': 0,
          'failed_requests': 0,
          'cancelled_requests': 0,
          'queued_requests': 0,
          'running_requests': 1,
          'average_duration_seconds': 0.0,
        },
      }),
    ]));

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-route-disclosure',
              'task': 'Open the editor and verify its state',
              'status': 'running',
              'computer_use_tool_routes': [
                {
                  'request_id': 'request-route-disclosure',
                  'session_id': '11111111111111111111111111111111',
                  'iteration_id': '22222222222222222222222222222222',
                  'provider_interaction_id':
                      '33333333333333333333333333333333',
                  'route': 'mediator',
                  'status': 'selected',
                  'provider_id': 'primary-provider',
                  'model_id': 'primary-model',
                  'protocol': 'openai_chat_completions',
                  'mediator_provider_id': 'mediator-provider',
                  'mediator_model_id': 'mediator-model',
                },
              ],
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('Computer Use Tool route'), findsOneWidget);
    expect(find.text('mediator · selected'), findsOneWidget);
    expect(
      find.text('Mediator: mediator-provider / mediator-model'),
      findsOneWidget,
    );
  });

  testWidgets('renders selected execution details and actions', (tester) async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'metrics': {
          'total_requests': 12,
          'completed_requests': 8,
          'failed_requests': 2,
          'cancelled_requests': 1,
          'queued_requests': 0,
          'running_requests': 1,
          'average_duration_seconds': 2.5,
        },
      }),
    ]);

    MetricsService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-detail-1',
              'task': 'Implement execution detail',
              'status': 'completed',
              'data': {
                'execution': {'result': 'Hello!'},
              },
              'actions': [
                {'type': 'write_file', 'path': 'lib/example.dart'},
                {'type': 'run_command', 'command': 'flutter test'},
              ],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('TASK EXECUTION'), findsOneWidget);
    expect(find.text('Implement execution detail'), findsOneWidget);
    expect(find.text('completed'), findsOneWidget);
    expect(find.text('Result'), findsOneWidget);
    expect(find.text('Hello!'), findsOneWidget);
    expect(find.textContaining('write_file'), findsOneWidget);
    expect(find.textContaining('run_command'), findsOneWidget);
    expect(find.text('Total: 12'), findsOneWidget);
    expect(find.text('Completed: 8'), findsOneWidget);
    expect(find.text('Avg: 2.5 s'), findsOneWidget);
    expect(client.requests, hasLength(1));
    expect(client.requests.single.method, 'GET');
    expect(find.byTooltip('Cancel'), findsNothing);
  });


  testWidgets('renders response-only CHAT text from the task response envelope',
      (tester) async {
    MetricsService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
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
    ]));

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-chat-response',
              'task': 'سلام، با یک جمله پاسخ بده.',
              'status': 'completed',
              'data': {
                'success': true,
                'status': 'response_completed',
                'response': {
                  'success': true,
                  'result': 'سلام! در یک جمله پاسخ می‌دهم.',
                  'actions': [],
                  'interaction_kind': 'chat',
                },
              },
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('completed'), findsOneWidget);
    expect(find.text('Result'), findsOneWidget);
    expect(find.text('سلام! در یک جمله پاسخ می‌دهم.'), findsOneWidget);
    expect(find.text('No actions'), findsOneWidget);
  });

  testWidgets(
      'prefers final CHAT response over stored semantic admission JSON',
      (tester) async {
    MetricsService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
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
    ]));

    const semanticAdmissionJson =
        '{"intent_class":"CHAT","operations":[]}';
    const finalChatAnswer =
        'هوش مصنوعی به رایانه‌ها کمک می‌کند از داده‌ها یاد بگیرند.';

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-chat-semantic-precedence',
              'task': 'یک جمله در مورد هوش مصنوعی بگو',
              'status': 'completed',
              'data': {
                'status': 'response_completed',
                'execution': {'result': semanticAdmissionJson},
                'response': {
                  'success': true,
                  'result': finalChatAnswer,
                  'actions': [],
                  'interaction_kind': 'chat',
                },
              },
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('Result'), findsOneWidget);
    expect(find.text(finalChatAnswer), findsOneWidget);
    expect(find.text(semanticAdmissionJson), findsNothing);
    expect(find.textContaining('intent_class'), findsNothing);
  });

  testWidgets(
      'prefers nested final CHAT text when the response wrapper contains NLU JSON',
      (tester) async {
    MetricsService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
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
    ]));

    const semanticAdmissionJson =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","operations":[]}';
    const finalChatAnswer =
        'هوش مصنوعی به رایانه‌ها کمک می‌کند از داده‌ها یاد بگیرند.';

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-chat-nested-response',
              'task': 'یک جمله در مورد هوش مصنوعی بگو',
              'status': 'completed',
              'data': {
                'execution': {'result': semanticAdmissionJson},
                'response': {
                  'status': 'response_completed',
                  'result': semanticAdmissionJson,
                  'response': {
                    'success': true,
                    'result': finalChatAnswer,
                    'actions': [],
                    'interaction_kind': 'chat',
                  },
                },
              },
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text(finalChatAnswer), findsOneWidget);
    expect(find.textContaining('intent_class'), findsNothing);
    expect(find.text(semanticAdmissionJson), findsNothing);
  });

  testWidgets('does not expose the internal NLU prompt as a task result',
      (tester) async {
    MetricsService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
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
    ]));

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-internal-prompt',
              'task': 'say hello',
              'status': 'completed',
              'data': {
                'execution': {
                  'result':
                      "You are MYAGENT's Natural Language Understanding layer.\\nUSER REQUEST:\\nsay hello",
                },
              },
              'actions': [],
            },
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Result'), findsNothing);
    expect(find.textContaining('Natural Language Understanding layer'), findsNothing);
  });

  testWidgets('refreshes the selected execution through the existing Task API',
      (tester) async {
    final metricsClient = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'metrics': {
          'total_requests': 3,
          'completed_requests': 1,
          'failed_requests': 0,
          'cancelled_requests': 0,
          'queued_requests': 1,
          'running_requests': 1,
          'average_duration_seconds': 1.0,
        },
      }),
    ]);
    final taskClient = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-refresh-1',
          'task': 'Refresh this task',
          'status': 'completed',
          'actions': [
            {'type': 'write_file', 'path': 'lib/refreshed.dart'},
          ],
        },
      }),
    ]);

    MetricsService.setHttpClient(metricsClient);
    TaskService.setHttpClient(taskClient);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-refresh-1',
              'task': 'Refresh this task',
              'status': 'running',
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('running'), findsOneWidget);

    await tester.tap(find.byTooltip('Refresh task'));
    await tester.pumpAndSettle();

    expect(taskClient.requests, hasLength(1));
    expect(taskClient.requests.single.method, 'GET');
    expect(
      taskClient.requests.single.url.path,
      '/api/v1/task/request-refresh-1',
    );
    expect(find.text('completed'), findsOneWidget);
    expect(find.textContaining('refreshed.dart'), findsOneWidget);
    expect(find.text('Cancel'), findsNothing);
  });

  testWidgets('refresh disables cancellation until the status response arrives',
      (tester) async {
    final metricsClient = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'metrics': {
          'total_requests': 1,
          'completed_requests': 0,
          'failed_requests': 0,
          'cancelled_requests': 0,
          'queued_requests': 0,
          'running_requests': 1,
          'average_duration_seconds': 0.5,
        },
      }),
    ]);
    final taskClient = _BlockingHttpClient(
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-refresh-race-1',
          'task': 'Refresh race',
          'status': 'running',
          'actions': [],
        },
      }),
    );

    MetricsService.setHttpClient(metricsClient);
    TaskService.setHttpClient(taskClient);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-refresh-race-1',
              'task': 'Refresh race',
              'status': 'running',
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('Refresh task'));
    await tester.pump();

    expect(find.text('Cancel'), findsNothing);
    expect(taskClient.requests, hasLength(1));

    taskClient.release.complete();
    await tester.pumpAndSettle();

    expect(find.text('running'), findsOneWidget);
    expect(find.text('Cancel'), findsOneWidget);
  });

  testWidgets('stale refresh response cannot replace a newly selected task',
      (tester) async {
    final metricsClient = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'metrics': {
          'total_requests': 2,
          'completed_requests': 0,
          'failed_requests': 0,
          'cancelled_requests': 0,
          'queued_requests': 1,
          'running_requests': 1,
          'average_duration_seconds': 0.5,
        },
      }),
    ]);
    final taskClient = _BlockingHttpClient(
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-stale-refresh',
          'task': 'Stale refresh response',
          'status': 'completed',
          'actions': [],
        },
      }),
    );

    MetricsService.setHttpClient(metricsClient);
    TaskService.setHttpClient(taskClient);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-original',
              'task': 'Original task',
              'status': 'running',
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('Refresh task'));
    await tester.pump();
    expect(taskClient.requests, hasLength(1));

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-new-selection',
              'task': 'Newly selected task',
              'status': 'queued',
              'actions': [],
            },
          ),
        ),
      ),
    );
    await tester.pump();

    expect(find.text('Newly selected task'), findsOneWidget);
    expect(find.text('queued'), findsOneWidget);

    taskClient.release.complete();
    await tester.pumpAndSettle();

    expect(find.text('Newly selected task'), findsOneWidget);
    expect(find.text('queued'), findsOneWidget);
    expect(find.text('Stale refresh response'), findsNothing);
    expect(find.text('completed'), findsNothing);
  });

  testWidgets('cancels a running task through the existing Task API contract',
      (tester) async {
    final metricsClient = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'metrics': {
          'total_requests': 3,
          'completed_requests': 1,
          'failed_requests': 0,
          'cancelled_requests': 1,
          'queued_requests': 0,
          'running_requests': 1,
          'average_duration_seconds': 1.0,
        },
      }),
    ]);
    final taskClient = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-cancel-1',
          'status': 'cancelled',
        },
      }),
    ]);

    MetricsService.setHttpClient(metricsClient);
    TaskService.setHttpClient(taskClient);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-cancel-1',
              'task': 'Cancel this task',
              'status': 'running',
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.byTooltip('Cancel'), findsNothing);
    expect(find.text('Cancel'), findsOneWidget);

    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();

    expect(taskClient.requests, hasLength(1));
    expect(taskClient.requests.single.method, 'POST');
    expect(
      taskClient.requests.single.url.path,
      '/api/v1/task/request-cancel-1/cancel',
    );
    expect(find.text('cancelled'), findsOneWidget);
    expect(find.text('Cancel'), findsNothing);
  });

  testWidgets('renders metrics unavailable when metrics request fails', (tester) async {
    final client = _FakeHttpClient([
      http.Response('not-json', 500),
    ]);

    MetricsService.setHttpClient(client);

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-detail-2',
              'task': 'Failed execution',
              'status': 'failed',
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('Failed execution'), findsOneWidget);
    expect(find.text('failed'), findsOneWidget);
    expect(find.text('Metrics unavailable'), findsOneWidget);
    expect(find.text('No actions'), findsOneWidget);
  });

  testWidgets(
    'execution viewer history navigation loads exact task detail',
    (tester) async {
      final metricsClient = _FakeHttpClient([
        _jsonResponse({
          'success': true,
          'metrics': {
            'total_requests': 4,
            'completed_requests': 3,
            'failed_requests': 1,
            'cancelled_requests': 0,
            'queued_requests': 0,
            'running_requests': 0,
            'average_duration_seconds': 1.5,
          },
        }),
      ]);
      final taskClient = _FakeHttpClient([
        _jsonResponse({
          'success': true,
          'tasks': [
            {
              'id': 'request-viewer-history-1',
              'task': 'Historical viewer task',
              'status': 'completed',
              'message': 'History entry',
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
            'id': 'request-viewer-history-1',
            'task': 'Historical viewer task',
            'status': 'completed',
            'message': 'Detailed completion',
            'actions': [
              {'type': 'write_file', 'path': 'lib/example.dart'},
            ],
          },
        }),
      ]);

      MetricsService.setHttpClient(metricsClient);
      TaskService.setHttpClient(taskClient);

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: TaskExecutionViewer(
              execution: {
                'id': 'request-current',
                'task': 'Current task',
                'status': 'running',
                'actions': [],
              },
            ),
          ),
        ),
      );

      await tester.pumpAndSettle();

      await tester.tap(find.byTooltip('Task history'));
      await tester.pumpAndSettle();

      expect(find.text('Task History'), findsOneWidget);
      expect(find.text('Historical viewer task'), findsOneWidget);

      await tester.tap(find.text('Historical viewer task'));
      await tester.pumpAndSettle();

      expect(find.text('TASK EXECUTION'), findsOneWidget);
      expect(find.text('Historical viewer task'), findsOneWidget);
      expect(find.text('completed'), findsOneWidget);
      expect(find.textContaining('write_file'), findsOneWidget);
      expect(taskClient.requests, hasLength(2));
      expect(taskClient.requests[0].url.path, '/api/v1/task');
      expect(
        taskClient.requests[1].url.path,
        '/api/v1/task/request-viewer-history-1',
      );
      expect(metricsClient.requests, hasLength(1));
      expect(metricsClient.requests.single.url.path, '/api/v1/metrics/requests');
    },
  );

  testWidgets('renders response-only result nested under the task lifecycle envelope',
      (tester) async {
    MetricsService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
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
    ]));

    const finalAnswer = 'دستور کیک از پاسخ Provider باید در MYAGENT نمایش داده شود.';
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: TaskExecutionViewer(
            execution: {
              'id': 'request-root-response-envelope',
              'task': 'دستور کیک',
              'status': 'completed',
              // Mirrors GET /api/v1/task/{id}: request status is at the
              // root and its stored ExecutionEngine result is under response.
              'response': {
                'success': true,
                'status': 'response_completed',
                'provider': 'chatgpt',
                'response': {
                  'success': true,
                  'provider': 'chatgpt',
                  'request_id': 'request-root-response-envelope',
                  'interaction_kind': 'chat',
                  'result': finalAnswer,
                },
              },
              'actions': [],
            },
          ),
        ),
      ),
    );

    await tester.pumpAndSettle();

    expect(find.text('Result'), findsOneWidget);
    expect(find.text(finalAnswer), findsOneWidget);
    expect(find.textContaining('schema_version'), findsNothing);
  });
}

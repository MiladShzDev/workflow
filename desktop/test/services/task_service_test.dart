import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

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

Map<String, dynamic> _requestJson(http.BaseRequest request) {
  expect(request, isA<http.Request>());
  return jsonDecode((request as http.Request).body) as Map<String, dynamic>;
}

void main() {
  test('terminal diagnostics expose nested execution verification failure', () {
    final summary = TaskService.terminalDiagnosticSummary({
      'message': 'Task execution failed',
      'data': {
        'status': 'failed',
        'execution': {
          'success': false,
          'reason':
              'Workspace file content was checked through read-back, but Desktop UI visibility requires independent Desktop evidence.',
          'actions': [
            {'name': 'create_directory', 'success': true},
            {'name': 'create_file', 'success': true},
            {'name': 'read_file', 'success': true},
          ],
          'verification': {
            'file_content': {
              'Batch25Acceptance/README.md': {
                'success': true,
                'read_back': true,
                'exact_match': true,
              },
              'Batch25Acceptance/acceptance.txt': {
                'success': true,
                'read_back': true,
                'exact_match': true,
              },
            },
            'workspace_ui_visibility': {
              'status': 'not_verified',
              'paths': [
                'Batch25Acceptance/README.md',
                'Batch25Acceptance/acceptance.txt',
              ],
              'evidence': null,
            },
          },
        },
        'context': {
          'tasks': [
            {
              'id': 'workspace-artifacts',
              'status': 'failed',
              'reason': 'verification pending',
            },
          ],
        },
      },
    });

    expect(summary, contains('message="Task execution failed"'));
    expect(summary, contains('reason="Workspace file content was checked'));
    expect(summary, contains('execution_status="failed"'));
    expect(summary, contains('verification_status="not_verified"'));
    expect(summary, contains('verification_reason="Workspace file content was checked'));
    expect(summary, contains('workspace-artifacts:failed:verification pending'));
  });
  test('terminal diagnostics identify task source and expose schema', () {
    final summary = TaskService.terminalDiagnosticSummary({
      'message': 'Task completed successfully',
      'data': {
        'status': 'completed',
        'execution': {
          'status': 'completed',
          'verification_status': 'verified',
          'tasks': [
            {'status': 'failed'},
            {'task_id': 'private-id', 'status': 'failed', 'last_error': 'private error'},
          ],
        },
        'context': {
          'tasks': [
            {'id': 'context-task', 'status': 'failed'},
          ],
        },
      },
    });

    expect(summary, contains('task_source="execution.tasks"'));
    expect(summary, contains('execution_task_count="2"'));
    expect(summary, contains('context_task_count="1"'));
    expect(summary, contains('task_shape="{keys=status,status=failed,has_id=false,has_error=false};'));
    expect(summary, contains('has_id=true,has_error=true'));
  });

  test('terminal diagnostics use context tasks when execution tasks are absent', () {
    final summary = TaskService.terminalDiagnosticSummary({
      'data': {
        'status': 'failed',
        'context': {
          'tasks': [
            {'id': 'workspace-artifacts', 'status': 'failed', 'reason': 'verification pending'},
          ],
        },
      },
    });

    expect(summary, contains('task_source="context.tasks"'));
    expect(summary, contains('execution_task_count="-"'));
    expect(summary, contains('context_task_count="1"'));
    expect(summary, contains('workspace-artifacts:failed:verification pending'));
  });

  tearDown(TaskService.resetHttpClient);

  test('rejected task never enters polling lifecycle', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': false,
        'id': 'rejected-id',
        'status': 'failed',
        'message': 'Task could not be queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('queue saturation');

    expect(result?['success'], false);
    expect(result?['status'], 'failed');
    expect(client.requests, hasLength(1));
  });

  test('accepted task polls status until completion', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'id': 'request-1',
        'status': 'queued',
      }),
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-1',
          'status': 'completed',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('complete task');

    expect(result?['id'], 'request-1');
    expect(result?['status'], 'completed');
    expect(client.requests, hasLength(2));
  });

  test('accepted task without request id is rejected at queue boundary', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'status': 'queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('missing id');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('queueTask rejects response with missing success field', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'id': 'request-1',
        'status': 'queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask('missing success');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('queueTask rejects accepted response with blank request id', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'id': '   ',
        'status': 'queued',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask('blank id');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('malformed submit payload does not enter polling lifecycle', () async {
    final client = _FakeHttpClient([
      http.Response('[]', 200, headers: {'content-type': 'application/json'}),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask('malformed');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('queueTask sends selected provider names', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': true, 'id': 'request-1', 'status': 'queued'}),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.queueTask(
      'run with providers',
      providerNames: ['provider-a', 'provider-b'],
    );

    expect(result?['success'], true);
    expect(client.requests, hasLength(1));
    expect(_requestJson(client.requests.single), {
      'task': 'run with providers',
      'provider_names': ['provider-a', 'provider-b'],
    });
  });

  test('queueTask keeps legacy payload when providers are omitted', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': true, 'id': 'request-1', 'status': 'queued'}),
    ]);
    TaskService.setHttpClient(client);

    await TaskService.queueTask('legacy task');

    expect(_requestJson(client.requests.single), {'task': 'legacy task'});
  });

  test('createTask sends selected provider names', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': false,
        'status': 'invalid_request',
        'message': 'provider unavailable',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.createTask(
      'provider constrained task',
      providerNames: ['provider-a'],
    );

    expect(result?['success'], false);
    expect(client.requests, hasLength(1));
    expect(_requestJson(client.requests.single), {
      'task': 'provider constrained task',
      'provider_names': ['provider-a'],
    });
  });

  test('status success false fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': false,
        'message': 'Request not found',
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('missing-request');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('malformed status payload does not produce false completion', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': [],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskStatus('request-1');

    expect(result, isNull);
    expect(client.requests, hasLength(1));
  });

  test('history rejects invalid limit before sending request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(limit: 0);

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'limit must be at least 1');
    expect(result.limit, 0);
    expect(client.requests, isEmpty);
  });

  test('history rejects negative offset before sending request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(offset: -1);

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'offset must be non-negative');
    expect(result.offset, -1);
    expect(client.requests, isEmpty);
  });

  test('history rejects unknown status before sending request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(status: 'unknown');

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Unknown request status: unknown');
    expect(client.requests, isEmpty);
  });

  test('history rejects blank status before sending request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(status: '   ');

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Unknown request status:    ');
    expect(client.requests, isEmpty);
  });

  test('history success with non-list tasks fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': {},
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Invalid history tasks payload');
    expect(client.requests, hasLength(1));
  });

  test('history success with non-map task entry fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': [
          'not-a-task',
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Invalid history tasks payload');
    expect(client.requests, hasLength(1));
  });

  test('history success with blank task id fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': [
          {
            'id': '   ',
            'task': 'historical task',
            'status': 'completed',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Invalid history tasks payload');
    expect(client.requests, hasLength(1));
  });

  test('history success with unknown task status fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': [
          {
            'id': 'request-11',
            'task': 'historical task',
            'status': 'unknown',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Invalid history tasks payload');
    expect(client.requests, hasLength(1));
  });

  test('history success with non-string task prompt fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 0,
        'limit': 10,
        'tasks': [
          {
            'id': 'request-11',
            'task': 123,
            'status': 'completed',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Invalid history tasks payload');
    expect(client.requests, hasLength(1));
  });

  test('history success with malformed pagination fails closed', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': '1',
        'offset': 0,
        'limit': 10,
        'tasks': [],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory();

    expect(result.success, false);
    expect(result.tasks, isEmpty);
    expect(result.error, 'Invalid history pagination payload');
    expect(client.requests, hasLength(1));
  });

  test('valid history preserves backend pagination and task maps', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'count': 1,
        'offset': 10,
        'limit': 10,
        'tasks': [
          {
            'id': 'request-11',
            'task': 'historical task',
            'status': 'completed',
          },
        ],
      }),
    ]);
    TaskService.setHttpClient(client);

    final result = await TaskService.getTaskHistory(
      limit: 10,
      offset: 10,
    );

    expect(result.success, true);
    expect(result.count, 1);
    expect(result.offset, 10);
    expect(result.limit, 10);
    expect(result.tasks, hasLength(1));
    expect(result.tasks.single['id'], 'request-11');
    expect(result.tasks.single['status'], 'completed');
    expect(client.requests, hasLength(1));
  });

  test('terminal admission outcomes stop polling without timeout', () async {
    final terminalStatuses = [
      'intelligence_proposed',
      'clarify',
      'rejected',
    ];
    final client = _FakeHttpClient([
      for (final status in terminalStatuses)
        _jsonResponse({
          'success': true,
          'request': {
            'id': 'request-1',
            'status': status,
          },
        }),
    ]);
    TaskService.setHttpClient(client);

    for (final expectedStatus in terminalStatuses) {
      final result = await TaskService.waitForCompletion('request-1');
      expect(result['status'], expectedStatus);
    }

    expect(client.requests, hasLength(terminalStatuses));
  });
}

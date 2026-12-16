import 'dart:convert';

import 'package:flutter/foundation.dart';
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
  tearDown(TaskService.resetHttpClient);

  test('task prompt is not written to debug logs', () async {
    const secretPrompt = 'private prompt must not appear in logs';
    final logs = <String>[];
    final previousDebugPrint = debugPrint;
    debugPrint = (String? message, {int? wrapWidth}) {
      if (message != null) logs.add(message);
    };
    TaskService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
        'success': false,
        'status': 'invalid_request',
        'message': secretPrompt,
      }),
    ]));

    try {
      await TaskService.createTask(secretPrompt);
      expect(logs.join('\\n'), isNot(contains(secretPrompt)));
      expect(logs, contains('TASK SEND: prompt_length=${secretPrompt.length}'));
      expect(logs, contains('TASK QUEUE: prompt_length=${secretPrompt.length}'));
    } finally {
      debugPrint = previousDebugPrint;
    }
  });

  test('task response payloads are not written to debug logs', () async {
    const secretPrompt = 'sensitive echoed task content';
    final logs = <String>[];
    final previousDebugPrint = debugPrint;
    debugPrint = (String? message, {int? wrapWidth}) {
      if (message != null) logs.add(message);
    };
    TaskService.setHttpClient(_FakeHttpClient([
      _jsonResponse({
        'success': true,
        'id': 'request-echo',
        'status': 'queued',
        'task': secretPrompt,
      }),
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-echo',
          'status': 'completed',
          'task': secretPrompt,
        },
      }),
    ]));

    try {
      await TaskService.createTask(secretPrompt);
      expect(logs.join('\n'), isNot(contains(secretPrompt)));
      expect(logs, contains('TASK QUEUED: success=true status=queued'));
    } finally {
      debugPrint = previousDebugPrint;
    }
  });

  test('terminal status contract excludes created and running states', () {
    expect(TaskService.isTerminalStatus('created'), false);
    expect(TaskService.isTerminalStatus('queued'), false);
    expect(TaskService.isTerminalStatus('running'), false);
    expect(TaskService.isTerminalStatus('completed'), true);
    expect(TaskService.isTerminalStatus('failed'), true);
    expect(TaskService.isTerminalStatus('cancelled'), true);
    expect(TaskService.isTerminalStatus('planning_review_required'), true);
    expect(TaskService.isTerminalStatus(null), false);
  });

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

  test('cancels the exact request only when backend confirms its cancelled state', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {'id': 'local-request-1', 'status': 'cancelled'},
      }),
      _jsonResponse({
        'success': true,
        'request': {'id': 'other-request', 'status': 'cancelled'},
      }),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('local-request-1'), isTrue);
    expect(await TaskService.cancelTask('local-request-1'), isFalse);
    expect(client.requests, hasLength(2));
    expect(client.requests.first.method, 'POST');
    expect(client.requests.first.url.path, '/api/v1/task/local-request-1/cancel');
  });

  test('retries only a bounded not-found race while registering a local request', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': false, 'status': 'not_found'}),
      _jsonResponse({
        'success': true,
        'request': {'id': 'local-request-2', 'status': 'cancelled'},
      }),
    ]);
    TaskService.setHttpClient(client);

    expect(await TaskService.cancelTask('local-request-2'), isTrue);
    expect(client.requests, hasLength(2));
  });

  test('cancelled polling stops scheduling additional status requests', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-cancel',
          'status': 'running',
        },
      }),
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'request-cancel',
          'status': 'running',
        },
      }),
    ]);
    TaskService.setHttpClient(client);
    final cancellation = TaskPollingCancellation();

    final pending = TaskService.waitForCompletion(
      'request-cancel',
      initial: {'id': 'request-cancel', 'status': 'queued'},
      cancellation: cancellation,
    );
    await Future<void>.delayed(const Duration(milliseconds: 20));
    cancellation.cancel();

    final result = await pending;
    expect(result['status'], 'cancelled');
    expect(result['message'], contains('cancellation was confirmed'));
    expect(client.requests, hasLength(1));
  });

  test('pre-cancelled polling does not send a status request', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);
    final cancellation = TaskPollingCancellation()..cancel();

    final result = await TaskService.waitForCompletion(
      'request-cancel',
      cancellation: cancellation,
    );

    expect(result['status'], 'cancelled');
    expect(client.requests, isEmpty);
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
      'computer_use_enabled': false,
      'provider_names': ['provider-a', 'provider-b'],
    });
  });

  test('queueTask keeps legacy payload when providers are omitted', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': true, 'id': 'request-1', 'status': 'queued'}),
    ]);
    TaskService.setHttpClient(client);

    await TaskService.queueTask('legacy task');

    expect(_requestJson(client.requests.single), {
      'task': 'legacy task',
      'computer_use_enabled': false,
    });
  });

  test('queueTask sends enabled computer use intent', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': true, 'id': 'request-cu', 'status': 'queued'}),
    ]);
    TaskService.setHttpClient(client);

    await TaskService.queueTask(
      'inspect the screen',
      providerNames: ['provider-a'],
      computerUseEnabled: true,
    );

    expect(_requestJson(client.requests.single), {
      'task': 'inspect the screen',
      'provider_names': ['provider-a'],
      'computer_use_enabled': true,
    });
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
      'computer_use_enabled': false,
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

  test('status lookup confirms the exact terminal request identity', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'local-request-terminal',
          'status': 'failed',
        },
      }),
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'different-request',
          'status': 'failed',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final terminal = await TaskService.getTaskStatus('local-request-terminal');
    final mismatched = await TaskService.getTaskStatus(
      'local-request-terminal',
    );

    expect(terminal?['id'], 'local-request-terminal');
    expect(TaskService.isTerminalStatus(terminal?['status']?.toString()), isTrue);
    expect(mismatched, isNull);
    expect(client.requests, hasLength(2));
  });

  test('approval-waiting Computer Use status remains pollable and non-terminal', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'request': {
          'id': 'computer-use-request',
          'status': 'awaiting_computer_use',
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final status = await TaskService.getTaskStatus('computer-use-request');

    expect(status?['status'], 'awaiting_computer_use');
    expect(
      TaskService.isTerminalStatus(status?['status']?.toString()),
      isFalse,
    );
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
  test('deletes a conversation through the conversation API', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': true, 'status': 'deleted'}),
    ]);
    TaskService.setHttpClient(client);

    final deleted = await TaskService.deleteConversation('conversation-123');

    expect(deleted, true);
    expect(client.requests, hasLength(1));
    expect(client.requests.single.method, 'DELETE');
    expect(
      client.requests.single.url.path,
      '/api/v1/conversations/conversation-123',
    );
  });

  test('rejects an empty conversation id without network access', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);

    final deleted = await TaskService.deleteConversation('  ');

    expect(deleted, false);
    expect(client.requests, isEmpty);
  });

  test('reports conversation deletion failure when the API rejects it', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': false, 'status': 'not_found'}),
    ]);
    TaskService.setHttpClient(client);

    final deleted = await TaskService.deleteConversation('missing-conversation');

    expect(deleted, false);
    expect(client.requests.single.method, 'DELETE');
  });

  test('persists a local inference message to the active conversation', () async {
    final client = _FakeHttpClient([_jsonResponse({'success': true, 'conversation': {'conversation_id': 'conversation-local-1', 'appended_message': {'message_id': 'message-1'}}})]);
    TaskService.setHttpClient(client);
    final saved = await TaskService.appendConversationMessage('conversation-local-1', role: 'assistant', content: 'Local response');
    expect(saved, true);
    expect(client.requests, hasLength(1));
    expect(client.requests.single.method, 'POST');
    expect(client.requests.single.url.path, '/api/v1/conversations/conversation-local-1/messages');
    final request = client.requests.single as http.Request;
    final payload = jsonDecode(request.body) as Map<String, dynamic>;
    expect(payload['role'], 'assistant');
    expect(payload['content'], 'Local response');
  });

  test('returns the persisted message id when appending a conversation message', () async {
    final client = _FakeHttpClient([
      _jsonResponse({
        'success': true,
        'conversation': {
          'conversation_id': 'conversation-local-1',
          'appended_message': {
            'message_id': 'message-1',
            'role': 'user',
            'content': 'Question',
          },
        },
      }),
    ]);
    TaskService.setHttpClient(client);

    final saved = await TaskService.appendConversationMessageWithResult(
      'conversation-local-1',
      role: 'user',
      content: 'Question',
      requestId: 'request-1',
    );

    expect(saved?['message_id'], 'message-1');
    expect(client.requests.single.method, 'POST');
  });

  test('truncates a conversation from the selected message before regeneration', () async {
    final client = _FakeHttpClient([
      _jsonResponse({'success': true, 'conversation': {'conversation_id': 'conversation-local-1'}}),
    ]);
    TaskService.setHttpClient(client);

    final truncated = await TaskService.truncateConversationFromMessage(
      'conversation-local-1',
      'message-1',
    );

    expect(truncated, true);
    expect(client.requests.single.method, 'POST');
    expect(
      client.requests.single.url.path,
      '/api/v1/conversations/conversation-local-1/messages/message-1/truncate',
    );
  });

  test('rejects empty local conversation messages before network access', () async {
    final client = _FakeHttpClient([]);
    TaskService.setHttpClient(client);
    final saved = await TaskService.appendConversationMessage('conversation-local-1', role: 'assistant', content: '  ');
    expect(saved, false);
    expect(client.requests, isEmpty);
  });
}

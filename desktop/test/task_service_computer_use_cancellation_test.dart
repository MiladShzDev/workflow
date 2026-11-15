import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import '../lib/services/task_service.dart';

void main() {
  tearDown(TaskService.resetHttpClient);

  test('returns cancelled when Backend confirms the exact Request cancellation', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/task/request-1/cancel');
      return http.Response(
        jsonEncode({
          'success': true,
          'request': {'id': 'request-1', 'status': 'cancelled'},
        }),
        200,
      );
    });
    TaskService.setHttpClient(client);

    final result = await TaskService.cancelTaskAndResolve('request-1');

    expect(result, TaskCancellationResolution.cancelled);
  });

  test('resolves a cancellation race only after exact Request is terminal', () async {
    final methods = <String>[];
    final client = MockClient((request) async {
      methods.add(request.method);
      if (request.method == 'POST') {
        return http.Response(
          jsonEncode({'success': false, 'status': 'conflict'}),
          409,
        );
      }
      expect(request.url.path, '/api/v1/task/request-1');
      return http.Response(
        jsonEncode({
          'success': true,
          'request': {'id': 'request-1', 'status': 'completed'},
        }),
        200,
      );
    });
    TaskService.setHttpClient(client);

    final result = await TaskService.cancelTaskAndResolve('request-1');

    expect(result, TaskCancellationResolution.alreadyTerminal);
    expect(methods, ['POST', 'GET']);
  });

  test('preserves unresolved state when cancellation fails and Request is live', () async {
    final client = MockClient((request) async {
      if (request.method == 'POST') {
        return http.Response(
          jsonEncode({'success': false, 'status': 'conflict'}),
          409,
        );
      }
      return http.Response(
        jsonEncode({
          'success': true,
          'request': {'id': 'request-1', 'status': 'running'},
        }),
        200,
      );
    });
    TaskService.setHttpClient(client);

    final result = await TaskService.cancelTaskAndResolve('request-1');

    expect(result, TaskCancellationResolution.unresolved);
  });

  test('preserves unresolved state when terminal status cannot be verified', () async {
    final client = MockClient((request) async {
      if (request.method == 'POST') {
        return http.Response('conflict', 409);
      }
      return http.Response(
        jsonEncode({
          'success': true,
          'request': {'id': 'another-request', 'status': 'completed'},
        }),
        200,
      );
    });
    TaskService.setHttpClient(client);

    final result = await TaskService.cancelTaskAndResolve('request-1');

    expect(result, TaskCancellationResolution.unresolved);
  });

  test('rejects a blank Request ID without making a request', () async {
    final client = MockClient((_) async {
      fail('No request should be sent for a blank Request ID.');
    });
    TaskService.setHttpClient(client);

    final result = await TaskService.cancelTaskAndResolve(' ');

    expect(result, TaskCancellationResolution.unresolved);
  });
}

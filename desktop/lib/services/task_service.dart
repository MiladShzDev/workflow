import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

class TaskHistoryResult {
  final bool success;
  final List<Map<String, dynamic>> tasks;
  final String? error;
  final int count;
  final int offset;
  final int limit;

  const TaskHistoryResult({
    required this.success,
    required this.tasks,
    this.error,
    this.count = 0,
    this.offset = 0,
    this.limit = 0,
  });
}

class TaskService {
  static const String baseUrl = 'http://127.0.0.1:8765';
  static const Duration requestTimeout = Duration(seconds: 10);
  static const Duration pollInterval = Duration(milliseconds: 500);
  static const Duration pollTimeout = Duration(minutes: 3);

  static http.Client _client = http.Client();

  @visibleForTesting
  static void setHttpClient(http.Client client) {
    _client.close();
    _client = client;
  }

  @visibleForTesting
  static void resetHttpClient() {
    _client.close();
    _client = http.Client();
  }

  static Future<Map<String, dynamic>?> createTask(
    String task, {
    List<String>? providerNames,
  }) async {
    debugPrint('TASK SEND: $task');

    try {
      final payload = <String, dynamic>{'task': task};
      if (providerNames != null) {
        payload['provider_names'] = providerNames;
      }

      final response = await _client
          .post(
            Uri.parse('$baseUrl/api/v1/task'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(payload),
          )
          .timeout(requestTimeout);

      debugPrint('TASK HTTP STATUS: ${response.statusCode}');

      if (response.statusCode != 200) {
        debugPrint('TASK ERROR: HTTP ${response.statusCode}');
        return null;
      }

      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        debugPrint('TASK ERROR: Invalid response payload');
        return null;
      }

      final queued = decoded;
      debugPrint('TASK QUEUED: $queued');

      if (queued['success'] != true) {
        debugPrint('TASK REJECTED: ${queued['message'] ?? 'Unknown error'}');
        return queued;
      }

      final requestId = queued['id']?.toString();
      if (requestId == null || requestId.isEmpty) {
        debugPrint('TASK ERROR: Accepted task has no request id');
        return queued;
      }

      return await waitForCompletion(requestId, initial: queued);
    } catch (error) {
      debugPrint('TASK REQUEST ERROR: $error');
      return null;
    }
  }

  static Future<Map<String, dynamic>?> queueTask(
    String task, {
    List<String>? providerNames,
  }) async {
    debugPrint('TASK QUEUE: $task');

    try {
      final payload = <String, dynamic>{'task': task};
      if (providerNames != null) {
        payload['provider_names'] = providerNames;
      }

      final response = await _client
          .post(
            Uri.parse('$baseUrl/api/v1/task'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(payload),
          )
          .timeout(requestTimeout);

      if (response.statusCode != 200) {
        debugPrint('TASK QUEUE ERROR: HTTP ${response.statusCode}');
        return null;
      }

      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        debugPrint('TASK QUEUE ERROR: Invalid response payload');
        return null;
      }

      return decoded;
    } catch (error) {
      debugPrint('TASK QUEUE REQUEST ERROR: $error');
      return null;
    }
  }

  static Future<bool> cancelTask(String requestId) async {
    try {
      final response = await _client
          .post(
            Uri.parse('$baseUrl/api/v1/task/$requestId/cancel'),
          )
          .timeout(requestTimeout);

      if (response.statusCode != 200) {
        debugPrint('TASK CANCEL ERROR: HTTP ${response.statusCode}');
        return false;
      }

      final payload = jsonDecode(response.body);
      return payload is Map<String, dynamic> && payload['success'] == true;
    } catch (error) {
      debugPrint('TASK CANCEL REQUEST ERROR: $error');
      return false;
    }
  }

  static Future<Map<String, dynamic>> waitForCompletion(
    String requestId, {
    Map<String, dynamic>? initial,
  }) async {
    final deadline = DateTime.now().add(pollTimeout);

    var last = initial ?? <String, dynamic>{
      'id': requestId,
      'status': 'queued',
    };

    while (DateTime.now().isBefore(deadline)) {
      final status = await getTaskStatus(requestId);

      if (status != null) {
        last = status;
        final state = status['status']?.toString();
        if (state == 'completed' ||
            state == 'failed' ||
            state == 'cancelled') {
          return status;
        }
      }

      await Future<void>.delayed(pollInterval);
    }

    return {
      ...last,
      'status': 'failed',
      'message': 'Task polling timeout',
    };
  }

  static Future<Map<String, dynamic>?> getTaskStatus(
    String requestId,
  ) async {
    try {
      final response = await _client
          .get(Uri.parse('$baseUrl/api/v1/task/$requestId'))
          .timeout(requestTimeout);

      if (response.statusCode != 200) {
        return null;
      }

      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        return null;
      }

      if (decoded['success'] != true) {
        return null;
      }

      final request = decoded['request'];
      if (request is! Map<String, dynamic>) {
        return null;
      }

      final returnedRequestId = request['id']?.toString();
      if (returnedRequestId != requestId) {
        return null;
      }

      return request;
    } catch (_) {
      return null;
    }
  }

  static Future<List<Map<String, dynamic>>> getTasks({
    String? status,
    int limit = 10,
    int offset = 0,
  }) async {
    final result = await getTaskHistory(
      status: status,
      limit: limit,
      offset: offset,
    );
    return result.tasks;
  }

  static Future<TaskHistoryResult> getTaskHistory({
    String? status,
    int limit = 10,
    int offset = 0,
  }) async {
    final queryParameters = <String, String>{
      'limit': limit.toString(),
      'offset': offset.toString(),
    };

    if (status != null && status.isNotEmpty) {
      queryParameters['status'] = status;
    }

    final uri = Uri.parse('$baseUrl/api/v1/task').replace(
      queryParameters: queryParameters,
    );

    try {
      final response = await _client
          .get(uri)
          .timeout(const Duration(seconds: 5));

      if (response.statusCode != 200) {
        return TaskHistoryResult(
          success: false,
          tasks: const [],
          error: 'History request failed (HTTP ${response.statusCode})',
          offset: offset,
          limit: limit,
        );
      }

      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final rawTasks = data['tasks'];
      final tasks = rawTasks is List
          ? rawTasks.whereType<Map<String, dynamic>>().toList()
          : <Map<String, dynamic>>[];

      return TaskHistoryResult(
        success: data['success'] == true,
        tasks: tasks,
        error: data['success'] == true
            ? null
            : data['message']?.toString() ?? 'History request failed',
        count: data['count'] is int ? data['count'] as int : tasks.length,
        offset: data['offset'] is int ? data['offset'] as int : offset,
        limit: data['limit'] is int ? data['limit'] as int : limit,
      );
    } catch (error) {
      debugPrint('TASK HISTORY REQUEST ERROR: $error');
      return TaskHistoryResult(
        success: false,
        tasks: const [],
        error: 'Unable to load task history',
        offset: offset,
        limit: limit,
      );
    }
  }
}

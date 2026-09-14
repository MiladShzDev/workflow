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

  static const Set<String> _historyStatuses = <String>{
    'created',
    'queued',
    'running',
    'completed',
    'failed',
    'cancelled',
  };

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

    final queued = await queueTask(
      task,
      providerNames: providerNames,
    );

    if (queued == null) {
      return null;
    }

    debugPrint('TASK QUEUED: $queued');

    if (queued['success'] != true) {
      debugPrint('TASK REJECTED: ${queued['message'] ?? 'Unknown error'}');
      return queued;
    }

    final requestId = queued['id'];
    if (requestId is! String || requestId.trim().isEmpty) {
      debugPrint('TASK ERROR: Accepted task has no valid request id');
      return queued;
    }

    return await waitForCompletion(requestId, initial: queued);
  }

  static Future<Map<String, dynamic>?> queueTask(
    String task, {
    List<String>? providerNames,
  }) async {
    if (task.trim().isEmpty) {
      debugPrint('TASK QUEUE ERROR: task must be a non-empty string');
      return null;
    }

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

      final success = decoded['success'];
      if (success is! bool) {
        debugPrint('TASK QUEUE ERROR: Invalid success field');
        return null;
      }

      if (!success) {
        return decoded;
      }

      final requestId = decoded['id'];
      final status = decoded['status'];
      if (requestId is! String ||
          requestId.trim().isEmpty ||
          status is! String ||
          !_historyStatuses.contains(status)) {
        debugPrint('TASK QUEUE ERROR: Invalid accepted task contract');
        return null;
      }

      return decoded;
    } catch (error) {
      debugPrint('TASK QUEUE REQUEST ERROR: $error');
      return null;
    }
  }

  static Future<bool> cancelTask(String requestId) async {
    if (requestId.trim().isEmpty) {
      return false;
    }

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
      if (payload is! Map<String, dynamic> || payload['success'] != true) {
        return false;
      }

      final request = payload['request'];
      if (request is! Map<String, dynamic>) {
        return false;
      }

      final returnedRequestId = request['id'];
      final returnedStatus = request['status'];
      if (returnedRequestId is! String ||
          returnedRequestId != requestId ||
          returnedStatus is! String ||
          returnedStatus != 'cancelled') {
        return false;
      }

      return true;
    } catch (error) {
      debugPrint('TASK CANCEL REQUEST ERROR: $error');
      return false;
    }
  }

  static Future<Map<String, dynamic>> waitForCompletion(
    String requestId, {
    Map<String, dynamic>? initial,
  }) async {
    if (requestId.trim().isEmpty) {
      throw ArgumentError.value(requestId, 'requestId', 'must not be blank');
    }

    final deadline = DateTime.now().add(pollTimeout);

    var last = initial ?? <String, dynamic>{
      'id': requestId,
      'status': 'queued',
    };

    while (DateTime.now().isBefore(deadline)) {
      final status = await getTaskStatus(requestId);

      if (status != null) {
        last = status;
        final state = status['status'];
        if (state is String &&
            (state == 'completed' ||
                state == 'failed' ||
                state == 'cancelled')) {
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
    if (requestId.trim().isEmpty) {
      return null;
    }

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

      final returnedRequestId = request['id'];
      final returnedStatus = request['status'];
      if (returnedRequestId is! String ||
          returnedRequestId != requestId ||
          returnedStatus is! String ||
          !_historyStatuses.contains(returnedStatus)) {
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
    if (limit < 1) {
      return TaskHistoryResult(
        success: false,
        tasks: const [],
        error: 'limit must be at least 1',
        offset: offset,
        limit: limit,
      );
    }

    if (offset < 0) {
      return TaskHistoryResult(
        success: false,
        tasks: const [],
        error: 'offset must be non-negative',
        offset: offset,
        limit: limit,
      );
    }

    if (status != null && !_historyStatuses.contains(status)) {
      return TaskHistoryResult(
        success: false,
        tasks: const [],
        error: 'Unknown request status: $status',
        offset: offset,
        limit: limit,
      );
    }

    final queryParameters = <String, String>{
      'limit': limit.toString(),
      'offset': offset.toString(),
    };

    if (status != null) {
      queryParameters['status'] = status;
    }

    try {
      final uri = Uri.parse('$baseUrl/api/v1/task').replace(
        queryParameters: queryParameters,
      );
      final response = await _client.get(uri).timeout(requestTimeout);

      if (response.statusCode != 200) {
        return TaskHistoryResult(
          success: false,
          tasks: const [],
          error: 'History request failed (HTTP ${response.statusCode})',
          offset: offset,
          limit: limit,
        );
      }

      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic> || decoded['success'] != true) {
        return TaskHistoryResult(
          success: false,
          tasks: const [],
          error: decoded is Map<String, dynamic>
              ? decoded['message']?.toString()
              : 'Invalid response payload',
          offset: offset,
          limit: limit,
        );
      }

      final rawTasks = decoded['tasks'];
      final count = decoded['count'];
      final returnedOffset = decoded['offset'];
      final returnedLimit = decoded['limit'];

      if (count is! int ||
          count < 0 ||
          returnedOffset is! int ||
          returnedOffset != offset ||
          returnedLimit is! int ||
          returnedLimit != limit) {
        return TaskHistoryResult(
          success: false,
          tasks: const [],
          error: 'Invalid history pagination payload',
          offset: offset,
          limit: limit,
        );
      }

      if (rawTasks is! List) {
        return TaskHistoryResult(
          success: false,
          tasks: const [],
          error: 'Invalid history tasks payload',
          offset: offset,
          limit: limit,
        );
      }

      final tasks = <Map<String, dynamic>>[];
      for (final rawTask in rawTasks) {
        if (rawTask is! Map<String, dynamic>) {
          return TaskHistoryResult(
            success: false,
            tasks: const [],
            error: 'Invalid history tasks payload',
            offset: offset,
            limit: limit,
          );
        }

        final id = rawTask['id'];
        final task = rawTask['task'];
        final taskStatus = rawTask['status'];
        if (id is! String ||
            id.trim().isEmpty ||
            task is! String ||
            taskStatus is! String ||
            !_historyStatuses.contains(taskStatus)) {
          return TaskHistoryResult(
            success: false,
            tasks: const [],
            error: 'Invalid history tasks payload',
            offset: offset,
            limit: limit,
          );
        }

        tasks.add(rawTask);
      }

      return TaskHistoryResult(
        success: true,
        tasks: tasks,
        count: count,
        offset: returnedOffset,
        limit: returnedLimit,
      );
    } catch (error) {
      return TaskHistoryResult(
        success: false,
        tasks: const [],
        error: error.toString(),
        offset: offset,
        limit: limit,
      );
    }
  }
}

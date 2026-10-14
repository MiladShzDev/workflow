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
    'intelligence_proposed',
    'clarify',
    'rejected',
  };

  static const Set<String> _terminalStatuses = <String>{
    'completed',
    'failed',
    'cancelled',
    'intelligence_proposed',
    'clarify',
    'rejected',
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
      return null;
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

    if (providerNames != null &&
        (providerNames.isEmpty ||
            providerNames.any((providerName) => providerName.trim().isEmpty))) {
      debugPrint(
        'TASK QUEUE ERROR: providerNames must contain non-empty strings',
      );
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
          status != 'queued') {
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
    void Function(Map<String, dynamic> status)? onUpdate,
  }) async {
    if (requestId.trim().isEmpty) {
      throw ArgumentError.value(requestId, 'requestId', 'must not be blank');
    }

    final deadline = DateTime.now().add(pollTimeout);
    var pollCount = 0;

    var last = initial ?? <String, dynamic>{
      'id': requestId,
      'status': 'queued',
    };

    while (DateTime.now().isBefore(deadline)) {
      pollCount++;
      final status = await getTaskStatus(requestId);

      if (status != null) {
        last = status;
        onUpdate?.call(status);
        final state = status['status'];
        final terminal = state is String && _terminalStatuses.contains(state);
        debugPrint(
          'TASK POLL at=${DateTime.now().toIso8601String()} request_id=$requestId '
          'poll=$pollCount status=$state terminal=$terminal',
        );
        if (terminal) {
          debugPrint(
            'TASK TERMINAL DETAILS at=${DateTime.now().toIso8601String()} '
            'request=$requestId ${terminalDiagnosticSummary(status)}',
          );
          return status;
        }
      } else {
        debugPrint(
          'TASK POLL at=${DateTime.now().toIso8601String()} request_id=$requestId '
          'poll=$pollCount status=unavailable terminal=false',
        );
      }

      await Future<void>.delayed(pollInterval);
    }

    debugPrint(
      'TASK POLL timeout at=${DateTime.now().toIso8601String()} '
      'request_id=$requestId polls=$pollCount last_status=${last['status']}',
    );
    return <String, dynamic>{
      ...last,
      'status': 'failed',
      'message': 'Task polling timed out',
    };
  }

  @visibleForTesting
  static String terminalDiagnosticSummary(Map<String, dynamic> status) {
    String field(Object? value) {
      if (value is! String || value.trim().isEmpty) return '-';
      final normalized = value.replaceAll(RegExp(r'[\r\n\t]+'), ' ').trim();
      return normalized.length <= 180
          ? normalized
          : '${normalized.substring(0, 177)}...';
    }

    final data = status['data'] is Map<String, dynamic>
        ? status['data'] as Map<String, dynamic>
        : const <String, dynamic>{};
    final execution = data['execution'] is Map<String, dynamic>
        ? data['execution'] as Map<String, dynamic>
        : const <String, dynamic>{};
    final verification = execution['verification'] is Map<String, dynamic>
        ? execution['verification'] as Map<String, dynamic>
        : const <String, dynamic>{};
    final uiVisibility = verification['workspace_ui_visibility']
            is Map<String, dynamic>
        ? verification['workspace_ui_visibility'] as Map<String, dynamic>
        : const <String, dynamic>{};
    final fileContentChecks = verification['file_content'] is Map<String, dynamic>
        ? verification['file_content'] as Map<String, dynamic>
        : const <String, dynamic>{};
    final rawTasks = execution['tasks'];
    final context = data['context'] is Map<String, dynamic>
        ? data['context'] as Map<String, dynamic>
        : const <String, dynamic>{};
    final contextTasks = context['tasks'];
    final taskSource = rawTasks is List
        ? 'execution.tasks'
        : contextTasks is List
            ? 'context.tasks'
            : 'none';
    final taskList = rawTasks is List
        ? rawTasks
        : contextTasks is List
            ? contextTasks
            : const <dynamic>[];

    // Log schema/shape only: never include task prompts or arbitrary payload values.
    String taskShape(List<dynamic> tasks) => tasks
        .take(5)
        .map((task) {
          if (task is! Map) return 'non_map';
          final keys = task.keys.map((key) => '$key').toList()..sort();
          final rawId = task['task_id'] ?? task['id'];
          final rawError = task['last_error'] ?? task['reason'];
          final hasId = rawId is String && rawId.trim().isNotEmpty;
          final hasError = rawError is String && rawError.trim().isNotEmpty;
          return '{keys=${keys.join(',')},status=${field(task['status'])},'
              'has_id=$hasId,has_error=$hasError}';
        })
        .join(';');
    final failedTasks = taskList
        .whereType<Map<String, dynamic>>()
        .where((task) =>
            task['status'] == 'failed' ||
            (task['last_error'] is String &&
                (task['last_error'] as String).trim().isNotEmpty))
        .take(5)
        .map((task) =>
            '${field(task['task_id'] ?? task['id'])}:${field(task['status'])}:'
            '${field(task['last_error'] ?? task['reason'])}')
        .join(';');
    final failedActions = (execution['actions'] is List
            ? execution['actions'] as List
            : const <dynamic>[])
        .whereType<Map<String, dynamic>>()
        .where((action) => action['success'] == false)
        .take(5)
        .map((action) => field(action['name']))
        .where((name) => name != '-')
        .join(';');
    final verificationStatus = uiVisibility['status'] ??
        (fileContentChecks.isEmpty
            ? execution['verification_status']
            : fileContentChecks.values.every(
                (check) => check is Map<String, dynamic> && check['success'] == true)
                ? 'file_content_passed'
                : 'file_content_failed');

    return 'message="${field(status['message'])}" '
        'reason="${field(execution['reason'] ?? data['reason'] ?? data['error'] ?? data['verification_reason'])}" '
        'execution_status="${field(data['status'] ?? execution['status'])}" '
        'verification_status="${field(verificationStatus)}" '
        'verification_reason="${field(execution['reason'] ?? execution['verification_reason'])}" '
        'task_source="$taskSource" '
        'execution_task_count="${rawTasks is List ? rawTasks.length : '-'}" '
        'context_task_count="${contextTasks is List ? contextTasks.length : '-'}" '
        'task_shape="${taskShape(taskList)}" '
        'failed_tasks="${failedTasks.isNotEmpty ? failedTasks : failedActions.isNotEmpty ? failedActions : '-'}"';
  }

  static Future<Map<String, dynamic>?> getTaskStatus(String requestId) async {
    if (requestId.trim().isEmpty) {
      return null;
    }

    try {
      final response = await _client
          .get(
            Uri.parse('$baseUrl/api/v1/task/$requestId'),
          )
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
      if (returnedRequestId is! String || returnedRequestId != requestId) {
        debugPrint('TASK STATUS RESPONSE rejected reason=request_id_mismatch');
        return null;
      }
      if (returnedStatus is! String ||
          !_historyStatuses.contains(returnedStatus)) {
        debugPrint(
          'TASK STATUS RESPONSE rejected reason=unsupported_status status=$returnedStatus',
        );
        return null;
      }

      return request;
    } catch (error) {
      debugPrint('TASK STATUS REQUEST ERROR: $error');
      return null;
    }
  }

  static Future<TaskHistoryResult> getTaskHistory({
    int limit = 20,
    int offset = 0,
    String? status,
    bool includeArchived = false,
  }) async {
    if (limit < 1) {
      return TaskHistoryResult(
        success: false,
        tasks: const <Map<String, dynamic>>[],
        error: 'limit must be at least 1',
        limit: limit,
        offset: offset,
      );
    }

    if (offset < 0) {
      return TaskHistoryResult(
        success: false,
        tasks: const <Map<String, dynamic>>[],
        error: 'offset must be non-negative',
        limit: limit,
        offset: offset,
      );
    }

    if (status != null && !_historyStatuses.contains(status)) {
      return TaskHistoryResult(
        success: false,
        tasks: const <Map<String, dynamic>>[],
        error: 'Unknown request status: $status',
        limit: limit,
        offset: offset,
      );
    }

    try {
      final query = <String, String>{
        'limit': '$limit',
        'offset': '$offset',
        'include_archived': includeArchived ? 'true' : 'false',
      };
      if (status != null) {
        query['status'] = status;
      }

      final uri = Uri.parse('$baseUrl/api/v1/task').replace(queryParameters: query);
      final response = await _client.get(uri).timeout(requestTimeout);

      if (response.statusCode != 200) {
        return TaskHistoryResult(
          success: false,
          tasks: const <Map<String, dynamic>>[],
          error: 'History request failed (HTTP ${response.statusCode})',
        );
      }

      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic> || decoded['success'] != true) {
        return const TaskHistoryResult(
          success: false,
          tasks: <Map<String, dynamic>>[],
          error: 'Invalid history response payload',
        );
      }

      final rawTasks = decoded['tasks'];
      if (rawTasks is! List) {
        return const TaskHistoryResult(
          success: false,
          tasks: <Map<String, dynamic>>[],
          error: 'Invalid history tasks payload',
        );
      }

      final rawCount = decoded['count'];
      final rawOffset = decoded['offset'];
      final rawLimit = decoded['limit'];
      if (rawCount is! int || rawOffset is! int || rawLimit is! int) {
        return const TaskHistoryResult(
          success: false,
          tasks: <Map<String, dynamic>>[],
          error: 'Invalid history pagination payload',
        );
      }

      final tasks = <Map<String, dynamic>>[];
      for (final item in rawTasks) {
        if (item is! Map<String, dynamic>) {
          return const TaskHistoryResult(
            success: false,
            tasks: <Map<String, dynamic>>[],
            error: 'Invalid history tasks payload',
          );
        }

        final id = item['id'];
        final itemStatus = item['status'];
        final task = item['task'];
        if (id is! String ||
            id.trim().isEmpty ||
            itemStatus is! String ||
            !_historyStatuses.contains(itemStatus) ||
            task is! String) {
          return const TaskHistoryResult(
            success: false,
            tasks: <Map<String, dynamic>>[],
            error: 'Invalid history tasks payload',
          );
        }

        final history = item['history'];
        if (history != null && history is! Map<String, dynamic>) {
          return const TaskHistoryResult(
            success: false,
            tasks: <Map<String, dynamic>>[],
            error: 'Invalid history metadata payload',
          );
        }

        tasks.add(item);
      }

      if (rawCount < 0 ||
          rawCount != tasks.length ||
          rawOffset != offset ||
          rawLimit != limit) {
        return const TaskHistoryResult(
          success: false,
          tasks: <Map<String, dynamic>>[],
          error: 'Invalid history pagination payload',
        );
      }

      return TaskHistoryResult(
        success: true,
        tasks: tasks,
        count: rawCount,
        offset: rawOffset,
        limit: rawLimit,
      );
    } catch (error) {
      debugPrint('TASK HISTORY REQUEST ERROR: $error');
      return TaskHistoryResult(
        success: false,
        tasks: const <Map<String, dynamic>>[],
        error: 'History request error: $error',
      );
    }
  }

  static Future<bool> updateHistoryMetadata(
    String requestId, {
    String? title,
    String? annotation,
    bool? archived,
  }) async {
    if (requestId.trim().isEmpty ||
        (title == null && annotation == null && archived == null)) {
      return false;
    }

    try {
      final payload = <String, dynamic>{};
      if (title != null) payload['title'] = title;
      if (annotation != null) payload['annotation'] = annotation;
      if (archived != null) payload['archived'] = archived;

      final response = await _client
          .patch(
            Uri.parse('$baseUrl/api/v1/task/$requestId/history'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(payload),
          )
          .timeout(requestTimeout);

      if (response.statusCode != 200) return false;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> && decoded['success'] == true;
    } catch (error) {
      debugPrint('TASK HISTORY UPDATE ERROR: $error');
      return false;
    }
  }

  static Future<bool> deleteHistoryMetadata(String requestId) async {
    if (requestId.trim().isEmpty) return false;

    try {
      final response = await _client
          .delete(
            Uri.parse('$baseUrl/api/v1/task/$requestId/history'),
          )
          .timeout(requestTimeout);
      if (response.statusCode != 200) return false;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> && decoded['success'] == true;
    } catch (error) {
      debugPrint('TASK HISTORY DELETE ERROR: $error');
      return false;
    }
  }

  static Future<TaskHistoryResult> getTasks({
    int limit = 20,
    int offset = 0,
    String? status,
  }) {
    return getTaskHistory(limit: limit, offset: offset, status: status);
  }
}

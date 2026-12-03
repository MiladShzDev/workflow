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

class TaskPollingCancellation {
  bool _isCancelled = false;

  bool get isCancelled => _isCancelled;

  void cancel() {
    _isCancelled = true;
  }
}

enum TaskCancellationResolution {
  cancelled,
  alreadyTerminal,
  unresolved,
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
    'awaiting_computer_use',
    'completed',
    'failed',
    'cancelled',
    'intelligence_proposed',
    'planning_review_required',
    'clarify',
    'rejected',
  };

  static const Set<String> _terminalStatuses = <String>{
    'completed',
    'failed',
    'cancelled',
    'intelligence_proposed',
    'planning_review_required',
    'clarify',
    'rejected',
  };

  static bool isTerminalStatus(String? status) =>
      status != null && _terminalStatuses.contains(status);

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

  static Future<List<Map<String, dynamic>>> getConversations({int limit = 50}) async {
    try {
      final response = await _client.get(Uri.parse('$baseUrl/api/v1/conversations?limit=$limit')).timeout(requestTimeout);
      if (response.statusCode != 200) return const <Map<String, dynamic>>[];
      final decoded = jsonDecode(response.body);
      final raw = decoded is Map<String, dynamic> ? decoded['conversations'] : null;
      if (decoded is! Map<String, dynamic> || decoded['success'] != true || raw is! List) return const <Map<String, dynamic>>[];
      return raw.whereType<Map<String, dynamic>>().toList(growable: false);
    } catch (error) {
      debugPrint('CONVERSATION LIST ERROR: $error');
      return const <Map<String, dynamic>>[];
    }
  }

  static Future<Map<String, dynamic>?> createConversation() async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/conversations'), headers: {'Content-Type': 'application/json'}, body: jsonEncode({'title': 'New Chat'})).timeout(requestTimeout);
      if (response.statusCode != 200) return null;
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic> || decoded['success'] != true || decoded['conversation'] is! Map<String, dynamic>) return null;
      return decoded['conversation'] as Map<String, dynamic>;
    } catch (error) {
      debugPrint('CONVERSATION CREATE ERROR: $error');
      return null;
    }
  }

  static Future<bool> appendConversationMessage(String conversationId, {required String role, required String content, String? requestId}) async {
    return await appendConversationMessageWithResult(
          conversationId,
          role: role,
          content: content,
          requestId: requestId,
        ) !=
        null;
  }

  static Future<Map<String, dynamic>?> appendConversationMessageWithResult(
    String conversationId, {
    required String role,
    required String content,
    String? requestId,
  }) async {
    if (conversationId.trim().isEmpty ||
        content.trim().isEmpty ||
        (role != 'user' && role != 'assistant')) {
      return null;
    }
    try {
      final uri = Uri.parse(
        '$baseUrl/api/v1/conversations/${Uri.encodeComponent(conversationId)}/messages',
      );
      final response = await _client
          .post(
            uri,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'role': role,
              'content': content,
              'request_id': ?requestId,
            }),
          )
          .timeout(requestTimeout);
      if (response.statusCode != 200) return null;
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic> ||
          decoded['success'] != true ||
          decoded['conversation'] is! Map<String, dynamic>) {
        return null;
      }
      final conversation = decoded['conversation'] as Map<String, dynamic>;
      final appended = conversation['appended_message'];
      return appended is Map<String, dynamic> ? appended : null;
    } catch (error) {
      debugPrint('CONVERSATION APPEND ERROR: $error');
      return null;
    }
  }

  static Future<bool> truncateConversationFromMessage(
    String conversationId,
    String messageId,
  ) async {
    if (conversationId.trim().isEmpty || messageId.trim().isEmpty) {
      return false;
    }
    try {
      final uri = Uri.parse(
        '$baseUrl/api/v1/conversations/${Uri.encodeComponent(conversationId)}/messages/${Uri.encodeComponent(messageId)}/truncate',
      );
      final response = await _client.post(uri).timeout(requestTimeout);
      if (response.statusCode != 200) return false;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> && decoded['success'] == true;
    } catch (error) {
      debugPrint('CONVERSATION EDIT TRUNCATE ERROR: $error');
      return false;
    }
  }
  static Future<bool> deleteConversation(String conversationId) async {
    if (conversationId.trim().isEmpty) return false;
    try {
      final uri = Uri.parse(
        '$baseUrl/api/v1/conversations/${Uri.encodeComponent(conversationId)}',
      );
      final response = await _client.delete(uri).timeout(requestTimeout);
      if (response.statusCode != 200) return false;
      final decoded = jsonDecode(response.body);
      return decoded is Map<String, dynamic> &&
          decoded['success'] == true &&
          decoded['status'] == 'deleted';
    } catch (error) {
      debugPrint('CONVERSATION DELETE ERROR: $error');
      return false;
    }
  }

  static Future<Map<String, dynamic>?> getConversation(String conversationId) async {
    if (conversationId.trim().isEmpty) return null;
    try {
      final response = await _client.get(Uri.parse('$baseUrl/api/v1/conversations/$conversationId')).timeout(requestTimeout);
      if (response.statusCode != 200) return null;
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic> || decoded['success'] != true || decoded['conversation'] is! Map<String, dynamic>) return null;
      return decoded['conversation'] as Map<String, dynamic>;
    } catch (error) {
      debugPrint('CONVERSATION OPEN ERROR: $error');
      return null;
    }
  }
  static Future<Map<String, dynamic>?> createTask(
    String task, {
    List<String>? providerNames,
    String? providerName,
    String? conversationId,
    bool computerUseEnabled = false,
  }) async {
    debugPrint('TASK SEND: prompt_length=${task.length}');

    final queued = await queueTask(
      task,
      providerNames: providerNames,
      providerName: providerName,
      conversationId: conversationId,
      computerUseEnabled: computerUseEnabled,
    );

    if (queued == null) {
      return null;
    }

    final admissionErrorCode = queued['error_code'];
    debugPrint(
      'TASK QUEUED: success=${queued['success']} status=${queued['status']}'
      '${admissionErrorCode is String ? ' error_code=$admissionErrorCode' : ''}',
    );

    if (queued['success'] != true) {
      final status = queued['status'];
      // Backend messages may echo user-controlled task content. Never log them.
      debugPrint(
        'TASK REJECTED: success=false'
        '${status is String ? ' status=$status' : ''}'
        '${admissionErrorCode is String ? ' error_code=$admissionErrorCode' : ''}',
      );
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
    String? providerName,
    String? conversationId,
    bool computerUseEnabled = false,
  }) async {
    if (task.trim().isEmpty) {
      debugPrint('TASK QUEUE ERROR: task must be a non-empty string');
      return null;
    }

    if (providerName != null && providerName.trim().isEmpty) {
      debugPrint('TASK QUEUE ERROR: providerName must be non-empty');
      return null;
    }
    if (providerName != null && providerNames != null) {
      debugPrint('TASK QUEUE ERROR: providerName and providerNames are mutually exclusive');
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

    debugPrint('TASK QUEUE: prompt_length=${task.length}');

    try {
      final payload = <String, dynamic>{
        'task': task,
        'computer_use_enabled': computerUseEnabled,
      };
      if (conversationId != null && conversationId.trim().isNotEmpty) payload['conversation_id'] = conversationId;
      if (providerName != null) {
        payload['provider_name'] = providerName;
      }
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
      debugPrint('TASK QUEUE REQUEST ERROR: ${error.runtimeType}');
      return null;
    }
  }

  static Future<bool> cancelTask(String requestId) async {
    if (requestId.trim().isEmpty) {
      return false;
    }

    try {
      for (var attempt = 0; attempt < 3; attempt++) {
        final response = await _client
            .post(
              Uri.parse('$baseUrl/api/v1/task/${Uri.encodeComponent(requestId)}/cancel'),
            )
            .timeout(requestTimeout);

        if (response.statusCode != 200) {
          debugPrint('TASK CANCEL ERROR: HTTP ${response.statusCode}');
          return false;
        }

        final payload = jsonDecode(response.body);
        if (payload is! Map<String, dynamic>) return false;
        if (payload['status'] == 'not_found' && attempt < 2) {
          await Future<void>.delayed(const Duration(milliseconds: 100));
          continue;
        }
        if (payload['success'] != true) return false;

        final request = payload['request'];
        if (request is! Map<String, dynamic>) return false;

        final returnedRequestId = request['id'];
        final returnedStatus = request['status'];
        if (returnedRequestId is! String ||
            returnedRequestId != requestId ||
            returnedStatus is! String ||
            returnedStatus != 'cancelled') {
          return false;
        }
        return true;
      }
      return false;
    } catch (error) {
      debugPrint('TASK CANCEL REQUEST ERROR: ${error.runtimeType}');
      return false;
    }
  }

  /// Cancels a Request, or confirms that the same Request already ended.
  ///
  /// A failed cancellation response is ambiguous: the Request may have won a
  /// terminal transition race. Only a validated status read for the exact
  /// Request ID may resolve that case. Unknown/unavailable status stays
  /// unresolved so callers preserve their active Session context.
  static Future<TaskCancellationResolution> cancelTaskAndResolve(
    String requestId,
  ) async {
    if (requestId.trim().isEmpty) {
      return TaskCancellationResolution.unresolved;
    }
    if (await cancelTask(requestId)) {
      return TaskCancellationResolution.cancelled;
    }
    final request = await getTaskStatus(requestId);
    if (request != null &&
        request['id'] == requestId &&
        isTerminalStatus(request['status']?.toString())) {
      return TaskCancellationResolution.alreadyTerminal;
    }
    return TaskCancellationResolution.unresolved;
  }

  static Future<Map<String, dynamic>> waitForCompletion(
    String requestId, {
    Map<String, dynamic>? initial,
    void Function(Map<String, dynamic> status)? onUpdate,
    TaskPollingCancellation? cancellation,
  }) async {
    if (requestId.trim().isEmpty) {
      throw ArgumentError.value(requestId, 'requestId', 'must not be blank');
    }

    final deadline = DateTime.now().add(pollTimeout);

    var last = initial ?? <String, dynamic>{
      'id': requestId,
      'status': 'queued',
    };

    while (DateTime.now().isBefore(deadline) &&
        !(cancellation?.isCancelled ?? false)) {
      final status = await getTaskStatus(requestId);

      // Cancellation may arrive while the HTTP request is in flight. Do not
      // schedule another poll after the current request settles.
      if (cancellation?.isCancelled ?? false) {
        return <String, dynamic>{
          ...last,
          'status': 'cancelled',
          'message': 'Task polling cancelled after cancellation was confirmed',
        };
      }

      if (status != null) {
        last = status;
        onUpdate?.call(status);
        final state = status['status'];
        if (state is String && _terminalStatuses.contains(state)) {
          return status;
        }
      }

      await Future<void>.delayed(pollInterval);
    }

    if (cancellation?.isCancelled ?? false) {
      return <String, dynamic>{
        ...last,
        'status': 'cancelled',
        'message': 'Task polling cancelled after cancellation was confirmed',
      };
    }

    return <String, dynamic>{
      ...last,
      'status': 'failed',
      'message': 'Task polling timed out',
      'failure_reason': 'task_polling_timeout',
    };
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
      if (returnedRequestId is! String ||
          returnedRequestId != requestId ||
          returnedStatus is! String ||
          !_historyStatuses.contains(returnedStatus)) {
        return null;
      }

      return request;
    } catch (error) {
      debugPrint('TASK STATUS REQUEST ERROR: ${error.runtimeType}');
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
      debugPrint('TASK HISTORY REQUEST ERROR: ${error.runtimeType}');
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
      debugPrint('TASK HISTORY UPDATE ERROR: ${error.runtimeType}');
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
      debugPrint('TASK HISTORY DELETE ERROR: ${error.runtimeType}');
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

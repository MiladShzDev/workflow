import 'dart:convert';

import 'package:flutter/material.dart';

import '../services/metrics_service.dart';
import '../services/task_service.dart';
import '../widgets/rich_response_renderer.dart';
import 'task_history_viewer.dart';
import '../design_system/myagent_tokens.dart';

bool _isSemanticAdmissionPayload(String value) {
  final trimmed = value.trim();
  if (trimmed.isEmpty) return false;

  // The semantic envelope may be truncated or HTML-escaped by an upstream
  // transport. Treat its distinctive schema keys as internal even when JSON
  // decoding fails; malformed internal data must never become user-facing text.
  final looksLikeSemanticEnvelope =
      trimmed.contains('"schema_version"') &&
      (trimmed.contains('"intent_class"') ||
          trimmed.contains('"evidence"') ||
          trimmed.contains('"goal"'));
  if (looksLikeSemanticEnvelope) return true;

  try {
    final decoded = jsonDecode(trimmed);
    return decoded is Map &&
        (decoded['schema_version'] == '1' ||
            (decoded['intent_class'] is String &&
                decoded.containsKey('evidence')));
  } on FormatException {
    return false;
  }
}

String _normalizeDisplayedResponse(String value) {
  return value
      // These are transport-escaped newline/space entities seen in task
      // history, not literal user content.
      .replaceAll(r'\\&#xA;', '\n')
      .replaceAll(r'&#xA;', '\n')
      .replaceAll(r'&#10;', '\n')
      .replaceAll(r'&#x20;', ' ')
      .replaceAll(r'&amp;#xA;', '\n')
      .replaceAll(r'&amp;#x20;', ' ')
      .trim();
}

bool _containsResponseOnlyEnvelope(dynamic value) {
  if (value is! Map) return false;
  final kind = value['interaction_kind']?.toString();
  if (value['status'] == 'response_completed' ||
      kind == 'chat' ||
      kind == 'question') {
    return true;
  }
  return value.values.any(_containsResponseOnlyEnvelope);
}

String? _findResponseOnlyResult(dynamic value, {bool insideResponseOnly = false}) {
  if (value is List) {
    for (final item in value) {
      final result = _findResponseOnlyResult(
        item,
        insideResponseOnly: insideResponseOnly,
      );
      if (result != null) return result;
    }
    return null;
  }
  if (value is! Map) return null;

  final kind = value['interaction_kind']?.toString();
  final isResponseOnly = insideResponseOnly ||
      value['status'] == 'response_completed' ||
      kind == 'chat' ||
      kind == 'question';

  if (isResponseOnly) {
    final result = value['result'];
    if (result is String && result.trim().isNotEmpty &&
        !_isSemanticAdmissionPayload(result)) {
      return result;
    }
  }

  // API/task lifecycle versions have wrapped the same response at different
  // depths. Traverse nested envelopes rather than silently dropping a valid
  // provider answer when its wrapper changes.
  for (final entry in value.entries) {
    if (entry.key == 'result' && entry.value is String) continue;
    final result = _findResponseOnlyResult(
      entry.value,
      insideResponseOnly: isResponseOnly,
    );
    if (result != null) return result;
  }
  return null;
}

class TaskExecutionViewer extends StatefulWidget {
  final Map<String, dynamic>? task;
  final Map<String, dynamic>? execution;

  const TaskExecutionViewer({
    super.key,
    this.task,
    this.execution,
  });

  @override
  State<TaskExecutionViewer> createState() => _TaskExecutionViewerState();
}

class _TaskExecutionViewerState extends State<TaskExecutionViewer> {
  Map<String, dynamic>? metrics;
  Map<String, dynamic>? selectedExecution;
  bool loadingMetrics = true;
  bool cancelling = false;
  bool refreshingExecution = false;
  int _selectionGeneration = 0;

  @override
  void initState() {
    super.initState();
    selectedExecution = widget.execution ?? widget.task;
    loadMetrics();
  }

  @override
  void didUpdateWidget(covariant TaskExecutionViewer oldWidget) {
    super.didUpdateWidget(oldWidget);

    final nextExecution = widget.execution ?? widget.task;
    final previousExecution = oldWidget.execution ?? oldWidget.task;

    if (!identical(nextExecution, previousExecution)) {
      _selectionGeneration++;
      selectedExecution = nextExecution;
      cancelling = false;
      refreshingExecution = false;
    }
  }

  Future<void> loadMetrics() async {
    final result = await MetricsService.getRequestMetrics();

    if (!mounted) return;

    setState(() {
      metrics = result;
      loadingMetrics = false;
    });
  }

  Future<void> openHistory() async {
    final result = await Navigator.push<Map<String, dynamic>>(
      context,
      MaterialPageRoute(
        builder: (_) => const TaskHistoryViewer(),
      ),
    );

    if (!mounted || result == null) return;

    setState(() {
      _selectionGeneration++;
      selectedExecution = result;
      cancelling = false;
      refreshingExecution = false;
    });
  }

  Future<void> refreshSelectedTask() async {
    final source = selectedExecution;
    final requestId = source?['id'];
    final selectionGeneration = _selectionGeneration;

    if (refreshingExecution ||
        cancelling ||
        requestId is! String ||
        requestId.trim().isEmpty) {
      return;
    }

    setState(() {
      refreshingExecution = true;
    });

    final detail = await TaskService.getTaskStatus(requestId);

    if (!mounted) return;

    if (selectionGeneration != _selectionGeneration ||
        selectedExecution?['id'] != requestId) {
      return;
    }

    if (detail != null && detail['id'] == requestId) {
      setState(() {
        selectedExecution = detail;
        refreshingExecution = false;
      });
      return;
    }

    setState(() {
      refreshingExecution = false;
    });

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Unable to refresh task details')),
    );
  }

  Future<void> cancelSelectedTask() async {
    final source = selectedExecution;
    final requestId = source?['id'];
    final selectionGeneration = _selectionGeneration;

    if (cancelling ||
        refreshingExecution ||
        requestId is! String ||
        requestId.trim().isEmpty) {
      return;
    }

    setState(() {
      cancelling = true;
    });

    final success = await TaskService.cancelTask(requestId);

    if (!mounted) return;

    if (selectionGeneration != _selectionGeneration ||
        selectedExecution?['id'] != requestId) {
      return;
    }

    if (success) {
      setState(() {
        selectedExecution = {
          ...?selectedExecution,
          'status': 'cancelled',
        };
        cancelling = false;
      });
      return;
    }

    setState(() {
      cancelling = false;
    });

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Unable to cancel task')),
    );
  }

  String metric(String key) => metrics?[key]?.toString() ?? '—';

  @override
  Widget build(BuildContext context) {
    final source = selectedExecution;

    if (source == null) {
      return const Center(
        child: Text(
          'No task selected',
          style: TextStyle(color: Colors.white54),
        ),
      );
    }

    final actions = source['actions'];
    final title = source['task']?.toString() ?? 'Untitled task';
    final status = source['status']?.toString() ?? 'unknown';
    final requestId = source['id'];
    final computerUseRoutes = source['computer_use_tool_routes'];
    // The live GET /api/v1/task/{id} contract returns the lifecycle fields
    // (including `response`) at the request root; history adapters may wrap
    // them in `data`. Inspect the wrapper when present, otherwise inspect the
    // actual request object so a valid CHAT/QUESTION answer is not dropped.
    final taskData = source['data'] ?? source;
    final executionData = taskData is Map ? taskData['execution'] : null;
    final responseData = taskData is Map ? taskData['response'] : null;
    final nestedResponseData =
        responseData is Map ? responseData['response'] : null;
    final directResponseResult =
        responseData is Map && responseData['result'] is String
            ? responseData['result'] as String
            : null;
    final nestedResponseResult =
        nestedResponseData is Map && nestedResponseData['result'] is String
            ? nestedResponseData['result'] as String
            : null;
    // Some backend/task-history envelopes wrap the response-only status and
    // final result one level deeper. Prefer a nested natural-language answer
    // when the direct response field accidentally contains Stage-A NLU JSON.
    final responseResult = directResponseResult != null &&
            !_isSemanticAdmissionPayload(directResponseResult)
        ? directResponseResult
        : nestedResponseResult != null &&
                !_isSemanticAdmissionPayload(nestedResponseResult)
            ? nestedResponseResult
            : _findResponseOnlyResult(taskData);
    final isResponseOnlyEnvelope = _containsResponseOnlyEnvelope(taskData);
    // A CHAT/QUESTION task can retain semantic-admission data in the legacy
    // execution/result fields. Prefer the response-only envelope so internal
    // NLU JSON is never mistaken for the user's final answer.
    // If a CHAT/QUESTION response-only envelope exists but its candidate
    // is malformed internal semantic data, fail closed instead of falling back
    // to the legacy execution.result field (which may contain the same payload).
    final rawResult = isResponseOnlyEnvelope
        ? responseResult
        : executionData is Map && executionData['result'] is String
            ? executionData['result']
            : taskData is Map && taskData['result'] is String
                ? taskData['result']
                : responseResult;
    // CHAT/QUESTION response envelopes are display-only: retain the exact
    // provider string, including whitespace and transport-looking text.
    // Legacy execution/project payloads keep their existing normalization.
    final resultText = rawResult is String
        ? (isResponseOnlyEnvelope ? rawResult : _normalizeDisplayedResponse(rawResult))
        : '';
    final isInternalNluPrompt = resultText.startsWith(
      "You are MYAGENT's Natural Language Understanding layer.",
    );
    final displayResult = resultText.isNotEmpty && !isInternalNluPrompt
        ? resultText
        : null;
    debugPrint(
      'TASK VIEWER RESULT request_id=${requestId is String ? requestId : "unknown"} '
      'status=$status task_data_type=${taskData.runtimeType} '
      'task_data_keys=${taskData is Map ? taskData.keys.toList() : const []} '
      'response_only=$isResponseOnlyEnvelope raw_type=${rawResult.runtimeType} '
      'result_chars=${resultText.length} displayed=${displayResult != null}',
    );
    final canRefresh = !refreshingExecution &&
        !cancelling &&
        requestId is String &&
        requestId.trim().isNotEmpty;
    final canCancel = !cancelling &&
        !refreshingExecution &&
        (status == 'queued' || status == 'running') &&
        requestId is String &&
        requestId.trim().isNotEmpty;

    final actionWidgets = actions is List && actions.isNotEmpty
        ? [
            for (final action in actions)
              Card(
                color: MyAgentTokens.surface,
                child: ListTile(
                  leading: const Icon(Icons.play_circle_outline),
                  title: Text(
                    action.toString(),
                    style: const TextStyle(fontSize: 13),
                  ),
                ),
              ),
          ]
        : <Widget>[
            const SizedBox(
              height: 80,
              child: Center(
                child: Text(
                  'No actions',
                  style: TextStyle(color: Colors.white54),
                ),
              ),
            ),
          ];

    return Container(
      padding: const EdgeInsets.all(18),
      color: MyAgentTokens.sidebar,
      child: ListView(
        padding: EdgeInsets.zero,
        children: [
          Row(
            children: [
              const Expanded(
                child: Text(
                  'TASK EXECUTION',
                  style: TextStyle(
                    color: Colors.white54,
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              IconButton(
                onPressed: openHistory,
                icon: const Icon(Icons.history_rounded),
                tooltip: 'Task history',
              ),
            ],
          ),
          const SizedBox(height: 16),
          Text(
            title,
            style: const TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              const Text(
                'Status:',
                style: TextStyle(color: Colors.white54),
              ),
              const SizedBox(width: 8),
              Text(status),
              if (canCancel || cancelling) ...[
                const SizedBox(width: 12),
                OutlinedButton.icon(
                  onPressed: canCancel ? cancelSelectedTask : null,
                  icon: cancelling
                      ? const SizedBox(
                          height: 14,
                          width: 14,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.cancel_outlined),
                  label: Text(cancelling ? 'Cancelling…' : 'Cancel'),
                ),
              ],
              const Spacer(),
              IconButton(
                onPressed: canRefresh ? refreshSelectedTask : null,
                icon: refreshingExecution
                    ? const SizedBox(
                        height: 18,
                        width: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.refresh_rounded),
                tooltip: 'Refresh task',
              ),
            ],
          ),
          if (computerUseRoutes is List && computerUseRoutes.isNotEmpty) ...[
            const SizedBox(height: 14),
            Card(color: MyAgentTokens.surface, child: Padding(padding: const EdgeInsets.all(12),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Text('Computer Use Tool route', style: TextStyle(fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                for (final item in computerUseRoutes.whereType<Map>())
                  Padding(padding: const EdgeInsets.only(bottom: 6),
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text('${item['route'] ?? 'unknown'} · ${item['status'] ?? 'unknown'}', style: const TextStyle(color: Colors.white70)),
                      if (item['mediator_provider_id'] is String)
                        Text('Mediator: ${item['mediator_provider_id']} / ${item['mediator_model_id']}', style: const TextStyle(color: Colors.white54, fontSize: 12)),
                      if (item['reason_code'] is String)
                        Text('Reason: ${item['reason_code']}', style: const TextStyle(color: Colors.white54, fontSize: 12)),
                    ])),
              ]))),
          ],
          if (displayResult != null) ...[
            const SizedBox(height: 18),
            const Text(
              'Result',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            RichResponseRenderer(
              content: displayResult,
              textColor: Colors.white70,
              preserveProviderContent: isResponseOnlyEnvelope,
            ),
          ],
          const SizedBox(height: 20),
          const Text(
            'Request Metrics',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 10),
          if (loadingMetrics)
            const SizedBox(
              height: 28,
              width: 28,
              child: CircularProgressIndicator(strokeWidth: 2),
            )
          else if (metrics == null)
            const Text(
              'Metrics unavailable',
              style: TextStyle(color: Colors.white54),
            )
          else
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                _MetricChip('Total', metric('total_requests')),
                _MetricChip('Completed', metric('completed_requests')),
                _MetricChip('Failed', metric('failed_requests')),
                _MetricChip('Cancelled', metric('cancelled_requests')),
                _MetricChip('Running', metric('running_requests')),
                _MetricChip('Avg', '${metric('average_duration_seconds')} s'),
              ],
            ),
          const SizedBox(height: 20),
          Row(
            children: [
              const Expanded(
                child: Text(
                  'Actions',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
              ),
              IconButton(
                onPressed: loadingMetrics ? null : loadMetrics,
                icon: const Icon(Icons.refresh_rounded),
                tooltip: 'Refresh metrics',
              ),
            ],
          ),
          const SizedBox(height: 10),
          ...actionWidgets,
        ],
      ),
    );
  }
}

class _MetricChip extends StatelessWidget {
  final String label;
  final String value;

  const _MetricChip(this.label, this.value);

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: MyAgentTokens.surface,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: MyAgentTokens.border),
      ),
      child: Text('$label: $value', style: const TextStyle(fontSize: 12)),
    );
  }
}

import 'package:flutter/material.dart';

import '../services/task_service.dart';

class TaskHistoryViewer extends StatefulWidget {
  final ValueChanged<Map<String, dynamic>>? onSelectTask;

  const TaskHistoryViewer({
    super.key,
    this.onSelectTask,
  });

  @override
  State<TaskHistoryViewer> createState() => _TaskHistoryViewerState();
}

class _TaskHistoryViewerState extends State<TaskHistoryViewer> {
  static const int pageSize = 10;

  final List<String> statuses = <String>[
    'all',
    'completed',
    'failed',
    'cancelled',
    'running',
    'queued',
  ];

  List<Map<String, dynamic>> tasks = <Map<String, dynamic>>[];
  String selectedStatus = 'all';
  int offset = 0;
  bool loading = true;
  bool loadingMore = false;
  bool hasMore = false;
  String? error;
  int _loadGeneration = 0;
  int _selectionGeneration = 0;

  @override
  void initState() {
    super.initState();
    _load(reset: true);
  }

  Future<void> _load({required bool reset}) async {
    if (!reset && (loadingMore || !hasMore)) return;

    final generation = ++_loadGeneration;
    final requestStatus = selectedStatus;
    final requestOffset = reset ? 0 : offset;

    if (reset) {
      _selectionGeneration++;
      setState(() {
        loading = true;
        loadingMore = false;
        error = null;
        offset = 0;
        hasMore = false;
      });
    } else {
      setState(() {
        loadingMore = true;
        error = null;
      });
    }

    final result = await TaskService.getTaskHistory(
      status: requestStatus == 'all' ? null : requestStatus,
      limit: pageSize,
      offset: requestOffset,
    );

    if (!mounted || generation != _loadGeneration) return;

    setState(() {
      if (reset) {
        tasks = result.tasks;
        loading = false;
        loadingMore = false;
        offset = result.tasks.length;
        hasMore = result.success && result.tasks.length == pageSize;
      } else {
        loadingMore = false;
        if (result.success) {
          tasks = <Map<String, dynamic>>[...tasks, ...result.tasks];
          offset += result.tasks.length;
          hasMore = result.tasks.length == pageSize;
        }
      }

      error = result.success ? null : result.error;
    });
  }

  void _selectStatus(String status) {
    if (status == selectedStatus) return;
    setState(() {
      selectedStatus = status;
    });
    _load(reset: true);
  }

  Future<void> _openTask(Map<String, dynamic> task) async {
    final requestId = task['id'];
    if (requestId is! String || requestId.isEmpty) {
      return;
    }

    final selectionGeneration = ++_selectionGeneration;
    final detail = await TaskService.getTaskStatus(requestId);
    if (!mounted || selectionGeneration != _selectionGeneration) return;

    if (detail == null || detail['id'] != requestId) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Failed to load task details')),
      );
      return;
    }

    widget.onSelectTask?.call(detail);

    if (widget.onSelectTask == null && mounted) {
      Navigator.pop(context, detail);
    }
  }

  String _status(Map<String, dynamic> task) =>
      task['status']?.toString() ?? 'unknown';

  Color _statusColor(String status) {
    switch (status) {
      case 'completed':
        return Colors.greenAccent;
      case 'failed':
        return Colors.redAccent;
      case 'cancelled':
        return Colors.orangeAccent;
      case 'running':
        return Colors.lightBlueAccent;
      case 'queued':
        return Colors.amberAccent;
      default:
        return Colors.white54;
    }
  }

  IconData _statusIcon(String status) {
    switch (status) {
      case 'completed':
        return Icons.check_circle_outline;
      case 'failed':
        return Icons.error_outline;
      case 'cancelled':
        return Icons.cancel_outlined;
      case 'running':
        return Icons.sync_rounded;
      case 'queued':
        return Icons.schedule_outlined;
      default:
        return Icons.help_outline_rounded;
    }
  }

  Widget _emptyState() {
    final message = error ?? 'No tasks found';

    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            error == null
                ? Icons.history_rounded
                : Icons.cloud_off_rounded,
            size: 42,
            color: Colors.white24,
          ),
          const SizedBox(height: 12),
          Text(
            message,
            textAlign: TextAlign.center,
            style: const TextStyle(color: Colors.white54),
          ),
          if (error != null) ...[
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: () => _load(reset: true),
              child: const Text('Retry'),
            ),
          ],
        ],
      ),
    );
  }

  Widget _paginationFooter() {
    if (loadingMore) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(12),
          child: CircularProgressIndicator(strokeWidth: 2),
        ),
      );
    }

    if (error != null) {
      return Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            error!,
            textAlign: TextAlign.center,
            style: const TextStyle(color: Colors.white54),
          ),
          const SizedBox(height: 8),
          OutlinedButton(
            onPressed: () => _load(reset: false),
            child: const Text('Retry'),
          ),
        ],
      );
    }

    return OutlinedButton(
      onPressed: () => _load(reset: false),
      child: const Text('Load more'),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xff0D0D0F),
      appBar: AppBar(
        title: const Text('Task History'),
        backgroundColor: const Color(0xff121214),
        actions: [
          IconButton(
            onPressed: loading ? null : () => _load(reset: true),
            icon: const Icon(Icons.refresh_rounded),
            tooltip: 'Refresh history',
          ),
        ],
      ),
      body: Column(
        children: [
          SizedBox(
            height: 58,
            child: ListView.separated(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              scrollDirection: Axis.horizontal,
              itemCount: statuses.length,
              separatorBuilder: (_, _) => const SizedBox(width: 8),
              itemBuilder: (context, index) {
                final status = statuses[index];
                return ChoiceChip(
                  label: Text(status),
                  selected: selectedStatus == status,
                  onSelected: (_) => _selectStatus(status),
                );
              },
            ),
          ),
          const Divider(height: 1, color: Color(0xff2A2A2E)),
          Expanded(
            child: loading
                ? const Center(child: CircularProgressIndicator())
                : tasks.isEmpty
                    ? _emptyState()
                    : ListView.separated(
                        padding: const EdgeInsets.all(16),
                        itemCount: tasks.length + (hasMore || loadingMore || error != null ? 1 : 0),
                        separatorBuilder: (_, _) => const SizedBox(height: 8),
                        itemBuilder: (context, index) {
                          if (index == tasks.length) {
                            return _paginationFooter();
                          }

                          final task = tasks[index];
                          final status = _status(task);
                          final title =
                              task['task']?.toString() ?? 'Untitled task';
                          final message = task['message']?.toString() ?? '';
                          final createdAt =
                              task['created_at']?.toString() ?? '';

                          return Card(
                            color: const Color(0xff18181B),
                            child: ListTile(
                              onTap: () => _openTask(task),
                              leading: Icon(
                                _statusIcon(status),
                                color: _statusColor(status),
                              ),
                              title: Text(
                                title,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                              ),
                              subtitle: Text(
                                message.isEmpty
                                    ? createdAt
                                    : '$message\n$createdAt',
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                              ),
                              trailing: Text(
                                status,
                                style: TextStyle(
                                  color: _statusColor(status),
                                  fontSize: 12,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}

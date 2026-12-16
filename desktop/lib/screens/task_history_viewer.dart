import 'package:flutter/material.dart';

import '../design_system/myagent_components.dart';
import '../design_system/myagent_tokens.dart';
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
  bool showArchived = false;
  String? error;
  int _loadGeneration = 0;
  int _selectionGeneration = 0;
  String? _busyRequestId;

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
      includeArchived: showArchived,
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
    setState(() => selectedStatus = status);
    _load(reset: true);
  }

  void _toggleArchived() {
    setState(() => showArchived = !showArchived);
    _load(reset: true);
  }

  Future<void> _openTask(Map<String, dynamic> task) async {
    final requestId = task['id'];
    if (requestId is! String || requestId.isEmpty) return;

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

  Map<String, dynamic> _metadata(Map<String, dynamic> task) {
    final raw = task['history'];
    return raw is Map<String, dynamic> ? raw : <String, dynamic>{};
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

  Future<void> _rename(Map<String, dynamic> task) async {
    final requestId = task['id'];
    if (requestId is! String) return;
    final metadata = _metadata(task);
    final controller = TextEditingController(
      text: metadata['title'] is String && (metadata['title'] as String).isNotEmpty
          ? metadata['title'] as String
          : task['task']?.toString() ?? '',
    );
    final title = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Rename task'),
        content: TextField(controller: controller, autofocus: true),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, controller.text.trim()), child: const Text('Save')),
        ],
      ),
    );
    controller.dispose();
    if (!mounted || title == null || title.isEmpty) return;
    await _updateMetadata(requestId, title: title);
  }

  Future<void> _annotate(Map<String, dynamic> task) async {
    final requestId = task['id'];
    if (requestId is! String) return;
    final metadata = _metadata(task);
    final controller = TextEditingController(text: metadata['annotation']?.toString() ?? '');
    final annotation = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Annotation'),
        content: TextField(controller: controller, maxLines: 5, autofocus: true),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, controller.text.trim()), child: const Text('Save')),
        ],
      ),
    );
    controller.dispose();
    if (!mounted || annotation == null) return;
    await _updateMetadata(requestId, annotation: annotation);
  }

  Future<void> _updateMetadata(
    String requestId, {
    String? title,
    String? annotation,
    bool? archived,
  }) async {
    setState(() => _busyRequestId = requestId);
    final success = await TaskService.updateHistoryMetadata(
      requestId,
      title: title,
      annotation: annotation,
      archived: archived,
    );
    if (!mounted) return;
    setState(() => _busyRequestId = null);
    if (!success) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Failed to update history metadata')),
      );
      return;
    }
    await _load(reset: true);
  }

  Future<void> _delete(Map<String, dynamic> task) async {
    final requestId = task['id'];
    if (requestId is! String) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Remove from history?'),
        content: const Text(
          'This removes the task from your history view only. Execution evidence is not deleted.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Remove')),
        ],
      ),
    );
    if (!mounted || confirmed != true) return;
    setState(() => _busyRequestId = requestId);
    final success = await TaskService.deleteHistoryMetadata(requestId);
    if (!mounted) return;
    setState(() => _busyRequestId = null);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(success ? 'Removed from history' : 'Failed to remove from history')),
    );
    if (success) await _load(reset: true);
  }

  Widget _emptyState() {
    final message = error ?? (showArchived ? 'No archived tasks found' : 'No tasks found');
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(error == null ? Icons.history_rounded : Icons.cloud_off_rounded, size: 42, color: Colors.white24),
          const SizedBox(height: 12),
          Text(message, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white54)),
          if (error != null) ...[
            const SizedBox(height: 12),
            OutlinedButton(onPressed: () => _load(reset: true), child: const Text('Retry')),
          ],
        ],
      ),
    );
  }

  Widget _paginationFooter() {
    if (loadingMore) {
      return const Center(child: Padding(padding: EdgeInsets.all(12), child: CircularProgressIndicator(strokeWidth: 2)));
    }
    if (error != null) {
      return Column(mainAxisSize: MainAxisSize.min, children: [
        Text(error!, textAlign: TextAlign.center, style: const TextStyle(color: Colors.white54)),
        const SizedBox(height: 8),
        OutlinedButton(onPressed: () => _load(reset: false), child: const Text('Retry')),
      ]);
    }
    return OutlinedButton(onPressed: () => _load(reset: false), child: const Text('Load more'));
  }

  @override
  Widget build(BuildContext context) {
    return MyAgentBackdrop(child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: const Text('Task History'),
        actions: [
          IconButton(
            onPressed: loading ? null : _toggleArchived,
            icon: Icon(showArchived ? Icons.archive : Icons.inventory_2_outlined),
            tooltip: showArchived ? 'Hide archived' : 'Show archived',
          ),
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
                return ChoiceChip(label: Text(status), selected: selectedStatus == status, onSelected: (_) => _selectStatus(status));
              },
            ),
          ),
          const Divider(height: 1, color: MyAgentTokens.border),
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
                          if (index == tasks.length) return _paginationFooter();
                          final task = tasks[index];
                          final status = _status(task);
                          final metadata = _metadata(task);
                          final title = metadata['title'] is String && (metadata['title'] as String).isNotEmpty
                              ? metadata['title'] as String
                              : task['task']?.toString() ?? 'Untitled task';
                          final annotation = metadata['annotation']?.toString() ?? '';
                          final message = task['message']?.toString() ?? '';
                          final createdAt = task['created_at']?.toString() ?? '';
                          final busy = _busyRequestId == task['id'];

                          return Card(
                            color: MyAgentTokens.glass,
                            child: ListTile(
                              onTap: busy ? null : () => _openTask(task),
                              leading: Icon(_statusIcon(status), color: _statusColor(status)),
                              title: Row(children: [
                                Expanded(child: Text(title, maxLines: 2, overflow: TextOverflow.ellipsis)),
                                if (metadata['archived'] == true) const Padding(padding: EdgeInsets.only(left: 8), child: Icon(Icons.archive_outlined, size: 16)),
                              ]),
                              subtitle: Text(
                                [if (annotation.isNotEmpty) annotation, if (message.isNotEmpty) message, createdAt].join('\n'),
                                maxLines: 3,
                                overflow: TextOverflow.ellipsis,
                              ),
                              trailing: busy
                                  ? const SizedBox(width: 24, height: 24, child: CircularProgressIndicator(strokeWidth: 2))
                                  : PopupMenuButton<String>(
                                      onSelected: (value) {
                                        switch (value) {
                                          case 'rename': _rename(task); break;
                                          case 'annotate': _annotate(task); break;
                                          case 'archive': _updateMetadata(task['id'] as String, archived: true); break;
                                          case 'unarchive': _updateMetadata(task['id'] as String, archived: false); break;
                                          case 'delete': _delete(task); break;
                                        }
                                      },
                                      itemBuilder: (_) => [
                                        const PopupMenuItem(value: 'rename', child: Text('Rename')),
                                        const PopupMenuItem(value: 'annotate', child: Text('Annotate')),
                                        PopupMenuItem(value: metadata['archived'] == true ? 'unarchive' : 'archive', child: Text(metadata['archived'] == true ? 'Unarchive' : 'Archive')),
                                        const PopupMenuDivider(),
                                        const PopupMenuItem(value: 'delete', child: Text('Remove from history')),
                                      ],
                                    ),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    ));
  }
}

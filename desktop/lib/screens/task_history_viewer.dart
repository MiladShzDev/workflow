import 'package:flutter/material.dart';

import '../services/task_service.dart';

class TaskHistoryViewer extends StatefulWidget {
  const TaskHistoryViewer({super.key});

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
  String? error;

  @override
  void initState() {
    super.initState();
    _load(reset: true);
  }

  Future<void> _load({required bool reset}) async {
    if (reset) {
      setState(() {
        loading = true;
        error = null;
        offset = 0;
      });
    } else {
      setState(() {
        loadingMore = true;
        error = null;
      });
    }

    final result = await TaskService.getTasks(
      status: selectedStatus == 'all' ? null : selectedStatus,
      limit: pageSize,
      offset: reset ? 0 : offset,
    );

    if (!mounted) return;

    setState(() {
      if (reset) {
        tasks = result;
        loading = false;
        offset = result.length;
      } else {
        tasks = <Map<String, dynamic>>[...tasks, ...result];
        loadingMore = false;
        offset += result.length;
      }
    });
  }

  void _selectStatus(String status) {
    if (status == selectedStatus) return;
    setState(() {
      selectedStatus = status;
    });
    _load(reset: true);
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
              separatorBuilder: (_, __) => const SizedBox(width: 8),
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
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(
                              Icons.history_rounded,
                              size: 42,
                              color: Colors.white24,
                            ),
                            const SizedBox(height: 12),
                            Text(
                              error ?? 'No tasks found',
                              style: const TextStyle(color: Colors.white54),
                            ),
                          ],
                        ),
                      )
                    : ListView.separated(
                        padding: const EdgeInsets.all(16),
                        itemCount: tasks.length + 1,
                        separatorBuilder: (_, __) => const SizedBox(height: 8),
                        itemBuilder: (context, index) {
                          if (index == tasks.length) {
                            if (tasks.length < pageSize || loadingMore) {
                              return loadingMore
                                  ? const Center(
                                      child: Padding(
                                        padding: EdgeInsets.all(12),
                                        child: CircularProgressIndicator(
                                          strokeWidth: 2,
                                        ),
                                      ),
                                    )
                                  : const SizedBox.shrink();
                            }
                            return Center(
                              child: OutlinedButton(
                                onPressed: () => _load(reset: false),
                                child: const Text('Load more'),
                              ),
                            );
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
                              leading: Icon(
                                status == 'completed'
                                    ? Icons.check_circle_outline
                                    : status == 'failed'
                                        ? Icons.error_outline
                                        : status == 'cancelled'
                                            ? Icons.cancel_outlined
                                            : Icons.schedule_outlined,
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

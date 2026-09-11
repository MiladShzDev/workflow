import 'package:flutter/material.dart';

import 'task_execution_viewer.dart';
import 'task_history_viewer.dart';

class AgentShellNavigation extends StatefulWidget {
  final Widget child;

  const AgentShellNavigation({
    super.key,
    required this.child,
  });

  @override
  State<AgentShellNavigation> createState() => _AgentShellNavigationState();
}

class _AgentShellNavigationState extends State<AgentShellNavigation> {
  bool historyOpen = false;

  Future<void> openTaskHistory() async {
    if (historyOpen || !mounted) return;

    setState(() {
      historyOpen = true;
    });

    final result = await Navigator.push<Map<String, dynamic>>(
      context,
      MaterialPageRoute(
        builder: (_) => const TaskHistoryViewer(),
      ),
    );

    if (!mounted) return;

    setState(() {
      historyOpen = false;
    });

    if (result == null || !mounted) return;

    await showDialog<void>(
      context: context,
      builder: (_) => Dialog(
        insetPadding: const EdgeInsets.all(24),
        child: SizedBox(
          width: 720,
          height: 620,
          child: TaskExecutionViewer(execution: result),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        widget.child,
        Positioned(
          right: 18,
          top: 12,
          child: Material(
            color: Colors.transparent,
            child: Tooltip(
              message: 'Task history',
              child: IconButton.filledTonal(
                key: const ValueKey<String>('task-history-button'),
                onPressed: historyOpen ? null : openTaskHistory,
                icon: const Icon(Icons.history_rounded),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

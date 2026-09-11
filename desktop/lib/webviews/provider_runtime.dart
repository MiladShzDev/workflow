import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../screens/task_execution_viewer.dart';
import '../screens/task_history_viewer.dart';
import 'ai_webview_manager.dart';

class ProviderRuntime extends StatefulWidget {
  final Widget child;

  const ProviderRuntime({
    super.key,
    required this.child,
  });

  @override
  State<ProviderRuntime> createState() => _ProviderRuntimeState();
}

class _ProviderRuntimeState extends State<ProviderRuntime> {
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
    final manager = context.read<AIWebViewManager>();

    return Stack(
      children: [
        widget.child,
        Positioned(
          left: 0,
          top: 0,
          child: manager.buildBackgroundRuntime(),
        ),
        Positioned(
          right: 18,
          top: 12,
          child: Material(
            color: Colors.transparent,
            child: Tooltip(
              message: 'Task history',
              child: IconButton.filledTonal(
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

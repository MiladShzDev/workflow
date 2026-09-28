import 'package:flutter/material.dart';

import 'provider_panel.dart';
import 'task_execution_viewer.dart';
import 'task_history_viewer.dart';
import 'project_overview.dart';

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
  bool providersOpen = false;
  bool projectsOpen = false;

  Future<void> openTaskHistory() async {
    if (historyOpen || providersOpen || !mounted) return;

    setState(() => historyOpen = true);
    final result = await Navigator.push<Map<String, dynamic>>(
      context,
      MaterialPageRoute(builder: (_) => const TaskHistoryViewer()),
    );
    if (!mounted) return;
    setState(() => historyOpen = false);
    if (result == null || !mounted) return;
    await showDialog<void>(
      context: context,
      builder: (_) => Dialog(
        insetPadding: const EdgeInsets.all(24),
        child: SizedBox(width: 720, height: 620, child: TaskExecutionViewer(execution: result)),
      ),
    );
  }

  Future<void> openProjects() async {
    if (projectsOpen || historyOpen || providersOpen || !mounted) return;
    setState(() => projectsOpen = true);
    await Navigator.push<void>(
      context,
      MaterialPageRoute(builder: (_) => const ProjectOverviewScreen()),
    );
    if (!mounted) return;
    setState(() => projectsOpen = false);
  }

  Future<void> openProviders() async {
    if (providersOpen || historyOpen || !mounted) return;
    setState(() => providersOpen = true);
    await Navigator.push<void>(
      context,
      MaterialPageRoute(builder: (_) => const ProviderPanel()),
    );
    if (!mounted) return;
    setState(() => providersOpen = false);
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
            child: Row(children: [
              Tooltip(
                message: 'Projects',
                child: IconButton.filledTonal(
                  key: const ValueKey<String>('projects-button'),
                  onPressed: projectsOpen ? null : openProjects,
                  icon: const Icon(Icons.folder_special_outlined),
                ),
              ),
              const SizedBox(width: 8),
              Tooltip(
                message: 'Providers',
                child: IconButton.filledTonal(
                  key: const ValueKey<String>('providers-button'),
                  onPressed: providersOpen ? null : openProviders,
                  icon: const Icon(Icons.smart_toy_outlined),
                ),
              ),
              const SizedBox(width: 8),
              Tooltip(
                message: 'Task history',
                child: IconButton.filledTonal(
                  key: const ValueKey<String>('task-history-button'),
                  onPressed: historyOpen ? null : openTaskHistory,
                  icon: const Icon(Icons.history_rounded),
                ),
              ),
            ]),
          ),
        ),
      ],
    );
  }
}

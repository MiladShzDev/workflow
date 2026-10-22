import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';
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

  Widget _utilityButton({
    required String tooltip,
    required String keyName,
    required IconData icon,
    required VoidCallback? onPressed,
  }) => Tooltip(
        message: tooltip,
        child: IconButton(
          key: ValueKey<String>(keyName),
          onPressed: onPressed,
          icon: Icon(icon, size: 19),
          visualDensity: VisualDensity.compact,
        ),
      );

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Stack(
      children: [
        widget.child,
        Positioned(
          right: 18,
          top: 12,
          child: Material(
            color: Colors.transparent,
            child: Container(
              padding: const EdgeInsets.all(5),
              decoration: BoxDecoration(
                color: MyAgentTokens.surface.withValues(alpha: 0.96),
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: MyAgentTokens.borderStrong),
                boxShadow: [
                  BoxShadow(
                    color: Colors.black.withValues(alpha: 0.12),
                    blurRadius: 20,
                    offset: const Offset(0, 6),
                  ),
                ],
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
                    decoration: BoxDecoration(
                      color: colors.primary.withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(11),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.chat_bubble_outline_rounded, size: 17, color: colors.primary),
                        const SizedBox(width: 7),
                        Text(
                          'Chat',
                          style: Theme.of(context).textTheme.labelLarge?.copyWith(color: colors.onSurface),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 5),
                  Tooltip(
                    message: 'Projects',
                    child: TextButton.icon(
                      key: const ValueKey<String>('projects-button'),
                      onPressed: projectsOpen ? null : openProjects,
                      icon: const Icon(Icons.folder_open_rounded, size: 18),
                      label: const Text('Projects'),
                      style: TextButton.styleFrom(
                        foregroundColor: colors.onSurface,
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                      ),
                    ),
                  ),
                  Container(
                    width: 1,
                    height: 24,
                    margin: const EdgeInsets.symmetric(horizontal: 5),
                    color: MyAgentTokens.border,
                  ),
                  _utilityButton(
                    tooltip: 'Providers',
                    keyName: 'providers-button',
                    icon: Icons.tune_rounded,
                    onPressed: providersOpen ? null : openProviders,
                  ),
                  _utilityButton(
                    tooltip: 'Task history',
                    keyName: 'task-history-button',
                    icon: Icons.history_rounded,
                    onPressed: historyOpen ? null : openTaskHistory,
                  ),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}

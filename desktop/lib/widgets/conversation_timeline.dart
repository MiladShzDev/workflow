import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';

/// Renders the persisted turns for the currently selected conversation.
///
/// This widget is presentation-only: it never creates messages or infers a
/// successful assistant response from task status.
class ConversationTimeline extends StatelessWidget {
  const ConversationTimeline({
    super.key,
    required this.messages,
    this.isLoading = false,
    this.error,
    this.onRetry,
    this.expand = false,
    this.showEmptyState = true,
    this.isAssistantLoading = false,
    this.proposals = const [],
    this.onProposalDecision,
  });

  final List<Map<String, dynamic>> messages;
  final bool isLoading;
  final String? error;
  final VoidCallback? onRetry;
  final bool expand;
  final bool showEmptyState;
  final bool isAssistantLoading;
  final List<Map<String, dynamic>> proposals;
  final Future<void> Function(Map<String, dynamic>, String)? onProposalDecision;

  @override
  Widget build(BuildContext context) {
    if (isLoading) {
      return const SizedBox(
        key: ValueKey<String>('conversation-loading'),
        height: 120,
        child: Center(child: CircularProgressIndicator()),
      );
    }

    if (error != null) {
      return Container(
        key: const ValueKey<String>('conversation-error'),
        width: double.infinity,
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: MyAgentTokens.surface,
          border: Border.all(color: MyAgentTokens.border),
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(Icons.cloud_off_outlined, size: 20),
            const SizedBox(height: 8),
            Text(error!, style: Theme.of(context).textTheme.bodyMedium),
            if (onRetry != null) ...[
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerRight,
                child: TextButton.icon(
                  onPressed: onRetry,
                  icon: const Icon(Icons.refresh_rounded, size: 16),
                  label: const Text('Retry'),
                ),
              ),
            ],
          ],
        ),
      );
    }

    if (messages.isEmpty && proposals.isEmpty && !isAssistantLoading) {
      if (!showEmptyState) return const SizedBox.expand();
      return Column(
        key: const ValueKey<String>('conversation-empty'),
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            'Your conversation will appear here',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodySmall,
          ),
          Text(
            'Send a message below to get started.',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      );
    }

    return Container(
      key: const ValueKey<String>('conversation-timeline'),
      margin: const EdgeInsets.only(top: 16),
      width: double.infinity,
      constraints: expand ? const BoxConstraints() : const BoxConstraints(maxHeight: 360),
      decoration: BoxDecoration(
        color: MyAgentTokens.glass,
        border: Border.all(color: MyAgentTokens.border),
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      ),
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(12, 12, 26, 12),
        shrinkWrap: !expand,
        itemCount: messages.length + proposals.length + (isAssistantLoading ? 1 : 0),
        separatorBuilder: (_, _) => const SizedBox(height: 12),
        itemBuilder: (context, index) {
          if (index >= messages.length && index < messages.length + proposals.length) {
            final proposal = proposals[index - messages.length];
            return _ComputerUseProposalCard(
              proposal: proposal,
              onDecision: onProposalDecision == null ? null : (decision) => onProposalDecision!(proposal, decision),
            );
          }
          if (isAssistantLoading && index == messages.length + proposals.length) {
            return const _AssistantResponseLoadingIndicator();
          }
          final message = messages[index];
          final isUser = message['role'] == 'user';
          final text = message['content'] as String? ?? '';

          return Align(
            alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 620),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
                decoration: BoxDecoration(
                  color: isUser
                      ? MyAgentTokens.primary.withValues(alpha: 0.12)
                      : MyAgentTokens.surfaceRaised,
                  border: Border.all(
                    color: isUser
                        ? MyAgentTokens.primary.withValues(alpha: 0.25)
                        : MyAgentTokens.border,
                  ),
                  borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    SelectableText(
                      text,
                      key: ValueKey<String>('conversation-message-$index'),
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                            height: 1.45,
                          ),
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}



class _ComputerUseProposalCard extends StatelessWidget {
  const _ComputerUseProposalCard({required this.proposal, this.onDecision});
  final Map<String, dynamic> proposal;
  final ValueChanged<String>? onDecision;

  @override
  Widget build(BuildContext context) {
    final status = proposal['status']?.toString() ?? 'unknown';
    final action = proposal['action']?.toString() ?? 'unknown';
    final parameters = proposal['parameters'];
    final pending = status == 'pending_approval';
    return Align(
      alignment: Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 620),
        child: Card(
          key: ValueKey<String>('computer-use-proposal-${proposal['proposal_id']}'),
          color: MyAgentTokens.surfaceRaised,
          shape: RoundedRectangleBorder(side: BorderSide(color: MyAgentTokens.border), borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge)),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                const Icon(Icons.desktop_windows_outlined, size: 18),
                const SizedBox(width: 8),
                const Expanded(child: Text('Computer Use action proposal', style: TextStyle(fontWeight: FontWeight.w600))),
                Text(status, style: Theme.of(context).textTheme.labelSmall),
              ]),
              const SizedBox(height: 10),
              Text(action, style: Theme.of(context).textTheme.titleSmall),
              const SizedBox(height: 6),
              SelectableText(parameters is Map ? parameters.toString() : '{}'),
              const SizedBox(height: 8),
              const Text('Approval records your decision only. No OS action will run in this milestone.'),
              if (pending) ...[
                const SizedBox(height: 10),
                Wrap(spacing: 8, children: [
                  OutlinedButton(onPressed: onDecision == null ? null : () => onDecision!('rejected'), child: const Text('Reject')),
                  FilledButton(onPressed: onDecision == null ? null : () => onDecision!('approved'), child: const Text('Approve action')),
                ]),
              ],
            ]),
          ),
        ),
      ),
    );
  }
}

class _AssistantResponseLoadingIndicator extends StatefulWidget {
  const _AssistantResponseLoadingIndicator();

  @override
  State<_AssistantResponseLoadingIndicator> createState() =>
      _AssistantResponseLoadingIndicatorState();
}

class _AssistantResponseLoadingIndicatorState
    extends State<_AssistantResponseLoadingIndicator>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1050),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerLeft,
      child: Row(
        key: const ValueKey<String>('assistant-response-loading'),
        mainAxisSize: MainAxisSize.min,
        children: [
          for (var index = 0; index < 3; index++) ...[
            if (index > 0) const SizedBox(width: 5),
            AnimatedBuilder(
              animation: _controller,
              builder: (context, child) {
                final phase = (_controller.value * 3 - index).abs();
                final intensity = 1 - phase.clamp(0.0, 1.0).toDouble();
                return Transform.translate(
                  offset: Offset(0, -3 * intensity),
                  child: Opacity(
                    opacity: 0.35 + (0.65 * intensity),
                    child: child,
                  ),
                );
              },
              child: Container(
                width: 6,
                height: 6,
                decoration: const BoxDecoration(
                  color: MyAgentTokens.primaryBright,
                  shape: BoxShape.circle,
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

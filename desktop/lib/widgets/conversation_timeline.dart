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
  });

  final List<Map<String, dynamic>> messages;
  final bool isLoading;
  final String? error;
  final VoidCallback? onRetry;
  final bool expand;
  final bool showEmptyState;
  final bool isAssistantLoading;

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

    if (messages.isEmpty && !isAssistantLoading) {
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
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: MyAgentTokens.glass,
        border: Border.all(color: MyAgentTokens.border),
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      ),
      child: ListView.separated(
        shrinkWrap: !expand,
        itemCount: messages.length + (isAssistantLoading ? 1 : 0),
        separatorBuilder: (_, _) => const SizedBox(height: 12),
        itemBuilder: (context, index) {
          if (isAssistantLoading && index == messages.length) {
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
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 620),
        child: Container(
          key: const ValueKey<String>('assistant-response-loading'),
          padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 12),
          decoration: BoxDecoration(
            color: MyAgentTokens.primary.withValues(alpha: 0.08),
            borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
            border: Border.all(
              color: MyAgentTokens.primaryBright.withValues(alpha: 0.24),
            ),
            boxShadow: [
              BoxShadow(
                color: MyAgentTokens.primary.withValues(alpha: 0.10),
                blurRadius: 18,
                spreadRadius: 1,
              ),
            ],
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const SizedBox(
                width: 16,
                height: 16,
                child: CircularProgressIndicator(
                  strokeWidth: 2.2,
                  valueColor: AlwaysStoppedAnimation<Color>(
                    MyAgentTokens.primaryBright,
                  ),
                  backgroundColor: Color(0x332A8A9C),
                ),
              ),
              const SizedBox(width: 13),
              for (var index = 0; index < 3; index++) ...[
                if (index > 0) const SizedBox(width: 5),
                AnimatedBuilder(
                  animation: _controller,
                  builder: (context, child) {
                    final phase = (_controller.value * 3 - index).abs();
                    final intensity =
                        1 - phase.clamp(0.0, 1.0).toDouble();
                    return Transform.translate(
                      offset: Offset(0, -3 * intensity),
                      child: Opacity(
                        opacity: 0.35 + (0.65 * intensity),
                        child: child,
                      ),
                    );
                  },
                  child: Container(
                    width: 5,
                    height: 5,
                    decoration: const BoxDecoration(
                      color: MyAgentTokens.primaryBright,
                      shape: BoxShape.circle,
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

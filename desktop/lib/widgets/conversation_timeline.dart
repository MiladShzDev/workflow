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
  });

  final List<Map<String, dynamic>> messages;
  final bool isLoading;
  final String? error;
  final VoidCallback? onRetry;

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

    if (messages.isEmpty) {
      return Container(
        key: const ValueKey<String>('conversation-empty'),
        width: double.infinity,
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 22),
        decoration: BoxDecoration(
          color: MyAgentTokens.glass,
          border: Border.all(color: MyAgentTokens.border),
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
        ),
        child: const Column(
          children: [
            Icon(Icons.forum_outlined, size: 24, color: MyAgentTokens.textMuted),
            SizedBox(height: 8),
            Text(
              'Your conversation will appear here',
              textAlign: TextAlign.center,
              style: TextStyle(fontWeight: FontWeight.w600),
            ),
            SizedBox(height: 4),
            Text(
              'Send a message below to get started.',
              textAlign: TextAlign.center,
              style: TextStyle(color: MyAgentTokens.textMuted, fontSize: 12),
            ),
          ],
        ),
      );
    }

    return Container(
      key: const ValueKey<String>('conversation-timeline'),
      width: double.infinity,
      constraints: const BoxConstraints(maxHeight: 360),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: MyAgentTokens.glass,
        border: Border.all(color: MyAgentTokens.border),
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      ),
      child: ListView.separated(
        shrinkWrap: true,
        itemCount: messages.length,
        separatorBuilder: (_, _) => const SizedBox(height: 12),
        itemBuilder: (context, index) {
          final message = messages[index];
          final role = message['role'] == 'user' ? 'You' : 'MyAgent';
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
                    Text(
                      role,
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                            fontWeight: FontWeight.w700,
                            color: isUser ? MyAgentTokens.primary : Colors.white70,
                          ),
                    ),
                    const SizedBox(height: 5),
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

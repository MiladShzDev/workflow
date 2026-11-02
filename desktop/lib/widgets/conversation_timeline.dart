import 'dart:convert';
import 'dart:typed_data';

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
    this.onProposalExecute,
    this.onProposalRefresh,
    this.onProposalCancel,
    this.executionStates = const {},
    this.executingProposalIds = const {},
    this.cancellingProposalIds = const {},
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
  final Future<void> Function(Map<String, dynamic>)? onProposalExecute;
  final Future<void> Function(Map<String, dynamic>)? onProposalRefresh;
  final Future<void> Function(Map<String, dynamic>)? onProposalCancel;
  final Map<String, Map<String, dynamic>> executionStates;
  final Set<String> executingProposalIds;
  final Set<String> cancellingProposalIds;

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
              onExecute: onProposalExecute == null ? null : () => onProposalExecute!(proposal),
              onRefresh: onProposalRefresh == null ? null : () => onProposalRefresh!(proposal),
              onCancel: onProposalCancel == null ? null : () => onProposalCancel!(proposal),
              executionState: executionStates[proposal['proposal_id']?.toString()],
              isExecuting: executingProposalIds.contains(proposal['proposal_id']?.toString()),
              isCancelling: cancellingProposalIds.contains(proposal['proposal_id']?.toString()),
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
  const _ComputerUseProposalCard({
    required this.proposal,
    this.onDecision,
    this.onExecute,
    this.onRefresh,
    this.onCancel,
    this.executionState,
    this.isExecuting = false,
    this.isCancelling = false,
  });
  final Map<String, dynamic> proposal;
  final ValueChanged<String>? onDecision;
  final VoidCallback? onExecute;
  final VoidCallback? onRefresh;
  final VoidCallback? onCancel;
  final Map<String, dynamic>? executionState;
  final bool isExecuting;
  final bool isCancelling;

  @override
  Widget build(BuildContext context) {
    final proposalStatus = proposal['status']?.toString() ?? 'unknown';
    final executionStatus = executionState?['status']?.toString();
    final status = executionStatus ?? proposalStatus;
    final action = proposal['action']?.toString() ?? 'unknown';
    final parameters = proposal['parameters'];
    final pending = proposalStatus == 'pending_approval';
    final approved = proposalStatus == 'approved' && executionState == null;
    final terminal = const {'succeeded', 'failed', 'unknown', 'disabled', 'cancelled', 'not_found', 'conflict', 'request_failed'};
    final resultCode = executionState?['result_code'] ?? proposal['execution_result_code'];
    final resultData = executionState?['result_data'] ?? proposal['execution_result_data'];
    Uint8List? observationBytes;
    if (resultData is Map &&
        resultData['mime_type'] == 'image/png' &&
        resultData['image_base64'] is String) {
      final encodedImage = resultData['image_base64'] as String;
      // The Backend caps the complete canonical result payload. Apply a
      // separate UI-side bound before allocating decoded image memory.
      const maxEncodedImageLength = 12 * 1024 * 1024;
      const maxDecodedImageBytes = 8 * 1024 * 1024;
      if (encodedImage.length <= maxEncodedImageLength) {
        try {
          final decodedImage = base64Decode(encodedImage);
          const pngSignature = [137, 80, 78, 71, 13, 10, 26, 10];
          final hasPngSignature = decodedImage.length >= pngSignature.length &&
              List<int>.generate(
                pngSignature.length,
                (index) => decodedImage[index],
              ).toString() ==
                  pngSignature.toString();
          if (decodedImage.length <= maxDecodedImageBytes &&
              hasPngSignature) {
            observationBytes = decodedImage;
          }
        } on FormatException {
          observationBytes = null;
        }
      }
    }
    final statusLabel = switch (status) {
      'disabled' => 'Execution disabled by backend',
      'busy' => 'Execution busy',
      'succeeded' => 'Execution succeeded',
      'failed' => 'Execution failed',
      'unknown' || 'request_failed' => 'Execution outcome unknown — do not retry',
      'executing' => 'Executing',
      'cancellation_confirmed' => 'Cancellation confirmed — outcome unknown',
      'cancellation_unconfirmed' => 'Cancellation unconfirmed — outcome unknown',
      'cancellation_requested' => 'Cancellation requested — outcome unknown',
      'cancelled' => 'Execution cancelled',
      'not_found' => 'Proposal not found',
      'conflict' => 'Execution conflict',
      _ => status,
    };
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
                Flexible(child: Text(statusLabel, textAlign: TextAlign.end, style: Theme.of(context).textTheme.labelSmall)),
              ]),
              const SizedBox(height: 10),
              Text(action, style: Theme.of(context).textTheme.titleSmall),
              const SizedBox(height: 6),
              SelectableText(parameters is Map ? parameters.toString() : '{}'),
              if (resultCode is String && resultCode.isNotEmpty) ...[
                const SizedBox(height: 8),
                SelectableText('Result code: $resultCode', style: Theme.of(context).textTheme.bodySmall),
              ],
              if (resultData is Map && resultData.isNotEmpty) ...[
                const SizedBox(height: 8),
                const Text('Execution details', style: TextStyle(fontWeight: FontWeight.w600)),
                for (final entry in resultData.entries)
                  if (entry.key != 'image_base64')
                    SelectableText('${entry.key}: ${entry.value}', style: Theme.of(context).textTheme.bodySmall),
              ],
              if (observationBytes != null) ...[
                const SizedBox(height: 8),
                const Text('Screen observation', style: TextStyle(fontWeight: FontWeight.w600)),
                ClipRRect(
                  borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
                  child: Image.memory(
                    observationBytes,
                    fit: BoxFit.contain,
                    gaplessPlayback: true,
                    errorBuilder: (_, _, _) => const Text('Screen observation could not be displayed.'),
                  ),
                ),
              ],
              if (pending) ...[
                const SizedBox(height: 10),
                const Text('Approval records your decision only. Execution requires a separate explicit action.'),
                const SizedBox(height: 10),
                Wrap(spacing: 8, children: [
                  OutlinedButton(onPressed: onDecision == null ? null : () => onDecision!('rejected'), child: const Text('Reject')),
                  FilledButton(onPressed: onDecision == null ? null : () => onDecision!('approved'), child: const Text('Approve action')),
                ]),
              ],
              if (approved) ...[
                const SizedBox(height: 10),
                FilledButton.icon(
                  key: ValueKey<String>('execute-computer-use-${proposal['proposal_id']}'),
                  onPressed: isExecuting ? null : onExecute,
                  icon: const Icon(Icons.play_arrow_rounded, size: 18),
                  label: const Text('Execute approved action'),
                ),
              ],
              if (isExecuting) ...[
                const SizedBox(height: 10),
                const Row(children: [
                  SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                  SizedBox(width: 8),
                  Text('Submitting execution request…'),
                ]),
              ],
              if ((status == 'executing' || status == 'busy' ||
                      status == 'cancellation_confirmed' ||
                      status == 'cancellation_unconfirmed') &&
                  (onRefresh != null || onCancel != null)) ...[
                const SizedBox(height: 8),
                Wrap(spacing: 8, children: [
                  if (onRefresh != null)
                    TextButton.icon(
                      onPressed: onRefresh,
                      icon: const Icon(Icons.refresh_rounded, size: 16),
                      label: const Text('Refresh execution status'),
                    ),
                  if (status == 'executing' && onCancel != null)
                    OutlinedButton.icon(
                      key: ValueKey<String>('cancel-computer-use-${proposal['proposal_id']}'),
                      onPressed: isCancelling ? null : onCancel,
                      icon: isCancelling
                          ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Icon(Icons.stop_circle_outlined, size: 16),
                      label: Text(isCancelling ? 'Requesting cancellation…' : 'Cancel action'),
                    ),
                ]),
              ],
              if (status == 'cancellation_requested' || status == 'cancellation_confirmed' || status == 'cancellation_unconfirmed') ...[
                const SizedBox(height: 6),
                Text('Cancellation does not prove that an OS side effect was rolled back. The final outcome remains unknown until status is refreshed.', style: Theme.of(context).textTheme.bodySmall),
              ],
              if (terminal.contains(status)) ...[
                const SizedBox(height: 8),
                Text(
                  status == 'unknown' || status == 'request_failed'
                      ? 'The action may have taken effect. Do not submit it again.'
                      : 'Execution cannot be automatically repeated.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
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

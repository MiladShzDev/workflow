import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' show PointMode;

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';
import 'package:flutter/services.dart';

import '../design_system/myagent_tokens.dart';
import '../services/computer_use_operation_runner.dart';
import '../services/chat_image_asset_service.dart';
import '../services/computer_use_operation_service.dart';

TextDirection _conversationTextDirection(
  List<Map<String, dynamic>> messages,
) {
  final userTexts = messages
      .where((message) => message['role'] == 'user')
      .map((message) => message['content']?.toString() ?? '')
      .where((text) => text.trim().isNotEmpty)
      .toList();
  final texts = userTexts.isNotEmpty
      ? userTexts
      : messages.map((message) => message['content']?.toString() ?? '');

  var rightToLeftCharacters = 0;
  var leftToRightCharacters = 0;
  final rightToLeftPattern = RegExp(
    r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]',
  );

  for (final text in texts) {
    rightToLeftCharacters += rightToLeftPattern.allMatches(text).length;
    for (final codeUnit in text.codeUnits) {
      if ((codeUnit >= 0x0041 && codeUnit <= 0x005A) ||
          (codeUnit >= 0x0061 && codeUnit <= 0x007A) ||
          (codeUnit >= 0x00C0 && codeUnit <= 0x024F)) {
        leftToRightCharacters++;
      }
    }
  }

  return rightToLeftCharacters > leftToRightCharacters
      ? TextDirection.rtl
      : TextDirection.ltr;
}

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
    this.isImageGenerationLoading = false,
    this.imageGenerationRequestId,
    this.imageGenerationProgress,
    this.proposals = const [],
    this.operations = const [],
    this.onOperationDecision,
    this.localOllamaProviderIds = const {},
    this.apiVisionProviderModels = const {},
    this.onOperationContinue,
    this.decidingOperationIds = const {},
    this.executingOperationIds = const {},
    this.onProposalDecision,
    this.onProposalExecute,
    this.onProposalRefresh,
    this.onProposalCancel,
    this.executionStates = const {},
    this.executingProposalIds = const {},
    this.cancellingProposalIds = const {},
    this.conversationId,
    this.onEditUserMessage,
  });

  final List<Map<String, dynamic>> messages;
  final bool isLoading;
  final String? error;
  final VoidCallback? onRetry;
  final bool expand;
  final bool showEmptyState;
  final bool isAssistantLoading;
  final bool isImageGenerationLoading;
  final String? imageGenerationRequestId;
  final String? imageGenerationProgress;
  final List<Map<String, dynamic>> proposals;
  final List<Map<String, dynamic>> operations;
  final Future<void> Function(Map<String, dynamic>, String, bool, bool, bool)?
  onOperationDecision;
  final Set<String> localOllamaProviderIds;
  final Set<String> apiVisionProviderModels;
  final Future<void> Function(Map<String, dynamic>)? onOperationContinue;
  final Set<String> decidingOperationIds;
  final Set<String> executingOperationIds;
  final Future<void> Function(Map<String, dynamic>, String)? onProposalDecision;
  final Future<void> Function(Map<String, dynamic>)? onProposalExecute;
  final Future<void> Function(Map<String, dynamic>)? onProposalRefresh;
  final Future<void> Function(Map<String, dynamic>)? onProposalCancel;
  final Map<String, Map<String, dynamic>> executionStates;
  final Set<String> executingProposalIds;
  final Set<String> cancellingProposalIds;
  final String? conversationId;
  final Future<bool> Function(Map<String, dynamic>, String)?
  onEditUserMessage;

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

    if (messages.isEmpty &&
        proposals.isEmpty &&
        operations.isEmpty &&
        !isAssistantLoading) {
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

    final conversationTextDirection = _conversationTextDirection(messages);
    final isRightToLeftConversation =
        conversationTextDirection == TextDirection.rtl;

    final hasCompletedImageForActiveRequest =
        imageGenerationRequestId != null &&
        messages.any(
          (message) =>
              message['role'] == 'assistant' &&
              message['request_id'] == imageGenerationRequestId &&
              (message['image_asset_id'] is String ||
                  (message['content'] is String &&
                      (message['content'] as String).contains(
                        '[MYAGENT_IMAGE_ASSET:',
                      ))),
        );
    final showImageGenerationPlaceholder =
        isImageGenerationLoading && !hasCompletedImageForActiveRequest;
    final showGenericLoading =
        isAssistantLoading && !isImageGenerationLoading;

    return Container(
      key: const ValueKey<String>('conversation-timeline'),
      margin: const EdgeInsets.only(top: 16),
      width: double.infinity,
      constraints: expand
          ? const BoxConstraints()
          : const BoxConstraints(maxHeight: 360),
      decoration: BoxDecoration(
        color: MyAgentTokens.glass,
        border: Border.all(color: MyAgentTokens.border),
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      ),
      child: ListView.separated(
        padding: const EdgeInsets.fromLTRB(12, 12, 26, 12),
        shrinkWrap: !expand,
        itemCount:
            messages.length +
            operations.length +
            proposals.length +
            (showImageGenerationPlaceholder ? 1 : 0) +
            (showGenericLoading ? 1 : 0),
        separatorBuilder: (_, _) => const SizedBox(height: 12),
        itemBuilder: (context, index) {
          if (index >= messages.length &&
              index < messages.length + operations.length) {
            final operation = operations[index - messages.length];
            final operationId = operation['operation_id']?.toString() ?? '';
            return _ComputerUseOperationCard(
              operation: operation,
              onDecision: onOperationDecision == null
                  ? null
                  : (decision, visualConsent, modelConsent, apiConsent) =>
                        onOperationDecision!(
                          operation,
                          decision,
                          visualConsent,
                          modelConsent,
                          apiConsent,
                        ),
              supportsLocalVisionModel: localOllamaProviderIds.contains(
                operation['provider_id'],
              ),
              supportsApiVisionModel: apiVisionProviderModels.contains(
                '${operation['provider_id']}::${operation['model_id']}',
              ),
              isDeciding: decidingOperationIds.contains(operationId),
              onContinue: onOperationContinue == null
                  ? null
                  : () => onOperationContinue!(operation),
              isExecuting: executingOperationIds.contains(operationId),
            );
          }
          final proposalStart = messages.length + operations.length;
          if (index >= proposalStart &&
              index < proposalStart + proposals.length) {
            final proposal = proposals[index - proposalStart];
            return _ComputerUseProposalCard(
              proposal: proposal,
              onDecision: onProposalDecision == null
                  ? null
                  : (decision) => onProposalDecision!(proposal, decision),
              onExecute: onProposalExecute == null
                  ? null
                  : () => onProposalExecute!(proposal),
              onRefresh: onProposalRefresh == null
                  ? null
                  : () => onProposalRefresh!(proposal),
              onCancel: onProposalCancel == null
                  ? null
                  : () => onProposalCancel!(proposal),
              executionState:
                  executionStates[proposal['proposal_id']?.toString()],
              isExecuting: executingProposalIds.contains(
                proposal['proposal_id']?.toString(),
              ),
              isCancelling: cancellingProposalIds.contains(
                proposal['proposal_id']?.toString(),
              ),
            );
          }
          final loadingSlotIndex =
              messages.length + operations.length + proposals.length;
          if (showImageGenerationPlaceholder && index == loadingSlotIndex) {
            return AnimatedSwitcher(
              duration: const Duration(milliseconds: 420),
              switchInCurve: Curves.easeOutCubic,
              switchOutCurve: Curves.easeInCubic,
              child: Center(
                key: ValueKey<String>(
                  'image-generation-placeholder-center-${imageGenerationRequestId ?? 'active'}',
                ),
                child: Transform.translate(
                  offset: const Offset(7, 0),
                  child: _ImageGenerationPlaceholder(
                    key: ValueKey<String>(
                      'image-generation-placeholder-${imageGenerationRequestId ?? 'active'}',
                    ),
                  ),
                ),
              ),
            );
          }
          if (showGenericLoading &&
              index ==
                  loadingSlotIndex +
                      (showImageGenerationPlaceholder ? 1 : 0)) {
            return const _AssistantResponseLoadingIndicator();
          }
          final message = messages[index];
          final isUser = message['role'] == 'user';
          final rawText = message['content'] as String? ?? '';
          final marker = RegExp(
            r'\[MYAGENT_IMAGE_ASSET:(ast_[A-Za-z0-9_-]{32})\]',
          ).firstMatch(rawText);
          final imageAssetId =
              message['image_asset_id']?.toString() ?? marker?.group(1);
          final text = rawText
              .replaceAll(
                RegExp(r'\n?\n?\[MYAGENT_IMAGE_ASSET:ast_[A-Za-z0-9_-]{32}\]'),
                '',
              )
              .trim();
          final displayText = const {
            'Image generated. Save it to keep it in your local image library.',
            'Image edit completed. Save it to keep it in your local image library.',
          }.contains(text)
              ? ''
              : text;
          final rawImageBytes = message['image_bytes'];
          final imageBytes = rawImageBytes is List && rawImageBytes.isNotEmpty
              ? Uint8List.fromList(rawImageBytes.cast<int>())
              : null;

          final messageWidget = Align(
            alignment: isRightToLeftConversation
                ? Alignment.centerRight
                : Alignment.centerLeft,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 620),
              child: imageAssetId != null && !isUser
                  ? Column(
                      crossAxisAlignment: isRightToLeftConversation
                          ? CrossAxisAlignment.end
                          : CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        _ConversationImageAssetCard(
                          key: ValueKey<String>(
                            'conversation-generated-image-card-$imageAssetId',
                          ),
                          assetId: imageAssetId,
                          requestId: message['request_id']?.toString(),
                          conversationId: conversationId,
                          initialBytes: imageBytes,
                        ),
                        if (displayText.isNotEmpty) ...[
                          const SizedBox(height: 8),
                          Container(
                            key: ValueKey<String>(
                              'conversation-message-bubble-$index',
                            ),
                            padding: const EdgeInsets.symmetric(
                              horizontal: 14,
                              vertical: 11,
                            ),
                            decoration: BoxDecoration(
                              color: MyAgentTokens.surfaceRaised,
                              border: Border.all(color: MyAgentTokens.border),
                              borderRadius: BorderRadius.circular(
                                MyAgentTokens.radiusLarge,
                              ),
                            ),
                            child: SelectableText(
                              displayText,
                              key: ValueKey<String>(
                                'conversation-message-$index',
                              ),
                              textDirection: conversationTextDirection,
                              textAlign: TextAlign.start,
                              style: Theme.of(
                                context,
                              ).textTheme.bodyMedium?.copyWith(height: 1.45),
                            ),
                          ),
                          _ConversationMessageActions(
                            key: ValueKey<String>('conversation-message-actions-$index'),
                            text: displayText,
                            textDirection: conversationTextDirection,
                          ),
                        ],
                      ],
                    )
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: isRightToLeftConversation
                          ? CrossAxisAlignment.end
                          : CrossAxisAlignment.start,
                      children: [
                        if (isUser && imageBytes != null)
                          ClipRRect(
                            key: ValueKey<String>(
                              'conversation-image-attachment-$index',
                            ),
                            borderRadius: BorderRadius.circular(14),
                            child: SizedBox(
                              width: 176,
                              height: 176,
                              child: Image.memory(
                                imageBytes,
                                fit: BoxFit.cover,
                                errorBuilder: (_, _, _) => const Center(
                                  child: Icon(
                                    Icons.broken_image_outlined,
                                    color: Colors.white70,
                                  ),
                                ),
                              ),
                            ),
                          ),
                        if (isUser && imageBytes != null && text.isNotEmpty)
                          const SizedBox(height: 8),
                        if (text.isNotEmpty) ...[
                          Container(
                            key: ValueKey<String>(
                              'conversation-message-bubble-$index',
                            ),
                            padding: const EdgeInsets.symmetric(
                              horizontal: 14,
                              vertical: 11,
                            ),
                            decoration: BoxDecoration(
                              color: isUser
                                  ? MyAgentTokens.primary.withValues(alpha: 0.12)
                                  : MyAgentTokens.surfaceRaised,
                              border: Border.all(
                                color: isUser
                                    ? MyAgentTokens.primary.withValues(alpha: 0.25)
                                    : MyAgentTokens.border,
                              ),
                              borderRadius: BorderRadius.circular(
                                MyAgentTokens.radiusLarge,
                              ),
                            ),
                            child: SelectableText(
                              text,
                              key: ValueKey<String>(
                                'conversation-message-$index',
                              ),
                              textDirection: conversationTextDirection,
                              textAlign: TextAlign.start,
                              style: Theme.of(
                                context,
                              ).textTheme.bodyMedium?.copyWith(height: 1.45),
                            ),
                          ),
                          _ConversationMessageActions(
                            key: ValueKey<String>('conversation-message-actions-$index'),
                            text: text,
                            textDirection: conversationTextDirection,
                            canEdit: isUser &&
                                message['message_id'] is String &&
                                message['image_bytes'] == null &&
                                message['model_context_content'] == null &&
                                !text.contains('[فایل ') &&
                                onEditUserMessage != null,
                            onEdit: isUser &&
                                    message['message_id'] is String &&
                                    message['image_bytes'] == null &&
                                    message['model_context_content'] == null &&
                                    !text.contains('[فایل ') &&
                                    onEditUserMessage != null
                                ? (updatedText) => onEditUserMessage!(
                                    message,
                                    updatedText,
                                  )
                                : null,
                          ),
                        ],
                      ],
                    ),
              ),
          );
          if (isImageGenerationLoading &&
              message['request_id'] == imageGenerationRequestId &&
              imageAssetId != null &&
              !isUser) {
            return AnimatedSwitcher(
              duration: const Duration(milliseconds: 420),
              switchInCurve: Curves.easeOutCubic,
              switchOutCurve: Curves.easeInCubic,
              child: KeyedSubtree(
                key: ValueKey<String>(
                  'conversation-generated-image-ready-$imageAssetId',
                ),
                child: messageWidget,
              ),
            );
          }
          return messageWidget;
        },
      ),
    );
  }
}

class _ConversationMessageActions extends StatefulWidget {
  const _ConversationMessageActions({
    super.key,
    required this.text,
    required this.textDirection,
    this.canEdit = false,
    this.onEdit,
  });

  final String text;
  final TextDirection textDirection;
  final bool canEdit;
  final Future<bool> Function(String)? onEdit;

  @override
  State<_ConversationMessageActions> createState() =>
      _ConversationMessageActionsState();
}

class _ConversationMessageActionsState
    extends State<_ConversationMessageActions> {
  late final TextEditingController _controller;
  bool _editing = false;
  bool _sending = false;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController(text: widget.text);
  }

  @override
  void didUpdateWidget(covariant _ConversationMessageActions oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (!_editing && oldWidget.text != widget.text) {
      _controller.text = widget.text;
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _copy() async {
    await Clipboard.setData(ClipboardData(text: widget.text));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('متن کپی شد'),
        duration: Duration(seconds: 1),
      ),
    );
  }

  Future<void> _sendEdit() async {
    final value = _controller.text.trim();
    if (value.isEmpty || _sending || widget.onEdit == null) return;
    setState(() => _sending = true);
    final saved = await widget.onEdit!(value);
    if (!mounted) return;
    setState(() {
      _sending = false;
      if (saved) _editing = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (_editing) {
      return SizedBox(
        key: const ValueKey<String>('conversation-inline-edit-editor'),
        width: double.infinity,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextField(
              key: const ValueKey<String>('conversation-inline-edit-field'),
              controller: _controller,
              minLines: 2,
              maxLines: 8,
              textDirection: widget.textDirection,
              enabled: !_sending,
              onChanged: (_) => setState(() {}),
              decoration: const InputDecoration(
                hintText: 'متن پیام را ویرایش کنید',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton.icon(
                  key: const ValueKey<String>('conversation-inline-edit-cancel'),
                  onPressed: _sending
                      ? null
                      : () => setState(() {
                          _editing = false;
                          _controller.text = widget.text;
                        }),
                  icon: const Icon(Icons.close_rounded, size: 16),
                  label: const Text('لغو'),
                ),
                const SizedBox(width: 8),
                FilledButton.icon(
                  key: const ValueKey<String>('conversation-inline-edit-send'),
                  onPressed: _sending || _controller.text.trim().isEmpty
                      ? null
                      : _sendEdit,
                  icon: _sending
                      ? const SizedBox(
                          width: 14,
                          height: 14,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.send_rounded, size: 16),
                  label: const Text('ارسال'),
                ),
              ],
            ),
          ],
        ),
      );
    }

    return Align(
      alignment: widget.textDirection == TextDirection.rtl
          ? Alignment.centerRight
          : Alignment.centerLeft,
      child: Wrap(
        spacing: 4,
        children: [
          IconButton(
            key: const ValueKey<String>('conversation-message-copy'),
            tooltip: 'کپی',
            visualDensity: VisualDensity.compact,
            onPressed: _copy,
            icon: const Icon(Icons.copy_rounded, size: 17),
          ),
          if (widget.canEdit)
            IconButton(
              key: const ValueKey<String>('conversation-message-edit'),
              tooltip: 'ویرایش',
              visualDensity: VisualDensity.compact,
              onPressed: () => setState(() {
                _controller.text = widget.text;
                _editing = true;
              }),
              icon: const Icon(Icons.edit_outlined, size: 17),
            ),
        ],
      ),
    );
  }
}

class _ImageGenerationPlaceholder extends StatefulWidget {
  const _ImageGenerationPlaceholder({super.key});

  @override
  State<_ImageGenerationPlaceholder> createState() =>
      _ImageGenerationPlaceholderState();
}

class _ImageGenerationPlaceholderState extends State<_ImageGenerationPlaceholder>
    with SingleTickerProviderStateMixin {
  static const int _particleCount = 2000;
  static const double _tau = math.pi * 2;
  static const double _phi = 0.6180339887;
  static const double _phi2 = 0.7548776662;
  late final List<Float32List> _shapes;
  late final Float32List _seeds;
  late final Ticker _ticker;
  late final ValueNotifier<double> _elapsedSeconds;

  static double _fraction(double value) => value - value.floorToDouble();

  Float32List _buildShape(List<double> Function(int) pointAt) {
    final points = Float32List(_particleCount * 3);
    for (var i = 0; i < _particleCount; i++) {
      final point = pointAt(i);
      final offset = i * 3;
      points[offset] = point[0];
      points[offset + 1] = point[1];
      points[offset + 2] = point[2];
    }
    return points;
  }

  List<Float32List> _buildShapes() {
    return [
      // Fibonacci sphere.
      _buildShape((i) {
        final y = 1 - 2 * (i + 0.5) / _particleCount;
        final radius = math.sqrt(1 - y * y);
        final theta = i * 2.399963;
        return [
          math.cos(theta) * radius * 0.86,
          y * 0.86,
          math.sin(theta) * radius * 0.86,
        ];
      }),
      // Torus.
      _buildShape((i) {
        final u = _tau * _fraction(i * _phi);
        final v = _tau * _fraction(i * _phi2);
        const majorRadius = 0.64;
        const minorRadius = 0.27;
        return [
          (majorRadius + minorRadius * math.cos(v)) * math.cos(u),
          minorRadius * math.sin(v) * 1.1,
          (majorRadius + minorRadius * math.cos(v)) * math.sin(u),
        ];
      }),
      // Undulating sheet.
      _buildShape((i) {
        final x = (_fraction(i * _phi) * 2 - 1) * 0.95;
        final z = (_fraction(i * _phi2) * 2 - 1) * 0.95;
        return [x, 0.24 * math.sin(4.2 * x) * math.cos(4.2 * z), z];
      }),
      // Trefoil knot.
      _buildShape((i) {
        final t = _tau * _fraction(i * _phi);
        final a = _tau * _fraction(i * _phi2 * 7.1);
        const scale = 0.27;
        return [
          (math.sin(t) + 2 * math.sin(2 * t)) * scale +
              math.cos(a) * 0.09,
          (math.cos(t) - 2 * math.cos(2 * t)) * scale +
              math.sin(a) * 0.09,
          -math.sin(3 * t) * scale + math.cos(a * 1.7) * 0.09,
        ];
      }),
    ];
  }

  @override
  void initState() {
    super.initState();
    _shapes = _buildShapes();
    _seeds = Float32List(_particleCount);
    for (var i = 0; i < _particleCount; i++) {
      _seeds[i] = _fraction(i * _phi2 + 0.31);
    }
    _elapsedSeconds = ValueNotifier<double>(0);
    _ticker = createTicker((elapsed) {
      _elapsedSeconds.value =
          elapsed.inMicroseconds / 1000000.0;
    })..start();
  }

  @override
  void dispose() {
    _ticker.dispose();
    _elapsedSeconds.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final width = math.min(380.0, constraints.maxWidth).toDouble();
        final radius = BorderRadius.circular(18);
        return Semantics(
          label: 'Generating image',
          liveRegion: true,
          child: SizedBox(
            key: const ValueKey<String>('image-generation-loading-frame'),
            width: width,
            child: AspectRatio(
              aspectRatio: 1,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: const Color(0xFF070812),
                  border: Border.all(
                    color: MyAgentTokens.glassFrame,
                    width: 1.2,
                  ),
                  borderRadius: radius,
                  boxShadow: [
                    BoxShadow(
                      color: MyAgentTokens.primary.withValues(alpha: 0.10),
                      blurRadius: 26,
                      spreadRadius: 1,
                    ),
                  ],
                ),
                child: ClipRRect(
                  borderRadius: radius,
                  child: ValueListenableBuilder<double>(
                    valueListenable: _elapsedSeconds,
                    builder: (context, elapsedSeconds, child) {
                      return CustomPaint(
                        key: const ValueKey<String>(
                          'image-generation-particle-field',
                        ),
                        painter: _ImageGenerationParticlePainter(
                          shapes: _shapes,
                          seeds: _seeds,
                          elapsedSeconds: elapsedSeconds,
                        ),
                      );
                    },
                  ),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

class _ImageGenerationParticlePainter extends CustomPainter {
  const _ImageGenerationParticlePainter({
    required this.shapes,
    required this.seeds,
    required this.elapsedSeconds,
  });

  final List<Float32List> shapes;
  final Float32List seeds;
  final double elapsedSeconds;

  static const int _hueBuckets = 24;
  static const int _depthBuckets = 3;
  static const double _cycleSeconds = 4.2;
  static const double _holdSeconds = 1.8;
  static const double _moveSeconds = 2.4;

  @override
  void paint(Canvas canvas, Size size) {
    final seconds = elapsedSeconds;
    final shapeIndex = (seconds / _cycleSeconds).floor();
    final localTime = seconds - shapeIndex * _cycleSeconds;
    final progress = localTime < _holdSeconds
        ? 0.0
        : ((localTime - _holdSeconds) / _moveSeconds)
              .clamp(0.0, 1.0)
              .toDouble();
    final rotationProgress = progress * 1.6;
    final shapeA = shapes[shapeIndex % shapes.length];
    final shapeB = shapes[(shapeIndex + 1) % shapes.length];

    final fadePaint = Paint()..color = const Color(0xFF070812);
    canvas.drawRect(Offset.zero & size, fadePaint);

    final haloRect = Offset.zero & size;
    final haloPaint = Paint()
      ..shader = RadialGradient(
        colors: [
          const Color.fromRGBO(150, 130, 255, 0.15),
          const Color.fromRGBO(150, 130, 255, 0.045),
          Colors.transparent,
        ],
        stops: const [0, 0.48, 1],
      ).createShader(haloRect);
    canvas.drawRect(haloRect, haloPaint);

    final buckets = List<List<Offset>>.generate(
      _hueBuckets * _depthBuckets,
      (_) => <Offset>[],
      growable: false,
    );
    final t = seconds;
    final angleY = t * 0.45;
    final angleX = 0.45 + 0.12 * math.sin(t * 0.3);
    final cosY = math.cos(angleY);
    final sinY = math.sin(angleY);
    final cosX = math.cos(angleX);
    final sinX = math.sin(angleX);
    final center = size.center(Offset.zero);
    final projectionRadius = size.width * 0.34;
    final unit = size.width / 360;

    for (var i = 0; i < seeds.length; i++) {
      final seed = seeds[i];
      final q = (rotationProgress - seed * 0.6).clamp(0.0, 1.0).toDouble();
      final eased = q * q * (3 - 2 * q);
      final burst =
          (1 + 0.35 * math.sin(math.pi * q) * (0.5 + seed)).toDouble();
      final offset = i * 3;
      final x = (shapeA[offset] +
              (shapeB[offset] - shapeA[offset]) * eased) *
          burst;
      final y = (shapeA[offset + 1] +
              (shapeB[offset + 1] - shapeA[offset + 1]) * eased) *
          burst;
      final z = (shapeA[offset + 2] +
              (shapeB[offset + 2] - shapeA[offset + 2]) * eased) *
          burst;

      final x1 = x * cosY + z * sinY;
      final z1 = -x * sinY + z * cosY;
      final y1 = y * cosX - z1 * sinX;
      final z2 = y * sinX + z1 * cosX;
      final perspective = 3 / (3 - z2);
      final px = center.dx + x1 * perspective * projectionRadius;
      final py = center.dy + y1 * perspective * projectionRadius;
      final depth = ((z2 + 1.2) / 2.4).clamp(0.0, 1.0).toDouble();
      final hue = ((200 + 160 * ((y1 + 1) / 2) + t * 14) % 360)
          .toDouble();
      final hueIndex = (hue / 360 * _hueBuckets).floor() % _hueBuckets;
      final depthIndex = (depth * _depthBuckets)
          .floor()
          .clamp(0, _depthBuckets - 1)
          .toInt();
      buckets[hueIndex * _depthBuckets + depthIndex].add(
        Offset(px, py),
      );
    }

    for (var hueIndex = 0; hueIndex < _hueBuckets; hueIndex++) {
      for (var depthIndex = 0;
          depthIndex < _depthBuckets;
          depthIndex++) {
        final points = buckets[hueIndex * _depthBuckets + depthIndex];
        if (points.isEmpty) continue;
        final depth = (depthIndex + 0.5) / _depthBuckets;
        final hue = (hueIndex * (360 / _hueBuckets)).toDouble();
        final paint = Paint()
          ..color = HSLColor.fromAHSL(
            0.25 + 0.6 * depth,
            hue,
            0.82,
            0.70,
          ).toColor()
          ..strokeWidth = (0.5 + 1.3 * depth) * unit * 2
          ..strokeCap = StrokeCap.round
          ..blendMode = BlendMode.plus;
        canvas.drawPoints(PointMode.points, points, paint);
      }
    }
  }

  @override
  bool shouldRepaint(covariant _ImageGenerationParticlePainter oldDelegate) =>
      oldDelegate.elapsedSeconds != elapsedSeconds;
}

class _ConversationImageAssetCard extends StatefulWidget {
  const _ConversationImageAssetCard({
    super.key,
    required this.assetId,
    required this.requestId,
    required this.conversationId,
    required this.initialBytes,
  });

  final String assetId;
  final String? requestId;
  final String? conversationId;
  final Uint8List? initialBytes;

  @override
  State<_ConversationImageAssetCard> createState() =>
      _ConversationImageAssetCardState();
}

class _ConversationImageAssetCardState
    extends State<_ConversationImageAssetCard> {
  late Future<Uint8List> _bytesFuture;
  bool _isHovering = false;
  bool _isSaving = false;

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  @override
  void didUpdateWidget(covariant _ConversationImageAssetCard oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.assetId != widget.assetId ||
        oldWidget.requestId != widget.requestId ||
        oldWidget.initialBytes != widget.initialBytes) {
      _refresh();
    }
  }

  void _refresh() {
    final requestId = widget.requestId;
    final conversationId = requestId == null ? null : widget.conversationId;
    final initialBytes = widget.initialBytes;
    _bytesFuture = initialBytes != null
        ? Future<Uint8List>.value(initialBytes)
        : ChatImageAssetService.getBytes(
            assetId: widget.assetId,
            requestId: requestId,
            conversationId: conversationId,
          );
  }

  String? _imageExtension(Uint8List bytes) {
    if (bytes.length >= 8 &&
        bytes[0] == 0x89 &&
        bytes[1] == 0x50 &&
        bytes[2] == 0x4e &&
        bytes[3] == 0x47 &&
        bytes[4] == 0x0d &&
        bytes[5] == 0x0a &&
        bytes[6] == 0x1a &&
        bytes[7] == 0x0a) {
      return 'png';
    }
    if (bytes.length >= 3 &&
        bytes[0] == 0xff &&
        bytes[1] == 0xd8 &&
        bytes[2] == 0xff) {
      return 'jpg';
    }
    if (bytes.length >= 12 &&
        bytes[0] == 0x52 &&
        bytes[1] == 0x49 &&
        bytes[2] == 0x46 &&
        bytes[3] == 0x46 &&
        bytes[8] == 0x57 &&
        bytes[9] == 0x45 &&
        bytes[10] == 0x42 &&
        bytes[11] == 0x50) {
      return 'webp';
    }
    return null;
  }

  Future<void> _saveToChosenPath(Uint8List bytes) async {
    if (_isSaving) return;
    final extension = _imageExtension(bytes);
    if (extension == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('The generated image format is unsupported.'),
        ),
      );
      return;
    }
    setState(() => _isSaving = true);
    try {
      final path = await FilePicker.saveFile(
        dialogTitle: 'Save generated image',
        fileName: 'myagent-generated-image.$extension',
        type: FileType.custom,
        allowedExtensions: [extension],
        bytes: bytes,
      );
      if (!mounted || path == null) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Image saved successfully.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Could not save image: $error')),
      );
    } finally {
      if (mounted) setState(() => _isSaving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Uint8List>(
      future: _bytesFuture,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return Container(
            key: const ValueKey<String>(
              'conversation-generated-image-unavailable',
            ),
            width: 320,
            height: 120,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: MyAgentTokens.surfaceInset,
              borderRadius: BorderRadius.circular(12),
            ),
            child: const Text(
              'Image is unavailable. It may have expired before being saved.',
              textAlign: TextAlign.center,
            ),
          );
        }
        if (!snapshot.hasData) {
          return const SizedBox(
            width: 320,
            height: 180,
            child: Center(child: CircularProgressIndicator()),
          );
        }
        final bytes = snapshot.data!;
        return LayoutBuilder(
          builder: (context, constraints) {
            final frameWidth = math.min(380.0, constraints.maxWidth).toDouble();
            final radius = BorderRadius.circular(18);
            return MouseRegion(
              onEnter: (_) {
                if (!_isHovering) setState(() => _isHovering = true);
              },
              onExit: (_) {
                if (_isHovering) setState(() => _isHovering = false);
              },
              child: SizedBox(
                key: ValueKey<String>(
                  'conversation-generated-image-frame-${widget.assetId}',
                ),
                width: frameWidth,
                child: AspectRatio(
                  aspectRatio: 1,
                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      color: MyAgentTokens.surfaceInset,
                      border: Border.all(
                        color: MyAgentTokens.glassFrame,
                        width: 1.2,
                      ),
                      borderRadius: radius,
                      boxShadow: [
                        BoxShadow(
                          color: MyAgentTokens.primary.withValues(alpha: 0.08),
                          blurRadius: 28,
                          spreadRadius: 1,
                        ),
                      ],
                    ),
                    child: ClipRRect(
                      borderRadius: radius,
                      child: Stack(
                        fit: StackFit.expand,
                        alignment: Alignment.topRight,
                        children: [
                          Image.memory(
                            bytes,
                            key: ValueKey<String>(
                              'conversation-generated-image-' + widget.assetId,
                            ),
                            fit: BoxFit.contain,
                            errorBuilder: (_, _, _) => const Center(
                              child: Icon(Icons.broken_image_outlined),
                            ),
                          ),
                          Positioned(
                            top: 8,
                            right: 8,
                            child: AnimatedOpacity(
                              opacity: _isHovering ? 1 : 0,
                              duration: const Duration(milliseconds: 140),
                              child: IgnorePointer(
                                ignoring: !_isHovering || _isSaving,
                                child: Material(
                                  color: Colors.black.withValues(alpha: 0.68),
                                  shape: const CircleBorder(),
                                  child: IconButton(
                                    key: ValueKey<String>(
                                      'save-generated-image-' + widget.assetId,
                                    ),
                                    tooltip: 'Save image as…',
                                    onPressed: () => _saveToChosenPath(bytes),
                                    icon: _isSaving
                                        ? const SizedBox(
                                            width: 18,
                                            height: 18,
                                            child: CircularProgressIndicator(
                                              strokeWidth: 2,
                                              color: Colors.white,
                                            ),
                                          )
                                        : const Icon(
                                            Icons.save_alt_rounded,
                                            color: Colors.white,
                                          ),
                                  ),
                                ),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }
}

class _ComputerUseOperationCard extends StatefulWidget {
  const _ComputerUseOperationCard({
    required this.operation,
    this.onDecision,
    required this.supportsLocalVisionModel,
    required this.supportsApiVisionModel,
    this.onContinue,
    this.isDeciding = false,
    this.isExecuting = false,
  });

  final Map<String, dynamic> operation;
  final void Function(
    String decision,
    bool visualConsent,
    bool modelConsent,
    bool apiConsent,
  )?
  onDecision;
  final bool supportsLocalVisionModel;
  final bool supportsApiVisionModel;
  final VoidCallback? onContinue;
  final bool isDeciding;
  final bool isExecuting;

  @override
  State<_ComputerUseOperationCard> createState() =>
      _ComputerUseOperationCardState();
}

class _ComputerUseOperationCardState extends State<_ComputerUseOperationCard> {
  bool _visualCaptureConsent = false;
  bool _visualModelProcessingConsent = false;
  bool _visualApiProcessingConsent = false;
  bool _contentPreviewLoading = false;
  String? _contentPreviewText;
  String? _contentPreviewError;
  String? _contentPreviewIdentity;

  @override
  void initState() {
    super.initState();
    _loadContentPreview();
  }

  @override
  void didUpdateWidget(covariant _ComputerUseOperationCard oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.operation['operation_id'] !=
            widget.operation['operation_id'] ||
        oldWidget.operation['operation_digest'] !=
            widget.operation['operation_digest'] ||
        oldWidget.operation['status'] != widget.operation['status']) {
      _visualCaptureConsent = false;
      _visualModelProcessingConsent = false;
      _visualApiProcessingConsent = false;
      _contentPreviewText = null;
      _contentPreviewError = null;
      _contentPreviewIdentity = null;
      _loadContentPreview();
    }
  }

  Future<void> _loadContentPreview() async {
    final operation = widget.operation;
    final envelope = operation['envelope'];
    final bindings = envelope is Map ? envelope['content_bindings'] : null;
    if (operation['status'] != 'awaiting_user_approval' ||
        bindings is! List ||
        bindings.isEmpty) {
      _contentPreviewLoading = false;
      return;
    }
    if (bindings.length != 1 || bindings.single is! Map) {
      _contentPreviewError = 'Only one exact text binding can be reviewed.';
      return;
    }
    final conversationId =
        operation['conversation_id'] ??
        (envelope is Map ? envelope['conversation_id'] : null);
    final operationId = operation['operation_id'];
    final identity =
        '$operationId|$conversationId|${operation['operation_digest']}';
    _contentPreviewIdentity = identity;
    if (conversationId is! String ||
        operationId is! String ||
        operation['operation_digest'] is! String) {
      _contentPreviewError =
          'Operation identity is unavailable; approval remains disabled.';
      return;
    }
    _contentPreviewLoading = true;
    try {
      final preview = await ComputerUseOperationService.previewContent(
        operationId: operationId,
        conversationId: conversationId,
      );
      if (!mounted || _contentPreviewIdentity != identity) return;
      final binding = bindings.single as Map;
      if (preview['operation_digest'] != operation['operation_digest'] ||
          preview['content_id'] != binding['content_id'] ||
          preview['sha256'] != binding['sha256'] ||
          preview['byte_length'] != binding['byte_length'] ||
          binding['media_type'] != 'text/plain' ||
          binding['encoding'] != 'utf-8' ||
          binding['binding_mode'] != 'exact' ||
          (preview['text'] as String).isEmpty) {
        throw const FormatException(
          'Operation content preview does not match the approved binding.',
        );
      }
      setState(() {
        _contentPreviewText = preview['text'] as String;
        _contentPreviewLoading = false;
        _contentPreviewError = null;
      });
    } catch (_) {
      if (!mounted || _contentPreviewIdentity != identity) return;
      setState(() {
        _contentPreviewLoading = false;
        _contentPreviewError =
            'The exact bound text could not be verified. Approval remains disabled.';
      });
    }
  }

  String _values(dynamic value) {
    if (value is! List) return 'None';
    final items = value.map((item) => item.toString()).toList(growable: false);
    return items.isEmpty ? 'None' : items.join(', ');
  }

  String _actionTargetDescription(dynamic value) {
    if (value is! Map) return 'Unavailable';
    if (value['kind'] == 'application' && value['application_id'] is String) {
      return 'Application ${value['application_id']}';
    }
    if (value['kind'] == 'semantic_element' &&
        value['role'] is String &&
        value['label'] is String &&
        value['identifier'] is String) {
      final label = (value['label'] as String).isEmpty
          ? 'no label'
          : '"${value['label']}"';
      final identifier = (value['identifier'] as String).isEmpty
          ? ''
          : ' (${value['identifier']})';
      return '${value['role']}: $label$identifier';
    }
    return 'Unrecognized target';
  }

  @override
  Widget build(BuildContext context) {
    final operation = widget.operation;
    final status = operation['status']?.toString() ?? 'unknown';
    final envelope = operation['envelope'];
    final intent = envelope is Map ? envelope['intent'] : null;
    final scope = envelope is Map ? envelope['scope'] : null;
    final visual = envelope is Map ? envelope['visual_observation'] : null;
    final consent = visual is Map ? visual['desktop_consent'] : null;
    final contentBindings = envelope is Map
        ? envelope['content_bindings']
        : null;
    final contentBindingsReviewable =
        contentBindings is List &&
        (contentBindings.isEmpty ||
            (_contentPreviewText != null &&
                _contentPreviewError == null &&
                !_contentPreviewLoading));
    final pending = status == 'awaiting_user_approval';
    final visualRequested =
        visual is Map && visual['local_capture_allowed'] == true;
    final visualGranted = consent is Map && consent['granted'] == true;
    final modelConsent = visual is Map ? visual['local_model_consent'] : null;
    final visualModelProcessingGranted =
        modelConsent is Map && modelConsent['granted'] == true;
    final apiConsent = visual is Map ? visual['api_model_consent'] : null;
    final visualApiProcessingGranted =
        apiConsent is Map &&
        apiConsent['granted'] == true &&
        apiConsent['provider_id'] == operation['provider_id'] &&
        apiConsent['model_id'] == operation['model_id'] &&
        apiConsent['destination_sha256'] is String &&
        RegExp(
          r'^[0-9a-f]{64}$',
        ).hasMatch(apiConsent['destination_sha256'] as String);
    final statusLabel = switch (status) {
      'awaiting_user_approval' => 'Awaiting your approval',
      'approved' =>
        widget.isExecuting ? 'Executing' : 'Approved — ready to continue',
      'executing' =>
        widget.isExecuting
            ? 'Executing'
            : 'Execution paused — inspect Action ledger',
      'rejected' => 'Rejected',
      'expired' => 'Approval expired',
      'verifying' => 'Verifying outcome',
      'succeeded' => 'Operation succeeded — independently verified',
      'failed' => 'Operation failed',
      'unknown' => 'Outcome unknown — do not replay',
      _ => status,
    };
    final goal = intent is Map
        ? intent['goal']?.toString() ?? 'Unavailable'
        : 'Unavailable';
    final successConditions = intent is Map
        ? intent['success_conditions']
        : null;
    final applicationTargets = scope is Map
        ? scope['application_targets']
        : null;
    final visualConsentEligible =
        visualRequested &&
        applicationTargets is List &&
        applicationTargets.length == 1 &&
        applicationTargets.single is String;
    final allowedEffects = scope is Map ? scope['allowed_effects'] : null;
    final allowedActions = scope is Map ? scope['allowed_action_types'] : null;
    final actionPlan = envelope is Map ? envelope['action_plan'] : null;
    final actionPlanReviewable =
        allowedActions is List &&
            (actionPlan is List &&
                actionPlan.length == allowedActions.length &&
                actionPlan.asMap().entries.every(
                  (entry) =>
                      entry.value is Map &&
                      entry.value['action_type'] == allowedActions[entry.key] &&
                      entry.value['target'] is Map,
                )) ||
        actionPlan == null &&
            allowedActions is List &&
            allowedActions.every(
              (action) =>
                  action == 'LAUNCH_APPLICATION' ||
                  action == 'FOCUS_APPLICATION',
            );
    final allowedPaths = scope is Map ? scope['allowed_paths'] : null;
    final maxActions = scope is Map
        ? scope['max_action_count']?.toString() ?? '—'
        : '—';
    final deadline = scope is Map
        ? scope['deadline_seconds']?.toString() ?? '—'
        : '—';
    final workspace = scope is Map
        ? scope['workspace_root_id']?.toString() ?? '—'
        : '—';
    final captureAllowed = visual is Map
        ? visual['local_capture_allowed']?.toString() ?? 'unknown'
        : 'unknown';
    final remoteAllowed = visual is Map
        ? visual['remote_provider_disclosure_allowed']?.toString() ?? 'unknown'
        : 'unknown';
    final actionLedger = operation['action_ledger'];
    final resumable = ComputerUseOperationRunner.canResume(operation);

    return Align(
      alignment: Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 620),
        child: Card(
          key: ValueKey<String>(
            'computer-use-operation-${operation['operation_id']}',
          ),
          color: MyAgentTokens.surfaceRaised,
          shape: RoundedRectangleBorder(
            side: BorderSide(color: MyAgentTokens.border),
            borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          ),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.task_alt_rounded, size: 18),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text(
                        'Computer Use Operation',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                    Flexible(
                      child: Text(
                        statusLabel,
                        textAlign: TextAlign.end,
                        style: Theme.of(context).textTheme.labelSmall,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(goal, style: Theme.of(context).textTheme.titleSmall),
                Text('Provider: ${operation['provider_id'] ?? 'Unavailable'}'),
                Text('Model: ${operation['model_id'] ?? 'Unavailable'}'),
                const SizedBox(height: 8),
                Text('Success conditions: ${_values(successConditions)}'),
                Text('Application targets: ${_values(applicationTargets)}'),
                Text('Allowed effects: ${_values(allowedEffects)}'),
                Text('Ordered Action types: ${_values(allowedActions)}'),
                const SizedBox(height: 4),
                const Text(
                  'Exact targets for approval',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
                if (actionPlan is List)
                  for (var index = 0; index < actionPlan.length; index++)
                    Text(
                      '${index + 1}. ${actionPlan[index] is Map ? actionPlan[index]['action_type'] ?? 'Action' : 'Action'} → ${_actionTargetDescription(actionPlan[index] is Map ? actionPlan[index]['target'] : null)}',
                    )
                else
                  const Text('Target plan unavailable.'),
                Text('Allowed workspace paths: ${_values(allowedPaths)}'),
                Text('Workspace identity: $workspace'),
                Text('Action limit: $maxActions'),
                Text('Operation deadline: $deadline seconds'),
                Text('Visual capture requested by proposal: $captureAllowed'),
                Text('Remote Provider visual disclosure: $remoteAllowed'),
                if (visualConsentEligible && !visualGranted && pending) ...[
                  const SizedBox(height: 8),
                  CheckboxListTile(
                    key: ValueKey<String>(
                      'visual-capture-consent-${operation['operation_id']}',
                    ),
                    contentPadding: EdgeInsets.zero,
                    value: _visualCaptureConsent,
                    onChanged: widget.isDeciding
                        ? null
                        : (value) {
                            setState(
                              () => _visualCaptureConsent = value == true,
                            );
                          },
                    controlAffinity: ListTileControlAffinity.leading,
                    title: const Text('Allow one local visual capture'),
                    subtitle: const Text(
                      'Optional and separate from Operation approval. MyAgent may capture one uniquely identified visible window of the listed application and keep it in memory for up to 30 seconds. This does not authorize sending the image to any model. macOS Screen Recording permission is also required.',
                    ),
                  ),
                ],
                if (visualConsentEligible &&
                    widget.supportsLocalVisionModel &&
                    _visualCaptureConsent &&
                    !visualModelProcessingGranted &&
                    pending) ...[
                  CheckboxListTile(
                    key: ValueKey<String>(
                      'visual-model-processing-consent-${operation['operation_id']}',
                    ),
                    contentPadding: EdgeInsets.zero,
                    value: _visualModelProcessingConsent,
                    onChanged: widget.isDeciding
                        ? null
                        : (value) {
                            setState(
                              () =>
                                  _visualModelProcessingConsent = value == true,
                            );
                          },
                    controlAffinity: ListTileControlAffinity.leading,
                    title: const Text(
                      'Allow the original Local vision model to process the captured image',
                    ),
                    subtitle: Text(
                      'Optional, separate consent for ${operation['model_id'] ?? 'the original model'}. Images are sent only to the local Ollama service; the model must report vision capability. API Providers and WebViews are not supported.',
                    ),
                  ),
                ],
                if (visualConsentEligible &&
                    widget.supportsApiVisionModel &&
                    _visualCaptureConsent &&
                    !visualApiProcessingGranted &&
                    pending) ...[
                  CheckboxListTile(
                    key: ValueKey<String>(
                      'visual-api-processing-consent-${operation['operation_id']}',
                    ),
                    contentPadding: EdgeInsets.zero,
                    value: _visualApiProcessingConsent,
                    onChanged: widget.isDeciding
                        ? null
                        : (value) {
                            setState(
                              () => _visualApiProcessingConsent = value == true,
                            );
                          },
                    controlAffinity: ListTileControlAffinity.leading,
                    title: const Text(
                      'Allow the exact API model to process the captured image',
                    ),
                    subtitle: Text(
                      'Optional remote disclosure to ${operation['provider_id']} / ${operation['model_id']}. The image leaves this device only for that provider and model through its supported API.',
                    ),
                  ),
                ],
                if (visualRequested && !visualConsentEligible && pending) ...[
                  const SizedBox(height: 6),
                  const Text(
                    'Visual Capture consent is unavailable because the Operation does not identify exactly one application target.',
                  ),
                ],
                if (visualGranted) ...[
                  const SizedBox(height: 6),
                  const Text(
                    'Visual Capture consent: explicitly granted for one visible application window and one frame.',
                  ),
                ],
                if (visualModelProcessingGranted) ...[
                  const SizedBox(height: 6),
                  const Text(
                    'Local model image-processing consent: explicitly granted for the original Provider and model.',
                  ),
                ],
                if (visualApiProcessingGranted) ...[
                  const SizedBox(height: 6),
                  const Text(
                    'API image-processing consent: explicitly granted for this exact Provider and model.',
                  ),
                ],
                if (contentBindings is List &&
                    contentBindings.isNotEmpty &&
                    pending) ...[
                  const SizedBox(height: 8),
                  const Text(
                    'Exact text to be entered',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                  if (_contentPreviewLoading)
                    const Text(
                      'Loading and verifying the exact text from the local Backend…',
                    )
                  else if (_contentPreviewText != null &&
                      _contentPreviewError == null)
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        border: Border.all(color: MyAgentTokens.border),
                        borderRadius: BorderRadius.circular(
                          MyAgentTokens.radiusSmall,
                        ),
                      ),
                      child: SelectableText(
                        _contentPreviewText!,
                        key: ValueKey<String>(
                          'operation-content-preview-${operation['operation_id']}',
                        ),
                      ),
                    )
                  else
                    Text(
                      _contentPreviewError ??
                          'The exact bound text is not available for review. Approval remains disabled.',
                    ),
                ],
                if (operation['expires_at'] is String) ...[
                  const SizedBox(height: 6),
                  Text(
                    'Approval expires: ${operation['expires_at']}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
                if (actionLedger is List && actionLedger.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  const Text(
                    'Action lifecycle',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                  for (final entry in actionLedger)
                    if (entry is Map)
                      Text(
                        'Action ${entry['sequence']?.toString() ?? '—'}: ${entry['action_type']?.toString() ?? 'unknown'} · ${entry['status']?.toString() ?? 'unknown'}',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                ],
                if (pending) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'One approval covers this bounded Operation. Visual Capture is a separate optional consent; neither decision bypasses Backend policy, target validation, or macOS TCC.',
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    children: [
                      OutlinedButton(
                        key: ValueKey<String>(
                          'reject-computer-use-operation-${operation['operation_id']}',
                        ),
                        onPressed:
                            widget.isDeciding || widget.onDecision == null
                            ? null
                            : () => widget.onDecision!(
                                'rejected',
                                false,
                                false,
                                false,
                              ),
                        child: const Text('Reject Operation'),
                      ),
                      FilledButton(
                        key: ValueKey<String>(
                          'approve-computer-use-operation-${operation['operation_id']}',
                        ),
                        onPressed:
                            widget.isDeciding ||
                                widget.onDecision == null ||
                                !contentBindingsReviewable ||
                                !actionPlanReviewable
                            ? null
                            : () => widget.onDecision!(
                                'approved',
                                _visualCaptureConsent,
                                _visualModelProcessingConsent,
                                _visualApiProcessingConsent,
                              ),
                        child: widget.isDeciding
                            ? const SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Text('Approve Operation'),
                      ),
                    ],
                  ),
                ],
                if (status == 'approved') ...[
                  const SizedBox(height: 8),
                  const Text(
                    'One approval authorizes the bounded Action sequence. Each Action is still admitted and verified by Backend.',
                  ),
                ],
                if (status == 'executing') ...[
                  const SizedBox(height: 8),
                  Text(
                    resumable
                        ? 'Previously completed Actions are verified. Continue to submit only the remaining bounded Actions.'
                        : 'An Action is admitted or its outcome is unresolved. Do not replay it automatically.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
                if (widget.isExecuting) ...[
                  const SizedBox(height: 8),
                  const Row(
                    children: [
                      SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      ),
                      SizedBox(width: 8),
                      Text('Running approved Operation…'),
                    ],
                  ),
                ],
                if (resumable) ...[
                  const SizedBox(height: 10),
                  FilledButton.icon(
                    key: ValueKey<String>(
                      'continue-computer-use-operation-' +
                          (operation['operation_id']?.toString() ?? ''),
                    ),
                    onPressed: widget.isExecuting || widget.onContinue == null
                        ? null
                        : widget.onContinue,
                    icon: const Icon(Icons.play_arrow_rounded, size: 18),
                    label: const Text('Continue Operation'),
                  ),
                ],
                if (status == 'unknown') ...[
                  const SizedBox(height: 8),
                  Text(
                    'The Operation may have produced side effects. Do not submit or replay it automatically.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ],
            ),
          ),
        ),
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
    final terminal = const {
      'succeeded',
      'failed',
      'unknown',
      'disabled',
      'cancelled',
      'not_found',
      'conflict',
      'request_failed',
    };
    final resultCode =
        executionState?['result_code'] ?? proposal['execution_result_code'];
    final resultData =
        executionState?['result_data'] ?? proposal['execution_result_data'];
    final statusLabel = switch (status) {
      'disabled' => 'Execution disabled by backend',
      'busy' => 'Execution busy',
      'succeeded' => 'Execution succeeded',
      'failed' => 'Execution failed',
      'unknown' ||
      'request_failed' => 'Execution outcome unknown — do not retry',
      'executing' => 'Executing',
      'cancellation_confirmed' => 'Cancellation confirmed — outcome unknown',
      'cancellation_unconfirmed' =>
        'Cancellation unconfirmed — outcome unknown',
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
          key: ValueKey<String>(
            'computer-use-proposal-${proposal['proposal_id']}',
          ),
          color: MyAgentTokens.surfaceRaised,
          shape: RoundedRectangleBorder(
            side: BorderSide(color: MyAgentTokens.border),
            borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          ),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(Icons.desktop_windows_outlined, size: 18),
                    const SizedBox(width: 8),
                    const Expanded(
                      child: Text(
                        'Computer Use action proposal',
                        style: TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                    Flexible(
                      child: Text(
                        statusLabel,
                        textAlign: TextAlign.end,
                        style: Theme.of(context).textTheme.labelSmall,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(action, style: Theme.of(context).textTheme.titleSmall),
                const SizedBox(height: 6),
                SelectableText(
                  parameters is Map ? parameters.toString() : '{}',
                ),
                if (resultCode is String && resultCode.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  SelectableText(
                    'Result code: $resultCode',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
                if (resultData is Map && resultData.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  const Text(
                    'Execution details',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                  for (final entry in resultData.entries)
                    if (entry.key != 'image_base64' &&
                        !(entry.key == 'mime_type' &&
                            resultData.containsKey('image_base64')))
                      SelectableText(
                        '${entry.key}: ${entry.value}',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                ],
                if (pending) ...[
                  const SizedBox(height: 10),
                  const Text(
                    'Approval records your decision only. Execution requires a separate explicit action.',
                  ),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 8,
                    children: [
                      OutlinedButton(
                        onPressed: onDecision == null
                            ? null
                            : () => onDecision!('rejected'),
                        child: const Text('Reject'),
                      ),
                      FilledButton(
                        onPressed: onDecision == null
                            ? null
                            : () => onDecision!('approved'),
                        child: const Text('Approve action'),
                      ),
                    ],
                  ),
                ],
                if (approved) ...[
                  const SizedBox(height: 10),
                  FilledButton.icon(
                    key: ValueKey<String>(
                      'execute-computer-use-${proposal['proposal_id']}',
                    ),
                    onPressed: isExecuting ? null : onExecute,
                    icon: const Icon(Icons.play_arrow_rounded, size: 18),
                    label: const Text('Execute approved action'),
                  ),
                ],
                if (isExecuting) ...[
                  const SizedBox(height: 10),
                  const Row(
                    children: [
                      SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      ),
                      SizedBox(width: 8),
                      Text('Submitting execution request…'),
                    ],
                  ),
                ],
                if ((status == 'executing' ||
                        status == 'busy' ||
                        status == 'cancellation_confirmed' ||
                        status == 'cancellation_unconfirmed') &&
                    (onRefresh != null || onCancel != null)) ...[
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: [
                      if (onRefresh != null)
                        TextButton.icon(
                          onPressed: onRefresh,
                          icon: const Icon(Icons.refresh_rounded, size: 16),
                          label: const Text('Refresh execution status'),
                        ),
                      if (status == 'executing' && onCancel != null)
                        OutlinedButton.icon(
                          key: ValueKey<String>(
                            'cancel-computer-use-${proposal['proposal_id']}',
                          ),
                          onPressed: isCancelling ? null : onCancel,
                          icon: isCancelling
                              ? const SizedBox(
                                  width: 14,
                                  height: 14,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                  ),
                                )
                              : const Icon(
                                  Icons.stop_circle_outlined,
                                  size: 16,
                                ),
                          label: Text(
                            isCancelling
                                ? 'Requesting cancellation…'
                                : 'Cancel action',
                          ),
                        ),
                    ],
                  ),
                ],
                if (status == 'cancellation_requested' ||
                    status == 'cancellation_confirmed' ||
                    status == 'cancellation_unconfirmed') ...[
                  const SizedBox(height: 6),
                  Text(
                    'Cancellation does not prove that an OS side effect was rolled back. The final outcome remains unknown until status is refreshed.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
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
              ],
            ),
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

import 'package:flutter/material.dart';

/// Request-scoped confirmation shown before a local video-generation request
/// creates a conversation turn or contacts the generation API.
class VideoGenerationPreflightDialog extends StatelessWidget {
  const VideoGenerationPreflightDialog({
    super.key,
    required this.modelLabel,
    required this.prompt,
  });

  final String modelLabel;
  final String prompt;

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      key: const ValueKey<String>('video-generation-preflight-dialog'),
      title: const Row(
        children: [
          Icon(Icons.movie_creation_outlined, size: 22),
          SizedBox(width: 10),
          Expanded(child: Text('آماده‌سازی تولید ویدیو')),
        ],
      ),
      content: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 480),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'پیش از شروع، مدل و متن درخواست را بررسی کنید.',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 18),
              Text(
                'مدل انتخاب‌شده',
                style: Theme.of(context).textTheme.labelMedium,
              ),
              const SizedBox(height: 5),
              Row(
                children: [
                  const Icon(Icons.memory_rounded, size: 18),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      modelLabel,
                      key: const ValueKey<String>(
                        'video-generation-preflight-model',
                      ),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Text(
                'متن درخواست',
                style: Theme.of(context).textTheme.labelMedium,
              ),
              const SizedBox(height: 5),
              Container(
                key: const ValueKey<String>(
                  'video-generation-preflight-prompt',
                ),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Theme.of(context).colorScheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: SelectableText(prompt),
              ),
              const SizedBox(height: 14),
              const Text(
                'با تأیید شما، تولید محلی ویدیو آغاز می‌شود. برای بازگشت و ویرایش درخواست، پنجره را لغو کنید.',
              ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          key: const ValueKey<String>('video-generation-preflight-cancel'),
          onPressed: () => Navigator.of(context).pop(false),
          child: const Text('بازگشت به چت'),
        ),
        FilledButton.icon(
          key: const ValueKey<String>('video-generation-preflight-confirm'),
          onPressed: () => Navigator.of(context).pop(true),
          icon: const Icon(Icons.play_arrow_rounded),
          label: const Text('تأیید و تولید ویدیو'),
        ),
      ],
    );
  }
}

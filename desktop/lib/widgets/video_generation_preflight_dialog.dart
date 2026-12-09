import 'package:flutter/material.dart';

/// Request-scoped video profile editor shown before a Chat turn is created.
class VideoGenerationPreflightDialog extends StatefulWidget {
  const VideoGenerationPreflightDialog({
    super.key,
    required this.modelLabel,
    required this.prompt,
  });

  final String modelLabel;
  final String prompt;

  @override
  State<VideoGenerationPreflightDialog> createState() =>
      _VideoGenerationPreflightDialogState();
}

class _VideoGenerationPreflightDialogState
    extends State<VideoGenerationPreflightDialog> {
  static const _resolutionPresets = <String>[
    '144p', '320p', '480p', '540p', '720p', '1080p', '2k', '4k',
  ];
  static const _aspectRatios = <String>['16:9', '9:16', '1:1', '4:3', '3:2'];
  static const _frameCounts = <int>[9, 17, 25, 33, 49, 65, 81, 97, 121];
  static const _fpsValues = <int>[8, 12, 16, 24];

  String _resolutionPreset = '480p';
  String _aspectRatio = '9:16';
  String _detailPreset = 'standard';
  int _fps = 16;
  int _frameCount = 33;
  double _cfgScale = 6.0;
  late final TextEditingController _seedController;
  late final TextEditingController _negativePromptController;
  String? _validationError;

  @override
  void initState() {
    super.initState();
    _seedController = TextEditingController(text: '42');
    _negativePromptController = TextEditingController();
  }

  @override
  void dispose() {
    _seedController.dispose();
    _negativePromptController.dispose();
    super.dispose();
  }

  bool _isNativePreset(String preset, String ratio) {
    if (preset == '144p') return false; // Requires a real downscale stage.
    const edges = <String, int>{
      '320p': 320, '480p': 480, '540p': 540, '720p': 720,
      '1080p': 1080, '2k': 2048, '4k': 3840,
    };
    final edge = edges[preset];
    if (edge == null) return false;
    final ratioParts = ratio.split(':');
    final ratioWidth = int.parse(ratioParts[0]);
    final ratioHeight = int.parse(ratioParts[1]);
    final double targetWidth;
    final double targetHeight;
    if (ratioWidth >= ratioHeight) {
      targetWidth = edge * ratioWidth / ratioHeight;
      targetHeight = edge.toDouble();
    } else {
      targetWidth = edge.toDouble();
      targetHeight = edge * ratioHeight / ratioWidth;
    }
    int align(double value) => (((value + 16) / 32).floor()) * 32;
    final width = align(targetWidth);
    final height = align(targetHeight);
    return width >= 256 && width <= 1280 &&
        height >= 256 && height <= 1280;
  }

  String _durationLabel(int frames) =>
      '${(frames / _fps).toStringAsFixed(2)} s · $frames frames';

  void _confirm() {
    final seed = int.tryParse(_seedController.text.trim());
    if (seed == null || seed < 0 || seed > 2147483647) {
      setState(() => _validationError = 'Seed باید عددی بین ۰ تا ۲٬۱۴۷٬۴۸۳٬۶۴۷ باشد.');
      return;
    }
    if (_negativePromptController.text.length > 1000) {
      setState(() => _validationError = 'Negative prompt حداکثر ۱۰۰۰ نویسه است.');
      return;
    }
    Navigator.of(context).pop(<String, dynamic>{
      'profile_version': 1,
      'resolution_preset': _resolutionPreset,
      'aspect_ratio': _aspectRatio,
      'duration_frames': _frameCount,
      'fps': _fps,
      'detail_preset': _detailPreset,
      'cfg_scale': _cfgScale,
      'seed': seed,
      'negative_prompt': _negativePromptController.text.trim(),
    });
  }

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
        constraints: const BoxConstraints(maxWidth: 520, maxHeight: 420),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                'مدل و متن درخواست را بررسی و تنظیمات خروجی را انتخاب کنید.',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 16),
              Text('مدل انتخاب‌شده', style: Theme.of(context).textTheme.labelMedium),
              const SizedBox(height: 5),
              Row(
                children: [
                  const Icon(Icons.memory_rounded, size: 18),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      widget.modelLabel,
                      key: const ValueKey<String>('video-generation-preflight-model'),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Text('متن درخواست', style: Theme.of(context).textTheme.labelMedium),
              const SizedBox(height: 5),
              Container(
                key: const ValueKey<String>('video-generation-preflight-prompt'),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: Theme.of(context).colorScheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: SelectableText(widget.prompt),
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-resolution-preset'),
                value: _resolutionPreset,
                decoration: const InputDecoration(labelText: 'Resolution preset'),
                items: [
                  for (final preset in _resolutionPresets)
                    DropdownMenuItem<String>(
                      value: preset,
                      enabled: _isNativePreset(preset, _aspectRatio),
                      child: Text(
                        !_isNativePreset(preset, _aspectRatio)
                            ? preset == '144p'
                                ? '$preset · downscale unavailable'
                                : '$preset · upscale unavailable'
                            : preset,
                      ),
                    ),
                ],
                onChanged: (value) {
                  if (value != null && _isNativePreset(value, _aspectRatio)) {
                    setState(() => _resolutionPreset = value);
                  }
                },
              ),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-aspect-ratio'),
                value: _aspectRatio,
                decoration: const InputDecoration(labelText: 'Aspect ratio'),
                items: [
                  for (final ratio in _aspectRatios)
                    DropdownMenuItem<String>(value: ratio, child: Text(ratio)),
                ],
                onChanged: (value) {
                  if (value != null) {
                    setState(() {
                      _aspectRatio = value;
                      if (!_isNativePreset(_resolutionPreset, value)) {
                        _resolutionPreset = '720p';
                      }
                    });
                  }
                },
              ),
              const SizedBox(height: 10),
              DropdownButtonFormField<int>(
                key: const ValueKey<String>('video-generation-fps'),
                value: _fps,
                decoration: const InputDecoration(labelText: 'FPS'),
                items: [
                  for (final value in _fpsValues)
                    DropdownMenuItem<int>(value: value, child: Text('$value FPS')),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _fps = value);
                },
              ),
              const SizedBox(height: 10),
              DropdownButtonFormField<int>(
                key: const ValueKey<String>('video-generation-duration'),
                value: _frameCount,
                decoration: const InputDecoration(labelText: 'Duration'),
                items: [
                  for (final frames in _frameCounts)
                    DropdownMenuItem<int>(
                      value: frames,
                      child: Text(_durationLabel(frames)),
                    ),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _frameCount = value);
                },
              ),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-detail-preset'),
                value: _detailPreset,
                decoration: const InputDecoration(labelText: 'Detail / steps'),
                items: const [
                  DropdownMenuItem(value: 'draft', child: Text('Draft · 12 steps')),
                  DropdownMenuItem(value: 'standard', child: Text('Standard · 20 steps')),
                  DropdownMenuItem(value: 'high', child: Text('High · 30 steps')),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _detailPreset = value);
                },
              ),
              const SizedBox(height: 8),
              Text('CFG scale · ${_cfgScale.toStringAsFixed(1)}'),
              Slider(
                key: const ValueKey<String>('video-generation-cfg-scale'),
                value: _cfgScale,
                min: 1,
                max: 10,
                divisions: 18,
                onChanged: (value) => setState(() => _cfgScale = value),
              ),
              TextField(
                key: const ValueKey<String>('video-generation-seed'),
                controller: _seedController,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(labelText: 'Seed'),
              ),
              const SizedBox(height: 10),
              TextField(
                key: const ValueKey<String>('video-generation-negative-prompt'),
                controller: _negativePromptController,
                maxLength: 1000,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Negative prompt (optional)',
                  alignLabelWithHint: true,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Native output only. 144p به downscale نیاز دارد؛ رزولوشن‌های خارج از محدوده native برای نسبت تصویر انتخاب‌شده غیرفعال‌اند. ابعاد خروجی با alignment مدل تنظیم می‌شود؛ مدت دقیق از frame count / FPS محاسبه می‌شود.',
              ),
              if (_validationError != null) ...[
                const SizedBox(height: 8),
                Text(
                  _validationError!,
                  key: const ValueKey<String>('video-generation-profile-error'),
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              ],
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          key: const ValueKey<String>('video-generation-preflight-cancel'),
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('بازگشت به چت'),
        ),
        FilledButton.icon(
          key: const ValueKey<String>('video-generation-preflight-confirm'),
          onPressed: _confirm,
          icon: const Icon(Icons.play_arrow_rounded),
          label: const Text('تأیید و تولید ویدیو'),
        ),
      ],
    );
  }
}

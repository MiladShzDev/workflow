import 'package:flutter/material.dart';

/// Request-scoped video profile editor embedded directly in the Chat timeline.
class VideoGenerationPreflightPanel extends StatefulWidget {
  const VideoGenerationPreflightPanel({
    super.key,
    required this.modelLabel,
    required this.prompt,
    required this.capabilities,
    required this.onConfirm,
    required this.onCancel,
  });

  final String modelLabel;
  final String prompt;
  final Map<String, dynamic> capabilities;
  final ValueChanged<Map<String, dynamic>> onConfirm;
  final VoidCallback onCancel;

  @override
  State<VideoGenerationPreflightPanel> createState() =>
      _VideoGenerationPreflightPanelState();
}

class _VideoGenerationPreflightPanelState
    extends State<VideoGenerationPreflightPanel> {
  static const _resolutionPresets = <String>[
    '144p', '320p', '480p', '540p', '720p', '1080p', '2k', '4k',
  ];
  static const _aspectRatios = <String>['16:9', '9:16', '1:1', '4:3', '3:2'];
  static const _frameCounts = <int>[9, 17, 25, 33, 49, 65, 81, 97, 121];
  static const _fpsValues = <int>[8, 12, 16, 24];

  String _resolutionPreset = '480p';
  String _aspectRatio = '9:16';
  String _detailPreset = 'standard';
  String _resourceProfile = 'balanced';
  String _outputContainer = 'mp4';
  String _outputCodec = 'h264';
  int _fps = 16;
  int _frameCount = 33;
  double _cfgScale = 6.0;
  late final TextEditingController _seedController;
  late final TextEditingController _negativePromptController;
  String? _validationError;

  final Map<String, TextEditingController> _driverParameterControllers = {};

  @override
  void initState() {
    super.initState();
    _seedController = TextEditingController(text: '42');
    _negativePromptController = TextEditingController();
    _initializeDriverParameterControllers(widget.capabilities);
  }

  @override
  void didUpdateWidget(covariant VideoGenerationPreflightPanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (!identical(oldWidget.capabilities, widget.capabilities)) {
      _initializeDriverParameterControllers(widget.capabilities);
    }
  }

  void _initializeDriverParameterControllers(
    Map<String, dynamic> capabilities,
  ) {
    for (final controller in _driverParameterControllers.values) {
      controller.dispose();
    }
    _driverParameterControllers.clear();
    final profile = capabilities['driver_preflight'];
    final rawParameters = profile is Map ? profile['parameters'] : null;
    if (rawParameters is! List) return;
    for (final raw in rawParameters) {
      if (raw is! Map) continue;
      final name = raw['name'];
      final value = raw['default'];
      if (name is String &&
          RegExp(r'^[A-Za-z][A-Za-z0-9_]{0,63}

  bool _isNativePreset(String preset, String ratio) {
    final presets = widget.capabilities['resolution_presets'];
    if (presets is! Map) return false;
    final presetCapabilities = presets[preset];
    if (presetCapabilities is! Map) return false;
    final ratioCapabilities = presetCapabilities[ratio];
    return ratioCapabilities is Map && ratioCapabilities['supported'] == true;
  }

  String _durationLabel(int frames) =>
      '${(frames / _fps).toStringAsFixed(2)} s · $frames frames';

  String? _selectedNativeDimensions() {
    final presets = widget.capabilities['resolution_presets'];
    if (presets is! Map) return null;
    final presetCapabilities = presets[_resolutionPreset];
    if (presetCapabilities is! Map) return null;
    final ratioCapabilities = presetCapabilities[_aspectRatio];
    if (ratioCapabilities is! Map || ratioCapabilities['supported'] != true) {
      return null;
    }
    final width = ratioCapabilities['native_width'];
    final height = ratioCapabilities['native_height'];
    final actualRatio = ratioCapabilities['native_aspect_ratio'];
    if (width is! int || height is! int || actualRatio is! String) return null;
    return '$width × $height px · actual ratio $actualRatio';
  }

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
    widget.onConfirm(<String, dynamic>{
      'profile_version': 1,
      'resolution_preset': _resolutionPreset,
      'aspect_ratio': _aspectRatio,
      'duration_frames': _frameCount,
      'fps': _fps,
      'detail_preset': _detailPreset,
      'cfg_scale': _cfgScale,
      'seed': seed,
      'negative_prompt': _negativePromptController.text.trim(),
      'resource_profile': _resourceProfile,
      'output_container': _outputContainer,
      'output_codec': _outputCodec,
    });
  }

  List<Map<String, dynamic>>? _driverParameterSchema(
    Map<String, dynamic> profile,
  ) {
    final rawParameters = profile['parameters'];
    if (rawParameters is! List || rawParameters.isEmpty) return null;
    final names = <String>{};
    final parameters = <Map<String, dynamic>>[];
    for (final raw in rawParameters) {
      if (raw is! Map) return null;
      final name = raw['name'];
      final type = raw['type'];
      final value = raw['default'];
      final minimum = raw['minimum'];
      final maximum = raw['maximum'];
      final step = raw['step'];
      if (name is! String ||
          !RegExp(r'^[A-Za-z][A-Za-z0-9_]{0,63}$').hasMatch(name) ||
          !names.add(name)) {
        return null;
      }
      final validInteger = type == 'integer' &&
          value is int &&
          minimum is int &&
          maximum is int &&
          step is int &&
          step > 0 &&
          minimum <= maximum &&
          value >= minimum &&
          value <= maximum &&
          (value - minimum) % step == 0;
      final validNumber = type == 'number' &&
          value is num &&
          value.isFinite &&
          minimum is num &&
          minimum.isFinite &&
          maximum is num &&
          maximum.isFinite &&
          step is num &&
          step.isFinite &&
          step > 0 &&
          minimum <= maximum &&
          value >= minimum &&
          value <= maximum &&
          (((value - minimum) / step) -
                      ((value - minimum) / step).round())
                  .abs() <
              1e-8;
      if (!validInteger && !validNumber) return null;
      parameters.add(Map<String, dynamic>.from(raw));
    }
    return parameters;
  }

  Map<String, dynamic>? _driverParameterValues(
    List<Map<String, dynamic>> parameters,
  ) {
    final values = <String, dynamic>{};
    for (final parameter in parameters) {
      final name = parameter['name'] as String;
      final text = _driverParameterControllers[name]?.text.trim() ?? '';
      final minimum = parameter['minimum'] as num;
      final maximum = parameter['maximum'] as num;
      final step = parameter['step'] as num;
      final type = parameter['type'];
      final num? value = type == 'integer' ? int.tryParse(text) : num.tryParse(text);
      if (value == null ||
          !value.isFinite ||
          value < minimum ||
          value > maximum) {
        return null;
      }
      final stepsFromMinimum = (value - minimum) / step;
      if ((stepsFromMinimum - stepsFromMinimum.round()).abs() >= 1e-8) {
        return null;
      }
      values[name] = type == 'integer' ? value.toInt() : value.toDouble();
    }
    return values;
  }

  Widget _buildDriverPreflightPanel(
    BuildContext context,
    Map<String, dynamic> profile,
  ) {
    final title = profile['title']?.toString().trim();
    final summary = profile['summary']?.toString().trim();
    final parameters = _driverParameterSchema(profile) ??
        const <Map<String, dynamic>>[];
    final values = _driverParameterValues(parameters);
    final valid = title != null &&
        title.isNotEmpty &&
        summary != null &&
        summary.isNotEmpty &&
        parameters.isNotEmpty &&
        values != null;
    return Card(
      key: const ValueKey<String>('video-generation-preflight-panel'),
      margin: EdgeInsets.zero,
      color: Theme.of(context).colorScheme.surfaceContainerLow,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: BorderSide(color: Theme.of(context).colorScheme.outlineVariant),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              children: [
                Icon(Icons.movie_creation_outlined,
                    size: 22, color: Theme.of(context).colorScheme.primary),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    title ?? 'Video generation',
                    key: const ValueKey<String>('video-driver-preflight-title'),
                  ),
                ),
                IconButton(
                  key: const ValueKey<String>('video-generation-preflight-close'),
                  tooltip: 'لغو تنظیمات',
                  onPressed: widget.onCancel,
                  icon: const Icon(Icons.close_rounded),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text('مدل انتخاب‌شده', style: Theme.of(context).textTheme.labelMedium),
            const SizedBox(height: 5),
            Text(
              widget.modelLabel,
              key: const ValueKey<String>('video-generation-preflight-model'),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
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
            const SizedBox(height: 14),
            Text(
              summary ?? 'Driver preflight descriptor is invalid.',
              key: const ValueKey<String>('video-driver-preflight-summary'),
            ),
            const SizedBox(height: 12),
            for (final parameter in parameters)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 5),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        parameter['label']?.toString() ??
                            parameter['name']?.toString() ??
                            'Parameter',
                      ),
                    ),
                    SizedBox(
                      width: 132,
                      child: TextField(
                        key: ValueKey<String>(
                          'video-driver-preflight-input-${parameter['name']}',
                        ),
                        controller: _driverParameterControllers[
                            parameter['name'] as String],
                        keyboardType: TextInputType.numberWithOptions(
                          decimal: parameter['type'] == 'number',
                          signed: (parameter['minimum'] as num) < 0,
                        ),
                        decoration: InputDecoration(
                          isDense: true,
                          border: const OutlineInputBorder(),
                          helperText:
                              '${parameter['minimum']} – ${parameter['maximum']}',
                        ),
                        onChanged: (_) => setState(() {}),
                      ),
                    ),
                  ],
                ),
              ),
            if (values == null)
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text(
                  'مقادیر باید در محدوده و گام تعیین‌شده توسط Driver باشند.',
                  key: ValueKey<String>('video-driver-preflight-validation-error'),
                ),
              ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  key: const ValueKey<String>('video-generation-preflight-cancel'),
                  onPressed: widget.onCancel,
                  child: const Text('بازگشت به چت'),
                ),
                const SizedBox(width: 10),
                FilledButton.icon(
                  key: const ValueKey<String>('video-generation-preflight-confirm'),
                  onPressed: valid
                      ? () => widget.onConfirm(values)
                      : null,
                  icon: const Icon(Icons.play_arrow_rounded),
                  label: const Text('تأیید و تولید ویدیو'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final driverPreflight = widget.capabilities['driver_preflight'];
    if (driverPreflight is Map<String, dynamic>) {
      return _buildDriverPreflightPanel(context, driverPreflight);
    }
    return Card(
      key: const ValueKey<String>('video-generation-preflight-panel'),
      margin: EdgeInsets.zero,
      color: Theme.of(context).colorScheme.surfaceContainerLow,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: BorderSide(color: Theme.of(context).colorScheme.outlineVariant),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: LayoutBuilder(
          builder: (context, constraints) {
            // Keep the action row visible while the profile form scrolls.
            final scrollMaxHeight = constraints.maxHeight.isFinite
                ? (constraints.maxHeight - 168).clamp(0.0, 460.0).toDouble()
                : 460.0;
            return Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
            Row(
              children: [
                Icon(Icons.movie_creation_outlined,
                    size: 22, color: Theme.of(context).colorScheme.primary),
                const SizedBox(width: 10),
                Expanded(
                  child: Text('تنظیمات تولید ویدیو',
                      style: Theme.of(context).textTheme.titleMedium),
                ),
                IconButton(
                  key: const ValueKey<String>('video-generation-preflight-close'),
                  tooltip: 'لغو تنظیمات',
                  onPressed: widget.onCancel,
                  icon: const Icon(Icons.close_rounded),
                ),
              ],
            ),
            const SizedBox(height: 12),
              ConstrainedBox(
        constraints: BoxConstraints(maxWidth: 760, maxHeight: scrollMaxHeight),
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
                key: const ValueKey<String>('video-generation-output-container'),
                value: _outputContainer,
                decoration: const InputDecoration(labelText: 'Container'),
                items: const [
                  DropdownMenuItem(value: 'mp4', child: Text('MP4')),
                  DropdownMenuItem(value: 'avi', child: Text('AVI')),
                ],
                onChanged: (value) {
                  if (value != null) {
                    setState(() {
                      _outputContainer = value;
                      _outputCodec = value == 'avi' ? 'mjpeg' : 'h264';
                    });
                  }
                },
              ),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-output-codec'),
                value: _outputCodec,
                decoration: const InputDecoration(labelText: 'Codec'),
                items: _outputContainer == 'avi'
                    ? const [
                        DropdownMenuItem(value: 'mjpeg', child: Text('MJPEG · 8-bit')),
                      ]
                    : const [
                        DropdownMenuItem(value: 'h264', child: Text('H.264 · 8-bit')),
                        DropdownMenuItem(value: 'h265_main10', child: Text('H.265 Main10 · 10-bit')),
                      ],
                onChanged: _outputContainer == 'avi'
                    ? null
                    : (value) {
                        if (value != null) setState(() => _outputCodec = value);
                      },
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-resolution-preset'),
                isExpanded: true,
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
                                : '$preset · native output unavailable'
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
              if (_selectedNativeDimensions() != null) ...[
                const SizedBox(height: 4),
                Text(
                  _selectedNativeDimensions()!,
                  key: const ValueKey<String>('video-generation-resolution-dimensions'),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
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
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-resource-profile'),
                isExpanded: true,
                value: _resourceProfile,
                decoration: const InputDecoration(labelText: 'Resource profile'),
                items: const [
                  DropdownMenuItem(
                    value: 'balanced',
                    child: Text('Balanced · standard memory reserve'),
                  ),
                  DropdownMenuItem(
                    value: 'performance',
                    child: Text('Performance · lower memory reserve'),
                  ),
                  DropdownMenuItem(
                    value: 'quiet',
                    child: Text('Quiet · lower CPU priority, larger memory reserve'),
                  ),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _resourceProfile = value);
                },
              ),
              const SizedBox(height: 4),
              Text(
                'The Backend enforces memory headroom, one active generation, '
                'a bounded queue and available thermal throttling signals. '
                'Quiet lowers process priority; Performance does not enable '
                    'GPU/Metal acceleration.',
                style: Theme.of(context).textTheme.bodySmall,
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
                '''Native output only. Capability از Backend محلی خوانده می‌شود؛
144p به downscale نیاز دارد و تا زمان وجود stage معتبر غیرفعال است.
ابعاد واقعی خروجی با alignment مدل در metadata ثبت می‌شود.''',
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
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  key: const ValueKey<String>('video-generation-preflight-cancel'),
                  onPressed: widget.onCancel,
                  child: const Text('بازگشت به چت'),
                ),
                const SizedBox(width: 10),
                FilledButton.icon(
                  key: const ValueKey<String>('video-generation-preflight-confirm'),
                  onPressed: _confirm,
                  icon: const Icon(Icons.play_arrow_rounded),
                  label: const Text('تأیید و تولید ویدیو'),
                ),
              ],
            ),
              ],
            );
          },
        ),
      ),
    );
  }
}
).hasMatch(name) &&
          value is num &&
          value.isFinite &&
          !_driverParameterControllers.containsKey(name)) {
        _driverParameterControllers[name] = TextEditingController(
          text: value.toString(),
        );
      }
    }
  }

  @override
  void dispose() {
    _seedController.dispose();
    _negativePromptController.dispose();
    for (final controller in _driverParameterControllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  bool _isNativePreset(String preset, String ratio) {
    final presets = widget.capabilities['resolution_presets'];
    if (presets is! Map) return false;
    final presetCapabilities = presets[preset];
    if (presetCapabilities is! Map) return false;
    final ratioCapabilities = presetCapabilities[ratio];
    return ratioCapabilities is Map && ratioCapabilities['supported'] == true;
  }

  String _durationLabel(int frames) =>
      '${(frames / _fps).toStringAsFixed(2)} s · $frames frames';

  String? _selectedNativeDimensions() {
    final presets = widget.capabilities['resolution_presets'];
    if (presets is! Map) return null;
    final presetCapabilities = presets[_resolutionPreset];
    if (presetCapabilities is! Map) return null;
    final ratioCapabilities = presetCapabilities[_aspectRatio];
    if (ratioCapabilities is! Map || ratioCapabilities['supported'] != true) {
      return null;
    }
    final width = ratioCapabilities['native_width'];
    final height = ratioCapabilities['native_height'];
    final actualRatio = ratioCapabilities['native_aspect_ratio'];
    if (width is! int || height is! int || actualRatio is! String) return null;
    return '$width × $height px · actual ratio $actualRatio';
  }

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
    widget.onConfirm(<String, dynamic>{
      'profile_version': 1,
      'resolution_preset': _resolutionPreset,
      'aspect_ratio': _aspectRatio,
      'duration_frames': _frameCount,
      'fps': _fps,
      'detail_preset': _detailPreset,
      'cfg_scale': _cfgScale,
      'seed': seed,
      'negative_prompt': _negativePromptController.text.trim(),
      'resource_profile': _resourceProfile,
      'output_container': _outputContainer,
      'output_codec': _outputCodec,
    });
  }

  Map<String, dynamic> _driverParameterDefaults(
    Map<String, dynamic> profile,
  ) {
    final rawParameters = profile['parameters'];
    if (rawParameters is! List) return <String, dynamic>{};
    final defaults = <String, dynamic>{};
    for (final raw in rawParameters) {
      if (raw is! Map) continue;
      final name = raw['name'];
      final type = raw['type'];
      final value = raw['default'];
      final minimum = raw['minimum'];
      final maximum = raw['maximum'];
      final step = raw['step'];
      final validInteger = type == 'integer' &&
          value is int && minimum is int && maximum is int &&
          step is int && step > 0 && value >= minimum && value <= maximum;
      final validNumber = type == 'number' &&
          value is num && value.isFinite &&
          minimum is num && maximum is num && step is num &&
          step > 0 && value >= minimum && value <= maximum;
      if (name is String && name.trim().isNotEmpty &&
          !defaults.containsKey(name) && (validInteger || validNumber)) {
        defaults[name] = value;
      }
    }
    return defaults;
  }

  Widget _buildDriverPreflightPanel(
    BuildContext context,
    Map<String, dynamic> profile,
  ) {
    final title = profile['title']?.toString().trim();
    final summary = profile['summary']?.toString().trim();
    final rawParameters = profile['parameters'];
    final parameters = rawParameters is List
        ? rawParameters.whereType<Map>().toList(growable: false)
        : const <Map>[];
    final defaults = _driverParameterDefaults(profile);
    final valid = title != null && title.isNotEmpty &&
        summary != null && summary.isNotEmpty &&
        parameters.isNotEmpty && defaults.length == parameters.length;
    return Card(
      key: const ValueKey<String>('video-generation-preflight-panel'),
      margin: EdgeInsets.zero,
      color: Theme.of(context).colorScheme.surfaceContainerLow,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: BorderSide(color: Theme.of(context).colorScheme.outlineVariant),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              children: [
                Icon(Icons.movie_creation_outlined,
                    size: 22, color: Theme.of(context).colorScheme.primary),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    title ?? 'Video generation',
                    key: const ValueKey<String>('video-driver-preflight-title'),
                  ),
                ),
                IconButton(
                  key: const ValueKey<String>('video-generation-preflight-close'),
                  tooltip: 'لغو تنظیمات',
                  onPressed: widget.onCancel,
                  icon: const Icon(Icons.close_rounded),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Text('مدل انتخاب‌شده', style: Theme.of(context).textTheme.labelMedium),
            const SizedBox(height: 5),
            Text(
              widget.modelLabel,
              key: const ValueKey<String>('video-generation-preflight-model'),
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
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
            const SizedBox(height: 14),
            Text(
              summary ?? 'Driver preflight descriptor is invalid.',
              key: const ValueKey<String>('video-driver-preflight-summary'),
            ),
            const SizedBox(height: 12),
            for (final parameter in parameters)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 3),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(parameter['label']?.toString() ??
                          parameter['name']?.toString() ?? 'Parameter'),
                    ),
                    Text(
                      parameter['default']?.toString() ?? '—',
                      key: ValueKey<String>(
                        'video-driver-preflight-value-${parameter['name']}',
                      ),
                    ),
                  ],
                ),
              ),
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  key: const ValueKey<String>('video-generation-preflight-cancel'),
                  onPressed: widget.onCancel,
                  child: const Text('بازگشت به چت'),
                ),
                const SizedBox(width: 10),
                FilledButton.icon(
                  key: const ValueKey<String>('video-generation-preflight-confirm'),
                  onPressed: valid
                      ? () => widget.onConfirm(defaults)
                      : null,
                  icon: const Icon(Icons.play_arrow_rounded),
                  label: const Text('تأیید و تولید ویدیو'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final driverPreflight = widget.capabilities['driver_preflight'];
    if (driverPreflight is Map<String, dynamic>) {
      return _buildDriverPreflightPanel(context, driverPreflight);
    }
    return Card(
      key: const ValueKey<String>('video-generation-preflight-panel'),
      margin: EdgeInsets.zero,
      color: Theme.of(context).colorScheme.surfaceContainerLow,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: BorderSide(color: Theme.of(context).colorScheme.outlineVariant),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: LayoutBuilder(
          builder: (context, constraints) {
            // Keep the action row visible while the profile form scrolls.
            final scrollMaxHeight = constraints.maxHeight.isFinite
                ? (constraints.maxHeight - 168).clamp(0.0, 460.0).toDouble()
                : 460.0;
            return Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
            Row(
              children: [
                Icon(Icons.movie_creation_outlined,
                    size: 22, color: Theme.of(context).colorScheme.primary),
                const SizedBox(width: 10),
                Expanded(
                  child: Text('تنظیمات تولید ویدیو',
                      style: Theme.of(context).textTheme.titleMedium),
                ),
                IconButton(
                  key: const ValueKey<String>('video-generation-preflight-close'),
                  tooltip: 'لغو تنظیمات',
                  onPressed: widget.onCancel,
                  icon: const Icon(Icons.close_rounded),
                ),
              ],
            ),
            const SizedBox(height: 12),
              ConstrainedBox(
        constraints: BoxConstraints(maxWidth: 760, maxHeight: scrollMaxHeight),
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
                key: const ValueKey<String>('video-generation-output-container'),
                value: _outputContainer,
                decoration: const InputDecoration(labelText: 'Container'),
                items: const [
                  DropdownMenuItem(value: 'mp4', child: Text('MP4')),
                  DropdownMenuItem(value: 'avi', child: Text('AVI')),
                ],
                onChanged: (value) {
                  if (value != null) {
                    setState(() {
                      _outputContainer = value;
                      _outputCodec = value == 'avi' ? 'mjpeg' : 'h264';
                    });
                  }
                },
              ),
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-output-codec'),
                value: _outputCodec,
                decoration: const InputDecoration(labelText: 'Codec'),
                items: _outputContainer == 'avi'
                    ? const [
                        DropdownMenuItem(value: 'mjpeg', child: Text('MJPEG · 8-bit')),
                      ]
                    : const [
                        DropdownMenuItem(value: 'h264', child: Text('H.264 · 8-bit')),
                        DropdownMenuItem(value: 'h265_main10', child: Text('H.265 Main10 · 10-bit')),
                      ],
                onChanged: _outputContainer == 'avi'
                    ? null
                    : (value) {
                        if (value != null) setState(() => _outputCodec = value);
                      },
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-resolution-preset'),
                isExpanded: true,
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
                                : '$preset · native output unavailable'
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
              if (_selectedNativeDimensions() != null) ...[
                const SizedBox(height: 4),
                Text(
                  _selectedNativeDimensions()!,
                  key: const ValueKey<String>('video-generation-resolution-dimensions'),
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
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
              const SizedBox(height: 10),
              DropdownButtonFormField<String>(
                key: const ValueKey<String>('video-generation-resource-profile'),
                isExpanded: true,
                value: _resourceProfile,
                decoration: const InputDecoration(labelText: 'Resource profile'),
                items: const [
                  DropdownMenuItem(
                    value: 'balanced',
                    child: Text('Balanced · standard memory reserve'),
                  ),
                  DropdownMenuItem(
                    value: 'performance',
                    child: Text('Performance · lower memory reserve'),
                  ),
                  DropdownMenuItem(
                    value: 'quiet',
                    child: Text('Quiet · lower CPU priority, larger memory reserve'),
                  ),
                ],
                onChanged: (value) {
                  if (value != null) setState(() => _resourceProfile = value);
                },
              ),
              const SizedBox(height: 4),
              Text(
                'The Backend enforces memory headroom, one active generation, '
                'a bounded queue and available thermal throttling signals. '
                'Quiet lowers process priority; Performance does not enable '
                    'GPU/Metal acceleration.',
                style: Theme.of(context).textTheme.bodySmall,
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
                '''Native output only. Capability از Backend محلی خوانده می‌شود؛
144p به downscale نیاز دارد و تا زمان وجود stage معتبر غیرفعال است.
ابعاد واقعی خروجی با alignment مدل در metadata ثبت می‌شود.''',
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
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                TextButton(
                  key: const ValueKey<String>('video-generation-preflight-cancel'),
                  onPressed: widget.onCancel,
                  child: const Text('بازگشت به چت'),
                ),
                const SizedBox(width: 10),
                FilledButton.icon(
                  key: const ValueKey<String>('video-generation-preflight-confirm'),
                  onPressed: _confirm,
                  icon: const Icon(Icons.play_arrow_rounded),
                  label: const Text('تأیید و تولید ویدیو'),
                ),
              ],
            ),
              ],
            );
          },
        ),
      ),
    );
  }
}

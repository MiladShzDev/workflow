import 'package:flutter/material.dart';

class ModelCatalogPresentation {
  /// Only an explicit boolean gated flag from Hugging Face requires the
  /// licence/access review handoff. Missing or malformed metadata fails closed.
  static bool requiresHuggingFaceGateReview(Map<String, dynamic> model) =>
      model['gated'] == true;

  /// Keep the embedded licence-review surface on HTTPS Hugging Face pages.
  static bool allowsHuggingFaceReviewNavigation(String rawUrl) {
    final uri = Uri.tryParse(rawUrl);
    final host = uri?.host.toLowerCase() ?? '';
    final isHuggingFaceHost = host == 'huggingface.co' ||
        host.endsWith('.huggingface.co') ||
        host == 'hf.co' ||
        host.endsWith('.hf.co');
    return uri?.scheme == 'https' && isHuggingFaceHost;
  }

  static const Map<String, String> _pipelineLabels = {
    'text-generation': 'Text generation',
    'text2text-generation': 'Text generation',
    'conversational': 'Text generation',
    'text-to-image': 'Image generation',
    'image-generation': 'Image generation',
    'image-to-text': 'Image understanding',
    'image-text-to-text': 'Vision & text',
    'text-to-video': 'Video generation',
    'text-embedding': 'Embeddings',
    'feature-extraction': 'Embeddings',
    'automatic-speech-recognition': 'Speech recognition',
    'text-to-speech': 'Speech generation',
    'fill-mask': 'Text completion',
    'text-classification': 'Text classification',
    'image-classification': 'Image classification',
    'object-detection': 'Object detection',
  };

  static String taskLabel(Map<String, dynamic> model) {
    final explicit = model['task_label'];
    if (explicit is String && explicit.trim().isNotEmpty) return explicit;

    final pipeline = model['pipeline_tag']?.toString().toLowerCase().replaceAll('_', '-');
    final pipelineLabel = pipeline == null ? null : _pipelineLabels[pipeline];
    if (pipelineLabel != null &&
        !const {'text-generation', 'text2text-generation', 'conversational'}.contains(pipeline)) {
      return pipelineLabel;
    }

    final rawTags = model['tags'];
    final tags = rawTags is List
        ? rawTags.whereType<String>().join(' ').toLowerCase()
        : '';
    final haystack =
        '${model['model_id'] ?? model['name'] ?? ''} ${model['description'] ?? ''} $tags'
            .toLowerCase();

    if (_containsAny(haystack, const [
      'stable-diffusion',
      'stable diffusion',
      'text-to-image',
      'image generation',
      'flux',
    ])) {
      return 'Image generation';
    }
    if (_containsAny(haystack, const ['embedding', 'embedder'])) return 'Embeddings';
    if (_containsAny(haystack, const ['vision', 'multimodal', 'image understanding', 'llava'])) {
      return 'Vision & text';
    }
    if (_containsAny(haystack, const [
      'code',
      'coding',
      'programming',
      'coder',
      'codestral',
      'starcoder',
    ])) {
      return 'Code generation';
    }
    if (_containsAny(haystack, const ['whisper', 'transcription', 'speech recognition'])) {
      return 'Speech recognition';
    }
    if (_containsAny(haystack, const ['text-to-speech', 'speech synthesis', 'tts'])) {
      return 'Speech generation';
    }
    if (pipelineLabel != null) return pipelineLabel;
    if (_containsAny(haystack, const [
      'language model',
      'large language model',
      'llm',
      'chat',
      'assistant',
      'instruct',
    ])) {
      return 'Text generation';
    }
    return 'Task unspecified';
  }

  /// Canonical specialty palette for the compact neon pills on Discovery cards.
  /// Every supported specialty has its own project-approved accent. The two
  /// vision labels intentionally share one specialty color because they belong
  /// to the same visual category; unknown tasks use a palette color, never a
  /// guessed task classification.
  static Color taskAccentColor(String label) => switch (label.trim().toLowerCase()) {
        'text generation' => const Color(0xFFFF5400),
        'image generation' => const Color(0xFF38B000),
        'code generation' => const Color(0xFF1E88E5),
        'vision & text' || 'image understanding' => const Color(0xFF0F4C5C),
        'embeddings' => const Color(0xFFAACC00),
        'speech recognition' => const Color(0xFFDD2D4A),
        'speech generation' => const Color(0xFFC9184A),
        'video generation' => const Color(0xFF7209B7),
        'text completion' => const Color(0xFFFCA311),
        'text classification' => const Color(0xFFFF7F51),
        'image classification' => const Color(0xFF5F0F40),
        'object detection' => const Color(0xFF80FFDB),
        _ => const Color(0xFF80FFDB),
      };

  /// Dark, hue-matched pill surface with a restrained neon edge and glow.
  static Color taskChipBackgroundColor(String label) =>
      taskAccentColor(label).withValues(alpha: 0.16);

  static Color taskChipBorderColor(String label) =>
      taskAccentColor(label).withValues(alpha: 0.52);

  /// A readable hue-matched tint derived from the specialty's approved accent.
  static Color taskTextColor(String label) =>
      Color.lerp(taskAccentColor(label), Colors.white, 0.28) ?? taskAccentColor(label);

  /// Applies the active Discovery specialty and popularity ordering locally.
  /// Missing counters sort as zero; original order is preserved for equal values.
  static List<Map<String, dynamic>> filterAndSortModels(
    List<Map<String, dynamic>> models, {
    String? taskLabel,
    String sortBy = 'default',
  }) {
    final indexed = models.asMap().entries.where((entry) {
      if (taskLabel == null) return true;
      return ModelCatalogPresentation.taskLabel(entry.value).trim().toLowerCase() ==
          taskLabel.trim().toLowerCase();
    }).toList();

    double metric(Map<String, dynamic> model, List<String> keys) {
      for (final key in keys) {
        final value = model[key];
        final parsed = value is num ? value.toDouble() : double.tryParse(value?.toString() ?? '');
        if (parsed != null && parsed.isFinite && parsed >= 0) return parsed;
      }
      return 0;
    }

    final metricKeys = switch (sortBy) {
      'popular' => const ['likes', 'likes_count', 'upvotes'],
      'most_downloaded' => const ['downloads', 'download_count'],
      _ => const <String>[],
    };
    if (metricKeys.isNotEmpty) {
      indexed.sort((a, b) {
        final comparison = metric(b.value, metricKeys).compareTo(metric(a.value, metricKeys));
        return comparison == 0 ? a.key.compareTo(b.key) : comparison;
      });
    }
    return indexed.map((entry) => entry.value).toList(growable: false);
  }

  static bool _containsAny(String value, List<String> terms) =>
      terms.any((term) => value.contains(term));

  static String compactCount(dynamic value) {
    if (value is! num || !value.isFinite || value < 0) return '—';
    final count = value.round();
    if (count >= 1000000000) return '${(count / 1000000000).toStringAsFixed(1)}B';
    if (count >= 1000000) return '${(count / 1000000).toStringAsFixed(1)}M';
    if (count >= 1000) return '${(count / 1000).toStringAsFixed(1)}K';
    return count.toString();
  }
}

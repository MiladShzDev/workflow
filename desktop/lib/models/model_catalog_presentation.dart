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

  static String taskLabel(Map<String, dynamic> model) {
    final explicit = model['task_label'];
    if (explicit is String && explicit.trim().isNotEmpty &&
        explicit != 'Task unspecified') return explicit;

    final pipeline = model['pipeline_tag'];
    if (pipeline is! String || pipeline.trim().isEmpty) return 'Task unspecified';
    final normalized = pipeline.trim().replaceAll('_', '-');
    if (!RegExp(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,99}').hasMatch(normalized) ||
        RegExp(r'[^A-Za-z0-9._-]').hasMatch(normalized)) {
      return 'Task unspecified';
    }
    return normalized
        .split('-')
        .where((part) => part.isNotEmpty)
        .map((part) => part[0].toUpperCase() + part.substring(1))
        .join(' ');
  }

  /// Resolves a provider-declared task to the product's stable display label.
  /// Unknown identifiers remain readable but are never inferred from arbitrary names.
  static String taskLabel(Map<String, dynamic> model) {
    final explicit = model['task_label'];
    if (explicit is String && explicit.trim().isNotEmpty &&
        explicit != 'Task unspecified') {
      return explicit;
    }

    final pipeline = model['pipeline_tag'];
    final tags = model['tags'] is List
        ? (model['tags'] as List).whereType<String>().join(' ').toLowerCase()
        : '';
    final modelId = model['model_id'] is String
        ? (model['model_id'] as String).toLowerCase()
        : '';

    if (_containsAny(tags, const ['code', 'coding', 'programming'])) {
      return 'Code generation';
    }
    if (_containsAny('$tags $modelId', const [
      'llava',
      'vision-language',
      'vision_language',
      'visual-question-answering',
      'image-text',
    ])) {
      return 'Vision & text';
    }
    if (pipeline is! String || pipeline.trim().isEmpty) {
      return 'Task unspecified';
    }

    final normalized = pipeline.trim().toLowerCase().replaceAll('_', '-');
    return switch (normalized) {
      'text-to-image' || 'image-generation' => 'Image generation',
      'text-generation' => 'Text generation',
      'text-classification' => 'Text classification',
      'image-classification' => 'Image classification',
      'object-detection' => 'Object detection',
      'automatic-speech-recognition' || 'speech-recognition' => 'Speech recognition',
      'text-to-speech' || 'text-to-audio' => 'Speech generation',
      'text-to-video' || 'video-generation' => 'Video generation',
      'feature-extraction' || 'sentence-similarity' => 'Embeddings',
      'text-completion' || 'fill-mask' => 'Text completion',
      _ => normalized
          .split('-')
          .where((part) => part.isNotEmpty)
          .map((part) => part[0].toUpperCase() + part.substring(1))
          .join(' '),
    };
  }

  /// Stable specialty palette shared by Discovery chips and task indicators.
  static Color taskAccentColor(String label) {
    final normalized = label.trim().toLowerCase();
    if (_containsAny(normalized, const ['text generation'])) {
      return const Color(0xFFFF5400);
    }
    if (_containsAny(normalized, const ['image generation', 'text to image'])) {
      return const Color(0xFF38B000);
    }
    if (_containsAny(normalized, const ['code generation', 'code'])) {
      return const Color(0xFF1E88E5);
    }
    if (_containsAny(normalized, const ['vision', 'image understanding'])) {
      return const Color(0xFFDD2D4A);
    }
    if (_containsAny(normalized, const ['embedding', 'similarity', 'feature extraction'])) {
      return const Color(0xFF7209B7);
    }
    if (_containsAny(normalized, const ['speech recognition', 'transcription'])) {
      return const Color(0xFFFCA311);
    }
    if (_containsAny(normalized, const ['speech generation', 'text to speech'])) {
      return const Color(0xFF5F0F40);
    }
    if (_containsAny(normalized, const ['video generation'])) {
      return const Color(0xFF0F4C5C);
    }
    if (_containsAny(normalized, const ['text completion'])) {
      return const Color(0xFFFF7F51);
    }
    if (_containsAny(normalized, const ['text classification'])) {
      return const Color(0xFFC9184A);
    }
    if (_containsAny(normalized, const ['image classification'])) {
      return const Color(0xFF80FFDB);
    }
    if (_containsAny(normalized, const ['object detection'])) {
      return const Color(0xFFAACC00);
    }
    return const Color(0xFF80FFDB);
  }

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

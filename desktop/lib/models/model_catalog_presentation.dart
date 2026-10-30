import 'package:flutter/material.dart';

class ModelCatalogPresentation {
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

  /// Stable accent colors for the task chip shown on Discovery model cards.
  /// Unknown task labels intentionally use a neutral tone instead of guessing.
  static Color taskAccentColor(String label) => switch (label.trim().toLowerCase()) {
        'image generation' => const Color(0xFF62D39A),
        'text generation' => const Color(0xFF4DA8FF),
        'code generation' => const Color(0xFFB69CFF),
        'vision & text' || 'image understanding' => const Color(0xFF55DDE0),
        'embeddings' => const Color(0xFFE8C46A),
        'speech recognition' => const Color(0xFFFFA66B),
        'speech generation' => const Color(0xFFEF91C3),
        'video generation' => const Color(0xFF9D9BFF),
        'text completion' || 'text classification' => const Color(0xFF79B8FF),
        'image classification' || 'object detection' => const Color(0xFF55DDE0),
        _ => const Color(0xFF9AA4B2),
      };

  /// An opaque, darkened task tone gives the label a solid non-glassy fill.
  static Color taskBackgroundColor(String label) =>
      Color.lerp(taskAccentColor(label), Colors.black, 0.68) ?? Colors.black;

  /// A near-white tint from the same task hue keeps the label highly legible.
  static Color taskTextColor(String label) =>
      Color.lerp(taskAccentColor(label), Colors.white, 0.82) ?? Colors.white;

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

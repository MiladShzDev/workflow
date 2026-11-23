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

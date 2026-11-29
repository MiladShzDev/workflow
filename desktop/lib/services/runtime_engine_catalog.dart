import 'dart:convert';

import 'package:flutter/services.dart';

class RuntimeEngineCatalog {
  static const assetPath =
      'assets/inference_engines/runtime_engine_catalog.json';

  static Future<List<Map<String, dynamic>>> load() async {
    final raw = await rootBundle.loadString(assetPath);
    return parse(raw);
  }

  static String? uniqueRuntimeIdForFormat(
    List<Map<String, dynamic>> sources,
    String format, {
    String? task,
  }) {
    final normalizedFormat = format.trim().toLowerCase();
    if (normalizedFormat.isEmpty) return null;
    final normalizedTask = _normalizeTask(task);
    final matchingSources = sources.where((source) {
      final formats = source['formats'];
      if (formats is! List ||
          !formats.whereType<String>().any(
            (item) => item.trim().toLowerCase() == normalizedFormat,
          )) {
        return false;
      }
      if (normalizedTask == null) return true;
      final tasks = source['tasks'];
      return tasks is List &&
          tasks.whereType<String>().any(
            (item) => _normalizeTask(item) == normalizedTask,
          );
    });
    final runtimeIds = matchingSources
        .expand((source) => (source['managed_runtime_ids'] as List)
            .whereType<String>())
        .toSet();
    return runtimeIds.length == 1 ? runtimeIds.single : null;
  }

  static String? _normalizeTask(String? task) {
    if (task == null || task.trim().isEmpty) return null;
    final normalized = task
        .trim()
        .toLowerCase()
        .replaceAll(RegExp(r'[\\s-]+'), '_');
    return switch (normalized) {
      'text_to_video' || 'video_generation' => 'video_generation',
      'text_to_image' => 'text_to_image',
      'image_to_image' => 'image_to_image',
      'text_generation' => 'text_generation',
      _ => normalized,
    };
  }

  static List<Map<String, dynamic>> parse(String raw) {
    final decoded = jsonDecode(raw);
    if (decoded is! Map<String, dynamic> ||
        decoded['schema_version'] != 1 ||
        decoded['catalog_id'] != 'myagent.bundled-inference-engines' ||
        decoded['sources'] is! List) {
      throw const FormatException('Bundled Runtime catalog contract is invalid.');
    }

    final sources = (decoded['sources'] as List).map((rawSource) {
      if (rawSource is! Map ||
          rawSource['repository'] is! String ||
          (rawSource['repository'] as String).trim().isEmpty ||
          rawSource['name'] is! String ||
          (rawSource['name'] as String).trim().isEmpty ||
          rawSource['description'] is! String ||
          rawSource['vendor'] is! String ||
          rawSource['managed_runtime_ids'] is! List ||
          (rawSource['managed_runtime_ids'] as List)
              .any((id) => id is! String || id.trim().isEmpty) ||
          rawSource['install_supported'] != false) {
        throw const FormatException('Bundled Runtime catalog entry is invalid.');
      }
      return Map<String, dynamic>.from(rawSource);
    }).toList(growable: false);

    if (sources.length != 31 ||
        sources.map((source) => source['repository']).toSet().length != 31) {
      throw const FormatException(
        'Bundled Runtime catalog must contain 31 unique engines.',
      );
    }
    return List.unmodifiable(sources);
  }
}

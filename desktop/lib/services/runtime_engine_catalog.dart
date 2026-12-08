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

  /// Resolves a downloaded model without treating its file format as its
  /// inference task. Explicit task metadata always wins. Legacy GGUF inventory
  /// entries without task metadata retain the historical text-model route,
  /// while recognized video models never fall through to llama.cpp. Many video
  /// GGUF files declare no architecture, so [modelNames] and source [tags] are
  /// also accepted as video evidence.
  static String? runtimeIdForModel(
    List<Map<String, dynamic>> sources, {
    required String format,
    String? task,
    Object? architecture,
    Iterable<String> modelNames = const <String>[],
    Object? tags,
  }) {
    final normalizedFormat = format.trim().toLowerCase();
    if (normalizedFormat.isEmpty) return null;

    final normalizedTask = _normalizeTask(task);
    final architectureNames = architecture is List
        ? architecture.whereType<String>().map((value) => value.toLowerCase())
        : architecture is String
            ? <String>[architecture.toLowerCase()]
            : const <String>[];
    final architectureText = architectureNames.join(' ');
    const videoArchitectureMarkers = <String>[
      'wan',
      'hunyuanvideo',
      'cogvideo',
      'ltxvideo',
      'mochi',
      'skyreels',
    ];

    final nameText = modelNames.join(' ').toLowerCase();
    // Require a version after "wan" so names such as "Taiwan-LLM" do not match.
    final namedWan = RegExp(
      r'(^|[^a-z0-9])wan[-_ ]?2[._p][0-9]',
    ).hasMatch(nameText);
    final taggedVideo = tags is List &&
        tags.whereType<String>().any(
          (tag) => _normalizeTask(tag) == 'video_generation',
        );

    // A recognized video architecture is a hard veto against the legacy
    // GGUF text-generation default. Some inventories expose a generic or
    // stale text_generation task alongside the more specific architecture.
    // Resolve only an exact video mapping for the artifact format.
    if (normalizedFormat == 'gguf' &&
        videoArchitectureMarkers.any(architectureText.contains)) {
      if (architectureText.contains('wan')) {
        return uniqueRuntimeIdForFormat(
          sources,
          normalizedFormat,
          task: 'video_generation',
        );
      }
      return null;
    }

    if (normalizedFormat == 'gguf' &&
        (namedWan || taggedVideo)) {
      // Only Wan has an admitted GGUF video engine.
      return namedWan
          ? uniqueRuntimeIdForFormat(
              sources,
              normalizedFormat,
              task: 'video_generation',
            )
          : null;
    }

    if (normalizedTask != null) {
      return uniqueRuntimeIdForFormat(
        sources,
        normalizedFormat,
        task: normalizedTask,
      );
    }

    if (normalizedFormat != 'gguf') {
      return uniqueRuntimeIdForFormat(sources, normalizedFormat);
    }

    // Existing managed GGUF files commonly have no task metadata. Preserve
    // their established llama.cpp handoff only when no video architecture
    // evidence is present.
    return uniqueRuntimeIdForFormat(
      sources,
      normalizedFormat,
      task: 'text_generation',
    );
  }

  static String? _normalizeTask(String? task) {
    if (task == null || task.trim().isEmpty) return null;
    final normalized = task
        .trim()
        .toLowerCase()
        .replaceAll(RegExp(r'[\s-]+'), '_');
    return switch (normalized) {
      'text_to_video' ||
      'image_to_video' ||
      'text_image_to_video' ||
      'image_text_to_video' ||
      'video_generation' => 'video_generation',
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

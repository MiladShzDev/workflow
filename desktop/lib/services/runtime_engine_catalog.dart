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

    const unsupportedDiffusionArchitectureMarkers = <String>[
      'flux',
      'sd1',
      'sd2',
      'sdxl',
      'sd3',
      'qwen_image',
      'chroma',
    ];
    const unsupportedDiffusionName = RegExp(
      r'(^|[^a-z0-9])(?:flux|sdxl|sd3|stable[-_ ]?diffusion|qwen[-_ ]?image|chroma)([^a-z0-9]|$)',
    );
    if (normalizedFormat == 'gguf' &&
        (unsupportedDiffusionArchitectureMarkers.any(
              architectureText.contains,
            ) ||
            unsupportedDiffusionName.hasMatch(nameText))) {
      return null;
    }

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

  /// Resolve an inventory entry using the backend's inspected requirement
  /// first, then the inspection/source metadata that explains that entry.
  ///
  /// A null backend requirement is not treated as a blanket veto: older or
  /// incomplete inventories may still carry an explicit task/architecture in
  /// the inspection envelope. GGUF remains fail-closed when that evidence is
  /// absent because the file format alone does not distinguish LLM and
  /// diffusion engines.
  static String? runtimeIdForDownloadedModel(
    List<Map<String, dynamic>> sources,
    Map<String, dynamic> model,
  ) {
    final declared = model['runtime_id'];
    if (declared is String && declared.trim().isNotEmpty) {
      return declared.trim();
    }
    final required = model['required_engine_id'];
    if (required is String && required.trim().isNotEmpty) {
      return required.trim();
    }

    final inspection = model['inspection'] is Map
        ? Map<String, dynamic>.from(model['inspection'] as Map)
        : const <String, dynamic>{};
    final modelMetadata = model['model_metadata'] is Map
        ? Map<String, dynamic>.from(model['model_metadata'] as Map)
        : const <String, dynamic>{};
    final artifactMetadata = model['metadata'] is Map
        ? Map<String, dynamic>.from(model['metadata'] as Map)
        : const <String, dynamic>{};
    final source = model['source'] is Map
        ? Map<String, dynamic>.from(model['source'] as Map)
        : const <String, dynamic>{};

    final rawFormat =
        model['format'] ??
        inspection['format'] ??
        modelMetadata['format'] ??
        artifactMetadata['format'];
    if (rawFormat is! String || rawFormat.trim().isEmpty) return null;

    final rawTask =
        model['task'] ??
        model['pipeline_tag'] ??
        model['task_label'] ??
        inspection['task'] ??
        modelMetadata['task'] ??
        modelMetadata['pipeline_tag'] ??
        modelMetadata['task_label'] ??
        artifactMetadata['task'] ??
        artifactMetadata['pipeline_tag'] ??
        source['task'] ??
        source['pipeline_tag'];
    final rawArchitecture =
        model['architecture'] ??
        inspection['architecture'] ??
        artifactMetadata['architecture'] ??
        modelMetadata['architectures'] ??
        modelMetadata['architecture'] ??
        modelMetadata['model_type'];
    final modelNames = <Object?>[
      model['model_id'],
      model['display_name'],
      model['primary_artifact'],
      model['filename'],
      source['model_id'],
      source['repo_id'],
      artifactMetadata['model_name'],
    ].whereType<String>();
    final tags =
        modelMetadata['tags'] ?? artifactMetadata['tags'] ?? source['tags'];

    // If the backend explicitly reported an unresolved GGUF, only proceed
    // when metadata supplies enough evidence to distinguish a supported
    // engine. Never turn a bare GGUF extension into an assumed LLM engine.
    if (model.containsKey('required_engine_id') &&
        required == null &&
        rawFormat.trim().toLowerCase() == 'gguf') {
      final architectureValues = rawArchitecture is List
          ? rawArchitecture.whereType<String>()
          : rawArchitecture is String
          ? <String>[rawArchitecture]
          : const <String>[];
      const knownGgufFamilies = <String>[
        'llama',
        'mistral',
        'mixtral',
        'qwen',
        'gemma',
        'phi',
        'falcon',
        'gpt',
        'mamba',
        'deepseek',
        'command',
        'starcoder',
        'bert',
        'nomic',
        'glm',
        'granite',
        'olmo',
        'wan',
        'ltx',
      ];
      final hasKnownArchitecture = architectureValues.any(
        (value) => knownGgufFamilies.any(value.toLowerCase().contains),
      );
      final hasKnownModelName = modelNames.any(
        (name) => knownGgufFamilies.any(name.toLowerCase().contains),
      );
      final hasExplicitTask =
          rawTask is String && rawTask.trim().isNotEmpty;
      if (!hasExplicitTask &&
          !hasKnownArchitecture &&
          !hasKnownModelName) {
        return null;
      }
    }

    return runtimeIdForModel(
      sources,
      format: rawFormat,
      task: rawTask is String ? rawTask : null,
      architecture: rawArchitecture,
      modelNames: modelNames,
      tags: tags,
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

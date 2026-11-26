import 'dart:convert';

import 'package:flutter/services.dart';

class RuntimeEngineCatalog {
  static const assetPath =
      'assets/inference_engines/runtime_engine_catalog.json';

  static Future<List<Map<String, dynamic>>> load() async {
    final raw = await rootBundle.loadString(assetPath);
    return parse(raw);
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

    if (sources.length != 30 ||
        sources.map((source) => source['repository']).toSet().length != 30) {
      throw const FormatException(
        'Bundled Runtime catalog must contain 30 unique engines.',
      );
    }
    return List.unmodifiable(sources);
  }
}

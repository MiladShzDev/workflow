import 'dart:convert';

import 'package:flutter/services.dart';

class WebProviderCatalogEntry {
  final String id;
  final String displayName;
  final Uri uri;
  final List<String> capabilities;

  const WebProviderCatalogEntry({
    required this.id,
    required this.displayName,
    required this.uri,
    required this.capabilities,
  });

  factory WebProviderCatalogEntry.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final name = json['display_name'];
    final url = json['url'];
    final type = json['provider_type'];
    final topLevelCapabilities = json['capabilities'];
    final profile = json['capability_profile'];

    if (id is! String ||
        id.trim().isEmpty ||
        name is! String ||
        name.trim().isEmpty ||
        url is! String ||
        type != 'web' ||
        topLevelCapabilities is! List ||
        profile is! Map ||
        profile['source'] != 'bundled' ||
        profile['version'] != 2 ||
        profile['capabilities'] is! List) {
      throw const FormatException('Invalid bundled web provider catalog entry');
    }

    final uri = Uri.tryParse(url);
    if (uri == null || uri.scheme != 'https' || uri.host.isEmpty) {
      throw const FormatException('Catalog provider URL must use HTTPS');
    }

    final capabilities = _parseCapabilities(topLevelCapabilities);
    final profileCapabilities = _parseCapabilities(
      profile['capabilities'] as List,
    );
    if (capabilities.isEmpty || profileCapabilities.isEmpty) {
      throw const FormatException('Catalog capability profile cannot be empty');
    }
    if (!_sameCapabilities(capabilities, profileCapabilities)) {
      throw const FormatException(
        'Catalog capabilities must match the capability profile',
      );
    }

    return WebProviderCatalogEntry(
      id: id,
      displayName: name,
      uri: uri,
      capabilities: List.unmodifiable(capabilities),
    );
  }

  static List<String> _parseCapabilities(List values) {
    if (values.any(
      (value) => value is! String || value.trim().isEmpty,
    )) {
      throw const FormatException(
        'Catalog capabilities must be non-empty strings',
      );
    }
    final capabilities = values.cast<String>().toList(growable: false);
    if (capabilities.toSet().length != capabilities.length) {
      throw const FormatException('Catalog capabilities must be unique');
    }
    return capabilities;
  }

  static bool _sameCapabilities(List<String> left, List<String> right) {
    if (left.length != right.length) return false;
    for (var index = 0; index < left.length; index++) {
      if (left[index] != right[index]) return false;
    }
    return true;
  }
}

class WebProviderCatalog {
  static const String assetPath =
      'assets/web_interaction/provider_catalog.json';

  static Future<List<WebProviderCatalogEntry>> load() async {
    final source = await rootBundle.loadString(assetPath);
    final decoded = jsonDecode(source);

    if (decoded is! Map ||
        decoded['schema_version'] != 2 ||
        decoded['providers'] is! List) {
      throw const FormatException('Unsupported bundled web provider catalog');
    }

    final entries = (decoded['providers'] as List)
        .map((entry) {
          if (entry is! Map) {
            throw const FormatException('Invalid catalog entry');
          }
          return WebProviderCatalogEntry.fromJson(
            Map<String, dynamic>.from(entry),
          );
        })
        .toList(growable: false);

    final ids = entries.map((entry) => entry.id).toSet();
    if (ids.length != entries.length) {
      throw const FormatException('Catalog provider IDs must be unique');
    }

    return List.unmodifiable(entries);
  }
}

import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../models/gguf_artifact_policy.dart';

class ProviderDefinitionService {
  static const String baseUrl = 'http://127.0.0.1:8765';
  static const Duration requestTimeout = Duration(seconds: 10);

  static http.Client _client = http.Client();

  static void setHttpClient(http.Client client) {
    _client = client;
  }

  static void resetHttpClient() {
    _client = http.Client();
  }

  static Future<List<Map<String, dynamic>>> list({
    bool includeDisabled = true,
  }) async {
    final response = await _client
        .get(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions?include_disabled=$includeDisabled',
          ),
        )
        .timeout(requestTimeout);
    if (response.statusCode != 200) {
      final data = _decodeMap(response.body);
      final detail = data?['detail'];
      final message = detail is String && detail.trim().isNotEmpty
          ? detail.trim()
          : 'HTTP ${response.statusCode}';
      throw Exception('Failed to load provider definitions: $message');
    }
    final data = _decodeMap(response.body);
    final providers = data?['providers'];
    if (providers is! List) {
      throw Exception('Invalid provider definitions response');
    }
    return providers.map((item) {
      if (item is! Map) throw Exception('Invalid provider definition entry');
      final value = Map<String, dynamic>.from(item);
      _requireString(value, 'id');
      _requireString(value, 'display_name');
      _requireString(value, 'provider_type');
      if (value['enabled'] is! bool) {
        throw Exception('Invalid provider enabled flag');
      }
      return value;
    }).toList();
  }

  static Future<Map<String, dynamic>> createLocalGguf({
    required String modelId,
    required String modelPath,
  }) async {
    final normalizedId = modelId.trim();
    final normalizedPath = modelPath.trim();
    if (normalizedId.isEmpty || normalizedPath.isEmpty) {
      throw ArgumentError('A model identifier and absolute file path are required.');
    }
    if (!File(normalizedPath).isAbsolute) {
      throw ArgumentError('The GGUF model path must be absolute.');
    }
    final filename = normalizedPath.split(Platform.pathSeparator).last;
    if (GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(filename)) {
      throw ArgumentError('A multimodal projector is not a standalone chat model.');
    }
    final slug = normalizedId.toLowerCase().replaceAll(RegExp('[^a-z0-9]+'), '-');
    final providerSlug = slug.length > 70 ? slug.substring(0, 70) : slug;
    final id = 'local-gguf-${providerSlug.isEmpty ? 'model' : providerSlug}';
    return create(
      id: id,
      displayName: normalizedId,
      providerType: 'local',
      endpoint: 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
      configuration: {
        'model_kind': 'gguf',
        'model_path': normalizedPath,
        'body': {'model_path': normalizedPath, 'max_tokens': 512},
      },
      capabilities: const ['chat', 'text-generation'],
    );
  }

  static Future<Map<String, dynamic>> create({
    required String id,
    required String displayName,
    required String providerType,
    String? endpoint,
    Map<String, dynamic>? configuration,
    List<String> capabilities = const <String>[],
  }) async {
    final response = await _client
        .post(
          Uri.parse('$baseUrl/api/v1/provider-definitions'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'id': id,
            'display_name': displayName,
            'provider_type': providerType,
            'endpoint': endpoint,
            'capabilities': capabilities,
            'enabled': true,
            'configuration': configuration ?? <String, dynamic>{},
            'secret_refs': <String, String>{},
          }),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to create provider definition');
  }

  static Future<Map<String, dynamic>> update(
    String id, {
    String? displayName,
    String? endpoint,
    List<String>? capabilities,
    bool? enabled,
    Map<String, dynamic>? configuration,
  }) async {
    final body = <String, dynamic>{};
    if (displayName != null) body['display_name'] = displayName;
    if (endpoint != null) body['endpoint'] = endpoint;
    if (capabilities != null) body['capabilities'] = capabilities;
    if (enabled != null) body['enabled'] = enabled;
    if (configuration != null) body['configuration'] = configuration;
    final response = await _client
        .patch(
          Uri.parse('$baseUrl/api/v1/provider-definitions/$id'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(body),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to update provider definition');
  }

  static Future<Map<String, dynamic>> setEnabled(
    String id,
    bool enabled,
  ) async {
    final response = await _client
        .post(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions/$id/${enabled ? 'enable' : 'disable'}',
          ),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to change provider state');
  }

  static Future<void> delete(String id) async {
    final response = await _client
        .delete(Uri.parse('$baseUrl/api/v1/provider-definitions/$id'))
        .timeout(requestTimeout);
    if (response.statusCode != 204) {
      throw Exception('Failed to delete provider definition');
    }
  }

  static Map<String, dynamic> _decodeSuccess(
    http.Response response,
    String fallback,
  ) {
    Map<String, dynamic>? data;
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map) data = Map<String, dynamic>.from(decoded);
    } catch (_) {
      data = null;
    }
    if (response.statusCode < 200 ||
        response.statusCode >= 300 ||
        data == null) {
      final detail = data?['detail'];
      throw Exception(
        detail is String && detail.isNotEmpty ? detail : fallback,
      );
    }
    return data;
  }

  static Map<String, dynamic>? _decodeMap(String body) {
    final decoded = jsonDecode(body);
    if (decoded is! Map) return null;
    return Map<String, dynamic>.from(decoded);
  }

  static void _requireString(Map<String, dynamic> value, String key) {
    if (value[key] is! String || (value[key] as String).trim().isEmpty) {
      throw Exception('Invalid provider definition $key');
    }
  }
}

import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

class ChatImageAssetService {
  static const String _baseUrl = 'http://127.0.0.1:8765/api/v1/chat-assets';
  static final RegExp _assetIdPattern = RegExp(r'^ast_[A-Za-z0-9_-]{32}$');

  static Future<List<Map<String, dynamic>>> listSavedImages({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(Uri.parse(_baseUrl), headers: LocalBackendAuth.headers())
          .timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 ||
          decoded is! Map<String, dynamic> ||
          decoded['assets'] is! List) {
        throw StateError(
          'Could not list saved Chat images (HTTP ${response.statusCode}).',
        );
      }
      return (decoded['assets'] as List)
          .whereType<Map>()
          .map((asset) => Map<String, dynamic>.from(asset))
          .where(
            (asset) => asset['asset_id'] is String && asset['saved'] == true,
          )
          .toList(growable: false);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getMetadata({
    required String assetId,
    String? requestId,
    String? conversationId,
    http.Client? client,
  }) async {
    _validateIdentity(assetId, requestId, conversationId);
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final query = <String, String>{
        'request_id': ?requestId,
        'conversation_id': ?conversationId,
      };
      final uri = Uri.parse(
        '$_baseUrl/${Uri.encodeComponent(assetId)}',
      ).replace(queryParameters: query.isEmpty ? null : query);
      final response = await requestClient
          .get(uri, headers: LocalBackendAuth.headers())
          .timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 ||
          decoded is! Map<String, dynamic> ||
          decoded['asset_id'] != assetId ||
          decoded['purpose'] != 'generated' ||
          decoded['saved'] is! bool) {
        throw StateError(
          'Could not load Chat image metadata (HTTP ${response.statusCode}).',
        );
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Uint8List> getBytes({
    required String assetId,
    String? requestId,
    String? conversationId,
    http.Client? client,
  }) async {
    _validateIdentity(assetId, requestId, conversationId);
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final query = <String, String>{
        'request_id': ?requestId,
        'conversation_id': ?conversationId,
      };
      final uri = Uri.parse(
        '$_baseUrl/${Uri.encodeComponent(assetId)}/content',
      ).replace(queryParameters: query.isEmpty ? null : query);
      final response = await requestClient
          .get(uri, headers: LocalBackendAuth.headers())
          .timeout(const Duration(seconds: 30));
      final mediaType = response.headers['content-type']?.split(';').first;
      if (response.statusCode != 200 ||
          response.bodyBytes.isEmpty ||
          response.bodyBytes.length > 4 * 1024 * 1024 ||
          !const {
            'image/jpeg',
            'image/png',
            'image/webp',
          }.contains(mediaType)) {
        throw StateError(
          'Could not load Chat image asset (HTTP ${response.statusCode}).',
        );
      }
      return Uint8List.fromList(response.bodyBytes);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> createTransientInput({
    required Uint8List bytes,
    required String mediaType,
    required String requestId,
    required String conversationId,
    http.Client? client,
  }) async {
    if (bytes.isEmpty ||
        bytes.length > 4 * 1024 * 1024 ||
        !const {'image/jpeg', 'image/png', 'image/webp'}.contains(mediaType) ||
        requestId.trim().isEmpty ||
        conversationId.trim().isEmpty) {
      throw ArgumentError(
        'A bounded image and request ownership are required.',
      );
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_baseUrl/transient'),
            headers: {
              ...LocalBackendAuth.headers(),
              'content-type': 'application/json',
            },
            body: jsonEncode({
              'image_base64': base64Encode(bytes),
              'media_type': mediaType,
              'request_id': requestId,
              'conversation_id': conversationId,
            }),
          )
          .timeout(const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 201 ||
          decoded is! Map<String, dynamic> ||
          decoded['asset_id'] is! String ||
          decoded['purpose'] != 'input' ||
          decoded['saved'] != false) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'Could not attach image to Chat: ${code ?? response.statusCode}.',
        );
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<List<String>> createProviderOutput({
    required String providerId,
    required String requestId,
    required int captureGeneration,
    required List<Map<String, dynamic>> generatedMedia,
    http.Client? client,
  }) async {
    const eligibleProviders = {
      'chatgpt',
      'gemini',
      'copilot',
      'perplexity',
      'chatgpt_web',
      'gemini_web',
      'copilot_web',
      'perplexity_web',
    };
    if (!eligibleProviders.contains(providerId) ||
        requestId.trim().isEmpty ||
        requestId.length > 128 ||
        captureGeneration < 1 ||
        generatedMedia.isEmpty ||
        generatedMedia.length > 4) {
      throw ArgumentError('A request-bound supported Provider image output is required.');
    }

    var aggregateBytes = 0;
    var aggregateBase64Length = 0;
    for (final item in generatedMedia) {
      if (item.keys.toSet().difference({'media_type', 'image_base64'}).isNotEmpty ||
          !const {'image/jpeg', 'image/png', 'image/webp'}
              .contains(item['media_type']) ||
          item['image_base64'] is! String) {
        throw ArgumentError('Provider image media metadata is invalid.');
      }
      final encoded = item['image_base64'] as String;
      if (encoded.isEmpty || encoded.length > 5_592_408) {
        throw ArgumentError('Provider image exceeds the encoded byte limit.');
      }
      aggregateBase64Length += encoded.length;
      if (aggregateBase64Length > 22_369_632) {
        throw ArgumentError('Provider images exceed the aggregate encoded limit.');
      }
      late final List<int> bytes;
      try {
        bytes = base64Decode(encoded);
      } on FormatException {
        throw ArgumentError('Provider image bytes are not valid Base64.');
      }
      if (bytes.isEmpty || bytes.length > 4 * 1024 * 1024) {
        throw ArgumentError('Provider image exceeds the per-image byte limit.');
      }
      aggregateBytes += bytes.length;
      if (aggregateBytes > 16 * 1024 * 1024) {
        throw ArgumentError('Provider images exceed the aggregate byte limit.');
      }
    }

    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_baseUrl/provider-output'),
            headers: {
              ...LocalBackendAuth.headers(),
              'content-type': 'application/json',
            },
            body: jsonEncode({
              'provider_id': providerId,
              'request_id': requestId,
              'capture_generation': captureGeneration,
              'generated_media': generatedMedia,
            }),
          )
          .timeout(const Duration(seconds: 90));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 201 ||
          decoded is! Map<String, dynamic> ||
          decoded['provider_id'] != providerId ||
          decoded['request_id'] != requestId ||
          decoded['capture_generation'] != captureGeneration ||
          decoded['asset_ids'] is! List) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'Could not ingest Provider image output: ${code ?? response.statusCode}.',
        );
      }
      final assetIds = (decoded['asset_ids'] as List).cast<String>();
      if (assetIds.length != generatedMedia.length ||
          assetIds.toSet().length != assetIds.length ||
          assetIds.any((assetId) => !_assetIdPattern.hasMatch(assetId))) {
        throw StateError('Backend returned invalid Provider image asset references.');
      }
      return List.unmodifiable(assetIds);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<void> clearProviderOutput({
    required String providerId,
    required String requestId,
    required int captureGeneration,
    http.Client? client,
  }) async {
    const eligibleProviders = {
      'chatgpt',
      'gemini',
      'copilot',
      'perplexity',
      'chatgpt_web',
      'gemini_web',
      'copilot_web',
      'perplexity_web',
    };
    if (!eligibleProviders.contains(providerId) ||
        requestId.trim().isEmpty ||
        requestId.length > 128 ||
        captureGeneration < 1) {
      throw ArgumentError('A request-bound Provider capture identity is required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_baseUrl/provider-output/cleanup'),
            headers: {
              ...LocalBackendAuth.headers(),
              'content-type': 'application/json',
            },
            body: jsonEncode({
              'provider_id': providerId,
              'request_id': requestId,
              'capture_generation': captureGeneration,
            }),
          )
          .timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 ||
          decoded is! Map<String, dynamic> ||
          decoded['success'] != true) {
        throw StateError('Could not clean up incomplete Provider image output.');
      }
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> saveGenerated({
    required String assetId,
    required String requestId,
    required String conversationId,
    http.Client? client,
  }) async {
    _validateIdentity(assetId, requestId, conversationId);
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_baseUrl/${Uri.encodeComponent(assetId)}/save'),
            headers: {
              ...LocalBackendAuth.headers(),
              'content-type': 'application/json',
            },
            body: jsonEncode({
              'request_id': requestId,
              'conversation_id': conversationId,
            }),
          )
          .timeout(const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 ||
          decoded is! Map<String, dynamic> ||
          decoded['asset_id'] != assetId ||
          decoded['saved'] != true) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'Could not save Chat image: ${code ?? response.statusCode}.',
        );
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static void _validateIdentity(
    String assetId,
    String? requestId,
    String? conversationId,
  ) {
    if (!_assetIdPattern.hasMatch(assetId) ||
        (requestId == null) != (conversationId == null) ||
        (requestId != null &&
            (requestId.trim().isEmpty || conversationId!.trim().isEmpty))) {
      throw ArgumentError('A valid Chat image asset identity is required.');
    }
  }
}

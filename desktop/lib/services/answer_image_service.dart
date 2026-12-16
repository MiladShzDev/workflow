import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// Local Backend client for images that were shown in a WebView Provider answer.
class AnswerImageService {
  static const String _baseUrl = 'http://127.0.0.1:8765/api/v1/answer-images';
  static final RegExp assetIdPattern = RegExp(r'^ans_[A-Za-z0-9_-]{32}$');
  static const int maxImageBytes = 4 * 1024 * 1024;

  /// Uploads downloaded image bytes for one running chat Request. Returns one
  /// asset ID per input, in order.
  static Future<List<String>> ingest({
    required String providerId,
    required String requestId,
    required List<Map<String, String>> images,
    http.Client? client,
  }) async {
    if (images.isEmpty || images.length > 12) {
      throw ArgumentError('Between 1 and 12 answer images are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse(_baseUrl),
            headers: {
              ...LocalBackendAuth.headers(),
              'content-type': 'application/json',
            },
            body: jsonEncode({
              'provider_id': providerId,
              'request_id': requestId,
              'images': images,
            }),
          )
          .timeout(const Duration(seconds: 90));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 201 ||
          decoded is! Map<String, dynamic> ||
          decoded['asset_ids'] is! List) {
        throw StateError('Could not store answer images (HTTP ${response.statusCode}).');
      }
      final ids = (decoded['asset_ids'] as List).cast<String>();
      if (ids.length != images.length ||
          ids.toSet().length != ids.length ||
          ids.any((id) => !assetIdPattern.hasMatch(id))) {
        throw StateError('Backend returned invalid answer image references.');
      }
      return List.unmodifiable(ids);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Uint8List> getBytes({
    required String assetId,
    required String conversationId,
    http.Client? client,
  }) async {
    if (!assetIdPattern.hasMatch(assetId) || conversationId.trim().isEmpty) {
      throw ArgumentError('A valid answer image identity is required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('$_baseUrl/${Uri.encodeComponent(assetId)}/content')
          .replace(queryParameters: {'conversation_id': conversationId});
      final response = await requestClient
          .get(uri, headers: LocalBackendAuth.headers())
          .timeout(const Duration(seconds: 30));
      final mediaType = response.headers['content-type']?.split(';').first;
      if (response.statusCode != 200 ||
          response.bodyBytes.isEmpty ||
          response.bodyBytes.length > maxImageBytes ||
          !const {'image/jpeg', 'image/png', 'image/webp'}.contains(mediaType)) {
        throw StateError('Could not load answer image (HTTP ${response.statusCode}).');
      }
      return Uint8List.fromList(response.bodyBytes);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }
}

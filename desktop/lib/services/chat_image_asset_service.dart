import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

class ChatImageAssetService {
  static const String _baseUrl = 'http://127.0.0.1:8765/api/v1/chat-assets';
  static final RegExp _assetIdPattern = RegExp(r'^ast_[A-Za-z0-9_-]{32};

  static Future<List<Map<String, dynamic>>> listSavedImages({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse(_baseUrl), headers: LocalBackendAuth.headers()).timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 || decoded is! Map<String, dynamic> || decoded['assets'] is! List) {
        throw StateError('Could not list saved Chat images (HTTP ${response.statusCode}).');
      }
      return (decoded['assets'] as List)
          .whereType<Map>()
          .map((asset) => Map<String, dynamic>.from(asset))
          .where((asset) => asset['asset_id'] is String && asset['saved'] == true)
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
        if (requestId != null) 'request_id': requestId,
        if (conversationId != null) 'conversation_id': conversationId,
      };
      final uri = Uri.parse(_baseUrl + '/' + Uri.encodeComponent(assetId)).replace(queryParameters: query.isEmpty ? null : query);
      final response = await requestClient.get(uri, headers: LocalBackendAuth.headers()).timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 || decoded is! Map<String, dynamic> ||
          decoded['asset_id'] != assetId || decoded['purpose'] != 'generated' || decoded['saved'] is! bool) {
        throw StateError('Could not load Chat image metadata (HTTP ${response.statusCode}).');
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
        if (requestId != null) 'request_id': requestId,
        if (conversationId != null) 'conversation_id': conversationId,
      };
      final uri = Uri.parse(_baseUrl + '/' + Uri.encodeComponent(assetId) + '/content').replace(queryParameters: query.isEmpty ? null : query);
      final response = await requestClient.get(uri, headers: LocalBackendAuth.headers()).timeout(const Duration(seconds: 30));
      final mediaType = response.headers['content-type']?.split(';').first;
      if (response.statusCode != 200 || response.bodyBytes.isEmpty || response.bodyBytes.length > 4 * 1024 * 1024 ||
          !const {'image/jpeg', 'image/png', 'image/webp'}.contains(mediaType)) {
        throw StateError('Could not load Chat image asset (HTTP ${response.statusCode}).');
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
    if (bytes.isEmpty || bytes.length > 4 * 1024 * 1024 ||
        !const {'image/jpeg', 'image/png', 'image/webp'}.contains(mediaType) ||
        requestId.trim().isEmpty || conversationId.trim().isEmpty) {
      throw ArgumentError('A bounded image and request ownership are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.post(
        Uri.parse(_baseUrl + '/transient'),
        headers: {...LocalBackendAuth.headers(), 'content-type': 'application/json'},
        body: jsonEncode({
          'image_base64': base64Encode(bytes),
          'media_type': mediaType,
          'request_id': requestId,
          'conversation_id': conversationId,
        }),
      ).timeout(const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 201 || decoded is! Map<String, dynamic> ||
          decoded['asset_id'] is! String || decoded['purpose'] != 'input' || decoded['saved'] != false) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError('Could not attach image to Chat: ${code ?? response.statusCode}.');
      }
      return decoded;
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
      final response = await requestClient.post(
        Uri.parse(_baseUrl + '/' + Uri.encodeComponent(assetId) + '/save'),
        headers: {...LocalBackendAuth.headers(), 'content-type': 'application/json'},
        body: jsonEncode({'request_id': requestId, 'conversation_id': conversationId}),
      ).timeout(const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 || decoded is! Map<String, dynamic> ||
          decoded['asset_id'] != assetId || decoded['saved'] != true) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError('Could not save Chat image: ${code ?? response.statusCode}.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static void _validateIdentity(String assetId, String? requestId, String? conversationId) {
    if (!_assetIdPattern.hasMatch(assetId) || (requestId == null) != (conversationId == null) ||
        (requestId != null && (requestId.trim().isEmpty || conversationId!.trim().isEmpty))) {
      throw ArgumentError('A valid Chat image asset identity is required.');
    }
  }
});

  static Future<List<Map<String, dynamic>>> listSavedImages({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse(_baseUrl), headers: LocalBackendAuth.headers()).timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 || decoded is! Map<String, dynamic> || decoded['assets'] is! List) {
        throw StateError('Could not list saved Chat images (HTTP ${response.statusCode}).');
      }
      return (decoded['assets'] as List)
          .whereType<Map>()
          .map((asset) => Map<String, dynamic>.from(asset))
          .where((asset) => asset['asset_id'] is String && asset['saved'] == true)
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
        if (requestId != null) 'request_id': requestId,
        if (conversationId != null) 'conversation_id': conversationId,
      };
      final uri = Uri.parse(_baseUrl + '/' + Uri.encodeComponent(assetId)).replace(queryParameters: query.isEmpty ? null : query);
      final response = await requestClient.get(uri, headers: LocalBackendAuth.headers()).timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 || decoded is! Map<String, dynamic> ||
          decoded['asset_id'] != assetId || decoded['purpose'] != 'generated' || decoded['saved'] is! bool) {
        throw StateError('Could not load Chat image metadata (HTTP ${response.statusCode}).');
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
        if (requestId != null) 'request_id': requestId,
        if (conversationId != null) 'conversation_id': conversationId,
      };
      final uri = Uri.parse(_baseUrl + '/' + Uri.encodeComponent(assetId) + '/content').replace(queryParameters: query.isEmpty ? null : query);
      final response = await requestClient.get(uri, headers: LocalBackendAuth.headers()).timeout(const Duration(seconds: 30));
      final mediaType = response.headers['content-type']?.split(';').first;
      if (response.statusCode != 200 || response.bodyBytes.isEmpty || response.bodyBytes.length > 4 * 1024 * 1024 ||
          !const {'image/jpeg', 'image/png', 'image/webp'}.contains(mediaType)) {
        throw StateError('Could not load Chat image asset (HTTP ${response.statusCode}).');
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
    if (bytes.isEmpty || bytes.length > 4 * 1024 * 1024 ||
        !const {'image/jpeg', 'image/png', 'image/webp'}.contains(mediaType) ||
        requestId.trim().isEmpty || conversationId.trim().isEmpty) {
      throw ArgumentError('A bounded image and request ownership are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.post(
        Uri.parse(_baseUrl + '/transient'),
        headers: {...LocalBackendAuth.headers(), 'content-type': 'application/json'},
        body: jsonEncode({
          'image_base64': base64Encode(bytes),
          'media_type': mediaType,
          'request_id': requestId,
          'conversation_id': conversationId,
        }),
      ).timeout(const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 201 || decoded is! Map<String, dynamic> ||
          decoded['asset_id'] is! String || decoded['purpose'] != 'input' || decoded['saved'] != false) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError('Could not attach image to Chat: ${code ?? response.statusCode}.');
      }
      return decoded;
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
      final response = await requestClient.post(
        Uri.parse(_baseUrl + '/' + Uri.encodeComponent(assetId) + '/save'),
        headers: {...LocalBackendAuth.headers(), 'content-type': 'application/json'},
        body: jsonEncode({'request_id': requestId, 'conversation_id': conversationId}),
      ).timeout(const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 || decoded is! Map<String, dynamic> ||
          decoded['asset_id'] != assetId || decoded['saved'] != true) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError('Could not save Chat image: ${code ?? response.statusCode}.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static void _validateIdentity(String assetId, String? requestId, String? conversationId) {
    if (!_assetIdPattern.hasMatch(assetId) || (requestId == null) != (conversationId == null) ||
        (requestId != null && (requestId.trim().isEmpty || conversationId!.trim().isEmpty))) {
      throw ArgumentError('A valid Chat image asset identity is required.');
    }
  }
}
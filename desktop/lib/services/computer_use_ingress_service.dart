import 'dart:convert';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// Authenticated Desktop client for inbound Computer Use capture and approval.
/// Explicit file bytes are uploaded to Backend; capture responses expose opaque refs only.
class ComputerUseIngressService {
  ComputerUseIngressService._();

  static const String _base = 'http://127.0.0.1:8765/api/v1/computer-use';

  static Future<Map<String, dynamic>> createSession({
    required String requestId, required String conversationId,
    required String providerId, required String modelId, required String prompt,
    http.Client? client,
  }) => _request(
    client: client, method: 'POST', uri: Uri.parse('$_base/sessions'),
    expectedStatus: 201, resultKey: 'session',
    body: {'schema_version': 1, 'computer_use_enabled': true,
      'request_id': requestId, 'conversation_id': conversationId,
      'provider_id': providerId, 'model_id': modelId, 'prompt': prompt},
  );

  static Future<List<Map<String, dynamic>>> listApplications({
    required String requestId, http.Client? client,
  }) async {
    final response = await _request(
      client: client, method: 'GET',
      uri: Uri.parse('$_base/capture/applications').replace(queryParameters: {'request_id': requestId}),
      expectedStatus: 200,
    );
    final items = response['applications'];
    if (items is! List) throw const FormatException('Malformed application discovery response.');
    return items.map((item) {
      if (item is! Map) throw const FormatException('Malformed application descriptor.');
      return Map<String, dynamic>.from(item);
    }).toList(growable: false);
  }

  static Future<List<Map<String, dynamic>>> listWindows({
    required String requestId, required String applicationId, http.Client? client,
  }) async {
    final response = await _request(
      client: client, method: 'GET',
      uri: Uri.parse('$_base/capture/windows').replace(queryParameters: {
        'request_id': requestId, 'application_id': applicationId,
      }),
      expectedStatus: 200,
    );
    final items = response['windows'];
    if (items is! List) throw const FormatException('Malformed window discovery response.');
    return items.map((item) {
      if (item is! Map) throw const FormatException('Malformed window descriptor.');
      return Map<String, dynamic>.from(item);
    }).toList(growable: false);
  }

  static Future<Map<String, dynamic>> captureWindow({
    required String requestId, required String conversationId,
    required String providerId, required String modelId,
    required String applicationId, required String windowId,
    required String idempotencyKey, http.Client? client,
  }) => _request(
    client: client, method: 'POST', uri: Uri.parse('$_base/capture/window'),
    expectedStatus: 201, resultKey: 'capture',
    body: {'schema_version': 1, 'computer_use_enabled': true,
      'request_id': requestId, 'conversation_id': conversationId,
      'provider_id': providerId, 'model_id': modelId,
      'application_id': applicationId, 'window_id': windowId,
      'idempotency_key': idempotencyKey},
  );

  static Future<Map<String, dynamic>> captureImageFile({
    required String requestId,
    required String conversationId,
    required String providerId,
    required String modelId,
    required String filename,
    required String mediaType,
    required List<int> bytes,
    http.Client? client,
  }) async {
    if (bytes.isEmpty || bytes.length > 8 * 1024 * 1024 ||
        !const {'image/png', 'image/jpeg'}.contains(mediaType) ||
        filename.trim().isEmpty || filename.length > 255) {
      throw ArgumentError('Only a non-empty PNG/JPEG image up to 8 MiB can be shared.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('$_base/capture/file').replace(queryParameters: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'provider_id': providerId,
        'model_id': modelId,
        'filename': filename,
      });
      final request = http.Request('POST', uri)
        ..headers.addAll(LocalBackendAuth.headers({'content-type': mediaType}))
        ..bodyBytes = bytes;
      final streamed = await requestClient.send(request).timeout(const Duration(seconds: 30));
      final response = await http.Response.fromStream(streamed);
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 201 || decoded is! Map<String, dynamic> ||
          decoded['success'] != true || decoded['capture'] is! Map<String, dynamic> ||
          decoded['disclosure_approval_required'] != true) {
        final status = decoded is Map ? decoded['status'] : null;
        throw FormatException('Selected image upload failed: ${status ?? 'HTTP_${response.statusCode}'}');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> createDisclosure({
    required String requestId, required String conversationId,
    required String providerId, required String modelId,
    required String payloadRef, required String idempotencyKey,
    http.Client? client,
  }) {
    if (payloadRef.trim().isEmpty) throw ArgumentError('A payload reference is required.');
    return _request(
      client: client, method: 'POST', uri: Uri.parse('$_base/disclosures'),
      expectedStatus: 201, resultKey: 'disclosure',
      body: {'schema_version': 1, 'computer_use_enabled': true,
        'request_id': requestId, 'conversation_id': conversationId,
        'provider_id': providerId, 'model_id': modelId,
        'payload_ref': payloadRef, 'idempotency_key': idempotencyKey},
    );
  }

  static Future<Map<String, dynamic>> decideDisclosure({
    required String disclosureId, required String conversationId,
    required String digest, required String decision, http.Client? client,
  }) {
    if (!const {'approved', 'rejected'}.contains(decision) ||
        !RegExp(r'^[0-9a-f]{64}$').hasMatch(digest)) {
      throw ArgumentError('Invalid disclosure decision or digest.');
    }
    return _request(
      client: client, method: 'POST',
      uri: Uri.parse('$_base/disclosures/${Uri.encodeComponent(disclosureId)}/decision'),
      expectedStatus: 200, resultKey: 'disclosure',
      body: {'conversation_id': conversationId, 'digest': digest, 'decision': decision},
    );
  }

  static Future<Map<String, dynamic>> _request({
    required String method, required Uri uri, required int expectedStatus,
    Map<String, dynamic>? body, String? resultKey, http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final headers = LocalBackendAuth.headers({
        if (body != null) 'content-type': 'application/json',
      });
      final response = method == 'GET'
          ? await requestClient.get(uri, headers: headers).timeout(const Duration(seconds: 15))
          : await requestClient.post(uri, headers: headers, body: jsonEncode(body)).timeout(const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic> || response.statusCode != expectedStatus ||
          decoded['success'] != true ||
          (resultKey != null && decoded[resultKey] is! Map<String, dynamic>)) {
        final status = decoded is Map ? decoded['status'] : null;
        throw FormatException('Computer Use ingress failed: ${status ?? 'HTTP_${response.statusCode}'}');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }
}

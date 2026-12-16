import 'dart:convert';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// Authenticated Desktop client for text-only Computer Use ingress and disclosure approval.
class ComputerUseIngressService {
  ComputerUseIngressService._();

  static const String _base = 'http://127.0.0.1:8765/api/v1/computer-use';
  static const int maxTextFileBytes = 64 * 1024;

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

  static Future<Map<String, dynamic>> uploadTextFile({
    required String requestId,
    required String conversationId,
    required String providerId,
    required String modelId,
    required String filename,
    required String mediaType,
    required List<int> bytes,
    http.Client? client,
  }) async {
    const allowed = {
      'text/plain': {'.txt'},
      'text/markdown': {'.md', '.markdown'},
      'application/json': {'.json'},
      'text/csv': {'.csv'},
    };
    final extension = filename.contains('.') ? '.${filename.split('.').last.toLowerCase()}' : '';
    final validName = filename.trim().isNotEmpty && filename == filename.trim() &&
        filename.length <= 240 && !filename.contains('/') && !filename.contains(String.fromCharCode(92)) &&
        !filename.contains('..');
    final allowedExtensions = allowed[mediaType];
    if (!validName || allowedExtensions == null ||
        !allowedExtensions.contains(extension) || bytes.isEmpty ||
        bytes.length > maxTextFileBytes) {
      throw ArgumentError('Only bounded UTF-8 text files with a matching supported extension can be shared.');
    }
    try {
      final decoded = utf8.decode(bytes, allowMalformed: false);
      if (decoded.contains('\u0000')) throw const FormatException('NUL is forbidden.');
    } on FormatException {
      throw ArgumentError('Text file must contain valid UTF-8 without NUL characters.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('$_base/ingress/text-file').replace(queryParameters: {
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
      final decodedResponse = jsonDecode(response.body);
      if (response.statusCode != 201 || decodedResponse is! Map<String, dynamic> ||
          decodedResponse['success'] != true || decodedResponse['ingress'] is! Map<String, dynamic> ||
          decodedResponse['disclosure_approval_required'] != true) {
        final status = decodedResponse is Map ? decodedResponse['status'] : null;
        throw FormatException('Selected text file upload failed: ${status ?? 'HTTP_${response.statusCode}'}');
      }
      return decodedResponse;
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

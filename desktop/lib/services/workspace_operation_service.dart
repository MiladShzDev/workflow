import 'dart:convert';
import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// Authenticated transport for the independent ADR-080 Workspace Operation
/// approval ledger. This service never invokes execution endpoints.
class WorkspaceOperationService {
  WorkspaceOperationService._();

  static const String _base =
      'http://127.0.0.1:8765/api/v1/computer-use/workspace-operations';

  static Future<List<Map<String, dynamic>>> list({
    required String conversationId,
    http.Client? client,
  }) async {
    _validateConversationId(conversationId);
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_base/list'),
            headers: {
              ...LocalBackendAuth.headers(),
              'content-type': 'application/json',
            },
            body: jsonEncode({'conversation_id': conversationId}),
          )
          .timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 ||
          decoded is! Map<String, dynamic> ||
          decoded['success'] != true ||
          decoded['operations'] is! List ||
          (decoded['operations'] as List)
              .any((item) => item is! Map<String, dynamic>)) {
        throw const FormatException(
          'Workspace Operation list violates its authenticated contract.',
        );
      }
      return (decoded['operations'] as List)
          .cast<Map<String, dynamic>>()
          .toList(growable: false);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> decide({
    required String operationId,
    required String requestId,
    required String conversationId,
    required String approvalId,
    required String operationDigest,
    required String decision,
    http.Client? client,
  }) async {
    _validateOpaqueId(operationId, 'operationId');
    _validateId(requestId, 'requestId');
    _validateConversationId(conversationId);
    _validateOpaqueId(approvalId, 'approvalId');
    if (!RegExp(r'^[0-9a-f]{64}$').hasMatch(operationDigest)) {
      throw ArgumentError.value(operationDigest, 'operationDigest');
    }
    if (decision != 'approved' && decision != 'rejected') {
      throw ArgumentError.value(decision, 'decision');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_base/${Uri.encodeComponent(operationId)}/decision'),
            headers: {
              ...LocalBackendAuth.headers(),
              'content-type': 'application/json',
            },
            body: jsonEncode({
              'request_id': requestId,
              'conversation_id': conversationId,
              'approval_id': approvalId,
              'operation_digest': operationDigest,
              'decision': decision,
            }),
          )
          .timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 ||
          decoded is! Map<String, dynamic> ||
          decoded['success'] != true ||
          decoded['operation'] is! Map<String, dynamic>) {
        final status = decoded is Map ? decoded['status'] : null;
        throw FormatException(
          'Workspace Operation decision was rejected${status is String ? ': $status' : '.'}',
        );
      }
      final operation = decoded['operation'] as Map<String, dynamic>;
      if (operation['operation_id'] != operationId ||
          operation['operation_digest'] != operationDigest ||
          operation['request_id'] != requestId ||
          operation['conversation_id'] != conversationId ||
          operation['status'] != decision) {
        throw const FormatException(
          'Workspace Operation decision response binding mismatch.',
        );
      }
      return operation;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static void _validateConversationId(String value) {
    if (!RegExp(r'^[0-9a-f]{32}$').hasMatch(value)) {
      throw ArgumentError.value(value, 'conversationId');
    }
  }

  static void _validateOpaqueId(String value, String name) {
    if (!RegExp(r'^[0-9a-f]{32}

  static void _validateId(String value, String name) {
    if (value.trim().isEmpty || value.length > 256) {
      throw ArgumentError.value(value, name);
    }
  }
}
).hasMatch(value)) {
      throw ArgumentError.value(value, name);
    }
  }

  static void _validateId(String value, String name) {
    if (value.trim().isEmpty || value.length > 256) {
      throw ArgumentError.value(value, name);
    }
  }
}

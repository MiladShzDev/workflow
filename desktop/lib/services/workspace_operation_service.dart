import 'dart:convert';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// Authenticated transport for the independent ADR-080 Workspace Operation
/// approval ledger. This service never invokes execution endpoints.
class WorkspaceOperationService {
  WorkspaceOperationService._();

  static const String _base =
      'http://127.0.0.1:8765/api/v1/computer-use/workspace-operations';
  static final RegExp _opaqueIdPattern = RegExp(r'^[0-9a-f]{32}$');
  static final RegExp _digestPattern = RegExp(r'^[0-9a-f]{64}$');
  static const Set<String> _operationStatuses = {
    'awaiting_user_approval',
    'approved',
    'rejected',
    'executing',
    'succeeded',
    'failed',
    'outcome_unknown',
    'expired',
    'cancelled',
  };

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
      final operations = (decoded['operations'] as List)
          .cast<Map<String, dynamic>>();
      for (final operation in operations) {
        _validateOperationRecord(
          operation,
          expectedConversationId: conversationId,
        );
      }
      return operations.toList(growable: false);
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
    if (!_digestPattern.hasMatch(operationDigest)) {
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
      _validateOperationRecord(
        operation,
        expectedConversationId: conversationId,
      );
      if (operation['operation_id'] != operationId ||
          operation['operation_digest'] != operationDigest ||
          operation['request_id'] != requestId ||
          operation['approval_id'] != approvalId ||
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

  static void _validateOperationRecord(
    Map<String, dynamic> operation, {
    required String expectedConversationId,
  }) {
    final operationId = operation['operation_id'];
    final requestId = operation['request_id'];
    final conversationId = operation['conversation_id'];
    final approvalId = operation['approval_id'];
    final digest = operation['operation_digest'];
    final status = operation['status'];
    final envelope = operation['envelope'];
    if (operationId is! String ||
        !_opaqueIdPattern.hasMatch(operationId) ||
        requestId is! String ||
        requestId.trim().isEmpty ||
        requestId.length > 256 ||
        conversationId != expectedConversationId ||
        approvalId is! String ||
        !_opaqueIdPattern.hasMatch(approvalId) ||
        digest is! String ||
        !_digestPattern.hasMatch(digest) ||
        status is! String ||
        !_operationStatuses.contains(status) ||
        envelope is! Map<String, dynamic> ||
        envelope['operation_id'] != operationId ||
        envelope['request_id'] != requestId ||
        envelope['conversation_id'] != expectedConversationId) {
      throw const FormatException(
        'Workspace Operation record identity or schema is invalid.',
      );
    }
  }

  static void _validateConversationId(String value) {
    if (!_opaqueIdPattern.hasMatch(value)) {
      throw ArgumentError.value(value, 'conversationId');
    }
  }

  static void _validateOpaqueId(String value, String name) {
    if (!_opaqueIdPattern.hasMatch(value)) {
      throw ArgumentError.value(value, name);
    }
  }

  static void _validateId(String value, String name) {
    if (value.trim().isEmpty || value.length > 256) {
      throw ArgumentError.value(value, name);
    }
  }
}

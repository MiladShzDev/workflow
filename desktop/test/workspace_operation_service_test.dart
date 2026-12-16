import 'dart:convert';

import 'package:desktop/services/local_backend_auth.dart';
import 'package:desktop/services/workspace_operation_service.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

Future<void> _auth() async {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');
  TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
      .setMockMethodCallHandler(channel, (_) async => 'a' * 64);
  expect(await LocalBackendAuth.initialize(), isTrue);
}

void main() {
  setUpAll(_auth);
  final operationId = '1' * 32;
  final approvalId = 'a' * 32;
  const requestId = 'request-workspace-1';
  final conversationId = 'c' * 32;
  final digest = 'b' * 64;

  Map<String, dynamic> operationRecord({
    String? recordConversationId,
    String? envelopeConversationId,
    String? envelopeRequestId,
    String status = 'awaiting_user_approval',
  }) {
    final boundConversationId = recordConversationId ?? conversationId;
    return {
      'operation_id': operationId,
      'approval_id': approvalId,
      'request_id': requestId,
      'conversation_id': boundConversationId,
      'operation_digest': digest,
      'status': status,
      'envelope': {
        'operation_id': operationId,
        'request_id': envelopeRequestId ?? requestId,
        'conversation_id': envelopeConversationId ?? boundConversationId,
        'intent': 'Create a bounded source file',
        'actions': [],
      },
    };
  }

  test('lists Workspace Operations through the independent authenticated API',
      () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path,
          '/api/v1/computer-use/workspace-operations/list');
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      expect(jsonDecode(request.body), {'conversation_id': conversationId});
      return http.Response(
        jsonEncode({
          'success': true,
          'operations': [operationRecord()],
        }),
        200,
      );
    });

    final records = await WorkspaceOperationService.list(
      conversationId: conversationId,
      client: client,
    );
    expect(records.single['operation_id'], operationId);
  });

  test('rejects a list record bound to a different conversation', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operations': [
              operationRecord(recordConversationId: 'd' * 32),
            ],
          }),
          200,
        ));

    await expectLater(
      WorkspaceOperationService.list(
        conversationId: conversationId,
        client: client,
      ),
      throwsFormatException,
    );
  });

  test('rejects an envelope whose immutable conversation binding differs',
      () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operations': [
              operationRecord(envelopeConversationId: 'd' * 32),
            ],
          }),
          200,
        ));

    await expectLater(
      WorkspaceOperationService.list(
        conversationId: conversationId,
        client: client,
      ),
      throwsFormatException,
    );
  });

  test('rejects an envelope whose immutable request binding differs',
      () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operations': [operationRecord(envelopeRequestId: 'other-request')],
          }),
          200,
        ));

    await expectLater(
      WorkspaceOperationService.list(
        conversationId: conversationId,
        client: client,
      ),
      throwsFormatException,
    );
  });

  test('accepts a terminal cancelled Workspace Operation', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operations': [operationRecord(status: 'cancelled')],
          }),
          200,
        ));

    final records = await WorkspaceOperationService.list(
      conversationId: conversationId,
      client: client,
    );
    expect(records.single['status'], 'cancelled');
  });

  test('rejects an unknown Workspace Operation status', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operations': [operationRecord(status: 'ready_to_execute')],
          }),
          200,
        ));

    await expectLater(
      WorkspaceOperationService.list(
        conversationId: conversationId,
        client: client,
      ),
      throwsFormatException,
    );
  });

  test('decides against exact Workspace identity and digest without execution',
      () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path,
          '/api/v1/computer-use/workspace-operations/$operationId/decision');
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      expect(jsonDecode(request.body), {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'operation_digest': digest,
        'decision': 'approved',
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'operation': operationRecord(status: 'approved'),
        }),
        200,
      );
    });

    final record = await WorkspaceOperationService.decide(
      operationId: operationId,
      requestId: requestId,
      conversationId: conversationId,
      approvalId: approvalId,
      operationDigest: digest,
      decision: 'approved',
      client: client,
    );
    expect(record['status'], 'approved');
  });

  test('rejects a decision response with mismatched immutable identity',
      () async {
    final responseRecord = operationRecord(status: 'approved')
      ..['operation_digest'] = 'd' * 64;
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operation': responseRecord,
          }),
          200,
        ));

    await expectLater(
      WorkspaceOperationService.decide(
        operationId: operationId,
        requestId: requestId,
        conversationId: conversationId,
        approvalId: approvalId,
        operationDigest: digest,
        decision: 'approved',
        client: client,
      ),
      throwsFormatException,
    );
  });

  test('rejects a decision response with a different approval identity',
      () async {
    final responseRecord = operationRecord(status: 'approved')
      ..['approval_id'] = 'e' * 32;
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operation': responseRecord,
          }),
          200,
        ));

    await expectLater(
      WorkspaceOperationService.decide(
        operationId: operationId,
        requestId: requestId,
        conversationId: conversationId,
        approvalId: approvalId,
        operationDigest: digest,
        decision: 'approved',
        client: client,
      ),
      throwsFormatException,
    );
  });
}

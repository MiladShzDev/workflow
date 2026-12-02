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
          'operations': [
            {'operation_id': operationId, 'status': 'awaiting_user_approval'},
          ],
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
          'operation': {
            'operation_id': operationId,
            'request_id': requestId,
            'conversation_id': conversationId,
            'operation_digest': digest,
            'status': 'approved',
          },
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
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'success': true,
            'operation': {
              'operation_id': operationId,
              'request_id': requestId,
              'conversation_id': conversationId,
              'operation_digest': 'd' * 64,
              'status': 'approved',
            },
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

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/comfyui_workflow_service.dart';

void main() {
  const testHeaders = <String, String>{'Authorization': 'Bearer test-token'};

  test('reads and validates the fixed local ComfyUI status contract', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(
        request.url,
        Uri.parse('http://127.0.0.1:8765/api/v1/comfyui-workflows/status'),
      );
      return http.Response(
        jsonEncode({
          'available': true,
          'supported_tasks': ['image', 'video'],
          'execution_mode': 'user_owned_trusted_local',
          'process_lifecycle': 'user_owned_not_managed',
          'custom_nodes_disclosure': 'Trusted Local disclosure.',
        }),
        200,
      );
    });

    final status = await ComfyUIWorkflowService.getStatus(
      client: client,
      headers: () => testHeaders,
    );
    expect(status['available'], isTrue);
    expect(status['supported_tasks'], ['image', 'video']);
    expect(status['execution_mode'], 'user_owned_trusted_local');
  });

  test('rejects a status response that violates the contract', () async {
    final client = MockClient(
      (_) async => http.Response(
        jsonEncode({
          'available': true,
          'supported_tasks': ['image', 'audio'],
          'execution_mode': 'user_owned_trusted_local',
          'process_lifecycle': 'user_owned_not_managed',
          'custom_nodes_disclosure': null,
        }),
        200,
      ),
    );

    expect(
      () => ComfyUIWorkflowService.getStatus(
        client: client,
        headers: () => testHeaders,
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('surfaces unavailable Product API status without fallback', () async {
    final client = MockClient(
      (_) async => http.Response(
        jsonEncode({'detail': {'code': 'COMFYUI_NATIVE_WORKFLOW_PRODUCT_UNAVAILABLE'}}),
        503,
      ),
    );

    expect(
      () => ComfyUIWorkflowService.getStatus(
        client: client,
        headers: () => testHeaders,
      ),
      throwsA(isA<StateError>()),
    );
  });
}

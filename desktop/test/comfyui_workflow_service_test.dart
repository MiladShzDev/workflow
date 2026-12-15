import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/comfyui_workflow_service.dart';

void main() {
  const testHeaders = <String, String>{'Authorization': 'Bearer test-token'};
  const graph = <String, dynamic>{
    '1': {'class_type': 'User.CustomLoader', 'inputs': {}},
    '9': {
      'class_type': 'SaveImage',
      'inputs': {
        'images': ['1', 0],
      },
    },
  };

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
          'binding_state': 'verified',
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
          'binding_state': 'verified',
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

  test('accepts a lost Trusted Local process binding as unavailable', () async {
    final client = MockClient(
      (_) async => http.Response(
        jsonEncode({
          'available': false,
          'supported_tasks': ['image', 'video'],
          'execution_mode': 'user_owned_trusted_local',
          'binding_state': 'lost',
          'process_lifecycle': 'user_owned_not_managed',
          'custom_nodes_disclosure': 'Trusted Local disclosure.',
        }),
        200,
      ),
    );

    final status = await ComfyUIWorkflowService.getStatus(
      client: client,
      headers: () => testHeaders,
    );

    expect(status['available'], isFalse);
    expect(status['binding_state'], 'lost');
    expect(status['execution_mode'], 'user_owned_trusted_local');
  });

  test('rejects unknown native process binding states', () async {
    final client = MockClient(
      (_) async => http.Response(
        jsonEncode({
          'available': false,
          'supported_tasks': ['image', 'video'],
          'execution_mode': 'user_owned_trusted_local',
          'binding_state': 'stale-ish',
          'process_lifecycle': 'user_owned_not_managed',
          'custom_nodes_disclosure': 'Trusted Local disclosure.',
        }),
        200,
      ),
    );

    await expectLater(
      ComfyUIWorkflowService.getStatus(
        client: client,
        headers: () => testHeaders,
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('reads conversation-bound native workflow execution progress', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(
        request.url.path,
        '/api/v1/comfyui-workflows/progress/request-progress',
      );
      expect(
        request.url.queryParameters,
        {'conversation_id': 'conversation-progress'},
      );
      expect(request.headers['authorization'], 'Bearer test-token');
      return http.Response(
        jsonEncode({
          'request_id': 'request-progress',
          'conversation_id': 'conversation-progress',
          'task': 'video',
          'status': 'running',
          'stage': 'registering_output_assets',
        }),
        200,
      );
    });

    final progress = await ComfyUIWorkflowService.getProgress(
      requestId: 'request-progress',
      conversationId: 'conversation-progress',
      client: client,
      headers: () => testHeaders,
    );

    expect(progress['status'], 'running');
    expect(progress['stage'], 'registering_output_assets');
  });

  test('rejects native workflow progress with mismatched request ownership', () async {
    final client = MockClient(
      (_) async => http.Response(
        jsonEncode({
          'request_id': 'another-request',
          'conversation_id': 'conversation-progress',
          'task': 'video',
          'status': 'running',
          'stage': 'executing_user_workflow',
        }),
        200,
      ),
    );

    await expectLater(
      ComfyUIWorkflowService.getProgress(
        requestId: 'request-progress',
        conversationId: 'conversation-progress',
        client: client,
        headers: () => testHeaders,
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('surfaces unavailable Product API status without fallback', () async {
    final client = MockClient(
      (_) async => http.Response(
        jsonEncode({
          'detail': {'code': 'COMFYUI_NATIVE_WORKFLOW_PRODUCT_UNAVAILABLE'},
        }),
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

  test(
    'posts explicit Trusted Local process attachment and validates response',
    () async {
      final client = MockClient((request) async {
        expect(request.method, 'POST');
        expect(
          request.url,
          Uri.parse('http://127.0.0.1:8765/api/v1/comfyui-workflows/attach'),
        );
        expect(request.headers['authorization'], 'Bearer test-token');
        final payload = jsonDecode(request.body) as Map<String, dynamic>;
        expect(payload, {
          'process_id': 4321,
          'port': 8188,
          'trusted_local_acknowledged': true,
        });
        return http.Response(
          jsonEncode({
            'available': true,
            'execution_mode': 'user_owned_trusted_local',
            'process_lifecycle': 'user_owned_not_managed',
            'supported_tasks': ['image', 'video'],
          }),
          200,
        );
      });
      final result = await ComfyUIWorkflowService.attachUserProcess(
        processId: 4321,
        port: 8188,
        trustedLocalAcknowledged: true,
        client: client,
        headers: () => testHeaders,
      );
      expect(result['available'], isTrue);
    },
  );

  test('does not send process attachment without explicit consent', () async {
    var requests = 0;
    final client = MockClient((_) async {
      requests++;
      return http.Response('{}', 200);
    });
    await expectLater(
      ComfyUIWorkflowService.attachUserProcess(
        processId: 4321,
        port: 8188,
        trustedLocalAcknowledged: false,
        client: client,
        headers: () => testHeaders,
      ),
      throwsA(isA<ArgumentError>()),
    );
    expect(requests, 0);
  });

  test(
    'posts authenticated user-process detach and validates response',
    () async {
      final client = MockClient((request) async {
        expect(request.method, 'POST');
        expect(
          request.url,
          Uri.parse('http://127.0.0.1:8765/api/v1/comfyui-workflows/detach'),
        );
        expect(request.headers['authorization'], 'Bearer test-token');
        expect(request.body, isEmpty);
        return http.Response(
          jsonEncode({
            'detached': true,
            'available': false,
            'execution_mode': 'unavailable',
            'process_lifecycle': 'user_owned_not_managed',
          }),
          200,
        );
      });

      final result = await ComfyUIWorkflowService.detachUserProcess(
        client: client,
        headers: () => testHeaders,
      );

      expect(result['detached'], isTrue);
      expect(result['available'], isFalse);
    },
  );

  test(
    'rejects detach response that does not confirm process preservation',
    () async {
      final client = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'detached': true,
            'available': false,
            'execution_mode': 'unavailable',
            'process_lifecycle': 'terminated',
          }),
          200,
        ),
      );

      await expectLater(
        ComfyUIWorkflowService.detachUserProcess(
          client: client,
          headers: () => testHeaders,
        ),
        throwsA(isA<FormatException>()),
      );
    },
  );

  test('parses native workflow JSON without app-owned node admission', () {
    final parsed = ComfyUIWorkflowService.parseWorkflowGraph(
      Uint8List.fromList(utf8.encode(jsonEncode(graph))),
    );
    expect(parsed, graph);
  });

  test('rejects empty, non-object and oversized workflow JSON', () {
    expect(
      () => ComfyUIWorkflowService.parseWorkflowGraph(Uint8List(0)),
      throwsA(isA<FormatException>()),
    );
    expect(
      () => ComfyUIWorkflowService.parseWorkflowGraph(
        Uint8List.fromList(utf8.encode('[]')),
      ),
      throwsA(isA<FormatException>()),
    );
    expect(
      () => ComfyUIWorkflowService.parseWorkflowGraph(
        Uint8List(ComfyUIWorkflowService.maxWorkflowBytes + 1),
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test(
    'rejects output node IDs absent from the imported graph before dispatch',
    () async {
      var requests = 0;
      final client = MockClient((_) async {
        requests++;
        return http.Response('{}', 201);
      });

      await expectLater(
        ComfyUIWorkflowService.executeWorkflow(
          graph: graph,
          task: 'image',
          outputNodeIds: const ['9', 'missing-node'],
          requestId: 'request-missing-output',
          conversationId: 'conversation-missing-output',
          client: client,
          headers: () => testHeaders,
        ),
        throwsA(isA<ArgumentError>()),
      );
      expect(requests, 0);
    },
  );

  test('posts exact user graph and validates returned image assets', () async {
    final fingerprint = List.filled(64, 'a').join();
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(
        request.url,
        Uri.parse('http://127.0.0.1:8765/api/v1/comfyui-workflows/execute'),
      );
      expect(request.headers['authorization'], 'Bearer test-token');
      final payload = jsonDecode(request.body) as Map<String, dynamic>;
      expect(payload['graph'], graph);
      expect(payload['task'], 'image');
      expect(payload['output_node_ids'], ['9']);
      return http.Response(
        jsonEncode({
          'status': 'completed',
          'task': 'image',
          'workflow_fingerprint': fingerprint,
          'assets': [
            {
              'output_node_id': '9',
              'asset': {
                'asset_id': 'ast_12345678901234567890123456789012',
                'purpose': 'generated',
                'media_type': 'image/png',
                'saved': false,
              },
            },
          ],
          'saved': false,
        }),
        201,
      );
    });
    final result = await ComfyUIWorkflowService.executeWorkflow(
      graph: graph,
      task: 'image',
      outputNodeIds: const ['9'],
      requestId: 'request-1',
      conversationId: 'conversation-1',
      timeoutSeconds: 30,
      client: client,
      headers: () => testHeaders,
    );
    expect(result['workflow_fingerprint'], fingerprint);
    expect((result['assets'] as List).length, 1);
  });

  test(
    'rejects duplicate transient asset references in one response',
    () async {
      final asset = {
        'asset_id': 'ast_12345678901234567890123456789012',
        'purpose': 'generated',
        'media_type': 'image/png',
        'saved': false,
      };
      final client = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'status': 'completed',
            'task': 'image',
            'workflow_fingerprint': List.filled(64, 'a').join(),
            'assets': [
              {'output_node_id': '9', 'asset': asset},
              {'output_node_id': '9', 'asset': asset},
            ],
            'saved': false,
          }),
          201,
        ),
      );

      await expectLater(
        ComfyUIWorkflowService.executeWorkflow(
          graph: graph,
          task: 'image',
          outputNodeIds: const ['9'],
          requestId: 'request-duplicate-assets',
          conversationId: 'conversation-duplicate-assets',
          client: client,
          headers: () => testHeaders,
        ),
        throwsA(isA<FormatException>()),
      );
    },
  );

  test('accepts cached idempotent execution replay with HTTP 200', () async {
    final client = MockClient((request) async {
      return http.Response(
        jsonEncode({
          'status': 'completed',
          'task': 'image',
          'workflow_fingerprint': List.filled(64, 'd').join(),
          'assets': [
            {
              'output_node_id': '9',
              'asset': {
                'asset_id': 'ast_12345678901234567890123456789012',
                'purpose': 'generated',
                'media_type': 'image/png',
                'saved': false,
              },
            },
          ],
          'saved': false,
        }),
        200,
      );
    });

    final result = await ComfyUIWorkflowService.executeWorkflow(
      graph: graph,
      task: 'image',
      outputNodeIds: const ['9'],
      requestId: 'request-replay',
      conversationId: 'conversation-replay',
      client: client,
      headers: () => testHeaders,
    );
    expect(result['status'], 'completed');
    expect(result['request_id'], 'request-replay');
  });

  test(
    'supports video outputs with native workflow asset identities',
    () async {
      final client = MockClient((request) async {
        final payload = jsonDecode(request.body) as Map<String, dynamic>;
        expect(payload['task'], 'video');
        return http.Response(
          jsonEncode({
            'status': 'completed',
            'task': 'video',
            'workflow_fingerprint': List.filled(64, 'b').join(),
            'assets': [
              {
                'output_node_id': '9',
                'asset': {
                  'asset_id': 'vid_12345678901234567890123456789012',
                  'purpose': 'generated',
                  'media_type': 'video/mp4',
                  'saved': false,
                },
              },
            ],
            'saved': false,
          }),
          201,
        );
      });
      final result = await ComfyUIWorkflowService.executeWorkflow(
        graph: graph,
        task: 'video',
        outputNodeIds: const ['9'],
        requestId: 'request-2',
        conversationId: 'conversation-2',
        client: client,
        headers: () => testHeaders,
      );
      expect(result['task'], 'video');
    },
  );

  test(
    'rejects transient asset media types that do not match the task',
    () async {
      const scenarios = <Map<String, String>>[
        {
          'task': 'image',
          'asset_id': 'ast_12345678901234567890123456789012',
          'media_type': 'video/mp4',
        },
        {
          'task': 'video',
          'asset_id': 'vid_12345678901234567890123456789012',
          'media_type': 'image/png',
        },
      ];

      for (final scenario in scenarios) {
        final task = scenario['task']!;
        final client = MockClient(
          (_) async => http.Response(
            jsonEncode({
              'status': 'completed',
              'task': task,
              'workflow_fingerprint': List.filled(64, 'e').join(),
              'assets': [
                {
                  'output_node_id': '9',
                  'asset': {
                    'asset_id': scenario['asset_id'],
                    'purpose': 'generated',
                    'media_type': scenario['media_type'],
                    'saved': false,
                  },
                },
              ],
              'saved': false,
            }),
            201,
          ),
        );

        await expectLater(
          ComfyUIWorkflowService.executeWorkflow(
            graph: graph,
            task: task,
            outputNodeIds: const ['9'],
            requestId: 'request-media-$task',
            conversationId: 'conversation-media-$task',
            client: client,
            headers: () => testHeaders,
          ),
          throwsA(isA<FormatException>()),
        );
      }
    },
  );

  test(
    'rejects invalid output asset identity and invalid dispatch inputs',
    () async {
      final client = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'status': 'completed',
            'task': 'image',
            'workflow_fingerprint': List.filled(64, 'c').join(),
            'assets': [
              {
                'output_node_id': '9',
                'asset': {
                  'asset_id': 'vid_not-an-image',
                  'purpose': 'generated',
                  'media_type': 'image/png',
                  'saved': false,
                },
              },
            ],
            'saved': false,
          }),
          201,
        ),
      );
      await expectLater(
        ComfyUIWorkflowService.executeWorkflow(
          graph: graph,
          task: 'image',
          outputNodeIds: const ['9'],
          requestId: 'request-3',
          conversationId: 'conversation-3',
          client: client,
          headers: () => testHeaders,
        ),
        throwsA(isA<FormatException>()),
      );
      expect(
        () => ComfyUIWorkflowService.executeWorkflow(
          graph: graph,
          task: 'audio',
          outputNodeIds: const ['9'],
          requestId: 'request-4',
          conversationId: 'conversation-4',
          client: client,
          headers: () => testHeaders,
        ),
        throwsA(isA<ArgumentError>()),
      );
    },
  );
  test('treats a duplicate in-flight request as safely retryable', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/comfyui-workflows/execute');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['request_id'], 'request-retry');
      expect(body['conversation_id'], 'conversation-retry');
      return http.Response(
        jsonEncode({
          'detail': {'code': 'DUPLICATE_COMFYUI_NATIVE_WORKFLOW_REQUEST'},
        }),
        409,
      );
    });

    await expectLater(
      ComfyUIWorkflowService.executeWorkflow(
        graph: graph,
        task: 'image',
        outputNodeIds: const ['9'],
        requestId: 'request-retry',
        conversationId: 'conversation-retry',
        client: client,
        headers: () => testHeaders,
      ),
      throwsA(isA<ComfyUIWorkflowRetryableException>()),
    );
  });

  test('classifies a lost execution transport as retryable', () async {
    final client = MockClient(
      (_) async => throw http.ClientException('connection closed'),
    );

    await expectLater(
      ComfyUIWorkflowService.executeWorkflow(
        graph: graph,
        task: 'image',
        outputNodeIds: const ['9'],
        requestId: 'request-transport-retry',
        conversationId: 'conversation-transport-retry',
        client: client,
        headers: () => testHeaders,
      ),
      throwsA(isA<ComfyUIWorkflowRetryableException>()),
    );
  });

  test('retrieves request-owned image asset bytes', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/chat-assets/ast_12345678901234567890123456789012/content',
      );
      expect(request.url.queryParameters['request_id'], 'request-image');
      expect(
        request.url.queryParameters['conversation_id'],
        'conversation-image',
      );
      expect(request.headers['authorization'], 'Bearer test-token');
      return http.Response.bytes(
        [1, 2, 3],
        200,
        headers: {'content-type': 'image/png'},
      );
    });
    final bytes = await ComfyUIWorkflowService.getAssetBytes(
      task: 'image',
      assetId: 'ast_12345678901234567890123456789012',
      requestId: 'request-image',
      conversationId: 'conversation-image',
      client: client,
      headers: () => testHeaders,
    );
    expect(bytes, [1, 2, 3]);
  });

  test('retrieves request-owned video asset bytes', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/video-generation/assets/vid_12345678901234567890123456789012',
      );
      expect(request.url.queryParameters['request_id'], 'request-video');
      expect(
        request.url.queryParameters['conversation_id'],
        'conversation-video',
      );
      return http.Response.bytes(
        [4, 5, 6],
        200,
        headers: {'content-type': 'video/mp4'},
      );
    });
    final bytes = await ComfyUIWorkflowService.getAssetBytes(
      task: 'video',
      assetId: 'vid_12345678901234567890123456789012',
      requestId: 'request-video',
      conversationId: 'conversation-video',
      client: client,
      headers: () => testHeaders,
    );
    expect(bytes, [4, 5, 6]);
  });

  test('rejects mismatched task and asset identity', () {
    expect(
      () => ComfyUIWorkflowService.getAssetBytes(
        task: 'image',
        assetId: 'vid_12345678901234567890123456789012',
        requestId: 'request',
        conversationId: 'conversation',
      ),
      throwsA(isA<ArgumentError>()),
    );
  });
}

import 'dart:convert';

import 'package:desktop/services/computer_use_operation_service.dart';
import 'package:desktop/services/macos_visual_capture_service.dart';
import 'package:desktop/services/local_backend_auth.dart';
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
  final operationId = 'o' * 32;
  final approvalId = 'a' * 32;
  final actionId = 'x' * 32;
  final conversationId = 'c' * 32;
  const requestId = 'request-076';
  final digest = 'b' * 64;

  test('creates an Operation proposal with local authentication', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/computer-use/operations');
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      expect(jsonDecode(request.body), {
        'schema_version': 1,
        'request_id': requestId,
        'conversation_id': conversationId,
        'proposal': {
          'intent': {'goal': 'launch app'},
        },
        'idempotency_key': 'operation-create-1',
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'operation': {
            'operation_id': operationId,
            'status': 'pending_approval',
          },
        }),
        200,
      );
    });
    final result = await ComputerUseOperationService.create(
      requestId: requestId,
      conversationId: conversationId,
      proposal: {
        'intent': {'goal': 'launch app'},
      },
      idempotencyKey: 'operation-create-1',
      client: client,
    );
    expect((result['operation'] as Map)['operation_id'], operationId);
  });

  test(
    'requests API Computer Use inference with exact session identity',
    () async {
      final client = MockClient((request) async {
        expect(
          request.url.path,
          '/api/v1/computer-use/sessions/$requestId/api-inference',
        );
        expect(jsonDecode(request.body), {
          'request_id': requestId,
          'conversation_id': conversationId,
          'provider_id': 'provider-api',
          'model_id': 'gpt-4o-mini',
          'prompt': 'Bounded proposal prompt.',
        });
        return http.Response(
          jsonEncode({
            'success': true,
            'model_id': 'gpt-4o-mini',
            'response': '{"type":"computer_use_operation"}',
          }),
          200,
        );
      });
      final result = await ComputerUseOperationService.generateApiComputerUse(
        requestId: requestId,
        conversationId: conversationId,
        providerId: 'provider-api',
        modelId: 'gpt-4o-mini',
        prompt: 'Bounded proposal prompt.',
        client: client,
      );
      expect(result['model_id'], 'gpt-4o-mini');
    },
  );

  test('lists and reads Operations scoped to a conversation', () async {
    var calls = 0;
    final client = MockClient((request) async {
      calls++;
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      if (request.url.path == '/api/v1/computer-use/operations') {
        expect(request.method, 'GET');
        expect(request.url.queryParameters, {
          'conversation_id': conversationId,
        });
        return http.Response(
          jsonEncode({
            'success': true,
            'operations': [
              {'operation_id': operationId, 'status': 'approved'},
            ],
          }),
          200,
        );
      }
      expect(request.url.path, '/api/v1/computer-use/operations/$operationId');
      expect(request.url.queryParameters, {'conversation_id': conversationId});
      return http.Response(
        jsonEncode({
          'success': true,
          'operation': {'operation_id': operationId, 'status': 'approved'},
        }),
        200,
      );
    });
    final records = await ComputerUseOperationService.list(
      conversationId: conversationId,
      client: client,
    );
    final record = await ComputerUseOperationService.get(
      operationId: operationId,
      conversationId: conversationId,
      client: client,
    );
    expect(records.single['operation_id'], operationId);
    expect(record['operation']['status'], 'approved');
    expect(calls, 2);
  });

  test(
    'lists and reads an existing GGUF Operation without Task filtering',
    () async {
      final legacyOperation = {
        'operation_id': operationId,
        'status': 'awaiting_user_approval',
        'provider_id': 'legacy-local-provider',
        'model_id': 'gemma-3-4b-it-q4_0.gguf',
      };
      final client = MockClient((request) async {
        if (request.url.path == '/api/v1/computer-use/operations') {
          return http.Response(
            jsonEncode({
              'success': true,
              'operations': [legacyOperation],
            }),
            200,
          );
        }
        expect(
          request.url.path,
          '/api/v1/computer-use/operations/$operationId',
        );
        return http.Response(
          jsonEncode({'success': true, 'operation': legacyOperation}),
          200,
        );
      });

      final records = await ComputerUseOperationService.list(
        conversationId: conversationId,
        client: client,
      );
      final loaded = await ComputerUseOperationService.get(
        operationId: operationId,
        conversationId: conversationId,
        client: client,
      );

      expect(records.single['provider_id'], 'legacy-local-provider');
      expect(records.single['model_id'], 'gemma-3-4b-it-q4_0.gguf');
      expect(records.single['status'], 'awaiting_user_approval');
      expect(loaded['operation']['provider_id'], 'legacy-local-provider');
      expect(loaded['operation']['model_id'], 'gemma-3-4b-it-q4_0.gguf');
    },
  );

  test(
    'records an explicit decision against the exact approval digest',
    () async {
      final client = MockClient((request) async {
        expect(
          request.url.path,
          '/api/v1/computer-use/operations/$operationId/decision',
        );
        expect(jsonDecode(request.body), {
          'conversation_id': conversationId,
          'approval_id': approvalId,
          'digest': digest,
          'decision': 'approved',
          'visual_capture_consent': false,
          'visual_model_processing_consent': false,
          'visual_api_processing_consent': false,
          'visual_local_ocr_consent': false,
        });
        return http.Response(
          jsonEncode({
            'success': true,
            'operation': {'operation_id': operationId, 'status': 'approved'},
          }),
          200,
        );
      });
      final result = await ComputerUseOperationService.decide(
        operationId: operationId,
        conversationId: conversationId,
        approvalId: approvalId,
        digest: digest,
        decision: 'approved',
        client: client,
      );
      expect((result['operation'] as Map)['status'], 'approved');
    },
  );

  test('records separate consent for API image processing', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/decision',
      );
      expect(jsonDecode(request.body), {
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'decision': 'approved',
        'visual_capture_consent': true,
        'visual_model_processing_consent': false,
        'visual_api_processing_consent': true,
        'visual_local_ocr_consent': false,
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'operation': {'operation_id': operationId, 'status': 'approved'},
        }),
        200,
      );
    });
    await ComputerUseOperationService.decide(
      operationId: operationId,
      conversationId: conversationId,
      approvalId: approvalId,
      digest: digest,
      decision: 'approved',
      visualCaptureConsent: true,
      visualApiProcessingConsent: true,
      client: client,
    );
  });

  test('records separate local OCR consent in Operation decision', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/decision',
      );
      expect(jsonDecode(request.body), {
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'decision': 'approved',
        'visual_capture_consent': true,
        'visual_model_processing_consent': false,
        'visual_api_processing_consent': false,
        'visual_local_ocr_consent': true,
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'operation': {'operation_id': operationId, 'status': 'approved'},
        }),
        200,
      );
    });
    await ComputerUseOperationService.decide(
      operationId: operationId,
      conversationId: conversationId,
      approvalId: approvalId,
      digest: digest,
      decision: 'approved',
      visualCaptureConsent: true,
      visualLocalOcrConsent: true,
      client: client,
    );
  });

  test('sends exact Operation-bound local OCR evidence request', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/local-ocr',
      );
      expect(jsonDecode(request.body), {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'evidence_ref': 'evidence-reference',
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'result': {
            'schema_version': 1,
            'status': 'complete',
            'source': 'local_apple_vision',
            'content_trust': 'untrusted_observation',
            'text': 'Visible label',
            'lines': [
              {
                'text': 'Visible label',
                'confidence': 0.98,
                'bounding_box': {
                  'x': 0.1,
                  'y': 0.2,
                  'width': 0.3,
                  'height': 0.1,
                },
              },
            ],
            'truncated': false,
            'media_bytes_included': false,
          },
        }),
        200,
      );
    });
    final result = await ComputerUseOperationService.recognizeLocalOCR(
      operationId: operationId,
      requestId: requestId,
      conversationId: conversationId,
      approvalId: approvalId,
      digest: digest,
      evidenceRef: 'evidence-reference',
      client: client,
    );
    expect(result['text'], 'Visible label');
    expect(result['content_trust'], 'untrusted_observation');
  });

  test(
    'rejects local OCR text beyond the 32 KiB contract budget',
    () async {
      final client = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'success': true,
            'result': {
              'schema_version': 1,
              'status': 'complete',
              'source': 'local_apple_vision',
              'content_trust': 'untrusted_observation',
              'text': 'x' * 32769,
              'lines': [],
              'truncated': false,
              'media_bytes_included': false,
            },
          }),
          200,
        ),
      );
      await expectLater(
        ComputerUseOperationService.recognizeLocalOCR(
          operationId: operationId,
          requestId: requestId,
          conversationId: conversationId,
          approvalId: approvalId,
          digest: digest,
          evidenceRef: 'evidence-reference',
          client: client,
        ),
        throwsA(isA<FormatException>()),
      );
    },
  );

  test(
    'rejects local OCR geometry outside normalized image bounds',
    () async {
      final client = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'success': true,
            'result': {
              'schema_version': 1,
              'status': 'complete',
              'source': 'local_apple_vision',
              'content_trust': 'untrusted_observation',
              'text': 'Visible label',
              'lines': [
                {
                  'text': 'Visible label',
                  'confidence': 0.98,
                  'bounding_box': {
                    'x': 0.9,
                    'y': 0.2,
                    'width': 0.3,
                    'height': 0.1,
                  },
                },
              ],
              'truncated': false,
              'media_bytes_included': false,
            },
          }),
          200,
        ),
      );
      await expectLater(
        ComputerUseOperationService.recognizeLocalOCR(
          operationId: operationId,
          requestId: requestId,
          conversationId: conversationId,
          approvalId: approvalId,
          digest: digest,
          evidenceRef: 'evidence-reference',
          client: client,
        ),
        throwsA(isA<FormatException>()),
      );
    },
  );

  test('sends exact API image inference binding', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/vision-inference',
      );
      expect(jsonDecode(request.body), {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'evidence_ref': 'evidence-reference',
        'prompt': 'Describe the visible state.',
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'model_id': 'gpt-4o-mini',
          'response': 'A text editor is open.',
        }),
        200,
      );
    });
    final result = await ComputerUseOperationService.inferWithApiVision(
      operationId: operationId,
      requestId: requestId,
      conversationId: conversationId,
      approvalId: approvalId,
      digest: digest,
      evidenceRef: 'evidence-reference',
      prompt: 'Describe the visible state.',
      client: client,
    );
    expect(result['response'], 'A text editor is open.');
  });

  test('sends API text target resolution without image evidence', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/text-inference',
      );
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body.keys.toSet(), {
        'request_id',
        'conversation_id',
        'approval_id',
        'digest',
        'prompt',
      });
      expect(body['prompt'], 'Resolve only from the AX snapshot.');
      return http.Response(
        jsonEncode({
          'success': true,
          'model_id': 'gpt-4o-mini',
          'response': '{"parameters":{"target":{}}}',
        }),
        200,
      );
    });
    final result = await ComputerUseOperationService.inferWithApiText(
      operationId: operationId,
      requestId: requestId,
      conversationId: conversationId,
      approvalId: approvalId,
      digest: digest,
      prompt: 'Resolve only from the AX snapshot.',
      client: client,
    );
    expect(result['model_id'], 'gpt-4o-mini');
  });

  test(
    'fetches exact pending Operation text through authenticated local endpoint',
    () async {
      final client = MockClient((request) async {
        expect(request.method, 'GET');
        expect(
          request.url.path,
          '/api/v1/computer-use/operations/$operationId/content-preview',
        );
        expect(request.url.queryParameters, {
          'conversation_id': conversationId,
        });
        expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
        return http.Response(
          jsonEncode({
            'success': true,
            'preview': {
              'operation_id': operationId,
              'operation_digest': digest,
              'content_id': 'payload-reference',
              'sha256': 'c' * 64,
              'byte_length': 5,
              'text': 'Hello',
            },
          }),
          200,
        );
      });
      final preview = await ComputerUseOperationService.previewContent(
        operationId: operationId,
        conversationId: conversationId,
        client: client,
      );
      expect(preview['text'], 'Hello');
      expect(preview['content_id'], 'payload-reference');
    },
  );

  test('rejects malformed content preview response and identities', () async {
    final malformed = MockClient(
      (_) async => http.Response(
        jsonEncode({
          'success': true,
          'preview': {'operation_id': operationId, 'text': 'unbound'},
        }),
        200,
      ),
    );
    await expectLater(
      ComputerUseOperationService.previewContent(
        operationId: operationId,
        conversationId: conversationId,
        client: malformed,
      ),
      throwsA(isA<FormatException>()),
    );
    expect(
      () => ComputerUseOperationService.previewContent(
        operationId: operationId,
        conversationId: 'invalid',
        client: malformed,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });

  test('admits one constituent Action without dispatching it', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/actions',
      );
      expect(jsonDecode(request.body), {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'action': 'launch_application',
        'parameters': {'bundle_id': 'com.apple.calculator'},
        'idempotency_key': 'action-admit-1',
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'status': 'admitted',
          'action': {'action_id': actionId, 'status': 'admitted'},
        }),
        200,
      );
    });
    final result = await ComputerUseOperationService.admitAction(
      operationId: operationId,
      requestId: requestId,
      conversationId: conversationId,
      approvalId: approvalId,
      digest: digest,
      action: 'launch_application',
      parameters: {'bundle_id': 'com.apple.calculator'},
      idempotencyKey: 'action-admit-1',
      client: client,
    );
    expect((result['action'] as Map)['action_id'], actionId);
    expect(result['status'], 'admitted');
  });

  test('executes only a previously admitted Action ID', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/actions/$actionId/execute',
      );
      expect(jsonDecode(request.body), {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'action_id': actionId,
          'status': 'succeeded',
        }),
        200,
      );
    });
    final result = await ComputerUseOperationService.executeAction(
      operationId: operationId,
      actionId: actionId,
      requestId: requestId,
      conversationId: conversationId,
      approvalId: approvalId,
      digest: digest,
      client: client,
    );
    expect(result['status'], 'succeeded');
  });

  test('requests independent Operation terminal verification', () async {
    final client = MockClient((request) async {
      expect(
        request.url.path,
        '/api/v1/computer-use/operations/$operationId/finalize',
      );
      expect(jsonDecode(request.body), {
        'request_id': requestId,
        'conversation_id': conversationId,
        'digest': digest,
      });
      return http.Response(
        jsonEncode({
          'success': true,
          'operation_id': operationId,
          'status': 'succeeded',
        }),
        200,
      );
    });
    final result = await ComputerUseOperationService.finalize(
      operationId: operationId,
      requestId: requestId,
      conversationId: conversationId,
      digest: digest,
      client: client,
    );
    expect(result['status'], 'succeeded');
  });

  test(
    'rejects malformed identities, digests and decisions before network access',
    () async {
      final client = MockClient(
        (_) async => fail('Invalid request must not reach Backend.'),
      );
      expect(
        () => ComputerUseOperationService.decide(
          operationId: operationId,
          conversationId: conversationId,
          approvalId: approvalId,
          digest: 'invalid',
          decision: 'approved',
          client: client,
        ),
        throwsA(isA<ArgumentError>()),
      );
      expect(
        () => ComputerUseOperationService.decide(
          operationId: operationId,
          conversationId: conversationId,
          approvalId: approvalId,
          digest: digest,
          decision: 'maybe',
          client: client,
        ),
        throwsA(isA<ArgumentError>()),
      );
      expect(
        () => ComputerUseOperationService.executeAction(
          operationId: operationId,
          actionId: actionId,
          requestId: requestId,
          conversationId: 'bad',
          approvalId: approvalId,
          digest: digest,
          client: client,
        ),
        throwsA(isA<ArgumentError>()),
      );
      expect(
        () => ComputerUseOperationService.create(
          requestId: requestId,
          conversationId: conversationId,
          proposal: {},
          idempotencyKey: 'key',
          client: client,
        ),
        throwsA(isA<ArgumentError>()),
      );
    },
  );

  test(
    'rejects Backend-declared lifecycle failures and malformed list payloads',
    () async {
      final failedClient = MockClient(
        (_) async => http.Response(
          jsonEncode({'success': false, 'status': 'conflict'}),
          200,
        ),
      );
      await expectLater(
        ComputerUseOperationService.get(
          operationId: operationId,
          conversationId: conversationId,
          client: failedClient,
        ),
        throwsA(isA<FormatException>()),
      );
      final malformedClient = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'success': true,
            'operations': {'not': 'a list'},
          }),
          200,
        ),
      );
      await expectLater(
        ComputerUseOperationService.list(
          conversationId: conversationId,
          client: malformedClient,
        ),
        throwsA(isA<FormatException>()),
      );
    },
  );

  test(
    'sends separate explicit Visual Capture consent with Operation decision',
    () async {
      final client = MockClient((request) async {
        expect(jsonDecode(request.body), {
          'conversation_id': conversationId,
          'approval_id': approvalId,
          'digest': digest,
          'decision': 'approved',
          'visual_capture_consent': true,
          'visual_model_processing_consent': false,
          'visual_api_processing_consent': false,
          'visual_local_ocr_consent': false,
        });
        return http.Response(
          jsonEncode({
            'success': true,
            'operation': {'operation_id': operationId, 'status': 'approved'},
          }),
          200,
        );
      });
      await ComputerUseOperationService.decide(
        operationId: operationId,
        conversationId: conversationId,
        approvalId: approvalId,
        digest: digest,
        decision: 'approved',
        visualCaptureConsent: true,
        client: client,
      );
    },
  );

  test('requires capture-time frame for a completed visual observation', () {
    expect(
      () => ComputerUseOperationService.observe(
        operationId: operationId,
        requestId: requestId,
        conversationId: conversationId,
        approvalId: approvalId,
        digest: digest,
        visualCaptureStatus: 'complete',
        visualImage: Uint8List.fromList([1, 2, 3]),
        visualWindowId: 42,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });

  test(
    'uploads visual bytes and capture-time geometry from one capture result',
    () async {
      final capture = MacOSVisualCapture(
        bytes: Uint8List.fromList([137, 80, 78, 71, 13, 10, 26, 10, 1, 2, 3]),
        windowId: 42,
        windowFrame: const {
          'x': 10.0,
          'y': 20.0,
          'width': 800.0,
          'height': 600.0,
        },
      );
      final image = capture.bytes;
      final client = MockClient((request) async {
        expect(request.method, 'POST');
        expect(
          request.url.path,
          '/api/v1/computer-use/operations/$operationId/observations',
        );
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['request_id'], requestId);
        expect(body['conversation_id'], conversationId);
        expect(body['approval_id'], approvalId);
        expect(body['digest'], digest);
        expect(body['ax_requested'], true);
        expect(body['visual_capture_status'], 'complete');
        expect(body['visual_window_id'], 42);
        expect(body['visual_window_frame'], {
          'x': 10.0,
          'y': 20.0,
          'width': 800.0,
          'height': 600.0,
        });
        expect(base64Decode(body['visual_image_base64'] as String), image);
        return http.Response(
          jsonEncode({
            'success': true,
            'ax': {'status': 'unavailable'},
            'visual': {'status': 'complete', 'reference': 'opaque-ref'},
          }),
          200,
        );
      });
      final result = await ComputerUseOperationService.observe(
        operationId: operationId,
        requestId: requestId,
        conversationId: conversationId,
        approvalId: approvalId,
        digest: digest,
        visualCaptureStatus: 'complete',
        visualImage: capture.bytes,
        visualWindowId: capture.windowId,
        visualWindowFrame: capture.windowFrame,
        client: client,
      );
      expect((result['visual'] as Map)['reference'], 'opaque-ref');
    },
  );
}

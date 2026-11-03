import 'dart:convert';

import 'package:desktop/services/computer_use_ingress_service.dart';
import 'package:desktop/services/local_backend_auth.dart';
import 'package:desktop/services/native_inference_service.dart';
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

  test('creates a session with exact request and selected model identity', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/computer-use/sessions');
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      expect(jsonDecode(request.body), {
        'schema_version': 1,
        'computer_use_enabled': true,
        'request_id': 'local-request-1',
        'conversation_id': 'c' * 32,
        'provider_id': 'provider-ollama',
        'model_id': 'qwen2.5:0.5b',
        'prompt': 'inspect this window',
      });
      return http.Response(jsonEncode({
        'success': true,
        'session': {'request_id': 'local-request-1', 'status': 'created'},
      }), 201);
    });
    final result = await ComputerUseIngressService.createSession(
      requestId: 'local-request-1',
      conversationId: 'c' * 32,
      providerId: 'provider-ollama',
      modelId: 'qwen2.5:0.5b',
      prompt: 'inspect this window',
      client: client,
    );
    expect((result['session'] as Map)['status'], 'created');
  });

  test('lists applications and windows using request-scoped discovery', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      if (request.url.path.endsWith('/capture/applications')) {
        expect(request.url.queryParameters, {'request_id': 'local-request-2'});
        return http.Response(jsonEncode({
          'success': true,
          'applications': [{'application_id': 'com.example.Editor', 'name': 'Editor'}],
        }), 200);
      }
      expect(request.url.path, '/api/v1/computer-use/capture/windows');
      expect(request.url.queryParameters, {
        'request_id': 'local-request-2',
        'application_id': 'com.example.Editor',
      });
      return http.Response(jsonEncode({
        'success': true,
        'windows': [{'window_id': '42', 'title': 'Draft'}],
      }), 200);
    });
    final apps = await ComputerUseIngressService.listApplications(
      requestId: 'local-request-2', client: client,
    );
    final windows = await ComputerUseIngressService.listWindows(
      requestId: 'local-request-2',
      applicationId: 'com.example.Editor',
      client: client,
    );
    expect(apps.single['application_id'], 'com.example.Editor');
    expect(windows.single['window_id'], '42');
  });

  test('captures opaque metadata, creates disclosure and records explicit approval', () async {
    var requestCount = 0;
    final client = MockClient((request) async {
      requestCount++;
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      final body = request.body.isEmpty ? <String, dynamic>{} : jsonDecode(request.body) as Map<String, dynamic>;
      if (request.url.path.endsWith('/capture/window')) {
        expect(body['window_id'], '42');
        expect(body['provider_id'], 'provider-ollama');
        return http.Response(jsonEncode({
          'success': true,
          'disclosure_approval_required': true,
          'capture': {'payload_ref': 'opaque-payload-ref', 'media_type': 'image/png', 'byte_length': 2048},
        }), 201);
      }
      if (request.url.path.endsWith('/disclosures')) {
        expect(body['payload_ref'], 'opaque-payload-ref');
        return http.Response(jsonEncode({
          'success': true,
          'disclosure': {'disclosure_id': 'd' * 32, 'digest': 'b' * 64, 'status': 'pending_approval'},
        }), 201);
      }
      expect(request.url.path, '/api/v1/computer-use/disclosures/${'d' * 32}/decision');
      expect(body['decision'], 'approved');
      return http.Response(jsonEncode({
        'success': true,
        'disclosure': {'disclosure_id': 'd' * 32, 'digest': 'b' * 64, 'status': 'approved'},
      }), 200);
    });
    final capture = await ComputerUseIngressService.captureWindow(
      requestId: 'r', conversationId: 'c' * 32, providerId: 'provider-ollama',
      modelId: 'qwen2.5:0.5b', applicationId: 'com.example.Editor',
      windowId: '42', idempotencyKey: 'capture-1', client: client,
    );
    final metadata = capture['capture'] as Map<String, dynamic>;
    expect(metadata.containsKey('image_bytes'), isFalse);
    final disclosure = await ComputerUseIngressService.createDisclosure(
      requestId: 'r', conversationId: 'c' * 32, providerId: 'provider-ollama',
      modelId: 'qwen2.5:0.5b', payloadRef: metadata['payload_ref'] as String,
      idempotencyKey: 'disclosure-1', client: client,
    );
    final record = disclosure['disclosure'] as Map<String, dynamic>;
    final decision = await ComputerUseIngressService.decideDisclosure(
      disclosureId: record['disclosure_id'] as String, conversationId: 'c' * 32,
      digest: record['digest'] as String, decision: 'approved', client: client,
    );
    expect((decision['disclosure'] as Map)['status'], 'approved');
    expect(requestCount, 3);
  });

  test('sends only opaque approved disclosure references to Local Ollama', () async {
    final client = MockClient((request) async {
      expect(request.url.path, '/api/v1/native-inference/ollama/generate');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['computer_use_enabled'], isTrue);
      expect(body['computer_use_disclosures'], [
        {'disclosure_id': 'd' * 32, 'digest': 'b' * 64},
      ]);
      return http.Response(jsonEncode({
        'status': 'completed',
        'model_id': 'qwen2.5:0.5b',
        'response': 'observed',
        'generation_enabled': true,
        'computer_use': {
          'schema_version': 1, 'status': 'untrusted_model_output',
          'provider_id': 'provider-ollama', 'conversation_id': 'c' * 32,
          'request_id': 'r', 'model_id': 'qwen2.5:0.5b',
          'proposal_available': false, 'execution_enabled': false,
        },
      }), 200);
    });
    final result = await NativeInferenceService.generateWithLocalOllama(
      model: 'qwen2.5:0.5b', prompt: 'inspect', computerUseEnabled: true,
      providerId: 'provider-ollama', conversationId: 'c' * 32, requestId: 'r',
      computerUseDisclosures: [{'disclosure_id': 'd' * 32, 'digest': 'b' * 64}],
      client: client,
    );
    expect(result['response'], 'observed');
  });

  test('rejects malformed disclosure decisions before network access', () async {
    final client = MockClient((_) async => fail('No request expected.'));
    await expectLater(
      ComputerUseIngressService.decideDisclosure(
        disclosureId: 'd' * 32, conversationId: 'c' * 32,
        digest: 'bad', decision: 'approved', client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });
  test('uploads a user-selected image as bounded raw bytes with local auth', () async {
    final bytes = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 1, 2, 3];
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/computer-use/capture/file');
      expect(request.url.queryParameters['request_id'], 'local-file-1');
      expect(request.url.queryParameters['filename'], 'selected.png');
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      expect(request.headers['content-type'], 'image/png');
      expect(request.bodyBytes, bytes);
      return http.Response(jsonEncode({
        'success': true,
        'disclosure_approval_required': true,
        'capture': {'payload_ref': 'opaque-file-payload', 'media_type': 'image/png', 'byte_length': bytes.length},
      }), 201);
    });
    final result = await ComputerUseIngressService.captureImageFile(
      requestId: 'local-file-1', conversationId: 'c' * 32,
      providerId: 'provider-ollama', modelId: 'qwen2.5:0.5b',
      filename: 'selected.png', mediaType: 'image/png', bytes: bytes,
      client: client,
    );
    expect((result['capture'] as Map)['payload_ref'], 'opaque-file-payload');
  });

  test('rejects oversized or unsupported file uploads before network access', () async {
    final client = MockClient((_) async => fail('Invalid file must not be uploaded.'));
    await expectLater(
      ComputerUseIngressService.captureImageFile(
        requestId: 'r', conversationId: 'c' * 32, providerId: 'p',
        modelId: 'm', filename: 'image.gif', mediaType: 'image/gif',
        bytes: [1], client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
    await expectLater(
      ComputerUseIngressService.captureImageFile(
        requestId: 'r', conversationId: 'c' * 32, providerId: 'p',
        modelId: 'm', filename: 'large.png', mediaType: 'image/png',
        bytes: List<int>.filled(8 * 1024 * 1024 + 1, 0), client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });

}

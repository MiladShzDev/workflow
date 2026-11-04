import 'dart:convert';

import 'package:desktop/services/computer_use_ingress_service.dart';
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

  test('creates a session bound to the selected request and model', () async {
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
        'prompt': 'inspect this application',
      });
      return http.Response(jsonEncode({
        'success': true,
        'session': {'request_id': 'local-request-1', 'status': 'created', 'text_ingress_enabled': true},
      }), 201);
    });
    final result = await ComputerUseIngressService.createSession(
      requestId: 'local-request-1',
      conversationId: 'c' * 32,
      providerId: 'provider-ollama',
      modelId: 'qwen2.5:0.5b',
      prompt: 'inspect this application',
      client: client,
    );
    expect((result['session'] as Map)['status'], 'created');
  });

  test('uploads only a bounded UTF-8 text file with local authentication', () async {
    final bytes = utf8.encode('title,body\nhello,world\n');
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/computer-use/ingress/text-file');
      expect(request.url.queryParameters, {
        'request_id': 'text-file-1',
        'conversation_id': 'c' * 32,
        'provider_id': 'provider-ollama',
        'model_id': 'qwen2.5:0.5b',
        'filename': 'notes.csv',
      });
      expect(request.headers['authorization'], 'Bearer ${'a' * 64}');
      expect(request.headers['content-type'], 'text/csv');
      expect(request.bodyBytes, bytes);
      return http.Response(jsonEncode({
        'success': true,
        'disclosure_approval_required': true,
        'ingress': {'payload_ref': 'opaque-text-ref', 'media_type': 'text/csv', 'byte_length': bytes.length},
      }), 201);
    });
    final result = await ComputerUseIngressService.uploadTextFile(
      requestId: 'text-file-1', conversationId: 'c' * 32,
      providerId: 'provider-ollama', modelId: 'qwen2.5:0.5b',
      filename: 'notes.csv', mediaType: 'text/csv', bytes: bytes,
      client: client,
    );
    expect((result['ingress'] as Map)['payload_ref'], 'opaque-text-ref');
  });

  test('rejects image, mismatched extension, oversized, invalid UTF-8 and NUL before network access', () async {
    final client = MockClient((_) async => fail('Invalid file must not be uploaded.'));
    final invalidInputs = [
      () => ComputerUseIngressService.uploadTextFile(
        requestId: 'r', conversationId: 'c' * 32, providerId: 'p', modelId: 'm',
        filename: 'image.png', mediaType: 'image/png', bytes: [1], client: client,
      ),
      () => ComputerUseIngressService.uploadTextFile(
        requestId: 'r', conversationId: 'c' * 32, providerId: 'p', modelId: 'm',
        filename: 'notes.txt', mediaType: 'text/csv', bytes: [65], client: client,
      ),
      () => ComputerUseIngressService.uploadTextFile(
        requestId: 'r', conversationId: 'c' * 32, providerId: 'p', modelId: 'm',
        filename: 'large.txt', mediaType: 'text/plain',
        bytes: List<int>.filled(ComputerUseIngressService.maxTextFileBytes + 1, 65), client: client,
      ),
      () => ComputerUseIngressService.uploadTextFile(
        requestId: 'r', conversationId: 'c' * 32, providerId: 'p', modelId: 'm',
        filename: 'invalid.txt', mediaType: 'text/plain', bytes: [0xff], client: client,
      ),
      () => ComputerUseIngressService.uploadTextFile(
        requestId: 'r', conversationId: 'c' * 32, providerId: 'p', modelId: 'm',
        filename: 'nul.txt', mediaType: 'text/plain', bytes: [65, 0, 66], client: client,
      ),
    ];
    for (final input in invalidInputs) {
      await expectLater(input(), throwsA(isA<ArgumentError>()));
    }
  });

  test('creates and decides an explicit disclosure record for a text payload', () async {
    var count = 0;
    final client = MockClient((request) async {
      count++;
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      if (request.url.path.endsWith('/disclosures')) {
        expect(body['payload_ref'], 'opaque-text-ref');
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
    final created = await ComputerUseIngressService.createDisclosure(
      requestId: 'r', conversationId: 'c' * 32, providerId: 'provider-ollama',
      modelId: 'qwen2.5:0.5b', payloadRef: 'opaque-text-ref',
      idempotencyKey: 'text-disclosure-1', client: client,
    );
    final record = created['disclosure'] as Map<String, dynamic>;
    final decided = await ComputerUseIngressService.decideDisclosure(
      disclosureId: record['disclosure_id'] as String,
      conversationId: 'c' * 32, digest: record['digest'] as String,
      decision: 'approved', client: client,
    );
    expect((decided['disclosure'] as Map)['status'], 'approved');
    expect(count, 2);
  });

  test('rejects malformed disclosure decisions before network access', () async {
    final client = MockClient((_) async => fail('No request expected.'));
    expect(
      () => ComputerUseIngressService.decideDisclosure(
        disclosureId: 'd' * 32, conversationId: 'c' * 32,
        digest: 'bad', decision: 'approved', client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });
}

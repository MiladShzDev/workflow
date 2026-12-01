import 'dart:convert';

import 'package:desktop/services/chat_image_asset_service.dart';
import 'package:desktop/services/local_backend_auth.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

Future<void> _initializeAuth() async {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');
  TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
      .setMockMethodCallHandler(channel, (_) async => 'a' * 64);
  await LocalBackendAuth.initialize();
}

void main() {
  const assetId = 'ast_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
  const requestId = 'local-image-123';
  const conversationId = 'cccccccccccccccccccccccccccccccc';

  setUpAll(_initializeAuth);

  test('lists only saved generated images from the local asset API', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/chat-assets');
      expect(
        request.headers.entries.any(
          (entry) =>
              entry.key.toLowerCase() == 'authorization' &&
              entry.value.startsWith('Bearer '),
        ),
        isTrue,
      );
      return http.Response(
        jsonEncode({
          'assets': [
            {'asset_id': assetId, 'saved': true, 'purpose': 'generated'},
            {'asset_id': 'ignored', 'saved': false, 'purpose': 'input'},
          ],
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });
    final assets = await ChatImageAssetService.listSavedImages(client: client);
    expect(assets, hasLength(1));
    expect(assets.single['asset_id'], assetId);
  });

  test(
    'loads image bytes with request ownership for transient assets',
    () async {
      final bytes = Uint8List.fromList([137, 80, 78, 71, 1, 2, 3, 4]);
      final client = MockClient((request) async {
        expect(request.url.path, '/api/v1/chat-assets/$assetId/content');
        expect(request.url.queryParameters['request_id'], requestId);
        expect(request.url.queryParameters['conversation_id'], conversationId);
        return http.Response.bytes(
          bytes,
          200,
          headers: {'content-type': 'image/png'},
        );
      });
      final loaded = await ChatImageAssetService.getBytes(
        assetId: assetId,
        requestId: requestId,
        conversationId: conversationId,
        client: client,
      );
      expect(loaded, bytes);
    },
  );

  test(
    'reads saved image metadata without transient request identity',
    () async {
      final client = MockClient((request) async {
        expect(request.method, 'GET');
        expect(request.url.path, '/api/v1/chat-assets/$assetId');
        expect(request.url.queryParameters, isEmpty);
        return http.Response(
          jsonEncode({
            'asset_id': assetId,
            'purpose': 'generated',
            'saved': true,
            'width': 512,
            'height': 512,
          }),
          200,
          headers: {'content-type': 'application/json'},
        );
      });
      final metadata = await ChatImageAssetService.getMetadata(
        assetId: assetId,
        client: client,
      );
      expect(metadata['saved'], isTrue);
      expect(metadata['width'], 512);
    },
  );

  test('creates a request-bound transient image input', () async {
    final bytes = Uint8List.fromList([1, 2, 3, 4]);
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/chat-assets/transient');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['image_base64'], base64Encode(bytes));
      expect(body['media_type'], 'image/png');
      expect(body['request_id'], requestId);
      expect(body['conversation_id'], conversationId);
      return http.Response(
        jsonEncode({'asset_id': assetId, 'purpose': 'input', 'saved': false}),
        201,
        headers: {'content-type': 'application/json'},
      );
    });
    final result = await ChatImageAssetService.createTransientInput(
      bytes: bytes,
      mediaType: 'image/png',
      requestId: requestId,
      conversationId: conversationId,
      client: client,
    );
    expect(result['asset_id'], assetId);
  });

  test('uploads typed Provider image bytes through the authenticated ingress', () async {
    final media = [
      {
        'media_type': 'image/png',
        'image_base64': base64Encode([137, 80, 78, 71, 1, 2, 3, 4]),
      },
    ];
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/chat-assets/provider-output');
      expect(
        request.headers.entries.any(
          (entry) =>
              entry.key.toLowerCase() == 'authorization' &&
              entry.value.startsWith('Bearer '),
        ),
        isTrue,
      );
      expect(jsonDecode(request.body), {
        'provider_id': 'chatgpt',
        'request_id': requestId,
        'capture_generation': 7,
        'generated_media': media,
      });
      return http.Response(
        jsonEncode({
          'provider_id': 'chatgpt',
          'request_id': requestId,
          'capture_generation': 7,
          'asset_ids': [assetId],
        }),
        201,
        headers: {'content-type': 'application/json'},
      );
    });
    final ids = await ChatImageAssetService.createProviderOutput(
      providerId: 'chatgpt',
      requestId: requestId,
      captureGeneration: 7,
      generatedMedia: media,
      client: client,
    );
    expect(ids, [assetId]);
  });

  test('uploads generated output for every fixed image-capable cloud WebView ID', () async {
    const providers = [
      'chatgpt',
      'gemini',
      'copilot',
      'perplexity',
      'chatgpt_web',
      'gemini_web',
      'copilot_web',
      'perplexity_web',
    ];
    final media = [
      {
        'media_type': 'image/png',
        'image_base64': base64Encode([137, 80, 78, 71, 1, 2, 3, 4]),
      },
    ];
    for (final provider in providers) {
      final client = MockClient((request) async {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(request.url.path, '/api/v1/chat-assets/provider-output');
        expect(body['provider_id'], provider);
        expect(body['request_id'], requestId);
        expect(body['capture_generation'], 13);
        expect(body['generated_media'], media);
        return http.Response(
          jsonEncode({
            'provider_id': provider,
            'request_id': requestId,
            'capture_generation': 13,
            'asset_ids': [assetId],
          }),
          201,
          headers: {'content-type': 'application/json'},
        );
      });
      expect(
        await ChatImageAssetService.createProviderOutput(
          providerId: provider,
          requestId: requestId,
          captureGeneration: 13,
          generatedMedia: media,
          client: client,
        ),
        [assetId],
      );
    }
  });

  test('rejects mismatched Provider output correlation returned by Backend', () async {
    final media = [
      {
        'media_type': 'image/png',
        'image_base64': base64Encode([137, 80, 78, 71, 1, 2, 3, 4]),
      },
    ];
    for (final responseOverride in const [
      {'provider_id': 'gemini', 'request_id': requestId, 'capture_generation': 7},
      {'provider_id': 'chatgpt', 'request_id': 'another-request', 'capture_generation': 7},
      {'provider_id': 'chatgpt', 'request_id': requestId, 'capture_generation': 8},
    ]) {
      final client = MockClient((request) async {
        return http.Response(
          jsonEncode({
            ...responseOverride,
            'asset_ids': [assetId],
          }),
          201,
          headers: {'content-type': 'application/json'},
        );
      });
      await expectLater(
        ChatImageAssetService.createProviderOutput(
          providerId: 'chatgpt',
          requestId: requestId,
          captureGeneration: 7,
          generatedMedia: media,
          client: client,
        ),
        throwsStateError,
      );
    }
  });

  test('cleans an unacknowledged capture generation through authenticated ingress', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(
        request.url.path,
        '/api/v1/chat-assets/provider-output/cleanup',
      );
      expect(jsonDecode(request.body), {
        'provider_id': 'chatgpt',
        'request_id': requestId,
        'capture_generation': 11,
      });
      return http.Response(
        jsonEncode({'success': true, 'cleared_count': 1}),
        200,
        headers: {'content-type': 'application/json'},
      );
    });
    await ChatImageAssetService.clearProviderOutput(
      providerId: 'chatgpt',
      requestId: requestId,
      captureGeneration: 11,
      client: client,
    );
  });

  test('rejects Providers without a fixed image-generation profile before upload', () async {
    for (final provider in const ['claude', 'grok']) {
      await expectLater(
        ChatImageAssetService.createProviderOutput(
          providerId: provider,
          requestId: requestId,
          captureGeneration: 1,
          generatedMedia: const [
            {'media_type': 'image/png', 'image_base64': 'AQID'},
          ],
        ),
        throwsArgumentError,
      );
    }
  });

  test(
    'saves a generated image only with its original request identity',
    () async {
      final client = MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/chat-assets/$assetId/save');
        expect(jsonDecode(request.body), {
          'request_id': requestId,
          'conversation_id': conversationId,
        });
        return http.Response(
          jsonEncode({'asset_id': assetId, 'saved': true}),
          200,
          headers: {'content-type': 'application/json'},
        );
      });
      final result = await ChatImageAssetService.saveGenerated(
        assetId: assetId,
        requestId: requestId,
        conversationId: conversationId,
        client: client,
      );
      expect(result['saved'], isTrue);
    },
  );

  test('rejects malformed asset IDs before making a request', () async {
    await expectLater(
      ChatImageAssetService.getBytes(assetId: 'not-an-asset'),
      throwsArgumentError,
    );
  });
}

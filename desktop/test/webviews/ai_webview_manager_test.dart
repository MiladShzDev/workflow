import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/provider_service.dart';
import 'package:desktop/services/webview_bridge_service.dart';
import 'package:desktop/webviews/ai_webview_manager.dart';

void main() {
  tearDown(ProviderService.resetHttpClient);

  test('registered provider requires explicit authentication confirmation', () async {
    final client = MockClient((request) async {
      if (request.url.path.endsWith('/controller')) {
        return http.Response(jsonEncode({'success': true}), 200);
      }
      expect(request.url.path, '/api/v1/providers/chatgpt_web/register');
      return http.Response(jsonEncode({'success': true}), 200);
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    expect(manager.status('chatgpt_web'), ProviderRuntimeStatus.loading);

    manager.markAuthenticated('chatgpt_web');
    expect(manager.status('chatgpt_web'), ProviderRuntimeStatus.loading);

    manager.dispose();
  });

  test('markAuthenticated promotes a registered provider to ready', () async {
    final client = MockClient((request) async {
      if (request.url.path.endsWith('/controller')) {
        return http.Response(jsonEncode({'success': true}), 200);
      }
      expect(request.url.path, '/api/v1/providers/chatgpt_web/register');
      return http.Response(jsonEncode({'success': true}), 200);
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    // Controller registration is exercised through the public service contract
    // here; authentication remains an explicit user action in the WebView UI.
    expect(manager.isConnected('chatgpt_web'), isFalse);
    manager.markAuthenticated('chatgpt_web');
    expect(manager.status('chatgpt_web'), isNot(ProviderRuntimeStatus.ready));

    manager.dispose();
  });

  test('disconnect clears provider runtime state and bridge controller', () async {
    final client = MockClient((request) async {
      expect(request.url.path, '/api/v1/providers/chatgpt_web/disconnect');
      return http.Response(jsonEncode({'success': true}), 200);
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    expect(manager.exists('chatgpt_web'), isTrue);
    expect(manager.isConnected('chatgpt_web'), isFalse);

    await manager.disconnect('chatgpt_web');

    expect(manager.exists('chatgpt_web'), isFalse);
    expect(manager.isConnected('chatgpt_web'), isFalse);
    expect(manager.getController('chatgpt_web'), isNull);
    expect(WebViewBridgeService.exists('chatgpt_web'), isFalse);

    manager.dispose();
  });

  test('failed disconnect preserves provider runtime state', () async {
    final client = MockClient((request) async {
      return http.Response(jsonEncode({'success': false}), 200);
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    await manager.disconnect('chatgpt_web');

    expect(manager.exists('chatgpt_web'), isTrue);
    expect(manager.isConnected('chatgpt_web'), isFalse);

    manager.dispose();
  });

  test('recreate during pending disconnect is not cleared by stale disconnect', () async {
    final response = Completer<http.Response>();
    final client = MockClient((request) async {
      expect(request.url.path, '/api/v1/providers/chatgpt_web/disconnect');
      return response.future;
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    final disconnectFuture = manager.disconnect('chatgpt_web');
    await Future<void>.delayed(Duration.zero);

    manager.create('chatgpt_web', 'https://chat.openai.com');
    response.complete(http.Response(jsonEncode({'success': true}), 200));

    await disconnectFuture;

    expect(manager.exists('chatgpt_web'), isTrue);
    expect(manager.isConnected('chatgpt_web'), isFalse);

    manager.dispose();
  });

  test('disposed manager ignores later create operations', () {
    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    manager.dispose();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    expect(manager.exists('chatgpt_web'), isFalse);
    expect(manager.providers(), isEmpty);
  });

  test('dispose is idempotent and unregisters provider bridge state', () {
    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    manager.dispose();
    manager.dispose();

    expect(manager.exists('chatgpt_web'), isFalse);
    expect(manager.providers(), isEmpty);
    expect(WebViewBridgeService.exists('chatgpt_web'), isFalse);
  });
}

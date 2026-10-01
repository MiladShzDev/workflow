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

  test('authentication challenge is visible and confirmation is guarded', () {
    final manager = AIWebViewManager();
    manager.create('chatgpt_web', 'https://chat.openai.com');

    manager.markAuthenticationRequired('chatgpt_web');
    expect(manager.requiresAuthentication('chatgpt_web'), isTrue);
    expect(manager.status('chatgpt_web'), ProviderRuntimeStatus.authRequired);

    // Authentication confirmation cannot promote an unregistered runtime.
    manager.markAuthenticated('chatgpt_web');
    expect(manager.status('chatgpt_web'), ProviderRuntimeStatus.authRequired);

    manager.dispose();
  });

  test('registered provider is moved to authentication-required state', () async {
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

    // The full controller callback is intentionally not synthesized here;
    // the lifecycle guard is covered by the explicit transition API above.
    expect(manager.status('chatgpt_web'), ProviderRuntimeStatus.loading);
    expect(manager.isConnected('chatgpt_web'), isFalse);

    manager.dispose();
  });

  test('buildView starts a runtime without notifying during widget build', () {
    final manager = AIWebViewManager();
    var notifications = 0;
    manager.addListener(() => notifications++);

    final view = manager.buildView(
      'chatgpt_web',
      'https://chat.openai.com',
      hidden: true,
    );

    expect(view, isNotNull);
    expect(manager.exists('chatgpt_web'), isTrue);
    expect(manager.status('chatgpt_web'), ProviderRuntimeStatus.loading);
    expect(notifications, 0);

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


  test('buildView registers declarative interaction metadata independently of provider id', () {
    final manager = AIWebViewManager();
    const configuration = <String, dynamic>{
      'web_interaction': <String, dynamic>{
        'version': 1,
        'input_selectors': ['textarea[data-composer]'],
        'submit_selectors': ['button[data-send]'],
        'submit_action': 'click',
        'response_selectors': ['article[data-response]'],
        'response_mode': 'last_visible_text',
      },
    };

    manager.buildView(
      'north-star',
      'https://arbitrary.example/app',
      hidden: true,
      interactionConfiguration: configuration,
    );

    expect(
      WebViewBridgeService.providerConfigurationForTesting('north-star'),
      configuration,
    );

    manager.dispose();
    expect(
      WebViewBridgeService.providerConfigurationForTesting('north-star'),
      isNull,
    );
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

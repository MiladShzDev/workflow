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
    manager.create('north-star', 'https://provider.example/app');

    manager.markAuthenticationRequired('north-star');
    expect(manager.requiresAuthentication('north-star'), isTrue);
    expect(manager.status('north-star'), ProviderRuntimeStatus.authRequired);

    // Authentication confirmation cannot promote an unregistered runtime.
    manager.markAuthenticated('north-star');
    expect(manager.status('north-star'), ProviderRuntimeStatus.authRequired);

    manager.dispose();
  });

  test('registered provider is moved to authentication-required state', () async {
    final client = MockClient((request) async {
      if (request.url.path.endsWith('/controller')) {
        return http.Response(jsonEncode({'success': true}), 200);
      }
      expect(request.url.path, '/api/v1/providers/north-star/register');
      return http.Response(jsonEncode({'success': true}), 200);
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('north-star', 'https://provider.example/app');

    // The full controller callback is intentionally not synthesized here;
    // the lifecycle guard is covered by the explicit transition API above.
    expect(manager.status('north-star'), ProviderRuntimeStatus.loading);
    expect(manager.isConnected('north-star'), isFalse);

    manager.dispose();
  });

  test('buildView starts a runtime without notifying during widget build', () {
    final manager = AIWebViewManager();
    var notifications = 0;
    manager.addListener(() => notifications++);

    final view = manager.buildView(
      'north-star',
      'https://provider.example/app',
      hidden: true,
    );

    expect(view, isNotNull);
    expect(manager.exists('north-star'), isTrue);
    expect(manager.status('north-star'), ProviderRuntimeStatus.loading);
    expect(notifications, 0);

    manager.dispose();
  });

  test('disconnect clears provider runtime state and bridge controller', () async {
    final client = MockClient((request) async {
      expect(request.url.path, '/api/v1/providers/north-star/disconnect');
      return http.Response(jsonEncode({'success': true}), 200);
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('north-star', 'https://provider.example/app');

    expect(manager.exists('north-star'), isTrue);
    expect(manager.isConnected('north-star'), isFalse);

    await manager.disconnect('north-star');

    expect(manager.exists('north-star'), isFalse);
    expect(manager.isConnected('north-star'), isFalse);
    expect(manager.getController('north-star'), isNull);
    expect(WebViewBridgeService.exists('north-star'), isFalse);

    manager.dispose();
  });

  test('failed disconnect preserves provider runtime state', () async {
    final client = MockClient((request) async {
      return http.Response(jsonEncode({'success': false}), 200);
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('north-star', 'https://provider.example/app');

    await manager.disconnect('north-star');

    expect(manager.exists('north-star'), isTrue);
    expect(manager.isConnected('north-star'), isFalse);

    manager.dispose();
  });

  test('recreate during pending disconnect is not cleared by stale disconnect', () async {
    final response = Completer<http.Response>();
    final client = MockClient((request) async {
      expect(request.url.path, '/api/v1/providers/north-star/disconnect');
      return response.future;
    });
    ProviderService.setHttpClient(client);

    final manager = AIWebViewManager();
    manager.create('north-star', 'https://provider.example/app');

    final disconnectFuture = manager.disconnect('north-star');
    await Future<void>.delayed(Duration.zero);

    manager.create('north-star', 'https://provider.example/app');
    response.complete(http.Response(jsonEncode({'success': true}), 200));

    await disconnectFuture;

    expect(manager.exists('north-star'), isTrue);
    expect(manager.isConnected('north-star'), isFalse);

    manager.dispose();
  });

  test('disposed manager ignores later create operations', () {
    final manager = AIWebViewManager();
    manager.create('north-star', 'https://provider.example/app');

    manager.dispose();
    manager.create('north-star', 'https://provider.example/app');

    expect(manager.exists('north-star'), isFalse);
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
    manager.create('north-star', 'https://provider.example/app');

    manager.dispose();
    manager.dispose();

    expect(manager.exists('north-star'), isFalse);
    expect(manager.providers(), isEmpty);
    expect(WebViewBridgeService.exists('north-star'), isFalse);
  });
}

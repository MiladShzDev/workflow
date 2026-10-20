import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/provider_service.dart';
import 'package:desktop/services/webview_bridge_service.dart';
import 'package:desktop/webviews/ai_webview_manager.dart';
import 'package:webview_flutter/webview_flutter.dart';

class _FakeWebViewController implements WebViewController {
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  tearDown(ProviderService.resetHttpClient);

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

  test('WebKit termination invalidates runtime and allows a fresh generation', () {
    final manager = AIWebViewManager();
    manager.buildView(
      'chatgpt_web',
      'https://chat.openai.com',
      hidden: true,
    );
    final generation = manager.lifecycleGenerationForTesting('chatgpt_web');

    manager.handleWebContentProcessTerminated(
      'chatgpt_web',
      _FakeWebViewController(),
      generation,
    );

    expect(manager.exists('chatgpt_web'), isFalse);
    expect(manager.status('chatgpt_web'), ProviderRuntimeStatus.loading);
    expect(manager.needsRuntimeRebuild('chatgpt_web'), isTrue);

    manager.buildView(
      'chatgpt_web',
      'https://chat.openai.com',
      hidden: true,
    );

    expect(manager.exists('chatgpt_web'), isTrue);
    expect(manager.needsRuntimeRebuild('chatgpt_web'), isFalse);
    expect(
      manager.lifecycleGenerationForTesting('chatgpt_web'),
      greaterThan(generation),
    );
    manager.dispose();
  });

  test('stale WebKit termination cannot invalidate replacement runtime', () {
    final manager = AIWebViewManager();
    manager.buildView(
      'chatgpt_web',
      'https://chat.openai.com',
      hidden: true,
    );
    final staleGeneration = manager.lifecycleGenerationForTesting('chatgpt_web');

    manager.handleWebContentProcessTerminated(
      'chatgpt_web',
      _FakeWebViewController(),
      staleGeneration,
    );
    manager.buildView(
      'chatgpt_web',
      'https://chat.openai.com',
      hidden: true,
    );
    final replacementGeneration =
        manager.lifecycleGenerationForTesting('chatgpt_web');

    manager.handleWebContentProcessTerminated(
      'chatgpt_web',
      _FakeWebViewController(),
      staleGeneration,
    );

    expect(manager.exists('chatgpt_web'), isTrue);
    expect(manager.needsRuntimeRebuild('chatgpt_web'), isFalse);
    expect(
      manager.lifecycleGenerationForTesting('chatgpt_web'),
      replacementGeneration,
    );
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

  test('ChatGPT provider aliases use the specialized response extractor', () {
    for (final provider in ['chatgpt', 'openai', 'chatgpt_web']) {
      expect(
        WebViewBridgeService.usesChatGPTResponseExtractor(provider),
        isTrue,
        reason: '$provider should use the ChatGPT response extractor',
      );
    }
  });

  test('ChatGPT internal MYAGENT NLU prompts are never accepted as responses', () {
    expect(
      WebViewBridgeService.isInternalPromptEcho(
        "You are MYAGENT's Natural Language Understanding layer. Return only valid JSON.",
      ),
      isTrue,
    );
  });

  test('ChatGPT transient connection states are never accepted as responses', () {
    for (final response in [
      'Connection interrupted',
      'Connection interrupted. Waiting for the complete answer',
      'Waiting for the complete answer',
      'Response interrupted',
    ]) {
      expect(
        WebViewBridgeService.isTransientProviderState(response),
        isTrue,
        reason: '$response should be treated as transient provider state',
      );
    }

    expect(
      WebViewBridgeService.isTransientProviderState('hello'),
      isFalse,
    );
  });

  test('unrecognized and other web providers do not use ChatGPT extractor', () {
    for (final provider in ['grok', 'gemini', 'custom-web-provider']) {
      expect(
        WebViewBridgeService.usesChatGPTResponseExtractor(provider),
        isFalse,
        reason: '$provider should retain its own response extraction path',
      );
    }
  });
}

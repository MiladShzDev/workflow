import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../services/provider_service.dart';
import '../services/webview_bridge_service.dart';
import 'ai_webview.dart';

class AIWebViewManager extends ChangeNotifier {
  static const Map<String, String> providerUrls = {
    'chatgpt_web': 'https://chat.openai.com',
    'claude_web': 'https://claude.ai',
    'gemini_web': 'https://gemini.google.com',
    'copilot_web': 'https://copilot.microsoft.com',
    'perplexity_web': 'https://www.perplexity.ai',
  };

  final Map<String, WebViewController> _controllers = {};
  final Map<String, bool> _registered = {};
  final Set<String> _createdProviders = {};
  final Set<String> _disconnectedProviders = {};
  final Map<String, int> _lifecycleGenerations = {};
  bool _disposed = false;

  bool exists(String provider) {
    return _createdProviders.contains(provider);
  }

  void create(
    String provider,
    String url,
  ) {
    if (_disposed) return;

    _advanceGeneration(provider);
    _disconnectedProviders.remove(provider);
    _createdProviders.add(provider);
  }

  Widget buildView(
    String provider,
    String url,
  ) {
    return AIWebView(
      key: ValueKey('ai-webview-$provider'),
      provider: provider,
      url: url,
      hidden: false,
      onControllerReady: (controller) async {
        await _handleControllerReady(provider, controller);
      },
    );
  }

  Widget buildBackgroundRuntime() {
    return IgnorePointer(
      child: SizedBox(
        width: 1,
        height: 1,
        child: Stack(
          children: providerUrls.entries.map((entry) {
            return SizedBox(
              key: ValueKey('background-provider-${entry.key}'),
              width: 1,
              height: 1,
              child: buildView(
                entry.key,
                entry.value,
              ),
            );
          }).toList(),
        ),
      ),
    );
  }

  int _advanceGeneration(String provider) {
    final next = (_lifecycleGenerations[provider] ?? 0) + 1;
    _lifecycleGenerations[provider] = next;
    return next;
  }

  bool _isCurrentGeneration(String provider, int generation) {
    return !_disposed && _lifecycleGenerations[provider] == generation;
  }

  Future<void> _handleControllerReady(
    String provider,
    WebViewController controller,
  ) async {
    if (_disposed) return;

    final generation = _lifecycleGenerations[provider] ?? 0;
    if (_disconnectedProviders.contains(provider)) return;

    _createdProviders.add(provider);
    _controllers[provider] = controller;

    WebViewBridgeService.register(
      provider,
      controller,
    );

    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      WebViewBridgeService.unregister(provider);
      _controllers.remove(provider);
      return;
    }

    final connected = await ProviderService.updateController(
      provider,
    );

    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      WebViewBridgeService.unregister(provider);
      if (_controllers[provider] == controller) {
        _controllers.remove(provider);
      }
      return;
    }

    if (connected) {
      await _registerProvider(provider, generation);
    }
  }

  Future<void> _registerProvider(
    String provider,
    int generation,
  ) async {
    if (!_isCurrentGeneration(provider, generation) ||
        _registered[provider] == true ||
        _disconnectedProviders.contains(provider)) {
      return;
    }

    final success = await ProviderService.registerProvider(
      provider,
    );

    if (!_isCurrentGeneration(provider, generation) ||
        !success ||
        _disconnectedProviders.contains(provider)) {
      return;
    }

    _registered[provider] = true;
    notifyListeners();
  }

  WebViewController? getController(String provider) {
    return _controllers[provider];
  }

  List<String> providers() {
    return _createdProviders.toList();
  }

  bool isConnected(String provider) {
    return _registered[provider] == true;
  }

  Future<void> sendPrompt(
    String provider,
    String prompt,
  ) async {
    if (_disposed) return;

    final result = await ProviderService.sendPrompt(
      provider,
      prompt,
    );

    debugPrint(result.toString());
  }

  Future<void> disconnect(String provider) async {
    if (_disposed) return;

    final generation = _lifecycleGenerations[provider] ?? 0;
    final success = await ProviderService.disconnectProvider(
      provider,
    );

    if (!success || !_isCurrentGeneration(provider, generation)) {
      return;
    }

    _advanceGeneration(provider);
    _disconnectedProviders.add(provider);
    _registered.remove(provider);
    _controllers.remove(provider);
    _createdProviders.remove(provider);
    WebViewBridgeService.unregister(provider);
    notifyListeners();
  }

  @override
  void dispose() {
    if (_disposed) return;

    _disposed = true;
    for (final provider in _controllers.keys) {
      WebViewBridgeService.unregister(provider);
    }
    _controllers.clear();
    _registered.clear();
    _createdProviders.clear();
    _disconnectedProviders.clear();
    _lifecycleGenerations.clear();
    super.dispose();
  }
}

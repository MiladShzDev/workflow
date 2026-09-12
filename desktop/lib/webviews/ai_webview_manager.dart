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

  bool exists(String provider) {
    return _createdProviders.contains(provider);
  }

  void create(
    String provider,
    String url,
  ) {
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

  Future<void> _handleControllerReady(
    String provider,
    WebViewController controller,
  ) async {
    _createdProviders.add(provider);
    _controllers[provider] = controller;

    WebViewBridgeService.register(
      provider,
      controller,
    );

    if (_disconnectedProviders.contains(provider)) {
      WebViewBridgeService.unregister(provider);
      _controllers.remove(provider);
      return;
    }

    final connected = await ProviderService.updateController(
      provider,
    );

    if (connected && !_disconnectedProviders.contains(provider)) {
      await _registerProvider(provider);
    } else if (_disconnectedProviders.contains(provider)) {
      WebViewBridgeService.unregister(provider);
      _controllers.remove(provider);
    }
  }

  Future<void> _registerProvider(
    String provider,
  ) async {
    if (_registered[provider] == true ||
        _disconnectedProviders.contains(provider)) {
      return;
    }

    final success = await ProviderService.registerProvider(
      provider,
    );

    if (!success || _disconnectedProviders.contains(provider)) {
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
    final result = await ProviderService.sendPrompt(
      provider,
      prompt,
    );

    debugPrint(result.toString());
  }

  Future<void> disconnect(String provider) async {
    final success = await ProviderService.disconnectProvider(
      provider,
    );

    if (!success) {
      return;
    }

    _disconnectedProviders.add(provider);
    _registered.remove(provider);
    _controllers.remove(provider);
    _createdProviders.remove(provider);
    WebViewBridgeService.unregister(provider);
    notifyListeners();
  }

  @override
  void dispose() {
    for (final provider in _controllers.keys) {
      WebViewBridgeService.unregister(provider);
    }
    _controllers.clear();
    _registered.clear();
    _createdProviders.clear();
    _disconnectedProviders.clear();
    super.dispose();
  }
}

import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../services/provider_service.dart';
import '../services/webview_bridge_service.dart';
import 'ai_webview.dart';

enum ProviderRuntimeStatus {
  idle,
  loading,
  authRequired,
  ready,
  error,
  disconnected,
}

class AIWebViewManager extends ChangeNotifier {
  final Map<String, WebViewController> _controllers = {};
  final Map<String, bool> _registered = {};
  final Map<String, ProviderRuntimeStatus> _statuses = {};
  final Set<String> _createdProviders = {};
  final Set<String> _disconnectedProviders = {};
  final Map<String, Map<String, dynamic>> _interactionConfigurations = {};
  final Map<String, int> _lifecycleGenerations = {};
  bool _disposed = false;

  bool exists(String provider) => _createdProviders.contains(provider);

  ProviderRuntimeStatus status(String provider) =>
      _statuses[provider] ?? ProviderRuntimeStatus.idle;

  bool requiresAuthentication(String provider) =>
      status(provider) == ProviderRuntimeStatus.authRequired;

  void create(String provider, String url) {
    if (_disposed) return;
    _startLoading(provider);
    notifyListeners();
  }

  void _startLoading(String provider) {
    _advanceGeneration(provider);
    _disconnectedProviders.remove(provider);
    _createdProviders.add(provider);
    _statuses[provider] = ProviderRuntimeStatus.loading;
  }

  Widget buildView(
    String provider,
    String url, {
    bool hidden = false,
    bool authenticated = false,
    Map<String, dynamic>? interactionConfiguration,
  }) {
    WebViewBridgeService.registerProviderMetadata(
      provider,
      interactionConfiguration,
    );
    if (interactionConfiguration != null) {
      _interactionConfigurations[provider] =
          Map<String, dynamic>.from(interactionConfiguration);
    } else {
      _interactionConfigurations.remove(provider);
    }
    final existingController = _controllers[provider];
    if (existingController != null && !_disconnectedProviders.contains(provider)) {
      return WebViewWidget(controller: existingController);
    }

    // A startup runtime may already be loading the provider WebView. Do not
    // create a second AIWebView while that first platform view is pending;
    // doing so would advance the lifecycle generation and invalidate the
    // startup controller callback. The returned view follows this manager
    // until the preloaded controller becomes available.
    if (_createdProviders.contains(provider) &&
        !_disconnectedProviders.contains(provider)) {
      return _ManagedProviderView(
        manager: this,
        provider: provider,
      );
    }

    // ProviderRuntime calls buildView() while Flutter is already building the
    // widget tree. Starting the runtime here must not notify listeners, since
    // that would synchronously request another build and trigger Flutter's
    // "setState() or markNeedsBuild() called during build" assertion.
    _startLoading(provider);
    return AIWebView(
      key: ValueKey('ai-webview-$provider'),
      provider: provider,
      url: url,
      hidden: hidden,
      onControllerReady: (controller) async {
        await _handleControllerReady(
          provider,
          controller,
          authenticated: authenticated,
        );
      },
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
    WebViewController controller, {
    required bool authenticated,
  }) async {
    if (_disposed) return;

    final generation = _lifecycleGenerations[provider] ?? 0;
    if (_disconnectedProviders.contains(provider)) return;

    _createdProviders.add(provider);
    _controllers[provider] = controller;
    WebViewBridgeService.register(provider, controller);

    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      WebViewBridgeService.unregister(provider);
      _controllers.remove(provider);
      return;
    }

    final connected = await ProviderService.updateController(provider);

    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      WebViewBridgeService.unregister(provider);
      if (_controllers[provider] == controller) {
        _controllers.remove(provider);
      }
      return;
    }

    if (connected) {
      await _registerProvider(
        provider,
        generation,
        authenticated: authenticated,
      );
    } else {
      _statuses[provider] = ProviderRuntimeStatus.error;
      notifyListeners();
    }
  }

  Future<void> _registerProvider(
    String provider,
    int generation, {
    required bool authenticated,
  }) async {
    if (!_isCurrentGeneration(provider, generation) ||
        _registered[provider] == true ||
        _disconnectedProviders.contains(provider)) {
      return;
    }

    final success = await ProviderService.registerProvider(provider);

    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      return;
    }

    if (!success) {
      _statuses[provider] = ProviderRuntimeStatus.error;
      notifyListeners();
      return;
    }

    _registered[provider] = true;
    if (authenticated) {
      _statuses[provider] = ProviderRuntimeStatus.ready;
      notifyListeners();
    } else {
      markAuthenticationRequired(provider);
    }
  }

  /// Marks the Web provider as waiting for user authentication in its WebView.
  /// MYAGENT never reads, extracts, or persists provider credentials.
  void markAuthenticationRequired(String provider) {
    if (_disposed || !_isCurrentProvider(provider)) return;

    _statuses[provider] = ProviderRuntimeStatus.authRequired;
    notifyListeners();
  }

  /// Records the user's explicit confirmation that authentication completed
  /// inside the provider WebView. Credential values are never read or stored.
  void markAuthenticated(String provider) {
    if (_disposed || !_isCurrentProvider(provider)) return;
    if (_registered[provider] != true) return;

    _statuses[provider] = ProviderRuntimeStatus.ready;
    notifyListeners();
  }

  bool _isCurrentProvider(String provider) =>
      _createdProviders.contains(provider) &&
      !_disconnectedProviders.contains(provider);

  WebViewController? getController(String provider) => _controllers[provider];

  List<String> providers() => _createdProviders.toList();

  bool isConnected(String provider) => _registered[provider] == true;

  Future<void> disconnect(String provider) async {
    if (_disposed) return;

    final generation = _lifecycleGenerations[provider] ?? 0;
    final success = await ProviderService.disconnectProvider(provider);

    if (!success || !_isCurrentGeneration(provider, generation)) return;

    _advanceGeneration(provider);
    _disconnectedProviders.add(provider);
    _registered.remove(provider);
    _controllers.remove(provider);
    _createdProviders.remove(provider);
    _interactionConfigurations.remove(provider);
    _statuses[provider] = ProviderRuntimeStatus.disconnected;
    WebViewBridgeService.unregister(provider);
    notifyListeners();
  }

  @override
  void dispose() {
    if (_disposed) return;

    _disposed = true;
    final registeredProviders = <String>{
      ..._controllers.keys,
      ..._createdProviders,
    };
    for (final provider in registeredProviders) {
      WebViewBridgeService.unregister(provider);
    }
    _controllers.clear();
    _registered.clear();
    _statuses.clear();
    _createdProviders.clear();
    _disconnectedProviders.clear();
    _interactionConfigurations.clear();
    _lifecycleGenerations.clear();
    super.dispose();
  }
}

class _ManagedProviderView extends StatefulWidget {
  final AIWebViewManager manager;
  final String provider;

  const _ManagedProviderView({
    required this.manager,
    required this.provider,
  });

  @override
  State<_ManagedProviderView> createState() => _ManagedProviderViewState();
}

class _ManagedProviderViewState extends State<_ManagedProviderView> {
  @override
  void initState() {
    super.initState();
    widget.manager.addListener(_refresh);
  }

  @override
  void dispose() {
    widget.manager.removeListener(_refresh);
    super.dispose();
  }

  void _refresh() {
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final controller = widget.manager.getController(widget.provider);
    if (controller == null) {
      return const Center(child: CircularProgressIndicator());
    }
    return WebViewWidget(controller: controller);
  }
}

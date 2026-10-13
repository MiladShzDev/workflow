import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

import '../services/provider_service.dart';
import '../services/webview_bridge_service.dart';
import 'ai_webview.dart';

enum ProviderRuntimeStatus {
  idle,
  loading,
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
  final Map<String, int> _lifecycleGenerations = {};
  bool _disposed = false;

  bool exists(String provider) => _createdProviders.contains(provider);

  ProviderRuntimeStatus status(String provider) =>
      _statuses[provider] ?? ProviderRuntimeStatus.idle;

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
  }) {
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
    final generation = _lifecycleGenerations[provider]!;
    return AIWebView(
      // A new generation must create a new State/controller after WebKit
      // terminates its content process; a provider-only key would reuse the
      // dead controller's State.
      key: ValueKey('ai-webview-$provider-$generation'),
      provider: provider,
      url: url,
      hidden: hidden,
      onControllerReady: (controller) async {
        await _handleControllerReady(
          provider,
          controller,
          generation,
        );
      },
      onWebContentProcessTerminated: (controller) {
        handleWebContentProcessTerminated(
          provider,
          controller,
          generation,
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
    WebViewController controller,
    int generation,
  ) async {
    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      return;
    }

    _createdProviders.add(provider);
    _controllers[provider] = controller;
    WebViewBridgeService.register(provider, controller);

    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      _unregisterControllerIfCurrent(provider, controller);
      return;
    }

    final connected = await ProviderService.updateController(provider);

    if (!_isCurrentGeneration(provider, generation) ||
        _disconnectedProviders.contains(provider)) {
      _unregisterControllerIfCurrent(provider, controller);
      return;
    }

    if (connected) {
      await _registerProvider(provider, generation);
    } else {
      _statuses[provider] = ProviderRuntimeStatus.error;
      notifyListeners();
    }
  }

  void _unregisterControllerIfCurrent(
    String provider,
    WebViewController controller,
  ) {
    if (!identical(_controllers[provider], controller)) return;
    _controllers.remove(provider);
    WebViewBridgeService.unregister(provider);
  }

  /// Invalidates a terminated WebKit controller without replaying its request.
  ///
  /// The generation and controller identity checks ensure a delayed error from
  /// an old platform view cannot tear down a replacement controller.
  void handleWebContentProcessTerminated(
    String provider,
    WebViewController controller,
    int generation,
  ) {
    if (!_isCurrentGeneration(provider, generation)) return;

    final current = _controllers[provider];
    if (current != null && !identical(current, controller)) return;

    _advanceGeneration(provider);
    _controllers.remove(provider);
    _registered.remove(provider);
    _createdProviders.remove(provider);
    _disconnectedProviders.remove(provider);
    _statuses[provider] = ProviderRuntimeStatus.loading;
    WebViewBridgeService.unregister(provider);
    notifyListeners();
  }

  /// True only while a process-termination recovery needs the hidden view
  /// subtree to create a fresh AIWebView.
  bool needsRuntimeRebuild(String provider) {
    return !_createdProviders.contains(provider) &&
        _statuses[provider] == ProviderRuntimeStatus.loading;
  }

  @visibleForTesting
  int lifecycleGenerationForTesting(String provider) =>
      _lifecycleGenerations[provider] ?? 0;

  Future<void> _registerProvider(String provider, int generation) async {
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
    _statuses[provider] = ProviderRuntimeStatus.ready;
    notifyListeners();
  }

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
    _statuses[provider] = ProviderRuntimeStatus.disconnected;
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
    _statuses.clear();
    _createdProviders.clear();
    _disconnectedProviders.clear();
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

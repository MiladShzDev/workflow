import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/provider_definition_service.dart';
import 'ai_webview_manager.dart';

class ProviderRuntime extends StatefulWidget {
  final Widget child;

  const ProviderRuntime({
    super.key,
    required this.child,
  });

  @override
  State<ProviderRuntime> createState() => _ProviderRuntimeState();
}

class _ProviderRuntimeState extends State<ProviderRuntime> {
  List<Map<String, dynamic>> _providers = const [];
  bool _loading = true;
  AIWebViewManager? _manager;

  @override
  void initState() {
    super.initState();
    _restoreEnabledProviders();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final manager = context.read<AIWebViewManager>();
    if (identical(manager, _manager)) return;

    _manager?.removeListener(_handleManagerChanged);
    _manager = manager;
    manager.addListener(_handleManagerChanged);
  }

  void _handleManagerChanged() {
    if (!mounted || _manager == null) return;

    // Ordinary ready/status notifications must not replace a live AIWebView
    // with another WebViewWidget. Rebuild only when termination invalidated a
    // hidden runtime and explicitly marked it for recovery.
    final recoveryNeeded = _providers.any((provider) {
      final id = provider['id'];
      return id is String && _manager!.needsRuntimeRebuild(id);
    });
    if (recoveryNeeded) setState(() {});
  }

  @override
  void dispose() {
    _manager?.removeListener(_handleManagerChanged);
    super.dispose();
  }

  Future<void> _restoreEnabledProviders() async {
    try {
      final providers = await ProviderDefinitionService.list(includeDisabled: false);
      if (!mounted) return;
      setState(() {
        _providers = providers
            .where((provider) =>
                provider['enabled'] == true &&
                provider['provider_type'] == 'web' &&
                provider['endpoint'] is String &&
                (provider['endpoint'] as String).trim().isNotEmpty)
            .toList();
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _providers = const [];
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final manager = context.read<AIWebViewManager>();

    return Stack(
      children: [
        widget.child,
        if (!_loading)
          ..._providers.map((provider) {
            final id = provider['id'] as String;
            final endpoint = provider['endpoint'] as String;
            return Positioned(
              left: 0,
              top: 0,
              child: IgnorePointer(
                child: SizedBox(
                  width: 1,
                  height: 1,
                  child: manager.buildView(
                    id,
                    endpoint,
                    hidden: true,
                  ),
                ),
              ),
            );
          }),
      ],
    );
  }
}

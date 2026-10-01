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
  static const double _providerViewportWidth = 1280;
  static const double _providerViewportHeight = 900;

  List<Map<String, dynamic>> _providers = const [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _restoreEnabledProviders();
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
      clipBehavior: Clip.none,
      children: [
        widget.child,
        if (!_loading)
          ..._providers.map((provider) {
            final id = provider['id'] as String;
            final endpoint = provider['endpoint'] as String;

            return Positioned(
              left: -_providerViewportWidth,
              top: -_providerViewportHeight,
              child: IgnorePointer(
                child: SizedBox(
                  width: _providerViewportWidth,
                  height: _providerViewportHeight,
                  child: manager.buildView(
                    id,
                    endpoint,
                    hidden: false,
                    interactionConfiguration:
                        provider['configuration'] is Map
                            ? Map<String, dynamic>.from(
                                provider['configuration'] as Map,
                              )
                            : null,
                  ),
                ),
              ),
            );
          }),
      ],
    );
  }
}

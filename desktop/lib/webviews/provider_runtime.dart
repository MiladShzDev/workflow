import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'ai_webview_manager.dart';

class ProviderRuntime extends StatelessWidget {
  final Widget child;

  const ProviderRuntime({
    super.key,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    final manager = context.read<AIWebViewManager>();

    return Stack(
      children: [
        child,
        Positioned(
          left: 0,
          top: 0,
          child: manager.buildBackgroundRuntime(),
        ),
      ],
    );
  }
}

import 'package:flutter/material.dart';

class ProviderRuntime extends StatelessWidget {
  final Widget child;

  const ProviderRuntime({
    super.key,
    required this.child,
  });

  @override
  Widget build(BuildContext context) {
    // Provider WebViews are now created only from persisted dynamic
    // provider definitions by the ProviderPanel. A fresh installation
    // therefore starts with zero provider runtimes.
    return child;
  }
}

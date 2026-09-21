import 'package:flutter/material.dart';

import 'myagent_tokens.dart';

class MyAgentSurface extends StatelessWidget {
  const MyAgentSurface({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(MyAgentTokens.space4),
    this.color = MyAgentTokens.surface,
    this.borderColor = MyAgentTokens.border,
    this.radius = MyAgentTokens.radiusMedium,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color color;
  final Color borderColor;
  final double radius;

  @override
  Widget build(BuildContext context) => Container(
        padding: padding,
        decoration: BoxDecoration(
          color: color,
          borderRadius: BorderRadius.circular(radius),
          border: Border.all(color: borderColor),
        ),
        child: child,
      );
}

class MyAgentSectionLabel extends StatelessWidget {
  const MyAgentSectionLabel(this.label, {super.key});

  final String label;

  @override
  Widget build(BuildContext context) => Text(
        label.toUpperCase(),
        style: Theme.of(context).textTheme.labelSmall,
      );
}

class MyAgentStatusPill extends StatelessWidget {
  const MyAgentStatusPill({
    super.key,
    required this.state,
    this.compact = false,
  });

  final MyAgentLifecycleState state;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final color = state.color;
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: compact ? MyAgentTokens.space2 : MyAgentTokens.space3,
        vertical: MyAgentTokens.space1,
      ),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusSmall),
        border: Border.all(color: color.withValues(alpha: 0.28)),
      ),
      child: Text(
        state.label,
        style: Theme.of(context).textTheme.labelSmall?.copyWith(
              color: color,
              letterSpacing: 0.2,
            ),
      ),
    );
  }
}

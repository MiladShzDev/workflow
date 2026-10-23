import 'package:flutter/material.dart';

import 'myagent_tokens.dart';

class MyAgentSurface extends StatelessWidget {
  const MyAgentSurface({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(MyAgentTokens.space4),
    this.color = MyAgentTokens.surface,
    this.borderColor = MyAgentTokens.border,
    this.radius = MyAgentTokens.radiusLarge,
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
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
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

/// Translucent "glass" panel that sits on top of [MyAgentBackdrop].
///
/// Presentation-only: it paints a soft fill and hairline border and has no
/// interaction or state of its own.
class MyAgentGlass extends StatelessWidget {
  const MyAgentGlass({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(MyAgentTokens.space4),
    this.radius = MyAgentTokens.radiusLarge,
    this.color = MyAgentTokens.glass,
    this.borderColor = MyAgentTokens.glassBorder,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final double radius;
  final Color color;
  final Color borderColor;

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

/// Product backdrop: ink-black at the top fading into deep teal-blue, with a
/// soft radial glow rising from the bottom centre. Purely decorative.
class MyAgentBackdrop extends StatelessWidget {
  const MyAgentBackdrop({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => DecoratedBox(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [
              MyAgentTokens.backdropTop,
              MyAgentTokens.backdropMid,
              MyAgentTokens.backdropBottom,
            ],
            stops: [0.0, 0.58, 1.0],
          ),
        ),
        child: DecoratedBox(
          decoration: const BoxDecoration(
            gradient: RadialGradient(
              center: Alignment(0.0, 1.1),
              radius: 0.95,
              colors: [
                Color(0x8C1E5CFF),
                Color(0x001E5CFF),
              ],
            ),
          ),
          child: child,
        ),
      );
}

/// Glossy electric-blue orb used as the product mark on the home screen.
///
/// Gradients only (no assets, no animation) so it is deterministic and cheap.
class MyAgentOrb extends StatelessWidget {
  const MyAgentOrb({super.key, this.size = 112});

  final double size;

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: const RadialGradient(
            center: Alignment(-0.25, -0.35),
            radius: 0.95,
            colors: [
              Color(0xFF5FD0FF),
              Color(0xFF1C93E6),
              Color(0xFF0A2FB8),
              Color(0xFF030A3A),
            ],
            stops: [0.0, 0.35, 0.75, 1.0],
          ),
          border: Border.all(color: const Color(0x668FD8FF)),
          boxShadow: const [
            BoxShadow(color: Color(0x661C93E6), blurRadius: 40, spreadRadius: 2),
            BoxShadow(color: Color(0x330A1FE0), blurRadius: 70),
          ],
        ),
      );
}

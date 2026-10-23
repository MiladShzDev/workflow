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

/// Product backdrop: ink-black at the top fading into deep teal, with a soft
/// radial glow rising from the bottom centre. Purely decorative.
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
                Color(0x8C2A8A9C),
                Color(0x002A8A9C),
              ],
            ),
          ),
          child: child,
        ),
      );
}

/// Iridescent glass orb used as the product mark on the home screen.
///
/// Built only from gradients (no assets, no animation) so it is deterministic
/// and cheap to paint.
class MyAgentOrb extends StatelessWidget {
  const MyAgentOrb({super.key, this.size = 112});

  final double size;

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: const BoxDecoration(
          shape: BoxShape.circle,
          boxShadow: [
            BoxShadow(
              color: Color(0x4D5B6CFF),
              blurRadius: 36,
              spreadRadius: 2,
            ),
            BoxShadow(
              color: Color(0x33FF7A3D),
              blurRadius: 52,
              offset: Offset(-8, 10),
            ),
          ],
        ),
        child: ClipOval(
          child: Stack(
            fit: StackFit.expand,
            children: [
              // Colour swirl: the iridescent rim.
              const DecoratedBox(
                decoration: BoxDecoration(
                  gradient: SweepGradient(
                    center: Alignment(0.1, 0.1),
                    colors: [
                      Color(0xFF2B6BFF),
                      Color(0xFF7A3CFF),
                      Color(0xFFE23DB0),
                      Color(0xFFFF7A2E),
                      Color(0xFF38D4E8),
                      Color(0xFF2B6BFF),
                    ],
                  ),
                ),
              ),
              // Dark core so only the rim reads as colour.
              const DecoratedBox(
                decoration: BoxDecoration(
                  gradient: RadialGradient(
                    center: Alignment(-0.1, -0.15),
                    radius: 0.82,
                    colors: [
                      Color(0xF2050609),
                      Color(0xD9080A12),
                      Color(0x00080A12),
                    ],
                    stops: [0.0, 0.5, 1.0],
                  ),
                ),
              ),
              // Cool highlight in the lower right, like the reference sphere.
              const DecoratedBox(
                decoration: BoxDecoration(
                  gradient: RadialGradient(
                    center: Alignment(0.5, 0.62),
                    radius: 0.55,
                    colors: [
                      Color(0xCCBFE6FF),
                      Color(0x664A8CFF),
                      Color(0x00000000),
                    ],
                    stops: [0.0, 0.4, 1.0],
                  ),
                ),
              ),
              // Glassy specular edge.
              DecoratedBox(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(color: const Color(0x26FFFFFF)),
                ),
              ),
            ],
          ),
        ),
      );
}

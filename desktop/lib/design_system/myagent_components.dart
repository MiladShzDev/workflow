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

/// Product backdrop: pure black with soft electric-blue diagonal light
/// streaks, as in the reference. Purely decorative and static.
class MyAgentBackdrop extends StatelessWidget {
  const MyAgentBackdrop({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => ColoredBox(
        color: MyAgentTokens.backdropTop,
        child: CustomPaint(
          painter: const _StreakPainter(),
          child: child,
        ),
      );
}

class _StreakPainter extends CustomPainter {
  const _StreakPainter();

  void _streak(Canvas canvas, Size size, double x0, double x1, double w,
      double opacity) {
    // A slanted band running from the bottom-left up to the top-right.
    final h = size.height;
    final path = Path()
      ..moveTo(size.width * x0, h)
      ..lineTo(size.width * (x0 + w), h)
      ..lineTo(size.width * (x1 + w), 0)
      ..lineTo(size.width * x1, 0)
      ..close();
    final rect = Offset.zero & size;
    final paint = Paint()
      ..shader = LinearGradient(
        begin: Alignment.bottomLeft,
        end: Alignment.topRight,
        colors: [
          MyAgentTokens.backdropGlow.withValues(alpha: 0),
          MyAgentTokens.backdropGlow.withValues(alpha: opacity),
          MyAgentTokens.backdropGlow.withValues(alpha: 0),
        ],
        stops: const [0.0, 0.5, 1.0],
      ).createShader(rect)
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 38);
    canvas.drawPath(path, paint);
  }

  @override
  void paint(Canvas canvas, Size size) {
    if (size.isEmpty) return;
    _streak(canvas, size, -0.05, 0.38, 0.16, 0.55);
    _streak(canvas, size, 0.55, 0.95, 0.12, 0.45);
    _streak(canvas, size, 0.30, 0.70, 0.05, 0.22);
  }

  @override
  bool shouldRepaint(covariant _StreakPainter oldDelegate) => false;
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

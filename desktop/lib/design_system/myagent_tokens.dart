import 'package:flutter/material.dart';

/// Product-wide visual constants for the MYAGENT Desktop experience.
///
/// These tokens contain presentation values only. They do not encode backend
/// lifecycle semantics or execution authority.
abstract final class MyAgentTokens {
  // Base surfaces: near-black with a faint blue cast, matching the reference
  // "ink and teal glow" look. All of these are opaque so dialogs, menus and
  // route backgrounds never show what is behind them.
  static const background = Color(0xFF020309);
  static const sidebar = Color(0xFF03050F);
  static const surface = Color(0xFF040716);
  static const surfaceRaised = Color(0xFF0B1230);
  static const surfaceInset = Color(0xFF02030C);

  // Hairlines are translucent white so they read correctly both on flat
  // surfaces and on top of the teal glow.
  static const border = Color(0x1F8FA6FF);
  static const borderStrong = Color(0x388FA6FF);

  // Glass: translucent fills used for cards that sit on top of the backdrop.
  static const glass = Color(0x0F5A78FF);
  static const glassStrong = Color(0x1F5A78FF);
  static const glassBorder = Color(0x338FA6FF);
  static const glassFrame = Color(0x40143CC8);

  static const primary = Color(0xFF1C93E6);
  static const primaryBright = Color(0xFF4CC3FF);
  static const onPrimary = Color(0xFFFFFFFF);

  // Backdrop glow colours (top ink -> deep teal bottom).
  static const backdropTop = Color(0xFF000000);
  static const backdropMid = Color(0xFF00020C);
  static const backdropBottom = Color(0xFF000412);
  static const backdropGlow = Color(0xFF0A1FE0);

  static const textPrimary = Color(0xFFFFFFFF);
  static const textSecondary = Color(0xFFA4ABC2);
  static const textMuted = Color(0xFF6B7391);
  static const success = Color(0xFF62D39A);
  static const warning = Color(0xFFF0C36A);
  static const danger = Color(0xFFF07B83);
  static const info = Color(0xFF79B8FF);

  static const space1 = 4.0;
  static const space2 = 8.0;
  static const space3 = 12.0;
  static const space4 = 16.0;
  static const space5 = 20.0;
  static const space6 = 24.0;
  static const space7 = 32.0;
  static const space8 = 40.0;

  static const radiusSmall = 8.0;
  static const radiusMedium = 12.0;
  static const radiusLarge = 16.0;
  static const radiusXLarge = 22.0;
  static const radiusPill = 999.0;

  static const sidebarWidth = 270.0;
  static const sidebarWidthCompact = 220.0;
  static const topBarHeight = 58.0;
  static const statusBarHeight = 30.0;
  static const focusWidth = 2.0;

  static const animationFast = Duration(milliseconds: 120);
  static const animationStandard = Duration(milliseconds: 180);
}

enum MyAgentLifecycleState {
  idle,
  queued,
  running,
  waiting,
  blocked,
  failed,
  cancelled,
  verifying,
  recovering,
  completed,
}

extension MyAgentLifecyclePresentation on MyAgentLifecycleState {
  String get label => switch (this) {
        MyAgentLifecycleState.idle => 'Ready',
        MyAgentLifecycleState.queued => 'Queued',
        MyAgentLifecycleState.running => 'Running',
        MyAgentLifecycleState.waiting => 'Waiting',
        MyAgentLifecycleState.blocked => 'Blocked',
        MyAgentLifecycleState.failed => 'Failed',
        MyAgentLifecycleState.cancelled => 'Cancelled',
        MyAgentLifecycleState.verifying => 'Verifying',
        MyAgentLifecycleState.recovering => 'Recovering',
        MyAgentLifecycleState.completed => 'Completed',
      };

  Color get color => switch (this) {
        MyAgentLifecycleState.idle => MyAgentTokens.textSecondary,
        MyAgentLifecycleState.queued => MyAgentTokens.info,
        MyAgentLifecycleState.running => MyAgentTokens.primary,
        MyAgentLifecycleState.waiting => MyAgentTokens.warning,
        MyAgentLifecycleState.blocked => MyAgentTokens.warning,
        MyAgentLifecycleState.failed => MyAgentTokens.danger,
        MyAgentLifecycleState.cancelled => MyAgentTokens.textMuted,
        MyAgentLifecycleState.verifying => MyAgentTokens.info,
        MyAgentLifecycleState.recovering => MyAgentTokens.warning,
        MyAgentLifecycleState.completed => MyAgentTokens.success,
      };
}

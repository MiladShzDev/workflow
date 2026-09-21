import 'package:flutter/material.dart';

/// Product-wide visual constants for the MYAGENT Desktop experience.
///
/// These tokens contain presentation values only. They do not encode backend
/// lifecycle semantics or execution authority.
abstract final class MyAgentTokens {
  static const background = Color(0xFF0D0D0F);
  static const sidebar = Color(0xFF121214);
  static const surface = Color(0xFF18181B);
  static const surfaceRaised = Color(0xFF202023);
  static const border = Color(0xFF2A2A2E);
  static const borderStrong = Color(0xFF3A3A40);
  static const primary = Color(0xFFB9A0FF);
  static const onPrimary = Color(0xFF17121F);

  static const textPrimary = Color(0xFFF4F1F7);
  static const textSecondary = Color(0xFFB8B3BF);
  static const textMuted = Color(0xFF817B87);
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

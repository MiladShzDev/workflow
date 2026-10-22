import 'package:flutter/material.dart';

import 'myagent_tokens.dart';

/// Product-wide Material 3 theme. This layer is presentation-only: it must
/// never decide provider routing, task lifecycle, project admission or actions.
abstract final class MyAgentTheme {
  static ThemeData get dark {
    final scheme = const ColorScheme.dark(
      primary: MyAgentTokens.primary,
      onPrimary: MyAgentTokens.onPrimary,
      primaryContainer: Color(0xFF123A49),
      onPrimaryContainer: Color(0xFFD4F6FF),
      secondary: MyAgentTokens.info,
      onSecondary: Color(0xFF081A2B),
      secondaryContainer: Color(0xFF18324B),
      onSecondaryContainer: Color(0xFFD6E9FF),
      surface: MyAgentTokens.surface,
      onSurface: MyAgentTokens.textPrimary,
      surfaceContainerLowest: Color(0xFF101013),
      surfaceContainerLow: Color(0xFF151518),
      surfaceContainer: MyAgentTokens.surface,
      surfaceContainerHigh: MyAgentTokens.surfaceRaised,
      surfaceContainerHighest: Color(0xFF29292F),
      outline: MyAgentTokens.borderStrong,
      outlineVariant: MyAgentTokens.border,
      error: MyAgentTokens.danger,
      onError: MyAgentTokens.onPrimary,
    );

    return ThemeData(
      brightness: Brightness.dark,
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: MyAgentTokens.background,
      canvasColor: MyAgentTokens.sidebar,
      dividerColor: MyAgentTokens.border,
      focusColor: MyAgentTokens.primary.withValues(alpha: 0.18),
      hoverColor: Colors.white.withValues(alpha: 0.045),
      splashColor: MyAgentTokens.primary.withValues(alpha: 0.10),
      highlightColor: Colors.white.withValues(alpha: 0.025),
      textSelectionTheme: TextSelectionThemeData(
        cursorColor: MyAgentTokens.primary,
        selectionColor: MyAgentTokens.primary.withValues(alpha: 0.28),
        selectionHandleColor: MyAgentTokens.primary,
      ),
      textTheme: const TextTheme(
        displaySmall: TextStyle(
          fontSize: 34,
          height: 1.12,
          fontWeight: FontWeight.w700,
          letterSpacing: -1.0,
          color: MyAgentTokens.textPrimary,
        ),
        headlineMedium: TextStyle(
          fontSize: 28,
          height: 1.18,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.5,
          color: MyAgentTokens.textPrimary,
        ),
        titleLarge: TextStyle(
          fontSize: 20,
          height: 1.25,
          fontWeight: FontWeight.w700,
          color: MyAgentTokens.textPrimary,
        ),
        titleMedium: TextStyle(
          fontSize: 16,
          height: 1.3,
          fontWeight: FontWeight.w600,
          color: MyAgentTokens.textPrimary,
        ),
        titleSmall: TextStyle(
          fontSize: 14,
          height: 1.3,
          fontWeight: FontWeight.w600,
          color: MyAgentTokens.textPrimary,
        ),
        bodyLarge: TextStyle(
          fontSize: 14,
          height: 1.55,
          color: MyAgentTokens.textPrimary,
        ),
        bodyMedium: TextStyle(
          fontSize: 13,
          height: 1.5,
          color: MyAgentTokens.textSecondary,
        ),
        bodySmall: TextStyle(
          fontSize: 12,
          height: 1.45,
          color: MyAgentTokens.textSecondary,
        ),
        labelLarge: TextStyle(
          fontSize: 13,
          height: 1.2,
          fontWeight: FontWeight.w600,
          color: MyAgentTokens.textPrimary,
        ),
        labelMedium: TextStyle(
          fontSize: 12,
          height: 1.2,
          fontWeight: FontWeight.w600,
          color: MyAgentTokens.textSecondary,
        ),
        labelSmall: TextStyle(
          fontSize: 10,
          height: 1.25,
          fontWeight: FontWeight.w700,
          letterSpacing: 1.0,
          color: MyAgentTokens.textMuted,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: MyAgentTokens.surface,
        isDense: true,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: MyAgentTokens.space4,
          vertical: MyAgentTokens.space3,
        ),
        hintStyle: const TextStyle(color: MyAgentTokens.textMuted),
        labelStyle: const TextStyle(color: MyAgentTokens.textSecondary),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          borderSide: const BorderSide(color: MyAgentTokens.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          borderSide: const BorderSide(color: MyAgentTokens.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          borderSide: const BorderSide(
            color: MyAgentTokens.primary,
            width: MyAgentTokens.focusWidth,
          ),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          borderSide: const BorderSide(color: MyAgentTokens.danger),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          borderSide: const BorderSide(
            color: MyAgentTokens.danger,
            width: MyAgentTokens.focusWidth,
          ),
        ),
      ),
      cardTheme: CardThemeData(
        color: MyAgentTokens.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          side: const BorderSide(color: MyAgentTokens.border),
        ),
      ),
      tooltipTheme: TooltipThemeData(
        waitDuration: const Duration(milliseconds: 450),
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: const Color(0xFF29292F),
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusSmall),
          border: Border.all(color: MyAgentTokens.borderStrong),
        ),
        textStyle: const TextStyle(
          color: MyAgentTokens.textPrimary,
          fontSize: 12,
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        backgroundColor: MyAgentTokens.surfaceRaised,
        contentTextStyle: const TextStyle(
          color: MyAgentTokens.textPrimary,
          fontSize: 13,
        ),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          side: const BorderSide(color: MyAgentTokens.borderStrong),
        ),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: MyAgentTokens.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          side: const BorderSide(color: MyAgentTokens.border),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: MyAgentTokens.primary,
          foregroundColor: MyAgentTokens.onPrimary,
          disabledBackgroundColor: MyAgentTokens.surfaceRaised,
          disabledForegroundColor: MyAgentTokens.textMuted,
          minimumSize: const Size(44, 44),
          padding: const EdgeInsets.symmetric(horizontal: MyAgentTokens.space5),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          ),
          textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: MyAgentTokens.textPrimary,
          disabledForegroundColor: MyAgentTokens.textMuted,
          minimumSize: const Size(44, 44),
          side: const BorderSide(color: MyAgentTokens.borderStrong),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
          ),
          textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: MyAgentTokens.primary,
          minimumSize: const Size(44, 44),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(MyAgentTokens.radiusSmall),
          ),
          textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
        ),
      ),
      iconButtonTheme: IconButtonThemeData(
        style: IconButton.styleFrom(
          foregroundColor: MyAgentTokens.textSecondary,
          minimumSize: const Size(44, 44),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(MyAgentTokens.radiusSmall),
          ),
        ),
      ),
      listTileTheme: const ListTileThemeData(
        minLeadingWidth: 24,
        iconColor: MyAgentTokens.textSecondary,
        textColor: MyAgentTokens.textSecondary,
        contentPadding: EdgeInsets.symmetric(horizontal: MyAgentTokens.space3),
      ),
      navigationRailTheme: NavigationRailThemeData(
        backgroundColor: MyAgentTokens.sidebar,
        selectedIconTheme: const IconThemeData(color: MyAgentTokens.primary),
        unselectedIconTheme: const IconThemeData(color: MyAgentTokens.textSecondary),
        selectedLabelTextStyle: const TextStyle(
          color: MyAgentTokens.textPrimary,
          fontWeight: FontWeight.w600,
        ),
        unselectedLabelTextStyle: const TextStyle(
          color: MyAgentTokens.textSecondary,
        ),
        indicatorColor: MyAgentTokens.primary.withValues(alpha: 0.14),
      ),
      scrollbarTheme: ScrollbarThemeData(
        thumbVisibility: WidgetStateProperty.all(false),
        thickness: WidgetStateProperty.all(6),
        radius: const Radius.circular(99),
        thumbColor: WidgetStateProperty.resolveWith((states) =>
            states.contains(WidgetState.hovered)
                ? MyAgentTokens.textMuted
                : MyAgentTokens.borderStrong),
      ),
      progressIndicatorTheme: const ProgressIndicatorThemeData(
        color: MyAgentTokens.primary,
        linearTrackColor: MyAgentTokens.surfaceRaised,
        circularTrackColor: MyAgentTokens.surfaceRaised,
      ),
    );
  }
}

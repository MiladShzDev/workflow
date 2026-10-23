import 'package:flutter/material.dart';

import 'myagent_tokens.dart';

/// Product-wide Material 3 theme. This layer is presentation-only: it must
/// never decide provider routing, task lifecycle, project admission or actions.
abstract final class MyAgentTheme {
  static ThemeData get dark {
    final scheme = const ColorScheme.dark(
      primary: MyAgentTokens.primary,
      onPrimary: MyAgentTokens.onPrimary,
      primaryContainer: Color(0xFF0A2A6B),
      onPrimaryContainer: Color(0xFFD6E8FF),
      secondary: MyAgentTokens.info,
      onSecondary: Color(0xFF081A2B),
      secondaryContainer: Color(0xFF14304A),
      onSecondaryContainer: Color(0xFFD6E9FF),
      surface: MyAgentTokens.surface,
      onSurface: MyAgentTokens.textPrimary,
      onSurfaceVariant: MyAgentTokens.textSecondary,
      surfaceContainerLowest: MyAgentTokens.surfaceInset,
      surfaceContainerLow: Color(0xFF03061A),
      surfaceContainer: MyAgentTokens.surface,
      surfaceContainerHigh: MyAgentTokens.surfaceRaised,
      surfaceContainerHighest: Color(0xFF111A3D),
      outline: MyAgentTokens.borderStrong,
      outlineVariant: MyAgentTokens.border,
      error: MyAgentTokens.danger,
      onError: Color(0xFF1A0608),
    );

    final pill = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
    );

    return ThemeData(
      brightness: Brightness.dark,
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: MyAgentTokens.background,
      canvasColor: MyAgentTokens.sidebar,
      dividerColor: MyAgentTokens.border,
      dividerTheme: const DividerThemeData(
        color: MyAgentTokens.border,
        thickness: 1,
        space: 1,
      ),
      focusColor: MyAgentTokens.primary.withValues(alpha: 0.18),
      hoverColor: Colors.white.withValues(alpha: 0.05),
      splashColor: MyAgentTokens.primary.withValues(alpha: 0.10),
      highlightColor: Colors.white.withValues(alpha: 0.03),
      textSelectionTheme: TextSelectionThemeData(
        cursorColor: MyAgentTokens.primary,
        selectionColor: MyAgentTokens.primary.withValues(alpha: 0.30),
        selectionHandleColor: MyAgentTokens.primary,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: Colors.transparent,
        surfaceTintColor: Colors.transparent,
        foregroundColor: MyAgentTokens.textPrimary,
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: TextStyle(
          fontSize: 17,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.2,
          color: MyAgentTokens.textPrimary,
        ),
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
          fontWeight: FontWeight.w800,
          letterSpacing: -0.6,
          color: MyAgentTokens.textPrimary,
        ),
        titleLarge: TextStyle(
          fontSize: 22,
          height: 1.25,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.3,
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
          color: MyAgentTokens.textMuted,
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
        fillColor: MyAgentTokens.surfaceInset,
        isDense: true,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: MyAgentTokens.space4,
          vertical: MyAgentTokens.space3,
        ),
        hintStyle: const TextStyle(color: MyAgentTokens.textMuted),
        labelStyle: const TextStyle(color: MyAgentTokens.textSecondary),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          borderSide: const BorderSide(color: MyAgentTokens.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          borderSide: const BorderSide(color: MyAgentTokens.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          borderSide: const BorderSide(
            color: MyAgentTokens.primary,
            width: MyAgentTokens.focusWidth,
          ),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          borderSide: const BorderSide(color: MyAgentTokens.danger),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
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
          color: const Color(0xFF0B1230),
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
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          side: const BorderSide(color: MyAgentTokens.borderStrong),
        ),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: MyAgentTokens.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
          side: const BorderSide(color: MyAgentTokens.border),
        ),
      ),
      popupMenuTheme: PopupMenuThemeData(
        color: MyAgentTokens.surfaceRaised,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
          side: const BorderSide(color: MyAgentTokens.border),
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: MyAgentTokens.glass,
        selectedColor: MyAgentTokens.primary.withValues(alpha: 0.22),
        disabledColor: MyAgentTokens.glass,
        side: const BorderSide(color: MyAgentTokens.border),
        shape: pill,
        labelStyle: const TextStyle(
          color: MyAgentTokens.textSecondary,
          fontSize: 12,
          fontWeight: FontWeight.w600,
        ),
        secondaryLabelStyle: const TextStyle(
          color: MyAgentTokens.textPrimary,
          fontSize: 12,
          fontWeight: FontWeight.w600,
        ),
        checkmarkColor: MyAgentTokens.textPrimary,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: MyAgentTokens.primary,
          foregroundColor: MyAgentTokens.onPrimary,
          disabledBackgroundColor: MyAgentTokens.surfaceRaised,
          disabledForegroundColor: MyAgentTokens.textMuted,
          minimumSize: const Size(44, 44),
          padding: const EdgeInsets.symmetric(horizontal: MyAgentTokens.space5),
          shape: pill,
          textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: MyAgentTokens.glassStrong,
          foregroundColor: MyAgentTokens.textPrimary,
          disabledBackgroundColor: MyAgentTokens.glass,
          disabledForegroundColor: MyAgentTokens.textMuted,
          elevation: 0,
          shadowColor: Colors.transparent,
          surfaceTintColor: Colors.transparent,
          side: const BorderSide(color: MyAgentTokens.border),
          shape: pill,
          textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: MyAgentTokens.textPrimary,
          backgroundColor: MyAgentTokens.glass,
          disabledForegroundColor: MyAgentTokens.textMuted,
          minimumSize: const Size(44, 44),
          side: const BorderSide(color: MyAgentTokens.borderStrong),
          shape: pill,
          textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: MyAgentTokens.primaryBright,
          minimumSize: const Size(44, 44),
          shape: pill,
          textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
        ),
      ),
      iconButtonTheme: IconButtonThemeData(
        style: IconButton.styleFrom(
          foregroundColor: MyAgentTokens.textSecondary,
          minimumSize: const Size(44, 44),
          shape: const CircleBorder(),
        ),
      ),
      listTileTheme: ListTileThemeData(
        minLeadingWidth: 24,
        iconColor: MyAgentTokens.textSecondary,
        textColor: MyAgentTokens.textSecondary,
        selectedColor: MyAgentTokens.textPrimary,
        selectedTileColor: MyAgentTokens.glassStrong,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: MyAgentTokens.space3),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusLarge),
        ),
      ),
      navigationRailTheme: NavigationRailThemeData(
        backgroundColor: MyAgentTokens.sidebar,
        selectedIconTheme: const IconThemeData(color: MyAgentTokens.primary),
        unselectedIconTheme:
            const IconThemeData(color: MyAgentTokens.textSecondary),
        selectedLabelTextStyle: const TextStyle(
          color: MyAgentTokens.textPrimary,
          fontWeight: FontWeight.w600,
        ),
        unselectedLabelTextStyle: const TextStyle(
          color: MyAgentTokens.textSecondary,
        ),
        indicatorColor: MyAgentTokens.primary.withValues(alpha: 0.18),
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

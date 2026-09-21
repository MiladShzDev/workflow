import 'package:flutter/material.dart';

import 'myagent_tokens.dart';

abstract final class MyAgentTheme {
  static ThemeData get dark => ThemeData(
        brightness: Brightness.dark,
        useMaterial3: true,
        scaffoldBackgroundColor: MyAgentTokens.background,
        colorScheme: const ColorScheme.dark(
          primary: MyAgentTokens.primary,
          onPrimary: MyAgentTokens.onPrimary,
          secondary: MyAgentTokens.info,
          surface: MyAgentTokens.surface,
          onSurface: MyAgentTokens.textPrimary,
          error: MyAgentTokens.danger,
          onError: MyAgentTokens.onPrimary,
        ),
        dividerColor: MyAgentTokens.border,
        fontFamily: 'SF Pro Display',
        textTheme: const TextTheme(
          headlineMedium: TextStyle(
            fontSize: 28,
            fontWeight: FontWeight.w700,
            letterSpacing: -0.5,
            color: MyAgentTokens.textPrimary,
          ),
          titleLarge: TextStyle(
            fontSize: 20,
            fontWeight: FontWeight.w700,
            color: MyAgentTokens.textPrimary,
          ),
          titleMedium: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w600,
            color: MyAgentTokens.textPrimary,
          ),
          bodyLarge: TextStyle(
            fontSize: 14,
            height: 1.45,
            color: MyAgentTokens.textPrimary,
          ),
          bodyMedium: TextStyle(
            fontSize: 13,
            height: 1.4,
            color: MyAgentTokens.textSecondary,
          ),
          bodySmall: TextStyle(
            fontSize: 12,
            height: 1.35,
            color: MyAgentTokens.textSecondary,
          ),
          labelLarge: TextStyle(
            fontSize: 13,
            fontWeight: FontWeight.w600,
            color: MyAgentTokens.textPrimary,
          ),
          labelSmall: TextStyle(
            fontSize: 10,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.1,
            color: MyAgentTokens.textMuted,
          ),
        ),
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: MyAgentTokens.surface,
          contentPadding: const EdgeInsets.symmetric(
            horizontal: MyAgentTokens.space4,
            vertical: MyAgentTokens.space3,
          ),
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
          hintStyle: const TextStyle(color: MyAgentTokens.textMuted),
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            backgroundColor: MyAgentTokens.primary,
            foregroundColor: MyAgentTokens.onPrimary,
            minimumSize: const Size(44, 44),
            padding: const EdgeInsets.symmetric(horizontal: MyAgentTokens.space5),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
            ),
          ),
        ),
        outlinedButtonTheme: OutlinedButtonThemeData(
          style: OutlinedButton.styleFrom(
            foregroundColor: MyAgentTokens.textPrimary,
            minimumSize: const Size(44, 44),
            side: const BorderSide(color: MyAgentTokens.borderStrong),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(MyAgentTokens.radiusMedium),
            ),
          ),
        ),
        iconButtonTheme: IconButtonThemeData(
          style: IconButton.styleFrom(
            foregroundColor: MyAgentTokens.textSecondary,
            minimumSize: const Size(44, 44),
          ),
        ),
        listTileTheme: const ListTileThemeData(
          dense: true,
          minLeadingWidth: 24,
          iconColor: MyAgentTokens.textSecondary,
          textColor: MyAgentTokens.textSecondary,
        ),
        focusColor: MyAgentTokens.primary,
      );
}

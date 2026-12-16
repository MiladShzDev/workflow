import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/design_system/myagent_components.dart';
import 'package:desktop/design_system/myagent_theme.dart';
import 'package:desktop/design_system/myagent_tokens.dart';

void main() {
  test('design tokens expose one product-wide visual vocabulary', () {
    expect(MyAgentTokens.background, isNotNull);
    expect(MyAgentTokens.space4, 16);
    expect(MyAgentTokens.radiusMedium, 12);
    expect(MyAgentTokens.sidebarWidth, 270);
  });

  test('dark theme uses the canonical product colors and control minimums', () {
    final theme = MyAgentTheme.dark;

    expect(theme.scaffoldBackgroundColor, MyAgentTokens.background);
    expect(theme.colorScheme.primary, MyAgentTokens.primary);
    expect(theme.filledButtonTheme.style?.minimumSize?.resolve({}), const Size(44, 44));
    expect(theme.inputDecorationTheme.fillColor, MyAgentTokens.surfaceInset);
  });

  testWidgets('lifecycle presentation remains a presentation-only vocabulary', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: MyAgentTheme.dark,
        home: const Scaffold(
          body: Center(
            child: MyAgentStatusPill(state: MyAgentLifecycleState.completed),
          ),
        ),
      ),
    );

    expect(find.text('Completed'), findsOneWidget);
    final pill = tester.widget<MyAgentStatusPill>(find.byType(MyAgentStatusPill));
    expect(pill.state, MyAgentLifecycleState.completed);
  });
}

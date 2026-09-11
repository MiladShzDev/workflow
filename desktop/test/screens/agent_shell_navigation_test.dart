import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/screens/agent_shell_navigation.dart';

void main() {
  testWidgets('desktop shell exposes task history entry point', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: AgentShellNavigation(
          child: const Scaffold(
            body: Text('Agent shell'),
          ),
        ),
      ),
    );

    expect(find.text('Agent shell'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('task-history-button')), findsOneWidget);
    expect(find.byIcon(Icons.history_rounded), findsOneWidget);
  });
}

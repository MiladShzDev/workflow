import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/widgets/conversation_timeline.dart';

void main() {
  testWidgets('shows empty state', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(messages: []),
        ),
      ),
    );

    expect(find.text('Your conversation will appear here'), findsOneWidget);
  });

  testWidgets('shows persisted user and assistant turns', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [
              {'role': 'user', 'content': 'Question from user'},
              {'role': 'assistant', 'content': 'Answer from assistant'},
            ],
          ),
        ),
      ),
    );

    expect(find.text('Question from user'), findsOneWidget);
    expect(find.text('Answer from assistant'), findsOneWidget);
    expect(find.byType(SelectableText), findsNWidgets(2));
  });

  testWidgets('shows loading and retryable error states', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(messages: [], isLoading: true),
        ),
      ),
    );

    expect(find.byType(CircularProgressIndicator), findsOneWidget);

    var retried = false;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [],
            error: 'Could not load this conversation. Try again.',
            onRetry: () {
              retried = true;
            },
          ),
        ),
      ),
    );

    expect(
      find.text('Could not load this conversation. Try again.'),
      findsOneWidget,
    );
    await tester.tap(find.text('Retry'));
    expect(retried, isTrue);
  });
}

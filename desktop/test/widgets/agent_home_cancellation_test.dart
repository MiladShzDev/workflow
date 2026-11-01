import 'package:desktop/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Widget _home({
  required TextEditingController controller,
  required VoidCallback onCancel,
  bool canCancel = true,
  bool cancellationInProgress = false,
}) {
  return MaterialApp(
    home: Scaffold(
      body: AgentHome(
        conversationMessages: const [],
        conversationLoading: false,
        conversationError: null,
        onRetryConversation: null,
        controller: controller,
        onSend: () {},
        onCancel: onCancel,
        taskRunning: true,
        canCancel: canCancel,
        cancellationInProgress: cancellationInProgress,
        providers: const [],
        selectedProviderId: null,
        providersLoading: false,
        onProviderChanged: (_) {},
        computerUseEnabled: false,
        onComputerUseChanged: (_) {},
      ),
    ),
  );
}

void main() {
  testWidgets('keeps Cancel disabled until the local request is registered', (tester) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(_home(
      controller: controller,
      onCancel: () {},
      canCancel: false,
    ));

    final cancelButton = tester.widget<OutlinedButton>(
      find.descendant(
        of: find.byTooltip('Cancel'),
        matching: find.byType(OutlinedButton),
      ),
    );
    expect(cancelButton.onPressed, isNull);
  });

  testWidgets('enables Cancel for an active request and shows progress while cancelling', (tester) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);
    var cancelled = false;

    await tester.pumpWidget(_home(
      controller: controller,
      onCancel: () => cancelled = true,
      canCancel: true,
    ));

    final cancelButton = tester.widget<OutlinedButton>(
      find.descendant(
        of: find.byTooltip('Cancel'),
        matching: find.byType(OutlinedButton),
      ),
    );
    expect(cancelButton.onPressed, isNotNull);
    await tester.tap(find.byTooltip('Cancel'));
    expect(cancelled, isTrue);

    await tester.pumpWidget(_home(
      controller: controller,
      onCancel: () {},
      canCancel: true,
      cancellationInProgress: true,
    ));
    expect(
      find.descendant(
        of: find.byTooltip('Cancel'),
        matching: find.byType(CircularProgressIndicator),
      ),
      findsOneWidget,
    );
    final pendingButton = tester.widget<OutlinedButton>(
      find.descendant(
        of: find.byTooltip('Cancel'),
        matching: find.byType(OutlinedButton),
      ),
    );
    expect(pendingButton.onPressed, isNull);
  });
}

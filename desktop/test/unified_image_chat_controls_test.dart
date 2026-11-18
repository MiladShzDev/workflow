import 'package:desktop/widgets/unified_image_chat_controls.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('directs image model selection to the Add Model specialty', (
    tester,
  ) async {
    var enabled = false;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: UnifiedImageChatControls(
            enabled: true,
            onEnabledChanged: (value) => enabled = value,
            taskMode: 'auto',
            onTaskModeChanged: (_) {},
            selectedSourceLabel: null,
            onChooseSource: () {},
            onClearSource: () {},
            progressLabel: null,
          ),
        ),
      ),
    );
    expect(find.text('Local image mode'), findsOneWidget);
    expect(
      find.byKey(
        const ValueKey<String>('unified-image-model-selection-guidance'),
      ),
      findsOneWidget,
    );
    expect(
      find.byKey(
        const ValueKey<String>('unified-image-model-selector:none'),
      ),
      findsNothing,
    );
    expect(find.text('Auto: generate or edit from source'), findsOneWidget);
    expect(enabled, isFalse);
  });

  testWidgets('reflects externally changed model and task selections', (
    tester,
  ) async {
    Widget buildControls({required String taskMode}) {
      return MaterialApp(
        home: Scaffold(
          body: UnifiedImageChatControls(
            enabled: true,
            onEnabledChanged: (_) {},
            taskMode: taskMode,
            onTaskModeChanged: (_) {},
            selectedSourceLabel: null,
            onChooseSource: () {},
            onClearSource: () {},
            progressLabel: null,
          ),
        ),
      );
    }

    await tester.pumpWidget(
      buildControls(taskMode: 'auto'),
    );
    await tester.pumpWidget(
      buildControls(taskMode: 'generate'),
    );

    expect(find.text('Generate a new image'), findsOneWidget);
  });

  testWidgets('shows staged progress and saved-image reuse action', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: UnifiedImageChatControls(
            enabled: true,
            onEnabledChanged: (_) {},
            taskMode: 'auto',
            onTaskModeChanged: (_) {},
            selectedSourceLabel: 'Saved image · 512 × 512',
            onChooseSource: () {},
            onClearSource: () {},
            progressLabel: 'Generating a new image locally…',
          ),
        ),
      ),
    );
    expect(
      find.byKey(const ValueKey('unified-image-progress')),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey('unified-image-reuse-button')),
      findsOneWidget,
    );
    expect(find.text('Generating a new image locally…'), findsOneWidget);
  });
}

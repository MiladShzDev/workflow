import 'package:desktop/widgets/unified_image_chat_controls.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('requires an explicit downloaded image model selection', (
    tester,
  ) async {
    String? selectedModelId;
    var enabled = false;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: UnifiedImageChatControls(
            enabled: true,
            onEnabledChanged: (value) => enabled = value,
            models: const [
              {
                'model_id': 'model-1',
                'repo_id': 'org/image-model',
                'revision': '1234567890abcdef',
              },
            ],
            selectedModelId: null,
            onModelChanged: (value) => selectedModelId = value,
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
    expect(find.text('Exact local image model'), findsOneWidget);
    expect(find.text('Auto: generate or edit from source'), findsOneWidget);
    await tester.tap(
      find.byKey(const ValueKey('unified-image-model-selector')),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.text('org/image-model · 12345678').last);
    await tester.pumpAndSettle();
    expect(selectedModelId, 'model-1');
    expect(enabled, isFalse);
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
            models: const [],
            selectedModelId: null,
            onModelChanged: (_) {},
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

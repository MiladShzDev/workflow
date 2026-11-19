import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/main.dart' show AgentHome;

void main() {
  testWidgets('ordinary Chat exposes the selected local image model and actions', (
    tester,
  ) async {
    final view = tester.view;
    final oldSize = view.physicalSize;
    final oldRatio = view.devicePixelRatio;
    addTearDown(() {
      view.physicalSize = oldSize;
      view.devicePixelRatio = oldRatio;
    });
    view.physicalSize = const Size(1440, 1000);
    view.devicePixelRatio = 1;
    final controller = TextEditingController();
    addTearDown(controller.dispose);
    var generateCalls = 0;
    var reuseCalls = 0;
    String? selectedModel;

    await tester.pumpWidget(
      MaterialApp(
        home: StatefulBuilder(
          builder: (context, rebuild) => Scaffold(
            body: AgentHome(
            conversationMessages: const [],
            conversationLoading: false,
            conversationError: null,
            onRetryConversation: null,
            controller: controller,
            onSend: () {},
            onCancel: () {},
            taskRunning: false,
            providers: const [],
            providersLoading: false,
            computerUseEnabled: false,
            onComputerUseChanged: (_) {},
            imageModels: const [
              {
                'model_id': 'local-image-model',
                'repo_id': 'org/image-model',
                'revision': 'revision-1',
              },
            ],
            selectedImageModelId: selectedModel,
            onImageModelChanged: (value) => rebuild(
              () => selectedModel = value,
            ),
            onGenerateImage: () => generateCalls++,
            onChooseSavedImage: () => reuseCalls++,
          ),
        ),
        ),
      ),
    );

    expect(
      find.byKey(const ValueKey<String>('chat-image-model-selector')),
      findsNothing,
    );
    expect(
      tester.widget<IconButton>(
        find.byKey(const ValueKey<String>('chat-image-generate')),
      ).onPressed,
      isNull,
    );
    await tester.tap(find.byKey(const ValueKey<String>('chat-add-model')));
    await tester.pump(const Duration(milliseconds: 500));
    await tester.tap(
      find.byKey(
        const ValueKey<String>('model-specialty-sidebar-image'),
      ),
    );
    await tester.pump(const Duration(milliseconds: 500));
    expect(
      find.byKey(
        const ValueKey<String>(
          'chat-image-model-option-local-image-model',
        ),
      ),
      findsOneWidget,
    );
    await tester.tap(
      find.byKey(
        const ValueKey<String>(
          'chat-image-model-option-local-image-model',
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 500));
    await tester.tap(
      find.byKey(const ValueKey<String>('chat-model-picker-done')),
    );
    await tester.pump(const Duration(milliseconds: 500));
    expect(selectedModel, 'local-image-model');
    expect(
      find.byKey(
        const ValueKey<String>('chat-model-chip-image-local-image-model'),
      ),
      findsOneWidget,
    );
    expect(
      tester.widget<IconButton>(
        find.byKey(const ValueKey<String>('chat-image-generate')),
      ).onPressed,
      isNotNull,
    );
    await tester.tap(
      find.byKey(const ValueKey<String>('chat-image-generate')),
    );
    expect(generateCalls, 1);
    await tester.tap(
      find.byKey(const ValueKey<String>('chat-image-reuse-saved')),
    );
    expect(reuseCalls, 1);
  });
}

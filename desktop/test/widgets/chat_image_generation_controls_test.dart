import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/main.dart' show AgentHome;

void main() {
  testWidgets('ordinary Chat exposes the selected local image model and actions', (
    tester,
  ) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);
    var generateCalls = 0;
    var reuseCalls = 0;
    String? selectedModel = 'local-image-model';

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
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
            onImageModelChanged: (value) => selectedModel = value,
            onGenerateImage: () => generateCalls++,
            onChooseSavedImage: () => reuseCalls++,
          ),
        ),
      ),
    );

    expect(
      find.byKey(const ValueKey<String>('chat-image-model-selector')),
      findsOneWidget,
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

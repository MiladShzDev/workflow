import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/main.dart' show AgentHome;

void main() {
  testWidgets('ordinary Chat exposes the selected local image model without saved-image picker', (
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
      find.byKey(const ValueKey<String>('chat-video-generation-toggle')),
      findsNothing,
    );
    expect(
      find.byKey(const ValueKey<String>('chat-image-generate')),
      findsNothing,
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
      find.byKey(const ValueKey<String>('chat-image-generate')),
      findsNothing,
    );
    expect(
      find.byKey(const ValueKey<String>('chat-image-reuse-saved')),
      findsNothing,
    );
  });

  testWidgets(
    'selected video model appears in the Chat model rail without a Composer toggle',
    (tester) async {
      final controller = TextEditingController();
      addTearDown(controller.dispose);
      const providerId = 'sdcpp-video-111111111111111111111111';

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
              videoProviders: const [
                {
                  'provider_id': providerId,
                  'model_id':
                      'off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf',
                  'display_name': 'Wan 2.2 TI2V',
                  'enabled': true,
                  'components_ready': true,
                  'runtime_active': true,
                },
              ],
              selectedVideoProviderId: providerId,
              onVideoProviderChanged: (_) {},
            ),
          ),
        ),
      );

      expect(
        find.byKey(const ValueKey<String>('chat-selected-model-rail')),
        findsOneWidget,
      );
      expect(
        find.byKey(
          const ValueKey<String>('chat-model-chip-video-$providerId'),
        ),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey<String>('chat-video-generation-toggle')),
        findsNothing,
      );
      expect(
        find.byKey(const ValueKey<String>('chat-provider-empty-guidance')),
        findsNothing,
      );
    },
  );

}

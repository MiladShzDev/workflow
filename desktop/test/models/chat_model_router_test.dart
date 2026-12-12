import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/widgets/chat_model_selection.dart';

void main() {
  testWidgets('filters Chat models through the specialty sidebar', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ChatModelSelectionDialog(
            providers: [
              {
                'id': 'text-only',
                'enabled': true,
                'provider_type': 'local',
                'capabilities': ['chat', 'text-generation'],
                'configuration': {'model_kind': 'ollama'},
              },
              {
                'id': 'vision-only',
                'enabled': true,
                'provider_type': 'local',
                'capabilities': [
                  'chat',
                  'text-generation',
                  'vision',
                  'image-input',
                ],
                'configuration': {
                  'model_kind': 'gguf',
                  'model_path': '/models/v.gguf',
                  'mmproj_path': '/models/mmproj.gguf',
                },
              },
            ],
            selectedProviderByTask: {},
          ),
        ),
      ),
    );

    expect(
      find.byKey(const ValueKey<String>('chat-model-specialty-sidebar')),
      findsOneWidget,
    );
    expect(find.byType(TabBar), findsNothing);
    expect(
      tester.getSize(
        find.byKey(const ValueKey<String>('chat-model-selection-dialog')),
      ).width,
      greaterThan(700),
    );
    expect(
      find.byKey(const ValueKey<String>('chat-model-option-text-only-text')),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey<String>('chat-model-option-vision-only-vision')),
      findsNothing,
    );

    await tester.tap(
      find.byKey(const ValueKey<String>('model-specialty-sidebar-vision')),
    );
    await tester.pumpAndSettle();

    expect(
      find.byKey(const ValueKey<String>('chat-model-option-vision-only-vision')),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey<String>('chat-model-option-text-only-text')),
      findsNothing,
    );
  });

  testWidgets('explains that text and vision Provider roles are independent', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ChatModelSelectionDialog(
            providers: [],
            selectedProviderByTask: {},
          ),
        ),
      ),
    );

    expect(
      find.byKey(
        const ValueKey<String>('chat-model-role-independence-guidance'),
      ),
      findsOneWidget,
    );
    expect(
      find.textContaining(
        'may use different model families',
      ),
      findsOneWidget,
    );
  });

  const providers = <Map<String, dynamic>>[
    {
      'id': 'text-model',
      'enabled': true,
      'provider_type': 'local',
      'capabilities': ['chat', 'text-generation'],
      'configuration': {'model_kind': 'ollama'},
    },
    {
      'id': 'vision-model',
      'enabled': true,
      'provider_type': 'local',
      'capabilities': ['chat', 'text-generation', 'vision', 'image-input'],
      'configuration': {
        'model_kind': 'gguf',
        'model_path': '/models/vision.gguf',
        'mmproj_path': '/models/mmproj.gguf',
      },
    },
    {
      'id': 'image-generation-model',
      'enabled': true,
      'provider_type': 'local',
      'capabilities': ['image-generation'],
    },
  ];

  testWidgets('shows MLX-Gen Provider status independently in Image specialty', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ChatModelSelectionDialog(
            providers: const [],
            selectedProviderByTask: const {},
            imageModels: [
              {
                'model_id': 'flux-model-id',
                'repo_id': 'black-forest-labs/FLUX.2-klein',
                'revision': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                'display_name': 'FLUX.2 Klein',
                'provider_id': 'mlxgen-image-provider',
                'provider_enabled': false,
                'capability_state': 'declared',
              },
            ],
          ),
        ),
      ),
    );
    final imageSpecialty = find.byKey(
      const ValueKey<String>('model-specialty-sidebar-image'),
    );
    final sidebarScrollable = find
        .descendant(
          of: find.byKey(
            const ValueKey<String>('chat-model-specialty-sidebar'),
          ),
          matching: find.byType(Scrollable),
        )
        .first;
    await tester.scrollUntilVisible(
      imageSpecialty,
      80,
      scrollable: sidebarScrollable,
    );
    await tester.pumpAndSettle();
    await tester.tap(imageSpecialty);
    await tester.pumpAndSettle();

    expect(find.text('FLUX.2 Klein'), findsOneWidget);
    expect(find.textContaining('Image Provider · Disabled'), findsOneWidget);
    expect(
      find.textContaining('Runtime capability · declared'),
      findsOneWidget,
    );
  });

  test('routes text and vision to their separately assigned selected models', () {
    const selected = {
      'text': 'text-model',
      'vision': 'vision-model',
    };

    final textTarget = ChatModelRouter.candidates(
      providers: providers,
      selectedProviderByTask: selected,
      task: ChatModelTask.text,
    );
    final visionTarget = ChatModelRouter.candidates(
      providers: providers,
      selectedProviderByTask: selected,
      task: ChatModelTask.vision,
    );

    expect(textTarget.map((provider) => provider['id']), ['text-model']);
    expect(visionTarget.map((provider) => provider['id']), ['vision-model']);
  });

  test('does not route vision to a GGUF model without its projector', () {
    final withoutProjector = providers
        .where((provider) => provider['id'] == 'vision-model')
        .map((provider) => {
              ...provider,
              'configuration': {'model_kind': 'gguf'},
            })
        .toList(growable: false);

    expect(
      ChatModelRouter.candidates(
        providers: withoutProjector,
        selectedProviderByTask: const {'vision': 'vision-model'},
        task: ChatModelTask.vision,
      ),
      isEmpty,
    );
  });

  test('one Provider may fill both text and vision roles without fan-out', () {
    const selected = {
      'text': 'vision-model',
      'vision': 'vision-model',
    };

    final textTarget = ChatModelRouter.candidates(
      providers: providers,
      selectedProviderByTask: selected,
      task: ChatModelTask.text,
    );
    final visionTarget = ChatModelRouter.candidates(
      providers: providers,
      selectedProviderByTask: selected,
      task: ChatModelTask.vision,
    );

    expect(textTarget, hasLength(1));
    expect(visionTarget, hasLength(1));
    expect(textTarget.single['id'], 'vision-model');
    expect(visionTarget.single['id'], 'vision-model');
  });

  test('does not fan out when task roles point to different providers', () {
    const selected = {
      'text': 'text-model',
      'vision': 'vision-model',
    };

    expect(
      ChatModelRouter.candidates(
        providers: providers,
        selectedProviderByTask: selected,
        task: ChatModelTask.text,
      ),
      hasLength(1),
    );
    expect(
      ChatModelRouter.candidates(
        providers: providers,
        selectedProviderByTask: selected,
        task: ChatModelTask.vision,
      ),
      hasLength(1),
    );
  });

  testWidgets(
    'lists and selects a ready local video Provider in Add Model',
    (tester) async {
      ChatModelSelectionResult? result;
      const videoProviders = [
        {
          'provider_id': 'sdcpp-video-111111111111111111111111',
          'model_id':
              'off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf',
          'display_name': 'Wan 2.2 TI2V',
          'enabled': true,
          'components_ready': true,
          'runtime_active': true,
        },
        {
          'provider_id': 'sdcpp-video-222222222222222222222222',
          'model_id': 'off-grid-ai/Wan2.2-TI2V-5B-GGUF:other.gguf',
          'display_name': 'Wan 2.2 Runtime inactive',
          'enabled': true,
          'components_ready': true,
          'runtime_active': false,
        },
      ];

      tester.view.physicalSize = const Size(1280, 900);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => Scaffold(
              body: Center(
                child: ElevatedButton(
                  onPressed: () async {
                    result = await showDialog<ChatModelSelectionResult>(
                      context: context,
                      builder: (_) => const ChatModelSelectionDialog(
                        providers: [],
                        selectedProviderByTask: {},
                        videoProviders: videoProviders,
                      ),
                    );
                  },
                  child: const Text('Open Add Model'),
                ),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Open Add Model'));
      await tester.pumpAndSettle();

      final videoSpecialty = find.byKey(
        const ValueKey<String>('model-specialty-sidebar-video'),
      );
      final sidebarScrollable = find.descendant(
        of: find.byKey(
          const ValueKey<String>('chat-model-specialty-sidebar'),
        ),
        matching: find.byType(Scrollable),
      ).first;
      await tester.scrollUntilVisible(
        videoSpecialty,
        80,
        scrollable: sidebarScrollable,
      );
      await tester.pumpAndSettle();
      await tester.tap(videoSpecialty);
      await tester.pumpAndSettle();

      final readyOption = find.byKey(
        const ValueKey<String>(
          'chat-video-model-option-sdcpp-video-111111111111111111111111',
        ),
      );
      expect(readyOption, findsOneWidget);
      expect(
        find.text('Local Video Provider · Ready for Chat selection'),
        findsOneWidget,
      );
      final inactiveOption = tester.widget<CheckboxListTile>(
        find.byKey(
          const ValueKey<String>(
            'chat-video-model-option-sdcpp-video-222222222222222222222222',
          ),
        ),
      );
      expect(inactiveOption.onChanged, isNull);

      await tester.tap(readyOption);
      await tester.pumpAndSettle();
      await tester.tap(
        find.byKey(const ValueKey<String>('chat-model-picker-done')),
      );
      await tester.pumpAndSettle();
      expect(
        result?.selectedVideoProviderId,
        'sdcpp-video-111111111111111111111111',
      );
      expect(result?.selectedImageModelId, isNull);
    },
  );

  testWidgets('lists CogVideoX as a registered candidate without borrowing Wan readiness', (
    tester,
  ) async {
    ChatModelSelectionResult? result;
    const cogProvider = <String, dynamic>{
      'provider_id': 'video-provider-333333333333333333333333',
      'model_id': 'org/cogvideox@aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'display_name': 'CogVideoX T2V',
      'enabled': true,
      'driver_id': 'cogvideox-diffusers',
      'driver_candidate': true,
      'components_ready': false,
      'runtime_active': false,
    };
    tester.view.physicalSize = const Size(1280, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) => Scaffold(
            body: Center(
              child: ElevatedButton(
                onPressed: () async {
                  result = await showDialog<ChatModelSelectionResult>(
                    context: context,
                    builder: (_) => const ChatModelSelectionDialog(
                      providers: [],
                      selectedProviderByTask: {},
                      videoProviders: [cogProvider],
                    ),
                  );
                },
                child: const Text('Open Add Model'),
              ),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.text('Open Add Model'));
    await tester.pumpAndSettle();
    final videoSpecialty = find.byKey(
      const ValueKey<String>('model-specialty-sidebar-video'),
    );
    final sidebarScrollable = find.descendant(
      of: find.byKey(
        const ValueKey<String>('chat-model-specialty-sidebar'),
      ),
      matching: find.byType(Scrollable),
    ).first;
    await tester.scrollUntilVisible(
      videoSpecialty,
      80,
      scrollable: sidebarScrollable,
    );
    await tester.pumpAndSettle();
    await tester.tap(videoSpecialty);
    await tester.pumpAndSettle();

    expect(
      find.textContaining('Registered Driver candidate · exact package and signed Runtime are checked before generation.'),
      findsOneWidget,
    );
    final option = find.byKey(
      const ValueKey<String>(
        'chat-video-model-option-video-provider-333333333333333333333333',
      ),
    );
    final tile = tester.widget<CheckboxListTile>(option);
    expect(tile.onChanged, isNotNull);
    await tester.tap(option);
    await tester.pumpAndSettle();
    await tester.tap(
      find.byKey(const ValueKey<String>('chat-model-picker-done')),
    );
    await tester.pumpAndSettle();
    expect(
      result?.selectedVideoProviderId,
      'video-provider-333333333333333333333333',
    );
  });

}

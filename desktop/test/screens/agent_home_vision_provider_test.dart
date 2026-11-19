import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/main.dart' show AgentHome;

void main() {
  testWidgets(
    'vision GGUF sidecar is visible in Add Model and chips sit below prompt input',
    (tester) async {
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
      Map<String, String> selectedProviderByTask = <String, String>{};
      Set<String> selectedProviderIds = <String>{};
      final providers = <Map<String, dynamic>>[
        {
          'id': 'local-vision',
          'display_name': 'Gemma Vision',
          'provider_type': 'local',
          'enabled': true,
          'capabilities': ['chat', 'text-generation', 'vision', 'image-input'],
          'configuration': {
            'model_kind': 'gguf',
            'model_path': '/models/gemma.gguf',
            'mmproj_path': '/models/mmproj-gemma.gguf',
          },
        },
      ];

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: StatefulBuilder(
              builder: (context, setState) => AgentHome(
                conversationMessages: const [],
                conversationLoading: false,
                conversationError: null,
                onRetryConversation: null,
                controller: controller,
                onSend: () {},
                onCancel: () {},
                taskRunning: false,
                providers: providers,
                selectedProviderIds: selectedProviderIds,
                selectedProviderByTask: selectedProviderByTask,
                onSelectedProviderByTaskChanged: (selections) => setState(() {
                  selectedProviderByTask = selections;
                  selectedProviderIds = selections.values.toSet();
                }),
                providersLoading: false,
                computerUseEnabled: false,
                onComputerUseChanged: (_) {},
              ),
            ),
          ),
        ),
      );

      expect(find.text('Local image mode'), findsNothing);
      expect(
        find.byKey(const ValueKey<String>('unified-image-mode-toggle')),
        findsNothing,
      );

      await tester.tap(find.byKey(const ValueKey<String>('chat-add-model')));
      await tester.pump(const Duration(milliseconds: 500));
      expect(
        find.byKey(const ValueKey<String>('chat-model-selection-dialog')),
        findsOneWidget,
      );
      await tester.tap(
        find.byKey(
          const ValueKey<String>('model-specialty-sidebar-vision'),
        ),
      );
      await tester.pump(const Duration(milliseconds: 250));

      expect(
        find.descendant(
          of: find.byKey(
            const ValueKey<String>('model-specialty-sidebar-vision'),
          ),
          matching: find.text('Image understanding'),
        ),
        findsOneWidget,
      );
      expect(find.textContaining('mmproj-gemma.gguf'), findsWidgets);
      final visionOptionFinder = find.byKey(
        const ValueKey<String>('chat-model-option-local-vision-vision'),
      );
      await tester.ensureVisible(visionOptionFinder);
      final visionOption = tester.widget<CheckboxListTile>(visionOptionFinder);
      expect(visionOption.onChanged, isNotNull);

      await tester.tap(
        find.byKey(
          const ValueKey<String>('chat-model-option-local-vision-vision'),
        ),
      );
      await tester.pump(const Duration(milliseconds: 100));
      await tester.tap(
        find.byKey(const ValueKey<String>('chat-model-picker-done')),
      );
      await tester.pump(const Duration(milliseconds: 500));

      expect(selectedProviderIds, contains('local-vision'));
      expect(find.byKey(const ValueKey<String>('chat-selected-model-rail')), findsOneWidget);
      final selectedModelRail = find.byKey(
        const ValueKey<String>('chat-selected-model-rail'),
      );
      expect(
        find.descendant(
          of: selectedModelRail,
          matching: find.text('Image understanding'),
        ),
        findsOneWidget,
      );
      expect(
        find.ancestor(
          of: selectedModelRail,
          matching: find.byKey(
            const ValueKey<String>('chat-composer-input-surface'),
          ),
        ),
        findsNothing,
      );
      final composerFrame = find.byKey(
        const ValueKey<String>('chat-composer-frame'),
      );
      expect(composerFrame, findsOneWidget);
      expect(
        tester.getTopLeft(selectedModelRail).dy,
        greaterThanOrEqualTo(tester.getBottomLeft(composerFrame).dy),
      );
    },
  );
}

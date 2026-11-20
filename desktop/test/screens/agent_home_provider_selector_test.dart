import 'dart:convert';

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/design_system/myagent_tokens.dart';
import 'package:desktop/main.dart' show AgentHome, TopBar;
import 'package:desktop/widgets/chat_model_selection.dart' show ChatModelChip;
import 'package:desktop/widgets/conversation_timeline.dart';

void main() {
  testWidgets(
    'chat paperclip attachment control invokes picker and clears selection',
    (tester) async {
      final controller = TextEditingController();
      addTearDown(controller.dispose);
      var pickerCalls = 0;
      var clearCalls = 0;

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
              onPickAttachment: () => pickerCalls++,
              pendingAttachmentName: 'sample.pdf',
              onClearAttachment: () => clearCalls++,
              conversationStarted: true,
            ),
          ),
        ),
      );

      expect(find.text('sample.pdf'), findsOneWidget);
      final inputSurface = find.byKey(
        const ValueKey<String>('chat-composer-input-surface'),
      );
      final attachment = find.byKey(
        const ValueKey<String>('chat-pending-attachment'),
      );
      final promptField = find.byType(TextField).first;
      expect(
        find.descendant(of: inputSurface, matching: attachment),
        findsOneWidget,
      );
      expect(
        tester.getRect(attachment).bottom,
        lessThanOrEqualTo(tester.getRect(promptField).top),
      );
      expect(promptField, findsOneWidget);
      expect(
        find.byKey(const ValueKey<String>('chat-attachment-picker')),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey<String>('chat-image-picker')),
        findsNothing,
      );
      expect(
        find.byKey(const ValueKey<String>('computer-use-text-file-picker')),
        findsNothing,
      );
      await tester.tap(
        find.byKey(const ValueKey<String>('chat-attachment-picker')),
      );
      expect(pickerCalls, 1);
      await tester.tap(
        find.byKey(const ValueKey<String>('chat-attachment-clear')),
      );
      expect(clearCalls, 1);
    },
  );

  testWidgets('image attachment preview is square and reveals a remove button on hover', (tester) async {
    final controller = TextEditingController(text: 'Keep writing here');
    addTearDown(controller.dispose);
    var clearCalls = 0;
    final imageBytes = base64Decode(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jXioAAAAASUVORK5CYII=',
    );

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
            pendingAttachmentName: 'm.png',
            pendingAttachmentImageBytes: imageBytes,
            onClearAttachment: () => clearCalls++,
            conversationStarted: true,
          ),
        ),
      ),
    );

    final preview = find.byKey(
      const ValueKey<String>('chat-image-attachment-preview'),
    );
    expect(preview, findsOneWidget);
    expect(tester.getSize(preview), const Size(104, 104));
    final inputSurface = find.byKey(
      const ValueKey<String>('chat-composer-input-surface'),
    );
    final attachment = find.byKey(
      const ValueKey<String>('chat-pending-attachment'),
    );
    final promptField = find.byType(TextField).first;
    expect(
      find.descendant(of: inputSurface, matching: attachment),
      findsOneWidget,
    );
    expect(
      tester.getRect(attachment).bottom,
      lessThanOrEqualTo(tester.getRect(promptField).top),
    );
    expect(controller.text, 'Keep writing here');
    expect(
      find.byKey(const ValueKey<String>('chat-image-attachment-remove')),
      findsNothing,
    );

    final mouse = await tester.createGesture(kind: PointerDeviceKind.mouse);
    await mouse.addPointer(location: tester.getCenter(preview));
    await mouse.moveTo(tester.getCenter(preview));
    await tester.pump();
    expect(
      find.byKey(const ValueKey<String>('chat-image-attachment-remove')),
      findsOneWidget,
    );
    await tester.tap(
      find.byKey(const ValueKey<String>('chat-image-attachment-remove')),
    );
    expect(clearCalls, 1);
    await mouse.removePointer();
  });

  testWidgets('conversation bubbles show no sender labels', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: Scaffold(
        body: ConversationTimeline(
          messages: [
            {'role': 'user', 'content': 'Hello'},
            {'role': 'assistant', 'content': 'How can I help?'},
          ],
        ),
      ),
    ));

    expect(find.text('Hello'), findsOneWidget);
    expect(find.text('How can I help?'), findsOneWidget);
    expect(find.text('You'), findsNothing);
    expect(find.text('MyAgent'), findsNothing);
  });

  testWidgets('assistant loading indicator appears inline at the end of chat', (tester) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: AgentHome(
          conversationMessages: const [
            {'role': 'user', 'content': 'Hello'},
          ],
          conversationLoading: false,
          conversationError: null,
          onRetryConversation: null,
          controller: controller,
          onSend: () {},
          onCancel: () {},
          taskRunning: true,
          providers: const [],
          providersLoading: false,
          computerUseEnabled: false,
          onComputerUseChanged: (_) {},
          conversationStarted: true,
        ),
      ),
    ));

    expect(
      find.byKey(const ValueKey<String>('assistant-response-loading')),
      findsOneWidget,
    );
    expect(find.text('Working…'), findsNothing);
    expect(find.text('Preparing task…'), findsNothing);
    expect(find.byType(CircularProgressIndicator), findsNothing);
    final loadingDots = tester.widget<Row>(
      find.byKey(const ValueKey<String>('assistant-response-loading')),
    );
    expect(loadingDots.children, hasLength(5));
  });

  testWidgets('chat timeline reserves a right gutter for the scrollbar', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: Scaffold(
        body: SizedBox(
          width: 800,
          height: 420,
          child: ConversationTimeline(
            messages: [
              {'role': 'user', 'content': 'A long user message that should not sit underneath the scrollbar.'},
              {'role': 'assistant', 'content': 'Assistant response'},
            ],
            expand: true,
          ),
        ),
      ),
    ));

    final timeline = tester.getRect(
      find.byKey(const ValueKey<String>('conversation-timeline')),
    );
    final listView = tester.widget<ListView>(find.byType(ListView));
    expect(listView.padding, const EdgeInsets.fromLTRB(12, 12, 26, 12));

    final userMessage = tester.getRect(
      find.ancestor(
        of: find.byKey(const ValueKey<String>('conversation-message-0')),
        matching: find.byType(Container),
      ).first,
    );
    expect(userMessage.right, lessThanOrEqualTo(timeline.right - 26));
  });

  testWidgets('assistant loading indicator appears before the first message', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: Scaffold(
        body: ConversationTimeline(
          messages: [],
          isAssistantLoading: true,
          showEmptyState: false,
        ),
      ),
    ));

    expect(
      find.byKey(const ValueKey<String>('assistant-response-loading')),
      findsOneWidget,
    );
    expect(find.byType(CircularProgressIndicator), findsNothing);
    expect(find.text('Your conversation will appear here'), findsNothing);
  });

  testWidgets('chat model picker groups capabilities and adds removable specialty chips', (tester) async {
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
    Map<String, String> selectedByTask = <String, String>{};
    Set<String> selected = <String>{};
    final providers = <Map<String, dynamic>>[
      {
        'id': 'web-alpha',
        'display_name': 'Web Alpha',
        'provider_type': 'web',
        'enabled': true,
        'capabilities': ['text-generation', 'reasoning'],
      },
      {
        'id': 'local-model',
        'display_name': 'Qwen2.5-7B-Instruct.gguf · GGUF',
        'provider_type': 'local',
        'enabled': true,
        'capabilities': ['text-generation', 'code-generation'],
      },
      {
        'id': 'local-vision',
        'display_name': 'google/gemma-3-4b-it-qat-q4_0-gguf:gemma-3-4b-it-q4_0.gguf · mmproj-model-f16-4B',
        'provider_type': 'local',
        'enabled': true,
        'capabilities': ['chat', 'text-generation', 'vision', 'image-input'],
        'configuration': {
          'model_kind': 'gguf',
          'model_path': '/models/gemma-3-4b-it-q4_0.gguf',
          'mmproj_path': '/models/mmproj-gemma.gguf',
        },
      },
      {
        'id': 'exec-only',
        'display_name': 'Sandbox Runner',
        'provider_type': 'web',
        'enabled': true,
        'capabilities': ['text-generation', 'code-execution'],
      },
      {
        'id': 'voice-model',
        'display_name': 'Speech Model',
        'provider_type': 'local',
        'enabled': true,
        'capabilities': ['voice-output'],
      },
    ];

    await tester.pumpWidget(MaterialApp(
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
            selectedProviderIds: selected,
            selectedProviderByTask: selectedByTask,
            onSelectedProviderByTaskChanged: (value) => setState(() {
              selectedByTask = value;
              selected = value.values.toSet();
            }),
            providersLoading: false,
            computerUseEnabled: false,
            onComputerUseChanged: (_) {},
          ),
        ),
      ),
    ));

    expect(find.byKey(const ValueKey<String>('chat-provider-selector')), findsNothing);
    expect(find.byKey(const ValueKey<String>('chat-add-model')), findsOneWidget);
    expect(find.text('Add Model'), findsOneWidget);
    expect(find.text('Select one model per task type to keep routing unambiguous.'), findsNothing);

    await tester.tap(find.byKey(const ValueKey<String>('chat-add-model')));
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.byKey(const ValueKey<String>('chat-model-selection-dialog')), findsOneWidget);
    expect(
      find.descendant(
        of: find.byKey(
          const ValueKey<String>('chat-model-specialty-sidebar'),
        ),
        matching: find.text('Text & conversation'),
      ),
      findsOneWidget,
    );
    expect(find.text('Coding'), findsOneWidget);
    expect(find.text('Web Alpha'), findsOneWidget);
    // The picker renders only the active specialty page. The same Provider
    // must therefore be checked independently in Text and Coding.
    expect(find.text('Qwen2.5-7B-Instruct.gguf · GGUF'), findsOneWidget);
    await tester.tap(
      find.byKey(
        const ValueKey<String>('model-specialty-sidebar-coding'),
      ),
    );
    await tester.pump(const Duration(milliseconds: 250));
    expect(find.text('Qwen2.5-7B-Instruct.gguf · GGUF'), findsOneWidget);
    final codeExecutionOnly = tester.widget<CheckboxListTile>(
      find.byKey(const ValueKey<String>('chat-model-option-exec-only-coding')),
    );
    expect(codeExecutionOnly.onChanged, isNull);

    await tester.tap(
      find.byKey(
        const ValueKey<String>('model-specialty-sidebar-text'),
      ),
    );
    await tester.pump(const Duration(milliseconds: 250));
    await tester.tap(find.byKey(const ValueKey<String>('chat-model-option-local-model-text')));
    await tester.pump();
    // Vision candidates are rendered only while the Vision specialty is active.
    // This Provider is also text-capable, but its Vision row has a distinct key.
    expect(
      find.byKey(const ValueKey<String>('chat-model-option-local-vision-text')),
      findsOneWidget,
    );
    await tester.tap(
      find.byKey(
        const ValueKey<String>('model-specialty-sidebar-vision'),
      ),
    );
    await tester.pump(const Duration(milliseconds: 250));
    final visionOption = find.byKey(
      const ValueKey<String>('chat-model-option-local-vision-vision'),
    );
    expect(visionOption, findsOneWidget);
    await tester.ensureVisible(visionOption);
    await tester.tap(visionOption);
    await tester.pump();

    await tester.tap(find.byKey(const ValueKey<String>('chat-model-picker-done')));
    await tester.pump(const Duration(milliseconds: 500));

    expect(selectedByTask, {
      'text': 'local-model',
      'vision': 'local-vision',
    });
    expect(selected, containsAll(['local-model', 'local-vision']));
    final selectedModelRail = find.byKey(
      const ValueKey<String>('chat-selected-model-rail'),
    );
    final glassComposerFrame = find.byKey(
      const ValueKey<String>('chat-composer-frame'),
    );
    expect(selectedModelRail, findsOneWidget);
    expect(
      find.descendant(
        of: glassComposerFrame,
        matching: selectedModelRail,
      ),
      findsNothing,
      reason: 'Selected model chips must remain outside the glass Composer frame',
    );
    final firstSelectedModelChip = find.byKey(
      const ValueKey<String>('chat-model-chip-local-model'),
    );
    expect(firstSelectedModelChip, findsOneWidget);
    expect(
      tester.getRect(firstSelectedModelChip).top,
      greaterThanOrEqualTo(
        tester.getRect(glassComposerFrame).bottom + 14,
      ),
      reason: 'Selected model chips must appear below the glass Composer frame',
    );
    expect(find.text('Qwen2.5 7B'), findsOneWidget);
    expect(find.text('Gemma 3 4B'), findsOneWidget);
    final visionChipFinder = find.byKey(
      const ValueKey<String>('chat-model-chip-local-vision'),
    );
    expect(find.byTooltip('Remove model from Chat'), findsNothing);
    expect(
      find.descendant(of: visionChipFinder, matching: find.byType(Icon)),
      findsNothing,
      reason: 'Selected model chips must not display specialty icons',
    );
    final chipSurface = tester.widget<AnimatedContainer>(
      find.descendant(
        of: visionChipFinder,
        matching: find.byType(AnimatedContainer),
      ),
    );
    final chipDecoration = chipSurface.decoration! as BoxDecoration;
    expect(
      chipDecoration.borderRadius,
      BorderRadius.circular(MyAgentTokens.radiusMedium),
    );
    final chipInkWell = tester.widget<InkWell>(
      find.descendant(of: visionChipFinder, matching: find.byType(InkWell)),
    );
    expect(
      chipInkWell.borderRadius,
      BorderRadius.circular(MyAgentTokens.radiusMedium),
    );
    expect(chipDecoration.color, MyAgentTokens.glassFrame);
    expect(chipDecoration.border?.top.color, MyAgentTokens.glassBorder);
    expect(chipDecoration.boxShadow, isNull);
    final taskRoleText = tester.widget<Text>(
      find.descendant(
        of: visionChipFinder,
        matching: find.text('Image understanding'),
      ),
    );
    expect(
      taskRoleText.style?.color,
      MyAgentTokens.textSecondary,
    );
    final visionChipRect = tester.getRect(visionChipFinder);
    final mouse = await tester.createGesture(
      kind: PointerDeviceKind.mouse,
    );
    await mouse.addPointer(location: visionChipRect.center);
    await mouse.moveTo(visionChipRect.center);
    await tester.pump();
    final visionRemoveButton = find.byTooltip('Remove model from Chat').first;
    expect(visionRemoveButton, findsOneWidget);
    final removeRect = tester.getRect(visionRemoveButton);
    expect(removeRect.top, lessThan(visionChipRect.top + 8));
    expect(removeRect.right, greaterThan(visionChipRect.right - 8));
    await mouse.moveTo(const Offset(-100, -100));
    await tester.pump();
    expect(find.byTooltip('Remove model from Chat'), findsNothing);
    final visionModelChip = tester.widget<ChatModelChip>(
      find.byKey(
        const ValueKey<String>('chat-model-chip-local-vision'),
      ),
    );
    expect(visionModelChip.specialty.id, 'vision');
    expect(visionModelChip.taskRoleSummary, 'Image understanding');
    final chipSemantics = tester.widget<Semantics>(
      find.descendant(
        of: find.byKey(
          const ValueKey<String>('chat-model-chip-local-vision'),
        ),
        matching: find.byType(Semantics),
      ).first,
    );
    expect(chipSemantics.properties.label, 'Gemma 3 4B, Image understanding');
    expect(chipSemantics.container, isTrue);
    expect(chipSemantics.explicitChildNodes, isTrue);
    expect(
      find.descendant(
        of: selectedModelRail,
        matching: find.textContaining('google/gemma-3-4b-it-qat-q4_0-gguf'),
      ),
      findsNothing,
      reason: 'Selected model chips must not expose raw repository identifiers',
    );
    expect(
      find.descendant(
        of: selectedModelRail,
        matching: find.textContaining('mmproj-model-f16-4B'),
      ),
      findsNothing,
      reason: 'Selected model chips must not expose projector filenames',
    );
    final textModelChip = tester.widget<ChatModelChip>(
      find.byKey(
        const ValueKey<String>('chat-model-chip-local-model'),
      ),
    );
    expect(textModelChip.specialty.id, 'text');
    expect(textModelChip.taskRoleSummary, 'Text & conversation');
    expect(find.byKey(const ValueKey<String>('chat-task-routing-guidance')), findsNothing);

    await tester.tap(find.byKey(const ValueKey<String>('chat-add-model')));
    await tester.pump(const Duration(milliseconds: 500));

    // Specialty results are isolated pages, not one vertically stacked list.
    // Verify STT in its own page, then navigate to TTS for its Provider row.
    final sttSidebarItem = find.byKey(
      const ValueKey<String>('model-specialty-sidebar-stt'),
    );
    await tester.ensureVisible(sttSidebarItem);
    await tester.tap(sttSidebarItem);
    await tester.pump(const Duration(milliseconds: 250));

    final pickerList = find.byKey(
      const ValueKey<String>('chat-model-picker-list'),
    );
    expect(
      find.descendant(
        of: pickerList,
        matching: find.text('Speech to text'),
      ),
      findsOneWidget,
    );

    final ttsSidebarItem = find.byKey(
      const ValueKey<String>('model-specialty-sidebar-tts'),
    );
    await tester.ensureVisible(ttsSidebarItem);
    await tester.tap(ttsSidebarItem);
    await tester.pump(const Duration(milliseconds: 250));

    expect(
      find.descendant(
        of: pickerList,
        matching: find.text('Text to speech & audio output'),
      ),
      findsOneWidget,
    );
    expect(
      find.descendant(of: pickerList, matching: find.text('Speech Model')),
      findsOneWidget,
    );
    final speechOption = tester.widget<CheckboxListTile>(
      find.byKey(const ValueKey<String>('chat-model-option-voice-model-tts')),
    );
    expect(speechOption.onChanged, isNull);
    await tester.tap(find.byKey(const ValueKey<String>('chat-model-picker-close')));
    await tester.pump(const Duration(milliseconds: 500));
    var removableChip = find.byKey(
      const ValueKey<String>('chat-model-chip-local-model'),
    );
    await mouse.moveTo(tester.getRect(removableChip).center);
    await tester.pump();
    await tester.tap(find.byTooltip('Remove model from Chat').first);
    await tester.pump();
    expect(selected.length, 1);
    expect(selectedByTask.length, 1);
    removableChip = find.byKey(
      const ValueKey<String>('chat-model-chip-local-vision'),
    );
    await mouse.moveTo(tester.getRect(removableChip).center);
    await tester.pump();
    await tester.tap(find.byTooltip('Remove model from Chat').first);
    await tester.pump();
    expect(selected, isEmpty);
    expect(selectedByTask, isEmpty);
    expect(find.byKey(const ValueKey<String>('chat-selected-model-rail')), findsNothing);
  });

  testWidgets('main chat explains how to add a provider when none are active', (tester) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(MaterialApp(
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
        ),
      ),
    ));

    expect(find.byKey(const ValueKey<String>('chat-provider-empty-guidance')), findsOneWidget);
    expect(find.text('No active providers. Add or enable one in Settings → Providers.'), findsOneWidget);
  });

  testWidgets('chat welcome animates away and composer stays at the bottom after the first message', (tester) async {
    final view = tester.view;
    final oldSize = view.physicalSize;
    final oldRatio = view.devicePixelRatio;
    addTearDown(() {
      view.physicalSize = oldSize;
      view.devicePixelRatio = oldRatio;
    });
    view.physicalSize = const Size(1200, 800);
    view.devicePixelRatio = 1;
    final controller = TextEditingController();
    addTearDown(controller.dispose);

    Widget buildHome({required bool started, List<Map<String, dynamic>> messages = const []}) {
      return MaterialApp(
        home: Scaffold(
          body: AgentHome(
            conversationMessages: messages,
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
            conversationStarted: started,
          ),
        ),
      );
    }

    await tester.pumpWidget(buildHome(started: false));
    expect(find.text('Hi there'), findsOneWidget);
    expect(find.text('How can I help today?'), findsOneWidget);

    await tester.pumpWidget(buildHome(
      started: true,
      messages: const [
        {'role': 'user', 'content': 'Hello MyAgent'},
      ],
    ));
    await tester.pump(const Duration(milliseconds: 600));

    expect(find.text('Hi there'), findsNothing);
    expect(find.text('How can I help today?'), findsNothing);
    expect(find.byKey(const ValueKey<String>('conversation-timeline')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('chat-composer-frame')), findsOneWidget);
    final composerRect = tester.getRect(
      find.byKey(const ValueKey<String>('chat-composer-frame')),
    );
    expect(composerRect.bottom, greaterThan(740));
  });

  testWidgets('all operational Chat controls are inside the black composer surface', (tester) async {
    final view = tester.view;
    final oldSize = view.physicalSize;
    final oldRatio = view.devicePixelRatio;
    addTearDown(() {
      view.physicalSize = oldSize;
      view.devicePixelRatio = oldRatio;
    });
    view.physicalSize = const Size(420, 900);
    view.devicePixelRatio = 1;
    final controller = TextEditingController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(MaterialApp(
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
          onPickAttachment: () {},
        ),
      ),
    ));

    final blackSurface = find.byKey(
      const ValueKey<String>('chat-composer-input-surface'),
    );
    expect(blackSurface, findsOneWidget);
    expect(
      find.descendant(
        of: blackSurface,
        matching: find.byKey(
          const ValueKey<String>('chat-composer-actions'),
        ),
      ),
      findsOneWidget,
    );

    for (final key in const [
      'chat-attachment-picker',
      'web-search-toggle',
      'computer-use-toggle',
      'chat-add-model',
      'voice-button',
    ]) {
      expect(
        find.descendant(
          of: blackSurface,
          matching: find.byKey(ValueKey<String>(key)),
        ),
        findsOneWidget,
        reason: '$key must remain inside the black composer surface',
      );
    }
    expect(
      find.descendant(
        of: blackSurface,
        matching: find.byTooltip('Send'),
      ),
      findsOneWidget,
    );
    expect(
      find.descendant(
        of: blackSurface,
        matching: find.byKey(
          const ValueKey<String>('chat-image-reuse-saved'),
        ),
      ),
      findsNothing,
    );
    expect(
      find.byKey(const ValueKey<String>('chat-image-model-selector')),
      findsNothing,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('home top bar keeps the MYAGENT brand without connection status or refresh', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: TopBar())));

    expect(find.text('MYAGENT'), findsOneWidget);
    expect(find.text('Connected'), findsNothing);
    expect(find.text('Offline'), findsNothing);
    expect(find.byTooltip('Refresh connection'), findsNothing);
    expect(find.byIcon(Icons.refresh_rounded), findsNothing);
  });

  testWidgets('Add Model refreshes the downloaded image-model inventory', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1280, 1000);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final controller = TextEditingController();
    addTearDown(controller.dispose);
    var imageInventoryRefreshes = 0;
    const fluxModel = <String, dynamic>{
      'model_id': 'local-image-flux-klein',
      'repo_id': 'local-folder:FLUX.2-klein-4B',
      'revision': '0123456789abcdef0123456789abcdef01234567',
      'folder_id': 'FLUX.2-klein-4B',
      'display_name': 'FLUX.2-klein-4B',
      'runtime_id': 'mlxgen_mlx',
      'downloaded': true,
      'generation_enabled': false,
    };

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
            selectedProviderIds: const {},
            selectedProviderByTask: const {},
            providersLoading: false,
            computerUseEnabled: false,
            onComputerUseChanged: (_) {},
            onRefreshImageModels: () async {
              imageInventoryRefreshes++;
              return [fluxModel];
            },
          ),
        ),
      ),
    );

    await tester.tap(find.byKey(const ValueKey<String>('chat-add-model')));
    await tester.pump(const Duration(milliseconds: 500));

    expect(imageInventoryRefreshes, 1);
    final imageSidebarItem = find.byKey(
      const ValueKey<String>('model-specialty-sidebar-image'),
    );
    expect(imageSidebarItem, findsOneWidget);
    await tester.tap(imageSidebarItem);
    await tester.pump(const Duration(milliseconds: 250));

    expect(
      find.byKey(
        const ValueKey<String>('chat-image-model-option-local-image-flux-klein'),
      ),
      findsOneWidget,
    );
    expect(find.text('FLUX.2-klein-4B'), findsOneWidget);

  });
}

import 'dart:convert';

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/main.dart' show AgentHome, TopBar;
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
              selectedProviderId: null,
              providersLoading: false,
              computerUseEnabled: false,
              onComputerUseChanged: (_) {},
              onProviderChanged: (_) {},
              onPickAttachment: () => pickerCalls++,
              pendingAttachmentName: 'sample.pdf',
              onClearAttachment: () => clearCalls++,
              conversationStarted: true,
            ),
          ),
        ),
      );

      expect(find.text('sample.pdf'), findsOneWidget);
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
    final controller = TextEditingController();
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
            selectedProviderId: null,
            providersLoading: false,
            computerUseEnabled: false,
            onComputerUseChanged: (_) {},
            onProviderChanged: (_) {},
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
          selectedProviderId: null,
          providersLoading: false,
          computerUseEnabled: false,
          onComputerUseChanged: (_) {},
          onProviderChanged: (_) {},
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
    String? active;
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
            selectedProviderId: active,
            selectedProviderIds: selected,
            onSelectedProviderIdsChanged: (value) => setState(() {
              selected = value;
              if (active != null && !selected.contains(active)) active = null;
            }),
            providersLoading: false,
            computerUseEnabled: false,
            onComputerUseChanged: (_) {},
            onProviderChanged: (value) => setState(() => active = value),
          ),
        ),
      ),
    ));

    expect(find.byKey(const ValueKey<String>('chat-provider-selector')), findsNothing);
    expect(find.byKey(const ValueKey<String>('chat-add-model')), findsOneWidget);
    expect(find.text('Add Model'), findsOneWidget);
    expect(find.text('Local image mode'), findsNothing);
    expect(find.byKey(const ValueKey<String>('unified-image-mode-toggle')), findsNothing);
    expect(find.text('Add a model, then select its chip to use it.'), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey<String>('chat-add-model')));
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.byKey(const ValueKey<String>('chat-model-selection-dialog')), findsOneWidget);
    expect(find.text('Text & conversation'), findsOneWidget);
    expect(find.text('Coding'), findsOneWidget);
    expect(find.text('Web Alpha'), findsOneWidget);
    await tester.drag(
      find.byKey(const ValueKey<String>('chat-model-picker-list')),
      const Offset(0, -180),
    );
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.text('Image understanding'), findsOneWidget);
    final visionOption = tester.widget<CheckboxListTile>(
      find.byKey(const ValueKey<String>('chat-model-option-local-vision-vision')),
    );
    expect(visionOption.onChanged, isNotNull);
    expect(find.textContaining('mmproj-gemma.gguf'), findsWidgets);
    await tester.drag(
      find.byKey(const ValueKey<String>('chat-model-picker-list')),
      const Offset(0, 220),
    );
    await tester.pump(const Duration(milliseconds: 500));
    // The same Provider appears once in Text and once in Coding because it declares both capabilities.
    expect(find.text('Qwen2.5-7B-Instruct.gguf · GGUF'), findsNWidgets(2));
    final codeExecutionOnly = tester.widget<CheckboxListTile>(
      find.byKey(const ValueKey<String>('chat-model-option-exec-only-coding')),
    );
    expect(codeExecutionOnly.onChanged, isNull);

    await tester.tap(find.byKey(const ValueKey<String>('chat-model-option-local-model-text')));
    await tester.pump();
    await tester.tap(find.byKey(const ValueKey<String>('chat-model-picker-done')));
    await tester.pump(const Duration(milliseconds: 500));

    expect(selected, contains('local-model'));
    expect(find.byKey(const ValueKey<String>('chat-selected-model-rail')), findsOneWidget);
    expect(find.text('Qwen2.5-7B-Instruct'), findsOneWidget);
    expect(find.text('Coding'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('chat-active-model-guidance')), findsOneWidget);
    expect(
      find.ancestor(
        of: find.byKey(const ValueKey<String>('chat-selected-model-rail')),
        matching: find.byKey(const ValueKey<String>('chat-composer-input-surface')),
      ),
      findsNothing,
    );
    expect(
      find.ancestor(
        of: find.byKey(const ValueKey<String>('chat-selected-model-rail')),
        matching: find.byKey(const ValueKey<String>('chat-composer-frame')),
      ),
      findsOneWidget,
    );

    await tester.tap(find.byKey(const ValueKey<String>('chat-model-chip-local-model')));
    await tester.pump();
    expect(active, 'local-model');
    expect(find.byKey(const ValueKey<String>('chat-active-model-guidance')), findsNothing);

    await tester.tap(find.byKey(const ValueKey<String>('chat-add-model')));
    await tester.pump(const Duration(milliseconds: 500));
    await tester.drag(
      find.byKey(const ValueKey<String>('chat-model-picker-list')),
      const Offset(0, -350),
    );
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.text('Speech to text'), findsOneWidget);
    expect(find.text('Text to speech & audio output'), findsOneWidget);
    expect(find.text('Speech Model'), findsOneWidget);
    final speechOption = tester.widget<CheckboxListTile>(
      find.byKey(const ValueKey<String>('chat-model-option-voice-model-tts')),
    );
    expect(speechOption.onChanged, isNull);
    await tester.tap(find.byKey(const ValueKey<String>('chat-model-picker-close')));
    await tester.pump(const Duration(milliseconds: 500));
    await tester.tap(find.byTooltip('Remove model from Chat'));
    await tester.pump();
    expect(selected, isEmpty);
    expect(active, isNull);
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
          selectedProviderId: null,
          providersLoading: false,
          computerUseEnabled: false,
          onComputerUseChanged: (_) {},
          onProviderChanged: (_) {},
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
            selectedProviderId: null,
            providersLoading: false,
            computerUseEnabled: false,
            onComputerUseChanged: (_) {},
            onProviderChanged: (_) {},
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

  testWidgets('home top bar keeps the MYAGENT brand without connection status or refresh', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: Scaffold(body: TopBar())));

    expect(find.text('MYAGENT'), findsOneWidget);
    expect(find.text('Connected'), findsNothing);
    expect(find.text('Offline'), findsNothing);
    expect(find.byTooltip('Refresh connection'), findsNothing);
    expect(find.byIcon(Icons.refresh_rounded), findsNothing);
  });
}

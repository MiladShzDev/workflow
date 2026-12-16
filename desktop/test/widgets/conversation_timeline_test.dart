import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:desktop/design_system/myagent_tokens.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:video_player/video_player.dart';
import 'package:desktop/widgets/conversation_timeline.dart';
import 'package:desktop/widgets/rich_response_renderer.dart';

void main() {
  testWidgets('renders generated MP4 asset metadata in the conversation', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            conversationId: 'conversation-1',
            videoPlayerBuilder: (bytes, extension) {
              expect(bytes, List<int>.filled(24, 0));
              expect(extension, 'mp4');
              return const SizedBox(
                key: ValueKey<String>('conversation-video-inline-player-test'),
                height: 180,
              );
            },
            messages: [
              {
                'role': 'assistant',
                'content': '',
                'video_asset_id': 'vid_00000000000000000000000000000000',
                'video_bytes': List<int>.filled(24, 0),
                'video_metadata': {
                  'extension': '.mp4',
                  'media_type': 'video/mp4',
                  'duration_seconds': 1.5,
                },
              },
            ],
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Generated video'), findsOneWidget);
    expect(find.text('1.5 s'), findsOneWidget);
    expect(find.text('Save / Open video'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('conversation-video-inline-player-test')), findsOneWidget);
  });

  testWidgets('renders every persisted native workflow video marker', (tester) async {
    const first = 'vid_00000000000000000000000000000001';
    const second = 'vid_00000000000000000000000000000002';
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            conversationId: 'conversation-1',
            messages: [
              {
                'role': 'assistant',
                'request_id': 'request-native-workflow',
                'content': '[MYAGENT_VIDEO_ASSET:$first]\n[MYAGENT_VIDEO_ASSET:$second]',
              },
            ],
          ),
        ),
      ),
    );
    expect(find.byKey(const ValueKey('conversation-video-asset-card-$first')), findsOneWidget);
    expect(find.byKey(const ValueKey('conversation-video-asset-card-$second')), findsOneWidget);
    expect(find.textContaining('MYAGENT_VIDEO_ASSET'), findsNothing);
  });

  testWidgets('shows the video wave and live percentage in the conversation', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: [
              {'role': 'user', 'content': 'Create a short video'},
            ],
            isAssistantLoading: true,
            isImageGenerationLoading: true,
            isVideoGenerationLoading: true,
            imageGenerationRequestId: 'local-video-test',
            imageGenerationProgressPercent: 48,
          ),
        ),
      ),
    );
    final frame = find.byKey(
      const ValueKey<String>('video-generation-loading-frame'),
    );
    expect(frame, findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-wave-matrix')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-progress-pill')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-progress-value')), findsOneWidget);
    expect(find.text('48%'), findsOneWidget);

    final semantics = tester.widget<Semantics>(
      find.ancestor(of: frame, matching: find.byType(Semantics)).first,
    );
    expect(semantics.properties.label, 'Video generation progress 48 percent.');
    expect(semantics.container, isTrue);
    expect(semantics.excludeSemantics, isTrue);

    await tester.pump(const Duration(seconds: 3));
    expect(tester.takeException(), isNull);
  });

  testWidgets('shows empty state', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(body: ConversationTimeline(messages: [])),
      ),
    );

    expect(find.text('Your conversation will appear here'), findsOneWidget);
  });

  testWidgets('shows persisted user and assistant turns', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [
              {'role': 'user', 'content': 'Question from user'},
              {'role': 'assistant', 'content': 'Answer from assistant'},
            ],
          ),
        ),
      ),
    );

    expect(find.text('Question from user'), findsOneWidget);
    expect(find.text('Answer from assistant'), findsOneWidget);
    expect(find.byType(SelectableText), findsNWidgets(2));
  });

  testWidgets('renders assistant Markdown/HTML instead of raw markup', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: [
              {'role': 'user', 'content': 'Show markup'},
              {
                'role': 'assistant',
                'content': '**Bold title**\n\n<p>Hello <b>HTML</b></p>',
              },
            ],
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.byType(RichResponseRenderer), findsOneWidget);
    expect(find.textContaining('**Bold title**', findRichText: true), findsNothing);
    expect(find.textContaining('<p>', findRichText: true), findsNothing);
    // The user message and plain-text answers keep the selectable-text path.
    expect(find.byType(SelectableText), findsOneWidget);
  });

  testWidgets('shows local answer images inline instead of marker text', (
    tester,
  ) async {
    const asset = 'ans_AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA';
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            conversationId: 'conversation-1',
            messages: [
              {'role': 'user', 'content': 'Show a cat'},
              {
                'role': 'assistant',
                'content':
                    'Before the image.\n\n[MYAGENT_ANSWER_IMAGE:$asset:320:200]\n\nAfter the image.',
              },
            ],
          ),
        ),
      ),
    );
    await tester.pump();

    expect(find.byType(AnswerImageView), findsOneWidget);
    expect(find.textContaining('MYAGENT_ANSWER_IMAGE', findRichText: true), findsNothing);
    expect(find.text('Before the image.'), findsOneWidget);
    expect(find.text('After the image.'), findsOneWidget);
    final before = tester.getTopLeft(find.text('Before the image.')).dy;
    final image = tester.getTopLeft(find.byType(AnswerImageView)).dy;
    final after = tester.getTopLeft(find.text('After the image.')).dy;
    expect(before, lessThan(image));
    expect(image, lessThan(after));
    final size = tester.getSize(find.byType(AnswerImageView));
    expect(size.width, 320);
    expect(size.height, 200);
  });

  testWidgets('shows copy actions and inline edit only for user messages', (
    tester,
  ) async {
    String? editedText;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [
              {
                'role': 'user',
                'content': 'Original request',
                'message_id': 'user-message-1',
              },
              {'role': 'assistant', 'content': 'Model response'},
            ],
            onEditUserMessage: (message, text) async {
              editedText = text;
              return true;
            },
          ),
        ),
      ),
    );

    expect(find.byTooltip('کپی'), findsNWidgets(2));
    expect(find.byTooltip('ویرایش'), findsOneWidget);
    expect(find.text('کپی'), findsNothing);
    expect(find.text('ویرایش'), findsNothing);

    await tester.tap(find.byKey(const ValueKey<String>('conversation-message-edit')));
    await tester.pumpAndSettle();

    final editor = find.byKey(
      const ValueKey<String>('conversation-inline-edit-field'),
    );
    expect(editor, findsOneWidget);
    expect(tester.widget<TextField>(editor).controller!.text, 'Original request');

    await tester.enterText(editor, 'Updated request');
    await tester.tap(
      find.byKey(const ValueKey<String>('conversation-inline-edit-send')),
    );
    await tester.pumpAndSettle();

    expect(editedText, 'Updated request');
    expect(find.byKey(const ValueKey<String>('conversation-inline-edit-editor')), findsNothing);
  });

  testWidgets('cancels inline editing without changing the message', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [
              {
                'role': 'user',
                'content': 'Original request',
                'message_id': 'user-message-2',
              },
            ],
            onEditUserMessage: (_, _) async => true,
          ),
        ),
      ),
    );

    await tester.tap(find.byKey(const ValueKey<String>('conversation-message-edit')));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const ValueKey<String>('conversation-inline-edit-field')),
      'Unsaved change',
    );
    await tester.tap(
      find.byKey(const ValueKey<String>('conversation-inline-edit-cancel')),
    );
    await tester.pumpAndSettle();

    expect(find.text('Original request'), findsOneWidget);
    expect(find.text('Unsaved change'), findsNothing);
    expect(find.byTooltip('ویرایش'), findsOneWidget);
    expect(find.text('ویرایش'), findsNothing);
  });

  testWidgets('aligns every turn right for a Persian conversation', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [
              {'role': 'user', 'content': 'سلام، حالت چطور است؟'},
              {'role': 'assistant', 'content': 'سلام! خوب هستم، ممنونم.'},
            ],
          ),
        ),
      ),
    );

    final timeline = tester.getRect(
      find.byKey(const ValueKey<String>('conversation-timeline')),
    );
    for (var index = 0; index < 2; index++) {
      final bubble = find.byKey(
        ValueKey<String>('conversation-message-bubble-$index'),
      );
      expect(tester.getRect(bubble).center.dx, greaterThan(timeline.center.dx));
      final message = tester.widget<SelectableText>(
        find.byKey(ValueKey<String>('conversation-message-$index')),
      );
      expect(message.textDirection, TextDirection.rtl);
      expect(message.textAlign, TextAlign.start);
    }
  });

  testWidgets('aligns every turn left for an English conversation', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [
              {'role': 'user', 'content': 'Hello, how are you today?'},
              {'role': 'assistant', 'content': 'I am doing well, thank you.'},
            ],
          ),
        ),
      ),
    );

    final timeline = tester.getRect(
      find.byKey(const ValueKey<String>('conversation-timeline')),
    );
    for (var index = 0; index < 2; index++) {
      final bubble = find.byKey(
        ValueKey<String>('conversation-message-bubble-$index'),
      );
      expect(tester.getRect(bubble).center.dx, lessThan(timeline.center.dx));
      final message = tester.widget<SelectableText>(
        find.byKey(ValueKey<String>('conversation-message-$index')),
      );
      expect(message.textDirection, TextDirection.ltr);
      expect(message.textAlign, TextAlign.start);
    }
  });

  testWidgets(
    'renders a sent image outside the user text bubble',
    (tester) async {
      final imageBytes = base64Decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jXioAAAAASUVORK5CYII=',
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [
                {
                  'role': 'user',
                  'content': 'Describe this image',
                  'model_context_content':
                      'Describe this image\n[internal image attachment marker]',
                  'image_bytes': imageBytes,
                  'image_media_type': 'image/png',
                },
              ],
            ),
          ),
        ),
      );

      final image = find.byKey(
        const ValueKey<String>('conversation-image-attachment-0'),
      );
      expect(image, findsOneWidget);
      expect(tester.getSize(image), const Size(176, 176));
      expect(
        find.ancestor(
          of: image,
          matching: find.byKey(
            const ValueKey<String>('conversation-message-bubble-0'),
          ),
        ),
        findsNothing,
      );
      expect(
        find.byKey(
          const ValueKey<String>('conversation-message-bubble-0'),
        ),
        findsOneWidget,
      );
      expect(find.text('Describe this image'), findsOneWidget);
      expect(
        find.textContaining('internal image attachment marker'),
        findsNothing,
      );
      expect(find.byType(Image), findsOneWidget);
    },
  );

  testWidgets(
    'renders an image-only user turn without creating a message card',
    (tester) async {
      final imageBytes = base64Decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jXioAAAAASUVORK5CYII=',
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [
                {
                  'role': 'user',
                  'content': '',
                  'image_bytes': imageBytes,
                  'image_media_type': 'image/png',
                },
              ],
            ),
          ),
        ),
      );

      expect(
        find.byKey(
          const ValueKey<String>('conversation-image-attachment-0'),
        ),
        findsOneWidget,
      );
      expect(
        find.byKey(
          const ValueKey<String>('conversation-message-bubble-0'),
        ),
        findsNothing,
      );
      expect(find.byType(Image), findsOneWidget);
    },
  );

  testWidgets(
    'renders generated images without a message frame or save instruction and reveals Save on hover',
    (tester) async {
      const assetId = 'ast_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
      final imageBytes = base64Decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADUlEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC',
      );
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              conversationId: 'conversation-1',
              messages: [
                {
                  'role': 'assistant',
                  'content': 'Image generated. Save it to keep it in your local image library.\n\n[MYAGENT_IMAGE_ASSET:$assetId]',
                  'image_asset_id': assetId,
                  'image_bytes': imageBytes,
                  'request_id': 'request-1',
                },
              ],
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(
        find.byKey(
          const ValueKey<String>('conversation-generated-image-card-$assetId'),
        ),
        findsOneWidget,
      );
      final image = find.byKey(
        const ValueKey<String>('conversation-generated-image-$assetId'),
      );
      expect(image, findsOneWidget);
      expect(
        find.byKey(
          const ValueKey<String>('conversation-message-bubble-0'),
        ),
        findsNothing,
      );
      expect(find.textContaining('Image generated.'), findsNothing);
      expect(find.textContaining('Save it to keep it'), findsNothing);
      expect(find.textContaining('MYAGENT_IMAGE_ASSET'), findsNothing);
      expect(find.byType(Image), findsOneWidget);

      final saveButton = find.byKey(
        const ValueKey<String>('save-generated-image-$assetId'),
      );
      expect(saveButton, findsOneWidget);
      final opacityFinder = find.ancestor(
        of: saveButton,
        matching: find.byType(AnimatedOpacity),
      );
      expect(tester.widget<AnimatedOpacity>(opacityFinder).opacity, 0);
      final mouse = await tester.createGesture(
        kind: PointerDeviceKind.mouse,
      );
      await mouse.addPointer(location: tester.getCenter(image));
      await mouse.moveTo(tester.getCenter(image));
      await tester.pumpAndSettle();
      expect(tester.widget<AnimatedOpacity>(opacityFinder).opacity, 1);
    },
  );

  testWidgets('renders every generated image marker in the same assistant turn', (tester) async {
    const firstAssetId = 'ast_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
    const secondAssetId = 'ast_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
    final imageBytes = base64Decode(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADUlEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC',
    );
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            conversationId: 'conversation-1',
            messages: [
              {
                'role': 'assistant',
                'content': 'Here are the images.\n\n'
                    '[MYAGENT_IMAGE_ASSET:$firstAssetId]\n'
                    '[MYAGENT_IMAGE_ASSET:$secondAssetId]',
                'request_id': 'request-1',
                'image_bytes': imageBytes,
              },
            ],
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(
      find.byKey(
        const ValueKey<String>(
          'conversation-generated-image-card-$firstAssetId',
        ),
      ),
      findsOneWidget,
    );
    expect(
      find.byKey(
        const ValueKey<String>(
          'conversation-generated-image-card-$secondAssetId',
        ),
      ),
      findsOneWidget,
    );
    expect(find.byType(Image), findsNWidgets(2));
    expect(find.textContaining('MYAGENT_IMAGE_ASSET'), findsNothing);
  });

  testWidgets('aligns the image generation loader to RTL conversations', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: [
              {'role': 'user', 'content': 'یک تصویر سینمایی بساز'},
            ],
            isAssistantLoading: true,
            isImageGenerationLoading: true,
            imageGenerationProgressPercent: 12,
          ),
        ),
      ),
    );
    final frame = find.byKey(
      const ValueKey<String>('image-generation-loading-frame'),
    );
    final timeline = find.byKey(
      const ValueKey<String>('conversation-timeline'),
    );
    expect(frame, findsOneWidget);
    expect(
      tester.getRect(frame).right,
      closeTo(tester.getRect(timeline).right - 27, 0.5),
    );
  });

  testWidgets(
    'shows a transparent neon wave while image generation is running and replaces it with the result',
    (tester) async {
      const requestId = 'local-image-request-1';
      const assetId = 'ast_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
      final imageBytes = base64Decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADUlEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC',
      );

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [
                {'role': 'user', 'content': 'Create a cinematic image', 'request_id': requestId},
              ],
              isAssistantLoading: true,
              isImageGenerationLoading: true,
              imageGenerationRequestId: requestId,
              imageGenerationProgress: 'Generating a new image locally…',
              imageGenerationProgressPercent: 41,
            ),
          ),
        ),
      );

      final frame = find.byKey(
        const ValueKey<String>('image-generation-loading-frame'),
      );
      expect(frame, findsOneWidget);
      expect(tester.getSize(frame), const Size(380, 380));
      final neonBorder = tester.widget<DecoratedBox>(
        find.byKey(
          const ValueKey<String>('image-generation-neon-frame-border'),
        ),
      );
      final borderDecoration = neonBorder.decoration as BoxDecoration;
      expect(borderDecoration.borderRadius, BorderRadius.circular(14));
      expect(borderDecoration.border, isA<Border>());
      expect(
        (borderDecoration.border! as Border).top.color,
        MyAgentTokens.primaryBright.withValues(alpha: 0.86),
      );
      final timeline = find.byKey(
        const ValueKey<String>('conversation-timeline'),
      );
      expect(
        tester.getRect(frame).left,
        closeTo(tester.getRect(timeline).left + 13, 0.5),
      );
      final initialPainter = tester.widget<CustomPaint>(
        find.byKey(
          const ValueKey<String>('image-generation-dot-matrix'),
        ),
      ).painter;
      await tester.pump(const Duration(seconds: 9));
      final animatedPainter = tester.widget<CustomPaint>(
        find.byKey(
          const ValueKey<String>('image-generation-dot-matrix'),
        ),
      ).painter;
      expect(animatedPainter, isNot(same(initialPainter)));
      expect(find.text('Sketching it out'), findsNothing);
      expect(find.text('41%'), findsOneWidget);
      expect(
        find.descendant(
          of: frame,
          matching: find.byWidgetPredicate(
            (widget) => widget is ColoredBox && widget.color == Colors.black,
          ),
        ),
        findsNothing,
      );
      expect(find.text('Crafting your image'), findsNothing);
      expect(find.text('LOCAL GENERATION'), findsNothing);
      expect(find.text('Generating a new image locally…'), findsNothing);
      expect(
        find.byKey(
          const ValueKey<String>('image-generation-dot-matrix'),
        ),
        findsOneWidget,
      );
      await tester.pump(const Duration(milliseconds: 250));

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [
                {
                  'role': 'user',
                  'content': 'Create a cinematic image',
                  'request_id': requestId,
                },
                {
                  'role': 'assistant',
                  'content': '',
                  'image_asset_id': assetId,
                  'image_bytes': imageBytes,
                  'request_id': requestId,
                },
              ],
              isAssistantLoading: true,
              isImageGenerationLoading: true,
              imageGenerationRequestId: requestId,
            ),
          ),
        ),
      );
      await tester.pump(const Duration(milliseconds: 500));
      await tester.pumpAndSettle();

      expect(frame, findsNothing);
      final generatedImage = find.byKey(
        const ValueKey<String>('conversation-generated-image-$assetId'),
      );
      expect(generatedImage, findsOneWidget);
      final generatedFrame = find.byKey(
        const ValueKey<String>(
          'conversation-generated-image-frame-$assetId',
        ),
      );
      expect(tester.getSize(generatedFrame), const Size(380, 380));
      expect(
        tester.getRect(generatedFrame).left,
        closeTo(tester.getRect(timeline).left + 13, 0.5),
      );
    },
  );

  testWidgets('shows loading and retryable error states', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(messages: [], isLoading: true),
        ),
      ),
    );

    expect(find.byType(CircularProgressIndicator), findsOneWidget);

    var retried = false;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [],
            error: 'Could not load this conversation. Try again.',
            onRetry: () {
              retried = true;
            },
          ),
        ),
      ),
    );

    expect(
      find.text('Could not load this conversation. Try again.'),
      findsOneWidget,
    );
    await tester.tap(find.text('Retry'));
    expect(retried, isTrue);
  });

  testWidgets(
    'renders one approval surface for a bounded Operation containing multiple Action types',
    (tester) async {
      Map<String, dynamic>? decided;
      String? decision;
      bool? visualConsent;
      final operation = {
        'operation_id': 'oooooooooooooooooooooooooooooooo',
        'approval_id': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
        'operation_digest':
            'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
        'status': 'awaiting_user_approval',
        'expires_at': '2026-11-10T12:00:00Z',
        'envelope': {
          'intent': {
            'goal': 'Open Calculator and focus it',
            'success_conditions': [
              'application_running',
              'application_focused',
            ],
          },
          'scope': {
            'application_targets': ['Calculator'],
            'allowed_effects': ['application.launch', 'application.focus'],
            'allowed_action_types': ['LAUNCH_APPLICATION', 'FOCUS_APPLICATION'],
            'allowed_paths': [],
            'workspace_root_id': 'workspace-1',
            'max_action_count': 2,
            'deadline_seconds': 120,
          },
          'action_plan': [
            {
              'action_type': 'LAUNCH_APPLICATION',
              'target': {'kind': 'application', 'application_id': 'Calculator'},
            },
            {
              'action_type': 'FOCUS_APPLICATION',
              'target': {'kind': 'application', 'application_id': 'Calculator'},
            },
          ],
          'content_bindings': [],
          'visual_observation': {
            'local_capture_allowed': false,
            'remote_provider_disclosure_allowed': false,
          },
        },
      };
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: const [
                {'role': 'user', 'content': 'Open Calculator'},
              ],
              expand: true,
              operations: [operation],
              onOperationDecision:
                  (value, choice, consent, modelConsent, apiConsent, localOcrConsent) async {
                    decided = value;
                    decision = choice;
                    visualConsent = consent;
                  },
            ),
          ),
        ),
      );

      expect(find.text('Computer Use Operation'), findsOneWidget);
      expect(find.text('Open Calculator and focus it'), findsOneWidget);
      expect(
        find.text(
          'Ordered Action types: LAUNCH_APPLICATION, FOCUS_APPLICATION',
        ),
        findsOneWidget,
      );
      expect(
        find.text('1. LAUNCH_APPLICATION → Application Calculator'),
        findsOneWidget,
      );
      expect(find.text('Approve Operation'), findsOneWidget);
      expect(find.text('Reject Operation'), findsOneWidget);
      expect(find.text('Approve action'), findsNothing);
      expect(find.text('Execute approved action'), findsNothing);

      await tester.ensureVisible(find.text('Approve Operation'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Approve Operation'));
      await tester.pump();
      expect(decided?['operation_id'], 'oooooooooooooooooooooooooooooooo');
      expect(decision, 'approved');
      expect(visualConsent, isFalse);
    },
  );

  testWidgets(
    'blocks approval when an interactive Action lacks a visible target plan',
    (tester) async {
      final operation = {
        'operation_id': 'i' * 32,
        'approval_id': 'a' * 32,
        'operation_digest': 'b' * 64,
        'status': 'awaiting_user_approval',
        'envelope': {
          'intent': {
            'goal': 'Toggle the approved checkbox',
            'success_conditions': ['checkbox_state_toggled'],
          },
          'scope': {
            'application_targets': ['com.example.editor'],
            'allowed_effects': ['ui.checkbox.toggle'],
            'allowed_action_types': ['CLICK'],
            'allowed_paths': [],
            'workspace_root_id': 'workspace-1',
            'max_action_count': 1,
            'deadline_seconds': 60,
          },
          'content_bindings': [],
          'visual_observation': {
            'local_capture_allowed': false,
            'remote_provider_disclosure_allowed': false,
          },
        },
      };
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: const [],
              operations: [operation],
              onOperationDecision: (_, _, _, _, _, _) async {},
            ),
          ),
        ),
      );

      expect(find.text('Target plan unavailable.'), findsOneWidget);
      final approve = tester.widget<FilledButton>(
        find.widgetWithText(FilledButton, 'Approve Operation'),
      );
      expect(approve.onPressed, isNull);
    },
  );

  testWidgets(
    'blocks Operation approval while bound text is not fully reviewable',
    (tester) async {
      var decided = false;
      final operation = {
        'operation_id': 't' * 32,
        'approval_id': 'a' * 32,
        'operation_digest': 'b' * 64,
        'status': 'awaiting_user_approval',
        'envelope': {
          'intent': {
            'goal': 'Enter approved text',
            'success_conditions': ['text_entered'],
          },
          'scope': {
            'application_targets': ['com.example.editor'],
            'allowed_effects': ['ui.type_text'],
            'allowed_action_types': ['TYPE_TEXT'],
            'allowed_paths': [],
            'workspace_root_id': 'workspace-1',
            'max_action_count': 1,
            'deadline_seconds': 60,
          },
          'content_bindings': [
            {
              'content_id': 'payload-reference',
              'media_type': 'text/plain',
              'byte_length': 12,
              'binding_mode': 'exact',
            },
          ],
          'visual_observation': {
            'local_capture_allowed': false,
            'remote_provider_disclosure_allowed': false,
          },
        },
      };
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: const [],
              operations: [operation],
              onOperationDecision: (_, _, _, _, _, _) async {
                decided = true;
              },
            ),
          ),
        ),
      );

      expect(find.textContaining('approval remains disabled'), findsOneWidget);
      final approve = tester.widget<FilledButton>(
        find.widgetWithText(FilledButton, 'Approve Operation'),
      );
      expect(approve.onPressed, isNull);
      expect(find.text('Reject Operation'), findsOneWidget);
      expect(find.text('Exact text to be entered'), findsOneWidget);
      expect(
        find.textContaining('Operation identity is unavailable'),
        findsOneWidget,
      );
      expect(decided, isFalse);
    },
  );

  testWidgets('offers continuation after approval without per-Action controls', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: [],
            operations: [
              {
                'operation_id': 'dddddddddddddddddddddddddddddddd',
                'approval_id': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                'operation_digest':
                    'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
                'request_id': 'request-076-widget',
                'conversation_id': 'cccccccccccccccccccccccccccccccc',
                'status': 'approved',
                'action_ledger': [],
                'envelope': {
                  'schema_version': '1.0',
                  'operation_id': 'dddddddddddddddddddddddddddddddd',
                  'request_id': 'request-076-widget',
                  'conversation_id': 'cccccccccccccccccccccccccccccccc',
                  'intent': {
                    'goal': 'Launch Calculator',
                    'success_conditions': ['application_running'],
                  },
                  'scope': {
                    'application_targets': ['Calculator'],
                    'allowed_effects': ['application.launch'],
                    'allowed_action_types': ['LAUNCH_APPLICATION'],
                    'allowed_paths': [],
                    'workspace_root_id': 'workspace-1',
                    'max_action_count': 1,
                    'deadline_seconds': 120,
                  },
                  'content_bindings': [],
                  'visual_observation': {
                    'local_capture_allowed': false,
                    'remote_provider_disclosure_allowed': false,
                  },
                },
              },
            ],
          ),
        ),
      ),
    );

    expect(find.text('Approved — ready to continue'), findsOneWidget);
    expect(find.text('Approve Operation'), findsNothing);
    expect(find.text('Reject Operation'), findsNothing);
    expect(find.text('Continue Operation'), findsOneWidget);
  });

  testWidgets(
    'does not offer continuation while an Action outcome is unresolved',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [],
              operations: [
                {
                  'operation_id': 'dddddddddddddddddddddddddddddddd',
                  'approval_id': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                  'operation_digest':
                      'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
                  'request_id': 'request-076-widget',
                  'conversation_id': 'cccccccccccccccccccccccccccccccc',
                  'status': 'executing',
                  'action_ledger': [
                    {
                      'sequence': 1,
                      'action_type': 'LAUNCH_APPLICATION',
                      'status': 'admitted',
                    },
                  ],
                  'envelope': {
                    'schema_version': '1.0',
                    'operation_id': 'dddddddddddddddddddddddddddddddd',
                    'request_id': 'request-076-widget',
                    'conversation_id': 'cccccccccccccccccccccccccccccccc',
                    'intent': {
                      'goal': 'Launch Calculator',
                      'success_conditions': ['application_running'],
                    },
                    'scope': {
                      'application_targets': ['Calculator'],
                      'allowed_effects': ['application.launch'],
                      'allowed_action_types': ['LAUNCH_APPLICATION'],
                      'allowed_paths': [],
                      'workspace_root_id': 'workspace-1',
                      'max_action_count': 1,
                      'deadline_seconds': 120,
                    },
                    'content_bindings': [],
                    'visual_observation': {
                      'local_capture_allowed': false,
                      'remote_provider_disclosure_allowed': false,
                    },
                  },
                },
              ],
            ),
          ),
        ),
      );

      expect(find.text('Continue Operation'), findsNothing);
      expect(find.textContaining('outcome is unresolved'), findsOneWidget);
      expect(
        find.textContaining('Action 1: LAUNCH_APPLICATION · admitted'),
        findsOneWidget,
      );
    },
  );

  testWidgets(
    'renders each pending Computer Use proposal with an independent approval callback',
    (tester) async {
      String? decidedProposal;
      String? decision;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: const [
                {'role': 'user', 'content': 'Click the button'},
              ],
              expand: true,
              proposals: const [
                {
                  'proposal_id': 'proposal-1',
                  'status': 'pending_approval',
                  'action': 'click',
                  'parameters': {'x': 12, 'y': 34},
                },
                {
                  'proposal_id': 'proposal-2',
                  'status': 'pending_approval',
                  'action': 'type_text',
                  'parameters': {'text': 'hello'},
                },
              ],
              onProposalDecision: (proposal, value) async {
                decidedProposal = proposal['proposal_id'] as String;
                decision = value;
              },
            ),
          ),
        ),
      );

      expect(find.text('Computer Use action proposal'), findsNWidgets(2));
      expect(
        find.text(
          'Approval records your decision only. Execution requires a separate explicit action.',
        ),
        findsNWidgets(2),
      );
      expect(find.text('click'), findsOneWidget);
      expect(find.text('type_text'), findsOneWidget);

      await tester.tap(
        find.widgetWithText(FilledButton, 'Approve action').first,
      );
      await tester.pump();
      expect(decidedProposal, 'proposal-1');
      expect(decision, 'approved');
    },
  );

  testWidgets('does not show decision controls after a proposal is decided', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: [],
            proposals: [
              {
                'proposal_id': 'proposal-done',
                'status': 'rejected',
                'action': 'click',
                'parameters': {'x': 1, 'y': 2},
              },
            ],
          ),
        ),
      ),
    );

    expect(find.text('rejected'), findsOneWidget);
    expect(find.text('Approve action'), findsNothing);
    expect(find.text('Reject'), findsNothing);
  });

  testWidgets(
    'shows Execute only for an approved proposal and reports backend-disabled execution',
    (tester) async {
      Map<String, dynamic>? executed;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: const [],
              expand: true,
              proposals: const [
                {
                  'proposal_id': 'proposal-approved',
                  'status': 'approved',
                  'digest':
                      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                  'action': 'click',
                  'parameters': {'x': 1, 'y': 2},
                },
              ],
              onProposalExecute: (proposal) async {
                executed = proposal;
              },
            ),
          ),
        ),
      );
      expect(find.text('Execute approved action'), findsOneWidget);
      await tester.tap(find.text('Execute approved action'));
      await tester.pump();
      expect(executed?['proposal_id'], 'proposal-approved');

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [],
              proposals: [
                {
                  'proposal_id': 'proposal-approved',
                  'status': 'approved',
                  'action': 'click',
                  'parameters': {'x': 1, 'y': 2},
                },
              ],
              executionStates: {
                'proposal-approved': {
                  'status': 'disabled',
                  'execution_enabled': false,
                },
              },
            ),
          ),
        ),
      );
      expect(find.text('Execution disabled by backend'), findsOneWidget);
      expect(find.text('Execute approved action'), findsNothing);
    },
  );

  testWidgets('does not offer retry for unknown execution outcomes', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: [],
            proposals: [
              {
                'proposal_id': 'proposal-unknown',
                'status': 'approved',
                'action': 'click',
                'parameters': {'x': 1, 'y': 2},
              },
            ],
            executionStates: {
              'proposal-unknown': {
                'status': 'unknown',
                'result_code': 'worker_interrupted',
              },
            },
          ),
        ),
      ),
    );
    expect(
      find.text('Execution outcome unknown — do not retry'),
      findsOneWidget,
    );
    expect(find.text('Execute approved action'), findsNothing);
    expect(find.textContaining('Do not submit it again.'), findsOneWidget);
  });

  testWidgets(
    'offers cancellation only for an executing proposal and reports unknown outcome',
    (tester) async {
      Map<String, dynamic>? cancelled;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: const [],
              proposals: const [
                {
                  'proposal_id': 'proposal-running',
                  'status': 'approved',
                  'action': 'click',
                  'parameters': {},
                },
              ],
              executionStates: const {
                'proposal-running': {'status': 'executing'},
              },
              onProposalCancel: (proposal) async {
                cancelled = proposal;
              },
              onProposalRefresh: (_) async {},
            ),
          ),
        ),
      );
      expect(find.text('Cancel action'), findsOneWidget);
      await tester.tap(find.text('Cancel action'));
      await tester.pump();
      expect(cancelled?['proposal_id'], 'proposal-running');

      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [],
              proposals: [
                {
                  'proposal_id': 'proposal-running',
                  'status': 'approved',
                  'action': 'click',
                  'parameters': {},
                },
              ],
              executionStates: {
                'proposal-running': {
                  'status': 'cancellation_confirmed',
                  'outcome': 'unknown',
                },
              },
            ),
          ),
        ),
      );
      expect(
        find.text('Cancellation confirmed — outcome unknown'),
        findsOneWidget,
      );
      expect(
        find.textContaining(
          'does not prove that an OS side effect was rolled back',
        ),
        findsOneWidget,
      );
      expect(find.text('Cancel action'), findsNothing);
    },
  );

  testWidgets(
    'renders text observations without decoding legacy image payloads',
    (tester) async {
      await tester.pumpWidget(
        const MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: [],
              proposals: [
                {
                  'proposal_id': 'proposal-text-observation',
                  'status': 'succeeded',
                  'action': 'observe_ui_text',
                  'parameters': {},
                },
              ],
              executionStates: {
                'proposal-text-observation': {
                  'status': 'succeeded',
                  'result_data': {
                    'text': 'Settings window is open',
                    'mime_type': 'image/png',
                    'image_base64': 'bm90LWEtcG5n',
                  },
                },
              },
            ),
          ),
        ),
      );

      expect(find.text('text: Settings window is open'), findsOneWidget);
      expect(find.textContaining('image_base64'), findsNothing);
      expect(find.textContaining('image/png'), findsNothing);
      expect(find.byType(Image), findsNothing);
      expect(find.text('Screen observation'), findsNothing);
    },
  );

  testWidgets(
    'Visual Capture consent is separate, default-off, and explicitly included in approval',
    (tester) async {
      bool? granted;
      bool? modelGranted;
      bool? localOcrGranted;
      String? decision;
      final operation = {
        'operation_id': 'v' * 32,
        'approval_id': 'a' * 32,
        'operation_digest': 'b' * 64,
        'provider_id': 'provider-local',
        'status': 'awaiting_user_approval',
        'envelope': {
          'intent': {
            'goal': 'Open and inspect Editor',
            'success_conditions': ['application_focused'],
          },
          'scope': {
            'application_targets': ['com.example.editor'],
            'allowed_effects': ['application.focus'],
            'allowed_action_types': ['FOCUS_APPLICATION'],
            'allowed_paths': [],
            'workspace_root_id': 'workspace-1',
            'max_action_count': 1,
            'deadline_seconds': 120,
          },
          'content_bindings': [],
          'visual_observation': {
            'local_capture_allowed': true,
            'remote_provider_disclosure_allowed': false,
          },
        },
      };
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              messages: const [],
              operations: [operation],
              localOllamaProviderIds: const {'provider-local'},
              onOperationDecision:
                  (value, choice, consent, modelConsent, apiConsent, localOcrConsent) async {
                    decision = choice;
                    granted = consent;
                    modelGranted = modelConsent;
                    localOcrGranted = localOcrConsent;
                  },
            ),
          ),
        ),
      );
      final checkbox = tester.widget<CheckboxListTile>(
        find.byType(CheckboxListTile),
      );
      expect(checkbox.value, isFalse);
      final consentFinder = find.byKey(
        const ValueKey<String>(
          'visual-capture-consent-'
          'vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv',
        ),
      );
      await tester.ensureVisible(consentFinder);
      await tester.pumpAndSettle();
      await tester.tap(consentFinder);
      await tester.pump();
      final modelConsentFinder = find.byKey(
        const ValueKey<String>(
          'visual-model-processing-consent-'
          'vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv',
        ),
      );
      await tester.ensureVisible(modelConsentFinder);
      await tester.pumpAndSettle();
      await tester.tap(modelConsentFinder);
      await tester.pump();
      final localOcrConsentFinder = find.byKey(
        const ValueKey<String>(
          'visual-local-ocr-consent-'
          'vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv',
        ),
      );
      expect(localOcrConsentFinder, findsOneWidget);
      await tester.ensureVisible(localOcrConsentFinder);
      await tester.pumpAndSettle();
      await tester.tap(localOcrConsentFinder);
      await tester.pump();
      await tester.ensureVisible(find.text('Approve Operation'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Approve Operation'));
      await tester.pump();
      expect(decision, 'approved');
      expect(granted, isTrue);
      expect(modelGranted, isTrue);
      expect(localOcrGranted, isTrue);
    },
  );

  testWidgets('API image processing requires its separate explicit consent', (
    tester,
  ) async {
    bool? captureGranted;
    bool? apiGranted;
    final operation = {
      'operation_id': 'p' * 32,
      'approval_id': 'a' * 32,
      'operation_digest': 'b' * 64,
      'provider_id': 'provider-api',
      'model_id': 'gpt-4o-mini',
      'status': 'awaiting_user_approval',
      'envelope': {
        'intent': {
          'goal': 'Open Calculator',
          'success_conditions': ['application_running'],
        },
        'scope': {
          'application_targets': ['Calculator'],
          'allowed_effects': ['application.launch'],
          'allowed_action_types': ['LAUNCH_APPLICATION'],
          'allowed_paths': [],
          'workspace_root_id': 'workspace-1',
          'max_action_count': 1,
          'deadline_seconds': 120,
        },
        'action_plan': [
          {
            'action_type': 'LAUNCH_APPLICATION',
            'target': {'kind': 'application', 'application_id': 'Calculator'},
          },
        ],
        'content_bindings': [],
        'visual_observation': {
          'local_capture_allowed': true,
          'remote_provider_disclosure_allowed': false,
        },
      },
    };
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [],
            operations: [operation],
            apiVisionProviderModels: const {'provider-api::gpt-4o-mini'},
            onOperationDecision: (_, choice, capture, _, api, _) async {
              if (choice == 'approved') {
                captureGranted = capture;
                apiGranted = api;
              }
            },
          ),
        ),
      ),
    );
    final captureConsent = find.byKey(
      const ValueKey<String>(
        'visual-capture-consent-'
        'pppppppppppppppppppppppppppppppp',
      ),
    );
    await tester.ensureVisible(captureConsent);
    await tester.pumpAndSettle();
    await tester.tap(captureConsent);
    await tester.pump();

    final apiConsent = find.byKey(
      const ValueKey<String>(
        'visual-api-processing-consent-'
        'pppppppppppppppppppppppppppppppp',
      ),
    );
    expect(apiConsent, findsOneWidget);
    await tester.ensureVisible(apiConsent);
    await tester.pumpAndSettle();
    await tester.tap(apiConsent);
    await tester.pump();
    await tester.ensureVisible(find.text('Approve Operation'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Approve Operation'));
    await tester.pump();

    expect(captureGranted, isTrue);
    expect(apiGranted, isTrue);
  });
  testWidgets(
    'removes staged video directory when player is disposed before setup',
    (tester) async {
      final directoryCompleter = Completer<Directory>();
      var directoryFactoryCalls = 0;
      final temporaryDirectory = await tester.runAsync(
        () => Directory.systemTemp.createTemp('myagent-video-disposal-test-'),
      );
      expect(temporaryDirectory, isNotNull);
      final tempDirectory = temporaryDirectory!;
      var controllerFactoryCalls = 0;
      var cleanupCalls = 0;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              conversationId: 'conversation-1',
              videoTemporaryDirectoryFactory: () {
                directoryFactoryCalls++;
                return directoryCompleter.future;
              },
              videoTemporaryDirectoryCleanup: (directory) async {
                cleanupCalls++;
                directory.deleteSync(recursive: true);
              },
              videoControllerFactory: (_) {
                controllerFactoryCalls++;
                throw StateError('Controller must not be created after dispose.');
              },
              messages: [
                {
                  'role': 'assistant',
                  'content': '',
                  'video_asset_id': 'vid_00000000000000000000000000000003',
                  'video_bytes': List<int>.filled(24, 0),
                  'video_metadata': {
                    'extension': '.mp4',
                    'media_type': 'video/mp4',
                  },
                },
              ],
            ),
          ),
        ),
      );
      await tester.pump();
      expect(directoryFactoryCalls, 1);
      await tester.pumpWidget(const SizedBox.shrink());

      directoryCompleter.complete(tempDirectory);
      // Flush the continuation waiting on the injected directory. The
      // injected cleanup performs synchronous filesystem deletion so this
      // assertion is deterministic under the widget test's fake-async zone.
      await tester.pump();

      expect(controllerFactoryCalls, 0);
      expect(cleanupCalls, 1);
      expect(tempDirectory.existsSync(), isFalse);
    },
  );

  testWidgets(
    'keeps Save / Open available and cleans staging when inline controller setup fails',
    (tester) async {
      final createdDirectory = await tester.runAsync(
        () => Directory.systemTemp.createTemp('myagent-video-fallback-test-'),
      );
      expect(createdDirectory, isNotNull);
      final temporaryDirectory = createdDirectory!;
      var controllerFactoryCalls = 0;
      var cleanupCalls = 0;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              conversationId: 'conversation-video-fallback',
              videoTemporaryDirectoryFactory: () async => temporaryDirectory,
              videoTemporaryDirectoryCleanup: (directory) async {
                cleanupCalls++;
                directory.deleteSync(recursive: true);
              },
              videoFileWriter: (file, bytes) async {
                file.writeAsBytesSync(bytes);
              },
              videoControllerFactory: (_) {
                controllerFactoryCalls++;
                throw StateError('native video codec unavailable');
              },
              messages: [
                {
                  'role': 'assistant',
                  'content': '',
                  'video_asset_id': 'vid_00000000000000000000000000000004',
                  'video_bytes': List<int>.filled(24, 0),
                  'video_metadata': {
                    'extension': '.mp4',
                    'media_type': 'video/mp4',
                  },
                },
              ],
            ),
          ),
        ),
      );

      // Use the injected synchronous file writer to keep filesystem IO out
      // of the widget test's fake-async zone. The timeline contains continuous
      // animations, so pump bounded frames rather than calling pumpAndSettle.
      await tester.pump();
      await tester.pump();

      expect(controllerFactoryCalls, 1);
      expect(
        find.byKey(const ValueKey('conversation-video-inline-unavailable')),
        findsOneWidget,
      );
      expect(find.text('Save / Open video'), findsOneWidget);
      expect(cleanupCalls, 1);
      expect(temporaryDirectory.existsSync(), isFalse);
    },
  );

  testWidgets(
    'falls back when the native video controller reports initialization error',
    (tester) async {
      final createdDirectory = await tester.runAsync(
        () => Directory.systemTemp.createTemp(
          'myagent-video-initialize-error-test-',
        ),
      );
      expect(createdDirectory, isNotNull);
      final temporaryDirectory = createdDirectory!;
      late _ErrorConversationVideoController controller;
      var cleanupCalls = 0;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              conversationId: 'conversation-video-initialize-error',
              videoTemporaryDirectoryFactory: () async => temporaryDirectory,
              videoTemporaryDirectoryCleanup: (directory) async {
                cleanupCalls++;
                directory.deleteSync(recursive: true);
              },
              videoFileWriter: (file, bytes) async {
                file.writeAsBytesSync(bytes);
              },
              videoControllerFactory: (_) {
                controller = _ErrorConversationVideoController(
                  duration: const Duration(seconds: 2),
                );
                return controller;
              },
              messages: [
                {
                  'role': 'assistant',
                  'content': '',
                  'video_asset_id': 'vid_00000000000000000000000000000006',
                  'video_bytes': List<int>.filled(24, 0),
                  'video_metadata': {
                    'extension': '.mp4',
                    'media_type': 'video/mp4',
                  },
                },
              ],
            ),
          ),
        ),
      );

      await tester.pump();
      await tester.pump();

      expect(
        find.byKey(const ValueKey('conversation-video-inline-unavailable')),
        findsOneWidget,
      );
      expect(find.text('Save / Open video'), findsOneWidget);
      expect(controller.disposeCalls, 1);
      expect(cleanupCalls, 1);
      expect(temporaryDirectory.existsSync(), isFalse);
    },
  );

  testWidgets(
    'plays, pauses, and seeks an inline conversation video',
    (tester) async {
      final directory = await tester.runAsync(
        () => Directory.systemTemp.createTemp('myagent-video-controls-test-'),
      );
      expect(directory, isNotNull);
      final temporaryDirectory = directory!;
      late _FakeConversationVideoController controller;

      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: ConversationTimeline(
              conversationId: 'conversation-video-controls',
              videoTemporaryDirectoryFactory: () async => temporaryDirectory,
              videoTemporaryDirectoryCleanup: (value) async {
                if (value.existsSync()) value.deleteSync(recursive: true);
              },
              videoFileWriter: (file, bytes) async {
                file.writeAsBytesSync(bytes);
              },
              videoControllerFactory: (_) {
                controller = _FakeConversationVideoController(
                  duration: const Duration(seconds: 10),
                );
                return controller;
              },
              messages: [
                {
                  'role': 'assistant',
                  'content': '',
                  'video_asset_id': 'vid_00000000000000000000000000000005',
                  'video_bytes': List<int>.filled(24, 0),
                  'video_metadata': {
                    'extension': '.mp4',
                    'media_type': 'video/mp4',
                  },
                },
              ],
            ),
          ),
        ),
      );
      await tester.pump();
      await tester.pump();

      expect(find.byKey(const ValueKey('conversation-video-play-pause')), findsOneWidget);
      expect(find.byTooltip('Play video'), findsOneWidget);
      expect(find.text('00:00 / 00:10'), findsOneWidget);

      final playButton = tester.widget<IconButton>(
        find.byKey(const ValueKey<String>('conversation-video-play-pause')),
      );
      expect(playButton.onPressed, isNotNull);
      playButton.onPressed!.call();
      await tester.pump();
      expect(controller.playCalls, 1);
      expect(find.byTooltip('Pause video'), findsOneWidget);

      final pauseButton = tester.widget<IconButton>(
        find.byKey(const ValueKey<String>('conversation-video-play-pause')),
      );
      expect(pauseButton.onPressed, isNotNull);
      pauseButton.onPressed!.call();
      await tester.pump();
      expect(controller.pauseCalls, 1);
      expect(find.byTooltip('Play video'), findsOneWidget);

      final seekSlider = tester.widget<Slider>(
        find.byKey(const ValueKey<String>('conversation-video-seek')),
      );
      expect(seekSlider.onChanged, isNotNull);
      seekSlider.onChanged!.call(7500);
      await tester.pump();
      expect(controller.seekCalls, [const Duration(milliseconds: 7500)]);
      expect(find.text('00:07 / 00:10'), findsOneWidget);

      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
      expect(controller.disposeCalls, 1);
      expect(temporaryDirectory.existsSync(), isFalse);
    },
  );

  testWidgets('formats inline video duration beyond one hour', (tester) async {
    final directory = await tester.runAsync(
      () => Directory.systemTemp.createTemp('myagent-video-duration-test-'),
    );
    expect(directory, isNotNull);
    final temporaryDirectory = directory!;
    late _FakeConversationVideoController controller;

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            conversationId: 'conversation-video-duration',
            videoTemporaryDirectoryFactory: () async => temporaryDirectory,
            videoTemporaryDirectoryCleanup: (value) async {
              if (value.existsSync()) value.deleteSync(recursive: true);
            },
            videoFileWriter: (file, bytes) async {
              file.writeAsBytesSync(bytes);
            },
            videoControllerFactory: (_) {
              controller = _FakeConversationVideoController(
                duration: const Duration(hours: 1, seconds: 1),
              );
              return controller;
            },
            messages: [
              {
                'role': 'assistant',
                'content': '',
                'video_asset_id': 'vid_00000000000000000000000000000006',
                'video_bytes': List<int>.filled(24, 0),
                'video_metadata': {
                  'extension': '.mp4',
                  'media_type': 'video/mp4',
                },
              },
            ],
          ),
        ),
      ),
    );
    await tester.pump();
    await tester.pump();

    expect(find.text('00:00 / 01:00:01'), findsOneWidget);

    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pump();
    expect(controller.disposeCalls, 1);
    expect(temporaryDirectory.existsSync(), isFalse);
  });

}

class _ErrorConversationVideoController
    extends _FakeConversationVideoController {
  _ErrorConversationVideoController({required super.duration});

  @override
  Future<void> initialize() async {
    value = value.copyWith(
      errorDescription: 'native decoder initialization failed',
    );
  }
}

class _FakeConversationVideoController extends VideoPlayerController {
  _FakeConversationVideoController({required Duration duration})
    : super.file(File('fake-conversation-video.mp4')) {
    value = value.copyWith(duration: duration, isInitialized: true);
  }

  int playCalls = 0;
  int pauseCalls = 0;
  int disposeCalls = 0;
  final List<Duration> seekCalls = [];

  @override
  Future<void> initialize() async {}

  @override
  Future<void> play() async {
    playCalls++;
    value = value.copyWith(isPlaying: true);
  }

  @override
  Future<void> pause() async {
    pauseCalls++;
    value = value.copyWith(isPlaying: false);
  }

  @override
  Future<void> seekTo(Duration position) async {
    seekCalls.add(position);
    value = value.copyWith(position: position);
  }

  @override
  Future<void> dispose() async {
    disposeCalls++;
    super.dispose();
  }
}

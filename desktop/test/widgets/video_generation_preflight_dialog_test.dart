import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/widgets/video_generation_preflight_dialog.dart';

void main() {
  Map<String, dynamic> testCapabilities() {
    final presets = <String, dynamic>{
      for (final preset in ['320p', '480p', '540p', '720p'])
        preset: {
          for (final ratio in ['16:9', '9:16', '1:1', '4:3', '3:2'])
            ratio: {
              'supported': true,
              'native_width': 480,
              'native_height': 864,
              'native_aspect_ratio': '5:9',
            },
        },
    };
    presets['1080p'] = {
      '1:1': {
        'supported': true,
        'native_width': 1088,
        'native_height': 1088,
        'native_aspect_ratio': '1:1',
      },
      '16:9': {
        'supported': false,
        'native_width': 1248,
        'native_height': 704,
        'native_aspect_ratio': '39:22',
      },
    };
    return {'profile_version': 1, 'resolution_presets': presets};
  }

  Future<Map<String, dynamic>? Function()> mountPanel(
    WidgetTester tester, {
    required String modelLabel,
    required String prompt,
    Map<String, dynamic>? capabilities,
  }) async {
    Map<String, dynamic>? result;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: VideoGenerationPreflightPanel(
                modelLabel: modelLabel,
                prompt: prompt,
                capabilities: capabilities ?? testCapabilities(),
                onConfirm: (value) => result = value,
                onCancel: () => result = null,
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    return () => result;
  }

  testWidgets('CogVideoX preflight exposes only the fixed T2V profile', (tester) async {
    final result = await mountPanel(
      tester,
      modelLabel: 'CogVideoX model package',
      prompt: 'A cinematic mountain lake',
      capabilities: {
        'driver_preflight': <String, dynamic>{
          'title': 'CogVideoX T2V',
          'mode': 'text_to_video',
          'summary': 'Prompt-only T2V · Linux x86_64 CUDA · MP4.',
          'parameters': [
            {'name': 'num_frames', 'label': 'Frame count', 'type': 'integer', 'default': 49, 'minimum': 9, 'maximum': 49, 'step': 4},
            {'name': 'num_inference_steps', 'label': 'Inference steps', 'type': 'integer', 'default': 25, 'minimum': 1, 'maximum': 50, 'step': 1},
            {'name': 'guidance_scale', 'label': 'Guidance scale', 'type': 'number', 'default': 6.0, 'minimum': 1.0, 'maximum': 10.0, 'step': 0.1},
            {'name': 'fps', 'label': 'FPS', 'type': 'integer', 'default': 8, 'minimum': 1, 'maximum': 16, 'step': 1},
            {'name': 'seed', 'label': 'Seed', 'type': 'integer', 'default': 0, 'minimum': 0, 'maximum': 2147483647, 'step': 1},
          ],
        },
      },
    );
    expect(find.text('CogVideoX T2V'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-driver-preflight-summary')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-resolution-preset')), findsNothing);
    final confirm = find.byKey(const ValueKey<String>('video-generation-preflight-confirm'));
    await tester.ensureVisible(confirm);
    await tester.tap(confirm);
    expect(result(), {
      'num_frames': 49,
      'num_inference_steps': 25,
      'guidance_scale': 6.0,
      'fps': 8,
      'seed': 0,
    });
  });

  testWidgets('Driver preflight confirms a mode with no tunable parameters', (tester) async {
    final result = await mountPanel(
      tester,
      modelLabel: 'ComfyUI video model',
      prompt: 'Animate the supplied source image.',
      capabilities: {
        'driver_preflight': <String, dynamic>{
          'title': 'ComfyUI image-to-video',
          'mode': 'image_to_video',
          'summary': 'Catalog-resolved image-to-video workflow.',
          'parameters': <Map<String, dynamic>>[],
        },
      },
    );

    final confirm = find.byKey(
      const ValueKey<String>('video-generation-preflight-confirm'),
    );
    expect(tester.widget<FilledButton>(confirm).onPressed, isNotNull);
    await tester.ensureVisible(confirm);
    await tester.tap(confirm);
    expect(result(), isEmpty);
  });

  testWidgets('Driver preflight submits edited values within declared bounds', (tester) async {
    final result = await mountPanel(
      tester,
      modelLabel: 'CogVideoX model package',
      prompt: 'A cinematic mountain lake',
      capabilities: {
        'driver_preflight': <String, dynamic>{
          'title': 'CogVideoX T2V',
          'mode': 'text_to_video',
          'summary': 'Prompt-only T2V.',
          'parameters': [
            {'name': 'num_frames', 'label': 'Frame count', 'type': 'integer', 'default': 49, 'minimum': 9, 'maximum': 49, 'step': 4},
            {'name': 'guidance_scale', 'label': 'Guidance scale', 'type': 'number', 'default': 6.0, 'minimum': 1.0, 'maximum': 10.0, 'step': 0.1},
          ],
        },
      },
    );

    final framesField = find.byKey(
      const ValueKey<String>(
        'video-driver-preflight-input-CogVideoX model package-num_frames',
      ),
    );
    final guidanceField = find.byKey(
      const ValueKey<String>(
        'video-driver-preflight-input-CogVideoX model package-guidance_scale',
      ),
    );
    await tester.ensureVisible(framesField);
    await tester.enterText(framesField, '17');
    await tester.ensureVisible(guidanceField);
    await tester.enterText(guidanceField, '7.2');
    expect(
      tester.widget<TextFormField>(guidanceField).controller!.text,
      '7.2',
      reason: 'The guidance field must retain the entered text before validation.',
    );
    await tester.pump();
    final confirm = find.byKey(
      const ValueKey<String>('video-generation-preflight-confirm'),
    );
    expect(tester.widget<FilledButton>(confirm).onPressed, isNotNull);
    await tester.tap(confirm);

    expect(result(), {
      'num_frames': 17,
      'guidance_scale': 7.2,
    });
  });

  testWidgets('Driver preflight disables confirmation for out-of-range values', (tester) async {
    await mountPanel(
      tester,
      modelLabel: 'CogVideoX model package',
      prompt: 'A cinematic mountain lake',
      capabilities: {
        'driver_preflight': <String, dynamic>{
          'title': 'CogVideoX T2V',
          'mode': 'text_to_video',
          'summary': 'Prompt-only T2V.',
          'parameters': [
            {'name': 'num_frames', 'label': 'Frame count', 'type': 'integer', 'default': 49, 'minimum': 9, 'maximum': 49, 'step': 4},
          ],
        },
      },
    );

    final framesField = find.byKey(
      const ValueKey<String>(
        'video-driver-preflight-input-CogVideoX model package-num_frames',
      ),
    );
    await tester.ensureVisible(framesField);
    await tester.enterText(framesField, '53');
    expect(
      tester.widget<TextFormField>(framesField).controller!.text,
      '53',
      reason: 'The frame field must retain the out-of-range text before validation.',
    );
    await tester.pump();
    expect(
      tester.widget<FilledButton>(
        find.byKey(const ValueKey<String>('video-generation-preflight-confirm')),
      ).onPressed,
      isNull,
    );
    expect(
      find.byKey(const ValueKey<String>('video-driver-preflight-validation-error')),
      findsOneWidget,
    );
  });

  testWidgets('inline panel shows model, prompt and profile controls', (tester) async {
    await mountPanel(tester, modelLabel: 'Wan 2.2 TI2V',
        prompt: 'A cinematic shot of a mountain lake at sunrise.');
    expect(find.byKey(const ValueKey<String>('video-generation-preflight-panel')), findsOneWidget);
    expect(find.text('Wan 2.2 TI2V'), findsOneWidget);
    expect(find.text('A cinematic shot of a mountain lake at sunrise.'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-resolution-preset')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-resolution-dimensions')), findsOneWidget);
    expect(find.text('480 × 864 px · actual ratio 5:9'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-aspect-ratio')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-duration')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-detail-preset')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-resource-profile')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-preflight-confirm')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-preflight-cancel')), findsOneWidget);
    expect(find.byType(AlertDialog), findsNothing);
  });

  testWidgets('resolution options follow Backend capability for aspect ratio', (tester) async {
    await mountPanel(tester, modelLabel: 'Wan 2.2 TI2V', prompt: 'Check supported dimensions.');
    var resolutionDropdown = tester.widget<DropdownButton<String>>(
      find.descendant(
        of: find.byKey(const ValueKey<String>('video-generation-resolution-preset')),
        matching: find.byType(DropdownButton<String>),
      ),
    );
    expect(resolutionDropdown.items!.firstWhere((item) => item.value == '144p').enabled, isFalse);
    expect(resolutionDropdown.items!.firstWhere((item) => item.value == '1080p').enabled, isFalse);
    final aspectFinder = find.byKey(const ValueKey<String>('video-generation-aspect-ratio'));
    await tester.ensureVisible(aspectFinder);
    await tester.tap(aspectFinder);
    await tester.pumpAndSettle();
    await tester.tap(find.text('1:1').last);
    await tester.pumpAndSettle();
    resolutionDropdown = tester.widget<DropdownButton<String>>(
      find.descendant(
        of: find.byKey(const ValueKey<String>('video-generation-resolution-preset')),
        matching: find.byType(DropdownButton<String>),
      ),
    );
    expect(resolutionDropdown.items!.firstWhere((item) => item.value == '1080p').enabled, isTrue);
  });

  testWidgets('AVI locks MJPEG while MP4 allows H.264 and H.265 Main10', (tester) async {
    final result = await mountPanel(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'Choose a container and codec.',
    );
    final containerFinder = find.descendant(
      of: find.byKey(const ValueKey<String>('video-generation-output-container')),
      matching: find.byType(DropdownButton<String>),
    );
    await tester.ensureVisible(containerFinder);
    await tester.tap(containerFinder);
    await tester.pumpAndSettle();
    await tester.tap(find.text('AVI').last);
    await tester.pumpAndSettle();

    final codecFinder = find.descendant(
      of: find.byKey(const ValueKey<String>('video-generation-output-codec')),
      matching: find.byType(DropdownButton<String>),
    );
    var codec = tester.widget<DropdownButton<String>>(codecFinder);
    expect(codec.value, 'mjpeg');
    expect(codec.onChanged, isNull);

    await tester.tap(containerFinder);
    await tester.pumpAndSettle();
    await tester.tap(find.text('MP4').last);
    await tester.pumpAndSettle();
    codec = tester.widget<DropdownButton<String>>(codecFinder);
    expect(codec.value, 'h264');
    expect(codec.onChanged, isNotNull);

    await tester.tap(codecFinder);
    await tester.pumpAndSettle();
    await tester.tap(find.text('H.265 Main10 · 10-bit').last);
    await tester.pumpAndSettle();
    final confirmFinder = find.byKey(const ValueKey<String>('video-generation-preflight-confirm'));
    await tester.ensureVisible(confirmFinder);
    await tester.tap(confirmFinder);
    expect(result()!['output_container'], 'mp4');
    expect(result()!['output_codec'], 'h265_main10');
  });

  testWidgets('cancel stays reachable in a bounded desktop viewport', (tester) async {
    var cancelled = false;
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Center(
          child: SizedBox(
            width: 760,
            height: 560,
            child: VideoGenerationPreflightPanel(
              modelLabel: 'Wan 2.2 TI2V',
              prompt: 'Keep the original prompt.',
              capabilities: testCapabilities(),
              onConfirm: (_) {},
              onCancel: () => cancelled = true,
            ),
          ),
        ),
      ),
    ));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    final cancelFinder =
        find.byKey(const ValueKey<String>('video-generation-preflight-cancel'));
    await tester.ensureVisible(cancelFinder);
    await tester.tap(cancelFinder);
    expect(cancelled, isTrue);
    expect(find.byType(AlertDialog), findsNothing);
  });

  testWidgets('confirm stays reachable and returns a complete native profile', (tester) async {
    Map<String, dynamic>? profile;
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: Center(
          child: SizedBox(
            width: 760,
            height: 560,
            child: VideoGenerationPreflightPanel(
              modelLabel: 'Wan 2.2 TI2V',
              prompt: 'Generate this scene.',
              capabilities: testCapabilities(),
              onConfirm: (value) => profile = value,
              onCancel: () {},
            ),
          ),
        ),
      ),
    ));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    final confirmFinder =
        find.byKey(const ValueKey<String>('video-generation-preflight-confirm'));
    await tester.ensureVisible(confirmFinder);
    await tester.tap(confirmFinder);
    expect(profile, isNotNull);
    expect(profile!['profile_version'], 1);
    expect(profile!['resolution_preset'], '480p');
    expect(profile!['aspect_ratio'], '9:16');
    expect(profile!['fps'], 16);
    expect(profile!['duration_frames'], 33);
    expect(profile!['detail_preset'], 'standard');
    expect(profile!['cfg_scale'], 6.0);
    expect(profile!['seed'], 42);
    expect(profile!['negative_prompt'], '');
    expect(profile!['resource_profile'], 'balanced');
    expect(profile!['output_container'], 'mp4');
    expect(profile!['output_codec'], 'h264');
  });
}

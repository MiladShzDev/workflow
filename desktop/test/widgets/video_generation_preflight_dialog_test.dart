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
    return {
      'profile_version': 1,
      'resolution_presets': presets,
      'post_processing': {'resize': false, 'upscale': false},
    };
  }

  Future<Future<Map<String, dynamic>?> Function()> mountDialog(
    WidgetTester tester, {
    required String modelLabel,
    required String prompt,
  }) async {
    Future<Map<String, dynamic>?>? result;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Builder(
            builder: (context) => FilledButton(
              key: const ValueKey<String>('open-video-preflight'),
              onPressed: () {
                result = showDialog<Map<String, dynamic>>(
                  context: context,
                  builder: (_) => VideoGenerationPreflightDialog(
                    modelLabel: modelLabel,
                    prompt: prompt,
                    capabilities: testCapabilities(),
                  ),
                );
              },
              child: const Text('Open'),
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.byKey(const ValueKey<String>('open-video-preflight')));
    await tester.pumpAndSettle();
    return () => result!;
  }

  testWidgets('preflight shows model, prompt and profile controls', (tester) async {
    await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'A cinematic shot of a mountain lake at sunrise.',
    );

    expect(find.byKey(const ValueKey<String>('video-generation-preflight-dialog')), findsOneWidget);
    expect(find.text('Wan 2.2 TI2V'), findsOneWidget);
    final promptPreview = tester.widget<SelectableText>(
      find.descendant(
        of: find.byKey(const ValueKey<String>('video-generation-preflight-prompt')),
        matching: find.byType(SelectableText),
      ),
    );
    expect(promptPreview.data, 'A cinematic shot of a mountain lake at sunrise.');
    expect(find.byKey(const ValueKey<String>('video-generation-resolution-preset')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-resolution-dimensions')), findsOneWidget);
    expect(find.text('480 × 864 px · actual ratio 5:9'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-aspect-ratio')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-duration')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-detail-preset')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-preflight-confirm')), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('video-generation-preflight-cancel')), findsOneWidget);
  });

  testWidgets('resolution options follow Backend capability for aspect ratio', (tester) async {
    await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'Check supported dimensions.',
    );
    var resolutionField = tester.widget<DropdownButtonFormField<String>>(
      find.byKey(const ValueKey<String>('video-generation-resolution-preset')),
    );
    expect(
      resolutionField.items!.firstWhere((item) => item.value == '144p').enabled,
      isFalse,
    );
    expect(
      resolutionField.items!.firstWhere((item) => item.value == '1080p').enabled,
      isFalse,
    );

    final aspectFinder = find.byKey(const ValueKey<String>('video-generation-aspect-ratio'));
    await tester.ensureVisible(aspectFinder);
    await tester.tap(aspectFinder);
    await tester.pumpAndSettle();
    await tester.tap(find.text('1:1').last);
    await tester.pumpAndSettle();

    resolutionField = tester.widget<DropdownButtonFormField<String>>(
      find.byKey(const ValueKey<String>('video-generation-resolution-preset')),
    );
    expect(
      resolutionField.items!.firstWhere((item) => item.value == '1080p').enabled,
      isTrue,
    );
  });

  testWidgets('cancel returns no profile and does not confirm generation', (tester) async {
    final result = await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'Keep the original prompt.',
    );
    await tester.tap(find.byKey(const ValueKey<String>('video-generation-preflight-cancel')));
    await tester.pumpAndSettle();
    expect(await result(), isNull);
    expect(find.byKey(const ValueKey<String>('video-generation-preflight-dialog')), findsNothing);
  });

  testWidgets('confirm returns a complete versioned native profile', (tester) async {
    final result = await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'Generate this scene.',
    );
    await tester.tap(find.byKey(const ValueKey<String>('video-generation-preflight-confirm')));
    await tester.pumpAndSettle();
    final profile = await result();
    expect(profile, isNotNull);
    expect(profile!['profile_version'], 1);
    expect(profile['resolution_preset'], '480p');
    expect(profile['aspect_ratio'], '9:16');
    expect(profile['fps'], 16);
    expect(profile['duration_frames'], 33);
    expect(profile['detail_preset'], 'standard');
    expect(profile['cfg_scale'], 6.0);
    expect(profile['seed'], 42);
    expect(profile['negative_prompt'], '');
  });

  testWidgets('barrier dismissal is not confirmation', (tester) async {
    final result = await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'Dismiss without starting.',
    );
    await tester.tapAt(const Offset(8, 8));
    await tester.pumpAndSettle();
    expect(await result(), isNull);
  });
}

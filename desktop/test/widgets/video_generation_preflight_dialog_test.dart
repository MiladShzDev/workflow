import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/widgets/video_generation_preflight_dialog.dart';

void main() {
  Future<Future<bool?> Function()> mountDialog(
    WidgetTester tester, {
    required String modelLabel,
    required String prompt,
  }) async {
    Future<bool?>? result;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Builder(
            builder: (context) => FilledButton(
              key: const ValueKey<String>('open-video-preflight'),
              onPressed: () {
                result = showDialog<bool>(
                  context: context,
                  builder: (_) => VideoGenerationPreflightDialog(
                    modelLabel: modelLabel,
                    prompt: prompt,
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

  testWidgets('preflight shows the selected model and original prompt', (
    tester,
  ) async {
    await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'A cinematic shot of a mountain lake at sunrise.',
    );

    expect(
      find.byKey(
        const ValueKey<String>('video-generation-preflight-dialog'),
      ),
      findsOneWidget,
    );
    expect(
      find.text('Wan 2.2 TI2V'),
      findsOneWidget,
    );
    final promptPreview = tester.widget<SelectableText>(
      find.descendant(
        of: find.byKey(
          const ValueKey<String>('video-generation-preflight-prompt'),
        ),
        matching: find.byType(SelectableText),
      ),
    );
    expect(
      promptPreview.data,
      'A cinematic shot of a mountain lake at sunrise.',
    );
    expect(
      find.byKey(
        const ValueKey<String>('video-generation-preflight-confirm'),
      ),
      findsOneWidget,
    );
    expect(
      find.byKey(
        const ValueKey<String>('video-generation-preflight-cancel'),
      ),
      findsOneWidget,
    );
  });

  testWidgets('cancel returns false without confirming generation', (
    tester,
  ) async {
    final result = await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'Keep the original prompt.',
    );

    await tester.tap(
      find.byKey(
        const ValueKey<String>('video-generation-preflight-cancel'),
      ),
    );
    await tester.pumpAndSettle();

    expect(await result(), isFalse);
    expect(
      find.byKey(
        const ValueKey<String>('video-generation-preflight-dialog'),
      ),
      findsNothing,
    );
  });

  testWidgets('confirm returns true to allow the caller to dispatch', (
    tester,
  ) async {
    final result = await mountDialog(
      tester,
      modelLabel: 'Wan 2.2 TI2V',
      prompt: 'Generate this scene.',
    );

    await tester.tap(
      find.byKey(
        const ValueKey<String>('video-generation-preflight-confirm'),
      ),
    );
    await tester.pumpAndSettle();

    expect(await result(), isTrue);
  });
  testWidgets('barrier dismissal returns null and is not confirmation', (
    tester,
  ) async {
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

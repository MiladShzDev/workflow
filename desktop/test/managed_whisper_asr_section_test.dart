import 'package:desktop/screens/managed_whisper_asr_section.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const modelId = 'ggerganov/whisper.cpp@revision#ggml-base.bin';
  final models = <Map<String, dynamic>>[
    {'model_id': modelId, 'format': 'whisper'},
  ];

  Widget buildSubject({
    List<Map<String, dynamic>>? availableModels,
    String? selectedModelId = modelId,
    String? audioFileName = 'sample.wav',
    bool loadingModels = false,
    bool busy = false,
    bool runtimeActive = true,
    String? error,
    String? response,
    VoidCallback? onRefresh,
    ValueChanged<String?>? onSelectModel,
    VoidCallback? onPickAudio,
    VoidCallback? onTranscribe,
  }) {
    return MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: ManagedWhisperAsrSection(
            models: availableModels ?? models,
            selectedModelId: selectedModelId,
            audioFileName: audioFileName,
            loadingModels: loadingModels,
            busy: busy,
            runtimeActive: runtimeActive,
            error: error,
            response: response,
            onRefresh: onRefresh ?? () {},
            onSelectModel: onSelectModel ?? (_) {},
            onPickAudio: onPickAudio ?? () {},
            onTranscribe: onTranscribe ?? () {},
          ),
        ),
      ),
    );
  }

  testWidgets(
      'dispatches transcription for selected model and audio', (tester) async {
    var dispatched = false;
    await tester.pumpWidget(
      buildSubject(onTranscribe: () => dispatched = true),
    );

    final button = tester.widget<FilledButton>(
      find.byKey(const ValueKey('managed-whisper-transcribe')),
    );
    expect(button.onPressed, isNotNull);

    await tester.tap(find.byKey(const ValueKey('managed-whisper-transcribe')));
    expect(dispatched, isTrue);
  });

  testWidgets(
      'keeps transcription disabled until a model and audio are selected',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      availableModels: const [],
      selectedModelId: null,
    ));

    expect(
      find.byKey(const ValueKey('managed-whisper-no-models')),
      findsOneWidget,
    );
    final button = tester.widget<FilledButton>(
      find.byKey(const ValueKey('managed-whisper-transcribe')),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets(
      'requires whisper.cpp to be the active managed Runtime',
      (tester) async {
    await tester.pumpWidget(buildSubject(runtimeActive: false));

    final button = tester.widget<FilledButton>(
      find.byKey(const ValueKey('managed-whisper-transcribe')),
    );
    expect(button.onPressed, isNull);
    expect(find.text('Runtime inactive'), findsOneWidget);
  });

  testWidgets(
      'disables controls while transcription is running',
      (tester) async {
    await tester.pumpWidget(buildSubject(busy: true));

    final button = tester.widget<FilledButton>(
      find.byKey(const ValueKey('managed-whisper-transcribe')),
    );
    expect(button.onPressed, isNull);
    expect(find.text('Transcribing…'), findsOneWidget);
  });

  testWidgets('renders errors and transcription output', (tester) async {
    await tester.pumpWidget(buildSubject(
      error: 'WHISPER_CPP_HOST_TARGET_UNSUPPORTED',
      response: 'Recognized speech',
    ));

    expect(find.text('WHISPER_CPP_HOST_TARGET_UNSUPPORTED'), findsOneWidget);
    expect(find.text('Recognized speech'), findsOneWidget);
  });

  testWidgets(
      'refresh and audio selection callbacks are exposed',
      (tester) async {
    var refreshed = false;
    var picked = false;
    await tester.pumpWidget(buildSubject(
      onRefresh: () => refreshed = true,
      onPickAudio: () => picked = true,
    ));

    await tester.tap(find.byKey(const ValueKey('managed-whisper-refresh-models')));
    await tester.tap(find.byKey(const ValueKey('managed-whisper-pick-audio')));
    expect(refreshed, isTrue);
    expect(picked, isTrue);
  });
}

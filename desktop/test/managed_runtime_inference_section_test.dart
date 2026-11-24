import 'package:desktop/screens/managed_runtime_inference_section.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Widget buildSubject({
    bool busy = false,
    String? error,
    String? response,
    ValueChanged<String>? onGenerate,
  }) {
    return MaterialApp(
      home: Scaffold(
        body: ManagedRuntimeInferenceSection(
          modelId: 'org/model@revision',
          task: 'text_generation',
          runtimeId: 'llama.cpp-cli',
          runtimeVersion: '1.2.3',
          busy: busy,
          error: error,
          response: response,
          onGenerate: onGenerate ?? (_) {},
        ),
      ),
    );
  }

  testWidgets('dispatches the entered prompt for the active managed model', (tester) async {
    String? submitted;
    await tester.pumpWidget(buildSubject(onGenerate: (value) => submitted = value));

    await tester.enterText(
      find.byKey(const ValueKey('managed-runtime-inference-prompt')),
      '  Explain deterministic decoding.  ',
    );
    await tester.pump();
    await tester.tap(find.byKey(const ValueKey('managed-runtime-inference-generate')));

    expect(submitted, 'Explain deterministic decoding.');
  });

  testWidgets('disables generation while a request is running', (tester) async {
    await tester.pumpWidget(buildSubject(busy: true));

    final button = tester.widget<FilledButton>(
      find.byKey(const ValueKey('managed-runtime-inference-generate')),
    );
    expect(button.onPressed, isNull);
    expect(find.text('Generating…'), findsOneWidget);
  });

  testWidgets('renders bounded operation feedback and model output', (tester) async {
    await tester.pumpWidget(buildSubject(
      error: 'MANAGED_RUNTIME_INFERENCE_FAILED',
      response: 'Generated response',
    ));

    expect(find.text('MANAGED_RUNTIME_INFERENCE_FAILED'), findsOneWidget);
    expect(find.text('Generated response'), findsOneWidget);
  });
}

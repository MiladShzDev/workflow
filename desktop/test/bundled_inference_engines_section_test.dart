import 'package:desktop/screens/bundled_inference_engines_section.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Widget buildSubject({
    List<Map<String, dynamic>> installedRuntimes = const [],
    Map<String, dynamic>? activeRuntime,
  }) {
    return MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: SizedBox(
            width: 1000,
            child: BundledInferenceEnginesSection(
              installedRuntimes: installedRuntimes,
              activeRuntime: activeRuntime,
            ),
          ),
        ),
      ),
    );
  }

  testWidgets('renders all 30 official engines as a fixed catalog',
      (tester) async {
    await tester.pumpWidget(buildSubject());
    await tester.pumpAndSettle();

    expect(find.text('Bundled inference engines'), findsOneWidget);
    expect(find.byKey(const ValueKey('bundled-runtime-engine-grid')),
        findsOneWidget);
    expect(find.byType(Card), findsNWidgets(30));
    expect(find.text('Not installed'), findsNWidgets(30));
    expect(find.text('Install'), findsNWidgets(30));
  });

  testWidgets('marks only an exact managed Registry identity as installed',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      installedRuntimes: const [
        {'runtime_id': 'llama.cpp-cli', 'version': '1.0.0'},
      ],
    ));
    await tester.pumpAndSettle();

    expect(
      find.byKey(const ValueKey(
        'runtime-engine-status-ggml-org/llama.cpp',
      )),
      findsOneWidget,
    );
    expect(find.text('Installed'), findsOneWidget);
    expect(find.text('Not installed'), findsNWidgets(29));
    expect(find.text('Install'), findsNWidgets(29));
  });

  testWidgets('keeps Install disabled when no managed installer exists',
      (tester) async {
    await tester.pumpWidget(buildSubject());
    await tester.pumpAndSettle();

    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey(
        'runtime-engine-install-ggml-org/llama.cpp',
      )),
    );
    expect(install.onPressed, isNull);
  });

  testWidgets('marks the exact installed Runtime active without changing status',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      installedRuntimes: const [
        {'runtime_id': 'llama.cpp-cli', 'version': '1.0.0'},
      ],
      activeRuntime: const {
        'runtime_id': 'llama.cpp-cli',
        'version': '1.0.0',
      },
    ));
    await tester.pumpAndSettle();

    expect(find.text('Installed · Active'), findsOneWidget);
    expect(find.text('Not installed'), findsNWidgets(29));
  });
}

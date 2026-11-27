import 'package:desktop/screens/bundled_inference_engines_section.dart';
import 'package:desktop/services/runtime_engine_catalog.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

late List<Map<String, dynamic>> catalog;

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() async {
    catalog = await RuntimeEngineCatalog.load();
  });

  Widget buildSubject({
    List<Map<String, dynamic>> installedRuntimes = const [],
    Map<String, dynamic>? activeRuntime,
    Set<String> installableRuntimeIds = const {},
    ValueChanged<String>? onInstallRuntime,
  }) {
    return MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: SizedBox(
            width: 1000,
            child: BundledInferenceEnginesSection(
              installedRuntimes: installedRuntimes,
              activeRuntime: activeRuntime,
              installableRuntimeIds: installableRuntimeIds,
              onInstallRuntime: onInstallRuntime,
              catalogLoader: () async => catalog,
            ),
          ),
        ),
      ),
    );
  }

  Future<void> pumpCatalog(WidgetTester tester, Widget subject) async {
    await tester.pumpWidget(subject);
    final grid = find.byKey(
      const ValueKey('bundled-runtime-engine-grid'),
    );
    for (var attempt = 0; attempt < 20; attempt++) {
      if (grid.evaluate().isNotEmpty) return;
      await tester.pump(const Duration(milliseconds: 10));
    }
    fail('Bundled Runtime catalog did not finish loading.');
  }

  testWidgets('renders all 30 official engines as a fixed catalog',
      (tester) async {
    await pumpCatalog(tester, buildSubject());

    expect(find.text('Bundled inference engines'), findsOneWidget);
    expect(find.byKey(const ValueKey('bundled-runtime-engine-grid')),
        findsOneWidget);
    expect(find.byType(Card), findsNWidgets(30));
    expect(find.text('Not installed'), findsNWidgets(30));
    expect(find.text('Install'), findsNWidgets(30));
  });

  testWidgets('marks only an exact managed Registry identity as installed',
      (tester) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installedRuntimes: const [
          {'runtime_id': 'llama.cpp-cli', 'version': '1.0.0'},
        ],
      ),
    );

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
    await pumpCatalog(tester, buildSubject());

    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey(
        'runtime-engine-install-ggml-org/llama.cpp',
      )),
    );
    expect(install.onPressed, isNull);
  });


  testWidgets('enables only the exact compatible installable engine card',
      (tester) async {
    String? selectedRuntimeId;
    await pumpCatalog(
      tester,
      buildSubject(
        installableRuntimeIds: const {'llama.cpp-cli'},
        onInstallRuntime: (runtimeId) => selectedRuntimeId = runtimeId,
      ),
    );

    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey(
        'runtime-engine-install-ggml-org/llama.cpp',
      )),
    );
    expect(install.onPressed, isNotNull);
    await tester.tap(find.byKey(const ValueKey(
      'runtime-engine-install-ggml-org/llama.cpp',
    )));
    expect(selectedRuntimeId, 'llama.cpp-cli');

    final unrelated = tester.widget<FilledButton>(
      find.byKey(const ValueKey(
        'runtime-engine-install-ollama/ollama',
      )),
    );
    expect(unrelated.onPressed, isNull);
  });

  testWidgets('keeps install disabled without a review callback',
      (tester) async {
    await pumpCatalog(
      tester,
      buildSubject(installableRuntimeIds: const {'llama.cpp-cli'}),
    );

    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey(
        'runtime-engine-install-ggml-org/llama.cpp',
      )),
    );
    expect(install.onPressed, isNull);
  });

  testWidgets('marks the exact installed Runtime active without changing status',
      (tester) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installedRuntimes: const [
          {'runtime_id': 'llama.cpp-cli', 'version': '1.0.0'},
        ],
        activeRuntime: const {
          'runtime_id': 'llama.cpp-cli',
          'version': '1.0.0',
        },
      ),
    );

    expect(find.text('Installed · Active'), findsOneWidget);
    expect(find.text('Not installed'), findsNWidgets(29));
  });
}

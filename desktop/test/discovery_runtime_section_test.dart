import 'package:desktop/design_system/myagent_tokens.dart';
import 'package:desktop/screens/discovery_runtime_section.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Widget buildSubject({
    Map<String, dynamic>? compatibility,
    List<Map<String, dynamic>> discoveredRuntimes = const [],
    Map<String, dynamic>? modelContext,
    Map<String, dynamic> sourceStatus = const {},
    bool searchingDiscovery = false,
    ValueChanged<String>? onSearch,
    VoidCallback? onInstall,
    ValueChanged<String>? onAcquireOfficialRuntime,
    bool acquiringOfficialRuntime = false,
    VoidCallback? onBrowseDownloadedModels,
    String? modelId = 'org/example-model',
    String? task = 'text_generation',
  }) {
    return MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: SizedBox(
            width: 900,
            child: DiscoveryRuntimeSection(
              modelId: modelId,
              task: task,
              compatibility: compatibility,
              discoveredRuntimes: discoveredRuntimes,
              modelContext: modelContext,
              sourceStatus: sourceStatus,
              searchingDiscovery: searchingDiscovery,
              checkingCompatibility: false,
              reviewingCandidates: false,
              onCheckCompatibility: () {},
              onSearch: onSearch,
              onInstall: onInstall,
              onAcquireOfficialRuntime: onAcquireOfficialRuntime,
              acquiringOfficialRuntime: acquiringOfficialRuntime,
              onBrowseDownloadedModels: onBrowseDownloadedModels,
            ),
          ),
        ),
      ),
    );
  }

  const compatibleResponse = <String, dynamic>{
    'compatibility': 'compatible',
    'installable': true,
    'inference_adapter_available': true,
    'reason_code': 'COMPATIBLE_RUNTIME_CANDIDATES_FOUND',
    'candidates': [
      {
        'runtime_id': 'llama.cpp-cli',
        'version': '1.2.3',
        'target': ['darwin', 'arm64'],
        'compatible': true,
        'inference_adapter_available': true,
        'installable': true,
      },
      {
        'runtime_id': 'whisper.cpp',
        'version': '1.0.0',
        'target': ['darwin', 'arm64'],
        'compatible': true,
        'inference_adapter_available': false,
        'installable': false,
        'installability_reason_codes': ['INFERENCE_ADAPTER_UNAVAILABLE'],
      },
    ],
  };

  testWidgets('shows model-scoped runtime candidates and install actions',
      (tester) async {
    var installPressed = false;
    await tester.pumpWidget(buildSubject(
      compatibility: compatibleResponse,
      onInstall: () => installPressed = true,
    ));

    expect(find.text('Discovery Runtime'), findsOneWidget);
    expect(find.text('org/example-model'), findsOneWidget);
    expect(find.textContaining('llama.cpp-cli'), findsOneWidget);
    expect(find.textContaining('whisper.cpp'), findsOneWidget);

    final installButton = find.byKey(
      const ValueKey('discovery-runtime-install-llama.cpp-cli'),
    );
    await tester.ensureVisible(installButton);
    await tester.tap(installButton);
    expect(installPressed, isTrue);
  });

  testWidgets('shows compatible but non-installable candidates with their reason',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      compatibility: {
        'compatibility': 'compatible',
        'installable': false,
        'inference_adapter_available': false,
        'candidates': [
          {
            'runtime_id': 'runtime.compatible-only',
            'version': '2.0.0',
            'target': ['darwin', 'arm64'],
            'compatible': true,
            'inference_adapter_available': false,
            'installable': false,
            'installability_reason_codes': ['SIGNED_PROBE_POLICY_MISSING'],
          },
        ],
      },
      onInstall: () {},
    ));

    expect(find.textContaining('runtime.compatible-only'), findsOneWidget);
    expect(find.text('COMPATIBLE'), findsOneWidget);
    expect(find.textContaining('SIGNED_PROBE_POLICY_MISSING'), findsOneWidget);
    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey(
        'discovery-runtime-install-runtime.compatible-only',
      )),
    );
    expect(install.onPressed, isNull);
  });

  testWidgets('shows a Downloaded Models handoff when no model context exists',
      (tester) async {
    var browsePressed = false;
    await tester.pumpWidget(buildSubject(
      modelId: null,
      onBrowseDownloadedModels: () => browsePressed = true,
    ));

    expect(find.text('No model selected'), findsOneWidget);
    expect(find.text('Select a model'), findsNothing);
    expect(find.byKey(const ValueKey(
      'discovery-runtime-open-downloaded-models',
    )), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey(
      'discovery-runtime-open-downloaded-models',
    )));
    expect(browsePressed, isTrue);
  });

  testWidgets('keeps upstream discovery available when task metadata is missing',
      (tester) async {
    String? searched;
    await tester.pumpWidget(buildSubject(
      task: null,
      onSearch: (value) => searched = value,
    ));

    expect(find.textContaining('Task is not identified'), findsOneWidget);
    final check = tester.widget<OutlinedButton>(
      find.byKey(const ValueKey(
        'discovery-runtime-check-compatibility',
      )),
    );
    expect(check.onPressed, isNotNull);
    final search = tester.widget<OutlinedButton>(
      find.byKey(const ValueKey('discovery-runtime-search')),
    );
    expect(search.onPressed, isNotNull);
    await tester.enterText(
      find.byKey(const ValueKey('discovery-runtime-search-field')),
      'ollama',
    );
    await tester.tap(find.byKey(const ValueKey('discovery-runtime-search')));
    expect(searched, 'ollama');
    expect(find.text('Model task identifier'), findsNothing);
  });

  testWidgets('renders unknown recommendation without enabling installation',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      compatibility: {
        'compatibility': 'unknown',
        'recommendation_status': 'unknown',
        'reason_code': 'OLLAMA_EXTERNAL_RUNTIME_NOT_MANAGED',
        'candidates': <dynamic>[],
        'installable': false,
        'inference_adapter_available': false,
        'model_ready': false,
        'readiness': 'unknown',
      },
      modelContext: {'format': 'gguf', 'architecture': null},
      task: null,
      onInstall: () {},
    ));

    expect(
      find.textContaining('Compatibility recommendation: UNKNOWN'),
      findsOneWidget,
    );
    expect(
      find.textContaining('OLLAMA_EXTERNAL_RUNTIME_NOT_MANAGED'),
      findsNWidgets(2),
    );
  });

  testWidgets('search filters the model compatibility candidates',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      compatibility: compatibleResponse,
      onInstall: () {},
    ));

    await tester.enterText(
      find.byKey(const ValueKey('discovery-runtime-search-field')),
      'whisper',
    );
    await tester.tap(
      find.byKey(const ValueKey('discovery-runtime-search')),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('whisper.cpp'), findsOneWidget);
    expect(find.textContaining('llama.cpp-cli'), findsNothing);
  });

  testWidgets('renders upstream official and unverified results as discovery-only',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      task: null,
      modelContext: {
        'format': 'gguf',
        'architecture': 'gemma3',
        'task_status': 'unknown',
      },
      discoveredRuntimes: [
        {
          'runtime_id': 'github:ollama/ollama',
          'name': 'Ollama',
          'vendor': 'Ollama',
          'description': 'Local model runner',
          'source_url': 'https://github.com/ollama/ollama',
          'source_verified': true,
          'installable': false,
          'repository': 'ollama/ollama',
          'installability_reason_code': 'RUNTIME_MANAGED_INSTALL_ADAPTER_NOT_REGISTERED',
        },
        {
          'runtime_id': 'github:community/engine',
          'name': 'Community Engine',
          'vendor': 'community',
          'description': 'Unverified project',
          'source_url': 'https://github.com/community/engine',
          'source_verified': false,
          'installable': false,
          'installability_reason_code': 'UPSTREAM_PUBLISHER_NOT_VERIFIED',
        },
      ],
    ));

    expect(find.text('Upstream Runtime results'), findsOneWidget);
    // The upstream card intentionally displays the project name and vendor.
    expect(find.text('Ollama'), findsNWidgets(2));
    expect(find.text('OFFICIAL SOURCE'), findsOneWidget);
    expect(find.text('informal source'), findsOneWidget);
    final officialBadge = tester.widget<Text>(find.text('OFFICIAL SOURCE'));
    final informalBadge = tester.widget<Text>(find.text('informal source'));
    expect(officialBadge.style?.color, MyAgentTokens.success);
    expect(informalBadge.style?.color, MyAgentTokens.sourceInformal);
    expect(
      find.textContaining('Official source identified. Its direct distribution adapter is not registered yet.'),
      findsOneWidget,
    );
    expect(
      find.textContaining('Discovery only. This community source is not eligible for direct managed acquisition.'),
      findsOneWidget,
    );
    expect(find.textContaining('gemma3'), findsOneWidget);
    expect(find.textContaining('Homebrew'), findsNothing);
  });

  testWidgets('renders every verified official Runtime in a grid and excludes unverified sources',
      (tester) async {
    final official = List.generate(30, (index) => <String, dynamic>{
      'runtime_id': 'github:official/runtime-$index',
      'name': 'Official Runtime $index',
      'vendor': 'Official publisher',
      'description': 'Verified upstream inference runtime',
      'repository': 'official/runtime-$index',
      'source_verified': true,
      'installable': false,
      'formats': <String>['gguf'],
      'tasks': <String>['text_generation'],
    });
    await tester.pumpWidget(buildSubject(
      discoveredRuntimes: [
        ...official,
        {
          'runtime_id': 'github:community/engine',
          'name': 'Community Engine',
          'source_verified': false,
          'installable': false,
        },
        {
          'runtime_id': 'extension:engine',
          'name': 'Extension Engine',
          'source_verified': false,
          'discovery_origin': 'runtime_extension',
          'installable': false,
        },
      ],
    ));

    expect(find.byKey(const ValueKey('discovery-runtime-official-grid')),
        findsOneWidget);
    expect(find.text('Official upstream Runtime engines · 30'), findsOneWidget);
    for (var index = 0; index < official.length; index++) {
      expect(find.text('Official Runtime $index'), findsOneWidget);
    }
    expect(find.byKey(const ValueKey(
      'discovery-runtime-official-card-github:official/runtime-0',
    )), findsOneWidget);
    expect(find.text('Community Engine'), findsOneWidget);
    expect(find.text('Extension Engine'), findsOneWidget);
  });

  testWidgets('offers download for an official upstream after explicit consent callback', (tester) async {
    String? selectedRepository;
    await tester.pumpWidget(buildSubject(
      discoveredRuntimes: [
        {
          'runtime_id': 'github:ggml-org/llama.cpp',
          'name': 'llama.cpp',
          'vendor': 'ggml-org',
          'source_url': 'https://github.com/ggml-org/llama.cpp',
          'repository': 'ggml-org/llama.cpp',
          'acquisition_supported': true,
          'source_verified': true,
          'installable': false,
        },
      ],
      onAcquireOfficialRuntime: (repository) {
        selectedRepository = repository;
      },
    ));

    await tester.tap(
      find.byKey(const ValueKey('discovery-runtime-acquire-github:ggml-org/llama.cpp')),
    );
    await tester.pumpAndSettle();
    expect(selectedRepository, 'ggml-org/llama.cpp');
  });

  testWidgets('renders Extension discovery provenance without install authorization',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      discoveredRuntimes: [
        {
          'runtime_id': 'acme:engine',
          'name': 'Acme Engine',
          'vendor': 'Acme',
          'source_url': 'https://github.com/acme/engine',
          'source_verified': false,
          'installable': false,
          'discovery_origin': 'runtime_extension',
          'trust_state': 'unverified',
          'compatibility_state': 'compatible',
          'plan': {'blocking_reasons': <String>[]},
          'installability_reason_code':
              'DESCRIPTOR_SIGNATURE_AND_UMRMP_CANDIDATE_REQUIRED',
        },
      ],
    ));

    expect(find.text('Unified Runtime results'), findsOneWidget);
    expect(find.text('informal source'), findsOneWidget);
    expect(find.textContaining('Trust: unverified'), findsOneWidget);
    expect(find.textContaining('managed Runtime candidate admission'), findsOneWidget);
    expect(
      find.text(
        'Extension descriptor discovery only. Publisher trust and managed Runtime candidate admission are separate; this record cannot authorize installation.',
      ),
      findsOneWidget,
    );
    expect(find.byKey(const ValueKey('discovery-runtime-install-acme:engine')),
        findsNothing);
  });

  testWidgets('does not enable install without a registered adapter',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      compatibility: {
        ...compatibleResponse,
        'inference_adapter_available': false,
        'candidates': [
          {
            ...(compatibleResponse['candidates'] as List).first as Map,
            'inference_adapter_available': false,
            'installable': false,
            'installability_reason_codes': ['INFERENCE_ADAPTER_UNAVAILABLE'],
          },
        ],
      },
      onInstall: () {},
    ));

    final install = tester.widget<FilledButton>(
      find.byKey(
        const ValueKey('discovery-runtime-install-llama.cpp-cli'),
      ),
    );
    expect(install.onPressed, isNull);
  });

  testWidgets('keeps installation unavailable before compatibility review',
      (tester) async {
    await tester.pumpWidget(buildSubject(
      compatibility: {
        'compatibility': 'no_compatible_runtime',
        'installable': false,
        'inference_adapter_available': false,
        'reason_code': 'NO_COMPATIBLE_RUNTIME',
        'candidates': <dynamic>[],
      },
      onInstall: () {},
    ));

    expect(find.textContaining('NO_COMPATIBLE_RUNTIME'), findsNWidgets(2));
    expect(find.byKey(const ValueKey('discovery-runtime-install-llama.cpp-cli')),
        findsNothing);
  });
}

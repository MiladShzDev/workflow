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
    bool installedInventoryAvailable = true,
    Map<String, dynamic>? activeRuntime,
    Set<String> installableRuntimeIds = const {},
    Set<String> standaloneReviewRuntimeIds = const {},
    ValueChanged<String>? onInstallRuntime,
    List<Map<String, dynamic>> runtimeConsentCandidates = const [],
    String? reviewRuntimeId,
    bool reviewingRuntime = false,
    Map<String, dynamic>? installOperation,
    String? installError,
    String? installMessage,
    void Function(Map<String, dynamic>, String)? onDecideRuntimeCandidate,
    VoidCallback? onCancelInstall,
    String? focusRuntimeId,
  }) {
    return MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: SizedBox(
            width: 1000,
            child: BundledInferenceEnginesSection(
              installedRuntimes: installedRuntimes,
              installedInventoryAvailable: installedInventoryAvailable,
              activeRuntime: activeRuntime,
              installableRuntimeIds: installableRuntimeIds,
              standaloneReviewRuntimeIds: standaloneReviewRuntimeIds,
              onInstallRuntime: onInstallRuntime,
              runtimeConsentCandidates: runtimeConsentCandidates,
              reviewRuntimeId: reviewRuntimeId,
              reviewingRuntime: reviewingRuntime,
              installOperation: installOperation,
              installError: installError,
              installMessage: installMessage,
              onDecideRuntimeCandidate: onDecideRuntimeCandidate,
              onCancelInstall: onCancelInstall,
              focusRuntimeId: focusRuntimeId,
              catalogLoader: () async => catalog,
            ),
          ),
        ),
      ),
    );
  }

  Future<void> pumpCatalog(WidgetTester tester, Widget subject) async {
    await tester.pumpWidget(subject);
    final grid = find.byKey(const ValueKey('bundled-runtime-engine-grid'));
    for (var attempt = 0; attempt < 20; attempt++) {
      if (grid.evaluate().isNotEmpty) return;
      await tester.pump(const Duration(milliseconds: 10));
    }
    fail('Bundled Runtime catalog did not finish loading.');
  }

  testWidgets('renders all 31 official engines as a fixed catalog', (
    tester,
  ) async {
    await pumpCatalog(tester, buildSubject());

    expect(find.text('Bundled inference engines'), findsOneWidget);
    expect(
      find.byKey(const ValueKey('bundled-runtime-engine-grid')),
      findsOneWidget,
    );
    expect(find.byType(Card), findsNWidgets(31));
    expect(find.text('Not installed'), findsNWidgets(31));
    expect(find.text('Install'), findsNWidgets(31));
  });

  testWidgets('does not claim not-installed when inventory is unavailable', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installedInventoryAvailable: false,
        onInstallRuntime: (_) {},
      ),
    );

    expect(find.text('Inventory unavailable'), findsNWidgets(31));
    expect(find.text('Not installed'), findsNothing);
    // Disabled Install controls remain visible as a consistent card affordance.
    // The important safety property is that none can start a review/install.
    expect(find.text('Install'), findsNWidgets(31));
    for (final engine in catalog) {
      final repository = engine['repository'] as String;
      final install = tester.widget<FilledButton>(
        find.byKey(ValueKey('runtime-engine-install-$repository')),
      );
      expect(
        install.onPressed,
        isNull,
        reason: 'Install must stay disabled for $repository',
      );
    }
  });

  testWidgets('offers standalone install review for stable-diffusion.cpp', (
    tester,
  ) async {
    String? requestedRuntime;
    await pumpCatalog(
      tester,
      buildSubject(
        standaloneReviewRuntimeIds: const {'stable-diffusion.cpp'},
        onInstallRuntime: (runtimeId) => requestedRuntime = runtimeId,
      ),
    );

    final install = find.byKey(
      const ValueKey('runtime-engine-install-leejet/stable-diffusion.cpp'),
    );
    expect(install, findsOneWidget);
    await tester.ensureVisible(install);
    await tester.tap(install);
    expect(requestedRuntime, 'stable-diffusion.cpp');
  });

  testWidgets('marks only an exact managed Registry identity as installed', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installedRuntimes: const [
          {'runtime_id': 'llama.cpp-cli', 'version': '1.0.0'},
        ],
      ),
    );

    expect(
      find.byKey(const ValueKey('runtime-engine-status-ggml-org/llama.cpp')),
      findsOneWidget,
    );
    expect(find.text('Installed'), findsOneWidget);
    expect(find.text('Not installed'), findsNWidgets(30));
    expect(find.text('Install'), findsNWidgets(30));
  });

  testWidgets('shows the exact registry-active engine without a manual activation panel', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installedRuntimes: const [
          {
            'runtime_id': 'stable-diffusion.cpp',
            'version': 'master-1202-825c96f',
            'active': true,
          },
        ],
      ),
    );

    expect(
      find.byKey(
        const ValueKey('runtime-engine-status-leejet/stable-diffusion.cpp'),
      ),
      findsOneWidget,
    );
    expect(find.text('Installed · Active'), findsOneWidget);
    expect(find.text('Activate'), findsNothing);
  });

  testWidgets('highlights the exact engine requested by a downloaded model', (
    tester,
  ) async {
    await pumpCatalog(tester, buildSubject(focusRuntimeId: 'llama.cpp-cli'));
    await tester.pumpAndSettle();

    final llamaCard = tester.widget<Card>(
      find.byKey(const ValueKey('runtime-engine-card-ggml-org/llama.cpp')),
    );
    final llamaShape = llamaCard.shape as RoundedRectangleBorder;
    expect(llamaShape.side.color, const Color(0xFFFF8A00));
    expect(llamaShape.side.width, 2);
    expect(llamaCard.elevation, 14);

    final unrelatedCard = tester.widget<Card>(
      find.byKey(const ValueKey('runtime-engine-card-ollama/ollama')),
    );
    final unrelatedShape = unrelatedCard.shape as RoundedRectangleBorder;
    expect(unrelatedShape.side.color, isNot(const Color(0xFFFF8A00)));
    expect(unrelatedCard.elevation, 0);
  });

  testWidgets('scrolls the focused engine card into the visible viewport', (
    tester,
  ) async {
    await pumpCatalog(tester, buildSubject(focusRuntimeId: 'ray'));
    await tester.pumpAndSettle();

    final card = find.byKey(
      const ValueKey('runtime-engine-card-ray-project/ray'),
    );
    expect(card, findsOneWidget);
    final rect = tester.getRect(card);
    expect(rect.top, greaterThanOrEqualTo(0));
    expect(
      rect.top,
      lessThan(tester.view.physicalSize.height / tester.view.devicePixelRatio),
    );
    final shape = tester.widget<Card>(card).shape as RoundedRectangleBorder;
    expect(shape.side.color, const Color(0xFFFF8A00));
    expect(shape.side.width, 2);
  });

  testWidgets('offers llama.cpp official-release review from its engine card', (
    tester,
  ) async {
    String? selectedRuntimeId;
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (runtimeId) => selectedRuntimeId = runtimeId,
      ),
    );

    final installFinder = find.byKey(
      const ValueKey('runtime-engine-install-ggml-org/llama.cpp'),
    );
    final install = tester.widget<FilledButton>(installFinder);
    expect(install.onPressed, isNotNull);
    await tester.ensureVisible(installFinder);
    await tester.tap(installFinder);
    expect(selectedRuntimeId, 'llama.cpp-cli');
  });

  testWidgets('keeps Install disabled when no managed installer exists', (
    tester,
  ) async {
    await pumpCatalog(tester, buildSubject());

    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey('runtime-engine-install-ggml-org/llama.cpp')),
    );
    expect(install.onPressed, isNull);
  });

  testWidgets(
    'enables the exact compatible engine without enabling unrelated cards',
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
        find.byKey(const ValueKey('runtime-engine-install-ggml-org/llama.cpp')),
      );
      expect(install.onPressed, isNotNull);
      await tester.tap(
        find.byKey(const ValueKey('runtime-engine-install-ggml-org/llama.cpp')),
      );
      expect(selectedRuntimeId, 'llama.cpp-cli');

      final unrelated = tester.widget<FilledButton>(
        find.byKey(const ValueKey('runtime-engine-install-ollama/ollama')),
      );
      expect(unrelated.onPressed, isNull);
    },
  );

  testWidgets('keeps install disabled without a review callback', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(installableRuntimeIds: const {'llama.cpp-cli'}),
    );

    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey('runtime-engine-install-ggml-org/llama.cpp')),
    );
    expect(install.onPressed, isNull);
  });

  testWidgets(
    'routes OpenVINO Install to its dedicated Direct Upstream review',
    (tester) async {
      String? selectedRuntimeId;
      await pumpCatalog(
        tester,
        buildSubject(
          onInstallRuntime: (runtimeId) => selectedRuntimeId = runtimeId,
        ),
      );

      final install = tester.widget<FilledButton>(
        find.byKey(
          const ValueKey('runtime-engine-install-openvinotoolkit/openvino'),
        ),
      );
      expect(install.onPressed, isNotNull);
      final installFinder = find.byKey(
        const ValueKey('runtime-engine-install-openvinotoolkit/openvino'),
      );
      await tester.ensureVisible(installFinder);
      await tester.tap(installFinder);
      expect(selectedRuntimeId, 'openvino');
    },
  );

  testWidgets('routes MLX-LM Install to its dedicated Direct Upstream review', (
    tester,
  ) async {
    String? selectedRuntimeId;
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (runtimeId) => selectedRuntimeId = runtimeId,
      ),
    );

    final installFinder = find.byKey(
      const ValueKey('runtime-engine-install-ml-explore/mlx-lm'),
    );
    await tester.ensureVisible(installFinder);
    await tester.tap(installFinder);
    expect(selectedRuntimeId, 'mlx-lm');
  });

  testWidgets('routes Diffusers Install to the direct PyPI review', (
    tester,
  ) async {
    String? selectedRuntimeId;
    await pumpCatalog(
      tester,
      buildSubject(
        standaloneReviewRuntimeIds: const {'diffusers'},
        onInstallRuntime: (runtimeId) => selectedRuntimeId = runtimeId,
      ),
    );

    final installFinder = find.byKey(
      const ValueKey('runtime-engine-install-huggingface/diffusers'),
    );
    final install = tester.widget<FilledButton>(installFinder);
    expect(install.onPressed, isNotNull);
    expect(find.text('Install'), findsWidgets);
    expect(find.text('Select offline bundle'), findsNothing);
    await tester.ensureVisible(installFinder);
    await tester.tap(installFinder);
    expect(selectedRuntimeId, 'diffusers');
  });

  testWidgets('routes ComfyUI Install to its signed candidate review', (
    tester,
  ) async {
    String? selectedRuntimeId;
    await pumpCatalog(
      tester,
      buildSubject(
        standaloneReviewRuntimeIds: const {'comfyui'},
        onInstallRuntime: (runtimeId) => selectedRuntimeId = runtimeId,
      ),
    );

    final installFinder = find.byKey(
      const ValueKey('runtime-engine-install-Comfy-Org/ComfyUI'),
    );
    final install = tester.widget<FilledButton>(installFinder);
    expect(install.onPressed, isNotNull);
    await tester.ensureVisible(installFinder);
    await tester.tap(installFinder);
    expect(selectedRuntimeId, 'comfyui');
  });

  testWidgets('shows only an installable signed ComfyUI candidate', (
    tester,
  ) async {
    String? decision;
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'comfyui',
        runtimeConsentCandidates: [
          {
            'review_id': 'review-comfyui-1',
            'runtime_id': 'comfyui',
            'version': '0.46.4',
            'source_kind': 'signed_manifest_v2',
            'target': ['darwin', 'arm64', 'metal', 'macos-arm64'],
            'package_size_bytes': 1024 * 1024,
            'installable': true,
            'package_artifacts': <dynamic>[],
          },
        ],
        onDecideRuntimeCandidate: (_, action) {
          decision = action;
        },
      ),
    );

    expect(find.text('ComfyUI · 0.46.4'), findsOneWidget);
    expect(find.textContaining('Signed candidate'), findsOneWidget);
    final install = tester.widget<FilledButton>(
      find.byKey(const ValueKey('runtime-engine-approve-review-comfyui-1')),
    );
    expect(install.onPressed, isNotNull);
    await tester.ensureVisible(
      find.byKey(const ValueKey('runtime-engine-approve-review-comfyui-1')),
    );
    await tester.pumpAndSettle();
    await tester.tap(
      find.byKey(const ValueKey('runtime-engine-approve-review-comfyui-1')),
    );
    expect(decision, 'approve');
  });

  testWidgets('keeps an unsigned ComfyUI bundle review non-installable', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'comfyui',
        runtimeConsentCandidates: [
          {
            'review_id': 'review-comfyui-unsigned-1',
            'runtime_id': 'comfyui',
            'version': '0.46.4',
            'source_kind': 'comfyui_offline_bundle',
            'target': ['darwin', 'arm64', 'metal', 'macos-arm64'],
            'archive_sha256': 'a' * 64,
            'bundle_fingerprint': 'b' * 64,
            'publisher_identity_verified': false,
            'signed_candidate_bound': false,
            'approval_ready': false,
            'installable': false,
            'package_artifacts': <dynamic>[],
          },
        ],
      ),
    );

    expect(find.textContaining('publisher not verified'), findsOneWidget);
    final approve = tester.widget<FilledButton>(
      find.byKey(
        const ValueKey('runtime-engine-approve-review-comfyui-unsigned-1'),
      ),
    );
    expect(approve.onPressed, isNull);
    expect(find.text('Install locked'), findsOneWidget);
  });

  testWidgets('shows the failure code of a failed Diffusers install', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installOperation: const {
          'operation_id': 'op-1',
          'runtime_id': 'diffusers',
          'version': '0.43.0',
          'status': 'failed',
          'stage': 'failed',
          'completed': 0,
          'total': 49,
          'error_code': 'offline_runtime_xpc_worker_command_failed',
        },
      ),
    );

    expect(
      find.text('Error: offline_runtime_xpc_worker_command_failed'),
      findsOneWidget,
    );
    expect(find.text('0 / 49 packages'), findsNothing);
  });

  testWidgets('keeps Diffusers PyPI Install locked before XPC acceptance', (
    tester,
  ) async {
    String? decision;
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'diffusers',
        runtimeConsentCandidates: [
          {
            'review_id': 'review-diffusers-pypi-1',
            'runtime_id': 'diffusers',
            'version': '0.43.0',
            'source_kind': 'direct_upstream_pypi',
            'trust_status': 'pypi_release_metadata_only',
            'python_version': '3.14',
            'installable': false,
            'package_artifacts': [
              {'project': 'accelerate', 'version': '1.16.0', 'size_bytes': 10},
              {'project': 'diffusers', 'version': '0.43.0', 'size_bytes': 10},
              {'project': 'torch', 'version': '2.15.0', 'size_bytes': 10},
              {
                'project': 'transformers',
                'version': '5.24.1',
                'size_bytes': 10,
              },
            ],
          },
        ],
        onDecideRuntimeCandidate: (_, action) {
          decision = action;
        },
      ),
    );

    expect(find.text('Install Diffusers'), findsOneWidget);
    expect(find.text('Install Diffusers offline'), findsNothing);
    expect(
      find.textContaining('Downloads 4 wheels from official PyPI'),
      findsOneWidget,
    );
    expect(
      find.textContaining('Install is locked until macOS Worker sandbox'),
      findsOneWidget,
    );
    final install = tester.widget<FilledButton>(
      find.byKey(
        const ValueKey('runtime-engine-approve-review-diffusers-pypi-1'),
      ),
    );
    expect(install.onPressed, isNull);
    expect(decision, isNull);
  });

  testWidgets(
    'keeps imported Diffusers offline bundle locked before security gates',
    (tester) async {
      String? decision;
      await pumpCatalog(
        tester,
        buildSubject(
          onInstallRuntime: (_) {},
          reviewRuntimeId: 'diffusers',
          runtimeConsentCandidates: [
            {
              'review_id': 'review-diffusers-offline-1',
              'runtime_id': 'diffusers',
              'version': '0.43.0',
              'source_kind': 'offline_bundle',
              'python_version': '3.14',
              'bundle_fingerprint': 'b' * 64,
              'archive_sha256': 'c' * 64,
              'archive_size_bytes': 1024 * 1024,
              'candidate_fingerprint': 'd' * 64,
              'trust_status': 'bundle_integrity_verified_only',
              'publisher_identity_verified': false,
              'signed_candidate_bound': false,
              'security_review_status': 'not_approved',
              'execution_isolation_status': 'preflight_required',
              'approval_ready': false,
              'installable': false,
              'package_artifacts': <dynamic>[],
            },
          ],
          onDecideRuntimeCandidate: (_, action) {
            decision = action;
          },
        ),
      );
      expect(find.text('Diffusers · 0.43.0'), findsOneWidget);
      expect(find.textContaining('Local offline bundle'), findsOneWidget);
      expect(
        find.textContaining('wheel security review is not approved'),
        findsOneWidget,
      );
      final install = tester.widget<FilledButton>(
        find.byKey(
          const ValueKey('runtime-engine-approve-review-diffusers-offline-1'),
        ),
      );
      expect(install.onPressed, isNull);
      expect(decision, isNull);
    },
  );

  testWidgets('renders only the compact MLX-LM candidate identity', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'mlx-lm',
        runtimeConsentCandidates: [
          {
            'review_id': 'review-mlx-lm-1',
            'runtime_id': 'mlx-lm',
            'version': '0.32.2',
            'source_kind': 'direct_upstream_pypi',
            'trust_status': 'pypi_release_metadata_only',
            'python_version': '3.14',
            'wheelhouse_fingerprint':
                'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
            'target': ['darwin', 'arm64', 'metal', 'macos-arm64'],
            'installable': true,
            'package_artifacts': [
              {
                'project': 'mlx-lm',
                'version': '0.32.2',
                'size_bytes': 123,
                'sha256': 'a' * 64,
              },
            ],
          },
        ],
      ),
    );

    final card = find.byKey(
      const ValueKey('runtime-engine-card-ml-explore/mlx-lm'),
    );
    expect(card, findsOneWidget);
    expect(find.text('MLX-LM · 0.32.2'), findsOneWidget);
    expect(find.text('Install verified candidate'), findsNothing);
    expect(find.text('Decline'), findsNothing);
    expect(find.text('Defer'), findsNothing);
    expect(find.textContaining('SHA-256'), findsNothing);
    expect(
      find.descendant(
        of: card,
        matching: find.byKey(
          const ValueKey(
            'runtime-engine-candidate-ml-explore/mlx-lm-review-mlx-lm-1',
          ),
        ),
      ),
      findsOneWidget,
    );
  });

  testWidgets('shows one-time consent controls for llama.cpp direct release', (
    tester,
  ) async {
    Map<String, dynamic>? decidedCandidate;
    String? decision;
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'llama.cpp-cli',
        runtimeConsentCandidates: const [
          {
            'review_id': 'review-llama-release-1',
            'runtime_id': 'llama.cpp-cli',
            'version': 'b5000',
            'source_kind': 'direct_upstream_release',
            'is_prerelease': true,
            'trust_status': 'upstream_release_metadata_only',
            'release_repository': 'ggml-org/llama.cpp',
            'release_tag': 'b5000',
            'asset_name': 'llama-b5000-bin-macos-arm64.tar.gz',
            'publisher_digest_status': 'not_provided',
            'target': ['darwin', 'arm64', 'metal', 'macos-arm64'],
            'installable': true,
          },
        ],
        onDecideRuntimeCandidate: (candidate, action) {
          decidedCandidate = candidate;
          decision = action;
        },
      ),
    );

    final card = find.byKey(
      const ValueKey('runtime-engine-card-ggml-org/llama.cpp'),
    );
    expect(card, findsOneWidget);
    expect(find.text('llama.cpp · b5000'), findsOneWidget);
    expect(find.text('PRE-RELEASE'), findsOneWidget);
    final install = find.byKey(
      const ValueKey('runtime-engine-approve-review-llama-release-1'),
    );
    expect(install, findsOneWidget);
    await tester.ensureVisible(install);
    await tester.tap(install);
    expect(decision, 'approve');
    expect(decidedCandidate?['source_kind'], 'direct_upstream_release');
  });

  testWidgets('keeps OpenVINO candidate decision in its engine card', (
    tester,
  ) async {
    Map<String, dynamic>? decidedCandidate;
    String? decision;
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'openvino',
        runtimeConsentCandidates: const [
          {
            'review_id': 'review-openvino-1',
            'runtime_id': 'openvino',
            'version': '2026.4.1',
            'source_kind': 'direct_upstream_pypi',
            'trust_status': 'pypi_release_metadata_only',
            'python_version': '3.14',
            'wheelhouse_fingerprint':
                'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
            'installable': true,
          },
        ],
        onDecideRuntimeCandidate: (candidate, action) {
          decidedCandidate = candidate;
          decision = action;
        },
      ),
    );

    final card = find.byKey(
      const ValueKey('runtime-engine-card-openvinotoolkit/openvino'),
    );
    expect(card, findsOneWidget);
    expect(
      find.descendant(
        of: card,
        matching: find.byKey(
          const ValueKey(
            'runtime-engine-candidate-openvinotoolkit/openvino-review-openvino-1',
          ),
        ),
      ),
      findsOneWidget,
    );

    final approveFinder = find.byKey(
      const ValueKey('runtime-engine-approve-review-openvino-1'),
    );
    await tester.ensureVisible(approveFinder);
    await tester.tap(approveFinder);
    expect(decidedCandidate?['runtime_id'], 'openvino');
    expect(decision, 'approve');
  });

  testWidgets('shows ComfyUI source download percentage and byte counts', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installOperation: const {
          'operation_id': 'op-comfyui',
          'runtime_id': 'comfyui',
          'version': 'official-upstream',
          'status': 'running',
          'stage': 'downloading_source',
          'completed': 5 * 1024 * 1024,
          'total': 10 * 1024 * 1024,
        },
      ),
    );

    expect(find.textContaining('50%'), findsOneWidget);
    expect(find.textContaining('5.0 MB / 10.0 MB'), findsOneWidget);
  });

  testWidgets('keeps ComfyUI dependency download indeterminate without a total', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        installOperation: const {
          'operation_id': 'op-comfyui',
          'runtime_id': 'comfyui',
          'version': 'official-upstream',
          'status': 'running',
          'stage': 'downloading_dependencies',
          'completed': 10,
          'total': 0,
        },
      ),
    );

    expect(find.textContaining('Dependency transfer active'), findsOneWidget);
    expect(find.textContaining('10 output updates'), findsOneWidget);
  });

  testWidgets('keeps install progress scoped to the matching engine card', (
    tester,
  ) async {
    await pumpCatalog(
      tester,
      buildSubject(
        onInstallRuntime: (_) {},
        installOperation: const {
          'runtime_id': 'openvino',
          'version': '2026.4.1',
          'status': 'running',
          'stage': 'install',
          'completed': 2,
          'total': 5,
        },
      ),
    );

    expect(
      find.byKey(
        const ValueKey('runtime-engine-operation-openvinotoolkit/openvino'),
      ),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey('runtime-engine-operation-ollama/ollama')),
      findsNothing,
    );
  });

  testWidgets('keeps every engine card the same height across runtime states', (
    tester,
  ) async {
    Future<void> expectUniformHeight(Widget subject) async {
      await pumpCatalog(tester, subject);
      final heights = catalog
          .map(
            (engine) => tester
                .getSize(
                  find.byKey(
                    ValueKey('runtime-engine-card-${engine['repository']}'),
                  ),
                )
                .height,
          )
          .toSet();
      expect(heights, {300.0});
    }

    const installedRuntimes = [
      {'runtime_id': 'llama.cpp-cli', 'version': '1.0.0'},
    ];
    const activeRuntime = {'runtime_id': 'llama.cpp-cli', 'version': '1.0.0'};

    await expectUniformHeight(
      buildSubject(
        installedRuntimes: installedRuntimes,
        activeRuntime: activeRuntime,
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'mlx-lm',
        runtimeConsentCandidates: const [
          {
            'review_id': 'review-mlx-lm-height',
            'runtime_id': 'mlx-lm',
            'version': '0.32.2',
            'source_kind': 'direct_upstream_pypi',
            'installable': true,
          },
        ],
      ),
    );
    await expectUniformHeight(
      buildSubject(
        installedRuntimes: installedRuntimes,
        activeRuntime: activeRuntime,
        onInstallRuntime: (_) {},
        reviewRuntimeId: 'mlx-lm',
        reviewingRuntime: true,
        installOperation: const {
          'runtime_id': 'mlx-lm',
          'version': '0.32.2',
          'status': 'running',
          'stage': 'install',
          'completed': 2,
          'total': 5,
        },
      ),
    );
  });

  testWidgets(
    'marks the exact installed Runtime active without changing status',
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
      expect(find.text('Not installed'), findsNWidgets(30));
    },
  );
}

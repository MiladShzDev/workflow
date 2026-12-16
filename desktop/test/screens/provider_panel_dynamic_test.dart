import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:webview_flutter_platform_interface/webview_flutter_platform_interface.dart';

import 'package:desktop/screens/provider_panel.dart';
import 'package:desktop/services/provider_definition_service.dart';
import 'package:desktop/services/web_provider_catalog.dart';
import 'package:desktop/webviews/ai_webview_manager.dart';

Widget _buildPanel({
  Future<List<WebProviderCatalogEntry>> Function()? catalogLoader,
  Future<List<Map<String, dynamic>>> Function()? ollamaModelsLoader,
  Future<Map<String, List<Map<String, dynamic>>>> Function()?
      managedGgufInventoryLoader,
  Future<Map<String, dynamic>> Function()? managedLocalPackagesLoader,
  Future<Map<String, dynamic>> Function()? downloadedImageModelsLoader,
  Future<List<Map<String, dynamic>>> Function()? imageGenerationProvidersLoader,
}) => ChangeNotifierProvider(
      create: (_) => AIWebViewManager(),
      child: MaterialApp(
        home: ProviderPanel(
          catalogLoader: catalogLoader ?? WebProviderCatalog.load,
          ollamaModelsLoader: ollamaModelsLoader ?? () async => const [],
          managedGgufInventoryLoader: managedGgufInventoryLoader ??
              () async => {
                'models': <Map<String, dynamic>>[],
                'projectors': <Map<String, dynamic>>[],
              },
          managedLocalPackagesLoader: managedLocalPackagesLoader ??
              () async => {
                'packages': <Map<String, dynamic>>[],
                'folders': <Map<String, dynamic>>[],
              },
          downloadedImageModelsLoader: downloadedImageModelsLoader ??
              () async => {
                'models': <Map<String, dynamic>>[],
                'runtime_id': 'mlxgen_mlx',
              },
          imageGenerationProvidersLoader:
              imageGenerationProvidersLoader ?? () async => const [],
          videoGenerationProvidersLoader: () async => const [],
        ),
      ),
    );


class _FakeWebViewPlatform extends WebViewPlatform {
  @override
  PlatformWebViewController createPlatformWebViewController(
    PlatformWebViewControllerCreationParams params,
  ) {
    return _FakeWebViewController(params);
  }

  @override
  PlatformWebViewWidget createPlatformWebViewWidget(
    PlatformWebViewWidgetCreationParams params,
  ) {
    return _FakeWebViewWidget(params);
  }

  @override
  PlatformWebViewCookieManager createPlatformCookieManager(
    PlatformWebViewCookieManagerCreationParams params,
  ) {
    return _FakeCookieManager(params);
  }

  @override
  PlatformNavigationDelegate createPlatformNavigationDelegate(
    PlatformNavigationDelegateCreationParams params,
  ) {
    return _FakeNavigationDelegate(params);
  }
}

class _FakeWebViewController extends PlatformWebViewController {
  _FakeWebViewController(super.params) : super.implementation();

  @override
  Future<void> setJavaScriptMode(JavaScriptMode javaScriptMode) async {}

  @override
  Future<void> setPlatformNavigationDelegate(
    PlatformNavigationDelegate handler,
  ) async {}

  @override
  Future<void> loadRequest(LoadRequestParams params) async {}
}

class _FakeWebViewWidget extends PlatformWebViewWidget {
  _FakeWebViewWidget(super.params) : super.implementation();

  @override
  Widget build(BuildContext context) => const SizedBox.shrink();
}

class _FakeCookieManager extends PlatformWebViewCookieManager {
  _FakeCookieManager(super.params) : super.implementation();
}

class _FakeNavigationDelegate extends PlatformNavigationDelegate {
  _FakeNavigationDelegate(super.params) : super.implementation();

  @override
  Future<void> setOnNavigationRequest(
    NavigationRequestCallback onNavigationRequest,
  ) async {}

  @override
  Future<void> setOnPageFinished(PageEventCallback onPageFinished) async {}

  @override
  Future<void> setOnPageStarted(PageEventCallback onPageStarted) async {}

  @override
  Future<void> setOnProgress(ProgressCallback onProgress) async {}

  @override
  Future<void> setOnUrlChange(UrlChangeCallback onUrlChange) async {}

  @override
  Future<void> setOnHttpError(HttpResponseErrorCallback onHttpError) async {}

  @override
  Future<void> setOnWebResourceError(
    WebResourceErrorCallback onWebResourceError,
  ) async {}
}

void _installFakeWebViewPlatform() {
  WebViewPlatform.instance = _FakeWebViewPlatform();

}
void main() {
  setUp(_installFakeWebViewPlatform);
  tearDown(ProviderDefinitionService.resetHttpClient);

  testWidgets(
    'hides legacy auto-discovered model metadata from Providers',
    (tester) async {
      ProviderDefinitionService.setHttpClient(MockClient((request) async {
        return http.Response(
          jsonEncode({
            'providers': [
              {
                'id': 'local-model-flux',
                'display_name': 'FLUX.2-klein-4B',
                'provider_type': 'local',
                'endpoint': null,
                'enabled': false,
                'capabilities': ['image-generation'],
                'configuration': {
                  'managed_model': true,
                  'runtime_state': 'unverified',
                  'detected_capabilities': ['image-generation'],
                },
              },
            ],
          }),
          200,
        );
      }));

      await tester.pumpWidget(_buildPanel(catalogLoader: () async => const []));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(find.text('FLUX.2-klein-4B'), findsNothing);
      expect(find.textContaining('Specialty: image-generation'), findsNothing);
    },
  );

  testWidgets('shows empty provider state for a fresh installation', (
    tester,
  ) async {
    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      return http.Response(jsonEncode({'providers': []}), 200);
    }));

    await tester.pumpWidget(_buildPanel());
    await tester.pumpAndSettle();

    expect(
      find.text('No providers configured.\nUse + to add your first provider.'),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey<String>('provider-panel-back-button')),
      findsOneWidget,
    );
  });

  testWidgets(
    'explains projector pairing is separate from Chat role assignment',
    (tester) async {
      ProviderDefinitionService.setHttpClient(MockClient((request) async {
        return http.Response(jsonEncode({'providers': []}), 200);
      }));

      await tester.pumpWidget(_buildPanel());
      await tester.pumpAndSettle();
      await tester.tap(
        find.byKey(const ValueKey<String>('add-local-ai-provider')),
      );
      await tester.pumpAndSettle();

      expect(
        find.byKey(
          const ValueKey<String>(
            'provider-projector-role-independence-guidance',
          ),
        ),
        findsOneWidget,
      );
      expect(
        find.textContaining('shown together as one Vision-capable Provider'),
        findsOneWidget,
      );
    },
  );

  testWidgets(
    'renders configured dynamic provider without hard-coded entries',
    (tester) async {
      ProviderDefinitionService.setHttpClient(MockClient((request) async {
        return http.Response(
          jsonEncode({
            'providers': [
              {
                'id': 'google_ai_studio',
                'display_name': 'Google AI Studio',
                'provider_type': 'web',
                'endpoint': 'https://aistudio.google.com',
                'enabled': true,
                'configuration': <String, dynamic>{},
              },
            ],
          }),
          200,
        );
      }));

      await tester.pumpWidget(_buildPanel());
      await tester.pumpAndSettle();

      expect(find.text('Google AI Studio'), findsOneWidget);
      expect(find.textContaining('google_ai_studio'), findsNothing);
    },
  );

  testWidgets('shows GGUF main and mmproj details within one Provider', (tester) async {
    // testWidgets runs in a FakeAsync zone. Keep fixture filesystem work
    // synchronous so real async file I/O cannot stall the widget test.
    final directory = Directory.systemTemp.createTempSync(
      'provider-mmproj-ui-',
    );
    addTearDown(() => directory.deleteSync(recursive: true));
    final model = File('${directory.path}/gemma-main.gguf');
    final projector = File('${directory.path}/visionmmprojf16.gguf');
    model.writeAsBytesSync([1, 2, 3]);
    projector.writeAsBytesSync([4, 5, 6]);

    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      return http.Response(jsonEncode({
        'providers': [{
          'id': 'local-gguf-gemma',
          'display_name': 'Gemma Vision',
          'provider_type': 'local',
          'endpoint': 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
          'enabled': true,
          'capabilities': ['chat', 'text-generation'],
          'configuration': {'model_kind': 'gguf', 'model_path': model.path},
        }],
      }), 200);
    }));

    await tester.pumpWidget(_buildPanel());
    // Use bounded frames rather than global animation settling. The panel
    // loads providers/catalog asynchronously and contains progress indicators.
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.textContaining('Vision sidecar'), findsOneWidget);
    await tester.tap(find.text('Gemma Vision'));
    await tester.pump();

    expect(tester.takeException(), isNull);
    expect(find.text('Main GGUF model file'), findsOneWidget);
    expect(find.text('Separate mmproj vision sidecar'), findsOneWidget);
    expect(
      find.byWidgetPredicate(
        (widget) => widget is SelectableText && widget.data == model.path,
      ),
      findsOneWidget,
    );
    expect(
      find.byWidgetPredicate(
        (widget) => widget is SelectableText && widget.data == projector.path,
      ),
      findsOneWidget,
    );
  });

  testWidgets(
    'groups local GGUF model families by Text and Vision specialties',
    (tester) async {
      final directory = Directory.systemTemp.createTempSync(
        'provider-mmproj-choice-',
      );
      addTearDown(() => directory.deleteSync(recursive: true));
      final package = Directory('${directory.path}/model-package')
        ..createSync();
      final model = File('${package.path}/gemma-main.gguf')
        ..writeAsBytesSync([1, 2, 3]);
      final secondModel = File('${package.path}/gemma-3-4b-it-q4_0.gguf')
        ..writeAsBytesSync([11, 12, 13]);
      final dolphinModel = File('${package.path}/dolphin3-ollama.gguf')
        ..writeAsBytesSync([14, 15, 16]);
      final projectorDirectory = Directory('${package.path}/vision')
        ..createSync();
      final projector = File('${projectorDirectory.path}/mmproj-model-f16-4B.gguf')
        ..writeAsBytesSync([8, 9, 10]);
      final looseProjector = File('${directory.path}/mmproj-unpaired.gguf')
        ..writeAsBytesSync([7, 8, 9]);
      const modelId = 'google/gemma-main.gguf';
      const secondModelId = 'google/gemma-3-4b-it-q4_0.gguf';
      const dolphinModelId = 'dolphin3-ollama.gguf';
      var getCount = 0;
      Map<String, dynamic>? createdPayload;
      Map<String, dynamic> providerFromPayload() => {
            ...?createdPayload,
            'enabled': true,
          };

      ProviderDefinitionService.setHttpClient(MockClient((request) async {
        if (request.method == 'GET') {
          getCount += 1;
          return http.Response(
            jsonEncode({
              'providers': getCount == 1
                  ? <Map<String, dynamic>>[]
                  : [providerFromPayload()],
            }),
            200,
          );
        }
        if (request.method == 'POST') {
          createdPayload =
              jsonDecode(request.body) as Map<String, dynamic>;
          return http.Response(jsonEncode(createdPayload), 201);
        }
        return http.Response('', 404);
      }));

      await tester.pumpWidget(_buildPanel(
        catalogLoader: () async => const [],
        ollamaModelsLoader: () async => const [],
        managedGgufInventoryLoader: () async => {
          'models': [
            {
              'model_id': modelId,
              'path': model.path,
              'size_bytes': 3,
            },
            {
              'model_id': secondModelId,
              'path': secondModel.path,
              'size_bytes': 3,
            },
            {
              'model_id': dolphinModelId,
              'path': dolphinModel.path,
              'size_bytes': 3,
            },
          ],
          'projectors': [
            {
              'model_id': 'mmproj-model-f16-4B.gguf',
              'filename': 'mmproj-model-f16-4B.gguf',
              'path': projector.path,
              'artifact_type': 'mmproj',
              'package_model_ids': [secondModelId, dolphinModelId],
            },
            {
              'model_id': 'mmproj-unpaired.gguf',
              'filename': 'mmproj-unpaired.gguf',
              'path': looseProjector.path,
              'artifact_type': 'mmproj',
              'package_model_ids': <String>[],
            },
          ],
        },
      ));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      await tester.tap(
        find.byKey(const ValueKey<String>('add-local-ai-provider')),
      );
      await tester.pump();

      expect(
        find.byKey(
          const ValueKey<String>('local-provider-specialty-sidebar'),
        ),
        findsOneWidget,
      );
      expect(find.byType(TabBar), findsNothing);
      expect(
        find.descendant(
          of: find.byKey(
            const ValueKey<String>('local-provider-specialty-sidebar'),
          ),
          matching: find.text('Text & conversation'),
        ),
        findsOneWidget,
      );
      expect(
        find.descendant(
          of: find.byKey(
            const ValueKey<String>('local-provider-specialty-sidebar'),
          ),
          matching: find.text('Image understanding'),
        ),
        findsOneWidget,
      );
      expect(
        tester.getSize(
          find.byKey(
            const ValueKey<String>('local-provider-picker-dialog'),
          ),
        ).width,
        greaterThan(700),
      );
      expect(
        find.byKey(const ValueKey<String>('local-provider-specialty-text')),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey<String>('local-provider-specialty-vision')),
        findsNothing,
      );

      final qwenTextChoice = find.byKey(
        ValueKey<String>(
          'local-provider-choice-${ProviderDefinitionService.localGgufProviderId(modelId: secondModelId)}-text',
        ),
      );
      expect(qwenTextChoice, findsOneWidget);

      final dolphinTextChoice = find.byKey(
        ValueKey<String>(
          'local-provider-choice-${ProviderDefinitionService.localGgufProviderId(modelId: dolphinModelId)}-text',
        ),
      );
      final textList = find.byKey(
        const ValueKey<String>('local-provider-specialty-text'),
      );
      final textScrollable = find.descendant(
        of: textList,
        matching: find.byType(Scrollable),
      ).first;
      await tester.scrollUntilVisible(
        dolphinTextChoice,
        120,
        scrollable: textScrollable,
      );
      expect(dolphinTextChoice, findsOneWidget);

      await tester.tap(
        find.byKey(
          const ValueKey<String>('model-specialty-sidebar-vision'),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey<String>('local-provider-specialty-vision')), findsOneWidget);
      expect(find.byKey(const ValueKey<String>('local-provider-specialty-text')), findsNothing);
      expect(
        find.byKey(const ValueKey<String>('local-provider-picker-search')),
        findsOneWidget,
      );
      expect(
        find.byKey(
          ValueKey<String>(
            'local-provider-choice-${ProviderDefinitionService.localGgufProviderId(modelId: secondModelId)}-vision',
          ),
        ),
        findsOneWidget,
      );
      expect(
        find.byKey(
          ValueKey<String>(
            'local-provider-choice-${ProviderDefinitionService.localGgufProviderId(modelId: dolphinModelId)}-vision',
          ),
        ),
        findsNothing,
      );
      expect(
        find.byKey(
          ValueKey<String>(
            'local-gguf-projector-${looseProjector.path}',
          ),
        ),
        findsNothing,
      );
      expect(find.text('mmproj-unpaired.gguf'), findsNothing);

      final visionChoice = find.byKey(
        ValueKey<String>(
          'local-provider-choice-${ProviderDefinitionService.localGgufProviderId(modelId: secondModelId)}-vision',
        ),
      );
      final visionList = find.byKey(
        const ValueKey<String>('local-provider-specialty-vision'),
      );
      final visionScrollable = find.descendant(
        of: visionList,
        matching: find.byType(Scrollable),
      ).first;
      await tester.scrollUntilVisible(
        visionChoice,
        120,
        scrollable: visionScrollable,
      );
      await tester.tap(visionChoice);
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      expect(createdPayload, isNotNull);
      expect(createdPayload!['provider_type'], 'local');
      expect(createdPayload!['configuration']['model_path'], secondModel.path);
      expect(
        createdPayload!['configuration']['mmproj_path'],
        projector.path,
      );
      expect(createdPayload!['display_name'], contains(secondModelId));
      expect(createdPayload!['capabilities'], contains('chat'));
      expect(createdPayload!['capabilities'], contains('text-generation'));
      expect(createdPayload!['capabilities'], contains('vision'));
      expect(createdPayload!['capabilities'], contains('image-input'));
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('adds a provider through the bundled Web catalog', (tester) async {
    var getCount = 0;
    Map<String, dynamic>? createdPayload;

    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      if (request.method == 'GET') {
        getCount += 1;
        if (getCount == 1) {
          return http.Response(jsonEncode({'providers': []}), 200);
        }
        return http.Response(
          jsonEncode({
            'providers': [
              {
                'id': 'chatgpt',
                'display_name': 'ChatGPT',
                'provider_type': 'web',
                'endpoint': 'https://chatgpt.com/',
                'enabled': true,
                'configuration': {
                  'catalog_provider_id': 'chatgpt',
                  'catalog_schema_version': 2,
                  'capability_profile': {
                    'source': 'bundled',
                    'version': 2,
                    'capabilities': ['text-generation', 'reasoning'],
                  },
                },
                'capabilities': ['text-generation', 'reasoning'],
              },
            ],
          }),
          200,
        );
      }

      if (request.method == 'POST') {
        createdPayload = jsonDecode(request.body) as Map<String, dynamic>;
        return http.Response(jsonEncode(createdPayload), 201);
      }

      return http.Response('', 404);
    }));

    await tester.pumpWidget(
      _buildPanel(catalogLoader: () async => [
        WebProviderCatalogEntry(
          id: 'chatgpt',
          displayName: 'ChatGPT',
          uri: Uri.parse('https://chatgpt.com/'),
          capabilities: const ['text-generation', 'reasoning'],
        ),
      ]),
    );
    await tester.pumpAndSettle();

    final catalogButton = tester.widget<IconButton>(
      find.ancestor(
        of: find.byTooltip('Add from bundled Web catalog'),
        matching: find.byType(IconButton),
      ),
    );
    expect(catalogButton.onPressed, isNotNull);

    await tester.tap(find.byTooltip('Add from bundled Web catalog'));
    await tester.pumpAndSettle();

    expect(find.text('Add Web AI provider'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('web-catalog-chatgpt')), findsOneWidget);

    await tester.tap(
      find.byKey(const ValueKey<String>('web-catalog-chatgpt')),
    );
    await tester.pump();
    await tester.pumpAndSettle();

    expect(createdPayload, isNotNull);
    expect(createdPayload!['id'], 'chatgpt');
    expect(createdPayload!['provider_type'], 'web');
    expect(createdPayload!['endpoint'], 'https://chatgpt.com/');
    expect(createdPayload!['capabilities'], ['text-generation', 'reasoning']);
    expect(createdPayload!['configuration'], {
      'catalog_provider_id': 'chatgpt',
      'catalog_schema_version': 2,
      'capability_profile': {
        'source': 'bundled',
        'version': 2,
        'capabilities': ['text-generation', 'reasoning'],
      },
    });
    expect(find.text('ChatGPT'), findsNWidgets(2));
  });
  testWidgets('reconciles an existing v1 catalog provider to bundled v2 capabilities', (
    tester,
  ) async {
    var migrated = false;
    Map<String, dynamic> provider() => {
          'id': 'chatgpt',
          'display_name': 'ChatGPT',
          'provider_type': 'web',
          'endpoint': 'https://chatgpt.com/',
          'enabled': true,
          'capabilities': migrated
              ? ['text-generation', 'reasoning', 'vision']
              : ['text-generation'],
          'configuration': migrated
              ? {
                  'catalog_provider_id': 'chatgpt',
                  'catalog_schema_version': 2,
                  'capability_profile': {
                    'source': 'bundled',
                    'version': 2,
                    'capabilities': [
                      'text-generation',
                      'reasoning',
                      'vision',
                    ],
                  },
                }
              : {
                  'catalog_provider_id': 'chatgpt',
                  'catalog_schema_version': 1,
                  'capability_profile': {
                    'source': 'bundled',
                    'version': 1,
                    'capabilities': ['text-generation'],
                  },
                },
        };

    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      if (request.method == 'GET') {
        return http.Response(
          jsonEncode({'providers': [provider()]}),
          200,
        );
      }
      if (request.method == 'PATCH') {
        expect(request.url.path, '/api/v1/provider-definitions/chatgpt');
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['capabilities'], [
          'text-generation',
          'reasoning',
          'vision',
        ]);
        expect(body['configuration'], {
          'catalog_provider_id': 'chatgpt',
          'catalog_schema_version': 2,
          'capability_profile': {
            'source': 'bundled',
            'version': 2,
            'capabilities': [
              'text-generation',
              'reasoning',
              'vision',
            ],
          },
        });
        migrated = true;
        return http.Response(jsonEncode(provider()), 200);
      }
      return http.Response('', 404);
    }));

    await tester.pumpWidget(
      _buildPanel(
        catalogLoader: () async => [
          WebProviderCatalogEntry(
            id: 'chatgpt',
            displayName: 'ChatGPT',
            uri: Uri.parse('https://chatgpt.com/'),
            capabilities: const [
              'text-generation',
              'reasoning',
              'vision',
            ],
          ),
        ],
      ),
    );
    await tester.pumpAndSettle();

    expect(migrated, isTrue);
    expect(find.text('ChatGPT'), findsOneWidget);
  });


  testWidgets('reconciles an unmarked bundled Web provider to v2 capabilities', (
    tester,
  ) async {
    var migrated = false;
    Map<String, dynamic> provider() => {
          'id': 'grok',
          'display_name': 'Grok',
          'provider_type': 'web',
          'endpoint': 'https://grok.com/',
          'enabled': true,
          'capabilities': migrated
              ? ['text-generation', 'reasoning']
              : ['text-generation'],
          'configuration': migrated ? {
            'catalog_provider_id': 'grok',
            'catalog_schema_version': 2,
            'capability_profile': {
              'source': 'bundled',
              'version': 2,
              'capabilities': ['text-generation', 'reasoning'],
            },
          } : <String, dynamic>{},
        };

    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      if (request.method == 'GET') {
        return http.Response(jsonEncode({'providers': [provider()]}), 200);
      }
      if (request.method == 'PATCH') {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['capabilities'], ['text-generation', 'reasoning']);
        expect(body['configuration']['catalog_provider_id'], 'grok');
        expect(body['configuration']['catalog_schema_version'], 2);
        migrated = true;
        return http.Response(jsonEncode(provider()), 200);
      }
      return http.Response('', 404);
    }));

    await tester.pumpWidget(
      _buildPanel(
        catalogLoader: () async => [
          WebProviderCatalogEntry(
            id: 'grok',
            displayName: 'Grok',
            uri: Uri.parse('https://grok.com/'),
            capabilities: const ['text-generation', 'reasoning'],
          ),
        ],
      ),
    );
    await tester.pumpAndSettle();

    expect(migrated, isTrue);
    expect(find.text('Grok'), findsOneWidget);
  });


  testWidgets('shows the main prompt composer for a configured local GGUF provider', (
    tester,
  ) async {
    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      return http.Response(
        jsonEncode({
          'providers': [
            {
              'id': 'local-gguf-test-model',
              'display_name': 'Test local GGUF',
              'provider_type': 'local',
              'endpoint': 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
              'enabled': true,
              'configuration': {
                'model_kind': 'gguf',
                'model_path': '/managed/models/test.gguf',
                'body': {
                  'model_path': '/managed/models/test.gguf',
                  'max_tokens': 512,
                },
              },
              'capabilities': ['chat', 'text-generation'],
            },
          ],
        }),
        200,
      );
    }));

    await tester.pumpWidget(_buildPanel());
    await tester.pumpAndSettle();

    await tester.tap(find.text('Test local GGUF').first);
    await tester.pumpAndSettle();

    expect(
      find.text(
        'This model is available in the provider selector above the main chat composer.',
      ),
      findsOneWidget,
    );
    expect(find.text('Request lifecycle'), findsOneWidget);
    expect(find.text('Runtime adapter for local providers is not available in this slice.'), findsNothing);
    expect(find.text('Run request'), findsOneWidget);
  });


  testWidgets(
    'shows discovered image and unknown models in specialty inventory without registering them',
    (tester) async {
      var postCount = 0;
      ProviderDefinitionService.setHttpClient(MockClient((request) async {
        if (request.method == 'GET') {
          return http.Response(jsonEncode({'providers': []}), 200);
        }
        if (request.method == 'POST') {
          postCount += 1;
          return http.Response(request.body, 201);
        }
        return http.Response('', 404);
      }));

      await tester.pumpWidget(_buildPanel(
        catalogLoader: () async => const [],
        managedLocalPackagesLoader: () async => {
          'packages': <Map<String, dynamic>>[],
          'folders': [
            {
              'model_id': 'local-folder:FLUX.2-klein-4B',
              'display_name': 'FLUX.2-klein-4B',
              'path': '/models/FLUX.2-klein-4B',
              'artifact_type': 'local_folder',
              'source_kind': 'managed_model_folder',
              'detected_capabilities': ['image-generation'],
              'runtime_state': 'unverified',
            },
            {
              'model_id': 'local-folder:unknown-model',
              'display_name': 'Unknown model',
              'path': '/models/unknown-model',
              'artifact_type': 'local_folder',
              'source_kind': 'managed_model_folder',
              'detected_capabilities': [],
              'runtime_state': 'unverified',
            },
          ],
        },
        downloadedImageModelsLoader: () async => {
          'models': <Map<String, dynamic>>[],
          'runtime_id': 'mlxgen_mlx',
        },
      ));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      await tester.tap(
        find.byKey(const ValueKey<String>('add-local-ai-provider')),
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 100));

      await tester.tap(
        find.byKey(const ValueKey<String>('model-specialty-sidebar-image')),
      );
      await tester.pump();
      final imageChoice = find.byKey(
        const ValueKey<String>(
          'local-provider-choice-local-inventory-local-folder-flux-2-klein-4b-image',
        ),
      );
      expect(imageChoice, findsOneWidget);

      final specialtyList = find.descendant(
        of: find.byKey(
          const ValueKey<String>('local-provider-specialty-sidebar'),
        ),
        matching: find.byType(Scrollable),
      );
      await tester.drag(specialtyList.first, const Offset(0, -900));
      await tester.pumpAndSettle();
      await tester.tap(
        find.byKey(const ValueKey<String>('model-specialty-sidebar-unclassified')),
      );
      await tester.pump();
      expect(
        find.byKey(
          const ValueKey<String>(
            'local-provider-choice-local-inventory-local-folder-unknown-model-unclassified',
          ),
        ),
        findsOneWidget,
      );

      await tester.drag(specialtyList.first, const Offset(0, 900));
      await tester.pumpAndSettle();
      await tester.tap(
        find.byKey(const ValueKey<String>('model-specialty-sidebar-image')),
      );
      await tester.pump();
      await tester.tap(imageChoice);
      await tester.pump();
      expect(postCount, 0);
      expect(
        find.textContaining('no verified Provider runtime adapter'),
        findsOneWidget,
      );
    },
  );

  testWidgets('shows typed MLX-Gen Providers with enable and remove actions', (
    tester,
  ) async {
    addTearDown(ProviderDefinitionService.resetHttpClient);
    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      return http.Response(jsonEncode({'providers': []}), 200);
    }));

    await tester.pumpWidget(_buildPanel(
      catalogLoader: () async => const [],
      imageGenerationProvidersLoader: () async => [
        {
          'provider_id': 'mlxgen-image-provider-1',
          'display_name': 'FLUX.2 Klein',
          'runtime_id': 'mlxgen_mlx',
          'model_id': 'model-1',
          'repo_id': 'local-folder:FLUX.2-klein',
          'revision': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
          'runtime_fingerprint': 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
          'model_fingerprint': 'cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc',
          'enabled': false,
        },
      ],
    ));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('FLUX.2 Klein'), findsOneWidget);
    expect(
      find.textContaining('Image Generation · MLX-Gen · Disabled'),
      findsOneWidget,
    );

    await tester.tap(find.byType(PopupMenuButton<String>));
    await tester.pumpAndSettle();
    expect(find.text('Enable'), findsOneWidget);
    expect(find.text('Remove'), findsOneWidget);
  });

}
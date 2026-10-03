import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';

import 'package:desktop/screens/provider_panel.dart';
import 'package:desktop/services/provider_definition_service.dart';
import 'package:desktop/webviews/ai_webview_manager.dart';

Widget _buildPanel() => ChangeNotifierProvider(
      create: (_) => AIWebViewManager(),
      child: const MaterialApp(home: ProviderPanel()),
    );

void main() {
  tearDown(ProviderDefinitionService.resetHttpClient);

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
                  'catalog_schema_version': 1,
                  'capability_profile': {
                    'source': 'bundled',
                    'version': 1,
                    'capabilities': ['text-generation'],
                  },
                },
                'capabilities': ['text-generation'],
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

    await tester.pumpWidget(_buildPanel());
    await tester.pumpAndSettle();

    for (var attempt = 0; attempt < 20; attempt++) {
      await tester.runAsync(
        () => Future<void>.delayed(const Duration(milliseconds: 100)),
      );
      await tester.pump();

      final button = tester.widget<IconButton>(
        find.ancestor(
          of: find.byTooltip('Add from bundled Web catalog'),
          matching: find.byType(IconButton),
        ),
      );
      if (button.onPressed != null) break;
      if (attempt == 19) {
        fail('Bundled Web catalog did not finish loading');
      }
    }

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
    expect(createdPayload!['capabilities'], ['text-generation']);
    expect(createdPayload!['configuration'], {
      'catalog_provider_id': 'chatgpt',
      'catalog_schema_version': 1,
      'capability_profile': {
        'source': 'bundled',
        'version': 1,
        'capabilities': ['text-generation'],
      },
    });
    expect(find.text('ChatGPT'), findsOneWidget);
  });
}

import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';

import 'package:desktop/screens/provider_panel.dart';
import 'package:desktop/services/provider_definition_service.dart';
import 'package:desktop/webviews/ai_webview_manager.dart';

class _FakeAIWebViewManager extends AIWebViewManager {
  @override
  Widget buildView(
    String provider,
    String url, {
    bool hidden = false,
    bool authenticated = false,
    Map<String, dynamic>? interactionConfiguration,
  }) {
    return const SizedBox(
      key: ValueKey<String>('fake-provider-webview'),
    );
  }
}

Widget _buildNavigationHarness() {
  return ChangeNotifierProvider<AIWebViewManager>(
    create: (_) => _FakeAIWebViewManager(),
    child: MaterialApp(
      home: Scaffold(
        body: Builder(
          builder: (context) => Center(
            child: FilledButton(
              key: const ValueKey<String>('open-provider-panel'),
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const ProviderPanel(),
                  ),
                );
              },
              child: const Text('Open providers'),
            ),
          ),
        ),
      ),
    ),
  );
}

void main() {
  tearDown(ProviderDefinitionService.resetHttpClient);

  testWidgets(
    'provider request input survives provider panel route teardown',
    (tester) async {
      ProviderDefinitionService.setHttpClient(MockClient((request) async {
        return http.Response(
          jsonEncode({
            'providers': [
              {
                'id': 'test-provider',
                'display_name': 'Test Provider',
                'provider_type': 'web',
                'endpoint': 'https://example.com',
                'enabled': true,
                'configuration': <String, dynamic>{},
              },
            ],
          }),
          200,
        );
      }));

      await tester.pumpWidget(_buildNavigationHarness());
      await tester.tap(find.byKey(const ValueKey<String>('open-provider-panel')));
      await tester.pumpAndSettle();

      await tester.tap(find.text('Test Provider'));
      await tester.pump();

      expect(
        find.byType(TextField),
        findsOneWidget,
      );

      await tester.tap(
        find.byKey(const ValueKey<String>('provider-panel-back-button')),
      );
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.text('Open providers'), findsOneWidget);
    },
  );
}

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

  testWidgets('shows empty provider state for a fresh installation', (tester) async {
    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      return http.Response(jsonEncode({'providers': []}), 200);
    }));

    await tester.pumpWidget(_buildPanel());
    await tester.pumpAndSettle();

    expect(find.text('No providers configured.\nUse + to add your first provider.'), findsOneWidget);
    expect(find.byKey(const ValueKey<String>('provider-panel-back-button')), findsOneWidget);
  });

  testWidgets('renders configured dynamic provider without hard-coded entries', (tester) async {
    ProviderDefinitionService.setHttpClient(MockClient((request) async {
      return http.Response(jsonEncode({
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
      }), 200);
    }));

    await tester.pumpWidget(_buildPanel());
    await tester.pumpAndSettle();

    expect(find.text('Google AI Studio'), findsOneWidget);
    expect(find.textContaining('google_ai_studio'), findsNothing);
  });
}

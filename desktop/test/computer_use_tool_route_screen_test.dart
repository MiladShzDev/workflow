import 'dart:convert';

import 'package:desktop/screens/computer_use_tool_route_screen.dart';
import 'package:desktop/services/provider_definition_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('mediator opt-in saves exact separate Provider and model binding', (
    tester,
  ) async {
    final primaryConfiguration = <String, dynamic>{
      'protocol': 'openai_chat_completions',
      'model_id': 'primary-model',
    };
    Map<String, dynamic>? savedBody;
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        if (request.method == 'GET') {
          expect(request.url.path, '/api/v1/provider-definitions');
          expect(request.url.queryParameters['include_disabled'], 'false');
          return http.Response(
            jsonEncode({
              'providers': [
                {
                  'id': 'primary',
                  'display_name': 'Primary Model',
                  'provider_type': 'api',
                  'enabled': true,
                  'capabilities': ['chat'],
                  'configuration': primaryConfiguration,
                },
                {
                  'id': 'mediator',
                  'display_name': 'Mediator Model',
                  'provider_type': 'api',
                  'enabled': true,
                  'capabilities': ['text-generation'],
                  'configuration': {
                    'protocol': 'anthropic_messages',
                    'model_id': 'mediator-model',
                  },
                },
              ],
            }),
            200,
          );
        }
        if (request.method == 'PATCH') {
          savedBody = jsonDecode(request.body) as Map<String, dynamic>;
          primaryConfiguration
            ..clear()
            ..addAll(savedBody!['configuration'] as Map<String, dynamic>);
          return http.Response(jsonEncode({'id': 'primary'}), 200);
        }
        return http.Response('Not found', 404);
      }),
    );
    addTearDown(ProviderDefinitionService.resetHttpClient);

    await tester.pumpWidget(
      const MaterialApp(home: ComputerUseToolRouteScreen()),
    );
    await tester.pumpAndSettle();

    final optIn = find.byKey(
      const ValueKey<String>('computer-use-mediator-opt-in'),
    );
    expect(optIn, findsOneWidget);
    await tester.tap(optIn);
    await tester.pumpAndSettle();

    final mediatorSelector = find.byKey(
      const ValueKey<String>('computer-use-mediator-provider'),
    );
    expect(mediatorSelector, findsOneWidget);
    await tester.tap(mediatorSelector);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Mediator Model · mediator-model').last);
    await tester.pumpAndSettle();

    await tester.tap(
      find.byKey(const ValueKey<String>('computer-use-mediator-save')),
    );
    await tester.pumpAndSettle();

    final selection =
        savedBody?['configuration']?['computer_use_mediator'] as Map?;
    expect(selection?['enabled'], isTrue);
    expect(selection?['provider_id'], 'mediator');
    expect(selection?['model_id'], 'mediator-model');
    expect(selection?['config_revision'], startsWith('cu-i7-'));
    expect(
      find.textContaining('The active route is not inferred'),
      findsOneWidget,
    );
  });
}

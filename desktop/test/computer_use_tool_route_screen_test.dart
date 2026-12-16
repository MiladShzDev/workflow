import 'package:desktop/screens/computer_use_tool_route_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  void useTallTestViewport(WidgetTester tester) {
    tester.view.physicalSize = const Size(1200, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
  }

  testWidgets('mediator opt-in saves exact separate Provider and model binding', (
    tester,
  ) async {
    useTallTestViewport(tester);
    final providers = <Map<String, dynamic>>[
      {
        'id': 'primary',
        'display_name': 'Primary Model',
        'provider_type': 'api',
        'enabled': true,
        'capabilities': ['chat'],
        'configuration': {
          'protocol': 'openai_chat_completions',
          'model_id': 'primary-model',
        },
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
    ];
    Map<String, dynamic>? savedConfiguration;

    await tester.pumpWidget(
      MaterialApp(
        home: ComputerUseToolRouteScreen(
          loadProviders: () async => providers,
          updateProvider: (providerId, configuration) async {
            expect(providerId, 'primary');
            savedConfiguration = Map<String, dynamic>.from(configuration);
            providers[0]['configuration'] = savedConfiguration;
            return {'id': providerId};
          },
        ),
      ),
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
        savedConfiguration?['computer_use_mediator'] as Map?;
    expect(selection?['enabled'], isTrue);
    expect(selection?['provider_id'], 'mediator');
    expect(selection?['model_id'], 'mediator-model');
    expect(selection?['config_revision'], startsWith('cu-i7-'));
    expect(
      find.textContaining('The active route is not inferred'),
      findsOneWidget,
    );
  });

  testWidgets('shows a recoverable error when Provider loading fails', (
    tester,
  ) async {
    useTallTestViewport(tester);
    await tester.pumpWidget(
      MaterialApp(
        home: ComputerUseToolRouteScreen(
          loadProviders: () async => throw Exception('test failure'),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(
      find.text('Provider configuration could not be loaded.'),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey<String>('computer-use-mediator-opt-in')),
      findsOneWidget,
    );
  });
}

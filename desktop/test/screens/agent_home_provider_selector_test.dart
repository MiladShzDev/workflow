import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/main.dart' show AgentHome;

void main() {
  testWidgets('main chat exposes active providers in its compact selector', (tester) async {
    final view = tester.view;
    final oldSize = view.physicalSize;
    final oldRatio = view.devicePixelRatio;
    addTearDown(() {
      view.physicalSize = oldSize;
      view.devicePixelRatio = oldRatio;
    });
    view.physicalSize = const Size(1440, 1000);
    view.devicePixelRatio = 1;
    final controller = TextEditingController();
    addTearDown(controller.dispose);
    String? selected;
    final providers = <Map<String, dynamic>>[
      {'id': 'web-alpha', 'display_name': 'Web Alpha', 'provider_type': 'web', 'enabled': true},
      {'id': 'local-model', 'display_name': 'Local Model', 'provider_type': 'local', 'enabled': true},
    ];

    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: AgentHome(
          connected: true,
          conversationMessages: const [],
          conversationLoading: false,
          conversationError: null,
          onRetryConversation: null,
          controller: controller,
          onSend: () {},
          onCancel: () {},
          taskRunning: false,
          activeProgress: const [],
          providers: providers,
          selectedProviderId: 'web-alpha',
          providersLoading: false,
          onProviderChanged: (value) => selected = value,
          onRefreshProviders: () {},
        ),
      ),
    ));

    final selector = find.byKey(const ValueKey<String>('chat-provider-selector'));
    expect(selector, findsOneWidget);
    expect(find.text('Web Alpha'), findsOneWidget);
    await tester.tap(selector);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('Local Model').last, findsOneWidget);
    await tester.tap(find.text('Local Model').last);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 300));
    expect(selected, 'local-model');
  });

  testWidgets('main chat explains how to add a provider when none are active', (tester) async {
    final controller = TextEditingController();
    addTearDown(controller.dispose);

    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        body: AgentHome(
          connected: true,
          conversationMessages: const [],
          conversationLoading: false,
          conversationError: null,
          onRetryConversation: null,
          controller: controller,
          onSend: () {},
          onCancel: () {},
          taskRunning: false,
          activeProgress: const [],
          providers: const [],
          selectedProviderId: null,
          providersLoading: false,
          onProviderChanged: (_) {},
          onRefreshProviders: () {},
        ),
      ),
    ));

    expect(find.byKey(const ValueKey<String>('chat-provider-empty-guidance')), findsOneWidget);
    expect(find.text('No active providers. Add or enable one in Settings → Providers.'), findsOneWidget);
  });
}

import 'package:desktop/widgets/managed_runtime_activation_panel.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Widget buildPanel({
    Map<String, dynamic>? status,
    List<Map<String, dynamic>> installed = const [
      {'runtime_id': 'stable-diffusion.cpp', 'version': '1.2.3'},
    ],
    void Function(Map<String, dynamic>)? onActivate,
  }) {
    return MaterialApp(
      home: Scaffold(
        body: ManagedRuntimeActivationPanel(
          installedRuntimes: installed,
          activationStatus: status,
          busy: false,
          onActivate: onActivate ?? (_) {},
          onRollback: () {},
        ),
      ),
    );
  }

  testWidgets(
    'keeps installed runtimes and disabled Activate visible when status is unavailable',
    (tester) async {
      await tester.pumpWidget(buildPanel());

      expect(find.text('Managed Runtime Activation'), findsOneWidget);
      expect(find.text('stable-diffusion.cpp · 1.2.3'), findsOneWidget);
      expect(find.text('Activate'), findsOneWidget);
      expect(
        tester
            .widget<OutlinedButton>(
              find.widgetWithText(OutlinedButton, 'Activate'),
            )
            .onPressed,
        isNull,
      );
      expect(find.textContaining('trusted activation configuration'), findsOneWidget);
    },
  );

  testWidgets(
    'enables Activate only for exact runtime identities in activation profile',
    (tester) async {
      Map<String, dynamic>? selected;
      await tester.pumpWidget(
        buildPanel(
          status: {
            'active_runtime': null,
            'installed_runtimes': [
              {'runtime_id': 'stable-diffusion.cpp', 'version': '1.2.3'},
            ],
            'rollback_available': false,
          },
          onActivate: (runtime) => selected = runtime,
        ),
      );

      await tester.tap(find.widgetWithText(OutlinedButton, 'Activate'));
      expect(selected?['runtime_id'], 'stable-diffusion.cpp');
      expect(selected?['version'], '1.2.3');
    },
  );

  testWidgets(
    'does not enable Activate for runtimes outside the active profile',
    (tester) async {
      await tester.pumpWidget(
        buildPanel(
          status: {
            'active_runtime': null,
            'installed_runtimes': [
              {'runtime_id': 'llama.cpp-cli', 'version': '0.1.0'},
            ],
            'rollback_available': false,
          },
        ),
      );

      expect(
        tester
            .widget<OutlinedButton>(
              find.widgetWithText(OutlinedButton, 'Activate'),
            )
            .onPressed,
        isNull,
      );
      expect(find.textContaining('outside the current activation profile'), findsOneWidget);
    },
  );

  testWidgets('marks the exact active runtime and prevents redundant activation', (
    tester,
  ) async {
    await tester.pumpWidget(
      buildPanel(
        status: {
          'active_runtime': {
            'runtime_id': 'stable-diffusion.cpp',
            'version': '1.2.3',
          },
          'installed_runtimes': [
            {'runtime_id': 'stable-diffusion.cpp', 'version': '1.2.3'},
          ],
          'rollback_available': false,
        },
      ),
    );

    expect(find.text('Active'), findsOneWidget);
    expect(
      tester
          .widget<OutlinedButton>(
            find.widgetWithText(OutlinedButton, 'Active'),
          )
          .onPressed,
      isNull,
    );
  });
}

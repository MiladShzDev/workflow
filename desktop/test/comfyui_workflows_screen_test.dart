import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/screens/comfyui_workflows_screen.dart';

void main() {
  testWidgets('shows unavailable state without inventing a process binding', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => {
            'available': false,
            'supported_tasks': ['image', 'video'],
            'execution_mode': 'unavailable',
            'process_lifecycle': 'not_reported',
            'custom_nodes_disclosure': null,
          },
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('ComfyUI Product is not configured'), findsOneWidget);
    expect(find.textContaining('cannot attach to an arbitrary PID'), findsOneWidget);
    expect(find.textContaining('image, video'), findsOneWidget);
  });

  testWidgets('shows Trusted Local disclosure before any workflow dispatch', (tester) async {
    const disclosure =
        'Custom Nodes run with the current user privileges; no sandbox or filesystem confinement.';
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => {
            'available': true,
            'supported_tasks': ['image', 'video'],
            'execution_mode': 'user_owned_trusted_local',
            'process_lifecycle': 'user_owned_not_managed',
            'custom_nodes_disclosure': disclosure,
          },
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('ComfyUI Product is available'), findsOneWidget);
    expect(find.text('Trusted Local execution disclosure'), findsOneWidget);
    expect(find.text(disclosure), findsOneWidget);
    expect(find.textContaining('image, video'), findsOneWidget);
  });

  testWidgets('refreshes status on explicit request', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async {
            calls++;
            return {
              'available': false,
              'supported_tasks': ['image', 'video'],
              'execution_mode': 'unavailable',
              'process_lifecycle': 'not_reported',
              'custom_nodes_disclosure': null,
            };
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(calls, 1);

    await tester.tap(find.byKey(const ValueKey('comfyui-status-refresh')));
    await tester.pumpAndSettle();
    expect(calls, 2);
  });
}

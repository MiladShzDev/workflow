import 'package:desktop/widgets/conversation_timeline.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final operationId = '1' * 32;

  testWidgets('renders Workspace approval separately from Computer Use',
      (tester) async {
    String? selectedDecision;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [],
            workspaceOperations: [
              {
                'operation_id': operationId,
                'request_id': 'request-workspace-1',
                'conversation_id': 'c' * 32,
                'approval_id': 'a' * 32,
                'operation_digest': 'b' * 64,
                'status': 'awaiting_user_approval',
                'envelope': {
                  'intent': 'Create a bounded source file',
                  'deadline_seconds': 90,
                  'actions': [
                    {
                      'action_type': 'WRITE_FILE',
                      'parameters': {'path': 'src/new.py', 'content': 'print(1)'},
                    },
                  ],
                },
              },
            ],
            onWorkspaceOperationDecision: (_, decision) async {
              selectedDecision = decision;
            },
          ),
        ),
      ),
    );

    expect(find.text('Workspace change approval'), findsOneWidget);
    expect(find.text('Create a bounded source file'), findsOneWidget);
    expect(find.textContaining('WRITE_FILE'), findsOneWidget);
    expect(find.text('Approve Workspace operation'), findsOneWidget);
    expect(find.text('Approve action'), findsNothing);

    await tester.tap(find.byKey(
      const ValueKey<String>('workspace-operation-approve-$operationId'),
    ));
    await tester.pumpAndSettle();
    expect(selectedDecision, 'approved');
  });

  testWidgets('renders the exact fixed pytest target and no action execution',
      (tester) async {
    String? selectedDecision;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [],
            workspaceOperations: [
              {
                'operation_id': operationId,
                'request_id': 'request-workspace-2',
                'conversation_id': 'c' * 32,
                'approval_id': 'a' * 32,
                'operation_digest': 'b' * 64,
                'status': 'awaiting_user_approval',
                'envelope': {
                  'operation_kind': 'workspace_tests',
                  'intent': 'Run approved Python tests',
                  'deadline_seconds': 60,
                  'actions': [],
                  'test_plan': {
                    'profile': 'python_pytest',
                    'target': 'backend/tests/test_example.py',
                  },
                },
              },
            ],
            onWorkspaceOperationDecision: (_, decision) async {
              selectedDecision = decision;
            },
          ),
        ),
      ),
    );

    expect(find.text('Execution profile: fixed Python / pytest'), findsOneWidget);
    expect(find.text('Target: backend/tests/test_example.py'), findsOneWidget);
    expect(find.text('Approve Workspace operation'), findsOneWidget);
    await tester.tap(find.byKey(
      const ValueKey<String>('workspace-operation-reject-$operationId'),
    ));
    await tester.pumpAndSettle();
    expect(selectedDecision, 'rejected');
  });

  testWidgets('hides decision controls for a non-pending Workspace Operation',
      (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ConversationTimeline(
            messages: const [],
            workspaceOperations: [
              {
                'operation_id': operationId,
                'status': 'outcome_unknown',
                'envelope': {
                  'intent': 'A prior operation has an unknown outcome',
                  'actions': [],
                },
              },
            ],
          ),
        ),
      ),
    );

    expect(find.text('نتیجه نامشخص؛ اجرای مجدد خودکار ممنوع است'),
        findsOneWidget);
    expect(find.text('Approve Workspace operation'), findsNothing);
    expect(find.text('Reject'), findsNothing);
  });
}

import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/agent_shell_navigation.dart';
import 'package:desktop/screens/project_overview.dart';
import 'package:desktop/services/project_service.dart';

class _FakeClient extends http.BaseClient {
  final List<http.Response> responses;
  final List<http.BaseRequest> requests = [];
  _FakeClient(this.responses);

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);
    final response = responses.removeAt(0);
    return http.StreamedResponse(Stream<List<int>>.value(response.bodyBytes), response.statusCode, headers: response.headers, request: request);
  }
}

http.Response _json(Map<String, dynamic> value, {int statusCode = 200}) => http.Response(
      jsonEncode(value),
      statusCode,
      headers: {'content-type': 'application/json'},
    );

void main() {
  tearDown(ProjectService.resetHttpClient);

  testWidgets('desktop shell exposes project navigation entry point', (tester) async {
    await tester.pumpWidget(MaterialApp(home: AgentShellNavigation(child: const Scaffold(body: Text('Agent shell')))));
    expect(find.byKey(const ValueKey<String>('projects-button')), findsOneWidget);
    expect(find.byIcon(Icons.folder_special_outlined), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey<String>('projects-button')));
    await tester.pumpAndSettle();
    expect(find.byType(ProjectOverviewScreen), findsOneWidget);
  });

  testWidgets('project overview preserves canonical project id and does not infer verification', (tester) async {
    final client = _FakeClient([
      _json({'success': true, 'projects': [
        {'id': 'project-1', 'name': 'Example Project', 'workspace_id': 'workspace-1', 'mission_id': 'mission-1', 'objective': 'Build example'},
      ]}),
      _json({
        'success': true,
        'project_id': 'project-1',
        'project': {
          'project': {'name': 'Example Project', 'workspace_id': 'workspace-1', 'mission_id': 'mission-1', 'objective': 'Build example'},
          'tasks': [],
          'decisions': [],
          'files_changed': [],
          'provider_history': [],
          'updated_at': '2026-09-28T00:00:00Z',
        },
        'plan': {
          'plan_id': 'plan-1',
          'phases': [],
          'batches': [],
          'architecture_plan': {'technology_selections': []},
        },
        'task_graph': {'tasks': []},
        'tasks': [
          {'id': 'task-1', 'title': 'Create files', 'description': 'Create files', 'status': 'pending', 'depends_on': []},
        ],
        'lifecycle': {'status': 'planning_review_required'},
        'execution': {'status': 'not_started', 'current_phase_id': null, 'current_batch_id': null, 'active_task_id': null, 'recovery_attempts': 0},
        'verification': null,
        'provider_history': [],
        'decisions': [],
        'activity': [],
      }),
    ]);
    ProjectService.setHttpClient(client);

    await tester.pumpWidget(const MaterialApp(home: ProjectOverviewScreen()));
    await tester.pumpAndSettle();

    expect(find.text('Example Project'), findsWidgets);
    expect(find.text('Project ID: project-1'), findsOneWidget);
    expect(find.text('Build example'), findsOneWidget);
    expect(find.text('Create files'), findsOneWidget);
    expect(find.text('Plan ID: plan-1'), findsOneWidget);
    expect(find.text('Lifecycle: planning_review_required'), findsOneWidget);
    expect(find.text('Resume Build'), findsOneWidget);
    expect(find.text('Verification evidence is unavailable from the canonical project payload.'), findsOneWidget);
    expect(client.requests.map((r) => r.url.path).toList(), ['/api/v1/project', '/api/v1/project/project-1']);
  });

  testWidgets('project overview distinguishes backend failure from an empty project list', (tester) async {
    ProjectService.setHttpClient(_FakeClient([
      _json({'success': false, 'status': 'unavailable'}, statusCode: 503),
    ]));

    await tester.pumpWidget(const MaterialApp(home: ProjectOverviewScreen()));
    await tester.pumpAndSettle();

    expect(find.text('Project data is unavailable'), findsOneWidget);
    expect(find.text('No projects available'), findsNothing);
    expect(find.text('Retry'), findsOneWidget);
  });

  testWidgets('project overview does not leave detail pane in loading state after failure', (tester) async {
    ProjectService.setHttpClient(_FakeClient([
      _json({'success': true, 'projects': [
        {'id': 'project-1', 'name': 'Example Project'},
      ]}),
      _json({'success': false, 'status': 'not_found', 'project_id': 'project-1'}),
    ]));

    await tester.pumpWidget(const MaterialApp(home: ProjectOverviewScreen()));
    await tester.pumpAndSettle();

    expect(find.text('Project data is unavailable'), findsOneWidget);
    expect(find.text('Loading project context…'), findsNothing);
    expect(find.text('Retry'), findsOneWidget);
  });
}

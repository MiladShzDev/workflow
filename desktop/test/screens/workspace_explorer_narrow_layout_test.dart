import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/workspace_explorer.dart';
import 'package:desktop/services/workspace_service.dart';

class _WorkspaceHttpClient extends http.BaseClient {
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final body = jsonEncode({'files': <Map<String, String>>[]});
    return http.StreamedResponse(
      Stream<List<int>>.value(utf8.encode(body)),
      200,
      headers: const {'content-type': 'application/json'},
      request: request,
    );
  }
}

void main() {
  tearDown(WorkspaceService.resetHttpClient);

  testWidgets('renders narrow header without invalid Expanded parent data', (tester) async {
    WorkspaceService.setHttpClient(_WorkspaceHttpClient());

    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SizedBox(
            width: 100,
            child: WorkspaceExplorer(),
          ),
        ),
      ),
    );
    await tester.pump();

    expect(tester.takeException(), isNull);
    expect(find.byTooltip('File actions'), findsOneWidget);
    expect(find.byIcon(Icons.refresh), findsNothing);
  });
}

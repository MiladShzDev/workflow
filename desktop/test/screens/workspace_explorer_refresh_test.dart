import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:desktop/screens/workspace_explorer.dart';
import 'package:desktop/services/workspace_service.dart';

class _WorkspaceScanClient extends http.BaseClient {
  List<Map<String, String>> entries = [
    {'path': 'before.txt', 'type': 'file'},
  ];

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request.method == 'GET' &&
        request.url.path == '/api/v1/workspace/scan') {
      return http.StreamedResponse(
        Stream<List<int>>.value(
          utf8.encode(jsonEncode({'files': entries})),
        ),
        200,
        headers: {'content-type': 'application/json'},
        request: request,
      );
    }
    throw StateError(
      'Unexpected HTTP request: ${request.method} ${request.url}',
    );
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late _WorkspaceScanClient client;

  setUp(() {
    client = _WorkspaceScanClient();
    WorkspaceService.setHttpClient(client);
  });

  tearDown(() {
    WorkspaceService.resetHttpClient();
  });

  testWidgets('reloads file list when refresh token changes', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: WorkspaceExplorer(refreshToken: 0),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('before.txt'), findsOneWidget);
    expect(find.text('after.txt'), findsNothing);

    client.entries = [
      {'path': 'before.txt', 'type': 'file'},
      {'path': 'after.txt', 'type': 'file'},
    ];

    await tester.pumpWidget(
      const MaterialApp(
        home: WorkspaceExplorer(refreshToken: 1),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('after.txt'), findsOneWidget);
  });
}

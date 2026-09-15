import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:myagent/main.dart';

import '../test_helpers.dart';

class _ControlledWorkspaceClient extends http.BaseClient {
  final Map<String, Completer<http.Response>> readRequests = {};

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request.method == 'GET' &&
        request.url.path == '/api/v1/task') {
      return _response(
        request,
        <String, dynamic>{
          'success': true,
          'tasks': <dynamic>[],
          'count': 0,
          'offset': 0,
          'limit': 10,
        },
      );
    }

    if (request.method == 'GET' &&
        request.url.path == '/api/v1/workspace/scan') {
      return _response(
        request,
        <String, dynamic>{'files': <dynamic>[]},
      );
    }

    if (request.method == 'POST' &&
        request.url.path == '/api/v1/workspace/file/read') {
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      final path = body['path'] as String;
      final completer = Completer<http.Response>();
      readRequests[path] = completer;
      return completer.future.then((response) => response);
    }

    return _response(request, <String, dynamic>{});
  }

  Future<void> completeRead(String path, String content) async {
    final completer = readRequests[path];
    if (completer == null || completer.isCompleted) {
      throw StateError('No pending read request for $path');
    }
    completer.complete(
      http.Response(
        jsonEncode(<String, dynamic>{'content': content}),
        200,
      ),
    );
  }

  Future<void> closePendingReads() async {
    for (final completer in readRequests.values) {
      if (!completer.isCompleted) {
        completer.complete(http.Response('', 499));
      }
    }
  }

  http.StreamedResponse _response(
    http.BaseRequest request,
    Map<String, dynamic> payload,
  ) {
    final response = http.Response(
      jsonEncode(payload),
      200,
      request: request,
    );
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late _ControlledWorkspaceClient client;

  setUp(() {
    client = _ControlledWorkspaceClient();
    // The two services keep independent clients; the same controlled client is
    // sufficient because it is only used by this widget test.
    // TaskService.setHttpClient is intentionally not used here because the
    // production widget only needs an empty history response.
  });

  tearDown(() async {
    await client.closePendingReads();
  });

  testWidgets(
    'stale sidebar workspace file response cannot replace newer selection',
    (tester) async {
      tester.view.physicalSize = const Size(1400, 900);
      tester.view.devicePixelRatio = 1.0;

      // WorkspaceService is the dependency used by AgentShell for sidebar
      // file reads and by the nested WorkspaceExplorer for its initial scan.
      // TaskService is left on its normal client because history failure is
      // safely handled as an empty task list during startup.
      //
      // This test exercises AgentShell.openWorkspaceFile through the actual
      // sidebar callback rather than testing WorkspaceExplorer's own guard.
      final entries = <Map<String, dynamic>>[
        <String, dynamic>{'type': 'file', 'path': 'alpha.txt'},
        <String, dynamic>{'type': 'file', 'path': 'beta.txt'},
      ];

      // The test client must be installed before AgentShell is pumped.
      // WorkspaceService is imported lazily through main.dart, so use its
      // public test hook through the widget's runtime dependency.
      // ignore: invalid_use_of_visible_for_testing_member
      WorkspaceService.setHttpClient(client);

      await tester.pumpWidget(
        const MaterialApp(
          home: AgentShell(initialWorkspaceEntries: [
            {'type': 'file', 'path': 'alpha.txt'},
            {'type': 'file', 'path': 'beta.txt'},
          ]),
        ),
      );
      await tester.pump();

      await tester.tap(find.text('alpha.txt').first);
      await tester.pump();
      await tester.tap(find.text('beta.txt').first);
      await tester.pump();

      expect(client.readRequests.keys, containsAll(<String>{'alpha.txt', 'beta.txt'}));

      await client.completeRead('beta.txt', 'NEWER CONTENT');
      await tester.pump();

      expect(find.text('beta.txt'), findsWidgets);
      expect(find.text('NEWER CONTENT'), findsOneWidget);

      await client.completeRead('alpha.txt', 'STALE CONTENT');
      await tester.pump();

      expect(find.text('beta.txt'), findsWidgets);
      expect(find.text('NEWER CONTENT'), findsOneWidget);
      expect(find.text('STALE CONTENT'), findsNothing);

      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
      // ignore: invalid_use_of_visible_for_testing_member
      WorkspaceService.resetHttpClient();
    },
  );
}

import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:desktop/screens/workspace_explorer.dart';
import 'package:desktop/services/task_service.dart';
import 'package:desktop/services/workspace_service.dart';

class _ControlledWorkspaceClient extends http.BaseClient {
  final Map<String, Completer<http.Response>> readRequests = {};

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request.method == 'GET' && request.url.path == '/api/v1/task') {
      return _streamed(
        request,
        http.Response(
          jsonEncode(<String, dynamic>{
            'success': true,
            'tasks': <dynamic>[],
            'count': 0,
            'offset': 0,
            'limit': 10,
          }),
          200,
        ),
      );
    }

    if (request.method == 'GET' &&
        request.url.path == '/api/v1/workspace/scan') {
      return _streamed(
        request,
        http.Response(
          jsonEncode(<String, dynamic>{
            'files': <dynamic>[
              {'type': 'file', 'path': 'alpha.txt'},
              {'type': 'file', 'path': 'beta.txt'},
            ],
            'count': 2,
          }),
          200,
        ),
      );
    }

    if (request.method == 'POST' &&
        request.url.path == '/api/v1/workspace/file/read') {
      final body = jsonDecode((request as http.Request).body) as Map<String, dynamic>;
      final path = body['path'] as String;
      final completer = Completer<http.Response>();
      readRequests[path] = completer;
      final response = await completer.future;
      return _streamed(request, response);
    }

    throw StateError(
      'Unexpected HTTP request: ${request.method} ${request.url}',
    );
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
        headers: {'content-type': 'application/json'},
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

  static Future<http.StreamedResponse> _streamed(
    http.BaseRequest request,
    http.Response response,
  ) async {
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      reasonPhrase: response.reasonPhrase,
      request: request,
    );
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late _ControlledWorkspaceClient client;

  setUp(() {
    client = _ControlledWorkspaceClient();
    TaskService.setHttpClient(client);
    WorkspaceService.setHttpClient(client);
  });

  tearDown(() async {
    await client.closePendingReads();
    TaskService.resetHttpClient();
    WorkspaceService.resetHttpClient();
  });

  testWidgets(
    'stale workspace file response cannot replace newer selection',
    (tester) async {
      final view = tester.view;
      final originalPhysicalSize = view.physicalSize;
      final originalDevicePixelRatio = view.devicePixelRatio;
      addTearDown(() {
        view.physicalSize = originalPhysicalSize;
        view.devicePixelRatio = originalDevicePixelRatio;
      });
      view.physicalSize = const Size(1400, 900);
      view.devicePixelRatio = 1.0;

      await tester.pumpWidget(
        const MaterialApp(
          home: const Scaffold(
            body: WorkspaceExplorer(),
          ),
        ),
      );
      await tester.pump();

      await tester.tap(find.text('alpha.txt').first);
      await tester.pump();
      await tester.tap(find.text('beta.txt').first);
      await tester.pump();

      expect(
        client.readRequests.keys,
        containsAll(<String>{'alpha.txt', 'beta.txt'}),
      );

      await client.completeRead('beta.txt', 'NEWER CONTENT');
      await tester.pump();

      expect(find.text('NEWER CONTENT'), findsOneWidget);

      await client.completeRead('alpha.txt', 'STALE CONTENT');
      await tester.pump();

      expect(find.text('NEWER CONTENT'), findsOneWidget);
      expect(find.text('STALE CONTENT'), findsNothing);
    },
  );
}

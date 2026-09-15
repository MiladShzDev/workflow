import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:myagent/services/workspace_service.dart';

class _WorkspaceScanClient extends http.BaseClient {
  _WorkspaceScanClient(this.body);

  final String body;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request.method != 'GET' ||
        request.url.path != '/api/v1/workspace/scan') {
      throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
    }

    final bytes = utf8.encode(body);
    return http.StreamedResponse(
      Stream<List<int>>.value(bytes),
      200,
      headers: const {'content-type': 'application/json'},
      request: request,
    );
  }
}

void main() {
  tearDown(WorkspaceService.resetHttpClient);

  Future<List<Map<String, dynamic>>> scanWith(Object payload) async {
    WorkspaceService.setHttpClient(
      _WorkspaceScanClient(jsonEncode(payload)),
    );
    return WorkspaceService.scanWorkspace();
  }

  test('accepts and normalizes valid file entries', () async {
    final result = await scanWith({
      'files': [
        {'path': 'lib/main.dart', 'type': 'file', 'extra': 'ignored'},
        {'path': 'lib', 'type': 'directory'},
      ],
    });

    expect(result, equals([
      {'path': 'lib/main.dart', 'type': 'file'},
      {'path': 'lib', 'type': 'directory'},
    ]));
  });

  test('fails closed when an entry is not an object', () async {
    final result = await scanWith({
      'files': [
        {'path': 'lib/main.dart', 'type': 'file'},
        'invalid',
      ],
    });

    expect(result, isEmpty);
  });

  test('fails closed when path is missing, empty, or not a string', () async {
    for (final invalidEntry in [
      {'type': 'file'},
      {'path': '', 'type': 'file'},
      {'path': 123, 'type': 'file'},
    ]) {
      final result = await scanWith({'files': [invalidEntry]});
      expect(result, isEmpty);
    }
  });

  test('fails closed when type is missing or invalid', () async {
    for (final invalidEntry in [
      {'path': 'lib/main.dart'},
      {'path': 'lib/main.dart', 'type': 'link'},
      {'path': 'lib/main.dart', 'type': 123},
    ]) {
      final result = await scanWith({'files': [invalidEntry]});
      expect(result, isEmpty);
    }
  });

  test('fails closed instead of returning partial results', () async {
    final result = await scanWith({
      'files': [
        {'path': 'valid.dart', 'type': 'file'},
        {'path': 'broken', 'type': 'link'},
      ],
    });

    expect(result, isEmpty);
  });
}

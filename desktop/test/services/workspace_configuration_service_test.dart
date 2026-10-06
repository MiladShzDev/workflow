import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:desktop/services/workspace_service.dart';

class _WorkspaceConfigClient extends http.BaseClient {
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (request.method == 'GET' &&
        request.url.path == '/api/v1/workspace') {
      return http.StreamedResponse(
        Stream<List<int>>.value(utf8.encode(jsonEncode({
          'configured': true,
          'active_workspace': '/home/user/Active',
          'default_workspace': '/home/user/MyAgentWorkSpaces',
        }))),
        200,
        headers: const {'content-type': 'application/json'},
        request: request,
      );
    }
    if (request.method == 'PUT' &&
        request.url.path == '/api/v1/workspace/default') {
      return http.StreamedResponse(
        Stream<List<int>>.value(utf8.encode(jsonEncode({
          'success': true,
          'default_workspace': '/home/user/Custom',
        }))),
        200,
        headers: const {'content-type': 'application/json'},
        request: request,
      );
    }
    throw StateError('Unexpected HTTP request: ' + request.method + ' ' + request.url.toString());
  }
}

void main() {
  tearDown(WorkspaceService.resetHttpClient);

  test('loads active and default workspace configuration', () async {
    WorkspaceService.setHttpClient(_WorkspaceConfigClient());

    final result = await WorkspaceService.getWorkspaceConfig();

    expect(result?['active_workspace'], '/home/user/Active');
    expect(result?['default_workspace'], '/home/user/MyAgentWorkSpaces');
  });

  test('updates the default workspace through the configuration endpoint', () async {
    WorkspaceService.setHttpClient(_WorkspaceConfigClient());

    expect(await WorkspaceService.setDefaultWorkspace('/home/user/Custom'), isTrue);
  });
}

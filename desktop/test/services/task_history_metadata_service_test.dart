import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/task_service.dart';

class _HistoryFakeClient extends http.BaseClient {
  _HistoryFakeClient(this.response);

  final http.Response response;
  final List<http.BaseRequest> requests = [];

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request);
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

http.Response _json(Map<String, dynamic> payload, {int statusCode = 200}) =>
    http.Response(jsonEncode(payload), statusCode, headers: {'content-type': 'application/json'});

void main() {
  tearDown(TaskService.resetHttpClient);

  test('history update sends only editable metadata', () async {
    final client = _HistoryFakeClient(_json({'success': true, 'history': {'title': 'Renamed'}}));
    TaskService.setHttpClient(client);

    final result = await TaskService.updateHistoryMetadata(
      'request-1',
      title: 'Renamed',
      annotation: 'Reviewed',
      archived: true,
    );

    expect(result, true);
    expect(client.requests, hasLength(1));
    final request = client.requests.single as http.Request;
    expect(request.method, 'PATCH');
    expect(request.url.path, '/api/v1/task/request-1/history');
    expect(jsonDecode(request.body), {
      'title': 'Renamed',
      'annotation': 'Reviewed',
      'archived': true,
    });
  });

  test('history delete does not call execution deletion endpoint', () async {
    final client = _HistoryFakeClient(_json({'success': true}));
    TaskService.setHttpClient(client);

    final result = await TaskService.deleteHistoryMetadata('request-1');

    expect(result, true);
    expect(client.requests, hasLength(1));
    final request = client.requests.single;
    expect(request.method, 'DELETE');
    expect(request.url.path, '/api/v1/task/request-1/history');
    expect(request.url.path, isNot('/api/v1/task/request-1'));
  });

  test('history metadata rejects blank request identity locally', () async {
    final client = _HistoryFakeClient(_json({'success': true}));
    TaskService.setHttpClient(client);

    expect(await TaskService.updateHistoryMetadata('   ', title: 'x'), false);
    expect(await TaskService.deleteHistoryMetadata('   '), false);
    expect(client.requests, isEmpty);
  });
}

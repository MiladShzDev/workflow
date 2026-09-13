import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/screens/task_history_viewer.dart';
import 'package:desktop/services/task_service.dart';

class _FakeHttpClient extends http.BaseClient {
  _FakeHttpClient(this.handler);

  final Future<http.Response> Function(http.Request request) handler;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final response = await handler(http.Request(request.method, request.url));
    return http.StreamedResponse(
      Stream<List<int>>.fromIterable(<List<int>>[response.bodyBytes]),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

class _ControlledHttpClient extends http.BaseClient {
  _ControlledHttpClient(this.responses);

  final Map<String, Future<http.Response>> responses;
  final List<Uri> requests = <Uri>[];

  String _key(Uri url) =>
      '${url.path}?limit=${url.queryParameters['limit']}&offset=${url.queryParameters['offset']}'
      '${url.queryParameters['status'] == null ? '' : '&status=${url.queryParameters['status']}'}';

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    requests.add(request.url);
    final response = await responses[_key(request.url)]!;
    return http.StreamedResponse(
      Stream<List<int>>.fromIterable(<List<int>>[response.bodyBytes]),
      response.statusCode,
      headers: response.headers,
      request: request,
    );
  }
}

Map<String, dynamic> _historyTask({required String id, required String title}) =>
    <String, dynamic>{
      'id': id,
      'task': title,
      'title': title,
      'status': 'completed',
      'created_at': '2026-01-01T00:00:00Z',
    };

Map<String, dynamic> _historyResponse({
  required List<Map<String, dynamic>> tasks,
  int? count,
  int? offset,
}) => <String, dynamic>{
      'success': true,
      'tasks': tasks,
      'count': count ?? tasks.length,
      'offset': offset ?? 0,
      'limit': 10,
    };

http.Response _jsonResponse(Map<String, dynamic> body) => http.Response(
      jsonEncode(body),
      200,
      headers: <String, String>{'content-type': 'application/json'},
    );

String _historyKey({int offset = 0, String? status}) =>
    '/api/v1/task?limit=10&offset=$offset${status == null ? '' : '&status=$status'}';

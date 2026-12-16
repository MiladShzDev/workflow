import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;

import 'package:desktop/services/metrics_service.dart';

class _FakeHttpClient extends http.BaseClient {
  _FakeHttpClient(this._responses);

  final List<http.Response> _responses;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    if (_responses.isEmpty) {
      throw StateError('Unexpected HTTP request: ${request.method} ${request.url}');
    }

    final response = _responses.removeAt(0);
    return http.StreamedResponse(
      Stream<List<int>>.value(response.bodyBytes),
      response.statusCode,
      headers: response.headers,
      reasonPhrase: response.reasonPhrase,
      request: request,
    );
  }
}

http.Response _jsonResponse(Map<String, dynamic> payload) {
  return http.Response(
    jsonEncode(payload),
    200,
    headers: {'content-type': 'application/json'},
  );
}

Map<String, dynamic> _validMetrics() {
  return {
    'total_requests': 12,
    'completed_requests': 8,
    'failed_requests': 2,
    'cancelled_requests': 1,
    'queued_requests': 0,
    'running_requests': 1,
    'average_duration_seconds': 2.5,
  };
}

void main() {
  tearDown(MetricsService.resetHttpClient);

  test('accepts the complete backend metrics contract', () async {
    MetricsService.setHttpClient(
      _FakeHttpClient([
        _jsonResponse({'success': true, 'metrics': _validMetrics()}),
      ]),
    );

    final result = await MetricsService.getRequestMetrics();

    expect(result, equals(_validMetrics()));
  });

  test('fails closed when a required metric is missing', () async {
    final metrics = _validMetrics()..remove('queued_requests');
    MetricsService.setHttpClient(
      _FakeHttpClient([
        _jsonResponse({'success': true, 'metrics': metrics}),
      ]),
    );

    expect(await MetricsService.getRequestMetrics(), isNull);
  });

  test('fails closed when a count has the wrong type', () async {
    final metrics = _validMetrics()..['completed_requests'] = '8';
    MetricsService.setHttpClient(
      _FakeHttpClient([
        _jsonResponse({'success': true, 'metrics': metrics}),
      ]),
    );

    expect(await MetricsService.getRequestMetrics(), isNull);
  });

  test('fails closed when average duration has the wrong type', () async {
    final metrics = _validMetrics()..['average_duration_seconds'] = '2.5';
    MetricsService.setHttpClient(
      _FakeHttpClient([
        _jsonResponse({'success': true, 'metrics': metrics}),
      ]),
    );

    expect(await MetricsService.getRequestMetrics(), isNull);
  });
}

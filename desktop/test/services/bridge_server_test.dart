import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:shelf/shelf.dart';

import 'package:desktop/services/bridge_server.dart';

Future<Response> _request({
  required String method,
  required String path,
  String body = '',
}) {
  return BridgeServer.handle(
    Request(
      method,
      Uri.parse('http://127.0.0.1:9876$path'),
      body: body,
    ),
  );
}

Future<Map<String, dynamic>> _jsonBody(Response response) async {
  return jsonDecode(await response.readAsString()) as Map<String, dynamic>;
}

void main() {
  test('malformed JSON fails closed with bad request', () async {
    final response = await _request(
      method: 'POST',
      path: '/send',
      body: '{not-json',
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body, {'success': false, 'reason': 'invalid_json'});
  });

  test('non-object JSON payload is rejected without server error', () async {
    final response = await _request(
      method: 'POST',
      path: '/send',
      body: '[]',
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body, {'success': false, 'reason': 'invalid_request'});
  });

  test('missing request identity is rejected', () async {
    final response = await _request(
      method: 'POST',
      path: '/send',
      body: jsonEncode({
        'provider': 'chatgpt_web',
        'prompt': 'hello',
      }),
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body['success'], false);
    expect(body['reason'], 'invalid_request');
  });

  test('empty request identity is rejected', () async {
    final response = await _request(
      method: 'POST',
      path: '/send',
      body: jsonEncode({
        'provider': 'chatgpt_web',
        'prompt': 'hello',
        'request_id': '   ',
      }),
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body['success'], false);
  });

  test('unknown provider still returns explicit bridge failure', () async {
    final response = await _request(
      method: 'POST',
      path: '/send',
      body: jsonEncode({
        'provider': 'unknown-provider',
        'prompt': 'hello',
        'request_id': 'request-1',
      }),
    );

    expect(response.statusCode, 200);
    final body = await _jsonBody(response);
    expect(body['success'], false);
    expect(body['request_id'], 'request-1');
    expect(body['reason'], 'controller_not_found');
  });

  test('unsupported interaction kind fails closed at the HTTP bridge boundary', () async {
    final response = await _request(
      method: 'POST',
      path: '/send',
      body: jsonEncode({
        'provider': 'unknown-provider',
        'prompt': 'hello',
        'request_id': 'request-unsupported-kind',
        'interaction_kind': 'future_mode',
      }),
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body, {
      'success': false,
      'reason': 'unsupported_interaction_kind',
    });
  });

  test('retired classifier and response-only modes fail for cloud providers', () async {
    for (final kind in ['semantic_admission', 'chat', 'question']) {
      final response = await _request(
        method: 'POST',
        path: '/send',
        body: jsonEncode({
          'provider': 'chatgpt_web',
          'prompt': 'hello',
          'request_id': 'request-$kind',
          'interaction_kind': kind,
        }),
      );

      expect(response.statusCode, 400);
      expect(await _jsonBody(response), {
        'success': false,
        'reason': 'unsupported_interaction_kind',
      });
    }
  });

  test('non-target WebView providers retain legacy interaction modes', () async {
    for (final kind in ['semantic_admission', 'chat', 'question']) {
      final response = await _request(
        method: 'POST',
        path: '/send',
        body: jsonEncode({
          'provider': 'mistral-le-chat',
          'prompt': 'hello',
          'request_id': 'non-target-$kind',
          'interaction_kind': kind,
        }),
      );

      expect(response.statusCode, 200);
      final body = await _jsonBody(response);
      expect(body['success'], isFalse);
      expect(body['reason'], 'controller_not_found');
    }
  });

  test('explicit Project planning remains an active bridge mode', () async {
    final response = await _request(
      method: 'POST',
      path: '/send',
      body: jsonEncode({
        'provider': 'chatgpt_web',
        'prompt': 'plan this project',
        'request_id': 'request-planning',
        'interaction_kind': 'planning',
      }),
    );

    expect(response.statusCode, 200);
    final body = await _jsonBody(response);
    expect(body['success'], false);
    expect(body['request_id'], 'request-planning');
    expect(body['reason'], 'controller_not_found');
  });

  test('response endpoint rejects missing provider explicitly', () async {
    final response = await _request(
      method: 'GET',
      path: '/response',
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body['success'], false);
    expect(body['reason'], 'invalid_provider');
  });

  test('response endpoint does not claim success when no provider response exists', () async {
    final response = await _request(
      method: 'GET',
      path: '/response?provider=unknown-provider',
    );

    expect(response.statusCode, 200);
    final body = await _jsonBody(response);
    expect(body['success'], false);
    expect(body['provider'], 'unknown-provider');
    expect(body['reason'], 'response_not_available');
    expect(body['response'], '');
  });

  test('cancel endpoint rejects malformed payload', () async {
    final response = await _request(
      method: 'POST',
      path: '/cancel',
      body: '[]',
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body, {'success': false, 'reason': 'invalid_request'});
  });

  test('cancel endpoint rejects missing request identity', () async {
    final response = await _request(
      method: 'POST',
      path: '/cancel',
      body: jsonEncode({}),
    );

    expect(response.statusCode, 400);
    final body = await _jsonBody(response);
    expect(body['success'], false);
    expect(body['reason'], 'invalid_request');
  });

  test('cancel endpoint reports pending cancellation for inactive request', () async {
    final response = await _request(
      method: 'POST',
      path: '/cancel',
      body: jsonEncode({'request_id': 'inactive-request'}),
    );

    expect(response.statusCode, 200);
    final body = await _jsonBody(response);
    expect(body['success'], true);
    expect(body['request_id'], 'inactive-request');
    expect(body['status'], 'cancellation_pending');
    expect(body.containsKey('reason'), false);
  });
}

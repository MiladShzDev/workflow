import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:shelf/shelf.dart';
import 'package:shelf/shelf_io.dart' as shelf_io;

import 'webview_bridge_service.dart';

class BridgeServer {
  static HttpServer? _server;

  static Future<void> start() async {
    if (_server != null) {
      return;
    }

    final handler = const Pipeline()
        .addMiddleware(logRequests())
        .addHandler(handle);

    _server = await shelf_io.serve(handler, '127.0.0.1', 9876);
  }

  static Future<Response> handle(Request request) async {
    if (request.method == 'POST' && request.url.path == 'send') {
      try {
        final body = await request.readAsString();
        final decoded = jsonDecode(body);

        if (decoded is! Map<String, dynamic>) {
          return _badRequest('invalid_request');
        }

        final provider = decoded['provider'];
        final prompt = decoded['prompt'];
        final requestId = decoded['request_id'];
        final interactionKind = decoded['interaction_kind'] ?? 'execution';

        if (provider is! String ||
            prompt is! String ||
            requestId is! String ||
            interactionKind is! String ||
            provider.trim().isEmpty ||
            requestId.trim().isEmpty ||
            interactionKind.trim().isEmpty) {
          return _badRequest('invalid_request');
        }

        final result = await WebViewBridgeService.send(
          provider,
          prompt,
          requestId,
          interactionKind: interactionKind,
        );

        return Response.ok(
          jsonEncode(result),
          headers: {'Content-Type': 'application/json'},
        );
      } on FormatException {
        return _badRequest('invalid_json');
      } catch (error) {
        return Response.internalServerError(
          body: jsonEncode({'success': false, 'reason': error.toString()}),
          headers: {'Content-Type': 'application/json'},
        );
      }
    }

    if (request.method == 'POST' && request.url.path == 'cancel') {
      try {
        final body = await request.readAsString();
        final decoded = jsonDecode(body);

        if (decoded is! Map<String, dynamic>) {
          return _badRequest('invalid_request');
        }

        final requestId = decoded['request_id'];
        if (requestId is! String || requestId.trim().isEmpty) {
          return _badRequest('invalid_request');
        }

        final cancelled = WebViewBridgeService.cancel(requestId);
        if (!cancelled) {
          return Response.ok(
            jsonEncode({
              'success': false,
              'request_id': requestId,
              'reason': 'request_not_active',
            }),
            headers: {'Content-Type': 'application/json'},
          );
        }

        return Response.ok(
          jsonEncode({
            'success': true,
            'request_id': requestId,
            'status': 'cancelled',
          }),
          headers: {'Content-Type': 'application/json'},
        );
      } on FormatException {
        return _badRequest('invalid_json');
      } catch (error) {
        return Response.internalServerError(
          body: jsonEncode({'success': false, 'reason': error.toString()}),
          headers: {'Content-Type': 'application/json'},
        );
      }
    }

    if (request.method == 'GET' && request.url.path == 'response') {
      final provider = request.url.queryParameters['provider'];

      if (provider == null || provider.trim().isEmpty) {
        return _badRequest('invalid_provider');
      }

      final response = await WebViewBridgeService.readLastResponse(provider);

      if (response == null || response.trim().isEmpty) {
        return Response.ok(
          jsonEncode({
            'success': false,
            'provider': provider,
            'reason': 'response_not_available',
            'response': '',
          }),
          headers: {'Content-Type': 'application/json'},
        );
      }

      return Response.ok(
        jsonEncode({
          'success': true,
          'provider': provider,
          'response': response,
        }),
        headers: {'Content-Type': 'application/json'},
      );
    }

    return Response.notFound('Not found');
  }

  static Response _badRequest(String reason) {
    return Response.badRequest(
      body: jsonEncode({'success': false, 'reason': reason}),
      headers: {'Content-Type': 'application/json'},
    );
  }
}

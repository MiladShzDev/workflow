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
        .addHandler(_handle);

    _server = await shelf_io.serve(handler, '127.0.0.1', 9876);
  }

  static Future<Response> _handle(Request request) async {
    if (request.method == 'POST' && request.url.path == 'send') {
      try {
        final body = await request.readAsString();
        final data = jsonDecode(body);

        final provider = data['provider'];
        final prompt = data['prompt'];
        final requestId = data['request_id'];

        if (provider is! String || prompt is! String || requestId is! String) {
          return Response.badRequest(
            body: jsonEncode({'success': false, 'reason': 'invalid_request'}),
            headers: {'Content-Type': 'application/json'},
          );
        }

        final result = await WebViewBridgeService.send(
          provider,
          prompt,
          requestId,
        );

        return Response.ok(
          jsonEncode(result),
          headers: {'Content-Type': 'application/json'},
        );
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
        return Response.badRequest();
      }

      final response = await WebViewBridgeService.readLastResponse(provider);

      return Response.ok(
        jsonEncode({'success': true, 'response': response}),
        headers: {'Content-Type': 'application/json'},
      );
    }

    return Response.notFound('Not found');
  }
}

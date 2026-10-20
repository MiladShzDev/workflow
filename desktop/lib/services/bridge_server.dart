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

        // Enforce the interaction contract at the HTTP boundary as well as
        // inside WebViewBridgeService, before any provider/controller work.
        if (!WebViewBridgeService.isSupportedInteractionKind(interactionKind)) {
          return _badRequest('unsupported_interaction_kind');
        }

        final result = await WebViewBridgeService.send(
          provider,
          prompt,
          requestId,
          interactionKind: interactionKind,
        );

        final boundary = _responseBoundaryDiagnostics(result);
        // Boundary diagnostics intentionally record shape/parseability only;
        // provider response content and credentials must never be logged.
        stdout.writeln(
          'BRIDGE RESPONSE BOUNDARY provider=$provider request=$requestId '
          'kind=$interactionKind diagnostics=$boundary',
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

        final wasActive = WebViewBridgeService.isActive(requestId);
        final accepted = WebViewBridgeService.cancel(requestId);
        if (!accepted) {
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
            'status': wasActive ? 'cancelled' : 'cancellation_pending',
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

  static Map<String, Object?> _responseBoundaryDiagnostics(
    dynamic result,
  ) {
    final response = result is Map ? result['response'] : null;
    final diagnostics = <String, Object?>{
      'result_type': result.runtimeType.toString(),
      'response_type': response.runtimeType.toString(),
      'response_length': response is String ? response.length : null,
      'json_parseable': false,
      'json_type': null,
      'has_intent_class': false,
      'has_operations': false,
      'response_hash': null,
    };

    if (response is String) {
      var hash = 2166136261;
      for (final codeUnit in response.codeUnits) {
        hash ^= codeUnit;
        hash = (hash * 16777619) & 0xffffffff;
      }
      diagnostics['response_hash'] = hash.toRadixString(16).padLeft(8, '0');
      try {
        final decoded = jsonDecode(response);
        diagnostics['json_parseable'] = true;
        diagnostics['json_type'] = decoded.runtimeType.toString();
        if (decoded is Map) {
          diagnostics['has_intent_class'] = decoded.containsKey('intent_class');
          diagnostics['has_operations'] = decoded.containsKey('operations');
        }
      } catch (_) {
        // Keep diagnostics non-sensitive when the boundary payload is invalid.
      }
    } else if (response is Map) {
      diagnostics['json_parseable'] = true;
      diagnostics['json_type'] = response.runtimeType.toString();
      diagnostics['has_intent_class'] = response.containsKey('intent_class');
      diagnostics['has_operations'] = response.containsKey('operations');
    }

    return diagnostics;
  }

  static Response _badRequest(String reason) {
    return Response.badRequest(
      body: jsonEncode({'success': false, 'reason': reason}),
      headers: {'Content-Type': 'application/json'},
    );
  }
}

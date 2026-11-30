import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';

import 'package:http/http.dart' as http;

class ProviderService {
  static const String baseUrl = 'http://127.0.0.1:8765';
  static const Duration requestTimeout = Duration(seconds: 10);
  static const Duration pollInterval = Duration(milliseconds: 500);
  // A provider-backed request can perform semantic admission and execution as
  // separate WebView interactions. Keep the UI polling window aligned with
  // the backend RequestWorker's 180-second execution budget.
  static const Duration pollingTimeout = Duration(seconds: 180);

  static const Set<String> _requestStatuses = <String>{
    'created',
    'queued',
    'running',
    'completed',
    'failed',
    'cancelled',
  };

  static const Set<String> _terminalRequestStatuses = <String>{
    'completed',
    'failed',
    'cancelled',
  };

  static http.Client _client = http.Client();

  static void setHttpClient(http.Client client) {
    _client = client;
  }

  static void resetHttpClient() {
    _client = http.Client();
  }

  static Future<bool> registerProvider(String provider) async {
    if (provider.trim().isEmpty) return false;

    try {
      final response = await _client
          .post(
            Uri.parse('$baseUrl/api/v1/providers/$provider/register'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'controller': 'webview'}),
          )
          .timeout(requestTimeout);

      if (response.statusCode != 200) return false;
      final data = _decodeMap(response.body);
      return data?['success'] == true;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> disconnectProvider(String provider) async {
    if (provider.trim().isEmpty) return false;

    try {
      final response = await _client
          .post(Uri.parse('$baseUrl/api/v1/providers/$provider/disconnect'))
          .timeout(requestTimeout);

      if (response.statusCode != 200) return false;
      final data = _decodeMap(response.body);
      return data?['success'] == true;
    } catch (_) {
      return false;
    }
  }

  static Future<List<Map<String, dynamic>>> getProviders() async {
    final response = await _client
        .get(Uri.parse('$baseUrl/api/v1/providers'))
        .timeout(requestTimeout);

    if (response.statusCode != 200) {
      throw Exception('Failed to load providers');
    }

    final data = _decodeMap(response.body);
    final providers = data?['providers'];
    if (providers is! List) {
      throw Exception('Invalid providers response');
    }

    final result = <Map<String, dynamic>>[];
    for (final item in providers) {
      if (item is! Map) {
        throw Exception('Invalid provider entry');
      }
      result.add(Map<String, dynamic>.from(item));
    }
    return result;
  }

  static Future<Map<String, dynamic>> sendPrompt(
    String provider,
    String prompt,
  ) async {
    if (provider.trim().isEmpty) {
      throw ArgumentError('provider must be a non-empty string');
    }
    if (prompt.trim().isEmpty) {
      throw ArgumentError('prompt must be a non-empty string');
    }

    final response = await _client
        .post(
          Uri.parse('$baseUrl/api/v1/providers/$provider/send'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'prompt': prompt}),
        )
        .timeout(requestTimeout);

    if (response.statusCode != 200) {
      throw Exception('Failed to send prompt');
    }

    final data = _decodeMap(response.body);
    if (data == null) {
      throw Exception('Invalid provider response');
    }

    if (data['success'] != true) {
      throw Exception(data['reason'] ?? 'Provider request was rejected');
    }

    final requestId = data['request_id'];
    final status = data['status'];
    if (requestId is! String || requestId.trim().isEmpty) {
      throw Exception('Provider request did not return request_id');
    }
    if (status is! String || status != 'queued') {
      throw Exception('Provider request returned invalid queued status');
    }

    return data;
  }

  static Future<Map<String, dynamic>> getRequestStatus(
    String requestId, {
    Duration timeout = requestTimeout,
  }) async {
    if (requestId.trim().isEmpty) {
      throw Exception('Provider request id is required');
    }
    if (timeout <= Duration.zero) {
      throw ArgumentError.value(timeout, 'timeout', 'must be positive');
    }

    final response = await _client
        .get(Uri.parse('$baseUrl/api/v1/providers/request/$requestId'))
        .timeout(timeout);

    if (response.statusCode != 200) {
      throw Exception('Failed to get request status');
    }

    final data = _decodeMap(response.body);
    if (data == null || data['success'] != true) {
      throw Exception(data?['reason'] ?? 'Request not found');
    }

    final request = data['request'];
    if (request is! Map) {
      throw Exception('Invalid request status response');
    }

    final normalizedRequest = Map<String, dynamic>.from(request);
    final returnedRequestId = normalizedRequest['request_id'];
    final status = normalizedRequest['status'];
    if (returnedRequestId is! String || returnedRequestId != requestId) {
      throw Exception('Provider request identity mismatch');
    }
    if (status is! String || !_requestStatuses.contains(status)) {
      throw Exception('Provider request returned invalid status');
    }

    return normalizedRequest;
  }

  static Future<Map<String, dynamic>> waitForCompletion(
    String requestId, {
    Duration timeout = pollingTimeout,
    Duration interval = pollInterval,
    Duration statusRequestTimeout = requestTimeout,
  }) async {
    if (requestId.trim().isEmpty) {
      throw Exception('Provider request id is required');
    }
    if (timeout <= Duration.zero) {
      throw ArgumentError.value(timeout, 'timeout', 'must be positive');
    }
    if (statusRequestTimeout <= Duration.zero) {
      throw ArgumentError.value(
        statusRequestTimeout,
        'statusRequestTimeout',
        'must be positive',
      );
    }

    final stopwatch = Stopwatch()..start();

    while (true) {
      final remainingBeforePoll = timeout - stopwatch.elapsed;
      if (remainingBeforePoll <= Duration.zero) {
        throw TimeoutException(
          'Provider request polling timed out',
          timeout,
        );
      }

      final attemptTimeout = statusRequestTimeout <= remainingBeforePoll
          ? statusRequestTimeout
          : remainingBeforePoll;
      late final Map<String, dynamic> request;
      try {
        request = await getRequestStatus(
          requestId,
          timeout: attemptTimeout,
        );
      } on TimeoutException {
        // A delayed status read does not mean the Provider request failed.
        // Retry only the idempotent GET; never resubmit the original prompt.
        final remainingAfterTimeout = timeout - stopwatch.elapsed;
        debugPrint(
          'PROVIDER STATUS POLL TRANSIENT TIMEOUT '
          'requestId=$requestId elapsedMs=${stopwatch.elapsedMilliseconds}',
        );
        if (remainingAfterTimeout <= Duration.zero) {
          throw TimeoutException(
            'Provider request polling timed out',
            timeout,
          );
        }
        await Future.delayed(
          interval <= remainingAfterTimeout
              ? interval
              : remainingAfterTimeout,
        );
        continue;
      }

      final status = request['status'];
      if (status is String && _terminalRequestStatuses.contains(status)) {
        return request;
      }

      final remaining = timeout - stopwatch.elapsed;
      if (remaining <= Duration.zero) {
        throw TimeoutException(
          'Provider request polling timed out',
          timeout,
        );
      }

      await Future.delayed(
        interval <= remaining ? interval : remaining,
      );
    }
  }

  static Future<Map<String, dynamic>> sendPromptAndWait(
    String provider,
    String prompt, {
    Duration timeout = pollingTimeout,
    Duration interval = pollInterval,
  }) async {
    debugPrint('PROVIDER REQUEST SEND provider=$provider');
    final queued = await sendPrompt(provider, prompt);
    debugPrint('PROVIDER REQUEST QUEUED provider=$provider requestId=${queued['request_id']}');

    final requestId = queued['request_id'];

    if (requestId is! String || requestId.trim().isEmpty) {
      throw Exception('Provider request did not return request_id');
    }

    debugPrint('PROVIDER REQUEST POLL START requestId=$requestId');
    final completed = await waitForCompletion(
      requestId,
      timeout: timeout,
      interval: interval,
    );
    debugPrint('PROVIDER REQUEST POLL COMPLETE requestId=$requestId status=${completed['status']}');
    return completed;
  }

  static Future<bool> updateController(String provider) async {
    if (provider.trim().isEmpty) return false;

    try {
      final response = await _client
          .post(
            Uri.parse('$baseUrl/api/v1/providers/$provider/controller'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'controller': 'flutter_webview'}),
          )
          .timeout(requestTimeout);

      if (response.statusCode != 200) return false;
      final data = _decodeMap(response.body);
      return data?['success'] == true;
    } catch (_) {
      return false;
    }
  }

  static Map<String, dynamic>? _decodeMap(String body) {
    final decoded = jsonDecode(body);
    if (decoded is! Map) return null;
    return Map<String, dynamic>.from(decoded);
  }
}

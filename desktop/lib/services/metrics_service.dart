import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

class MetricsService {
  static const String baseUrl = 'http://127.0.0.1:8765';

  static const List<String> _requiredMetricKeys = [
    'total_requests',
    'completed_requests',
    'failed_requests',
    'cancelled_requests',
    'queued_requests',
    'running_requests',
    'average_duration_seconds',
  ];

  static http.Client _client = http.Client();

  @visibleForTesting
  static void setHttpClient(http.Client client) {
    _client.close();
    _client = client;
  }

  @visibleForTesting
  static void resetHttpClient() {
    _client.close();
    _client = http.Client();
  }

  static Future<Map<String, dynamic>?> getRequestMetrics() async {
    try {
      final response = await _client
          .get(Uri.parse('$baseUrl/api/v1/metrics/requests'))
          .timeout(const Duration(seconds: 5));

      if (response.statusCode != 200) {
        return null;
      }

      final payload = jsonDecode(response.body);
      if (payload is! Map<String, dynamic> || payload['success'] != true) {
        return null;
      }

      final metrics = payload['metrics'];
      if (metrics is! Map<String, dynamic>) {
        return null;
      }

      for (final key in _requiredMetricKeys) {
        if (!metrics.containsKey(key)) {
          return null;
        }
      }

      for (final key in _requiredMetricKeys.take(6)) {
        if (metrics[key] is! int) {
          return null;
        }
      }

      final averageDuration = metrics['average_duration_seconds'];
      if (averageDuration is! num) {
        return null;
      }

      return Map<String, dynamic>.from(metrics);
    } catch (_) {
      return null;
    }
  }
}

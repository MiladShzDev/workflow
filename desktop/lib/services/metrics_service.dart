import 'dart:convert';

import 'package:http/http.dart' as http;

class MetricsService {
  static const String baseUrl = 'http://127.0.0.1:8765';

  static Future<Map<String, dynamic>?> getRequestMetrics() async {
    try {
      final response = await http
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

      return metrics;
    } catch (_) {
      return null;
    }
  }
}

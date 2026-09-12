import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

class EventClient {
  static final Uri endpoint = Uri.parse(
    'http://127.0.0.1:8765/api/v1/events/publish',
  );
  static const Duration requestTimeout = Duration(seconds: 5);

  static http.Client _httpClient = http.Client();

  static void setHttpClientForTesting(http.Client client) {
    _httpClient = client;
  }

  static void resetHttpClientForTesting() {
    _httpClient = http.Client();
  }

  static Future<void> send(Map<String, dynamic> event) async {
    final response = await _httpClient
        .post(
          endpoint,
          headers: const {'Content-Type': 'application/json'},
          body: jsonEncode(event),
        )
        .timeout(requestTimeout);

    if (response.statusCode != 200) {
      throw StateError('event_publish_http_${response.statusCode}');
    }

    final decoded = jsonDecode(response.body);
    if (decoded is! Map<String, dynamic> || decoded['success'] != true) {
      throw StateError('event_publish_failed');
    }
  }
}

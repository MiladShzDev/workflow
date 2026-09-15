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
    _validateEvent(event);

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

  static void _validateEvent(Map<String, dynamic> event) {
    const identifiers = <String>[
      'type',
      'request_id',
      'provider',
    ];

    for (final key in identifiers) {
      final value = event[key];
      if (value is! String || value.trim().isEmpty) {
        throw ArgumentError.value(
          value,
          key,
          'must be a non-empty string',
        );
      }
    }

    final data = event['data'];
    if (data != null && data is! Map<String, dynamic>) {
      throw ArgumentError.value(
        data,
        'data',
        'must be a map when provided',
      );
    }
  }
}

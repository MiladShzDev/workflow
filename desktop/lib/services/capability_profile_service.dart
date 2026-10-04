import 'dart:convert';

import 'package:http/http.dart' as http;

class CapabilityProfileService {
  static const String baseUrl = 'http://127.0.0.1:8765';
  static const Duration requestTimeout = Duration(seconds: 10);

  static http.Client _client = http.Client();

  static void setHttpClient(http.Client client) {
    _client = client;
  }

  static void resetHttpClient() {
    _client = http.Client();
  }

  static Future<Map<String, dynamic>> get(String providerId) async {
    final response = await _client
        .get(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions/$providerId/capability-profile',
          ),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to load capability profile');
  }

  static Future<Map<String, dynamic>> update(
    String providerId, {
    List<String>? capabilities,
    bool? automaticUpdates,
  }) async {
    final body = <String, dynamic>{};
    if (capabilities != null) body['capabilities'] = capabilities;
    if (automaticUpdates != null) {
      body['automatic_updates'] = automaticUpdates;
    }
    final response = await _client
        .patch(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions/$providerId/capability-profile',
          ),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(body),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to update capability profile');
  }

  static Future<Map<String, dynamic>> probe(
    String providerId, {
    required String capability,
    required String requestId,
  }) async {
    final response = await _client
        .post(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions/$providerId/capability-profile/probe',
          ),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'capability': capability,
            'request_id': requestId,
          }),
        )
        .timeout(const Duration(seconds: 60));
    return _decodeSuccess(response, 'Failed to probe capability');
  }

  static Future<Map<String, dynamic>> resetManual(String providerId) async {
    final response = await _client
        .post(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions/$providerId/capability-profile/reset-manual',
          ),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to reset manual capability profile');
  }

  static Future<Map<String, dynamic>> refresh(String providerId) async {
    final response = await _client
        .post(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions/$providerId/capability-profile/refresh',
          ),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to refresh capability profile');
  }

  static Map<String, dynamic> _decodeSuccess(
    http.Response response,
    String fallback,
  ) {
    Map<String, dynamic>? data;
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map) data = Map<String, dynamic>.from(decoded);
    } catch (_) {
      data = null;
    }
    if (response.statusCode < 200 ||
        response.statusCode >= 300 ||
        data == null) {
      final detail = data?['detail'];
      throw Exception(
        detail is String && detail.isNotEmpty ? detail : fallback,
      );
    }
    return data;
  }
}

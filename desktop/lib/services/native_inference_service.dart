import 'dart:convert';

import 'package:http/http.dart' as http;

/// Read-only view of the native inference readiness contract.
///
/// This client deliberately exposes no download/install command until the
/// backend has a configured and trusted runtime release catalog.
class NativeInferenceService {
  NativeInferenceService._();

  static final Uri _statusUri =
      Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/status');

  static Future<Map<String, dynamic>> checkRuntimeCatalog({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime-catalog/check'))
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime catalog response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime catalog check unavailable: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'verified' || decoded['candidates'] is! List) {
        throw const FormatException('Runtime catalog response did not satisfy the verification contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getStatus({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(_statusUri)
          .timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) {
        throw Exception('Native inference status returned HTTP ${response.statusCode}.');
      }
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Native inference status response must be a JSON object.');
      }
      if (decoded['runtime'] is! Map || decoded['system'] is! Map) {
        throw const FormatException('Native inference status is missing runtime or system details.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }
}

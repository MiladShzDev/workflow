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
  static final Uri _catalogUri = Uri.parse(
    'http://127.0.0.1:8765/api/v1/native-inference/runtime-catalog/check',
  );
  static final RegExp _sha256Pattern = RegExp(r'^[0-9a-f]{64}$');

  static Future<Map<String, dynamic>> checkRuntimeCatalog({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(_catalogUri)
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
      if (decoded['status'] != 'verified' ||
          decoded['manifest_sequence'] is! int ||
          (decoded['manifest_sequence'] as int) < 1 ||
          decoded['manifest_sha256'] is! String ||
          !_sha256Pattern.hasMatch(decoded['manifest_sha256'] as String) ||
          decoded['candidates'] is! List) {
        throw const FormatException('Runtime catalog response did not satisfy the verification contract.');
      }
      final candidates = decoded['candidates'] as List;
      for (final rawCandidate in candidates) {
        if (rawCandidate is! Map) {
          throw const FormatException('Runtime catalog contains a malformed candidate.');
        }
        final candidate = Map<String, dynamic>.from(rawCandidate);
        const requiredStrings = [
          'runtime_id',
          'version',
          'os',
          'architecture',
          'backend',
          'abi',
          'url',
          'sha256',
          'candidate_fingerprint',
        ];
        if (requiredStrings.any((key) =>
                candidate[key] is! String ||
                (candidate[key] as String).trim().isEmpty) ||
            !_sha256Pattern.hasMatch(candidate['sha256'] as String) ||
            !_sha256Pattern.hasMatch(candidate['candidate_fingerprint'] as String) ||
            candidate['size_bytes'] is! int ||
            (candidate['size_bytes'] as int) < 1) {
          throw const FormatException('Runtime catalog candidate is missing required identity fields.');
        }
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

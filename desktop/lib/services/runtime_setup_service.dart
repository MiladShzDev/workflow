import 'dart:convert';

import 'package:http/http.dart' as http;

/// Client for the explicit runtime setup fallback. It deliberately validates
/// that discovery/build results never claim installability or readiness.
class RuntimeSetupService {
  RuntimeSetupService._();

  static const _base = 'http://127.0.0.1:8765/api/v1/native-inference';

  static Future<Map<String, dynamic>> diagnostics({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(Uri.parse('$_base/runtime-setup/diagnostics'))
          .timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime setup diagnostics must be an object.');
      }
      if (response.statusCode != 200) {
        throw Exception(_errorCode(decoded, response.statusCode));
      }
      final trust = decoded['runtime_trust'];
      if (trust is! Map ||
          trust['signature_verified'] != false ||
          trust['artifact_digest_verified'] != false ||
          trust['real_inference_verified'] != false ||
          trust['runtime_ready'] != false) {
        throw const FormatException('Runtime setup diagnostics violated fail-closed readiness.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> discoverOfficial({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(Uri.parse('$_base/runtime-catalog/official-sources'))
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Official runtime discovery must be an object.');
      }
      if (response.statusCode != 200) {
        throw Exception(_errorCode(decoded, response.statusCode));
      }
      if (decoded['install_authorized'] != false ||
          decoded['generation_enabled'] != false ||
          decoded['candidates'] is! List) {
        throw const FormatException('Official source discovery must remain non-installable.');
      }
      for (final candidate in decoded['candidates'] as List) {
        if (candidate is! Map || candidate['installable'] != false) {
          throw const FormatException('Official candidate was not marked non-installable.');
        }
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> installBuildTools({
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) throw ArgumentError('Explicit build-tools consent is required.');
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_base/runtime/build-tools/install'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'consent_granted': true}),
          )
          .timeout(const Duration(minutes: 31));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Build-tools response must be an object.');
      }
      if (response.statusCode != 200) throw Exception(_errorCode(decoded, response.statusCode));
      if (decoded['runtime_installed'] != false ||
          decoded['runtime_trusted'] != false ||
          decoded['runtime_ready'] != false) {
        throw const FormatException('Installing build tools must not mark a runtime ready.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> buildSource({
    required String revision,
    required String backend,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!RegExp(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})$').hasMatch(revision) ||
        !const {'cpu', 'metal', 'cuda', 'vulkan'}.contains(backend) ||
        !consentGranted) {
      throw ArgumentError('A pinned commit, supported backend, and explicit consent are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('$_base/runtime/build/source'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'source_revision': revision,
              'backend': backend,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(hours: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime source-build response must be an object.');
      }
      if (response.statusCode != 200) throw Exception(_errorCode(decoded, response.statusCode));
      if (decoded['status'] != 'built_untrusted_candidate' ||
          decoded['installable'] != false ||
          decoded['runtime_trusted'] != false ||
          decoded['runtime_ready'] != false) {
        throw const FormatException('Source build must remain an untrusted candidate.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static String _errorCode(Map<String, dynamic> decoded, int statusCode) {
    final detail = decoded['detail'];
    final code = detail is Map ? detail['code'] : null;
    return 'Runtime setup failed: ${code ?? 'HTTP_$statusCode'}';
  }
}

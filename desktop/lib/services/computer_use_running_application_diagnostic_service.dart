import 'dart:convert';
import 'package:http/http.dart' as http;
import 'local_backend_auth.dart';

/// Local-only diagnostic client. Results are retained only by the owning view.
class ComputerUseRunningApplicationDiagnosticService {
  ComputerUseRunningApplicationDiagnosticService._();
  static const String _endpoint = 'http://127.0.0.1:8765/api/v1/computer-use/diagnostics/running-applications';

  static Future<Map<String, dynamic>> discover({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.post(Uri.parse(_endpoint), headers: LocalBackendAuth.headers(), body: '{}').timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 || decoded is! Map<String, dynamic> || decoded['success'] != true || decoded['diagnostic'] is! Map<String, dynamic>) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw FormatException('Running-applications diagnostic failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      final diagnostic = decoded['diagnostic'] as Map<String, dynamic>;
      final digest = diagnostic['diagnostic_digest'];
      if (diagnostic['schema_version'] != 'myagent.running-application-diagnostic.v1' ||
          diagnostic['diagnostic_id'] is! String || diagnostic['observed_at'] is! String ||
          !const {'complete', 'truncated'}.contains(diagnostic['status']) ||
          diagnostic['truncation_reasons'] is! List ||
          (diagnostic['truncation_reasons'] as List).any((reason) =>
              !const {'time_budget_exhausted', 'application_limit_reached', 'window_limit_reached',
                'application_identity_unavailable', 'accessibility_windows_unavailable',
                'response_size_limit'}.contains(reason)) ||
          (diagnostic['status'] == 'complete' && (diagnostic['truncation_reasons'] as List).isNotEmpty) ||
          (diagnostic['status'] == 'truncated' && (diagnostic['truncation_reasons'] as List).isEmpty) ||
          diagnostic['applications'] is! List || diagnostic['counts'] is! Map<String, dynamic> ||
          digest is! Map<String, dynamic> || digest['algorithm'] != 'sha256' ||
          !RegExp(r'^[0-9a-f]{64}$').hasMatch(digest['value']?.toString() ?? '')) {
        throw const FormatException('Invalid diagnostic response schema.');
      }
      return diagnostic;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }
}

import 'dart:convert';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// Read-only Desktop boundary for the user-owned ComfyUI Product API.
class ComfyUIWorkflowService {
  ComfyUIWorkflowService._();

  static final Uri _statusUri = Uri.parse(
    'http://127.0.0.1:8765/api/v1/comfyui-workflows/status',
  );

  static Future<Map<String, dynamic>> getStatus({
    http.Client? client,
    Map<String, String> Function()? headers,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(_statusUri, headers: (headers ?? LocalBackendAuth.headers)())
          .timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException(
          'ComfyUI workflow status must be a JSON object.',
        );
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'ComfyUI workflow status unavailable: '
          '${code ?? 'HTTP_${response.statusCode}'}.',
        );
      }
      final tasks = decoded['supported_tasks'];
      if (decoded['available'] is! bool ||
          tasks is! List ||
          tasks.any((task) => task != 'image' && task != 'video') ||
          decoded['execution_mode'] is! String ||
          decoded['process_lifecycle'] is! String ||
          (decoded['custom_nodes_disclosure'] != null &&
              decoded['custom_nodes_disclosure'] is! String)) {
        throw const FormatException(
          'ComfyUI workflow status does not match the Desktop contract.',
        );
      }
      return Map<String, dynamic>.from(decoded);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }
}

import 'dart:convert';
import 'package:http/http.dart' as http;
import 'local_backend_auth.dart';

class ComputerUseRunningApplicationDiagnosticService {
  ComputerUseRunningApplicationDiagnosticService._();
  static const String _endpoint = 'http://127.0.0.1:8765/api/v1/computer-use/diagnostics/running-applications';
  static const String _catalogRefreshEndpoint = 'http://127.0.0.1:8765/api/v1/computer-use/diagnostics/installed-applications/refresh';

  static Future<void> refreshInstalledApplicationCatalog({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse(_catalogRefreshEndpoint),
            headers: LocalBackendAuth.headers(),
            body: '{}',
          )
          .timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 202 ||
          decoded is! Map<String, dynamic> ||
          decoded['success'] != true ||
          !const {'scheduled', 'already_running'}.contains(decoded['status'])) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw FormatException(
          'Installed application catalog refresh failed: ${code ?? 'HTTP_${response.statusCode}'}',
        );
      }
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static bool _validProcessList(dynamic value) => value is List && value.length <= 100 && value.every((item) =>
      item is Map<String, dynamic> && item.keys.toSet().difference({'bundle_id', 'name'}).isEmpty &&
      item.keys.toSet().length == 2 && item['name'] is String && (item['name'] as String).isNotEmpty &&
      (item['bundle_id'] == null || (item['bundle_id'] is String && (item['bundle_id'] as String).isNotEmpty)));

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
      final apps = diagnostic['applications'], reasons = diagnostic['truncation_reasons'];
      final background = diagnostic['background_applications'], helpers = diagnostic['helper_processes'];
      final counts = diagnostic['counts'], digest = diagnostic['diagnostic_digest'];
      if (diagnostic['schema_version'] != 'myagent.running-application-diagnostic.v3' ||
          diagnostic['diagnostic_id'] is! String || diagnostic['observed_at'] is! String ||
          !const {'complete', 'truncated'}.contains(diagnostic['status']) || reasons is! List || reasons.length > 7 ||
          reasons.any((r) => !const {'time_budget_exhausted','application_limit_reached','window_limit_reached','application_identity_unavailable','accessibility_windows_unavailable','response_size_limit','process_category_limit_reached'}.contains(r)) ||
          (diagnostic['status'] == 'complete' && reasons.isNotEmpty) || (diagnostic['status'] == 'truncated' && reasons.isEmpty) ||
          apps is! List || apps.length > 100 || apps.any((app) => app is! Map<String,dynamic> || app.keys.toSet().length != 4 || app.keys.toSet().difference({'bundle_id','name','window_titles','accessibility_status'}).isNotEmpty ||
            app['name'] is! String || (app['name'] as String).isEmpty ||
            (app['bundle_id'] != null && (app['bundle_id'] is! String || (app['bundle_id'] as String).isEmpty)) ||
            !const {'available','no_windows','hidden','windows_unavailable','identity_unavailable'}.contains(app['accessibility_status']) ||
            app['window_titles'] is! List || (app['accessibility_status'] != 'available' && (app['window_titles'] as List).isNotEmpty) ||
            (app['window_titles'] as List).any((t) => t is! String || t.isEmpty || t.length > 256)) ||
          !_validProcessList(background) || !_validProcessList(helpers) || counts is! Map<String,dynamic> ||
          counts.keys.toSet().length != 4 || counts['applications'] != apps.length ||
          counts['background_applications'] != (background as List).length ||
          counts['helper_processes'] != (helpers as List).length ||
          counts['window_titles'] != apps.fold<int>(0,(sum,app)=>sum+(app['window_titles'] as List).length) ||
          digest is! Map<String,dynamic> || digest.keys.toSet().length != 2 || digest['algorithm'] != 'sha256' ||
          !RegExp(r'^[0-9a-f]{64}$').hasMatch(digest['value']?.toString() ?? '')) {
        throw const FormatException('Invalid diagnostic response schema.');
      }
      return diagnostic;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }
}

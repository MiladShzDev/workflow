import 'dart:convert';

import 'package:http/http.dart' as http;

class ProjectService {
  static const String baseUrl = 'http://127.0.0.1:8765/api/v1/project';
  static http.Client _client = http.Client();

  static void setHttpClient(http.Client client) => _client = client;

  static void resetHttpClient() => _client = http.Client();

  static Future<List<Map<String, dynamic>>> getProjects({int limit = 50}) async {
    try {
      final response = await _client.get(Uri.parse(baseUrl)).timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) return [];
      final payload = jsonDecode(response.body);
      if (payload is! Map<String, dynamic> || payload['success'] != true) return [];
      final projects = payload['projects'];
      if (projects is! List) return [];
      return projects
          .whereType<Map>()
          .map((project) => Map<String, dynamic>.from(project))
          .take(limit)
          .toList();
    } catch (_) {
      return [];
    }
  }

  static Future<Map<String, dynamic>?> getProject(String projectId) async {
    if (projectId.trim().isEmpty) return null;
    try {
      final uri = Uri.parse('$baseUrl/${Uri.encodeComponent(projectId)}');
      final response = await _client.get(uri).timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) return null;
      final payload = jsonDecode(response.body);
      if (payload is! Map<String, dynamic> || payload['success'] != true) return null;
      final project = payload['project'];
      return project is Map ? Map<String, dynamic>.from(project) : null;
    } catch (_) {
      return null;
    }
  }
}

import 'dart:convert';

import 'package:http/http.dart' as http;

class ProjectServiceException implements Exception {
  final String message;
  const ProjectServiceException(this.message);

  @override
  String toString() => message;
}

class ProjectService {
  static const String baseUrl = 'http://127.0.0.1:8765/api/v1/project';
  static http.Client _client = http.Client();

  static void setHttpClient(http.Client client) => _client = client;
  static void resetHttpClient() => _client = http.Client();

  static Future<List<Map<String, dynamic>>> getProjects({int limit = 50}) async {
    final response = await _client.get(Uri.parse(baseUrl)).timeout(const Duration(seconds: 5));
    if (response.statusCode != 200) {
      throw ProjectServiceException(
        'Project list request failed (${response.statusCode}).',
      );
    }
    final payload = jsonDecode(response.body);
    if (payload is! Map<String, dynamic> || payload['success'] != true) {
      throw const ProjectServiceException('Project list response was invalid.');
    }
    final projects = payload['projects'];
    if (projects is! List) {
      throw const ProjectServiceException('Project list response did not contain projects.');
    }
    return projects
        .whereType<Map>()
        .map((project) => Map<String, dynamic>.from(project))
        .take(limit)
        .toList();
  }

  static Future<Map<String, dynamic>> updateProject(
    String projectId, {
    required String name,
    required String objective,
  }) async {
    if (projectId.trim().isEmpty || name.trim().isEmpty || objective.trim().isEmpty) {
      throw const ProjectServiceException('Project ID, name and objective are required.');
    }
    final response = await _client.put(
      Uri.parse('$baseUrl/${Uri.encodeComponent(projectId)}'),
      headers: const {'Content-Type': 'application/json'},
      body: jsonEncode({'name': name.trim(), 'objective': objective.trim()}),
    ).timeout(const Duration(seconds: 10));
    final payload = jsonDecode(response.body);
    if (response.statusCode != 200 || payload is! Map<String, dynamic> || payload['success'] != true) {
      final message = payload is Map ? payload['message']?.toString() : null;
      throw ProjectServiceException(message ?? 'Project update failed (${response.statusCode}).');
    }
    return Map<String, dynamic>.from(payload);
  }

  static Future<void> deleteProject(String projectId) async {
    if (projectId.trim().isEmpty) {
      throw const ProjectServiceException('Project ID must not be empty.');
    }
    final response = await _client.delete(
      Uri.parse('$baseUrl/${Uri.encodeComponent(projectId)}'),
    ).timeout(const Duration(seconds: 10));
    final payload = jsonDecode(response.body);
    if (response.statusCode != 200 || payload is! Map<String, dynamic> || payload['success'] != true) {
      final message = payload is Map ? payload['message']?.toString() : null;
      throw ProjectServiceException(message ?? 'Project deletion failed (${response.statusCode}).');
    }
  }

  static Future<Map<String, dynamic>> resumeProject(String projectId) async {
    if (projectId.trim().isEmpty) {
      throw const ProjectServiceException('Project ID must not be empty.');
    }
    final uri = Uri.parse('$baseUrl/${Uri.encodeComponent(projectId)}/resume');
    final response = await _client.post(uri).timeout(const Duration(seconds: 10));
    if (response.statusCode != 200) {
      throw ProjectServiceException(
        'Resume Build request failed (${response.statusCode}).',
      );
    }
    final payload = jsonDecode(response.body);
    if (payload is! Map<String, dynamic> || payload['success'] != true) {
      final message = payload is Map ? payload['message']?.toString() : null;
      throw ProjectServiceException(message ?? 'Resume Build request was rejected.');
    }
    return Map<String, dynamic>.from(payload);
  }

  static Future<Map<String, dynamic>> getProject(String projectId) async {
    if (projectId.trim().isEmpty) {
      throw const ProjectServiceException('Project ID must not be empty.');
    }
    final uri = Uri.parse('$baseUrl/${Uri.encodeComponent(projectId)}');
    final response = await _client.get(uri).timeout(const Duration(seconds: 5));
    if (response.statusCode != 200) {
      throw ProjectServiceException(
        'Project detail request failed (${response.statusCode}).',
      );
    }
    final payload = jsonDecode(response.body);
    if (payload is! Map<String, dynamic> || payload['success'] != true) {
      final status = payload is Map ? payload['status']?.toString() : null;
      throw ProjectServiceException(
        status == 'not_found'
            ? 'Project was not found.'
            : 'Project detail response was invalid.',
      );
    }
    final project = payload['project'];
    if (project is! Map) {
      throw const ProjectServiceException(
        'Project detail response did not contain project data.',
      );
    }
    // Preserve the complete canonical detail response. Project, plan, TaskGraph,
    // execution, lifecycle and verification are separate top-level API fields;
    // flattening only payload['project'] silently discards most of the screen data.
    return {
      ...Map<String, dynamic>.from(payload),
      'project_id': payload['project_id']?.toString() ?? projectId,
    };
  }
}

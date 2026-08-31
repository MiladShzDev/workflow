import 'dart:convert';

import 'package:http/http.dart' as http;

class TaskService {
  static const String baseUrl = 'http://127.0.0.1:8765';

  static Future<Map<String, dynamic>?> createTask(String task) async {
    try {
      final response = await http
          .post(
            Uri.parse('$baseUrl/api/v1/task'),
            headers: {
              'Content-Type': 'application/json',
            },
            body: jsonEncode({
              'task': task,
            }),
          )
          .timeout(const Duration(seconds: 5));

      if (response.statusCode != 200) {
        return null;
      }

      return jsonDecode(response.body) as Map<String, dynamic>;
    } catch (_) {
      return null;
    }
  }

  static Future<List<Map<String, dynamic>>> getTasks() async {
    try {
      final response = await http
          .get(
            Uri.parse('$baseUrl/api/v1/task'),
          )
          .timeout(const Duration(seconds: 5));

      if (response.statusCode != 200) {
        return [];
      }

      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final tasks = data['tasks'] as List<dynamic>? ?? [];

      return tasks
          .whereType<Map<String, dynamic>>()
          .toList();
    } catch (_) {
      return [];
    }
  }
}

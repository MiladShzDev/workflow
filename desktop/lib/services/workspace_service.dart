import 'dart:convert';

import 'package:file_picker/file_picker.dart';
import 'package:http/http.dart' as http;

class WorkspaceService {
  static const String baseUrl = 'http://127.0.0.1:8765';

  static Future<String?> pickFolder() async {
    return FilePicker.getDirectoryPath();
  }

  static Future<bool> sendWorkspace(String path) async {
    try {
      final response = await http
          .post(
            Uri.parse('$baseUrl/api/v1/workspace'),
            headers: {
              'Content-Type': 'application/json',
            },
            body: jsonEncode({
              'path': path,
            }),
          )
          .timeout(const Duration(seconds: 5));

      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  static Future<String?> readFile(String path) async {
    try {
      final response = await http
          .post(
            Uri.parse('$baseUrl/api/v1/workspace/file/read'),
            headers: {
              'Content-Type': 'application/json',
            },
            body: jsonEncode({
              'path': path,
            }),
          )
          .timeout(const Duration(seconds: 5));

      if (response.statusCode != 200) {
        return null;
      }

      final data = jsonDecode(response.body) as Map<String, dynamic>;
      return data['content'] as String?;
    } catch (_) {
      return null;
    }
  }

  static Future<List<Map<String, dynamic>>> scanWorkspace() async {
    try {
      final response = await http
          .get(
            Uri.parse('$baseUrl/api/v1/workspace/scan'),
          )
          .timeout(const Duration(seconds: 5));

      if (response.statusCode != 200) {
        return [];
      }

      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final entries = data['entries'] as List<dynamic>? ?? [];

      return entries
          .whereType<Map<String, dynamic>>()
          .toList();
    } catch (_) {
      return [];
    }
  }
}

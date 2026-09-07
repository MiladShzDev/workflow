import 'dart:convert';
import 'package:http/http.dart' as http;

class FileSystemService {
  static const String baseUrl = 'http://127.0.0.1:8765';

  static Future<List<Map<String, dynamic>>> scan() async {
    try {
      final response = await http
          .get(Uri.parse('$baseUrl/api/v1/workspace/scan'))
          .timeout(const Duration(seconds: 10));

      if (response.statusCode != 200) {
        return [];
      }

      final data = jsonDecode(response.body);

      if (data is Map && data['files'] is List) {
        return List<Map<String, dynamic>>.from(data['files']);
      }

      return [];
    } catch (_) {
      return [];
    }
  }

  static Future<String?> readFile(String path) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/api/v1/workspace/file/read'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'path': path}),
      );

      if (response.statusCode != 200) {
        return null;
      }

      final data = jsonDecode(response.body);

      return data['content'];
    } catch (_) {
      return null;
    }
  }
}

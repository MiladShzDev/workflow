import 'dart:convert';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

class WorkspaceService {
  static const String baseUrl = 'http://127.0.0.1:8765';
  static http.Client _client = http.Client();

  @visibleForTesting
  static void setHttpClient(http.Client client) { _client.close(); _client = client; }

  @visibleForTesting
  static void resetHttpClient() { _client.close(); _client = http.Client(); }

  static Map<String, String> get _jsonHeaders => const {'Content-Type': 'application/json'};

  static Future<String?> pickFolder() async => FilePicker.getDirectoryPath();

  static Future<Map<String, dynamic>?> getWorkspaceConfig() async {
    try {
      final response = await _client.get(Uri.parse('$baseUrl/api/v1/workspace')).timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) return null;
      final data = jsonDecode(response.body);
      if (data is! Map<String, dynamic>) return null;
      return data;
    } catch (_) {
      return null;
    }
  }

  static Future<bool> setDefaultWorkspace(String path) async {
    try {
      final response = await _client.put(
        Uri.parse('$baseUrl/api/v1/workspace/default'),
        headers: _jsonHeaders,
        body: jsonEncode({'path': path}),
      ).timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> sendWorkspace(String path) async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/workspace'), headers: _jsonHeaders, body: jsonEncode({'path': path})).timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) { return false; }
  }

  static Future<String?> readFile(String path) async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/workspace/file/read'), headers: _jsonHeaders, body: jsonEncode({'path': path})).timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) return null;
      final data = jsonDecode(response.body);
      if (data is! Map<String, dynamic> || data['content'] is! String) return null;
      return data['content'] as String;
    } catch (_) { return null; }
  }

  static Future<bool> createFile(String path, String content) async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/workspace/file/create'), headers: _jsonHeaders, body: jsonEncode({'path': path, 'content': content})).timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) { return false; }
  }

  static Future<bool> writeFile(String path, String content) async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/workspace/file/write'), headers: _jsonHeaders, body: jsonEncode({'path': path, 'content': content})).timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) { return false; }
  }

  static Future<bool> createDirectory(String path) async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/workspace/directory/create'), headers: _jsonHeaders, body: jsonEncode({'path': path})).timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) { return false; }
  }

  static Future<bool> deleteEntry(String path) async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/workspace/delete'), headers: _jsonHeaders, body: jsonEncode({'path': path})).timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) { return false; }
  }

  static Future<bool> moveEntry(String source, String destination) async {
    try {
      final response = await _client.post(Uri.parse('$baseUrl/api/v1/workspace/move'), headers: _jsonHeaders, body: jsonEncode({'source': source, 'destination': destination})).timeout(const Duration(seconds: 5));
      return response.statusCode == 200;
    } catch (_) { return false; }
  }

  static Future<Map<String, dynamic>?> getVisibilityChallenge(String requestId) async {
    if (requestId.trim().isEmpty) return null;
    final requestedAt = DateTime.now().toIso8601String();
    debugPrint('WORKSPACE VISIBILITY challenge_start at=$requestedAt request_id=$requestId');
    try {
      final response = await _client
          .get(Uri.parse('$baseUrl/api/v1/task/${Uri.encodeComponent(requestId)}/workspace-visibility'))
          .timeout(const Duration(seconds: 3));
      final responseAt = DateTime.now().toIso8601String();
      if (response.statusCode != 200) {
        debugPrint(
          'WORKSPACE VISIBILITY challenge_end at=$responseAt request_id=$requestId '
          'http=${response.statusCode} state=unavailable',
        );
        return null;
      }
      final data = jsonDecode(response.body);
      if (data is! Map<String, dynamic> || data['success'] != true) {
        debugPrint(
          'WORKSPACE VISIBILITY challenge_end at=$responseAt request_id=$requestId state=invalid',
        );
        return null;
      }
      final state = data['status']?.toString() ?? 'unknown';
      debugPrint(
        'WORKSPACE VISIBILITY challenge_end at=$responseAt request_id=$requestId state=$state',
      );
      if (state != 'pending' || data['challenge'] is! Map<String, dynamic>) {
        return null;
      }
      return data['challenge'] as Map<String, dynamic>;
    } catch (error) {
      debugPrint(
        'WORKSPACE VISIBILITY challenge_error at=${DateTime.now().toIso8601String()} '
        'request_id=$requestId reason=${error.runtimeType}',
      );
      return null;
    }
  }

  static Future<Map<String, dynamic>?> reportVisibilityEvidence({
    required String requestId,
    required String token,
    required List<String> renderedPaths,
  }) async {
    if (requestId.trim().isEmpty || token.trim().isEmpty || renderedPaths.isEmpty) {
      return null;
    }
    try {
      final response = await _client
          .post(
            Uri.parse('$baseUrl/api/v1/task/${Uri.encodeComponent(requestId)}/workspace-visibility'),
            headers: _jsonHeaders,
            body: jsonEncode({
              'token': token,
              'rendered_paths': renderedPaths,
            }),
          )
          .timeout(const Duration(seconds: 3));
      if (response.statusCode != 200) return null;
      final data = jsonDecode(response.body);
      if (data is! Map<String, dynamic>) return null;
      return data;
    } catch (_) {
      return null;
    }
  }

  static Future<List<Map<String, dynamic>>> scanWorkspace({String path = '.'}) async {
    try {
      final uri = Uri.parse('$baseUrl/api/v1/workspace/scan').replace(queryParameters: {'path': path});
      final response = await _client.get(uri).timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) {
        debugPrint('WORKSPACE SCAN failed http=${response.statusCode}');
        return [];
      }
      final data = jsonDecode(response.body);
      if (data is! Map<String, dynamic> || data['files'] is! List) {
        debugPrint('WORKSPACE SCAN failed reason=invalid_payload');
        return [];
      }
      final rawFiles = data['files'] as List<dynamic>;
      final files = <Map<String, dynamic>>[];
      for (final entry in rawFiles) {
        if (entry is! Map<String, dynamic>) {
          debugPrint('WORKSPACE SCAN failed reason=invalid_entry index=${files.length}');
          return [];
        }
        final path = entry['path'];
        final type = entry['type'];
        if (path is! String || path.isEmpty || (type != 'file' && type != 'directory')) {
          debugPrint('WORKSPACE SCAN failed reason=invalid_entry_fields index=${files.length}');
          return [];
        }
        files.add(<String, dynamic>{'path': path, 'type': type});
      }
      debugPrint(
        'WORKSPACE SCAN status=200 api_count=${data['count']} parsed_entries=${files.length}',
      );
      return files;
    } catch (error) {
      debugPrint('WORKSPACE SCAN failed reason=${error.runtimeType}');
      return [];
    }
  }
}

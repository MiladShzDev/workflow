import 'dart:convert';

import 'package:http/http.dart' as http;


class ProviderService {

  static const String baseUrl =
      'http://127.0.0.1:8765';


  static Future<bool> registerProvider(
      String provider,
      ) async {

    final response = await http.post(
      Uri.parse(
        '$baseUrl/api/v1/providers/$provider/register',
      ),
      headers: {
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'controller': 'webview',
      }),
    );

    if (response.statusCode != 200) {
      return false;
    }

    final data = jsonDecode(
      response.body,
    );

    return data['success'] == true;
  }


  static Future<bool> disconnectProvider(
      String provider,
      ) async {

    final response = await http.post(
      Uri.parse(
        '$baseUrl/api/v1/providers/$provider/disconnect',
      ),
    );

    if (response.statusCode != 200) {
      return false;
    }

    final data = jsonDecode(
      response.body,
    );

    return data['success'] == true;
  }


  static Future<List<Map<String, dynamic>>> getProviders() async {

    final response = await http.get(
      Uri.parse(
        '$baseUrl/api/v1/providers',
      ),
    );

    if (response.statusCode != 200) {
      throw Exception(
        'Failed to load providers',
      );
    }

    final data = jsonDecode(
      response.body,
    );

    return (data['providers'] as List)
        .map(
          (item) => Map<String, dynamic>.from(item),
        )
        .toList();
  }

  static Future<Map<String, dynamic>> sendPrompt(
      String provider,
      String prompt,
      ) async {

    final response = await http.post(
      Uri.parse(
        '$baseUrl/api/v1/providers/$provider/send',
      ),
      headers: {
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'prompt': prompt,
      }),
    );


    if (response.statusCode != 200) {
      throw Exception(
        'Failed to send prompt',
      );
    }


    return Map<String, dynamic>.from(
      jsonDecode(
        response.body,
      ),
    );
  }


  static Future<bool> updateController(
      String provider,
      ) async {

    final response = await http.post(
      Uri.parse(
        '$baseUrl/api/v1/providers/$provider/controller',
      ),
      headers: {
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'controller': 'flutter_webview',
      }),
    );


    if (response.statusCode != 200) {
      return false;
    }


    final data = jsonDecode(
      response.body,
    );


    return data['success'] == true;
  }
}

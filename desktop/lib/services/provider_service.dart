import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;


class ProviderService {

  static const String baseUrl =
      'http://127.0.0.1:8765';


  static const Duration requestTimeout =
      Duration(seconds: 10);

  static const Duration pollInterval =
      Duration(milliseconds: 500);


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


  static Future<Map<String, dynamic>> getRequestStatus(
      String requestId,
      ) async {

    final response = await http
        .get(
          Uri.parse(
            '$baseUrl/api/v1/providers/request/$requestId',
          ),
        )
        .timeout(requestTimeout);

    if (response.statusCode != 200) {
      throw Exception(
        'Failed to get request status',
      );
    }

    final data = Map<String, dynamic>.from(
      jsonDecode(
        response.body,
      ),
    );

    if (data['success'] != true) {
      throw Exception(
        data['reason'] ?? 'Request not found',
      );
    }

    return Map<String, dynamic>.from(
      data['request'] as Map,
    );
  }


  static Future<Map<String, dynamic>> waitForCompletion(
      String requestId,
      ) async {

    while (true) {
      final request = await getRequestStatus(requestId);
      final status = request['status'];

      if (status == 'completed' || status == 'failed') {
        return request;
      }

      await Future.delayed(
        pollInterval,
      );
    }
  }


  static Future<Map<String, dynamic>> sendPromptAndWait(
      String provider,
      String prompt,
      ) async {

    final queued = await sendPrompt(
      provider,
      prompt,
    );

    final requestId = queued['request_id'] as String?;

    if (requestId == null || requestId.isEmpty) {
      throw Exception(
        'Provider request did not return request_id',
      );
    }

    return waitForCompletion(
      requestId,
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

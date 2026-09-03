import 'dart:convert';
import 'package:http/http.dart' as http;


class EventClient {


  static Future<void> send(
      Map<String, dynamic> event,
  ) async {


    await http.post(
      Uri.parse(
        "http://127.0.0.1:8765/api/v1/events/publish",
      ),

      headers: {
        "Content-Type": "application/json",
      },

      body: jsonEncode(event),

    );


  }


}

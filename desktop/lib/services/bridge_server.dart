import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:shelf/shelf.dart';
import 'package:shelf/shelf_io.dart' as shelf_io;

import 'webview_bridge_service.dart';



class BridgeServer {


  static HttpServer? _server;



  static Future<void> start() async {


    if (_server != null) {
      return;
    }



    final handler =
    const Pipeline()
        .addMiddleware(
      logRequests(),
    )
        .addHandler(
      _handle,
    );



    _server =
    await shelf_io.serve(
      handler,
      '127.0.0.1',
      9876,
    );


  }





  static Future<Response> _handle(
      Request request,
      ) async {



    if (
    request.method == 'POST' &&
        request.url.path == 'send'
    ) {



      final body =
      await request.readAsString();



      final data =
      jsonDecode(body);



      final success =
      await WebViewBridgeService.send(
        data['provider'],
        data['prompt'],
        data['request_id'],
      );


      return Response.ok(

        jsonEncode({

          'success': success,

        }),

        headers: {

          'Content-Type':
          'application/json',

        },

      );


    }





    if (
    request.method == 'GET' &&
        request.url.path == 'response'
    ) {



      final provider =
      request.url.queryParameters['provider'];



      if (provider == null) {

        return Response.badRequest();

      }



      final response =
      await WebViewBridgeService.readLastResponse(
        provider,
      );



      return Response.ok(

        jsonEncode({

          'success': true,

          'response': response,

        }),

        headers: {

          'Content-Type':
          'application/json',

        },

      );


    }





    return Response.notFound(
      'Not found',
    );


  }


}
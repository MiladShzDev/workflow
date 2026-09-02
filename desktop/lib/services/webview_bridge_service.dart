import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';


class WebViewBridgeService {


  static final Map<String, WebViewController> _controllers = {};



  static void register(
      String provider,
      WebViewController controller,
      ) {

    _controllers[provider] = controller;

  }



  static bool exists(
      String provider,
      ) {

    return _controllers.containsKey(provider);

  }




  static Future<bool> send(
      String provider,
      String prompt,
      ) async {


    final controller =
    _controllers[provider];


    if (controller == null) {

      return false;

    }



    final escaped =
    prompt
        .replaceAll(
      '\\',
      '\\\\',
    )
        .replaceAll(
      "'",
      "\\'",
    )
        .replaceAll(
      '\n',
      '\\n',
    );



    final result =
    await controller.runJavaScriptReturningResult(
      '''
      (() => {

        const text = '$escaped';


        const input =
          document.querySelector(
            'textarea'
          )
          ||
          document.querySelector(
            '[contenteditable="true"]'
          );



        if (!input) {

          return "NO_INPUT";

        }



        input.focus();



        if(
          input.tagName === "TEXTAREA"
        ){

          const setter =
            Object.getOwnPropertyDescriptor(
              HTMLTextAreaElement.prototype,
              "value"
            ).set;


          setter.call(
            input,
            text
          );


        } else {


          input.textContent = text;


        }



        input.dispatchEvent(
          new InputEvent(
            "input",
            {
              bubbles:true,
              inputType:"insertText",
              data:text
            }
          )
        );



        return JSON.stringify({
          value:text,
          length:text.length
        });



      })();
      ''',
    );



    debugPrint(
      "SEND RESULT: $result",
    );



    return result.toString().contains(
      "length",
    );

  }






  static Future<String?> readLastResponse(
      String provider,
      ) async {


    final controller =
    _controllers[provider];


    if(controller == null){

      return null;

    }



    final result =
    await controller.runJavaScriptReturningResult(
      '''
      (() => {


        const messages =
        document.querySelectorAll(
          '[data-message-author-role="assistant"]'
        );


        if(messages.length === 0){

          return "";

        }



        return messages[
          messages.length - 1
        ].innerText || "";


      })();
      ''',
    );



    return result.toString();

  }


}
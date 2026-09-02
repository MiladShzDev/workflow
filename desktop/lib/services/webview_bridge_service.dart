import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

class WebViewBridgeService {
  static final Map<String, WebViewController> _controllers = {};

  static void register(String provider, WebViewController controller) {
    _controllers[provider] = controller;
  }

  static bool exists(String provider) {
    return _controllers.containsKey(provider);
  }

  static Future<bool> send(String provider, String prompt) async {
    final controller = _controllers[provider];

    if (controller == null) {
      return false;
    }

    final escaped = prompt
        .replaceAll('\\', '\\\\')
        .replaceAll("'", "\\'")
        .replaceAll('\n', '\\n');

    final result = await controller.runJavaScriptReturningResult('''
      (() => {

        const text = '$escaped';


        const inputs = [
  ...document.querySelectorAll('textarea'),
  ...document.querySelectorAll('[contenteditable="true"]')
];


const input =
  inputs.find(
    el => {
      const rect = el.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0;
    }
  );


        if (!input) {

  return "NO_VISIBLE_INPUT";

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


       setTimeout(() => {


  const buttons =
    Array.from(
      document.querySelectorAll(
        "button"
      )
    );


  const sendButton =
    buttons.find(
      b => {

        const label =
          (
            b.getAttribute("aria-label")
            ||
            ""
          ).toLowerCase();


        const title =
          (
            b.getAttribute("title")
            ||
            ""
          ).toLowerCase();


        return (
          label.includes("send")
          ||
          title.includes("send")
        );

      }
    );



  if(sendButton){

    sendButton.click();

  }


},1000);

        return JSON.stringify({
          value:text,
          length:text.length
        });



      })();
      ''');

    debugPrint("SEND RESULT: $result");

    return result.toString().contains("length");
  }

  static Future<String?> readLastResponse(String provider) async {
    final controller = _controllers[provider];

    if (controller == null) {
      return null;
    }

    final result = await controller.runJavaScriptReturningResult('''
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
      ''');

    return result.toString();
  }
}

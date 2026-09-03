import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

import 'event_client.dart';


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
      String requestId,
      ) async {

    final controller =
    _controllers[provider];

    if (controller == null) {
      return false;
    }


    final escaped = prompt
        .replaceAll('\\', '\\\\')
        .replaceAll("'", "\\'")
        .replaceAll('\n', '\\n');


    final result =
    await controller.runJavaScriptReturningResult('''
(() => {

const text = '$escaped';

const inputs = [
  ...document.querySelectorAll("textarea"),
  ...document.querySelectorAll('[contenteditable="true"]')
];

const input = inputs.find((el) => {

  const r = el.getBoundingClientRect();

  return r.width > 0 && r.height > 0;

});


if (!input) {
  return "NO_INPUT";
}


input.focus();


if (input.tagName === "TEXTAREA") {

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
      bubbles: true,
      inputType: "insertText",
      data: text
    }
  )
);


setTimeout(() => {

  const buttons =
    Array.from(
      document.querySelectorAll("button")
    );

  const send =
    buttons.find((b) => {

      const label =
        (
          b.getAttribute("aria-label") || ""
        ).toLowerCase();

      return label.includes("send");

    });


  if (send) {
    send.click();
  }

}, 800);


return JSON.stringify({
  value: text,
  length: text.length
});

})();
''');


    debugPrint(
        "SEND RESULT: $result"
    );


    await observeResponse(
      provider,
      requestId,
    );


    return result
        .toString()
        .contains("length");
  }


  static Future<void> observeResponse(
      String provider,
      String requestId,
      ) async {

    final controller =
    _controllers[provider];

    if (controller == null) {
      return;
    }


    debugPrint(
        "OBSERVER STARTED FOR $provider REQUEST $requestId"
    );


    String previous = "";


    Timer.periodic(
      const Duration(seconds: 2),
          (timer) async {

        try {

          final result =
          await controller.runJavaScriptReturningResult('''
(() => {
  return document.body.innerText;
})();
''');


          final text =
          result.toString();


          debugPrint(
              "PAGE TEXT LENGTH: ${text.length}"
          );


          if (text == previous) {
            return;
          }


          final newText =
              text;


          if (
          newText.contains("ChatGPT said:") &&
              newText.length > 150
          ) {

            final event = {
              "type": "execution_completed",
              "request_id": requestId,
              "provider": provider,
              "data": {
                "response": newText,
              },
            };


            try {

              await EventClient.send(
                event,
              );


              debugPrint(
                  "EXECUTION COMPLETED EVENT SENT"
              );


              timer.cancel();

            } catch (error) {

              debugPrint(
                  "EVENT SEND ERROR: $error"
              );

            }

          }


          previous = text;

        } catch (error) {

          debugPrint(
              "OBSERVER ERROR: $error"
          );

        }

      },
    );
  }


  static Future<String?> readLastResponse(
      String provider,
      ) async {

    final controller =
    _controllers[provider];

    if (controller == null) {
      return null;
    }


    try {

      final result =
      await controller.runJavaScriptReturningResult('''
(() => {
  return document.body.innerText;
})();
''');


      return result.toString();

    } catch (error) {

      debugPrint(
          "READ RESPONSE ERROR: $error"
      );

      return null;
    }
  }
}
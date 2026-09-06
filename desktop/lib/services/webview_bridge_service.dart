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

  static bool exists(String provider) {
    return _controllers.containsKey(provider);
  }

  static Future<Map<String, dynamic>> send(
      String provider,
      String prompt,
      String requestId,
      ) async {
    final controller = _controllers[provider];

    if (controller == null) {
      debugPrint(
        "SEND FAILED: controller not found for $provider",
      );

      return {
        "success": false,
        "provider": provider,
        "request_id": requestId,
        "reason": "controller_not_found",
        "response": "",
      };
    }

    final escaped = prompt
        .replaceAll('\\', '\\\\')
        .replaceAll("'", "\\'")
        .replaceAll('\n', '\\n')
        .replaceAll('\r', '\\r');

    final result = await controller.runJavaScriptReturningResult('''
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
    const descriptor =
      Object.getOwnPropertyDescriptor(
        HTMLTextAreaElement.prototype,
        "value"
      );

    if (descriptor && descriptor.set) {
      descriptor.set.call(input, text);
    } else {
      input.value = text;
    }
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
    const buttons = Array.from(
      document.querySelectorAll("button")
    );

    const send = buttons.find((b) => {
      const label =
        (b.getAttribute("aria-label") || "").toLowerCase();

      const title =
        (b.getAttribute("title") || "").toLowerCase();

      const textContent =
        (b.textContent || "").trim().toLowerCase();

      return (
        label.includes("send") ||
        title.includes("send") ||
        textContent === "send"
      );
    });

    if (send) {
      send.click();
    }
  }, 800);

  return JSON.stringify({
    success: true,
    value: text,
    length: text.length
  });
})();
''');

    debugPrint(
      "SEND RESULT: $result",
    );

    if (result.toString() == "NO_INPUT") {
      return {
        "success": false,
        "provider": provider,
        "request_id": requestId,
        "reason": "input_not_found",
        "response": "",
      };
    }

    if (!result.toString().contains('"success":true')) {
      return {
        "success": false,
        "provider": provider,
        "request_id": requestId,
        "reason": "prompt_injection_failed",
        "response": "",
      };
    }

    final response = await observeResponse(
      provider,
      requestId,
      prompt,
    );

    if (response == null || response.trim().isEmpty) {
      return {
        "success": false,
        "provider": provider,
        "request_id": requestId,
        "reason": "response_not_received",
        "response": "",
      };
    }

    return {
      "success": true,
      "provider": provider,
      "request_id": requestId,
      "response": response,
    };
  }

  static Future<String?> observeResponse(
      String provider,
      String requestId,
      String prompt,
      ) async {
    final controller = _controllers[provider];

    if (controller == null) {
      return null;
    }

    debugPrint(
      "OBSERVER STARTED FOR $provider REQUEST $requestId",
    );

    final initialText =
    await _readProviderResponse(controller, provider);

    final initialSignature =
    initialText == null
        ? null
        : _normalize(initialText);

    const timeout = Duration(seconds: 60);
    const interval = Duration(seconds: 2);

    final deadline =
    DateTime.now().add(timeout);

    String? lastSignature;
    String? lastResponse;
    int stableCount = 0;

    while (DateTime.now().isBefore(deadline)) {
      try {
        await Future.delayed(interval);

        final response =
        await _readProviderResponse(
          controller,
          provider,
        );

        if (response == null ||
            response.trim().isEmpty) {
          continue;
        }

        debugPrint(
          "RESPONSE LENGTH: ${response.length}",
        );

        final signature =
        _normalize(response);

        if (signature.isEmpty) {
          continue;
        }

        if (initialSignature != null &&
            signature == initialSignature) {
          continue;
        }

        if (_normalize(response) ==
            _normalize(prompt)) {
          continue;
        }

        if (signature == lastSignature) {
          stableCount++;
        } else {
          lastSignature = signature;
          lastResponse = response;
          stableCount = 1;
        }

        debugPrint(
          "RESPONSE STABILITY: $stableCount/2",
        );

        if (stableCount < 2) {
          continue;
        }

        final finalResponse =
        lastResponse?.trim();

        if (finalResponse == null ||
            finalResponse.isEmpty) {
          continue;
        }

        final event = {
          "type": "execution_completed",
          "request_id": requestId,
          "provider": provider,
          "data": {
            "response": finalResponse,
          },
        };

        try {
          await EventClient.send(event);

          debugPrint(
            "EXECUTION COMPLETED EVENT SENT",
          );
        } catch (error) {
          debugPrint(
            "EVENT SEND ERROR: $error",
          );
        }

        return finalResponse;
      } catch (error) {
        debugPrint(
          "OBSERVER ERROR: $error",
        );
      }
    }

    debugPrint(
      "OBSERVER TIMEOUT FOR $provider REQUEST $requestId",
    );

    return null;
  }

  static Future<String?> _readProviderResponse(
      WebViewController controller,
      String provider,
      ) async {
    if (provider == "chatgpt_web") {
      return _readChatGPTResponse(controller);
    }

    return _readPageText(controller);
  }

  static Future<String?> _readChatGPTResponse(
      WebViewController controller,
      ) async {
    try {
      final result =
      await controller.runJavaScriptReturningResult('''
(() => {

  const messages = Array.from(
    document.querySelectorAll(
      "[data-message-author-role='assistant']"
    )
  );

  if (messages.length === 0) {
    return "";
  }

  const last =
    messages[messages.length - 1];

  const text =
    (last.innerText || "").trim();

  if (!text) {
    return "";
  }

  return text;

})();
''');


      final response =
      result.toString().trim();


      if (response.isEmpty) {
        return null;
      }


      return response;

    } catch (error) {

      debugPrint(
        "CHATGPT RESPONSE READ ERROR: $error",
      );

      return null;
    }
  }

  static Future<String?> _readPageText(
      WebViewController controller,
      ) async {
    try {
      final result =
      await controller.runJavaScriptReturningResult('''
(() => {
  return document.body.innerText;
})();
''');

      final text =
      result.toString().trim();

      if (text.isEmpty) {
        return null;
      }

      return text;
    } catch (error) {
      debugPrint(
        "READ PAGE ERROR: $error",
      );

      return null;
    }
  }




  static String _normalize(
      String value,
      ) {
    return value
        .replaceAll(
      RegExp(r'\s+'),
      ' ',
    )
        .trim()
        .toLowerCase();
  }

  static Future<String?> readLastResponse(
      String provider,
      ) async {
    final controller =
    _controllers[provider];

    if (controller == null) {
      return null;
    }

    return _readProviderResponse(
      controller,
      provider,
    );
  }
}
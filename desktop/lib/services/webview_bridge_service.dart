import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

import 'event_client.dart';

class WebViewBridgeService {
  static final Map<String, WebViewController> _controllers = {};

  static void register(String provider, WebViewController controller) {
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
      debugPrint("SEND FAILED: controller not found for $provider");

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

    debugPrint("SEND RESULT: $result");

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

    final response = await observeResponse(provider, requestId, prompt);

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

    debugPrint("OBSERVER STARTED FOR $provider REQUEST $requestId");

    final initialText = await _readPageText(controller);

    if (initialText == null) {
      return null;
    }

    final initialSignature = _extractResponseSignature(provider, initialText);

    const timeout = Duration(seconds: 60);
    const interval = Duration(seconds: 2);

    final deadline = DateTime.now().add(timeout);

    while (DateTime.now().isBefore(deadline)) {
      try {
        await Future.delayed(interval);

        final text = await _readPageText(controller);

        if (text == null) {
          continue;
        }

        debugPrint("PAGE TEXT LENGTH: ${text.length}");

        final currentSignature = _extractResponseSignature(provider, text);

        if (currentSignature == null) {
          continue;
        }

        if (currentSignature == initialSignature) {
          continue;
        }

        final response = _extractLatestResponse(provider, text);

        if (response == null || response.trim().isEmpty) {
          continue;
        }

        if (_normalize(response) == _normalize(prompt)) {
          continue;
        }

        final event = {
          "type": "execution_completed",
          "request_id": requestId,
          "provider": provider,
          "data": {"response": response},
        };

        try {
          await EventClient.send(event);

          debugPrint("EXECUTION COMPLETED EVENT SENT");
        } catch (error) {
          debugPrint("EVENT SEND ERROR: $error");
        }

        return response;
      } catch (error) {
        debugPrint("OBSERVER ERROR: $error");
      }
    }

    debugPrint("OBSERVER TIMEOUT FOR $provider REQUEST $requestId");

    return null;
  }

  static Future<String?> _readPageText(WebViewController controller) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  return document.body.innerText;
})();
''');

      return result.toString();
    } catch (error) {
      debugPrint("READ PAGE ERROR: $error");

      return null;
    }
  }

  static String? _extractLatestResponse(String provider, String text) {
    if (provider == "chatgpt_web") {
      return _extractChatGPTResponse(text);
    }

    return _extractGenericResponse(text);
  }

  static String? _extractChatGPTResponse(String text) {
    const marker = "ChatGPT said:";

    final index = text.lastIndexOf(marker);

    if (index == -1) {
      return null;
    }

    var response = text.substring(index + marker.length);

    const footers = [
      "ChatGPT can make mistakes.",
      "ChatGPT may make mistakes.",
      "Check important info.",
    ];

    var endIndex = response.length;

    for (final footer in footers) {
      final footerIndex = response.indexOf(footer);

      if (footerIndex != -1 && footerIndex < endIndex) {
        endIndex = footerIndex;
      }
    }

    response = response.substring(0, endIndex);

    response = response.trim();

    if (response.isEmpty) {
      return null;
    }

    return response;
  }

  static String? _extractGenericResponse(String text) {
    final lines = text
        .split('\n')
        .map((line) => line.trim())
        .where((line) => line.isNotEmpty)
        .toList();

    if (lines.isEmpty) {
      return null;
    }

    return lines.last;
  }

  static String? _extractResponseSignature(String provider, String text) {
    final response = _extractLatestResponse(provider, text);

    if (response == null) {
      return null;
    }

    return _normalize(response);
  }

  static String _normalize(String value) {
    return value.replaceAll(RegExp(r'\s+'), ' ').trim().toLowerCase();
  }

  static Future<String?> readLastResponse(String provider) async {
    final controller = _controllers[provider];

    if (controller == null) {
      return null;
    }

    return _readPageText(controller);
  }
}

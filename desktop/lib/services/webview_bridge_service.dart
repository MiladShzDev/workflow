import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

import 'event_client.dart';

class WebViewBridgeService {
  static final Map<String, WebViewController> _controllers = {};
  static final Set<String> _activeRequests = {};
  static final Set<String> _cancelledRequests = {};

  static const Duration javascriptTimeout = Duration(seconds: 10);
  static const Duration responseTimeout = Duration(seconds: 60);
  static const Duration responsePollInterval = Duration(seconds: 1);
  static const int requiredStableSamples = 3;

  static void register(String provider, WebViewController controller) {
    _controllers[provider] = controller;
  }

  static void unregister(String provider) {
    _controllers.remove(provider);
  }

  static bool exists(String provider) {
    return _controllers.containsKey(provider);
  }

  static bool isActive(String requestId) {
    return _activeRequests.contains(requestId);
  }

  static bool cancel(String requestId) {
    if (!_activeRequests.contains(requestId)) return false;
    _cancelledRequests.add(requestId);
    return true;
  }

  static bool _isCancelled(String requestId) {
    return _cancelledRequests.contains(requestId);
  }

  static void _startRequest(String requestId) {
    _activeRequests.add(requestId);
    _cancelledRequests.remove(requestId);
  }

  static void _finishRequest(String requestId) {
    _activeRequests.remove(requestId);
    _cancelledRequests.remove(requestId);
  }

  static Map<String, dynamic> _failure(
    String provider,
    String requestId,
    String reason,
  ) {
    return {
      'success': false,
      'provider': provider,
      'request_id': requestId,
      'reason': reason,
      'response': '',
    };
  }

  static Future<Map<String, dynamic>> send(
    String provider,
    String prompt,
    String requestId,
  ) async {
    if (_isCancelled(requestId)) {
      return _failure(provider, requestId, 'cancelled');
    }

    final controller = _controllers[provider];

    if (controller == null) {
      debugPrint('SEND FAILED: controller not found for $provider');
      return _failure(provider, requestId, 'controller_not_found');
    }

    _startRequest(requestId);

    try {
      if (_isCancelled(requestId)) {
        return _failure(provider, requestId, 'cancelled');
      }

      Object? result;
      try {
        result = await controller
            .runJavaScriptReturningResult(
              _buildSubmitScript(prompt, requestId),
            )
            .timeout(javascriptTimeout);
      } on TimeoutException {
        return _failure(provider, requestId, 'javascript_timeout');
      } catch (error) {
        debugPrint('SEND JAVASCRIPT ERROR: $error');
        return _failure(provider, requestId, 'provider_disconnected');
      }

      if (_isCancelled(requestId)) {
        return _failure(provider, requestId, 'cancelled');
      }

      debugPrint('SEND RESULT: $result');

      if (result.toString() == 'NO_INPUT') {
        return _failure(provider, requestId, 'input_not_found');
      }

      if (!result.toString().contains('"success":true')) {
        return _failure(provider, requestId, 'prompt_injection_failed');
      }

      await Future.delayed(submitSettleDelay);

      if (_isCancelled(requestId)) {
        return _failure(provider, requestId, 'cancelled');
      }

      Object? submitResult;
      try {
        submitResult = await controller
            .runJavaScriptReturningResult(
              _readSubmitResultScript(requestId),
            )
            .timeout(javascriptTimeout);
      } on TimeoutException {
        return _failure(provider, requestId, 'javascript_timeout');
      } catch (error) {
        debugPrint('SUBMIT RESULT READ ERROR: $error');
        return _failure(provider, requestId, 'provider_disconnected');
      }

      final decodedSubmitResult = _decodeJavaScriptResult(submitResult);
      if (decodedSubmitResult is! Map<String, dynamic> ||
          decodedSubmitResult['submitted'] != true) {
        debugPrint('SUBMIT FAILED: $decodedSubmitResult');
        return _failure(provider, requestId, 'submit_not_found');
      }

      debugPrint(
        'SUBMIT STRATEGY: ${decodedSubmitResult['strategy']}',
      );

      final observation = await _observeResponse(
        provider,
        requestId,
        prompt,
        controller,
      );

      if (observation.reason != null) {
        return _failure(provider, requestId, observation.reason!);
      }

      final response = observation.response;
      if (response == null || response.trim().isEmpty) {
        return _failure(provider, requestId, 'response_not_received');
      }

      return {
        'success': true,
        'provider': provider,
        'request_id': requestId,
        'response': response,
      };
    } finally {
      _finishRequest(requestId);
    }
  }

  static const Duration submitSettleDelay = Duration(milliseconds: 900);

  static String _buildSubmitScript(String prompt, String requestId) {
    final encodedPrompt = jsonEncode(prompt);
    final encodedRequestId = jsonEncode(requestId);

    return '''
(() => {
  const text = $encodedPrompt;
  const requestId = $encodedRequestId;
  const storageKey = "__myagentSubmitResult_" + requestId;

  const record = (strategy, error) => {
    const result = {
      submitted: strategy !== null,
      strategy,
      error: error || null
    };

    try {
      sessionStorage.setItem(storageKey, JSON.stringify(result));
    } catch (_) {}

    try {
      window.__myagentSubmitResults =
          window.__myagentSubmitResults || {};
      window.__myagentSubmitResults[requestId] = result;
    } catch (_) {}
  };

  const verifySubmissionState = (strategy, error) => {
    const readInputValue = () => {
      if (input.tagName === "TEXTAREA") {
        return input.value || "";
      }
      return (input.innerText || input.textContent || "").trim();
    };

    setTimeout(() => {
      const currentValue = readInputValue().trim();
      const inputCleared = currentValue.length === 0;
      const inputDetached = !document.contains(input);

      record(
        inputCleared || inputDetached ? strategy : null,
        inputCleared || inputDetached ? null : "submission_not_observed"
      );
    }, 350);
  };

  const isUsable = (element) => {
    if (!element) return false;
    if (element.disabled) return false;
    if (element.getAttribute("aria-disabled") === "true") return false;

    const rect = element.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return false;

    const style = getComputedStyle(element);
    return style.display !== "none" && style.visibility !== "hidden";
  };

  const inputCandidates = [
    ...document.querySelectorAll("textarea"),
    ...document.querySelectorAll('[contenteditable="true"]')
  ];

  const input = inputCandidates.find((element) => {
    const rect = element.getBoundingClientRect();
    return rect.width > 0 &&
        rect.height > 0 &&
        getComputedStyle(element).visibility !== "hidden";
  });

  if (!input) return "NO_INPUT";

  input.focus();

  if (input.tagName === "TEXTAREA") {
    const descriptor = Object.getOwnPropertyDescriptor(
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

  input.dispatchEvent(new InputEvent("input", {
    bubbles: true,
    inputType: "insertText",
    data: text
  }));
  input.dispatchEvent(new Event("change", { bubbles: true }));

  setTimeout(() => {
    const form = input.closest("form");
    const scopedSubmitButtons = form
        ? [...form.querySelectorAll('button[type="submit"]')].filter(isUsable)
        : [];
    const submitButtons = scopedSubmitButtons.length > 0
        ? scopedSubmitButtons
        : [...document.querySelectorAll('button[type="submit"]')].filter(isUsable);

    if (submitButtons.length > 0) {
      try {
        submitButtons[0].click();
        record("button[type=submit]", null);
        return;
      } catch (_) {
        try {
          if (form && typeof form.requestSubmit === "function") {
            form.requestSubmit(submitButtons[0]);
            record("form.requestSubmit", null);
            return;
          }
        } catch (_) {}
      }
    }

    const scopedControls = form
        ? [...form.querySelectorAll("button,[role=button]")].filter(isUsable)
        : [];
    const accessibleControls = scopedControls.length > 0
        ? scopedControls
        : [...document.querySelectorAll("button,[role=button]")].filter(isUsable);

    const hasSubmitMetadata = (element) => {
      const label = (
        element.getAttribute("aria-label") || ""
      ).trim().toLowerCase();
      const title = (
        element.getAttribute("title") || ""
      ).trim().toLowerCase();
      const name = (
        element.getAttribute("name") || ""
      ).trim().toLowerCase();
      const textContent = (
        element.textContent || ""
      ).trim().toLowerCase();

      return (
        label.includes("send") ||
        label.includes("submit") ||
        title.includes("send") ||
        title.includes("submit") ||
        name.includes("send") ||
        name.includes("submit") ||
        textContent === "send" ||
        textContent === "submit"
      );
    };

    const accessibleSubmit = accessibleControls.find(hasSubmitMetadata);

    if (accessibleSubmit) {
      try {
        accessibleSubmit.click();
        verifySubmissionState("accessible-control", null);
        return;
      } catch (_) {}
    }

    const inputRect = input.getBoundingClientRect();
    const inputCenterY = inputRect.top + inputRect.height / 2;

    const nearbyControls = accessibleControls
        .map((element) => {
          const rect = element.getBoundingClientRect();
          const controlCenterY = rect.top + rect.height / 2;
          const horizontalDistance = Math.abs(
            rect.left - inputRect.right,
          );
          const verticalDistance = Math.abs(
            controlCenterY - inputCenterY,
          );
          const rightOfInput = rect.left >= inputRect.left;
          const noText = (element.textContent || "").trim().length === 0;

          let score = 0;
          if (rightOfInput) score += 25;
          if (noText) score += 10;
          if (horizontalDistance <= 320) score += 25;
          if (verticalDistance <= Math.max(inputRect.height * 1.5, 64)) {
            score += 20;
          }
          if (form && element.closest("form") === form) score += 30;
          if (element.querySelector("svg")) score += 10;
          if (rightOfInput) {
            score += Math.max(
              0,
              Math.min(rect.left - inputRect.left, 200),
            ) / 5;
          }

          return {element, score, rect};
        })
        .filter((candidate) => {
          const maxVerticalDistance = Math.max(inputRect.height * 1.5, 64);
          const rect = candidate.rect;
          const horizontalDistance = Math.abs(rect.left - inputRect.right);
          const controlCenterY = rect.top + rect.height / 2;
          const verticalDistance = Math.abs(controlCenterY - inputCenterY);

          return (
            horizontalDistance <= 320 &&
            verticalDistance <= maxVerticalDistance
          );
        })
        .sort((a, b) => b.score - a.score);

    if (nearbyControls.length > 0) {
      try {
        nearbyControls[0].element.click();
        verifySubmissionState("near-input-control", null);
        return;
      } catch (_) {}
    }

    try {
      input.focus();
      const eventInit = {
        bubbles: true,
        cancelable: true,
        key: "Enter",
        code: "Enter",
        keyCode: 13,
        which: 13
      };

      input.dispatchEvent(new KeyboardEvent("keydown", eventInit));
      input.dispatchEvent(new KeyboardEvent("keypress", eventInit));
      input.dispatchEvent(new KeyboardEvent("keyup", eventInit));
      verifySubmissionState("enter-key", null);
    } catch (error) {
      record(null, "enter_key_failed");
    }
  }, 800);

  return JSON.stringify({
    success: true,
    value: text,
    length: text.length
  });
})();
''';
  }

  static String _readSubmitResultScript(String requestId) {
    final encodedRequestId = jsonEncode(requestId);

    return '''
(() => {
  const requestId = $encodedRequestId;
  const storageKey = "__myagentSubmitResult_" + requestId;

  let result = null;

  try {
    const stored = sessionStorage.getItem(storageKey);
    if (stored) result = JSON.parse(stored);
    sessionStorage.removeItem(storageKey);
  } catch (_) {}

  if (!result) {
    try {
      const store = window.__myagentSubmitResults || {};
      result = store[requestId] || null;
      delete store[requestId];
    } catch (_) {}
  }

  return JSON.stringify(result || {
    submitted: false,
    strategy: null,
    error: "submit_result_missing"
  });
})();
''';
  }

  @visibleForTesting
  static String submitStrategyScriptForTesting(
    String prompt,
    String requestId,
  ) {
    return _buildSubmitScript(prompt, requestId);
  }

  static Future<String?> observeResponse(
    String provider,
    String requestId,
    String prompt,
  ) async {
    final controller = _controllers[provider];
    if (controller == null) return null;

    final observation = await _observeResponse(
      provider,
      requestId,
      prompt,
      controller,
    );
    return observation.response;
  }

  static Future<_ObservationResult> _observeResponse(
    String provider,
    String requestId,
    String prompt,
    WebViewController controller,
  ) async {
    debugPrint('OBSERVER STARTED FOR $provider REQUEST $requestId');

    final initialText = await _readProviderResponse(controller, provider);
    final initialSignature = initialText == null
        ? null
        : _normalize(initialText);
    final deadline = DateTime.now().add(responseTimeout);

    String? lastSignature;
    String? lastResponse;
    int stableCount = 0;

    while (DateTime.now().isBefore(deadline)) {
      if (_isCancelled(requestId)) {
        debugPrint('OBSERVER CANCELLED FOR $provider REQUEST $requestId');
        return const _ObservationResult(reason: 'cancelled');
      }

      if (_controllers[provider] != controller) {
        debugPrint('OBSERVER DISCONNECTED FOR $provider REQUEST $requestId');
        return const _ObservationResult(reason: 'provider_disconnected');
      }

      try {
        await Future.delayed(responsePollInterval);

        if (_isCancelled(requestId)) {
          return const _ObservationResult(reason: 'cancelled');
        }

        if (_controllers[provider] != controller) {
          debugPrint('OBSERVER DISCONNECTED FOR $provider REQUEST $requestId');
          return const _ObservationResult(reason: 'provider_disconnected');
        }

        final response = await _readProviderResponse(controller, provider);
        if (response == null || response.trim().isEmpty) continue;

        final finalCandidate = response.trim();
        if (_isInvalidResponseCandidate(
          finalCandidate,
          prompt,
          initialSignature,
        )) {
          continue;
        }

        final signature = _normalize(finalCandidate);
        if (signature.isEmpty) continue;

        debugPrint('RESPONSE LENGTH: ${finalCandidate.length}');

        if (signature == lastSignature) {
          stableCount++;
        } else {
          lastSignature = signature;
          lastResponse = finalCandidate;
          stableCount = 1;
        }

        debugPrint('RESPONSE STABILITY: $stableCount/$requiredStableSamples');
        if (stableCount < requiredStableSamples) continue;

        final extractedResponse = _extractMachineReadablePayload(
          lastResponse?.trim(),
        );

        final finalResponse = _normalizeMachineReadableResponse(
          extractedResponse,
        );

        if (finalResponse == null || finalResponse.isEmpty) continue;
        if (_isInvalidResponseCandidate(
          finalResponse,
          prompt,
          initialSignature,
        )) {
          continue;
        }

        debugPrint('PROVIDER RESPONSE: $finalResponse');

        final event = {
          'type': 'execution_completed',
          'request_id': requestId,
          'provider': provider,
          'data': {'response': finalResponse},
        };

        try {
          await EventClient.send(event);
          debugPrint('EXECUTION COMPLETED EVENT SENT');
        } catch (error) {
          debugPrint('EVENT SEND ERROR: $error');
        }

        return _ObservationResult(response: finalResponse);
      } catch (error) {
        debugPrint('OBSERVER ERROR: $error');
        return const _ObservationResult(reason: 'provider_disconnected');
      }
    }

    debugPrint('OBSERVER TIMEOUT FOR $provider REQUEST $requestId');
    return const _ObservationResult(reason: 'response_timeout');
  }

  static bool _isInvalidResponseCandidate(
    String response,
    String prompt,
    String? initialSignature,
  ) {
    final signature = _normalize(response);
    if (signature.isEmpty) return true;
    if (initialSignature != null && signature == initialSignature) return true;
    if (signature == _normalize(prompt)) return true;
    return _looksLikeTransientProviderState(response);
  }

  static bool _looksLikeTransientProviderState(String response) {
    final normalized = _normalize(response);
    const transientExactValues = {
      'analyzing',
      'thinking',
      'loading',
      'typing',
      'generating',
      'searching',
      'working',
      'just a moment',
      'chatgpt said:',
    };
    return transientExactValues.contains(normalized);
  }

  static Future<String?> _readProviderResponse(
    WebViewController controller,
    String provider,
  ) async {
    if (provider == 'openai' || provider == 'chatgpt_web') {
      return _readChatGPTResponse(controller);
    }
    return _readPageText(controller);
  }

  static Future<String?> _readChatGPTResponse(
    WebViewController controller,
  ) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  const selectors = [
    "[data-message-author-role='assistant']",
    "[data-role='assistant']",
    "[data-message-author='assistant']",
    "article[data-turn='assistant']",
    "[data-testid^='conversation-turn-'][data-turn='assistant']"
  ];
  const messages = [];
  for (const selector of selectors) {
    for (const element of document.querySelectorAll(selector)) {
      if (!messages.includes(element)) messages.push(element);
    }
  }
  if (messages.length === 0) {
    return JSON.stringify({found: false, count: 0, text: ""});
  }
  const visibleMessages = messages.filter((element) => {
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0 && getComputedStyle(element).visibility !== "hidden";
  });
  const candidates = visibleMessages.length > 0 ? visibleMessages : messages;
  const last = candidates[candidates.length - 1];
  const markdown = last.querySelector('.markdown.prose');
  const text = (markdown?.innerText || last.innerText || last.textContent || '').trim();
  return JSON.stringify({found: true, count: candidates.length, text});
})();
''');

      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        final text = decoded['text'];
        if (text is String && text.trim().isNotEmpty) {
          debugPrint('CHATGPT RESPONSE FOUND: ${text.trim().length}');
          return text.trim();
        }
        return null;
      }
      if (decoded is String && decoded.trim().isNotEmpty) return decoded.trim();
      return null;
    } catch (error) {
      debugPrint('CHATGPT RESPONSE READ ERROR: $error');
      return null;
    }
  }

  static Future<String?> _readPageText(WebViewController controller) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => document.body.innerText || "")();
''');
      final text = _decodeJavaScriptString(result);
      if (text == null || text.trim().isEmpty) return null;
      return text.trim();
    } catch (error) {
      debugPrint('READ PAGE ERROR: $error');
      return null;
    }
  }

  static dynamic _decodeJavaScriptResult(Object? result) {
    if (result == null) return null;
    final raw = result.toString().trim();
    if (raw.isEmpty) return null;
    try {
      final decoded = jsonDecode(raw);
      if (decoded is String) {
        try {
          return jsonDecode(decoded);
        } catch (_) {
          return decoded;
        }
      }
      return decoded;
    } catch (_) {
      return raw;
    }
  }

  static String? _decodeJavaScriptString(Object? result) {
    if (result == null) return null;
    final raw = result.toString().trim();
    if (raw.isEmpty) return null;
    try {
      final decoded = jsonDecode(raw);
      if (decoded is String) return decoded;
      return decoded.toString();
    } catch (_) {
      return raw;
    }
  }

  static String? _extractMachineReadablePayload(String? response) {
    if (response == null || response.trim().isEmpty) return response;

    final candidate = response.trim();

    // Direct JSON
    try {
      jsonDecode(candidate);
      return candidate;
    } catch (_) {}

    // Fenced JSON block
    final fenced = RegExp(
      r'```(?:json)?\s*([\s\S]*?)```',
      caseSensitive: false,
    ).firstMatch(candidate);

    if (fenced != null) {
      final content = fenced.group(1)?.trim();
      if (content != null && content.isNotEmpty) {
        try {
          jsonDecode(content);
          return content;
        } catch (_) {}
      }
    }

    // First balanced JSON object
    final start = candidate.indexOf('{');

    if (start >= 0) {
      var depth = 0;
      var inString = false;
      var escaped = false;

      for (var i = start; i < candidate.length; i++) {
        final char = candidate[i];

        if (escaped) {
          escaped = false;
          continue;
        }

        if (char == '\\') {
          escaped = true;
          continue;
        }

        if (char == '"') {
          inString = !inString;
          continue;
        }

        if (inString) continue;

        if (char == '{') depth++;
        if (char == '}') depth--;

        if (depth == 0) {
          final extracted = candidate.substring(start, i + 1);

          try {
            jsonDecode(extracted);
            return extracted;
          } catch (_) {
            break;
          }
        }
      }
    }

    return candidate;
  }

  @visibleForTesting
  static String? normalizeMachineReadableResponseForTesting(String? response) {
    return _normalizeMachineReadableResponse(response);
  }

  static String? _normalizeMachineReadableResponse(String? response) {
    if (response == null || response.trim().isEmpty) return response;

    final candidate = response.trim();
    try {
      jsonDecode(candidate);
      return candidate;
    } catch (_) {
      if (!candidate.endsWith('_')) return candidate;
    }

    final repaired = candidate.substring(0, candidate.length - 1).trim();
    try {
      jsonDecode(repaired);
      return repaired;
    } catch (_) {
      return candidate;
    }
  }

  static String _normalize(String value) {
    return value.replaceAll(RegExp(r'\s+'), ' ').trim().toLowerCase();
  }

  static Future<String?> readLastResponse(String provider) async {
    final controller = _controllers[provider];
    if (controller == null) return null;
    return _readProviderResponse(controller, provider);
  }
}

class _ObservationResult {
  final String? response;
  final String? reason;

  const _ObservationResult({this.response, this.reason});
}

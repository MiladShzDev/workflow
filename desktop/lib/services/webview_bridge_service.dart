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
    String requestId, {
    String interactionKind = 'execution',
  }) async {
    if (_isCancelled(requestId)) {
      return _failure(provider, requestId, 'cancelled');
    }

    final controller = _controllers[provider];

    if (controller == null) {
      debugPrint('SEND FAILED: controller not found for $provider');
      return _failure(provider, requestId, 'controller_not_found');
    }

    _startRequest(requestId);

    final initialSnapshot = await _readProviderResponseSnapshot(controller, provider);

    try {
      if (_isCancelled(requestId)) {
        return _failure(provider, requestId, 'cancelled');
      }

      final escaped = prompt
          .replaceAll('\\', '\\\\')
          .replaceAll("'", "\\'")
          .replaceAll('\n', '\\n')
          .replaceAll('\r', '\\r');

      Object? result;
      try {
        result = await controller
            .runJavaScriptReturningResult('''
(() => {
  const text = '$escaped';
  const isGemini = location.hostname.includes("gemini.google.com");
  const isGrok = location.hostname.includes("grok.com");

  const inputSelectors = isGrok
    ? [
        'div.ProseMirror[contenteditable="true"][role="textbox"]',
        'div.tiptap.ProseMirror[contenteditable="true"]',
        'textarea[aria-label="Ask Grok anything"]',
        'textarea[placeholder*="Ask"]',
        'textarea[placeholder*="Grok"]',
        'textarea'
      ]
    : [
        "textarea",
        '[contenteditable="true"]'
      ];

  const inputs = [];
  for (const selector of inputSelectors) {
    for (const element of document.querySelectorAll(selector)) {
      if (!inputs.includes(element)) inputs.push(element);
    }
  }

  const input = inputs.find((el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 &&
      !el.disabled && el.getAttribute("aria-disabled") !== "true";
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
    input.dispatchEvent(new InputEvent("input", {
      bubbles: true,
      inputType: "insertText",
      data: text
    }));
  } else {
    input.focus();
    document.execCommand("selectAll", false, null);
    const inserted = document.execCommand("insertText", false, text);
    if (!inserted) {
      input.textContent = text;
    }
    input.dispatchEvent(new InputEvent("input", {
      bubbles: true,
      inputType: "insertText",
      data: text
    }));
  }

  if (!isGrok) {
    const isUsable = (element) => {
      if (!element) return false;
      const rect = element.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0 &&
        !element.disabled && element.getAttribute("aria-disabled") !== "true";
    };

    const findSemanticSendButton = () => {
      const selectors = [
        'button[data-testid="send-button"]',
        'button[data-testid="chat-submit"]',
        'button[aria-label="Send prompt"]',
        'button[aria-label="Send message"]',
        'button[aria-label="Send"]',
        'button[type="submit"]'
      ];

      for (const selector of selectors) {
        const candidates = Array.from(document.querySelectorAll(selector));
        const candidate = candidates.find(isUsable);
        if (candidate) return candidate;
      }

      const buttons = Array.from(document.querySelectorAll("button"));
      return buttons.find((button) => {
        if (!isUsable(button)) return false;
        const label = (button.getAttribute("aria-label") || "").toLowerCase();
        const title = (button.getAttribute("title") || "").toLowerCase();
        const textContent = (button.textContent || "").trim().toLowerCase();

        if (label.includes("share") || title.includes("share") ||
            textContent.includes("share conversation")) {
          return false;
        }

        if (isGemini) {
          return (
            label === "send message" ||
            label === "send" ||
            label.includes("send message") ||
            button.classList.contains("send-button")
          );
        }

        return label.includes("send") ||
          title.includes("send") ||
          textContent === "send";
      }) || null;
    };

    const describeButton = (button) => {
      if (!button) return null;
      return {
        aria_label: button.getAttribute("aria-label") || "",
        title: button.getAttribute("title") || "",
        data_testid: button.getAttribute("data-testid") || "",
        type: button.getAttribute("type") || "",
        disabled: Boolean(button.disabled) ||
          button.getAttribute("aria-disabled") === "true",
        visible: isUsable(button)
      };
    };

    const sendTargetSnapshot = () => {
      const buttons = Array.from(document.querySelectorAll("button"));
      const candidates = buttons
        .map(describeButton)
        .filter((button) => button !== null)
        .filter((button) =>
          button.aria_label.toLowerCase().includes("send") ||
          button.title.toLowerCase().includes("send") ||
          button.data_testid.toLowerCase().includes("send") ||
          button.type === "submit"
        );
      const target = findSemanticSendButton();
      return {
        candidate_count: candidates.length,
        usable_count: candidates.filter((button) => button.visible).length,
        target: describeButton(target)
      };
    };

    let attempts = 0;
    const submit = () => {
      attempts += 1;
      const send = findSemanticSendButton();

      if (send) {
        send.click();
        window.__myagentSendDiagnostics = {
          attempts,
          method: "semantic-click",
          target: describeButton(send)
        };
        return;
      }

      if (attempts >= 10) {
        input.dispatchEvent(new KeyboardEvent("keydown", {
          key: "Enter",
          code: "Enter",
          keyCode: 13,
          which: 13,
          bubbles: true,
          cancelable: true,
          composed: true
        }));
        input.dispatchEvent(new KeyboardEvent("keyup", {
          key: "Enter",
          code: "Enter",
          keyCode: 13,
          which: 13,
          bubbles: true,
          cancelable: true,
          composed: true
        }));
        window.__myagentSendDiagnostics = {
          attempts,
          method: "keyboard-enter",
          target: null
        };
        return;
      }

      setTimeout(submit, 200);
    };

    window.__myagentSendDiagnostics = {
      attempts: 0,
      method: "scheduled",
      input_tag: input.tagName,
      input_role: input.getAttribute("role") || "",
      input_value_length: (
        input.value !== undefined ? String(input.value).length : input.textContent.length
      ),
      send_snapshot: sendTargetSnapshot()
    };

    setTimeout(submit, 300);
    return JSON.stringify({
      success: true,
      submitted: true,
      method: "semantic-submit-retry",
      value: text,
      length: text.length,
      send_snapshot: sendTargetSnapshot()
    });
  }

})();
''')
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

      debugPrint('LIFECYCLE webview_request SENT provider=$provider requestId=$requestId interaction=$interactionKind');
      debugPrint('SEND RESULT: $result');

      if (result.toString() == 'NO_INPUT') {
        return _failure(provider, requestId, 'input_not_found');
      }

      if (!result.toString().contains('"success":true')) {
        return _failure(provider, requestId, 'prompt_injection_failed');
      }

      final observation = await _observeResponse(
        provider,
        requestId,
        prompt,
        controller,
        interactionKind: interactionKind,
        initialResponse: initialSnapshot.response,
        initialMessageCount: initialSnapshot.messageCount,
        initialBodyText: initialSnapshot.bodyText,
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
    WebViewController controller, {
    String interactionKind = 'execution',
    String? initialResponse,
    int? initialMessageCount,
    String? initialBodyText,
  }) async {
    debugPrint('OBSERVER STARTED FOR $provider REQUEST $requestId');

    final initialSignature =
        initialResponse == null ? null : _normalize(initialResponse);
    debugPrint(
      'OBSERVER BASELINE FOR $provider REQUEST $requestId: '
      '${initialSignature == null ? 'none' : 'captured'}',
    );
    final deadline = DateTime.now().add(responseTimeout);

    String? lastSignature;
    String? lastResponse;
    String? lastSendDiagnostics;
    String? lastDomDiagnostics;
    String? lastResponseProbe;
    int? lastObservedMessageCount;
    int? lastObservedResponseLength;
    bool? lastObservedCandidateRejected;
    bool? lastObservedStructuralCandidate;
    bool? lastObservedProbeState;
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

        final snapshot = await _readProviderResponseSnapshot(controller, provider);
        final bodyDelta = snapshot.bodyText == null
            ? null
            : extractBodyDelta(snapshot.bodyText!, initialBodyText);
        final response = snapshot.response ?? bodyDelta;
        if (provider == 'chatgpt') {
          final sendDiagnostics = await _readChatGPTSendDiagnostics(controller);
          if (sendDiagnostics != null && sendDiagnostics != lastSendDiagnostics) {
            lastSendDiagnostics = sendDiagnostics;
            debugPrint('CHATGPT SEND DIAGNOSTICS: $sendDiagnostics');
          }
          final domDiagnostics = await _readChatGPTInteractionDiagnostics(controller);
          if (domDiagnostics != null && domDiagnostics != lastDomDiagnostics) {
            lastDomDiagnostics = domDiagnostics;
            debugPrint('CHATGPT DOM DIAGNOSTICS: $domDiagnostics');
          }
          final responseProbe = snapshot.responseProbe;
          if (responseProbe != null && responseProbe != lastResponseProbe) {
            lastResponseProbe = responseProbe;
            debugPrint('CHATGPT RESPONSE ROOT PROBE: $responseProbe');
          }
          final probeStateChanged =
              snapshot.shadowRootCount != null ||
              snapshot.sameOriginIframeCount != null ||
              snapshot.searchedRootCount != null;
          if (probeStateChanged && probeStateChanged != lastObservedProbeState) {
            lastObservedProbeState = probeStateChanged;
            debugPrint(
              'CHATGPT RESPONSE ROOT COUNTS: '
              'shadow=${snapshot.shadowRootCount ?? 0} '
              'iframe=${snapshot.sameOriginIframeCount ?? 0} '
              'roots=${snapshot.searchedRootCount ?? 0}',
            );
          }
        }
        final finalCandidate = response?.trim() ?? '';
        final candidateRejected = finalCandidate.isNotEmpty
            ? _isInvalidResponseCandidate(
                finalCandidate,
                prompt,
                initialSignature,
                initialMessageCount,
                snapshot.messageCount,
              )
            : false;
        final responseLength =
            finalCandidate.isEmpty ? 0 : finalCandidate.length;
        final extractionMode = snapshot.response != null
            ? snapshot.extractionMode
            : bodyDelta != null
                ? 'body-delta'
                : snapshot.extractionMode;
        final structuralCandidate =
            extractionMode == 'structural-fallback' ||
            extractionMode == 'content-fallback' ||
            extractionMode == 'body-delta';
        if (snapshot.messageCount != lastObservedMessageCount ||
            responseLength != lastObservedResponseLength ||
            candidateRejected != lastObservedCandidateRejected ||
            structuralCandidate != lastObservedStructuralCandidate) {
          lastObservedMessageCount = snapshot.messageCount;
          lastObservedResponseLength = responseLength;
          lastObservedCandidateRejected = candidateRejected;
          lastObservedStructuralCandidate = structuralCandidate;
          debugPrint(
            'CHATGPT RESPONSE SNAPSHOT provider=$provider '
            'requestId=$requestId count=${snapshot.messageCount} '
            'length=$responseLength initialCount=$initialMessageCount '
            'bodyLength=${snapshot.bodyText?.length ?? 0} '
            'initialBodyLength=${initialBodyText?.length ?? 0} '
            'bodyDeltaLength=${bodyDelta?.length ?? 0} '
            'mode=$extractionMode rejected=$candidateRejected',
          );
        }
        if (finalCandidate.isEmpty || candidateRejected) continue;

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

        final finalResponse = lastResponse?.trim();
        if (finalResponse == null || finalResponse.isEmpty) continue;
        if (_isInvalidResponseCandidate(
          finalResponse,
          prompt,
          initialSignature,
          initialMessageCount,
          snapshot.messageCount,
        )) {
          continue;
        }

        debugPrint('LIFECYCLE webview_response ACCEPTED provider=$provider requestId=$requestId interaction=$interactionKind');
        debugPrint('PROVIDER RESPONSE: $finalResponse');

        if (emitsExecutionCompletion(interactionKind)) {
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
        } else {
          debugPrint(
            'NON-EXECUTION PROVIDER INTERACTION COMPLETED: $interactionKind',
          );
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
    int? initialMessageCount,
    int? currentMessageCount,
  ) {
    final signature = _normalize(response);
    if (signature.isEmpty) return true;
    if (initialSignature != null && signature == initialSignature) {
      if (initialMessageCount == null || currentMessageCount == null) return true;
      if (currentMessageCount <= initialMessageCount) return true;
    }
    if (signature == _normalize(prompt)) return true;
    if (_looksLikeInternalPromptEcho(response)) return true;
    return _looksLikeTransientProviderState(response);
  }

  @visibleForTesting
  static bool isInternalPromptEcho(String response) {
    return _looksLikeInternalPromptEcho(response);
  }

  @visibleForTesting
  static bool emitsExecutionCompletion(String interactionKind) {
    return interactionKind == 'execution';
  }

  @visibleForTesting
  static String? extractBodyDelta(String currentBody, String? initialBody) {
    final current = currentBody.trim();
    if (current.isEmpty || initialBody == null) return null;

    final baseline = initialBody.trim();
    if (baseline.isEmpty || current == baseline) return null;
    if (current.startsWith(baseline)) {
      final delta = current.substring(baseline.length).trim();
      return delta.isEmpty ? null : delta;
    }

    final baselineIndex = current.lastIndexOf(baseline);
    if (baselineIndex >= 0) {
      final delta = current
          .substring(baselineIndex + baseline.length)
          .trim();
      return delta.isEmpty ? null : delta;
    }

    return null;
  }

  @visibleForTesting
  static bool isStaleResponse(String response, String previousResponse) {
    final current = _normalize(response);
    final previous = _normalize(previousResponse);
    return current.isNotEmpty && previous.isNotEmpty && current == previous;
  }

  @visibleForTesting
  static bool isTransientProviderState(String response) {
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
      'connection interrupted',
      'connection interrupted. waiting for the complete answer',
      'waiting for the complete answer',
      'response interrupted',
      'response was interrupted',
    };
    if (transientExactValues.contains(normalized)) return true;

    const transientFragments = [
      'connection interrupted',
      'waiting for the complete answer',
      'response interrupted',
      'response was interrupted',
    ];
    return transientFragments.any(normalized.contains);
  }

  static bool _looksLikeInternalPromptEcho(String response) {
    final normalized = _normalize(response);
    const markers = [
      "you are myagent's natural language understanding layer",
      'return only valid json with this exact top-level shape',
      'user request:',
    ];
    return markers.any(normalized.contains);
  }

  static bool _looksLikeTransientProviderState(String response) {
    return isTransientProviderState(response);
  }

  @visibleForTesting
  static bool usesChatGPTResponseExtractor(String provider) {
    return const {'chatgpt', 'openai', 'chatgpt_web'}
        .contains(provider.trim().toLowerCase());
  }

  @visibleForTesting
  static bool usesMistralResponseExtractor(String provider) {
    return const {'mistral', 'mistral-le-chat', 'mistral_vibe'}
        .contains(provider.trim().toLowerCase());
  }

  static Future<_ProviderResponseSnapshot> _readProviderResponseSnapshot(
    WebViewController controller,
    String provider,
  ) async {
    if (usesChatGPTResponseExtractor(provider)) {
      return _readChatGPTResponseSnapshot(controller);
    }
    if (usesMistralResponseExtractor(provider)) {
      return _readMistralResponseSnapshot(controller);
    }
    return _ProviderResponseSnapshot(
      response: await _readProviderResponse(controller, provider),
    );
  }

  static Future<String?> _readProviderResponse(
    WebViewController controller,
    String provider,
  ) async {
    if (usesChatGPTResponseExtractor(provider)) {
      return _readChatGPTResponse(controller);
    }
    if (usesMistralResponseExtractor(provider)) {
      return _readMistralResponse(controller);
    }
    if (provider == 'grok') {
      return _readGrokResponse(controller);
    }
    return _readPageText(controller);
  }

  static Future<String?> _readGrokResponse(
    WebViewController controller,
  ) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  const selectors = [
    '[data-testid="assistant-message"]',
    '[data-testid="grokResponseText"]',
    '[data-testid="grokResponse"]'
  ];
  const messages = [];
  for (const selector of selectors) {
    for (const element of document.querySelectorAll(selector)) {
      if (!messages.includes(element)) messages.push(element);
    }
  }
  const visibleMessages = messages.filter((element) => {
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0 &&
      getComputedStyle(element).visibility !== "hidden";
  });
  const candidates = visibleMessages.length > 0 ? visibleMessages : messages;
  const last = candidates[candidates.length - 1];
  if (!last) {
    return JSON.stringify({found: false, count: 0, text: ""});
  }
  const text = (last.innerText || last.textContent || "").trim();
  return JSON.stringify({
    found: text.length > 0,
    count: candidates.length,
    text
  });
})();
''');

      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        final text = decoded['text'];
        if (text is String && text.trim().isNotEmpty) {
          debugPrint('GROK RESPONSE FOUND: ${text.trim().length}');
          return text.trim();
        }
        return null;
      }
      if (decoded is String && decoded.trim().isNotEmpty) return decoded.trim();
      return null;
    } catch (error) {
      debugPrint('GROK RESPONSE READ ERROR: $error');
      return null;
    }
  }

  static Future<String?> _readChatGPTSendDiagnostics(
    WebViewController controller,
  ) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  const value = window.__myagentSendDiagnostics;
  return JSON.stringify(value || null);
})();
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        return jsonEncode(decoded);
      }
      if (decoded is String && decoded.trim().isNotEmpty) {
        return decoded.trim();
      }
      return null;
    } catch (error) {
      debugPrint('CHATGPT SEND DIAGNOSTICS READ ERROR: $error');
      return null;
    }
  }

  static Future<String?> _readChatGPTInteractionDiagnostics(
    WebViewController controller,
  ) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(function () {
  var body = document.body;
  var bodyText = body && body.innerText ? String(body.innerText) : "";
  var active = document.activeElement;
  var activeTag = active ? active.tagName : "";
  var activeRole = active ? (active.getAttribute("role") || "") : "";
  var activeAria = active ? (active.getAttribute("aria-label") || "") : "";
  var inputs = [];
  var nodes = document.querySelectorAll(
    'textarea, input, [contenteditable="true"]'
  );
  for (var i = 0; i < nodes.length; i++) {
    var node = nodes[i];
    var rect = node.getBoundingClientRect();
    var value = node.value !== undefined
        ? String(node.value)
        : String(node.innerText || node.textContent || "");
    inputs.push({
      tag: node.tagName,
      role: node.getAttribute("role") || "",
      aria_label: node.getAttribute("aria-label") || "",
      placeholder: node.getAttribute("placeholder") || "",
      type: node.getAttribute("type") || "",
      disabled: !!node.disabled,
      visible: rect.width > 0 && rect.height > 0,
      value_length: value.length
    });
  }

  var buttons = [];
  var buttonNodes = document.querySelectorAll("button");
  for (var j = 0; j < buttonNodes.length; j++) {
    var button = buttonNodes[j];
    var aria = button.getAttribute("aria-label") || "";
    var title = button.getAttribute("title") || "";
    var testid = button.getAttribute("data-testid") || "";
    var type = button.getAttribute("type") || "";
    if (
      aria.toLowerCase().indexOf("send") >= 0 ||
      title.toLowerCase().indexOf("send") >= 0 ||
      testid.toLowerCase().indexOf("send") >= 0 ||
      type === "submit"
    ) {
      var buttonRect = button.getBoundingClientRect();
      buttons.push({
        aria_label: aria,
        title: title,
        data_testid: testid,
        type: type,
        disabled: !!button.disabled,
        visible: buttonRect.width > 0 && buttonRect.height > 0
      });
    }
  }

  var assistantCount =
    document.querySelectorAll("[data-message-author-role='assistant']").length +
    document.querySelectorAll("[data-role='assistant']").length +
    document.querySelectorAll("[data-message-author='assistant']").length +
    document.querySelectorAll("article[data-turn='assistant']").length;

  return JSON.stringify({
    url: String(location.href),
    title: String(document.title || ""),
    ready_state: String(document.readyState || ""),
    body_length: bodyText.length,
    body_sample: bodyText.slice(0, 160),
    active_element: {
      tag: activeTag,
      role: activeRole,
      aria_label: activeAria
    },
    inputs: inputs,
    send_buttons: buttons,
    assistant_count: assistantCount
  });
})()
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        return jsonEncode(decoded);
      }
      if (decoded is String && decoded.trim().isNotEmpty) {
        return decoded.trim();
      }
      return null;
    } catch (error) {
      debugPrint('CHATGPT DOM DIAGNOSTICS ERROR: $error');
      return null;
    }
  }

  static Future<_ProviderResponseSnapshot> _readChatGPTResponseSnapshot(
    WebViewController controller,
  ) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  try {
  const isVisible = (element) => {
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0 &&
      getComputedStyle(element).visibility !== "hidden";
  };

  const uniqueVisible = (elements) => {
    const unique = [];
    for (const element of elements) {
      if (!unique.includes(element) && isVisible(element)) unique.push(element);
    }
    return unique;
  };

  const semanticSelectors = [
    "[data-message-author-role='assistant']",
    "[data-role='assistant']",
    "[data-message-author='assistant']",
    "article[data-turn='assistant']",
    "[data-testid^='conversation-turn-'][data-turn='assistant']"
  ];

  const structuralSelectors = [
    "[data-message-id]",
    "[data-testid^='conversation-turn-']",
    "article",
    "[role='article']"
  ];

  const contentSelectors = [
    ".markdown.prose",
    ".markdown",
    ".prose"
  ];

  const queryRoots = [document];
  const seenRoots = new Set([document]);
  let discoveredShadowRoots = 0;
  let discoveredSameOriginFrames = 0;
  const rootProbe = [];

  const truncate = (value, limit) => {
    const normalized = String(value || "").replace(/\\s+/g, " ").trim();
    return normalized.length > limit
      ? normalized.slice(0, limit) + "…"
      : normalized;
  };

  const describeRoot = (root, index) => {
    let text = "";
    try {
      text = root.body?.innerText || root.innerText || "";
    } catch (_) {}
    return {
      index,
      kind: root === document ? "document" : "nested",
      text_length: String(text).length,
      text_sample: truncate(text, 220)
    };
  };

  const probeTextBearingNodes = (root) => {
    const probes = [];
    const elements = root.querySelectorAll
      ? root.querySelectorAll("*")
      : [];
    for (const element of elements) {
      if (probes.length >= 12) break;
      let text = "";
      try {
        if (!isVisible(element)) continue;
        text = element.innerText || element.textContent || "";
      } catch (_) {
        continue;
      }
      const normalized = String(text).replace(/\\s+/g, " ").trim();
      if (normalized.length < 24 || normalized.length > 500) continue;
      const lower = normalized.toLowerCase();
      const interesting =
        lower.includes("latest response") ||
        lower.includes("response complete") ||
        lower.includes("you said") ||
        lower.includes("chatgpt said") ||
        lower.includes("project_e2e") ||
        lower.includes("batch25acceptance");
      if (!interesting) continue;
      probes.push({
        tag: element.tagName,
        role: element.getAttribute("role") || "",
        data_testid: element.getAttribute("data-testid") || "",
        data_message_id: element.getAttribute("data-message-id") || "",
        text: truncate(normalized, 300)
      });
    }
    return probes;
  };

  const discoverNestedRoots = (root) => {
    const elements = root.querySelectorAll
      ? root.querySelectorAll("*")
      : [];
    for (const element of elements) {
      if (element.shadowRoot && !seenRoots.has(element.shadowRoot)) {
        seenRoots.add(element.shadowRoot);
        queryRoots.push(element.shadowRoot);
        discoveredShadowRoots += 1;
      }
      if (element.tagName === "IFRAME") {
        try {
          const frameDocument = element.contentDocument;
          if (frameDocument && !seenRoots.has(frameDocument)) {
            seenRoots.add(frameDocument);
            queryRoots.push(frameDocument);
            discoveredSameOriginFrames += 1;
          }
        } catch (_) {
          // Cross-origin frames are intentionally ignored.
        }
      }
    }
  };

  const queryAcrossRoots = (selectors) => {
    const matches = [];
    for (let rootIndex = 0; rootIndex < queryRoots.length; rootIndex++) {
      const root = queryRoots[rootIndex];
      for (const selector of selectors) {
        for (const element of root.querySelectorAll(selector)) {
          if (!matches.includes(element)) matches.push(element);
        }
      }
      discoverNestedRoots(root);
    }
    return matches;
  };

  discoverNestedRoots(document);
  for (let rootIndex = 0; rootIndex < queryRoots.length; rootIndex++) {
    rootProbe.push(describeRoot(queryRoots[rootIndex], rootIndex));
    const probes = probeTextBearingNodes(queryRoots[rootIndex]);
    for (const probe of probes) {
      if (rootProbe.length < 13) {
        rootProbe.push({
          index: rootIndex,
          kind: "text-bearing-node",
          ...probe
        });
      }
    }
  }

  let candidates = uniqueVisible(queryAcrossRoots(semanticSelectors));
  let extractionMode = "semantic-assistant";
  let extractedText = "";

  if (candidates.length === 0) {
    candidates = uniqueVisible(queryAcrossRoots(structuralSelectors));
    extractionMode = "structural-fallback";
  }

  if (candidates.length === 0) {
    candidates = uniqueVisible(queryAcrossRoots(contentSelectors));
    extractionMode = "content-fallback";
  }

  if (candidates.length > 0) {
    const last = candidates[candidates.length - 1];
    const content = last?.querySelector(
      ".markdown.prose, .markdown, .prose, pre, code"
    );
    extractedText = (
      content?.innerText ||
      last?.innerText ||
      last?.textContent ||
      ""
    ).trim();
  }

  if (!extractedText) {
    const isVisibleTextNode = (node) => {
      const parent = node.parentElement;
      if (!parent) return false;
      try {
        const rect = parent.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0 &&
          getComputedStyle(parent).visibility !== "hidden";
      } catch (_) {
        return false;
      }
    };

    const walker = document.createTreeWalker(
      document.body || document.documentElement,
      NodeFilter.SHOW_TEXT
    );
    const textNodes = [];
    let node;
    while ((node = walker.nextNode())) {
      if (!isVisibleTextNode(node)) continue;
      const value = String(node.nodeValue || "");
      if (value.trim().length === 0) continue;
      textNodes.push(value);
    }

    const maxTextNodes = 256;
    const maxCombinedLength = 16000;
    const combinedText = textNodes
      .slice(0, maxTextNodes)
      .join("")
      .slice(0, maxCombinedLength);

    const responseStart = /\{\s*\\?["']?language\\?["']?\s*:/;
    const startMatch = responseStart.exec(combinedText);
    if (startMatch) {
      const startIndex = startMatch.index;
      const completionIndex = combinedText.indexOf("Response complete", startIndex);
      const searchLimit = completionIndex >= 0
        ? Math.min(completionIndex, maxCombinedLength)
        : maxCombinedLength;
      const candidateSource = combinedText
        .slice(startIndex, searchLimit)
        .replace(/\\(?=")/g, "");

      const findBalancedObjectEnd = (value) => {
        let depth = 0;
        let inString = false;
        let escaped = false;
        for (let index = 0; index < value.length; index++) {
          const char = value[index];
          if (inString) {
            if (escaped) {
              escaped = false;
            } else if (char === "\\\\") {
              escaped = true;
            } else if (char === '"') {
              inString = false;
            }
            continue;
          }
          if (char === '"') {
            inString = true;
          } else if (char === "{") {
            depth += 1;
          } else if (char === "}") {
            depth -= 1;
            if (depth === 0) return index + 1;
          }
        }
        return -1;
      };

      const objectEnd = findBalancedObjectEnd(candidateSource);
      if (objectEnd > 0) {
        const rawCandidate = candidateSource.slice(0, objectEnd).trim();
        const candidateVariants = [
          rawCandidate,
          rawCandidate.replace(/\\(?=")/g, "")
        ];

        for (const candidate of candidateVariants) {
          try {
            const parsed = JSON.parse(candidate);
            if (parsed && typeof parsed === "object") {
              extractedText = candidate;
              candidates = [{ innerText: candidate }];
              extractionMode = "json-text-node-fallback";
              break;
            }
          } catch (_) {
            // Try the next bounded representation.
          }
        }
      }
    }
  }

  const last = candidates[candidates.length - 1];
  const text = extractedText || (
    last?.innerText ||
    last?.textContent ||
    ""
  ).trim();

  const bodyText = (document.body?.innerText || "").trim();

  return JSON.stringify({
    count: candidates.length,
    text,
    extraction_mode: extractionMode,
    body_text: bodyText,
    body_text_length: bodyText.length,
    shadow_root_count: discoveredShadowRoots,
    same_origin_iframe_count: discoveredSameOriginFrames,
    searched_root_count: queryRoots.length,
    response_probe: JSON.stringify(rootProbe.slice(0, 12))
  });
  } catch (error) {
    return JSON.stringify({
      __snapshot_error: true,
      name: error?.name || "",
      message: error?.message || String(error),
      stack: String(error?.stack || "").slice(0, 2000)
    });
  }
})()
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        if (decoded['__snapshot_error'] == true) {
          debugPrint(
            'CHATGPT RESPONSE SNAPSHOT JS ERROR: '
            'name=${decoded['name'] ?? ''} '
            'message=${decoded['message'] ?? ''} '
            'stack=${decoded['stack'] ?? ''}',
          );
          return const _ProviderResponseSnapshot();
        }
        final text = decoded['text'];
        final count = decoded['count'];
        final extractionMode = decoded['extraction_mode'];
        final bodyText = decoded['body_text'];
        final shadowRootCount = decoded['shadow_root_count'];
        final sameOriginIframeCount = decoded['same_origin_iframe_count'];
        final searchedRootCount = decoded['searched_root_count'];
        final responseProbe = decoded['response_probe'];
        return _ProviderResponseSnapshot(
          response: text is String && text.trim().isNotEmpty ? text.trim() : null,
          messageCount: count is num ? count.toInt() : null,
          extractionMode: extractionMode is String ? extractionMode : null,
          bodyText: bodyText is String && bodyText.trim().isNotEmpty
              ? bodyText.trim()
              : null,
          shadowRootCount: shadowRootCount is num ? shadowRootCount.toInt() : null,
          sameOriginIframeCount: sameOriginIframeCount is num
              ? sameOriginIframeCount.toInt()
              : null,
          searchedRootCount: searchedRootCount is num
              ? searchedRootCount.toInt()
              : null,
          responseProbe: responseProbe is String && responseProbe.isNotEmpty
              ? responseProbe
              : null,
        );
      }
      return const _ProviderResponseSnapshot();
    } catch (error) {
      debugPrint('CHATGPT RESPONSE SNAPSHOT ERROR: $error');
      return const _ProviderResponseSnapshot();
    }
  }

  static Future<String?> _readChatGPTResponse(WebViewController controller) async {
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

  static Future<_ProviderResponseSnapshot> _readMistralResponseSnapshot(
    WebViewController controller,
  ) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  const selectors = [
    "[data-message-author-role='assistant']",
    "[data-role='assistant']",
    "[data-message-author='assistant']"
  ];
  const messages = [];
  for (const selector of selectors) {
    for (const element of document.querySelectorAll(selector)) {
      if (!messages.includes(element)) messages.push(element);
    }
  }
  const visibleMessages = messages.filter((element) => {
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0 && getComputedStyle(element).visibility !== "hidden";
  });
  const candidates = visibleMessages.length > 0 ? visibleMessages : messages;
  const last = candidates[candidates.length - 1];
  const content = last?.querySelector('[dir="auto"], .markdown, .prose');
  const text = (
    content?.innerText || content?.textContent || last?.innerText || last?.textContent || ""
  ).trim();
  return JSON.stringify({count: candidates.length, text});
})();
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        final text = decoded['text'];
        final count = decoded['count'];
        return _ProviderResponseSnapshot(
          response: text is String && text.trim().isNotEmpty ? text.trim() : null,
          messageCount: count is num ? count.toInt() : null,
        );
      }
      return const _ProviderResponseSnapshot();
    } catch (error) {
      debugPrint('MISTRAL RESPONSE SNAPSHOT ERROR: $error');
      return const _ProviderResponseSnapshot();
    }
  }

  static Future<String?> _readMistralResponse(WebViewController controller) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  const selectors = [
    "[data-message-author-role='assistant']",
    "[data-role='assistant']",
    "[data-message-author='assistant']"
  ];
  const messages = [];
  for (const selector of selectors) {
    for (const element of document.querySelectorAll(selector)) {
      if (!messages.includes(element)) messages.push(element);
    }
  }

  const visibleMessages = messages.filter((element) => {
    const rect = element.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0 &&
      getComputedStyle(element).visibility !== "hidden";
  });
  const candidates = visibleMessages.length > 0 ? visibleMessages : messages;
  const last = candidates[candidates.length - 1];
  if (!last) {
    return JSON.stringify({found: false, count: 0, text: ""});
  }

  const content = last.querySelector(
    '[dir="auto"], .markdown, .prose'
  );
  const extracted = (
    content?.innerText ||
    content?.textContent ||
    last.innerText ||
    last.textContent ||
    ""
  ).trim();

  return JSON.stringify({
    found: extracted.length > 0,
    count: candidates.length,
    text: extracted
  });
})();
''');

      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        final value = decoded['text'];
        if (value is String && value.trim().isNotEmpty) {
          debugPrint('MISTRAL RESPONSE FOUND: ${value.trim().length}');
          return value.trim();
        }
        return null;
      }
      if (decoded is String && decoded.trim().isNotEmpty) {
        return decoded.trim();
      }
      return null;
    } catch (error) {
      debugPrint('MISTRAL RESPONSE READ ERROR: $error');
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

  static String _normalize(String value) {
    return value.replaceAll(RegExp(r'\s+'), ' ').trim().toLowerCase();
  }

  static Future<String?> readLastResponse(String provider) async {
    final controller = _controllers[provider];
    if (controller == null) return null;
    return _readProviderResponse(controller, provider);
  }
}

class _ProviderResponseSnapshot {
  final String? response;
  final int? messageCount;
  final String? extractionMode;
  final String? bodyText;
  final int? shadowRootCount;
  final int? sameOriginIframeCount;
  final int? searchedRootCount;
  final String? responseProbe;

  const _ProviderResponseSnapshot({
    this.response,
    this.messageCount,
    this.extractionMode,
    this.bodyText,
    this.shadowRootCount,
    this.sameOriginIframeCount,
    this.searchedRootCount,
    this.responseProbe,
  });
}

class _ObservationResult {
  final String? response;
  final String? reason;

  const _ObservationResult({this.response, this.reason});
}
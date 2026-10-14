import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:webview_flutter/webview_flutter.dart';

import 'event_client.dart';

class WebViewBridgeService {
  static final Map<String, WebViewController> _controllers = {};
  static final Set<String> _activeRequests = {};
  static final Set<String> _cancelledRequests = {};
  static final Map<String, WebViewController> _requestControllers = {};
  // Retain bounded cancellation tombstones for requests whose /send call has
  // not reached this process yet. This closes the cancel-before-activation race
  // without allowing arbitrary request IDs to grow memory without a limit.
  static final Set<String> _pendingCancellationRequests = {};

  static const Duration javascriptTimeout = Duration(seconds: 10);
  static const Duration responseTimeout = Duration(seconds: 60);
  static const Duration responsePollInterval = Duration(seconds: 1);
  @visibleForTesting
  static const int maxPendingCancellationRequests = 256;
  static const int requiredStableSamples = 3;
  // Keep WebKit-to-Dart return values bounded. WKWebView can reject large
  // evaluateJavaScript results before Dart gets a value to decode.
  @visibleForTesting
  static const int chatGPTNetworkPayloadLimit = 64 * 1024;
  @visibleForTesting
  static const int chatGPTNetworkPayloadChunkSize = 12 * 1024;
  @visibleForTesting
  // Fallback for WebKit builds that do not expose deviceMemory. When the
  // browser does expose a trustworthy coarse memory tier, the reader scales
  // within these safety bounds instead of assuming every machine is identical.
  @visibleForTesting
  static const int chatGPTSseCaptureByteLimit = 4 * 1024 * 1024;
  @visibleForTesting
  static const int chatGPTSseCaptureMinimumByteLimit = 1024 * 1024;
  @visibleForTesting
  static const int chatGPTSseCaptureMaximumByteLimit = 8 * 1024 * 1024;
  @visibleForTesting
  static const int chatGPTBodyTextPayloadLimit = 24 * 1024;

  static void register(String provider, WebViewController controller) {
    _controllers[provider] = controller;
  }

  static void unregister(String provider) {
    final controller = _controllers.remove(provider);
    if (controller != null) {
      _chatGPTJsSmokeCheckedControllers.remove(controller);
      _chatGPTNetworkProbeInstalledControllers.remove(controller);
      _chatGPTNetworkProbeAttemptedControllers.remove(controller);
    }
  }

  static bool exists(String provider) {
    return _controllers.containsKey(provider);
  }

  static bool isActive(String requestId) {
    return _activeRequests.contains(requestId);
  }

  static bool cancel(String requestId) {
    if (requestId.trim().isEmpty) return false;
    if (_activeRequests.contains(requestId)) {
      _cancelledRequests.add(requestId);
      final controller = _requestControllers[requestId];
      if (controller != null) {
        _signalPageCancellation(controller, requestId);
      }
      return true;
    }
    if (_pendingCancellationRequests.contains(requestId)) return true;
    if (_pendingCancellationRequests.length >= maxPendingCancellationRequests) {
      return false;
    }
    _pendingCancellationRequests.add(requestId);
    return true;
  }

  static bool _isCancelled(String requestId) {
    return _cancelledRequests.contains(requestId);
  }

  static void _startRequest(String requestId, WebViewController controller) {
    _activeRequests.add(requestId);
    _requestControllers[requestId] = controller;
  }

  static void _finishRequest(String requestId) {
    _activeRequests.remove(requestId);
    _cancelledRequests.remove(requestId);
    _requestControllers.remove(requestId);
  }

  static String _pageCancellationScript(String requestId) {
    final encodedRequestId = jsonEncode(requestId);
    return '''
(() => {
  const requestId = $encodedRequestId;
  const ids = Array.isArray(window.__myagentCancelledRequestIds)
    ? window.__myagentCancelledRequestIds
    : [];
  if (!ids.includes(requestId)) ids.push(requestId);
  while (ids.length > 256) ids.shift();
  window.__myagentCancelledRequestIds = ids;
  return true;
})();
''';
  }

  static void _signalPageCancellation(
    WebViewController controller,
    String requestId,
  ) {
    // Cancellation is best-effort at the WebView boundary. The canonical Dart
    // flag remains authoritative if page-side evaluation fails or arrives late.
    unawaited(() async {
      try {
        await controller.runJavaScript(_pageCancellationScript(requestId));
      } catch (_) {
        // Do not leak page content or make cancellation success depend on JS.
      }
    }());
  }

  @visibleForTesting
  static String pageCancellationScriptForTest(String requestId) =>
      _pageCancellationScript(requestId);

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
    // Consume a cancellation accepted before /send reached the Desktop
    // bridge. Check and consume synchronously before any await or activation.
    if (_pendingCancellationRequests.remove(requestId) ||
        _isCancelled(requestId)) {
      return _failure(provider, requestId, 'cancelled');
    }

    final controller = _controllers[provider];

    if (controller == null) {
      debugPrint('SEND FAILED: controller not found for $provider');
      return _failure(provider, requestId, 'controller_not_found');
    }

    _startRequest(requestId, controller);

    try {
      // Snapshot acquisition is part of the request lifecycle too. Keep it
      // inside the try/finally so a WebView process termination or JavaScript
      // error cannot leave this request permanently marked active.
      final initialSnapshot = await _readProviderResponseSnapshot(
        controller,
        provider,
      );

      // The WebKit process may terminate while the initial DOM snapshot is
      // being read. Never submit the prompt through a controller that has
      // already been unregistered; a retry must be a new user request.
      if (!identical(_controllers[provider], controller)) {
        return _failure(provider, requestId, 'provider_disconnected');
      }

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
  const requestId = ${jsonEncode(requestId)};
  const isPageCancelled = () => {
    const ids = window.__myagentCancelledRequestIds;
    if (!Array.isArray(ids) || !ids.includes(requestId)) return false;
    window.__myagentCancelledRequestIds = ids.filter((id) => id !== requestId);
    window.__myagentSendDiagnostics = {
      method: "cancelled-before-submit",
      attempts: 0
    };
    return true;
  };
  if (window.__myagentNetworkRequestProbe) {
    window.__myagentNetworkRequestProbe.expected_user_prompt = text;
    window.__myagentNetworkRequestProbe.semantic_sse = '';
    window.__myagentNetworkRequestProbe.semantic_sse_at = 0;
    window.__myagentNetworkRequestProbe.latest_sse = '';
    window.__myagentNetworkRequestProbe.latest_sse_at = 0;
    window.__myagentNetworkRequestProbe.latest_sse_complete = false;
    window.__myagentNetworkRequestProbe.latest_sse_complete_at = 0;
    window.__myagentNetworkRequestProbe.semantic_sse_complete = false;
    window.__myagentNetworkRequestProbe.semantic_sse_complete_at = 0;
  }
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
      if (isPageCancelled()) return;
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

      debugPrint('E2E REQUEST_SENT provider=$provider request=$requestId kind=$interactionKind');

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
        controller,        interactionKind: interactionKind,        initialResponse: initialSnapshot.response,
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
    String? initialResponse,    int? initialMessageCount,    String? initialBodyText,  }) async {
    debugPrint('E2E OBSERVE_START provider=$provider request=$requestId kind=$interactionKind');
    final initialSignature =
        initialResponse == null ? null : _normalize(initialResponse);
    final deadline = DateTime.now().add(responseTimeout);

    String? lastSignature;
    String? lastResponse;
    int stableCount = 0;
    var semanticFallbackDiagnosticsLogged = false;
    var completedSemanticFallbackMissSamples = 0;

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

        String? networkSemanticResponse;
        var semanticCaptureAvailable = false;
        var semanticStreamComplete = false;
        if (usesChatGPTResponseExtractor(provider)) {
          final semanticObservation =
              await _readChatGPTNetworkSemanticResponse(
            controller,
            interactionKind: interactionKind,
          );
          if (semanticObservation.failureReason != null) {
            debugPrint(
              'E2E SEMANTIC_OBSERVER_ABORT provider=${provider} '
              'request=${requestId} reason=${semanticObservation.failureReason}',
            );
            return _ObservationResult(
              reason: semanticObservation.failureReason,
            );
          }
          networkSemanticResponse = semanticObservation.response;
          semanticCaptureAvailable = semanticObservation.captured;
          semanticStreamComplete = semanticObservation.streamComplete;
          if (networkSemanticResponse != null &&
              networkSemanticResponse.trim().isNotEmpty) {
            debugPrint(
              'E2E SEMANTIC_CAPTURE request=${requestId} '
              '${_compactSemanticSummary(networkSemanticResponse)}',
            );
            if (interactionKind == 'semantic_admission') {
              debugPrint(
                'E2E SEMANTIC_CANDIDATE_RAW '
                'request=${requestId} '
                'value=${_escapeDiagnosticText(networkSemanticResponse)}',
              );
            }
          } else if (
              semanticCaptureAvailable &&
              semanticStreamComplete &&
              networkSemanticResponse == null &&
              (interactionKind == 'semantic_admission' ||
                  interactionKind == 'planning')) {
            // A completed SSE stream without an extractable response does not
            // prove that the rendered assistant message is unusable. Continue
            // to the bounded DOM/body-delta observer below; semantic fallback
            // admission independently requires a fresh message and a valid
            // semantic graph. If no such candidate appears, the observer fails
            // closed when its deadline expires.
            debugPrint(
              'E2E SEMANTIC_DOM_FALLBACK_CHECK provider=${provider} '
              'request=${requestId} kind=${interactionKind}',
            );
          } else if (
              semanticCaptureAvailable &&
              !semanticStreamComplete &&
              (interactionKind == 'semantic_admission' ||
                  interactionKind == 'planning')) {
            debugPrint(
              'E2E SEMANTIC_WAIT provider=${provider} request=${requestId} '
              'reason=awaiting_stream_completion '
              'response_extracted=${networkSemanticResponse != null}',
            );
          }
        }

        final snapshot = await _readProviderResponseSnapshot(controller, provider);
        final bodyDelta = snapshot.bodyText == null
            ? null
            : extractBodyDelta(snapshot.bodyText!, initialBodyText);
        final response = networkSemanticResponse ??
            (interactionKind == 'semantic_admission'
                ? selectFreshChatGPTSemanticFallbackCandidate(
                    snapshot.response,
                    bodyDelta,
                    prompt,
                    initialSignature,
                    initialMessageCount,
                    snapshot.messageCount,
                  )
                : snapshot.response ?? bodyDelta);
        final finalCandidate = response?.trim() ?? '';
        if (interactionKind == 'semantic_admission' &&
            semanticCaptureAvailable &&
            semanticStreamComplete &&
            networkSemanticResponse == null &&
            !semanticFallbackDiagnosticsLogged) {
          semanticFallbackDiagnosticsLogged = true;
          debugPrint(
            'E2E SEMANTIC_FALLBACK_SNAPSHOT provider=$provider '
            'request=$requestId '
            'initial_message_count=${initialMessageCount ?? -1} '
            'current_message_count=${snapshot.messageCount ?? -1} '
            'baseline_response_present=${initialSignature?.isNotEmpty == true} '
            'dom_response_present=${snapshot.response?.trim().isNotEmpty == true} '
            'dom_response_chars=${snapshot.response?.length ?? 0} '
            'body_text_present=${snapshot.bodyText?.isNotEmpty == true} '
            'body_text_chars=${snapshot.bodyText?.length ?? 0} '
            'body_delta_present=${bodyDelta?.trim().isNotEmpty == true} '
            'body_delta_chars=${bodyDelta?.length ?? 0} '
            'candidate_present=${finalCandidate.isNotEmpty} '
            'candidate_chars=${finalCandidate.length} '
            'extraction_mode=${snapshot.extractionMode ?? 'unknown'}',
          );
        }
        final networkResponseAcceptable = networkSemanticResponse != null &&
            (interactionKind == 'semantic_admission'
                ? isAcceptableChatGPTNetworkSemanticResponse(networkSemanticResponse)
                : interactionKind == 'planning'
                    ? isAcceptableChatGPTPlanningNetworkResponse(networkSemanticResponse)
                    : isAcceptableChatGPTNetworkResponse(networkSemanticResponse));
        final responseSource = networkSemanticResponse != null
            ? 'network'
            : snapshot.response != null
                ? 'dom'
                : bodyDelta != null
                    ? 'body_delta'
                    : 'none';
        final candidateRejected = finalCandidate.isNotEmpty
            ? (networkSemanticResponse != null &&
                    interactionKind == 'semantic_admission'
                ? false
                : interactionKind == 'semantic_admission'
                    ? !isAcceptableFreshChatGPTSemanticFallback(
                        finalCandidate,
                        prompt,
                        initialSignature,
                        initialMessageCount,
                        snapshot.messageCount,
                      )
                    : _isInvalidResponseCandidate(
                        finalCandidate,
                        prompt,
                        initialSignature,
                        initialMessageCount,
                        snapshot.messageCount,
                      ))
            : false;

        // A completed SSE stream is terminal evidence. If it has no semantic
        // payload and the DOM/body fallback cannot provide a fresh valid graph,
        // do not misreport the known semantic-admission failure as a 60-second
        // transport timeout. Allow a short bounded window for UI rendering.
        if (interactionKind == 'semantic_admission' &&
            semanticCaptureAvailable &&
            semanticStreamComplete &&
            networkSemanticResponse == null) {
          if (finalCandidate.isEmpty || candidateRejected) {
            completedSemanticFallbackMissSamples++;
          } else {
            completedSemanticFallbackMissSamples = 0;
          }
          if (shouldFailCompletedSemanticFallback(
            streamComplete: semanticStreamComplete,
            candidatePresent: finalCandidate.isNotEmpty,
            candidateRejected: candidateRejected,
            consecutiveMisses: completedSemanticFallbackMissSamples,
          )) {
            final reason = finalCandidate.isEmpty
                ? 'semantic_payload_missing'
                : 'semantic_fallback_rejected';
            debugPrint(
              'E2E SEMANTIC_FALLBACK_TERMINAL_FAILURE provider=$provider '
              'request=$requestId reason=$reason '
              'miss_samples=$completedSemanticFallbackMissSamples',
            );
            return _ObservationResult(reason: reason);
          }
        } else {
          completedSemanticFallbackMissSamples = 0;
        }

        if ((interactionKind == 'semantic_admission' ||
                interactionKind == 'planning') &&
            finalCandidate.isNotEmpty) {
          debugPrint(
            'E2E RESPONSE_CANDIDATE_DIAGNOSTICS '
            'provider=$provider request=$requestId kind=$interactionKind '
            'source=$responseSource '
            'network_candidate=${networkSemanticResponse != null} '
            'network_acceptable=$networkResponseAcceptable '
            'semantic_capture_available=$semanticCaptureAvailable '
            'stream_complete=$semanticStreamComplete '
            'candidate_rejected=$candidateRejected '
            'bytes=${finalCandidate.length}',
          );
          if (interactionKind == 'planning') {
            debugPrint(
              inspectChatGPTPlanningCandidate(
                finalCandidate,
                streamComplete: semanticStreamComplete,
                networkAcceptable: networkResponseAcceptable,
              ),
            );
          }
        }

        if ((interactionKind == 'semantic_admission' ||
                interactionKind == 'planning') &&
            networkSemanticResponse != null &&
            shouldWaitForIncompleteSemanticNetworkCandidate(
              networkSemanticResponse,
              networkResponseAcceptable,
              semanticStreamComplete,
            )) {
          debugPrint(
            'E2E SEMANTIC_WAIT provider=$provider request=$requestId '
            'reason=semantic_stream_incomplete '
            'stream_complete=$semanticStreamComplete '
            'network_acceptable=$networkResponseAcceptable '
            'bytes=' + networkSemanticResponse.length.toString(),
          );
          continue;
        }

        if ((interactionKind == 'semantic_admission' ||
                interactionKind == 'planning') &&
            networkSemanticResponse != null &&
            shouldRejectInvalidSemanticNetworkCandidate(
              networkSemanticResponse,
              networkResponseAcceptable,
            )) {
          debugPrint(
            'E2E SEMANTIC_REJECTED provider=$provider request=$requestId '
            'reason=semantic_candidate_invalid '
            'stream_complete=$semanticStreamComplete '
            'network_acceptable=$networkResponseAcceptable '
            'bytes=' + networkSemanticResponse.length.toString(),
          );
          return const _ObservationResult(
            reason: 'semantic_candidate_invalid',
          );
        }

        // A concrete semantic response captured from ChatGPT's network stream
        // is already a complete protocol payload. Do not make the desktop
        // lifecycle wait for DOM stability when the provider response surface
        // is known to be unreliable.
        if (networkSemanticResponse != null &&
            networkResponseAcceptable &&
            !candidateRejected) {
          final networkFinalResponse = networkSemanticResponse.trim();
          debugPrint(
            'E2E SEMANTIC_ACCEPTED provider=$provider request=$requestId '
            'kind=$interactionKind ${_compactSemanticSummary(networkFinalResponse)}',
          );

          // The accepted semantic payload is already sufficient for the
          // backend protocol. Stop reading the response clone so an incomplete
          // provider stream cannot keep producing diagnostics after admission.
          if (usesChatGPTResponseExtractor(provider)) {
            await _cancelChatGPTNetworkCapture(
              controller,
              reason: 'semantic-response-accepted',
            );
          }

          if (emitsExecutionCompletion(interactionKind)) {
            final event = {
              'type': 'execution_completed',
              'request_id': requestId,
              'provider': provider,
              'data': {'response': networkFinalResponse},
            };

            try {
              await EventClient.send(event);
              debugPrint('EXECUTION COMPLETED EVENT SENT');
            } catch (error) {
              debugPrint('EVENT SEND ERROR: ${error}');
            }
          } else {
            debugPrint('E2E SEMANTIC_DONE request=$requestId kind=$interactionKind');
          }

          return _ObservationResult(response: networkFinalResponse);
        }
        if (finalCandidate.isEmpty || candidateRejected) continue;

        final signature = _normalize(finalCandidate);
        if (signature.isEmpty) continue;

        if (signature == lastSignature) {
          stableCount++;
        } else {
          lastSignature = signature;
          lastResponse = finalCandidate;
          stableCount = 1;
        }

        if (stableCount < requiredStableSamples) continue;

        final finalResponse = lastResponse?.trim();
        if (finalResponse == null || finalResponse.isEmpty) continue;
        final finalResponseRejected = interactionKind == 'semantic_admission'
            ? !isAcceptableFreshChatGPTSemanticFallback(
                finalResponse,
                prompt,
                initialSignature,
                initialMessageCount,
                snapshot.messageCount,
              )
            : _isInvalidResponseCandidate(
                finalResponse,
                prompt,
                initialSignature,
                initialMessageCount,
                snapshot.messageCount,
              );
        if (finalResponseRejected) {
          continue;
        }

        debugPrint(
          'E2E RESPONSE_ACCEPTED provider=$provider request=$requestId '
          'kind=$interactionKind bytes=${finalResponse.length}',
        );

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
          } catch (error) {            debugPrint('EVENT SEND ERROR: $error');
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

  static String _escapeDiagnosticText(String value) {
    final compact = value.replaceAll(RegExp(r'\s+'), ' ').trim();
    final truncated = compact.length > 240 ? compact.substring(0, 240) + '…' : compact;
    return jsonEncode(truncated);
  }

  static String _compactSemanticSummary(String response) {
    try {
      final decoded = jsonDecode(response);
      if (decoded is Map) {
        final intent = decoded['intent_class'] ?? '?';
        final language = decoded['language'] ?? '?';
        final confidence = decoded['confidence'] ?? '?';
        final goal = (decoded['goal'] ?? '')
            .toString()
            .replaceAll(RegExp(r'\s+'), ' ')
            .trim();
        final operations = decoded['operations'];
        final operationCount = operations is List ? operations.length : 0;
        final compactGoal =
            goal.length > 120 ? '${goal.substring(0, 120)}…' : goal;
        return 'intent=$intent lang=$language confidence=$confidence '
            'ops=$operationCount goal="$compactGoal"';
      }
    } catch (_) {
      // Keep diagnostics compact even for malformed provider payloads.
    }
    return 'bytes=${response.length}';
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
  static bool shouldFailCompletedSemanticFallback({
    required bool streamComplete,
    required bool candidatePresent,
    required bool candidateRejected,
    required int consecutiveMisses,
  }) {
    return streamComplete &&
        (!candidatePresent || candidateRejected) &&
        consecutiveMisses >= 3;
  }

  @visibleForTesting
  static bool shouldRejectInvalidSemanticNetworkCandidate(
    String response,
    bool networkResponseAcceptable,
  ) {
    return response.trim().isNotEmpty && !networkResponseAcceptable;
  }

  @visibleForTesting
  static bool shouldWaitForIncompleteSemanticNetworkCandidate(
    String response,
    bool networkResponseAcceptable,
    bool streamComplete,
  ) {
    return response.trim().isNotEmpty &&
        !networkResponseAcceptable &&
        !streamComplete;
  }

  @visibleForTesting
  static String? selectFreshChatGPTSemanticFallbackCandidate(
    String? domResponse,
    String? bodyDelta,
    String prompt,
    String? initialSignature,
    int? initialMessageCount,
    int? currentMessageCount,
  ) {
    for (final candidate in <String?>[domResponse, bodyDelta]) {
      if (candidate != null &&
          isAcceptableFreshChatGPTSemanticFallback(
            candidate,
            prompt,
            initialSignature,
            initialMessageCount,
            currentMessageCount,
          )) {
        return candidate;
      }
    }
    return null;
  }

  @visibleForTesting
  static bool isAcceptableFreshChatGPTSemanticFallback(
    String response,
    String prompt,
    String? initialSignature,
    int? initialMessageCount,
    int? currentMessageCount,
  ) {
    final candidate = response.trim();
    if (!isAcceptableChatGPTNetworkSemanticResponse(candidate)) return false;

    // DOM is only a fallback when freshness can be established. A new message
    // must have appeared after the initial snapshot, and the candidate must
    // not be a replay of the prior assistant response or the submitted prompt.
    if (initialMessageCount == null ||
        currentMessageCount == null ||
        currentMessageCount <= initialMessageCount) {
      return false;
    }
    final signature = _normalize(candidate);
    if (signature == _normalize(prompt)) return false;
    // A baseline response is useful for rejecting replayed content, but a
    // fresh assistant-message count is sufficient freshness evidence when a
    // provider's initial snapshot has no assistant response (new chat).
    if (initialSignature != null &&
        initialSignature.isNotEmpty &&
        signature == _normalize(initialSignature)) {
      return false;
    }
    return true;
  }

  @visibleForTesting
  static bool isAcceptableChatGPTNetworkSemanticResponse(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty) return false;
    if (_looksLikeInternalPromptEcho(candidate)) return false;
    if (_looksLikeTransientProviderState(candidate)) return false;

    try {
      final decoded = jsonDecode(candidate);
      if (decoded is! Map) return false;
      if (!decoded.containsKey('intent_class') ||
          !decoded.containsKey('operations')) {
        return false;
      }
      if (_isSemanticTemplateCandidate(decoded)) return false;
    } catch (_) {
      return false;
    }

    return true;
  }

  @visibleForTesting
  static bool isAcceptableChatGPTNetworkResponse(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty) return false;
    if (_looksLikeInternalPromptEcho(candidate)) return false;
    if (_looksLikeTransientProviderState(candidate)) return false;
    return true;
  }

  @visibleForTesting
  static bool isAcceptableChatGPTPlanningNetworkResponse(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty) return false;
    if (_looksLikeInternalPromptEcho(candidate)) return false;
    if (_looksLikeTransientProviderState(candidate)) return false;

    try {
      final decoded = jsonDecode(candidate);
      if (decoded is! Map) return false;
      const requiredFields = <String>[
        'schema_version',
        'plan_id',
        'mission_id',
        'project_id',
        'workspace_id',
        'project_intent',
      ];
      if (requiredFields.any((field) => !decoded.containsKey(field))) {
        return false;
      }
    } catch (_) {
      return false;
    }

    return true;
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

  static const String _chatGPTConversationPath = '/backend-api/f/conversation';

  @visibleForTesting
  static bool isChatGPTConversationResponseUrl(String url) {
    final parsed = Uri.tryParse(url);
    return parsed != null && parsed.path == _chatGPTConversationPath;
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
    const rect = element.getBoundingClientRect();    return rect.width > 0 && rect.height > 0 &&
      getComputedStyle(element).visibility !== "hidden";  });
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
    }  }
  static Future<_ChatGPTSemanticObservation>
      _readChatGPTNetworkSemanticResponse(
    WebViewController controller, {
    String interactionKind = 'execution',
  }) async {
    try {
      final result = await controller.runJavaScriptReturningResult('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  const semanticMode = "$interactionKind" === "semantic_admission";
  const semanticText = semanticMode && probe &&
      typeof probe.semantic_sse === "string" ? probe.semantic_sse : "";
  const latestText = !semanticMode && probe &&
      typeof probe.latest_sse === "string" ? probe.latest_sse : "";
  // Send only one small chunk per WebKit bridge call. A JSON-escaped 64 KiB
  // SSE string can exceed WKWebView's safe evaluateJavaScript return size.
  return JSON.stringify({
    semantic_sse: semanticText.slice(0, $chatGPTNetworkPayloadChunkSize),
    semantic_sse_length: semanticText.length,
    semantic_sse_at: semanticMode && probe && probe.semantic_sse_at
        ? Number(probe.semantic_sse_at)
        : 0,
    latest_sse: latestText.slice(-$chatGPTNetworkPayloadLimit),
    latest_sse_at: !semanticMode && probe && probe.latest_sse_at
        ? Number(probe.latest_sse_at)
        : 0,
    latest_sse_complete: probe && probe.latest_sse_complete === true,
    latest_sse_complete_at: probe && probe.latest_sse_complete_at
        ? Number(probe.latest_sse_complete_at)
        : 0,
    semantic_sse_complete: probe && probe.semantic_sse_complete === true,
    semantic_sse_complete_at: probe && probe.semantic_sse_complete_at
        ? Number(probe.semantic_sse_complete_at)
        : 0,
    probe_present: Boolean(probe),
    record_count: probe && Array.isArray(probe.records) ? probe.records.length : 0,
    last_record_kind: probe && Array.isArray(probe.records) && probe.records.length
        ? String(probe.records[probe.records.length - 1].kind || '')
        : ''
  });
})();
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        debugPrint(
          'CHATGPT NETWORK PROBE STATE '
          'kind=$interactionKind '
          'probe_present=${decoded['probe_present'] == true} '
          'record_count=${decoded['record_count'] ?? 0} '
          'last_record_kind=${decoded['last_record_kind'] ?? 'none'} '
          'semantic_length=${decoded['semantic_sse_length'] ?? 0} '
          'latest_length=${(decoded['latest_sse'] is String) ? (decoded['latest_sse'] as String).length : 0} '
          'semantic_complete=${decoded['semantic_sse_complete'] == true} '
          'latest_complete=${decoded['latest_sse_complete'] == true}',
        );
        // Reassemble semantic-admission SSE with bounded bridge returns. Keep
        // the original event framing intact by concatenating consecutive
        // slices from the page's captured buffer before running the parser.
        if (interactionKind == 'semantic_admission') {
          final firstChunk = decoded['semantic_sse'];
          final totalLength = decoded['semantic_sse_length'];
          if (firstChunk is String && totalLength is num) {
            final assembled = StringBuffer(firstChunk);
            var offset = firstChunk.length;
            while (offset < totalLength) {
              final chunkEnd = (offset + chatGPTNetworkPayloadChunkSize)
                  .clamp(0, totalLength.toInt());
              final chunkResult = await controller.runJavaScriptReturningResult('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  const value = probe && typeof probe.semantic_sse === "string"
      ? probe.semantic_sse
      : "";
  return JSON.stringify(value.slice($offset, $chunkEnd));
})();
''');
              final chunk = _decodeJavaScriptString(chunkResult);
              if (chunk == null || chunk.isEmpty) break;
              assembled.write(chunk);
              offset += chunk.length;
            }
            decoded['semantic_sse'] = assembled.toString();
            decoded['semantic_sse_length'] = offset;
          }
        }
        final sse = decoded['semantic_sse'];
        final sseAt = decoded['semantic_sse_at'];
        final latestSse = extractChatGPTLatestSseFromProbePayload(decoded);
        final latestSseAt = extractChatGPTLatestSseAtFromProbePayload(decoded);
        final diagnosticSse = interactionKind == 'semantic_admission'
            ? sse
            : latestSse;
        if ((interactionKind == 'planning' ||
                interactionKind == 'semantic_admission') &&
            diagnosticSse is String &&
            diagnosticSse.trim().isNotEmpty) {
          debugPrint(
            inspectChatGPTSseCaptureDiagnostics(
              diagnosticSse,
              interactionKind: interactionKind,
              captureComplete: interactionKind == 'semantic_admission'
                  ? decoded['semantic_sse_complete'] == true
                  : decoded['latest_sse_complete'] == true,
            ),
          );
          debugPrint(
            inspectChatGPTPlanningRawResponse(
              diagnosticSse,
              interactionKind: interactionKind,
            ),
          );
          if (interactionKind == 'planning') {
            debugPrint(
              'CHATGPT PLANNING RAW ROUTING request_capture=' +
                  inspectChatGPTPlanningRoutingThresholds(diagnosticSse),
            );
          }
        }
        final extractedNetworkResponse =
            extractChatGPTNetworkResponseFromProbePayload(
          decoded,
          interactionKind: interactionKind,
        );
        if (interactionKind == 'planning' ||
            interactionKind == 'semantic_admission') {
          final selectedCapture = interactionKind == 'semantic_admission'
              ? sse
              : latestSse;
          debugPrint(
            'CHATGPT NETWORK EXTRACTION '
            'kind=$interactionKind '
            'capture_present=${selectedCapture is String && selectedCapture.isNotEmpty} '
            'capture_length=${selectedCapture is String ? selectedCapture.length : 0} '
            'capture_complete=${interactionKind == 'semantic_admission' ? decoded['semantic_sse_complete'] == true : decoded['latest_sse_complete'] == true} '
            'extracted=${extractedNetworkResponse != null}',
          );
        }

        if (extractedNetworkResponse != null) {
          final semanticPreferred =
              interactionKind == 'semantic_admission' &&
              sse is String &&
              sse.trim().isNotEmpty;
          debugPrint(
            semanticPreferred
                ? 'CHATGPT NETWORK SEMANTIC CAPTURE '
                  'sseLength=${sse.length} '
                  'capturedAt=${sseAt ?? 0} '
                  'extracted=true'
                : 'CHATGPT NETWORK RESPONSE CAPTURE '
                  'kind=${interactionKind} '
                  'sseLength=${latestSse is String ? latestSse.length : 0} '
                  'capturedAt=$latestSseAt '
                  'extracted=true',
          );
          // User-message patches can be terminal before the assistant reply.
          // Semantic admission trusts the reader completion flag, not patch shape.
          final semanticSseComplete =
              interactionKind == 'semantic_admission' &&
              sse is String &&
              sse.trim().isNotEmpty &&
              decoded['semantic_sse_complete'] == true;
          final latestSseComplete =
              latestSse is String &&
              latestSse.trim().isNotEmpty &&
              (decoded['latest_sse_complete'] == true ||
                  isChatGPTSseTerminal(latestSse));
          final streamComplete = interactionKind == 'semantic_admission'
              ? semanticSseComplete
              : latestSseComplete;
          return _ChatGPTSemanticObservation(
            response: extractedNetworkResponse,
            captured: true,
            streamComplete: streamComplete,
          );
        }

        // A completed stream with no extractable response is terminal for
        // both planning and semantic admission. Otherwise the outer observer
        // polls until response_timeout and hides the completed capture.
        final selectedCapture = interactionKind == 'semantic_admission' ? sse : latestSse;
        final selectedCaptureComplete = interactionKind == 'semantic_admission'
            ? decoded['semantic_sse_complete'] == true
            : decoded['latest_sse_complete'] == true;
        if ((interactionKind == 'planning' || interactionKind == 'semantic_admission') &&
            extractedNetworkResponse == null &&
            selectedCapture is String &&
            selectedCapture.trim().isNotEmpty &&
            (interactionKind == 'semantic_admission'
                ? selectedCaptureComplete
                : (selectedCaptureComplete || isChatGPTSseTerminal(selectedCapture)))) {
          debugPrint(
            interactionKind == 'semantic_admission'
                ? inspectChatGPTSseCaptureDiagnostics(
                    selectedCapture,
                    interactionKind: interactionKind,
                    captureComplete: selectedCaptureComplete,
                  )
                : 'CHATGPT PLANNING EXTRACTION FAILED '
                    'reason=completed_stream_without_response '
                    'sseLength=' + selectedCapture.length.toString(),
          );
          debugPrint(
            'CHATGPT NETWORK EXTRACTION FAILED '
            'kind=' + interactionKind + ' reason=completed_stream_without_response '
            'captureLength=' + selectedCapture.length.toString(),
          );
          return const _ChatGPTSemanticObservation(
            captured: true,
            streamComplete: true,
          );
        }
        // The semantic_sse is intentionally not used as a planning/execution
        // fallback: it contains the NLU admission envelope, not the provider
        // planning/execution response contract. Falling back to it here would
        // pass intent_class/operations to the backend planner and cause a
        // deterministic "provider planning response is not valid JSON" or
        // missing-fields rejection.

        final diagnosticsResult = await controller.runJavaScriptReturningResult('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  return JSON.stringify({
    installed_at: probe && probe.installed_at ? Number(probe.installed_at) : 0,
    records: probe && Array.isArray(probe.records)
        ? probe.records.slice(-20)
        : []
  });
})();
''');
        final diagnostics = _decodeJavaScriptResult(diagnosticsResult);
        if (diagnostics is Map<String, dynamic>) {
          final records = diagnostics['records'];
          if (records is List && records.isNotEmpty) {
            debugPrint(inspectChatGPTNetworkProbeDiagnostics(records));
          } else {
            debugPrint('CHATGPT NETWORK PROBE DIAGNOSTICS records=0');
          }
        }
      }
      return const _ChatGPTSemanticObservation();
    } catch (error) {
      // A failed WebKit JavaScript bridge call can mean the content process
      // has terminated. Preserve native error metadata (not page/response
      // content) so the next local reproduction distinguishes a terminated
      // process from a timeout or a JavaScript evaluation error.
      if (error is PlatformException) {
        final details = jsonEncode(
          {
            'code': error.code,
            'message': error.message,
            'details': error.details,
          },
          toEncodable: (value) => value.toString(),
        );
        final boundedDetails = details.length > 1200
            ? details.substring(0, 1200)
            : details;
        debugPrint(
          'CHATGPT NETWORK SEMANTIC RESPONSE NATIVE ERROR '
          'type=${error.runtimeType} details=$boundedDetails',
        );
      } else {
        final diagnostic = error.toString().replaceAll(RegExp(r'\s+'), ' ');
        final boundedDiagnostic = diagnostic.length > 500
            ? diagnostic.substring(0, 500)
            : diagnostic;
        debugPrint(
          'CHATGPT NETWORK SEMANTIC RESPONSE ERROR '
          'type=${error.runtimeType} detail=$boundedDiagnostic',
        );
      }
      return const _ChatGPTSemanticObservation(
        failureReason: 'chatgpt_webview_javascript_unavailable',
      );
    }
  }

  static Future<void> _cancelChatGPTNetworkCapture(
    WebViewController controller, {
    required String reason,
  }) async {
    try {
      await controller.runJavaScript('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  if (probe && typeof probe.cancel_semantic_capture === 'function') {
    probe.cancel_semantic_capture(${jsonEncode(reason)});
  }
})();
''');
      debugPrint('CHATGPT NETWORK CAPTURE cancel_requested reason=$reason');
    } catch (error) {
      debugPrint(
        'CHATGPT NETWORK CAPTURE cancel_error reason=${error.runtimeType}',
      );
    }
  }

  static final Set<WebViewController> _chatGPTJsSmokeCheckedControllers = {};

  static final Set<WebViewController> _chatGPTNetworkProbeInstalledControllers = {};
  static final Set<WebViewController> _chatGPTNetworkProbeAttemptedControllers = {};

  static Future<void> _installChatGPTNetworkRequestProbes(
    WebViewController controller,
  ) async {
    if (!_chatGPTNetworkProbeAttemptedControllers.add(controller)) return;
    var installerScriptLength = 0;
    var installerScript = '';
    try {
      installerScript = '''
(() => {
  // This marker distinguishes JavaScript parse/evaluation failure from a
  // runtime failure after the installer begins executing.
  window.__myagentNetworkProbeInstallerEntered = true;
  function installNetworkRequestProbe(targetWindow, sharedState) {
    var installStage = 'entry';
    try {
      if (targetWindow.__myagentNetworkRequestProbe) return;
      installStage = 'state-init';
      var state = sharedState || {
        records: [],
        installed_at: Date.now(),
        semantic_sse: '',
        semantic_sse_at: 0,
        latest_sse: '',
        latest_sse_at: 0,
        latest_sse_complete: false,
        latest_sse_complete_at: 0,
        semantic_sse_complete: false,
        semantic_sse_complete_at: 0
      };
      var record = function(kind, method, url, status, ok, responseMeta) {
        try {
          if (state.records.length >= 40) state.records.shift();
          state.records.push({
            kind: kind,
            method: String(method || 'GET').toUpperCase(),
            url: String(url || '').slice(0, 500),
            status: status == null ? null : Number(status),
            ok: ok == null ? null : Boolean(ok),
            response_meta: responseMeta || null,
            at: Date.now()
          });
        } catch (_) {}
      };
      var inspectResponseText = function(text, contentType) {
        var value = String(text || '');
        var lines = value.split(/\\r?\\n/);
        var dataLineCount = 0;
        var eventLineCount = 0;
        for (var i = 0; i < lines.length; i++) {
          var line = lines[i].trim();
          if (line.indexOf('data:') === 0) dataLineCount += 1;
          if (line.indexOf('event:') === 0) eventLineCount += 1;
        }
        var lowerContentType = String(contentType || '').toLowerCase();
        var hasDoneMarker =
          value.indexOf('[DONE]') >= 0 ||
          value.indexOf('\\\"[DONE]\\\"') >= 0;
        var hasEscapedIntentClass =
          value.indexOf('\\"intent_class\\"') >= 0 ||
          value.indexOf('\\\\\\"intent_class\\\\\\"') >= 0;
        return {
          content_type: String(contentType || '').slice(0, 160),
          body_length: value.length,
          has_intent_class: value.indexOf('intent_class') >= 0,
          has_operations: value.indexOf('operations') >= 0,
          has_response_complete: value.indexOf('Response complete') >= 0,
          has_json_object: value.indexOf('{') >= 0 && value.indexOf('}') >= 0,
          data_line_count: dataLineCount,
          event_line_count: eventLineCount,
          has_done_marker: hasDoneMarker,
          has_escaped_intent_class: hasEscapedIntentClass,
          likely_sse:
            lowerContentType.indexOf('text/event-stream') >= 0 ||
            dataLineCount > 0,
          likely_json: lowerContentType.indexOf('application/json') >= 0
        };
      };
      installStage = 'fetch-hook';
      var originalFetch = targetWindow.fetch;
      if (typeof originalFetch === 'function') {
        targetWindow.fetch = function(input, init) {
          var url = '';
          var method = 'GET';
          try {
            url = typeof input === 'string' ? input : (input && input.url) || '';
            method = (init && init.method) || (input && input.method) || 'GET';
          } catch (_) {}
          record('fetch', method, url, null, null);
          var promise = originalFetch.apply(this, arguments);
          return promise.then(function(response) {
            record('fetch-result', method, url, response && response.status, response && response.ok);
            // Capture only the ChatGPT conversation SSE stream, asynchronously,
            // from a clone with a bounded adaptive byte budget. Transfer captured
            // text to Dart in small chunks so the WebKit bridge never needs to
            // serialize the full stream in one evaluateJavaScript result. Never
            // read unrelated Fetch bodies or await this reader before returning
            // the original response to ChatGPT's UI.
            try {
              var parsedUrl = new URL(String(url || ''), targetWindow.location.href);
              if (
                parsedUrl.pathname === '/backend-api/f/conversation' &&
                response && response.ok &&
                typeof response.clone === 'function'
              ) {
                var clone = response.clone();
                var reader = clone.body && clone.body.getReader
                    ? clone.body.getReader()
                    : null;
                if (reader) {
                  record(
                    'fetch-capture-start',
                    method,
                    url,
                    response.status,
                    response.ok,
                    {'capture_stage': 'reader-acquired'}
                  );
                  (async function() {
                    var captured = '';
                    var capturedBytes = 0;
                    var chunkCount = 0;
                    var totalChunkBytes = 0;
                    var lastChunkBytes = 0;
                    var readCount = 0;
                    var captureStage = 'reader-acquired';
                    var captureStopReason = 'unknown';
                    var decoder = new TextDecoder();
                    var completed = false;
                    var explicitCancelRequested = false;
                    var terminalSeen = false;
                    var userMessageSeen = false;
                    var assistantResponseTextSeen = false;
                    var normalizePromptText = function(value) {
                      return String(value || '').replace(/\s+/g, ' ').trim().toLowerCase();
                    };
                    var expectedUserPrompt = normalizePromptText(
                      targetWindow.__myagentNetworkRequestProbe &&
                      targetWindow.__myagentNetworkRequestProbe.expected_user_prompt
                    );
                    state.cancel_semantic_capture = function(reason) {
                      if (explicitCancelRequested || completed) return;
                      explicitCancelRequested = true;
                      captureStopReason = String(reason || 'explicit-cancel');
                      captureStage = 'cancel-requested';
                      record(
                        'fetch-capture-cancel-requested',
                        method,
                        url,
                        response.status,
                        response.ok,
                        {'reason': captureStopReason}
                      );
                      try {
                        var cancelPromise = reader.cancel();
                        if (cancelPromise && typeof cancelPromise.catch === 'function') {
                          cancelPromise.catch(function() {});
                        }
                      } catch (_) {}
                    };
                    var captureByteLimit = $chatGPTSseCaptureByteLimit;
                    var reportedMemory = Number(
                      targetWindow.navigator && targetWindow.navigator.deviceMemory
                    );
                    if (isFinite(reportedMemory) && reportedMemory > 0) {
                      captureByteLimit = Math.max(
                        $chatGPTSseCaptureMinimumByteLimit,
                        Math.min(
                          $chatGPTSseCaptureMaximumByteLimit,
                          Math.floor(reportedMemory * 512 * 1024)
                        )
                      );
                    }
                    try {
                      while (capturedBytes < captureByteLimit) {
                        captureStage = 'reader-read-pending';
                        readCount += 1;
                        record(
                          'fetch-capture-read-pending',
                          method,
                          url,
                          response.status,
                          response.ok,
                          {
                            'capture_stage': captureStage,
                            'read_count': readCount,
                            'capture_bytes': capturedBytes
                          }
                        );
                        var item = await reader.read();
                        if (item.done) {
                          if (explicitCancelRequested) {
                            captureStage = 'cancelled';
                          } else {
                            completed = true;
                            captureStage = 'reader-done';
                            captureStopReason = 'reader-done';
                          }
                          break;
                        }
                        lastChunkBytes = item.value ? item.value.byteLength : 0;
                        chunkCount += 1;
                        totalChunkBytes += lastChunkBytes;
                        capturedBytes += lastChunkBytes;
                        captureStage = 'reader-read';
                        captured += decoder.decode(item.value || new Uint8Array(), {stream: true});
                        // Stop when the provider's own SSE protocol declares
                        // the response terminal; do not wait for a reader that
                        // may remain open after the final semantic event.
                        terminalSeen =
                          /(?:^|\\r?\\n)data:\\s*\\[DONE\\](?:\\r?\\n|\$)/.test(captured);
                        if (!terminalSeen) {
                          var lines = captured.split(/\\r?\\n/);
                          for (var lineIndex = 0; lineIndex < lines.length; lineIndex++) {
                            var line = lines[lineIndex].trim();
                            if (line.indexOf('data:') !== 0) continue;
                            var payload = line.slice(5).trim();
                            if (!payload || payload === '[DONE]') continue;
                            try {
                              var eventData = JSON.parse(payload);
                              var containsTextMessageForRole = function(value, role, depth) {
                                if (!value || typeof value !== 'object' || depth > 32) return false;
                                if (Array.isArray(value)) return value.some(function(item) {
                                  return containsTextMessageForRole(item, role, depth + 1);
                                });
                                var author = value.author && typeof value.author === 'object'
                                  ? String(value.author.role || '').toLowerCase()
                                  : String(value.author_role || value.role || '').toLowerCase();
                                var content = value.content && typeof value.content === 'object'
                                  ? value.content
                                  : value;
                                var contentType = String(content.content_type || value.content_type || '').toLowerCase();
                                var parts = content.parts;
                                var hasTextParts = Array.isArray(parts) && parts.some(function(part) {
                                  return typeof part === 'string' && part.length > 0;
                                });
                                if (author === role && contentType === 'text' && hasTextParts) return true;
                                return Object.keys(value).some(function(key) {
                                  return containsTextMessageForRole(value[key], role, depth + 1);
                                });
                              };
                              // A response may contain historical assistant messages and terminal
                              // statuses. First observe this request's user text, then wait for a
                              // subsequent assistant text message; role-only/context events do not
                              // establish that the current response has begun.
                              var containsExpectedUserMessage = function(value, depth) {
                                if (!value || typeof value !== 'object' || depth > 32) return false;
                                if (Array.isArray(value)) return value.some(function(item) {
                                  return containsExpectedUserMessage(item, depth + 1);
                                });
                                var author = value.author && typeof value.author === 'object'
                                  ? String(value.author.role || '').toLowerCase()
                                  : String(value.author_role || value.role || '').toLowerCase();
                                var content = value.content && typeof value.content === 'object'
                                  ? value.content
                                  : value;
                                var contentType = String(content.content_type || value.content_type || '').toLowerCase();
                                var parts = content.parts;
                                var text = Array.isArray(parts)
                                  ? parts.filter(function(part) { return typeof part === 'string'; }).join('')
                                  : (typeof content.text === 'string' ? content.text : '');
                                if (author === 'user' && contentType === 'text' && expectedUserPrompt &&
                                    normalizePromptText(text) === expectedUserPrompt) return true;
                                return Object.keys(value).some(function(key) {
                                  return containsExpectedUserMessage(value[key], depth + 1);
                                });
                              };
                              var userTextInEvent = containsExpectedUserMessage(eventData, 0);
                              var assistantTextInEvent = containsTextMessageForRole(eventData, 'assistant', 0);
                              var assistantResponseSeenBeforeEvent = assistantResponseTextSeen;
                              if (userTextInEvent) userMessageSeen = true;
                              else if (userMessageSeen && assistantTextInEvent) {
                                assistantResponseTextSeen = true;
                              }
                              var isTerminalEvent = function(value, depth) {
                                if (!value || typeof value !== 'object' || depth > 32) return false;
                                if (value.status === 'finished_successfully' || value.end_turn === true ||
                                    (value.p === '/message/status' && value.v === 'finished_successfully') ||
                                    (value.p === '/message/end_turn' && value.v === true)) return true;
                                if (Array.isArray(value)) return value.some(function(item) {
                                  return isTerminalEvent(item, depth + 1);
                                });
                                return isTerminalEvent(value.v, depth + 1) ||
                                  isTerminalEvent(value.message, depth + 1);
                              };
                              // Do not let a terminal marker in a context snapshot or user patch
                              // complete capture. A terminal event is actionable only after the
                              // current assistant text response was observed in an earlier event.
                              if (assistantResponseSeenBeforeEvent && isTerminalEvent(eventData, 0)) {
                                terminalSeen = true;
                                break;
                              }
                            } catch (_) {}
                          }
                        }
                        if (terminalSeen) {
                          completed = true;
                          captureStage = 'terminal-marker';
                          captureStopReason = 'terminal-marker';
                          // Publish the terminal payload before cancelling the
                          // clone. WebKit may delay stream cancellation; response
                          // observation must not depend on that cleanup finishing.
                          state.semantic_sse = captured;
                          state.semantic_sse_at = Date.now();
                          state.latest_sse = captured;
                          state.latest_sse_at = Date.now();
                          state.semantic_sse_complete = true;
                          state.semantic_sse_complete_at = Date.now();
                          state.latest_sse_complete = true;
                          state.latest_sse_complete_at = Date.now();
                          try {
                            var cancelPromise = reader.cancel();
                            if (cancelPromise && typeof cancelPromise.catch === 'function') {
                              cancelPromise.catch(function() {});
                            }
                          } catch (_) {}
                          break;
                        }
                        // Hitting the safety cap is an incomplete capture, not
                        // a successful completion. Publish the partial payload
                        // before requesting cancellation so the observer can
                        // diagnose it without treating it as complete.
                        if (capturedBytes >= captureByteLimit) {
                          captureStage = 'byte-limit';
                          captureStopReason = 'byte-limit';
                          state.semantic_sse = captured;
                          state.semantic_sse_at = Date.now();
                          state.latest_sse = captured;
                          state.latest_sse_at = Date.now();
                          state.semantic_sse_complete = false;
                          state.semantic_sse_complete_at = 0;
                          state.latest_sse_complete = false;
                          state.latest_sse_complete_at = 0;
                          try {
                            var cancelPromise = reader.cancel();
                            if (cancelPromise && typeof cancelPromise.catch === 'function') {
                              cancelPromise.catch(function() {});
                            }
                          } catch (_) {}
                          break;
                        }
                        state.semantic_sse = captured;
                        state.semantic_sse_at = Date.now();
                        state.latest_sse = captured;
                        state.latest_sse_at = Date.now();
                      }
                      if (completed && !terminalSeen) captured += decoder.decode();
                      state.semantic_sse = captured;
                      state.semantic_sse_at = Date.now();
                      state.latest_sse = captured;
                      state.latest_sse_at = Date.now();
                      state.semantic_sse_complete = completed;
                      state.semantic_sse_complete_at = completed ? Date.now() : 0;
                      state.latest_sse_complete = completed;
                      state.latest_sse_complete_at = completed ? Date.now() : 0;
                      captureStage = 'state-published';
                      var captureMeta = inspectResponseText(
                        captured,
                        response.headers && response.headers.get
                          ? response.headers.get('content-type')
                          : ''
                      );
                      captureMeta.capture_bytes = capturedBytes;
                      captureMeta.capture_byte_limit = captureByteLimit;
                      captureMeta.chunk_count = chunkCount;
                      captureMeta.total_chunk_bytes = totalChunkBytes;
                      captureMeta.last_chunk_bytes = lastChunkBytes;
                      captureMeta.read_count = readCount;
                      captureMeta.capture_stage = captureStage;
                      captureMeta.capture_stop_reason = captureStopReason;
                      captureMeta.terminal_seen = terminalSeen;
                      captureMeta.capture_complete = completed;
                      captureMeta.semantic_state_length =
                        typeof state.semantic_sse === 'string'
                          ? state.semantic_sse.length
                          : 0;
                      captureMeta.latest_state_length =
                        typeof state.latest_sse === 'string'
                          ? state.latest_sse.length
                          : 0;
                      state.cancel_semantic_capture = null;
                      record(
                        'fetch-response-meta',
                        method,
                        url,
                        response.status,
                        response.ok,
                        captureMeta
                      );
                    } catch (captureError) {
                      // Keep reader failures observable without logging SSE or
                      // provider content. The observer can retrieve this record
                      // while the WebKit content process remains available.
                      record(
                        'fetch-capture-error',
                        method,
                        url,
                        null,
                        false,
                        {
                          'capture_bytes': capturedBytes,
                          'capture_byte_limit': captureByteLimit,
                          'terminal_seen': terminalSeen,
                          'capture_complete': completed,
                          'chunk_count': chunkCount,
                          'total_chunk_bytes': totalChunkBytes,
                          'last_chunk_bytes': lastChunkBytes,
                          'read_count': readCount,
                          'capture_stage': captureStage,
                          'capture_stop_reason': captureStopReason,
                          'semantic_state_length':
                            typeof state.semantic_sse === 'string'
                              ? state.semantic_sse.length
                              : 0,
                          'latest_state_length':
                            typeof state.latest_sse === 'string'
                              ? state.latest_sse.length
                              : 0,
                          'error_name': String(
                            captureError && captureError.name || 'Error'
                          ).slice(0, 80)
                        }
                      );
                      try {
                        var cancelPromise = reader.cancel();
                        if (cancelPromise && typeof cancelPromise.catch === 'function') {
                          cancelPromise.catch(function() {});
                        }
                      } catch (_) {}
                    }
                  })();
                } else {
                  record(
                    'fetch-capture-unavailable',
                    method,
                    url,
                    response.status,
                    response.ok,
                    {'capture_stage': 'reader-unavailable'}
                  );
                }
              }
            } catch (captureSetupError) {
              record(
                'fetch-capture-setup-error',
                method,
                url,
                response && response.status,
                false,
                {
                  'capture_stage': 'clone-or-reader-setup',
                  'error_name': String(
                    captureSetupError && captureSetupError.name || 'Error'
                  ).slice(0, 80)
                }
              );
            }
            return response;
          }, function(error) {
            record('fetch-error', method, url, null, false);
            throw error;
          });
        };
      }
      installStage = 'xhr-hook';
      var OriginalXHR = targetWindow.XMLHttpRequest;
      if (OriginalXHR && OriginalXHR.prototype) {
        var originalOpen = OriginalXHR.prototype.open;
        var originalSend = OriginalXHR.prototype.send;
        OriginalXHR.prototype.open = function(method, url) {
          this.__myagentProbeMethod = method;
          this.__myagentProbeUrl = url;
          return originalOpen.apply(this, arguments);
        };
        OriginalXHR.prototype.send = function() {
          var xhr = this;
          record('xhr', xhr.__myagentProbeMethod, xhr.__myagentProbeUrl, null, null);
          xhr.addEventListener('load', function() {
            record('xhr-result', xhr.__myagentProbeMethod, xhr.__myagentProbeUrl, xhr.status, xhr.status >= 200 && xhr.status < 400);
            try {
              var xhrText =
                  xhr.responseType === '' || xhr.responseType === 'text'
                      ? String(xhr.responseText || '')
                      : '';
              var xhrContentType =
                  xhr.getResponseHeader ? xhr.getResponseHeader('content-type') : '';
              var xhrMeta = inspectResponseText(xhrText, xhrContentType);
              if (
                xhrText &&
                xhrMeta.has_intent_class &&
                xhrMeta.has_operations
              ) {
                state.semantic_sse = xhrText;
                state.semantic_sse_at = Date.now();
                state.semantic_sse_complete = true;
                state.semantic_sse_complete_at = Date.now();
              }
              record(
                'xhr-response-meta',
                xhr.__myagentProbeMethod,
                xhr.__myagentProbeUrl,
                xhr.status,
                xhr.status >= 200 && xhr.status < 400,
                xhrMeta
              );
            } catch (_) {}
          }, { once: true });
          xhr.addEventListener('error', function() {
            record('xhr-error', xhr.__myagentProbeMethod, xhr.__myagentProbeUrl, xhr.status, false);
          }, { once: true });
          return originalSend.apply(this, arguments);
        };
      }
      installStage = 'publish-state';
      targetWindow.__myagentNetworkRequestProbe = state;
    } catch (error) {
      try {
        targetWindow.__myagentNetworkProbeInstallError = {
          stage: installStage,
          name: String(error && error.name || 'Error').slice(0, 80)
        };
      } catch (_) {}
    }
  }

  // WebKit pages can contain many nested frames. Bound traversal so a
  // response snapshot cannot recursively instrument the entire frame tree.
  function installNetworkRequestProbes(rootWindow, depth) {
    if (!rootWindow || (depth || 0) > 1) return;
    var sharedState = targetWindowProbeState();
    installNetworkRequestProbe(rootWindow, sharedState);
    try {
      var frames = rootWindow.document ? rootWindow.document.querySelectorAll('iframe') : [];
      var limit = Math.min(frames.length, 3);
      for (var i = 0; i < limit; i++) {
        try {
          var frameWindow = frames[i].contentWindow;
          if (frameWindow && frameWindow !== rootWindow) {
            installNetworkRequestProbes(frameWindow, (depth || 0) + 1);
          }
        } catch (_) {}
      }
    } catch (_) {}
  }

  function targetWindowProbeState() {
    return window.__myagentNetworkRequestProbe || null;
  }


  var installProbesStage = 'frame-traversal';
  try {
    installNetworkRequestProbes(window, 0);
  } catch (error) {
    try {
      window.__myagentNetworkProbeTopLevelError = {
        stage: installProbesStage,
        name: String(error && error.name || 'Error').slice(0, 80),
        message: String(error && error.message || '').slice(0, 120)
      };
    } catch (_) {}
  }
  const probe = window.__myagentNetworkRequestProbe;
  return JSON.stringify({
    installed: Boolean(probe),
    installed_at: probe ? Number(probe.installed_at || 0) : 0,
    installer_entered: Boolean(window.__myagentNetworkProbeInstallerEntered),
    installer_error: window.__myagentNetworkProbeInstallError || null,
    top_level_error: window.__myagentNetworkProbeTopLevelError || null
  });
})();''';
      installerScriptLength = installerScript.length;
      // Evaluate the installer directly. It is a self-contained IIFE that
      // returns a JSON string, so it needs no eval()-based wrapper. ChatGPT's
      // Content Security Policy refuses eval/unsafe-eval on the page, which
      // previously rejected the wrapper before the installer could run.
      // _decodeJavaScriptResult accepts either the JSON string this returns or
      // an already-decoded object, so both shapes stay supported.
      // Run a tiny direct WebKit evaluation immediately before the large
      // installer. This separates controller/page evaluation failures from
      // failures specific to the generated installer script. Never block the
      // installer attempt on a failed preflight; log bounded error detail.
      try {
        final preflight = await controller
            .runJavaScriptReturningResult('''
JSON.stringify({
  marker: 'MYAGENT_WEBKIT_PREFLIGHT_OK',
  ready: document.readyState,
  fetchType: typeof window.fetch
})
''')
            .timeout(const Duration(seconds: 3));
        debugPrint('CHATGPT WEBKIT PREFLIGHT PASS: $preflight');
      } catch (error) {
        final diagnostic = error.toString().replaceAll(RegExp(r'\s+'), ' ');
        final boundedDiagnostic = diagnostic.length > 240
            ? diagnostic.substring(0, 240)
            : diagnostic;
        debugPrint('CHATGPT WEBKIT PREFLIGHT FAIL: $boundedDiagnostic');
      }

      final result = await controller.runJavaScriptReturningResult(
        installerScript,
      );
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic> && decoded['installed'] == true) {
        _chatGPTNetworkProbeInstalledControllers.add(controller);
        debugPrint('CHATGPT NETWORK PROBE INSTALL PASS');
      } else if (decoded is Map<String, dynamic>) {
        debugPrint(
          'CHATGPT NETWORK PROBE INSTALL ERROR: '
          'unexpected_result ${jsonEncode(decoded)}',
        );
      } else {
        debugPrint('CHATGPT NETWORK PROBE INSTALL ERROR: unexpected_result');
      }
    } catch (error) {
      // Capture the native channel fields before running secondary probes. The
      // platform exception can carry NSError details that toString() omits.
      if (error is PlatformException) {
        final nativeDetails = jsonEncode(
          {
            'code': error.code,
            'message': error.message,
            'details': error.details,
          },
          toEncodable: (value) => value.toString(),
        );
        final boundedNativeDetails = nativeDetails.length > 3000
            ? nativeDetails.substring(0, 3000)
            : nativeDetails;
        debugPrint(
          'CHATGPT NETWORK PROBE NATIVE ERROR '
          'script_chars=$installerScriptLength details=$boundedNativeDetails',
        );
      } else {
        final diagnostic = error.toString().replaceAll(RegExp(r'\s+'), ' ');
        final boundedDiagnostic = diagnostic.length > 1000
            ? diagnostic.substring(0, 1000)
            : diagnostic;
        debugPrint(
          'CHATGPT NETWORK PROBE INSTALL ERROR '
          'script_chars=$installerScriptLength type=${error.runtimeType}: $boundedDiagnostic',
        );
      }

      // The failing input is generated locally and contains no prompt or page
      // response. In debug builds, emit it as indexed JSON-string chunks so the
      // exact source can be reconstructed from terminal logs without new eval
      // paths or a filesystem side effect. Concatenate decoded chunks by index.
      if (kDebugMode) {
        const sourceChunkSize = 700;
        final sourceChunkCount =
            (installerScript.length / sourceChunkSize).ceil();
        debugPrint(
          'CHATGPT NETWORK PROBE INSTALLER SOURCE BEGIN '
          'chars=${installerScript.length} chunks=$sourceChunkCount',
        );
        for (var offset = 0, index = 0;
            offset < installerScript.length;
            offset += sourceChunkSize, index++) {
          final end = offset + sourceChunkSize < installerScript.length
              ? offset + sourceChunkSize
              : installerScript.length;
          debugPrint(
            'CHATGPT NETWORK PROBE INSTALLER SOURCE CHUNK '
            'index=$index total=$sourceChunkCount '
            'json=${jsonEncode(installerScript.substring(offset, end))}',
          );
        }
        debugPrint('CHATGPT NETWORK PROBE INSTALLER SOURCE END');
      }

      // Probe WebKit's source-size handling with inert, syntactically valid
      // comment-only scripts. This does not parse or execute the failed
      // installer, but can show whether a payload near its size is rejected.
      // Keep each result bounded and continue after an individual failure.
      for (final targetSize in <int>[4096, 8192, 16384, 24576, 32768]) {
        try {
          final paddingLength = targetSize > 10 ? targetSize - 10 : 0;
          final paddedScript =
              '/*${List<String>.filled(paddingLength, 'x').join()}*/ true;';
          await controller
              .runJavaScriptReturningResult(paddedScript)
              .timeout(const Duration(seconds: 2));
          debugPrint(
            'CHATGPT WEBKIT PAYLOAD SIZE PROBE PASS '
            'script_chars=${paddedScript.length}',
          );
        } catch (sizeError) {
          debugPrint(
            'CHATGPT WEBKIT PAYLOAD SIZE PROBE FAIL '
            'script_chars=$targetSize error_type=${sizeError.runtimeType}',
          );
        }
      }

      // A successful smoke check before installation does not tell us whether
      // WebKit remains alive after this evaluation fails. Immediately run one
      // tiny, bounded follow-up evaluation to distinguish an installer-specific
      // failure from a lost/unresponsive WebKit JavaScript bridge.
      try {
        final bridgeDiagnostic = await controller
            .runJavaScriptReturningResult('''
(() => {
  try {
    return JSON.stringify({
      ok: true,
      ready: document.readyState,
      fetchType: typeof window.fetch,
      xhrType: typeof window.XMLHttpRequest,
      textDecoderType: typeof window.TextDecoder,
      urlType: typeof window.URL,
      iframeCount: document.querySelectorAll('iframe').length,
      probePresent: Boolean(window.__myagentNetworkRequestProbe),
      installerEntered: Boolean(window.__myagentNetworkProbeInstallerEntered),
      probeInstallError: window.__myagentNetworkProbeInstallError || null,
      probeTopLevelError: window.__myagentNetworkProbeTopLevelError || null
    });
  } catch (error) {
    return JSON.stringify({
      ok: false,
      errorName: String(error && error.name || 'Error').slice(0, 80)
    });
  }
})()
''')
            .timeout(const Duration(seconds: 2));
        final diagnosticText = bridgeDiagnostic.toString().replaceAll(
          RegExp(r'\s+'),
          ' ',
        );
        final boundedBridgeDiagnostic = diagnosticText.length > 240
            ? diagnosticText.substring(0, 240)
            : diagnosticText;
        debugPrint(
          'CHATGPT JS BRIDGE POST-INSTALL-FAILURE DIAGNOSTICS '
          '$boundedBridgeDiagnostic',
        );
      } catch (bridgeError) {
        debugPrint(
          'CHATGPT JS BRIDGE POST-INSTALL-FAILURE ERROR: '
          '${bridgeError.runtimeType}',
        );
      }
    }
  }

  static Future<_ProviderResponseSnapshot> _readChatGPTResponseSnapshot(
    WebViewController controller,
  ) async {
    try {
      // Distinguish a dead/unavailable WebKit JavaScript bridge from a failure
      // in the large diagnostic snapshot script. Run this tiny probe once per
      // controller and never return page content or user data from it.
      if (_chatGPTJsSmokeCheckedControllers.add(controller)) {
        try {
          await controller.runJavaScriptReturningResult(
            'JSON.stringify({ok: true, ready: document.readyState})',
          );
          debugPrint('CHATGPT JS BRIDGE SMOKE PASS');
        } catch (error) {
          debugPrint(
            'CHATGPT JS BRIDGE SMOKE ERROR: ${error.runtimeType}',
          );
          return const _ProviderResponseSnapshot();
        }
      }
      // Install the Fetch/XHR observer in its own bounded evaluation. Keeping
      // it outside the DOM snapshot means a snapshot syntax/evaluation failure
      // cannot prevent network capture from being installed.
      await _installChatGPTNetworkRequestProbes(controller);
      // Keep the WebKit evaluation deliberately small. ChatGPT's desktop
      // shell can host the actual conversation inside a same-origin iframe;
      // inspect that document explicitly instead of treating the iframe count
      // as diagnostic-only metadata.
      final result = await controller.runJavaScriptReturningResult('''
(function() {
  var body = document.body;
  var text = body ? String(body.innerText || '') : '';
  var candidates = [];
  var shadowRootCount = 0;
  var searchedRootCount = 1;
  var assistantMessageCount = 0;
  var sameOriginIframeCount = document.querySelectorAll('iframe').length;
  var searchedIframeCount = 0;
  var responseMarkerHits = [];
  var renderTextNodeHits = [];
  var renderSemanticAttributeHits = [];
  var iframeDiagnostics = [];
  var responseContainerDiagnostics = [];
  var canvasCount = 0;
  var svgCount = 0;

  function addRenderTextNodeHit(value, scope) {
    if (renderTextNodeHits.length >= 12) return;
    var textValue = String(value || '').replace(/\s+/g, ' ').trim();
    if (textValue.length < 12) return;
    renderTextNodeHits.push({
      scope: scope,
      length: textValue.length,
      sample: textValue.slice(0, 500)
    });
  }

  function inspectTextNodes(root, scope) {
    if (!root || !root.createTreeWalker || renderTextNodeHits.length >= 12) return;
    try {
      var walker = root.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      var node;
      while ((node = walker.nextNode()) && renderTextNodeHits.length < 12) {
        addRenderTextNodeHit(node.nodeValue, scope);
      }
    } catch (_) {}
  }

  function addSemanticAttributeHit(node, scope) {
    if (!node || renderSemanticAttributeHits.length >= 16) return;
    var values = [
      node.getAttribute ? node.getAttribute('aria-label') : '',
      node.getAttribute ? node.getAttribute('role') : '',
      node.getAttribute ? node.getAttribute('data-testid') : '',
      node.getAttribute ? node.getAttribute('data-message-author-role') : '',
      node.getAttribute ? node.getAttribute('data-role') : '',
      node.getAttribute ? node.getAttribute('data-turn') : '',
      node.id || '',
      String(node.className || '')
    ];
    var joined = values.join(' ').toLowerCase();
    if (!/(assistant|message|response|conversation|turn)/.test(joined)) return;
    renderSemanticAttributeHits.push({
      scope: scope,
      tag: node.tagName || '',
      id: node.id || '',
      class_name: String(node.className || '').slice(0, 160),
      role: node.getAttribute ? (node.getAttribute('role') || '') : '',
      aria_label: node.getAttribute ? (node.getAttribute('aria-label') || '') : '',
      data_testid: node.getAttribute ? (node.getAttribute('data-testid') || '') : '',
      data_message_author_role: node.getAttribute
          ? (node.getAttribute('data-message-author-role') || '')
          : '',
      data_role: node.getAttribute ? (node.getAttribute('data-role') || '') : '',
      data_turn: node.getAttribute ? (node.getAttribute('data-turn') || '') : ''    });
  }

  function inspectRenderSemantics(root, scope) {
    if (!root || !root.querySelectorAll) return;
    var nodes = root.querySelectorAll('*');
    for (var i = 0; i < nodes.length && renderSemanticAttributeHits.length < 16; i++) {
      addSemanticAttributeHit(nodes[i], scope);
    }
    inspectTextNodes(root, scope);
    canvasCount += root.querySelectorAll('canvas').length;
    svgCount += root.querySelectorAll('svg').length;
  }

  function addMutationSample(state, value, kind) {
    if (!value || state.samples.length >= 20) return;
    var textValue = String(value).replace(/\s+/g, ' ').trim();
    if (!textValue) return;
    state.samples.push({
      kind: kind,
      length: textValue.length,
      sample: textValue.slice(0, 500)
    });
  }

  function collectNetworkRenderState() {
    var entries = [];
    try {
      var resources = performance.getEntriesByType('resource') || [];
      var keywords = [
        'backend-api',
        'conversation',
        'completion',
        'message',
        'stream',
        '/api/',
        'responses'
      ];
      for (var i = Math.max(0, resources.length - 80); i < resources.length; i++) {
        var entry = resources[i];
        var name = String(entry.name || '');
        var lower = name.toLowerCase();
        if (!keywords.some(function(keyword) { return lower.indexOf(keyword) >= 0; })) {
          continue;
        }
        entries.push({
          name: name.slice(0, 500),
          initiator_type: String(entry.initiatorType || ''),
          duration: Number(entry.duration || 0),
          transfer_size: Number(entry.transferSize || 0),
          encoded_body_size: Number(entry.encodedBodySize || 0),
          decoded_body_size: Number(entry.decodedBodySize || 0)
        });
        if (entries.length >= 20) break;
      }
    } catch (_) {}
    return {
      resource_count: entries.length,
      resources: entries,
      request_probe: window.__myagentNetworkRequestProbe
        ? {
            records: window.__myagentNetworkRequestProbe.records.slice(-40),
            installed_at: window.__myagentNetworkRequestProbe.installed_at
          }
        : null
    };
  }

  function installMutationProbe() {
    try {
      if (window.__myagentChatGPTMutationProbe) return;
      var state = {
        records: 0,
        character_data_records: 0,
        added_nodes: 0,
        samples: [],
        installed_at: Date.now(),
        last_mutation_at: 0
      };
      var observer = new MutationObserver(function(mutations) {
        for (var i = 0; i < mutations.length; i++) {
          var mutation = mutations[i];
          state.records += 1;
          state.last_mutation_at = Date.now();
          if (mutation.type === 'characterData') {
            state.character_data_records += 1;
            addMutationSample(state, mutation.target && mutation.target.nodeValue, 'characterData');
          }
          for (var j = 0; j < mutation.addedNodes.length; j++) {
            state.added_nodes += 1;
            var added = mutation.addedNodes[j];
            addMutationSample(
              state,
              added && (added.innerText || added.textContent || added.nodeValue),
              added && added.nodeType === 1 ? 'element' : 'text'
            );
          }
        }
      });
      observer.observe(document, {
        subtree: true,
        childList: true,
        characterData: true
      });
      window.__myagentChatGPTMutationProbe = state;
      window.__myagentChatGPTMutationObserver = observer;
    } catch (_) {}
  }



  function addIframeDiagnostic(frame, scope) {
    if (iframeDiagnostics.length >= 8) return;
    iframeDiagnostics.push({
      scope: scope,
      src: frame.getAttribute ? (frame.getAttribute('src') || '') : '',
      title: frame.getAttribute ? (frame.getAttribute('title') || '') : '',
      name: frame.getAttribute ? (frame.getAttribute('name') || '') : '',
      id: frame.id || '',
      class_name: String(frame.className || '').slice(0, 160),
      content_document_accessible: Boolean(frame.contentDocument)
    });
  }

  function addMarkerHit(node, marker, scope) {
    if (!node || responseMarkerHits.length >= 12) return;
    var value = String(node.innerText || node.textContent || '').trim();
    if (value.toLowerCase().indexOf(marker.toLowerCase()) < 0) return;
    var parent = node.parentElement;
    var parentChain = [];
    for (var depth = 0; parent && depth < 4; depth++, parent = parent.parentElement) {
      parentChain.push({
        tag: parent.tagName || '',
        id: parent.id || '',
        class_name: String(parent.className || '').slice(0, 120),
        role: parent.getAttribute ? (parent.getAttribute('role') || '') : ''
      });
    }
    responseMarkerHits.push({
      scope: scope,
      marker: marker,
      tag: node.tagName || '',
      id: node.id || '',
      class_name: String(node.className || '').slice(0, 120),
      role: node.getAttribute ? (node.getAttribute('role') || '') : '',
      text_length: value.length,
      text_sample: value.slice(0, 500),
      parent_chain: parentChain
    });
  }

  function inspectMarkers(root, scope) {
    if (!root || !root.querySelectorAll || responseMarkerHits.length >= 12) return;
    var nodes = root.querySelectorAll('*');
    for (var i = 0; i < nodes.length && responseMarkerHits.length < 12; i++) {
      var node = nodes[i];
      addMarkerHit(node, 'Response complete', scope);
      addMarkerHit(node, 'Latest response', scope);
      addMarkerHit(node, 'intent_class', scope);
      addMarkerHit(node, 'operations', scope);
    }
  }

  function inspectResponseContainerTopology(root, scope) {
    if (!root || !root.querySelectorAll || responseContainerDiagnostics.length >= 12) return;
    const nodes = root.querySelectorAll('*');
    const markerTexts = ['ChatGPT said', 'Latest response', 'Response complete'];
    for (let i = 0; i < nodes.length && responseContainerDiagnostics.length < 12; i++) {
      const node = nodes[i];
      const textContent = String(node.textContent || '').replace(/\\s+/g, ' ').trim();
      if (!textContent || textContent.length > 12000) continue;
      const matchedMarker = markerTexts.find((marker) =>
        textContent.toLowerCase().includes(marker.toLowerCase())
      );
      if (!matchedMarker) continue;
      const rect = node.getBoundingClientRect();
      const style = getComputedStyle(node);
      const ancestorSamples = [];
      let current = node;
      for (let depth = 0; current && depth < 4; depth++, current = current.parentElement) {
        const currentText = String(current.textContent || '').replace(/\\s+/g, ' ').trim();
        ancestorSamples.push({
          depth: depth,
          tag: current.tagName || '',
          id: current.id || '',
          class_name: String(current.className || '').slice(0, 160),
          role: current.getAttribute ? (current.getAttribute('role') || '') : '',
          aria_hidden: current.getAttribute ? (current.getAttribute('aria-hidden') || '') : '',
          data_testid: current.getAttribute ? (current.getAttribute('data-testid') || '') : '',
          data_turn: current.getAttribute ? (current.getAttribute('data-turn') || '') : '',
          data_message_author_role: current.getAttribute ? (current.getAttribute('data-message-author-role') || '') : '',
          hidden: Boolean(current.hidden),
          display: style.display || '',
          visibility: style.visibility || '',
          width: rect.width,
          height: rect.height,
          text_content_length: currentText.length,
          inner_text_length: String(current.innerText || '').trim().length,
          outer_html_sample: String(current.outerHTML || '').slice(0, 1200)
        });
      }
      responseContainerDiagnostics.push({
        scope: scope,
        marker: matchedMarker,
        tag: node.tagName || '',
        id: node.id || '',
        class_name: String(node.className || '').slice(0, 160),
        role: node.getAttribute ? (node.getAttribute('role') || '') : '',
        text_content_length: textContent.length,
        inner_text_length: String(node.innerText || '').trim().length,        outer_html_sample: String(node.outerHTML || '').slice(0, 1200),
        ancestors: ancestorSamples
      });
    }  }

  function addCandidate(value) {
    var nodeText = String(value || '').trim();    if (
      nodeText.length > 0 &&
      nodeText.length <= 16000 &&
      nodeText.indexOf('intent_class') >= 0 &&
      nodeText.indexOf('operations') >= 0
    ) {
      candidates.push(nodeText);
    }
  }

  function inspectRoot(root) {
    if (!root || !root.querySelectorAll || candidates.length >= 3) return;
    var nodes = root.querySelectorAll('*');
    for (var i = 0; i < nodes.length && candidates.length < 3; i++) {
      var node = nodes[i];
      addCandidate(node.innerText || node.textContent || '');
      try {
        if (node.shadowRoot) {
          shadowRootCount += 1;
          searchedRootCount += 1;
          inspectMarkers(node.shadowRoot, 'shadow');
          inspectRoot(node.shadowRoot);
        }
      } catch (_) {}
    }
  }

  // Keep the snapshot probe bounded. The previous implementation walked
  // every DOM node several times (including text, markers, render semantics,
  // and topology) before sending a request. On a large ChatGPT transcript this
  // can overwhelm WebKit and make all subsequent JavaScript bridge calls fail.
  function inspectDocument(doc, depth) {
    if (!doc || !doc.querySelectorAll || depth > 1) return;
    searchedRootCount += 1;
    try {
      assistantMessageCount += doc.querySelectorAll(
        '[data-message-author-role="assistant"]'
      ).length;
    } catch (_) {}
    var scope = String(doc.URL || doc.location || 'document');
    var selectors = [
      '[data-message-author-role="assistant"]',
      '[data-testid*="conversation-turn"]',
      'main'
    ];
    for (var s = 0; s < selectors.length && candidates.length < 3; s++) {
      var selected = [];
      try { selected = doc.querySelectorAll(selectors[s]); } catch (_) {}
      var limit = Math.min(selected.length, 12);
      for (var i = 0; i < limit && candidates.length < 3; i++) {
        var node = selected[i];
        addCandidate(node.innerText || node.textContent || '');
        if (responseMarkerHits.length < 12) {
          var nodeText = String(node.innerText || node.textContent || '').trim();
          ['Response complete', 'Latest response', 'intent_class', 'operations'].forEach(function(marker) {
            if (nodeText.toLowerCase().indexOf(marker.toLowerCase()) >= 0 &&
                responseMarkerHits.length < 12) {
              responseMarkerHits.push({
                scope: scope,
                marker: marker,
                tag: node.tagName || '',
                text_length: nodeText.length,
                text_sample: nodeText.slice(0, 300)
              });
            }
          });
        }
      }
    }
    if (candidates.length === 0 && doc.body) {
      addCandidate(doc.body.innerText || doc.body.textContent || '');
    }
    if (depth === 0) {
      var frames = [];
      try { frames = doc.querySelectorAll('iframe'); } catch (_) {}
      for (var j = 0; j < Math.min(frames.length, 3); j++) {
        addIframeDiagnostic(frames[j], scope);
        try {
          var frameDocument = frames[j].contentDocument;
          if (frameDocument) {
            searchedIframeCount += 1;
            inspectDocument(frameDocument, depth + 1);
          }
        } catch (_) {
          // Cross-origin frames are intentionally not traversed.
        }
      }
    }
  }

  installMutationProbe();
  inspectDocument(document, 0);
  return JSON.stringify({
    count: candidates.length,
    assistant_message_count: assistantMessageCount,
    text: candidates.length ? candidates[candidates.length - 1] : '',
    candidate_text: candidates.length ? candidates[candidates.length - 1] : '',
    extraction_mode: candidates.length ? 'dom-candidate' : 'dart-body-text',
    // ChatGPT can hydrate a large transcript; bound the bridge payload.
    // Candidate JSON is separately capped and inspected above.
    body_text: text.slice(-$chatGPTBodyTextPayloadLimit),
    body_text_length: text.length,
    shadow_root_count: shadowRootCount,
    same_origin_iframe_count: sameOriginIframeCount,
    searched_iframe_count: searchedIframeCount,
    searched_root_count: searchedRootCount,
    response_marker_hits: responseMarkerHits,
    render_text_node_hits: renderTextNodeHits,
    render_semantic_attribute_hits: renderSemanticAttributeHits,
    iframe_diagnostics: iframeDiagnostics,
    response_container_diagnostics: responseContainerDiagnostics,
    network_render_state: collectNetworkRenderState(),
    canvas_count: canvasCount,
    svg_count: svgCount,
    mutation_probe: window.__myagentChatGPTMutationProbe || null,
    response_probe: candidates.length
        ? 'semantic-json-candidate'
        : responseMarkerHits.length
            ? 'response-marker-hit'
            : ''
  });
})()
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        final bodyText = decoded['body_text'];
        final body = bodyText is String ? bodyText.trim() : '';
        final candidateText = decoded['candidate_text'];
        final candidate = candidateText is String ? candidateText.trim() : '';
        final extracted = _extractChatGPTJsonFromBodyText(candidate) ??
            _extractChatGPTJsonFromBodyText(body);
        return _ProviderResponseSnapshot(
          response: extracted,
          messageCount: extractProviderSnapshotMessageCount(decoded),
          extractionMode: extracted == null
              ? (candidate.isEmpty ? 'dart-body-text-empty' : 'dom-candidate-empty')
              : (candidate.isEmpty ? 'dart-body-text-json' : 'dom-candidate-json'),
          bodyText: body.isNotEmpty ? body : null,
          shadowRootCount: decoded['shadow_root_count'] is num
              ? (decoded['shadow_root_count'] as num).toInt()
              : null,
          sameOriginIframeCount: decoded['same_origin_iframe_count'] is num
              ? (decoded['same_origin_iframe_count'] as num).toInt()
              : null,
          searchedRootCount: decoded['searched_root_count'] is num
              ? (decoded['searched_root_count'] as num).toInt()
              : null,
          searchedIframeCount: decoded['searched_iframe_count'] is num
              ? (decoded['searched_iframe_count'] as num).toInt()
              : null,
          responseProbe: decoded['response_probe'] is String &&
                  (decoded['response_probe'] as String).isNotEmpty
              ? decoded['response_probe'] as String
              : null,
          responseTopologyDiagnostics:
              decoded['response_marker_hits'] is List
                  ? jsonEncode(decoded['response_marker_hits'])
                  : null,
          responseRenderDiagnostics: jsonEncode({
            'render_text_node_hits': decoded['render_text_node_hits'],
            'render_semantic_attribute_hits':
                decoded['render_semantic_attribute_hits'],
            'iframe_diagnostics': decoded['iframe_diagnostics'],
            'response_container_diagnostics':
                decoded['response_container_diagnostics'],
            'network_render_state': decoded['network_render_state'],
            'canvas_count': decoded['canvas_count'],
            'svg_count': decoded['svg_count'],
            'mutation_probe': decoded['mutation_probe'],
          }),
        );
      }
      return const _ProviderResponseSnapshot();
    } catch (error) {
      debugPrint('CHATGPT RESPONSE SNAPSHOT ERROR: $error');
      return const _ProviderResponseSnapshot();
    }
  }

  @visibleForTesting
  static int? extractProviderSnapshotMessageCount(dynamic decoded) {
    if (decoded is! Map) return null;
    final assistantCount = decoded['assistant_message_count'];
    if (assistantCount is num) return assistantCount.toInt();
    final legacyCandidateCount = decoded['count'];
    return legacyCandidateCount is num ? legacyCandidateCount.toInt() : null;
  }

  @visibleForTesting
  static String? extractChatGPTJsonFromText(String bodyText) {
    return _extractChatGPTJsonFromBodyText(bodyText);
  }

  @visibleForTesting
  static String? extractChatGPTLatestSseFromProbePayload(dynamic decoded) {
    if (decoded is! Map) return null;
    final value = decoded['latest_sse'];
    if (value is String && value.trim().isNotEmpty) return value;
    return null;
  }

  @visibleForTesting
  static int extractChatGPTLatestSseAtFromProbePayload(dynamic decoded) {
    if (decoded is! Map) return 0;
    final value = decoded['latest_sse_at'];
    if (value is num) return value.toInt();
    return 0;
  }

  @visibleForTesting
  static bool extractChatGPTLatestSseCompleteFromProbePayload(
    dynamic decoded,
  ) {
    return decoded is Map && decoded['latest_sse_complete'] == true;
  }

  @visibleForTesting
  static String? extractChatGPTNetworkResponseFromProbePayload(
    dynamic decoded, {
    String interactionKind = 'execution',
  }) {
    if (decoded is! Map) return null;

    final semanticSse = decoded['semantic_sse'];
    final latestSse = decoded['latest_sse'];

    if (interactionKind == 'semantic_admission' &&
        semanticSse is String &&
        semanticSse.trim().isNotEmpty) {
      final extracted = extractChatGPTJsonFromSse(semanticSse);
      if (extracted != null && extracted.trim().isNotEmpty) {
        return extracted;
      }
    }

    if (latestSse is String && latestSse.trim().isNotEmpty) {
      final extracted = extractChatGPTResponseFromSse(latestSse);
      if (extracted != null && extracted.trim().isNotEmpty) {
        return extracted;
      }
    }

    return null;
  }

  /// Returns true when the captured SSE itself carries a provider terminal
  /// marker. This is intentionally independent of Fetch ReadableStream
  /// completion: some providers emit a final message patch while the reader
  /// remains open.
  @visibleForTesting
  static bool matchesExpectedChatGPTUserMessage(
    dynamic eventData,
    String expectedPrompt,
  ) {
    String normalize(String value) =>
        value.replaceAll(RegExp(r'\s+'), ' ').trim().toLowerCase();
    final expected = normalize(expectedPrompt);
    if (expected.isEmpty) return false;

    bool visit(dynamic value, [int depth = 0]) {
      if (depth > 32) return false;
      if (value is List) {
        return value.any((item) => visit(item, depth + 1));
      }
      if (value is! Map) return false;

      final author = value['author'];
      final role = author is Map
          ? author['role']
          : value['author_role'] ?? value['role'];
      final content = value['content'] is Map
          ? value['content'] as Map
          : value;
      final contentType = content['content_type'] ?? value['content_type'];
      final parts = content['parts'];
      final text = parts is List
          ? parts.whereType<String>().join()
          : content['text'] is String
              ? content['text'] as String
              : '';
      if (role == 'user' &&
          contentType == 'text' &&
          normalize(text) == expected) {
        return true;
      }
      return value.values.any((nested) => visit(nested, depth + 1));
    }

    return visit(eventData);
  }

  @visibleForTesting
  static bool isChatGPTSseTerminal(String sseText) {
    bool isTerminalPatch(dynamic value, [int depth = 0]) {
      if (depth > 32) return false;
      if (value is List) {
        return value.any((item) => isTerminalPatch(item, depth + 1));
      }
      if (value is! Map) return false;

      if (value['status'] == 'finished_successfully' ||
          value['end_turn'] == true) {
        return true;
      }

      final path = value['p'];
      final operation = value['o'];
      final patchValue = value['v'];
      final validOperation = operation is String &&
          (operation == 'replace' || operation == 'add' || operation == 'patch');
      if (path == '/message/status' &&
          validOperation &&
          patchValue == 'finished_successfully') {
        return true;
      }
      if (path == '/message/end_turn' &&
          validOperation &&
          patchValue == true) {
        return true;
      }

      // Match the runtime observer: terminal metadata may be nested in a
      // patch value or message envelope. The depth bound protects against
      // unexpectedly deep provider-controlled JSON.
      return value.values.any((nested) => isTerminalPatch(nested, depth + 1));
    }

    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      final payload = line.substring(5).trim();
      if (payload == '[DONE]') return true;
      if (payload.isEmpty) continue;
      try {
        if (isTerminalPatch(jsonDecode(payload))) return true;
      } catch (_) {
        // Incomplete SSE snapshots are expected while the stream is active.
      }
    }
    return false;
  }

  @visibleForTesting
  static String inspectChatGPTPlanningCandidate(
    String response, {
    required bool streamComplete,
    required bool networkAcceptable,
  }) {
    dynamic decoded;
    var jsonParseable = false;
    String? jsonType;
    List<String>? keys;
    try {
      decoded = jsonDecode(response);
      jsonParseable = true;
      jsonType = decoded == null
          ? 'null'
          : decoded is Map
              ? 'object'
              : decoded is List
                  ? 'array'
                  : decoded is String
                      ? 'string'
                      : decoded is num
                          ? 'number'
                          : decoded is bool
                              ? 'bool'
                              : decoded.runtimeType.toString();
      if (decoded is Map) {
        keys = decoded.keys.map((key) => key.toString()).toList()..sort();
      }
    } catch (_) {
      // Never include provider response contents in diagnostics.
    }
    return 'CHATGPT PLANNING CANDIDATE DIAGNOSTICS ' + jsonEncode({
      'response_bytes': utf8.encode(response).length,
      'stream_complete': streamComplete,
      'network_acceptable': networkAcceptable,
      'json_parseable': jsonParseable,
      'json_type': jsonType,
      if (keys != null) 'json_keys': keys,
    });
  }

  /// Summarizes bounded network-probe records without response bodies.
  /// URL query/fragment values are removed before diagnostics are emitted.
  @visibleForTesting
  static String inspectChatGPTNetworkProbeDiagnostics(
    List<dynamic> records,
  ) {
    final summary = records.take(20).map((entry) {
      if (entry is! Map) {
        return const <String, Object?>{'kind': 'invalid_record'};
      }
      final meta = entry['response_meta'];
      final metaMap = meta is Map ? meta : const {};
      final rawUrl = entry['url'];
      String? safeUrl;
      if (rawUrl is String && rawUrl.isNotEmpty) {
        try {
          final uri = Uri.parse(rawUrl);
          safeUrl = uri.replace(query: '', fragment: '').toString();
        } catch (_) {
          safeUrl = rawUrl.split('?').first.split('#').first;
        }
        if (safeUrl != null && safeUrl.length > 300) {
          safeUrl = safeUrl.substring(0, 300);
        }
      }
      return <String, Object?>{
        'kind': entry['kind'],
        'method': entry['method'],
        'status': entry['status'],
        'url': safeUrl,
        'at': entry['at'],
        'capture_bytes': metaMap['capture_bytes'],
        'capture_byte_limit': metaMap['capture_byte_limit'],
        'terminal_seen': metaMap['terminal_seen'],
        'capture_complete': metaMap['capture_complete'],
        'capture_stage': metaMap['capture_stage'],
        'capture_stop_reason': metaMap['capture_stop_reason'],
        'last_chunk_bytes': metaMap['last_chunk_bytes'],
        'read_count': metaMap['read_count'],
        'chunk_count': metaMap['chunk_count'],
        'total_chunk_bytes': metaMap['total_chunk_bytes'],
        'semantic_state_length': metaMap['semantic_state_length'],
        'latest_state_length': metaMap['latest_state_length'],
        'error_name': metaMap['error_name'],
        'content_type': metaMap['content_type'],
        'body_length': metaMap['body_length'],
        'likely_sse': metaMap['likely_sse'],
        'has_intent_class': metaMap['has_intent_class'],
        'has_operations': metaMap['has_operations'],
        'data_line_count': metaMap['data_line_count'],
      };
    }).toList();
    return 'CHATGPT NETWORK PROBE DIAGNOSTICS ' + jsonEncode(summary);
  }

  /// Summarizes the captured SSE envelope without logging provider content.
  /// This is intentionally metadata-only so real desktop traces are safe to share.
  @visibleForTesting
  static String inspectChatGPTSseCaptureDiagnostics(
    String sseText, {
    required String interactionKind,
    required bool captureComplete,
  }) {
    var dataLineCount = 0;
    var validJsonDataLineCount = 0;
    var invalidJsonDataLineCount = 0;
    var doneMarkerCount = 0;
    var lastDataPayloadLength = 0;
    var semanticMapCount = 0;
    var semanticTemplateCandidateCount = 0;
    var semanticEncodedStringCount = 0;
    var semanticStringProbeCount = 0;
    var semanticStringDecodeMaxLayers = 0;
    var semanticStringDecodedSemanticMapCount = 0;
    var semanticStringDecodedTemplateCount = 0;
    var semanticStringExtractorSuccessCount = 0;
    var semanticStringDecodeFailureCount = 0;
    final semanticStringFailureReasons = <String>{};
    final semanticStringDecodedRootTypes = <String>{};
    final rootJsonTypes = <String>{};
    final patchShapes = <String>{};
    // Privacy-safe shape diagnostics for the assistant-owned constants patch.
    // Record value types and bounded structural counts only; never emit keys
    // or payload strings because constants may contain user/task data.
    var semanticConstantsPatchCount = 0;
    var semanticConstantsMapEntryCount = 0;
    var semanticConstantsStringCount = 0;
    var semanticConstantsMaxStringLength = 0;
    var semanticConstantsIntentMarkerStringCount = 0;
    var semanticConstantsOperationsMarkerStringCount = 0;
    var semanticConstantsSemanticMapCount = 0;
    final semanticConstantsRootTypes = <String>{};
    // Locate semantic-looking strings within the decoded event tree without
    // exposing property names or values. This distinguishes assistant text,
    // allowlisted constants, and unrelated context while preserving privacy.
    final semanticStringLocations = <Map<String, Object>>[];
    var dataEventIndex = 0;
    // Keep role-scoped extraction diagnostics separate from whole-stream
    // marker scans: system/user context can contain the schema words without
    // the assistant having returned a semantic object.
    final assistantText = StringBuffer();
    final assistantMetadata = StringBuffer();
    var assistantTextActive = false;

    void inspectEncodedSemanticString(String value) {
      if (semanticStringProbeCount >= 8 ||
          !value.contains('intent_class') ||
          !value.contains('operations')) {
        return;
      }
      semanticStringProbeCount++;
      dynamic current = value;
      var layers = 0;
      var decodeFailed = false;
      var decodedSemanticMaps = 0;
      var decodedTemplates = 0;
      while (current is String && layers < 8) {
        try {
          final decoded = jsonDecode(current);
          layers++;
          current = decoded;
          final type = decoded is Map
              ? 'object'
              : decoded is List
                  ? 'array'
                  : decoded is String
                      ? 'string'
                      : decoded.runtimeType.toString();
          semanticStringDecodedRootTypes.add(type);
          void inspectDecoded(dynamic node, [int depth = 0]) {
            if (depth > 16) return;
            if (node is Map) {
              if (node.containsKey('intent_class') &&
                  node.containsKey('operations')) {
                decodedSemanticMaps++;
                if (_isSemanticTemplateCandidate(node)) decodedTemplates++;
              }
              for (final nested in node.values) {
                inspectDecoded(nested, depth + 1);
              }
            } else if (node is List) {
              for (final nested in node) {
                inspectDecoded(nested, depth + 1);
              }
            }
          }
          inspectDecoded(decoded);
          if (decoded is! String) break;
        } catch (_) {
          decodeFailed = true;
          break;
        }
      }
      if (layers > semanticStringDecodeMaxLayers) {
        semanticStringDecodeMaxLayers = layers;
      }
      semanticStringDecodedSemanticMapCount += decodedSemanticMaps;
      semanticStringDecodedTemplateCount += decodedTemplates;
      if (decodeFailed) semanticStringDecodeFailureCount++;
      if (_extractSemanticJsonFromEncodedText(value) != null) {
        semanticStringExtractorSuccessCount++;
      } else if (decodedTemplates > 0 && decodedTemplates == decodedSemanticMaps) {
        semanticStringFailureReasons.add('template_candidate_rejected');
      } else if (decodedSemanticMaps > 0) {
        semanticStringFailureReasons.add('semantic_map_found_but_extractor_rejected');
      } else if (layers >= 8 && current is String) {
        semanticStringFailureReasons.add('nested_string_decode_limit');
      } else if (decodeFailed && layers == 0) {
        semanticStringFailureReasons.add('json_decode_failed_at_outer_layer');
      } else if (decodedSemanticMaps == 0) {
        semanticStringFailureReasons.add('no_semantic_map_after_decode');
      } else {
        semanticStringFailureReasons.add('unclassified');
      }
    }

    void inspectShape(
      dynamic value, [
      int depth = 0,
      String patchScope = 'root',
    ]) {
      if (depth > 32) return;
      if (value is Map) {
        if (value.containsKey('intent_class') &&
            value.containsKey('operations')) {
          semanticMapCount++;
          if (_isSemanticTemplateCandidate(value)) {
            semanticTemplateCandidateCount++;
          }
        }
        final operation = value['o'];
        final patchPath = value['p'];
        final currentPatchScope = patchPath ==
                '/message/metadata/model_dil_v2/constants'
            ? 'constants'
            : patchPath == '/message/content/parts/0'
                ? 'assistant_text'
                : patchPath is String && patchPath.startsWith('/message/')
                    ? 'message_patch'
                    : patchScope;
        if (patchPath == '/message/metadata/model_dil_v2/constants' &&
            value.containsKey('v')) {
          semanticConstantsPatchCount++;
          final constantsValue = value['v'];
          semanticConstantsRootTypes.add(
            constantsValue is Map ? 'object' :
            constantsValue is List ? 'array' :
            constantsValue is String ? 'string' :
            constantsValue == null ? 'null' : constantsValue.runtimeType.toString(),
          );
          void inspectConstants(dynamic node, [int constantsDepth = 0]) {
            if (constantsDepth > 12) return;
            if (node is Map) {
              semanticConstantsMapEntryCount += node.length;
              if (node.containsKey('intent_class') &&
                  node.containsKey('operations')) {
                semanticConstantsSemanticMapCount++;
              }
              for (final child in node.values) {
                inspectConstants(child, constantsDepth + 1);
              }
            } else if (node is List) {
              for (final child in node) {
                inspectConstants(child, constantsDepth + 1);
              }
            } else if (node is String) {
              semanticConstantsStringCount++;
              if (node.length > semanticConstantsMaxStringLength) {
                semanticConstantsMaxStringLength = node.length;
              }
              if (node.contains('intent_class')) {
                semanticConstantsIntentMarkerStringCount++;
              }
              if (node.contains('operations')) {
                semanticConstantsOperationsMarkerStringCount++;
              }
            }
          }
          inspectConstants(constantsValue);
        }
        if (operation is String &&
            patchPath is String &&
            patchPath.startsWith('/message/')) {
          patchShapes.add('$operation:$patchPath');
        }
        for (final nested in value.values) {
          inspectShape(nested, depth + 1, currentPatchScope);
        }
      } else if (value is List) {
        for (final nested in value) {
          inspectShape(nested, depth + 1, patchScope);
        }
      } else if (value is String) {
        final hasIntentMarker = value.contains('intent_class');
        final hasOperationsMarker = value.contains('operations');
        if ((hasIntentMarker || hasOperationsMarker) &&
            semanticStringLocations.length < 12) {
          semanticStringLocations.add({
            'event_index': dataEventIndex,
            'root_type': 'object',
            'nesting_depth': depth,
            'scope': patchScope,
            'string_length': value.length,
            'has_intent_class_marker': hasIntentMarker,
            'has_operations_marker': hasOperationsMarker,
            'assistant_text_active_before_event': assistantTextActive,
          });
        }
        if (hasIntentMarker && hasOperationsMarker) {
          semanticEncodedStringCount++;
          inspectEncodedSemanticString(value);
        }
      }
    }

    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      dataLineCount++;
      dataEventIndex++;
      final payload = line.substring(5).trim();
      lastDataPayloadLength = payload.length;
      if (payload.isEmpty) continue;
      if (payload == '[DONE]') {
        doneMarkerCount++;
        continue;
      }
      try {
        final decoded = jsonDecode(payload);
        validJsonDataLineCount++;
        final rootType = decoded is Map
            ? 'object'
            : decoded is List
                ? 'array'
                : decoded is String
                    ? 'string'
                    : decoded.runtimeType.toString();
        rootJsonTypes.add(rootType);
        // Set the actual event root type on any locations found in this event.
        final locationStart = semanticStringLocations.length;
        inspectShape(decoded);
        for (var i = locationStart; i < semanticStringLocations.length; i++) {
          semanticStringLocations[i]['root_type'] = rootType;
        }
        assistantTextActive = _appendAssistantSemanticEvent(
          decoded,
          assistantText,
          assistantTextActive,
          metadataOutput: assistantMetadata,
        );
      } catch (_) {
        invalidJsonDataLineCount++;
      }
    }
    final crossChannelText = assistantText.toString() + assistantMetadata.toString();
    final crossChannelCandidate =
        _extractSemanticJsonObjectFromText(crossChannelText);
    final semanticAdmission = interactionKind == 'semantic_admission';
    final extracted = semanticAdmission
        ? extractChatGPTJsonFromSse(sseText)
        : extractChatGPTResponseFromSse(sseText);
    final terminal = isChatGPTSseTerminal(sseText);
    final summary = <String, Object>{
      'interaction_kind': interactionKind,
      'capture_chars': sseText.length,
      'at_network_payload_limit':
          sseText.length >= chatGPTNetworkPayloadLimit,
      'capture_complete': captureComplete,
      'terminal_marker_seen': terminal,
      'done_marker_count': doneMarkerCount,
      'data_line_count': dataLineCount,
      'valid_json_data_line_count': validJsonDataLineCount,
      'invalid_json_data_line_count': invalidJsonDataLineCount,
      'last_data_payload_chars': lastDataPayloadLength,
      'json_root_types': rootJsonTypes.toList()..sort(),
      'semantic_map_count': semanticMapCount,
      'semantic_template_candidate_count': semanticTemplateCandidateCount,
      'semantic_encoded_string_count': semanticEncodedStringCount,
      'semantic_string_probe_count': semanticStringProbeCount,
      'semantic_string_decode_max_layers': semanticStringDecodeMaxLayers,
      'semantic_string_decoded_root_types':
          semanticStringDecodedRootTypes.toList()..sort(),
      'semantic_string_decoded_semantic_map_count':
          semanticStringDecodedSemanticMapCount,
      'semantic_string_decoded_template_count':
          semanticStringDecodedTemplateCount,
      'semantic_string_extractor_success_count':
          semanticStringExtractorSuccessCount,
      'semantic_string_decode_failure_count':
          semanticStringDecodeFailureCount,
      'semantic_string_failure_reasons':
          semanticStringFailureReasons.toList()..sort(),
      'semantic_string_locations': semanticStringLocations,
      'patch_shapes': patchShapes.toList()..sort(),
      'semantic_constants_patch_count': semanticConstantsPatchCount,
      'semantic_constants_root_types': semanticConstantsRootTypes.toList()..sort(),
      'semantic_constants_map_entry_count': semanticConstantsMapEntryCount,
      'semantic_constants_string_count': semanticConstantsStringCount,
      'semantic_constants_max_string_length': semanticConstantsMaxStringLength,
      'semantic_constants_intent_marker_string_count': semanticConstantsIntentMarkerStringCount,
      'semantic_constants_operations_marker_string_count': semanticConstantsOperationsMarkerStringCount,
      'semantic_constants_semantic_map_count': semanticConstantsSemanticMapCount,
      'has_intent_class_key': sseText.contains('intent_class'),
      'has_operations_key': sseText.contains('operations'),
      'assistant_text_chars': assistantText.length,
      'assistant_text_has_intent_class_marker':
          assistantText.toString().contains('intent_class'),
      'assistant_text_has_operations_marker':
          assistantText.toString().contains('operations'),
      'assistant_text_semantic_object_found':
          _extractSemanticJsonObjectFromText(assistantText.toString()) != null,
      'assistant_metadata_chars': assistantMetadata.length,
      'assistant_metadata_has_intent_class_marker':
          assistantMetadata.toString().contains('intent_class'),
      'assistant_metadata_has_operations_marker':
          assistantMetadata.toString().contains('operations'),
      'assistant_metadata_semantic_object_found':
          _extractSemanticJsonFromEncodedText(assistantMetadata.toString()) != null,
      // Report only metadata about the exact final fallback candidate. This
      // distinguishes incomplete/corrupted channel joins from earlier
      // extraction failures without ever logging provider content.
      'assistant_cross_channel_join_chars': crossChannelText.length,
      'assistant_cross_channel_join_has_intent_class_marker':
          crossChannelText.contains('intent_class'),
      'assistant_cross_channel_join_has_operations_marker':
          crossChannelText.contains('operations'),
      'assistant_cross_channel_join_semantic_object_found':
          crossChannelCandidate != null,
      'assistant_owned_semantic_markers_present':
          (assistantText.toString().contains('intent_class') &&
              assistantText.toString().contains('operations')) ||
          (assistantMetadata.toString().contains('intent_class') &&
              assistantMetadata.toString().contains('operations')),
      'completed_stream_missing_assistant_semantic_payload':
          captureComplete &&
          assistantTextActive &&
          !((assistantText.toString().contains('intent_class') &&
                  assistantText.toString().contains('operations')) ||
              (assistantMetadata.toString().contains('intent_class') &&
                  assistantMetadata.toString().contains('operations'))),
      'ends_with_line_boundary':
          sseText.endsWith('\n') || sseText.endsWith('\r'),
      'extractor_response_chars': extracted?.length ?? 0,
    };
    return 'CHATGPT SSE CAPTURE DIAGNOSTICS ' + jsonEncode(summary);
  }

  @visibleForTesting
  static String inspectChatGPTPlanningRawResponse(
    String sseText, {
    String interactionKind = 'planning',
  }) {
    final events = <Map<String, dynamic>>[];
    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      final payload = line.substring(5).trim();
      if (payload.isEmpty || payload == '[DONE]') continue;
      dynamic decoded;
      try {
        decoded = jsonDecode(payload);
      } catch (_) {
        events.add({'kind': 'unparsed', 'bytes': payload.length});
        continue;
      }
      // Some ChatGPT events wrap the actual patch/event JSON in one or more
      // JSON strings. Summarize decoded layers without emitting content.
      var layers = 0;
      while (decoded is String && layers < 4) {
        try {
          decoded = jsonDecode(decoded);
          layers++;
        } catch (_) {
          break;
        }
      }
      final summary = _summarizeChatGPTPlanningEvent(
        decoded,
        interactionKind: interactionKind,
      );
      if (layers > 0) summary['decoded_json_string_layers'] = layers;
      events.add(summary);
    }
    final label = interactionKind == 'semantic_admission'
        ? 'CHATGPT SEMANTIC ADMISSION SSE DIAGNOSTICS '
        : 'CHATGPT PLANNING SSE DIAGNOSTICS ';
    return label + jsonEncode({
      'event_count': events.length,
      'events': events,
    });
  }

  static Map<String, dynamic> _summarizeChatGPTPlanningEvent(
    dynamic value, {
    String interactionKind = 'planning',
  }) {
    if (value is String) {
      var backslashCount = 0;
      var quoteCount = 0;
      var openBraceCount = 0;
      var closeBraceCount = 0;
      for (final codeUnit in value.codeUnits) {
        if (codeUnit == 92) backslashCount++;
        if (codeUnit == 34) quoteCount++;
        if (codeUnit == 123) openBraceCount++;
        if (codeUnit == 125) closeBraceCount++;
      }
      var current = value;
      var decodedLayers = 0;
      final decodedRootTypes = <String>{};
      while (decodedLayers < 8) {
        try {
          final decoded = jsonDecode(current);
          decodedLayers++;
          decodedRootTypes.add(
            decoded is Map
                ? 'object'
                : decoded is List
                    ? 'array'
                    : decoded is String
                        ? 'string'
                        : decoded.runtimeType.toString(),
          );
          if (decoded is! String) break;
          current = decoded;
        } catch (_) {
          break;
        }
      }
      return {
        'kind': 'non_object_string',
        'value_type': 'String',
        'value_length': value.length,
        'has_intent_class_marker': value.contains('intent_class'),
        'has_operations_marker': value.contains('operations'),
        'literal_open_brace_count': openBraceCount,
        'literal_close_brace_count': closeBraceCount,
        'quote_count': quoteCount,
        'backslash_count': backslashCount,
        'json_decode_layers': decodedLayers,
        'decoded_root_types': decodedRootTypes.toList(),
        'direct_object_extractor_success':
            _extractSemanticJsonObjectFromText(value) != null,
        'encoded_extractor_success':
            _extractSemanticJsonFromEncodedText(value) != null,
      };
    }
    if (value is! Map) {
      return {'kind': 'non_object', 'value_type': value.runtimeType.toString()};
    }
    final patchValue = value['v'];
    final summary = <String, dynamic>{'operation': value['o'], 'path': value['p'], 'value_type': patchValue.runtimeType.toString()};
    if (patchValue is Map) {
      final message = patchValue['message'];
      if (message is Map) {
        final author = message['author']; final content = message['content'];
        summary['author_role'] = author is Map ? author['role'] : null;
        summary['content_type'] = content is Map ? content['content_type'] : null;
      }
      if (patchValue['type'] != null) summary['message_type'] = patchValue['type'];
      summary['has_prompt_markers'] = interactionKind == 'semantic_admission'
          ? _containsSemanticAdmissionPromptMarkers(jsonEncode(patchValue))
          : _containsPlanningPromptMarkers(jsonEncode(patchValue));
    } else if (patchValue is String) {
      summary['fragment_length'] = patchValue.length;
    } else if (patchValue is List) {
      summary['patch_count'] = patchValue.length;
      // ChatGPT often omits repeated operation/path metadata from nested
      // patches. Record metadata only (never patch contents) so a real
      // Desktop capture can establish the protocol shape before extraction
      // behavior is changed.
      summary['patches'] = patchValue.map((patch) {
        if (patch is! Map) {
          return {
            'kind': 'non_object',
            'value_type': patch.runtimeType.toString(),
            'value_length': patch is String ? patch.length : null,
          };
        }
        final nestedValue = patch['v'];
        return {
          'operation': patch['o'],
          'path': patch['p'],
          'value_type': nestedValue.runtimeType.toString(),
          'value_length': nestedValue is String
              ? nestedValue.length
              : nestedValue is List
                  ? nestedValue.length
                  : nestedValue is Map
                      ? nestedValue.length
                      : null,
        };
      }).toList();
    }
    return summary;
  }

  static bool _containsPlanningPromptMarkers(String value) {
    final normalized = value.toLowerCase();
    return (normalized.contains('mission_id') && normalized.contains('project_intent')) || normalized.contains('myagent generic project planner') || normalized.contains('required_shape');
  }

  static bool _containsSemanticAdmissionPromptMarkers(String value) {
    final normalized = value.toLowerCase();
    return normalized.contains('natural language understanding layer') &&
        normalized.contains('user request:') &&
        normalized.contains('intent_class') &&
        normalized.contains('operations');
  }

  @visibleForTesting
  static String inspectChatGPTPlanningRoutingThresholds(String sseText) {
    final matches = RegExp(r'"min_context_capacity"\s*:\s*(null|"null"|[-+]?\d+)').allMatches(sseText);
    if (matches.isEmpty) return 'min_context_capacity=not-found';
    final values = matches.map((match) {
      final value = match.group(1);
      if (value == 'null') return 'json-null';
      if (value == '"null"') return 'string-null';
      return 'number';
    }).toList();
    return 'min_context_capacity=' + values.join(',');
  }
  @visibleForTesting
  static String? extractChatGPTResponseFromSse(String sseText) {
    final raw = sseText.trim();
    if (raw.isEmpty) return null;
    final collectedText = StringBuffer();
    for (final rawLine in raw.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      final payload = line.substring(5).trim();
      if (payload.isEmpty || payload == '[DONE]') continue;
      dynamic decoded;
      try {
        decoded = jsonDecode(payload);
      } catch (_) {
        continue;
      }
      _appendChatGPTAssistantResponseStrings(decoded, collectedText);
    }
    final value = collectedText.toString().trim();
    return value.isEmpty ? null : value;
  }

  static void _appendChatGPTAssistantResponseStrings(
    dynamic value,
    StringBuffer output,
  ) {
    if (value is String) {
      // Some ChatGPT SSE snapshots serialize subsequent content deltas as
      // JSON strings instead of patch objects. Accept those fragments only
      // after an assistant content patch has already established a planning
      // JSON envelope; otherwise arbitrary protocol strings could pollute
      // the extracted response.
      final accumulated = output.toString().trimLeft();
      var accumulatedIsCompleteJson = false;
      if (accumulated.startsWith('{')) {
        try {
          final decoded = jsonDecode(accumulated);
          accumulatedIsCompleteJson = decoded is Map || decoded is List;
        } catch (_) {
          // Streaming JSON is expected to be incomplete between deltas.
        }
      }
      if (accumulated.startsWith('{') && !accumulatedIsCompleteJson) {
        output.write(value);
      }
      return;
    }
    if (value is num || value is bool || value == null) {
      return;
    }
    if (value is List) {
      for (final nested in value) {
        _appendChatGPTAssistantResponseStrings(nested, output);
      }
      return;
    }
    if (value is! Map) return;
    final messageType = value['type'];
    if (messageType == 'input_message' ||
        messageType == 'resume_conversation_token') {
      return;
    }
    final operation = value['o'];
    final path = value['p'];
    final patchValue = value['v'];
    // Some ChatGPT events wrap an array of JSON-patch records in `v`
    // without setting the outer operation to "patch". Process those nested
    // records by their own operation/path; otherwise assistant content deltas
    // are silently dropped and the planner sees only the initial fragment.
    // The outer envelope's operation describes its own JSON-patch target,
    // not necessarily the nested patch records. ChatGPT has emitted batches
    // whose outer operation is `replace` while `v` still contains the ordered
    // per-path patch list. Always replay list-valued patch batches in order;
    // otherwise a valid final message can be observed but extract as empty.
    final isNestedPatchBatch = patchValue is List &&
        (operation == null ||
            operation == 'patch' ||
            patchValue.every(
              (patch) =>
                  patch is Map &&
                  patch.containsKey('p') &&
                  patch.containsKey('o'),
            ));
    if (isNestedPatchBatch) {
      for (final patch in patchValue as List) {
        _appendChatGPTAssistantResponseStrings(patch, output);
      }
      return;
    }
    if (operation == 'add') {
      _appendChatGPTAssistantResponseStrings(patchValue, output);
      return;
    }
    if (operation == 'patch' && patchValue is List) {
      for (final patch in patchValue) {
        _appendChatGPTAssistantResponseStrings(patch, output);
      }
      return;
    }
    if (operation == 'append' || operation == 'replace') {
      if (path is String && path.startsWith('/message/content/')) {
        // ChatGPT emits both incremental append deltas and replacement
        // snapshots. Treating a replacement as another delta corrupts the
        // payload (and can leave the planner with a truncated/non-JSON
        // candidate). A replacement supersedes the accumulated content.
        if (operation == 'replace') output.clear();
        if (patchValue is String) {
          output.write(patchValue);
        } else {
          _appendChatGPTAssistantResponseStrings(patchValue, output);
        }
      }
      return;
    }
    final message = value['message'];
    if (message is Map) {
      final author = message['author'];
      final role = author is Map ? author['role'] : null;
      if (role != null && role != 'assistant') return;
      final content = message['content'];
      if (content is Map) {
        if (content['content_type'] == 'model_editable_context') return;
        final parts = content['parts'];
        if (parts is List) {
          for (final part in parts) {
            if (part is String) output.write(part);
          }
          return;
        }
        if (content['text'] is String) output.write(content['text']);
      }
    }
  }
  @visibleForTesting
  static String? extractChatGPTJsonFromSse(String sseText) {
    final raw = sseText.trim();
    if (raw.isEmpty) return null;

    final assistantText = StringBuffer();
    final assistantSemanticMetadata = StringBuffer();
    var assistantTextActive = false;
    final lines = raw.split(RegExp(r'\r?\n'));
    final hasDataFrames = lines.any(
      (line) => line.trimLeft().startsWith('data:'),
    );

    // A standalone semantic payload is already an explicit response. For
    // event-framed SSE, arbitrary nested objects are not trusted: user,
    // system, and context envelopes may contain planner-like strings.
    if (!hasDataFrames) {
      final direct = _extractSemanticJsonFromEncodedText(raw);
      if (direct != null) return direct;
    }

    for (final rawLine in lines) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      final payload = line.substring(5).trim();
      if (payload.isEmpty || payload == '[DONE]') continue;

      dynamic decoded;
      try {
        decoded = jsonDecode(payload);
      } catch (_) {
        if (assistantTextActive) assistantText.write(payload);
        final candidate =
            _extractSemanticJsonObjectFromText(assistantText.toString());
        if (candidate != null) return candidate;
        continue;
      }

      var layers = 0;
      while (decoded is String && layers < 4) {
        try {
          decoded = jsonDecode(decoded);
          layers++;
        } catch (_) {
          break;
        }
      }

      if (decoded is String) {
        // A standalone SSE data event may itself be an encoded semantic
        // response. Accept it only if the whole string decodes to a valid
        // semantic object; never search strings nested in role-bearing
        // envelopes this way.
        final standalone = _extractSemanticJsonFromEncodedText(decoded);
        if (standalone != null) return standalone;
      }

      assistantTextActive = _appendAssistantSemanticEvent(
        decoded,
        assistantText,
        assistantTextActive,
        metadataOutput: assistantSemanticMetadata,
      );
      final candidate =
          _extractSemanticJsonObjectFromText(assistantText.toString());
      if (candidate != null) return candidate;
      // ChatGPT can carry structured assistant output in model_dil_v2
      // constants while the visible fallbackMarkdown is only a short string.
      // Read this metadata only after an assistant text message establishes
      // ownership; never promote metadata found in user/system/context events.
      final metadataCandidate = _extractSemanticJsonFromEncodedText(
        assistantSemanticMetadata.toString(),
      );
      if (metadataCandidate != null) return metadataCandidate;

      // A top-level semantic object in an event is a direct response. Do not
      // recursively discover one inside user/system/context envelopes.
      if (decoded is Map &&
          decoded.containsKey('intent_class') &&
          decoded.containsKey('operations')) {
        final directEvent = _findSemanticJson(decoded);
        if (directEvent != null) return directEvent;
      }
    }

    final assistantCandidate =
        _extractSemanticJsonObjectFromText(assistantText.toString());
    if (assistantCandidate != null) return assistantCandidate;
    final assistantMetadataCandidate = _extractSemanticJsonFromEncodedText(
      assistantSemanticMetadata.toString(),
    );
    if (assistantMetadataCandidate != null) return assistantMetadataCandidate;

    // Some ChatGPT responses split one assistant-authored semantic document
    // across visible text and model_dil_v2 constants. Only attempt this
    // final reconstruction after both trusted assistant-owned channels have
    // independently failed. The joined candidate still must decode as a
    // complete JSON object containing the required semantic keys; never
    // combine text from user/system/context envelopes.
    if (assistantText.isNotEmpty && assistantSemanticMetadata.isNotEmpty) {
      final combinedCandidate = _extractSemanticJsonObjectFromText(
        '${assistantText.toString()}${assistantSemanticMetadata.toString()}',
      );
      if (combinedCandidate != null) {
        try {
          final decodedCombined = jsonDecode(combinedCandidate);
          if (decodedCombined is Map &&
              decodedCombined.containsKey('intent_class') &&
              decodedCombined.containsKey('operations') &&
              !_isSemanticTemplateCandidate(decodedCombined)) {
            return jsonEncode(decodedCombined);
          }
        } catch (_) {
          // A cross-channel candidate is admitted only as valid JSON.
        }
      }
    }

    // Non-SSE XHR bodies have no event role metadata. Support only explicit
    // standalone semantic objects or encoded response strings in that case.
    if (!hasDataFrames) {
      try {
        final decodedRaw = jsonDecode(raw);
        if (decodedRaw is Map &&
            decodedRaw.containsKey('intent_class') &&
            decodedRaw.containsKey('operations')) {
          return _findSemanticJson(decodedRaw);
        }
        final decodedStrings = StringBuffer();
        _appendSemanticStrings(decodedRaw, decodedStrings);
        final nestedCandidate =
            _extractSemanticJsonObjectFromText(decodedStrings.toString());
        if (nestedCandidate != null) return nestedCandidate;
      } catch (_) {
        // Raw capture is not necessarily a standalone JSON document.
      }

      final rawCandidates = <String>[
        raw,
        raw.replaceAll(r'\"', '"'),
        raw.replaceAll(r'\\n', '\n').replaceAll(r'\\r', '\r'),
      ];
      for (final candidateText in rawCandidates) {
        final candidate = _extractSemanticJsonFromEncodedText(candidateText);
        if (candidate != null) return candidate;
      }
    }
    return null;
  }

  /// Reconstruct assistant-authored text only. The return value tracks
  /// ownership of subsequent path-only deltas; user/system/context envelopes
  /// clear that ownership instead of contributing their strings to the plan.
  static bool _appendAssistantSemanticEvent(
    dynamic value,
    StringBuffer output,
    bool assistantTextActive, {
    StringBuffer? metadataOutput,
  }) {
    if (value is List) {
      var active = assistantTextActive;
      for (final item in value) {
        active = _appendAssistantSemanticEvent(
          item,
          output,
          active,
          metadataOutput: metadataOutput,
        );
      }
      return active;
    }
    if (value is! Map) return assistantTextActive;

    final message = value['message'];
    if (message is Map) {
      final author = message['author'];
      final role = author is Map ? author['role'] : null;
      final content = message['content'];
      final contentType = content is Map ? content['content_type'] : null;
      if (role != 'assistant' || contentType == 'model_editable_context') {
        output.clear();
        metadataOutput?.clear();
        return false;
      }
      if (content is Map && contentType == 'text') {
        // A new assistant message supersedes any prior message text. Subsequent
        // JSON-patch deltas are then appended to this message only.
        output.clear();
        metadataOutput?.clear();
        final parts = content['parts'];
        if (parts is List) {
          for (final part in parts) {
            if (part is String) output.write(part);
          }
        } else if (content['text'] is String) {
          output.write(content['text'] as String);
        }
        return true;
      }
    }

    final patchValue = value['v'];
    final path = value['p'];
    final operation = value['o'];

    // Handle the allowlisted semantic constants path before recursively
    // descending into a Map-valued patch payload. Otherwise the recursion
    // loses the parent path, so the structured constants payload is never
    // written to metadataOutput (the observed production event shape).
    if (assistantTextActive &&
        path is String &&
        path.startsWith('/message/metadata/model_dil_v2/constants') &&
        (operation == 'append' || operation == 'replace') &&
        metadataOutput != null) {
      if (operation == 'replace') metadataOutput.clear();
      // Constants may hold a semantic payload as a multiply JSON-encoded
      // string inside a map. _findSemanticJson handles structured objects and
      // single JSON-object strings, but a quoted serialization layer can hide
      // the object from that traversal. Decode nested strings only here,
      // after assistant ownership and the allowlisted metadata path are proven.
      final directSemanticObject = _findSemanticJson(patchValue);
      final encodedSemanticObject =
          directSemanticObject == null
              ? _findSemanticJsonInEncodedValues(patchValue)
              : null;
      final semanticObject = directSemanticObject ?? encodedSemanticObject;
      debugPrint(
        'CHATGPT SEMANTIC CONSTANTS EXTRACTION ' +
        jsonEncode({
          'assistant_owned': true,
          'operation': operation,
          'payload_type': patchValue.runtimeType.toString(),
          'payload_summary': _summarizeSemanticConstantsPayload(patchValue),
          'direct_candidate_found': directSemanticObject != null,
          'encoded_candidate_found': encodedSemanticObject != null,
          'candidate_found': semanticObject != null,
        }),
      );
      if (semanticObject != null) {
        metadataOutput
          ..clear()
          ..write(semanticObject);
      } else {
        _appendSemanticStrings(patchValue, metadataOutput);
      }
      return assistantTextActive;
    }

    if (patchValue is List) {
      var active = assistantTextActive;
      for (final patch in patchValue) {
        active = _appendAssistantSemanticEvent(
          patch,
          output,
          active,
          metadataOutput: metadataOutput,
        );
      }
      return active;
    }
    if (patchValue is Map) {
      return _appendAssistantSemanticEvent(
        patchValue,
        output,
        assistantTextActive,
        metadataOutput: metadataOutput,
      );
    }

    if (assistantTextActive &&
        path is String &&
        (operation == 'append' || operation == 'replace') &&
        path.startsWith('/message/content/parts/') &&
        patchValue is String) {
      if (operation == 'replace') output.clear();
      output.write(patchValue);
    }
    return assistantTextActive;
  }
  static void _appendSemanticStrings(dynamic value, StringBuffer output) {
    if (value is String) {
      _writeNormalizedSemanticFragment(value, output);
      return;
    }

    if (value is Map) {
      // ChatGPT's /f/conversation stream uses delta patches. The semantic
      // output is commonly carried by:
      //   {"p":"/message/content/parts/0","o":"append","v":"..."}
      // and may also arrive as a patch batch:
      //   {"p":"","o":"patch","v":[{...patch...}, ...]}
      // Reconstruct the conversation text from patch values instead of
      // concatenating unrelated protocol strings such as message ids,
      // author roles, metadata, and status fields.
      final operation = value['o'];
      final path = value['p'];
      final patchValue = value['v'];

      // Nested records carry their own operation and path. Do not discard
      // them because the outer envelope used another operation name.
      final isNestedPatchBatch = patchValue is List &&
          (operation == null ||
              operation == 'patch' ||
              patchValue.every(
                (patch) =>
                    patch is Map &&
                    patch.containsKey('p') &&
                    patch.containsKey('o'),
              ));
      if (isNestedPatchBatch) {
        for (final patch in patchValue as List) {
          _appendSemanticStrings(patch, output);
        }
        return;
      }

      if (patchValue is String &&
          (operation == 'append' ||
              (operation == 'replace' &&
                  path is String &&
                  path.startsWith('/message/content/')))) {
        _writeNormalizedSemanticFragment(patchValue, output);
        return;
      }

      const contentKeys = <String>{
        'parts',
        'text',
        'delta',
        'content',
      };
      var contentFieldFound = false;
      for (final entry in value.entries) {
        if (entry.key is String &&
            contentKeys.contains(entry.key as String)) {
          contentFieldFound = true;
          _appendSemanticStrings(entry.value, output);
        }
      }
      if (contentFieldFound) return;

      for (final nested in value.values) {
        _appendSemanticStrings(nested, output);
      }
      return;
    }

    if (value is List) {
      for (final nested in value) {
        _appendSemanticStrings(nested, output);
      }
    }
  }

  static void _writeNormalizedSemanticFragment(
    String value,
    StringBuffer output,
  ) {
    var normalized = value;
    for (var pass = 0; pass < 4; pass++) {
      final next = normalized.replaceAll(r'\"', '"');
      if (next == normalized) break;
      normalized = next;
    }
    output.write(normalized);
  }

  /// Emits content-free shape metadata for assistant-owned constants.
  /// Never logs constant values, object keys, or provider response text.
  static Map<String, Object> _summarizeSemanticConstantsPayload(
    dynamic value,
  ) {
    var visitedNodes = 0;
    var stringCount = 0;
    var semanticMarkerStringCount = 0;
    var jsonDecodeSuccessCount = 0;
    var encodedExtractorSuccessCount = 0;
    var maxStringLength = 0;
    var stringsWithLiteralObjectStart = 0;
    var stringsWithUnicodeObjectStart = 0;
    var stringsWithEscapedQuotes = 0;

    void visit(dynamic node, [int depth = 0]) {
      if (depth > 12 || visitedNodes >= 256) return;
      visitedNodes++;
      if (node is String) {
        stringCount++;
        if (node.length > maxStringLength) maxStringLength = node.length;
        if (node.contains('{')) stringsWithLiteralObjectStart++;
        if (node.contains(r'\\u007B') || node.contains(r'\u007B')) {
          stringsWithUnicodeObjectStart++;
        }
        if (node.contains(r'\\"') || node.contains(r'\"')) {
          stringsWithEscapedQuotes++;
        }
        if (node.contains('intent_class') && node.contains('operations')) {
          semanticMarkerStringCount++;
          try {
            jsonDecode(node);
            jsonDecodeSuccessCount++;
          } catch (_) {}
          if (_extractSemanticJsonFromEncodedText(node) != null) {
            encodedExtractorSuccessCount++;
          }
        }
      } else if (node is Map) {
        for (final nested in node.values) {
          visit(nested, depth + 1);
        }
      } else if (node is List) {
        for (final nested in node) {
          visit(nested, depth + 1);
        }
      }
    }

    visit(value);
    return {
      'visited_nodes': visitedNodes,
      'string_count': stringCount,
      'semantic_marker_string_count': semanticMarkerStringCount,
      'json_decode_success_count': jsonDecodeSuccessCount,
      'encoded_extractor_success_count': encodedExtractorSuccessCount,
      'max_string_length': maxStringLength,
      'strings_with_literal_object_start': stringsWithLiteralObjectStart,
      'strings_with_unicode_object_start': stringsWithUnicodeObjectStart,
      'strings_with_escaped_quotes': stringsWithEscapedQuotes,
    };
  }

  /// Searches encoded string values inside an already trusted payload.
  ///
  /// This deliberately does not establish trust itself. Its production caller
  /// is restricted to assistant-owned model_dil_v2/constants patches.
  static String? _findSemanticJsonInEncodedValues(
    dynamic value, {
    int depth = 0,
  }) {
    if (depth > 12) return null;

    if (value is String) {
      return _extractSemanticJsonFromEncodedText(value);
    }
    if (value is Map) {
      for (final nested in value.values) {
        final candidate = _findSemanticJsonInEncodedValues(
          nested,
          depth: depth + 1,
        );
        if (candidate != null) return candidate;
      }
      return null;
    }
    if (value is List) {
      for (final nested in value) {
        final candidate = _findSemanticJsonInEncodedValues(
          nested,
          depth: depth + 1,
        );
        if (candidate != null) return candidate;
      }
    }
    return null;
  }

  /// Finds an explicit semantic object inside an already trusted payload.
  ///
  /// Callers processing role-bearing SSE envelopes must first establish that
  /// the payload belongs to the assistant response; this helper itself does
  /// not infer message ownership.
  static String? _findSemanticJson(dynamic value, {int depth = 0}) {
    if (depth > 12) return null;

    if (value is Map) {
      if (value.containsKey('intent_class') &&
          value.containsKey('operations') &&
          !_isSemanticTemplateCandidate(value)) {
        return jsonEncode(value);
      }
      for (final nested in value.values) {
        final candidate = _findSemanticJson(nested, depth: depth + 1);
        if (candidate != null) return candidate;
      }
      return null;
    }

    if (value is List) {
      for (final nested in value) {
        final candidate = _findSemanticJson(nested, depth: depth + 1);
        if (candidate != null) return candidate;
      }
      return null;
    }

    if (value is String && value.trim().startsWith('{')) {
      try {
        final decoded = jsonDecode(value);
        if (decoded is Map || decoded is List) {
          return _findSemanticJson(decoded, depth: depth + 1);
        }
      } catch (_) {
        // Not a standalone JSON value.
      }
    }
    return null;
  }

  static bool _isSemanticTemplateCandidate(dynamic value) {
    if (value is! Map) return false;

    final intentClass = value['intent_class'];
    final language = value['language'];
    final confidence = value['confidence'];
    final evidence = value['evidence'];
    final goal = value['goal'];
    final operations = value['operations'];

    final evidenceIsTemplate = evidence is List &&
        evidence.length == 1 &&
        evidence.first == 'short factual evidence for the classification';
    final operationsIsTemplate = operations is List &&
        operations.length == 1 &&
        operations.first is Map &&
        (operations.first as Map)['kind'] == 'canonical operation kind';

    return intentClass == 'PROJECT | TASK | CHAT | QUESTION | AMBIGUOUS' &&
        language == 'language tag or unknown' &&
        confidence == 0.0 &&
        evidenceIsTemplate &&
        goal == 'canonical goal or empty' &&
        operationsIsTemplate;
  }

  static String? _extractSemanticJsonFromEncodedText(String text) {
    // The provider may expose the semantic object as a JSON string nested
    // inside one or more JSON/SSE serialization layers. Try each bounded
    // decoding/normalization variant, accepting only a parsed semantic object.
    final pending = <String>[text];
    final visited = <String>{};
    final slash = String.fromCharCode(92);
    var attempts = 0;

    while (pending.isNotEmpty && attempts < 32) {
      final candidateText = pending.removeAt(0);
      if (!visited.add(candidateText)) continue;
      attempts++;

      final direct = _extractSemanticJsonObjectFromText(candidateText);
      if (direct != null) return direct;

      try {
        final decoded = jsonDecode(candidateText);
        if (decoded is Map || decoded is List) {
          final nested = _findSemanticJson(decoded);
          if (nested != null) return nested;
        } else if (decoded is String && decoded != candidateText) {
          pending.add(decoded);
        }
      } catch (_) {}

      // Try one serialization layer at a time. These variants are only
      // accepted after the extracted substring passes jsonDecode and the
      // semantic-key checks in _extractSemanticJsonObjectFromText.
      final variants = <String>[
        // Collapse any number of serialization escapes in one step. The
        // previous single-layer substitutions could expand into a broad
        // search tree and exhaust the 32-candidate budget before reaching
        // the normalized semantic object.
        candidateText.replaceAll(RegExp(r'\\+"'), '"'),
        candidateText
            .replaceAll(RegExp(r'\\+u0022'), '"')
            .replaceAll(RegExp(r'\\+u007B'), '{')
            .replaceAll(RegExp(r'\\+u007D'), '}'),
        candidateText.replaceAll('$slash"', '"'),
        candidateText.replaceAll('$slash$slash', slash),
        candidateText.replaceAll(r'\u0022', '"'),
        candidateText
            .replaceAll(r'\u007B', '{')
            .replaceAll(r'\u007D', '}'),
      ];
      for (final variant in variants) {
        if (variant != candidateText && !visited.contains(variant)) {
          pending.add(variant);
        }
      }
    }

    return null;
  }

  static String? _extractSemanticJsonObjectFromText(String text) {
    if (!text.contains('intent_class') || !text.contains('operations')) {
      return null;
    }

    for (var start = text.indexOf('{');
        start >= 0;
        start = text.indexOf('{', start + 1)) {
      var depth = 0;
      var inString = false;
      var escaped = false;

      for (var index = start; index < text.length; index++) {
        final character = String.fromCharCode(text.codeUnitAt(index));

        if (inString) {
          if (escaped) {
            escaped = false;
          } else if (character == r'\') {
            escaped = true;
          } else if (character == '"') {
            inString = false;
          }
          continue;
        }

        if (character == '"') {
          inString = true;
          continue;
        }
        if (character == '{') {
          depth += 1;
        } else if (character == '}') {
          depth -= 1;
          if (depth == 0) {
            final candidate = text.substring(start, index + 1).trim();
            try {
              final decoded = jsonDecode(candidate);
              if (decoded is Map &&
                  decoded.containsKey('intent_class') &&
                  decoded.containsKey('operations') &&
                  !_isSemanticTemplateCandidate(decoded)) {
                return candidate;
              }
            } catch (_) {}
            break;
          }
        }
      }
    }
    return null;
  }

  static String? _extractChatGPTJsonFromBodyText(String bodyText) {
    if (bodyText.isEmpty) return null;

    const startMarker = '{';
    const languageMarker = 'language';
    const completionMarker = 'Response complete';
    final languageIndex = bodyText.lastIndexOf(languageMarker);
    if (languageIndex < 0) return null;

    final startIndex = bodyText.lastIndexOf(startMarker, languageIndex);
    if (startIndex < 0) return null;

    final completionIndex = bodyText.indexOf(completionMarker, languageIndex);
    final searchEnd = completionIndex >= 0 ? completionIndex : bodyText.length;
    if (startIndex >= searchEnd) return null;

    final source = bodyText.substring(startIndex, searchEnd);
    final endIndex = source.lastIndexOf('}');
    if (endIndex < 0) return null;

    final candidates = <String>[
      source.substring(0, endIndex + 1).trim(),
    ];
    final normalized = candidates.first.replaceAll(r'\\"', '"');
    if (normalized != candidates.first) {
      candidates.add(normalized);
    }

    for (final candidate in candidates) {
      try {
        final decoded = jsonDecode(candidate);
        if (decoded is Map<String, dynamic> &&
            !_isSemanticTemplateCandidate(decoded)) {
          return candidate;
        }
      } catch (_) {
        // The visible page may contain partial streaming JSON; keep polling.
      }
    }
    return null;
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
    }  }
  if (messages.length === 0) {
    return JSON.stringify({found: false, count: 0, text: ""});
  }
  const visibleMessages = messages.filter((element) => {    const rect = element.getBoundingClientRect();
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
          debugPrint('CHATGPT RESPONSE FOUND: ${text.trim().length}');          return text.trim();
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
        final value = decoded['text'];        if (value is String && value.trim().isNotEmpty) {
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

class _ChatGPTSemanticObservation {
  final String? response;
  final bool captured;
  final bool streamComplete;
  final String? failureReason;

  const _ChatGPTSemanticObservation({
    this.response,
    this.captured = false,
    this.streamComplete = false,
    this.failureReason,
  });
}

class _ProviderResponseSnapshot {
  final String? response;
  final int? messageCount;
  final String? extractionMode;
  final String? bodyText;
  final int? shadowRootCount;
  final int? sameOriginIframeCount;
  final int? searchedRootCount;
  final int? searchedIframeCount;
  final String? responseProbe;
  final String? responseTopologyDiagnostics;
  final String? responseRenderDiagnostics;

  const _ProviderResponseSnapshot({
    this.response,
    this.messageCount,
    this.extractionMode,
    this.bodyText,
    this.shadowRootCount,
    this.sameOriginIframeCount,
    this.searchedRootCount,
    this.searchedIframeCount,
    this.responseProbe,
    this.responseTopologyDiagnostics,
    this.responseRenderDiagnostics,
  });
}

class _ObservationResult {
  final String? response;
  final String? reason;

  const _ObservationResult({this.response, this.reason});
}
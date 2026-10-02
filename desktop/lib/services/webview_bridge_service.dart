import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

import 'event_client.dart';
import 'web_interaction_extractor_service.dart';

class WebViewBridgeService {
  static final Map<String, WebViewController> _controllers = {};
  static final Map<String, Map<String, dynamic>> _providerConfigurations = {};
  static final Set<String> _activeRequests = {};
  static final Set<String> _cancelledRequests = {};
  static final Map<String, String> _calibrationSessions = {};

  static const Duration javascriptTimeout = Duration(seconds: 10);
  static const Duration responseTimeout = Duration(seconds: 60);
  static const Duration responsePollInterval = Duration(seconds: 1);
  static const int requiredStableSamples = 3;

  static void register(String provider, WebViewController controller) {
    _controllers[provider] = controller;
  }

  static void registerProviderMetadata(
    String provider,
    Map<String, dynamic>? configuration,
  ) {
    if (provider.trim().isEmpty) return;
    if (configuration == null) {
      _providerConfigurations.remove(provider);
      return;
    }
    _providerConfigurations[provider] =
        Map<String, dynamic>.from(configuration);
  }


  static void unregister(String provider) {
    final sessionId = _calibrationSessions.remove(provider);
    final controller = _controllers[provider];
    if (sessionId != null && controller != null) {
      WebInteractionExtractorService.stop(controller, sessionId);
    }
    _controllers.remove(provider);
    _providerConfigurations.remove(provider);
  }

  static bool isInteractionCalibrated(String provider) {
    final interaction = _providerConfigurations[provider]?['web_interaction'];
    if (interaction is! Map) return false;
    return interaction['version'] == 2 &&
        interaction['discovery'] == 'extractor_behavioral' &&
        interaction['input_selectors'] is List &&
        interaction['input_selectors'].isNotEmpty &&
        interaction['response_selectors'] is List &&
        interaction['response_selectors'].isNotEmpty &&
        interaction['submit_action'] is String;
  }

  static Future<bool> startInteractionCalibration(String provider) async {
    final controller = _controllers[provider];
    if (controller == null) return false;

    final existing = _calibrationSessions[provider];
    if (existing != null) return true;

    final sessionId =
        '${provider.hashCode}_${DateTime.now().microsecondsSinceEpoch}';
    _calibrationSessions[provider] = sessionId;
    try {
      await WebInteractionExtractorService.start(controller, sessionId);
      return true;
    } catch (error) {
      _calibrationSessions.remove(provider);
      debugPrint('WEB INTERACTION CALIBRATION START ERROR: $error');
      return false;
    }
  }

  static Future<Map<String, dynamic>?> readInteractionCalibration(
    String provider,
  ) async {
    final controller = _controllers[provider];
    final sessionId = _calibrationSessions[provider];
    if (controller == null || sessionId == null) return null;

    final profile = await WebInteractionExtractorService.read(
      controller,
      sessionId,
    );
    if (profile != null) {
      await WebInteractionExtractorService.stop(controller, sessionId);
      _calibrationSessions.remove(provider);
      registerProviderMetadata(provider, {
        ...?_providerConfigurations[provider],
        'web_interaction': profile,
      });
      return profile;
    }
    return null;
  }

  static Future<Map<String, dynamic>?> interactionCalibrationState(
    String provider,
  ) async {
    final controller = _controllers[provider];
    final sessionId = _calibrationSessions[provider];
    if (controller == null || sessionId == null) return null;
    return WebInteractionExtractorService.readState(controller, sessionId);
  }

  static Future<void> stopInteractionCalibration(String provider) async {
    final controller = _controllers[provider];
    final sessionId = _calibrationSessions.remove(provider);
    if (controller != null && sessionId != null) {
      await WebInteractionExtractorService.stop(controller, sessionId);
    }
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

    if (!isInteractionCalibrated(provider)) {
      return _failure(provider, requestId, 'interaction_not_calibrated');
    }

    _startRequest(requestId);

    try {
      if (_isCancelled(requestId)) {
        return _failure(provider, requestId, 'cancelled');
      }

      Object? result;
      try {
        result = await _runSubmitScriptWithComposerRetry(
          provider,
          controller,
          prompt,
          requestId,
        );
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
      final diagnostics = decodedSubmitResult['diagnostics'];
      if (diagnostics is List) {
        debugPrint('SUBMIT DIAGNOSTICS: ${jsonEncode(diagnostics)}');
      }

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
  static const Duration composerDiscoveryRetryDelay = Duration(milliseconds: 500);
  static const int composerDiscoveryMaxAttempts = 6;

  static Future<Object?> _runSubmitScriptWithComposerRetry(
    String provider,
    WebViewController controller,
    String prompt,
    String requestId,
  ) async {
    Object? result;
    for (var attempt = 1; attempt <= composerDiscoveryMaxAttempts; attempt++) {
      result = await controller
          .runJavaScriptReturningResult(
            _buildSubmitScript(
              prompt,
              requestId,
              _providerConfigurations[provider]?['web_interaction'],
            ),
          )
          .timeout(javascriptTimeout);

      if (result.toString() != 'NO_INPUT' ||
          attempt == composerDiscoveryMaxAttempts) {
        return result;
      }

      debugPrint(
        'COMPOSER DISCOVERY RETRY: $attempt/$composerDiscoveryMaxAttempts',
      );
      await Future.delayed(composerDiscoveryRetryDelay);
    }
    return result;
  }

  static String _buildSubmitScript(
    String prompt,
    String requestId,
    dynamic webInteractionConfiguration,
  ) {
    final encodedPrompt = jsonEncode(prompt);
    final encodedRequestId = jsonEncode(requestId);
    final encodedInteraction = jsonEncode(
      webInteractionConfiguration is Map
          ? Map<String, dynamic>.from(webInteractionConfiguration)
          : null,
    );

    return '''
(() => {
  const text = $encodedPrompt;
  const requestId = $encodedRequestId;
  const storageKey = "__myagentSubmitResult_" + requestId;
  const baselineKey = "__myagentResponseBaseline_" + requestId;

  const record = (strategy, error, confidence) => {
    const result = {
      submitted: strategy !== null,
      strategy,
      confidence: confidence || null,
      error: error || null,
      diagnostics: submitDiagnostics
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

  const visibleText = () => {
    const clone = document.body.cloneNode(true);
    clone.querySelectorAll(
      'textarea,input,[contenteditable]:not([contenteditable="false"]),button,[role="button"],nav,header,footer'
    ).forEach((element) => element.remove());
    return (clone.innerText || clone.textContent || "").trim();
  };

  try {
    sessionStorage.setItem(baselineKey, visibleText());
  } catch (_) {}

  const submitDiagnostics = [];

  const addDiagnostic = (kind, details = {}) => {
    submitDiagnostics.push({kind, ...details});
  };

  const dispatchStrategy = (strategy, action, confidence) => {
    record(strategy, null, confidence);
    try {
      action();
      return true;
    } catch (error) {
      record(null, "dispatch_failed", null);
      return false;
    }
  };

  const isVisible = (element) => {
    if (!element) return false;

    const rect = element.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return false;

    const style = getComputedStyle(element);
    return style.display !== "none" &&
        style.visibility !== "hidden" &&
        style.pointerEvents !== "none";
  };

  const isUsable = (element) => {
    if (!isVisible(element)) return false;
    if (element.disabled) return false;
    if (element.getAttribute("aria-disabled") === "true") return false;
    return true;
  };

  const attributeText = (element) => {
    const values = [
      element.getAttribute("aria-label"),
      element.getAttribute("title"),
      element.getAttribute("name"),
      element.getAttribute("data-testid"),
      element.getAttribute("data-test"),
      element.getAttribute("data-action"),
      element.getAttribute("data-state"),
      element.getAttribute("data-tooltip"),
      element.getAttribute("data-icon"),
      element.getAttribute("value")
    ];

    try {
      values.push(...[...element.querySelectorAll("[aria-label],[data-icon]")]
          .map((child) =>
            child.getAttribute("aria-label") ||
            child.getAttribute("data-icon") ||
            ""
          ));
    } catch (_) {}

    return values.filter(Boolean).join(" ").trim().toLowerCase();
  };

  const textContent = (element) =>
      (element.textContent || "").trim().toLowerCase();

  const semanticScore = (element) => {
    const metadata = attributeText(element);
    const text = textContent(element);
    if (/\\b(send|submit|send\\s+message|submit\\s+message)\\b/.test(metadata)) {
      return 35;
    }
    if (
      text === "send" ||
      text === "submit" ||
      text === "send message" ||
      text === "submit message"
    ) {
      return 35;
    }
    return 0;
  };

  const interaction = $encodedInteraction;
  const hasConfiguredInteraction =
      interaction &&
      Array.isArray(interaction.input_selectors) &&
      interaction.input_selectors.length > 0;

  const configuredElements = (selectors) => {
    const elements = [];
    for (const selector of selectors || []) {
      try {
        document.querySelectorAll(selector).forEach((element) => {
          if (!elements.includes(element)) elements.push(element);
        });
      } catch (_) {}
    }
    return elements.filter(isUsable);
  };

  const configuredInputSelectors = hasConfiguredInteraction
      ? interaction.input_selectors
      : [];

  const inputCandidates = [
    ...document.querySelectorAll("textarea"),
    ...document.querySelectorAll('input[type="text"]'),
    ...document.querySelectorAll('[contenteditable]:not([contenteditable="false"])')
  ];

  let input = null;

  if (configuredInputSelectors.length > 0) {
    input = configuredElements(configuredInputSelectors)[0] || null;
    if (!input) {
      addDiagnostic("configured-input-not-found", {
        selectors: configuredInputSelectors
      });
      record(null, "configured_input_not_found", null);
      return "NO_INPUT";
    }
  } else {
    input = inputCandidates
        .filter(isUsable)
        .sort((a, b) => {
          const ar = a.getBoundingClientRect();
          const br = b.getBoundingClientRect();
          return (br.width * br.height) - (ar.width * ar.height);
        })[0];
  }

  if (!input) return "NO_INPUT";

  const composerForm = input.closest("form");
  const controlsBefore = new Map();

  const allControls = [
    ...document.querySelectorAll("button,[role='button'],input[type='button'],input[type='submit']")
  ];

  allControls.forEach((element, index) => {
    if (!isVisible(element)) return;
    controlsBefore.set(element, {
      index,
      disabled: !!element.disabled ||
          element.getAttribute("aria-disabled") === "true",
      metadata: attributeText(element)
    });
  });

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
  } else if (input.isContentEditable) {
    input.textContent = text;
  } else {
    const descriptor = Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype,
      "value"
    );
    if (descriptor && descriptor.set) {
      descriptor.set.call(input, text);
    } else {
      input.value = text;
    }
  }

  input.dispatchEvent(new InputEvent("input", {
    bubbles: true,
    inputType: "insertText",
    data: text
  }));
  input.dispatchEvent(new Event("change", { bubbles: true }));

  setTimeout(() => {
    const form = input.closest("form") || composerForm;

    const currentControls = [
      ...document.querySelectorAll("button,[role='button'],input[type='button'],input[type='submit']")
    ].filter(isUsable);

    if (hasConfiguredInteraction) {
      const submitAction = interaction.submit_action || "click";

      if (submitAction === "enter") {
        if (dispatchStrategy(
          "configured-enter-key",
          () => {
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
          },
          "high",
        )) {
          return;
        }
        record(null, "configured_enter_failed", null);
        return;
      }

      const submitSelectors = Array.isArray(interaction.submit_selectors)
          ? interaction.submit_selectors
          : [];
      const configuredSubmit = configuredElements(submitSelectors)[0] || null;

      addDiagnostic("configured-submit-summary", {
        selectors: submitSelectors,
        found: configuredSubmit != null
      });

      if (!configuredSubmit) {
        record(null, "configured_submit_not_found", null);
        return;
      }

      if (dispatchStrategy(
        "configured-submit-selector",
        () => configuredSubmit.click(),
        "high",
      )) {
        return;
      }
      record(null, "configured_submit_failed", null);
      return;
    }

    const formSubmitControls = form
        ? currentControls.filter((element) =>
            element.closest("form") === form &&
            element.getAttribute("type") === "submit"
          )
        : [];

    const submitControls = currentControls.filter((element) =>
      element.getAttribute("type") === "submit"
    );

    const nativeSubmit = (formSubmitControls.length > 0
            ? formSubmitControls
            : submitControls)
        .find(isUsable);

    addDiagnostic("native-submit-candidates", {
      count: formSubmitControls.length > 0
          ? formSubmitControls.length
          : submitControls.length
    });

    if (nativeSubmit) {
      if (dispatchStrategy(
        "button[type=submit]",
        () => nativeSubmit.click(),
        "high",
      )) {
        return;
      }
    }

    const inputRect = input.getBoundingClientRect();
    const inputCenterY = inputRect.top + inputRect.height / 2;

    const discoveredCandidates = currentControls
        .map((element) => {
          const before = controlsBefore.get(element);
          const rect = element.getBoundingClientRect();
          const centerY = rect.top + rect.height / 2;
          const sameForm = form && element.closest("form") === form;
          const horizontalDistance = Math.abs(
            rect.left - inputRect.right,
          );
          const verticalDistance = Math.abs(centerY - inputCenterY);
          const nearby = horizontalDistance <= 320 &&
              verticalDistance <= Math.max(inputRect.height * 1.5, 64);

          if (!sameForm && !nearby) return null;

          const enabledNow =
              !element.disabled &&
              element.getAttribute("aria-disabled") !== "true";
          const transitionedToEnabled = before &&
              before.disabled &&
              enabledNow;

          let score = 0;
          if (sameForm) score += 35;
          if (nearby) score += 25;
          if (transitionedToEnabled) score += 30;
          if (element.getAttribute("type") === "submit") score += 20;
          score += semanticScore(element);

          const hasActionableShape =
              element.tagName === "BUTTON" ||
              element.getAttribute("role") === "button" ||
              element.getAttribute("type") === "button" ||
              element.getAttribute("type") === "submit";

          if (!hasActionableShape) {
            addDiagnostic("candidate-rejected", {
              tag: element.tagName,
              type: element.getAttribute("type") || null,
              role: element.getAttribute("role") || null,
              sameForm: !!sameForm,
              nearby,
              transitionedToEnabled: !!transitionedToEnabled,
              semanticScore: semanticScore(element),
              reason: "non-actionable-shape"
            });
            return null;
          }

          const candidate = {
            tag: element.tagName,
            type: element.getAttribute("type") || null,
            role: element.getAttribute("role") || null,
            sameForm: !!sameForm,
            nearby,
            transitionedToEnabled: !!transitionedToEnabled,
            semanticScore: semanticScore(element),
            score
          };

          addDiagnostic(
            score >= 60 ? "candidate-eligible" : "candidate-rejected",
            {
              ...candidate,
              ...(score >= 60 ? {} : {reason: "score-below-threshold"})
            }
          );

          return {element, score};
        })
        .filter(Boolean)
        .sort((a, b) => b.score - a.score);

    addDiagnostic("discovered-submit-summary", {
      count: discoveredCandidates.length,
      topScore: discoveredCandidates.length > 0
          ? discoveredCandidates[0].score
          : null
    });

    if (discoveredCandidates.length > 0 &&
        discoveredCandidates[0].score >= 60) {
      const confidence =
          discoveredCandidates[0].score >= 85 ? "high" : "medium";
      if (dispatchStrategy(
        "discovered-submit-control",
        () => discoveredCandidates[0].element.click(),
        confidence,
      )) {
        return;
      }
    }

    const enabledAfterTyping = currentControls
        .map((element) => {
          const before = controlsBefore.get(element);
          if (!before) return null;
          const enabledNow =
              !element.disabled &&
              element.getAttribute("aria-disabled") !== "true";
          if (!before.disabled || !enabledNow) return null;

          const rect = element.getBoundingClientRect();
          const inputRect = input.getBoundingClientRect();
          const centerY = rect.top + rect.height / 2;
          const inputCenterY = inputRect.top + inputRect.height / 2;
          const horizontalDistance = Math.abs(rect.left - inputRect.right);
          const verticalDistance = Math.abs(centerY - inputCenterY);

          if (horizontalDistance > 320 ||
              verticalDistance > Math.max(inputRect.height * 1.5, 64)) {
            return null;
          }

          let score = 0;
          if (element.closest("form") === form && form) score += 30;
          if (element.querySelector("svg")) score += 10;
          if (!textContent(element)) score += 10;
          score += Math.max(0, 30 - horizontalDistance / 10);
          return {element, score};
        })
        .filter(Boolean)
        .sort((a, b) => b.score - a.score);

    addDiagnostic("enabled-after-input-summary", {
      count: enabledAfterTyping.length,
      topScore: enabledAfterTyping.length > 0
          ? enabledAfterTyping[0].score
          : null
    });

    if (enabledAfterTyping.length > 0 &&
        enabledAfterTyping[0].score >= 45) {
      if (dispatchStrategy(
        "enabled-after-input",
        () => enabledAfterTyping[0].element.click(),
        "high",
      )) {
        return;
      }
    }

    const isMultiline =
        input.getAttribute("aria-multiline") === "true" ||
        input.tagName === "TEXTAREA" ||
        input.isContentEditable;

    addDiagnostic("fallback", {
      formAvailable: !!form,
      multiline: isMultiline
    });

    if (form && !isMultiline) {
      if (dispatchStrategy(
        "form-submit",
        () => form.requestSubmit ? form.requestSubmit() : form.submit(),
        "medium",
      )) {
        return;
      }
    }

    input.focus();
    const eventInit = {
      bubbles: true,
      cancelable: true,
      key: "Enter",
      code: "Enter",
      keyCode: 13,
      which: 13
    };

    if (dispatchStrategy(
      "enter-key",
      () => {
        input.dispatchEvent(new KeyboardEvent("keydown", eventInit));
        input.dispatchEvent(new KeyboardEvent("keypress", eventInit));
        input.dispatchEvent(new KeyboardEvent("keyup", eventInit));
      },
      "medium",
    )) {
      return;
    }

    addDiagnostic("submit-failed", {reason: "no-safe-submit-action"});
    record(null, "no_safe_submit_action", null);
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
    String requestId, {
    Map<String, dynamic>? webInteractionConfiguration,
  }) {
    return _buildSubmitScript(
      prompt,
      requestId,
      webInteractionConfiguration,
    );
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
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
  // Bounded tombstones close the race where cancellation arrives before
  // /send activates the request. Request IDs are unique per outer request.
  static final Set<String> _pendingCancellationRequests = {};
  // A semantic-admission turn is internal routing metadata, not user-facing context.
  static final Set<String> _chatGPTNeedsFreshConversationRequests = {};

  static const Duration javascriptTimeout = Duration(seconds: 10);
  static const Duration responseTimeout = Duration(seconds: 60);
  static const Duration responsePollInterval = Duration(milliseconds: 250);
  static const int requiredStableSamples = 3;
  // Keep WebKit-to-Dart return values bounded. WKWebView can reject large
  // evaluateJavaScript results before Dart gets a value to decode.
  @visibleForTesting
  static const int maxPendingCancellationRequests = 256;
  @visibleForTesting
  static const int chatGPTNetworkPayloadLimit = 64 * 1024;
  @visibleForTesting
  static const int chatGPTNetworkPayloadChunkSize = 12 * 1024;
  @visibleForTesting
  static const int chatGPTSseCaptureByteLimit = 4 * 1024 * 1024;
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

  static Future<bool> _startFreshChatGPTConversation(
    WebViewController controller,
  ) async {
    try {
      // Clicking New Chat is not proof that ChatGPT left the previous
      // conversation. Verify the active conversation and visible turns.
      final result = await controller.runJavaScriptReturningResult(r''' 
(() => {
  const conversationId = () => {
    const parts = location.pathname.split('/c/');
    return parts.length > 1 ? parts[1].split('/')[0] || null : null;
  };
  const messageCount = () => document.querySelectorAll(
    'main [data-message-author-role="user"], main [data-message-author-role="assistant"]'
  ).length;
  const before = {
    conversation_id: conversationId(),
    message_count: messageCount()
  };
  const selectors = [
    'button[data-testid="create-new-chat-button"]',
    'a[data-testid="create-new-chat-button"]',
    'button[aria-label="New chat"]',
    'button[aria-label*="New chat" i]',
    'a[aria-label="New chat"]',
    'a[aria-label*="New chat" i]'
  ];
  for (const selector of selectors) {
    const target = Array.from(document.querySelectorAll(selector)).find((el) => {
      const rect = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      return rect.width > 0 && rect.height > 0 &&
        style.visibility !== 'hidden' && style.display !== 'none' &&
        el.getAttribute('aria-disabled') !== 'true';
    });
    if (target) {
      target.click();
      return JSON.stringify({...before, clicked: true, selector});
    }
  }
  return JSON.stringify({...before, clicked: false});
})();
''');
      final before = _decodeJavaScriptResult(result);
      if (before is! Map || before['clicked'] != true) {
        debugPrint('BRIDGE FRESH_CHAT_RESET_NOT_CONFIRMED reason=new_chat_control_missing');
        return false;
      }

      Map? after;
      for (var attempt = 0; attempt < 5; attempt++) {
        await Future<void>.delayed(const Duration(milliseconds: 300));
        final state = await controller.runJavaScriptReturningResult(r''' 
(() => {
  const parts = location.pathname.split('/c/');
  const conversationId = parts.length > 1 ? parts[1].split('/')[0] || null : null;
  return JSON.stringify({
    conversation_id: conversationId,
    message_count: document.querySelectorAll(
      'main [data-message-author-role="user"], main [data-message-author-role="assistant"]'
    ).length,
    composer: Boolean(document.querySelector('#prompt-textarea, [data-testid="prompt-textarea"], [contenteditable="true"][role="textbox"]'))
  });
})();
''');
        final decodedState = _decodeJavaScriptResult(state);
        if (decodedState is Map) {
          final current = decodedState;
          after = current;
          if (shouldAcceptChatGPTFreshConversationReset(
            previousConversationId: before['conversation_id'] as String?,
            currentConversationId: current['conversation_id'] as String?,
            previousMessageCount: (before['message_count'] as num?)?.toInt() ?? 0,
            currentMessageCount: (current['message_count'] as num?)?.toInt() ?? 0,
            composerVisible: current['composer'] == true,
          )) {
            debugPrint(
              'BRIDGE FRESH_CHAT_RESET_CONFIRMED '
              'conversation_changed=${before['conversation_id'] != current['conversation_id']} '
              'messages_before=${before['message_count']} '
              'messages_after=${current['message_count']} attempt=${attempt + 1}',
            );
            return true;
          }
        }
      }
      debugPrint(
        'BRIDGE FRESH_CHAT_RESET_NOT_CONFIRMED '
        'conversation_changed=${before['conversation_id'] != after?['conversation_id']} '
        'messages_before=${before['message_count']} '
        'messages_after=${after?['message_count']} '
        'composer_visible=${after?['composer'] == true}',
      );
      return false;
    } catch (error) {
      debugPrint('BRIDGE FRESH_CHAT_RESET_ERROR type=' + error.runtimeType.toString());
      return false;
    }
  }

  @visibleForTesting
  static bool shouldAcceptChatGPTFreshConversationReset({
    required String? previousConversationId,
    required String? currentConversationId,
    required int previousMessageCount,
    required int currentMessageCount,
    required bool composerVisible,
  }) {
    if (!composerVisible || currentMessageCount != 0) return false;
    if (previousConversationId != null && previousConversationId.isNotEmpty) {
      return currentConversationId != previousConversationId;
    }
    if (previousMessageCount > 0) return currentMessageCount < previousMessageCount;
    return true;
  }

  static Future<Map<String, dynamic>> send(
    String provider,
    String prompt,
    String requestId, {
    String interactionKind = 'execution',
  }) async {
    if (!isSupportedInteractionKind(interactionKind)) {
      debugPrint(
        'SEND FAILED: unsupported interaction kind '
        'provider=$provider kind=$interactionKind',
      );
      return _failure(provider, requestId, 'unsupported_interaction_kind');
    }

    // Consume a bounded cancellation accepted before /send reached this
    // service. This check is synchronous and precedes controller lookup,
    // activation, and all awaits, so cancelled work cannot be submitted.
    if (_pendingCancellationRequests.remove(requestId) || _isCancelled(requestId)) {
      return _failure(provider, requestId, 'cancelled');
    }

    final controller = _controllers[provider];

    if (controller == null) {
      debugPrint('SEND FAILED: controller not found for $provider');
      return _failure(provider, requestId, 'controller_not_found');
    }

    _startRequest(requestId);
    try {
      if (shouldStartFreshChatGPTConversationBeforeSemanticAdmission(
      provider,
      interactionKind,
    )) {
      // Stage A must not inherit prior user conversation state, custom GPT
      // mode, or a previous artifact/code response. Stage B is separately
      // reset below so the internal semantic envelope is not user-visible.
      final reset = await _startFreshChatGPTConversation(controller);
      if (!reset) {
        debugPrint(
          'BRIDGE FRESH_CHAT_REQUIRED provider=$provider request=$requestId '
          'stage=semantic_admission',
        );
        return _failure(provider, requestId, 'fresh_conversation_unavailable');
      }
      _chatGPTNeedsFreshConversationRequests.add('$provider:$requestId');
      debugPrint(
        'BRIDGE FRESH_CHAT_RESET provider=$provider request=$requestId '
        'stage=semantic_admission',
      );
    }
    // Correlate the request at the WebView boundary without logging user text.
    debugPrint(
      'BRIDGE REQUEST SUBMIT provider=$provider request=$requestId '
      'kind=$interactionKind prompt_chars=${prompt.length}',
    );

      // Do not let the internal classification turn contaminate any second-stage
      // interaction (response-only, task semantic resolution, or project planning).
      if (shouldStartFreshChatGPTConversationAfterClassification(
        provider,
        interactionKind,
        _chatGPTNeedsFreshConversationRequests.contains('$provider:$requestId'),
      )) {
        final reset = await _startFreshChatGPTConversation(controller);
        if (!reset) {
          debugPrint('BRIDGE FRESH_CHAT_REQUIRED provider=$provider request=$requestId');
          return _failure(provider, requestId, 'fresh_conversation_unavailable');
        }
        _chatGPTNeedsFreshConversationRequests.remove('$provider:$requestId');
      }

      // Snapshot acquisition belongs to the request lifecycle. Keep it inside
      // try/finally so a WebView/JavaScript failure cannot leak active state.
      final initialSnapshot = await _readProviderResponseSnapshot(controller, provider);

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
  if (window.__myagentNetworkRequestProbe) {
    window.__myagentNetworkRequestProbe.capture_generation =
        Number(window.__myagentNetworkRequestProbe.capture_generation || 0) + 1;
    window.__myagentNetworkRequestProbe.semantic_sse = '';
    window.__myagentNetworkRequestProbe.semantic_sse_at = 0;
    window.__myagentNetworkRequestProbe.latest_sse = '';
    window.__myagentNetworkRequestProbe.latest_sse_at = 0;
    window.__myagentNetworkRequestProbe.latest_sse_complete = false;
    window.__myagentNetworkRequestProbe.latest_sse_complete_at = 0;
    window.__myagentNetworkRequestProbe.semantic_sse_complete = false;
    window.__myagentNetworkRequestProbe.semantic_sse_complete_at = 0;
    window.__myagentNetworkRequestProbe.latest_sse_capture_limit_reached = false;
    window.__myagentNetworkRequestProbe.semantic_sse_capture_limit_reached = false;
  }
  const isGemini = location.hostname.includes("gemini.google.com");
  const isGrok = location.hostname.includes("grok.com");

  const isChatGPT = location.hostname === "chatgpt.com" ||
    location.hostname.endsWith(".chatgpt.com");
  const inputSelectors = isGrok
    ? [
        'div.ProseMirror[contenteditable="true"][role="textbox"]',
        'div.tiptap.ProseMirror[contenteditable="true"]',
        'textarea[aria-label="Ask Grok anything"]',
        'textarea[placeholder*="Ask"]',
        'textarea[placeholder*="Grok"]',
        'textarea'
      ]
    : isChatGPT
      ? [
          '#prompt-textarea',
          '[data-testid="prompt-textarea"]',
          'div[contenteditable="true"][role="textbox"]',
          '[role="textbox"][contenteditable="true"]',
          'textarea[placeholder*="Message"]',
          'textarea',
          '[contenteditable="true"]'
        ]
      : [
          "textarea",
          '[contenteditable="true"]'
        ];

  const inputs = [];
  for (const selector of inputSelectors) {
    try {
      for (const element of document.querySelectorAll(selector)) {
        if (!inputs.includes(element)) inputs.push(element);
      }
    } catch (_) {}
  }

  const describeInput = (el) => {
    const rect = el.getBoundingClientRect();
    const style = window.getComputedStyle ? window.getComputedStyle(el) : null;
    return {
      tag: el.tagName,
      id: String(el.id || "").slice(0, 100),
      role: el.getAttribute("role") || "",
      testid: el.getAttribute("data-testid") || "",
      contenteditable: el.getAttribute("contenteditable") || "",
      aria_label: String(el.getAttribute("aria-label") || "").slice(0, 120),
      placeholder: String(el.getAttribute("placeholder") || "").slice(0, 120),
      width: Math.round(rect.width),
      height: Math.round(rect.height),
      x: Math.round(rect.x),
      y: Math.round(rect.y),
      connected: Boolean(el.isConnected),
      is_content_editable: Boolean(el.isContentEditable),
      client_rect_count: el.getClientRects().length,
      display: style ? style.display : null,
      visibility: style ? style.visibility : null,
      opacity: style ? style.opacity : null,
      position: style ? style.position : null,
      parent: el.parentElement ? {
        tag: el.parentElement.tagName,
        id: String(el.parentElement.id || "").slice(0, 100),
        role: el.parentElement.getAttribute("role") || "",
        testid: el.parentElement.getAttribute("data-testid") || ""
      } : null,
      disabled: Boolean(el.disabled) ||
        el.getAttribute("aria-disabled") === "true",
      visible: rect.width > 0 && rect.height > 0 &&
        (!style || (style.display !== "none" &&
          style.visibility !== "hidden" && style.opacity !== "0"))
    };
  };

  const input = inputs.find((el) => {
    const r = el.getBoundingClientRect();
    const style = window.getComputedStyle ? window.getComputedStyle(el) : null;
    return r.width > 0 && r.height > 0 &&
      (!style || (style.display !== "none" &&
        style.visibility !== "hidden" && style.opacity !== "0")) &&
      !el.disabled && el.getAttribute("aria-disabled") !== "true";
  });

  if (!input) {
    return "NO_INPUT:" + JSON.stringify({
      hostname: location.hostname,
      pathname: location.pathname,
      ready_state: document.readyState,
      title: String(document.title || "").slice(0, 160),
      document_visibility: document.visibilityState || "",
      has_focus: Boolean(document.hasFocus && document.hasFocus()),
      viewport: {
        inner_width: window.innerWidth || 0,
        inner_height: window.innerHeight || 0,
        outer_width: window.outerWidth || 0,
        outer_height: window.outerHeight || 0,
        device_pixel_ratio: window.devicePixelRatio || 0,
        document_width: document.documentElement ? document.documentElement.scrollWidth : 0,
        document_height: document.documentElement ? document.documentElement.scrollHeight : 0
      },
      selector_counts: inputSelectors.map((selector) => {
        try {
          return {selector, count: document.querySelectorAll(selector).length};
        } catch (_) {
          return {selector, count: -1};
        }
      }),
      candidates: inputs.slice(0, 12).map(describeInput),
      body_text_length: String(document.body && document.body.innerText || "").length
    });
  }

  const readComposerText = () => {
    if (input.tagName === "TEXTAREA" || input.tagName === "INPUT") {
      return String(input.value || "");
    }
    return String(input.innerText || input.textContent || "").replace(/\u00a0/g, " ");
  };

  const writeComposerText = () => {
    input.focus();
    if (input.tagName === "TEXTAREA" || input.tagName === "INPUT") {
      const prototype = input.tagName === "TEXTAREA"
        ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      const descriptor = Object.getOwnPropertyDescriptor(prototype, "value");
      if (descriptor && descriptor.set) descriptor.set.call(input, text);
      else input.value = text;
    } else {
      document.execCommand("selectAll", false, null);
      const inserted = document.execCommand("insertText", false, text);
      if (!inserted || readComposerText() !== text) input.textContent = text;
    }
    input.dispatchEvent(new InputEvent("input", {
      bubbles: true, composed: true, inputType: "insertText", data: text
    }));
    input.dispatchEvent(new Event("change", {bubbles: true}));
    return readComposerText() === text;
  };

  writeComposerText();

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
        'button[data-testid="composer-submit-button"]',
        'button[data-testid="composer-send-button"]',
        'button[data-testid*="send" i]',
        'button[data-testid*="submit" i]',
        'button[aria-label="Send prompt"]',
        'button[aria-label="Send message"]',
        'button[aria-label="Send"]',
        'button[aria-label*="send" i]',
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
          button.data_testid.toLowerCase().includes("submit") ||
          button.type === "submit"
        );
      const form = input.form || input.closest("form");
      const formButtons = form
        ? Array.from(form.querySelectorAll("button")).slice(0, 12).map(describeButton)
        : [];
      const target = findSemanticSendButton();
      const inputRect = input.getBoundingClientRect();
      const activeElement = document.activeElement;
      const inputValue = input.tagName === "TEXTAREA"
        ? String(input.value || "")
        : String(input.innerText || input.textContent || "");
      return {
        candidate_count: candidates.length,
        usable_count: candidates.filter((button) => button.visible).length,
        disabled_candidate_count: candidates.filter((button) => button.disabled).length,
        target: describeButton(target),
        form_button_count: form ? form.querySelectorAll("button").length : 0,
        form_buttons: formButtons,
        composer: {
          tag: input.tagName,
          role: input.getAttribute("role") || "",
          aria_label: input.getAttribute("aria-label") || "",
          connected: input.isConnected,
          focused: activeElement === input,
          value_length: inputValue.length,
          value_matches_requested_text: inputValue === text,
          rect: {
            width: Math.round(inputRect.width),
            height: Math.round(inputRect.height),
            top: Math.round(inputRect.top),
            left: Math.round(inputRect.left)
          },
          disabled: Boolean(input.disabled),
          read_only: Boolean(input.readOnly),
          form_available: Boolean(form),
          form_method: form ? String(form.method || "") : "",
          form_action_present: Boolean(form && form.getAttribute("action"))
        },
        page: {
          visibility_state: document.visibilityState,
          has_focus: typeof document.hasFocus === "function" ? document.hasFocus() : null,
          viewport_width: window.innerWidth,
          viewport_height: window.innerHeight
        }
      };
    };

    const isProviderGenerating = () => {
      // ChatGPT currently exposes the active generation control as a button
      // labelled simply "Stop" in some UI variants (including the observed
      // macOS WebKit trace). Recognize test IDs and generic accessible labels
      // so the semantic-admission turn is never interrupted by the CHAT send.
      const selectors = [
        'button[data-testid*="stop" i]',
        'button[aria-label="Stop" i]',
        'button[title="Stop" i]',
        'button[aria-label*="Stop generating" i]',
        'button[aria-label*="Stop streaming" i]',
        'button[aria-label*="Stop" i]'
      ];
      return selectors.some((selector) =>
        Array.from(document.querySelectorAll(selector)).some(isUsable)
      );
    };

    let attempts = 0;
    const submit = () => {
      attempts += 1;

      // Never send if WebKit/framework state does not contain the requested
      // prompt. Repair the composer and verify it before trying again.
      if (readComposerText() !== text) {
        const repaired = writeComposerText();
        window.__myagentSendDiagnostics = {
          attempts,
          method: repaired ? "composer-repaired" : "composer-text-mismatch",
          composer_length: readComposerText().length,
          requested_length: text.length,
          composer_matches_requested_text: readComposerText() === text
        };
        if (!repaired) {
          if (attempts < 10) setTimeout(submit, 200);
          else window.__myagentSendDiagnostics.method = "composer-text-mismatch-timeout";
          return;
        }
        // The previous implementation always returned here, even when the
        // repair succeeded. A framework rerender could then restore stale
        // composer state before the next attempt, producing a false mismatch
        // timeout despite this attempt having verified the exact prompt.
      }

      // Network SSE reconstruction can finish just before the Provider UI
      // enables the next interaction. Do not press Enter or click a control
      // while the prior answer is still streaming; that can silently consume
      // the planning prompt without issuing a new conversation request.
      if (isProviderGenerating()) {
        window.__myagentSendDiagnostics = {
          attempts,
          method: "waiting-for-provider-idle",
          capture_generation: Number(
            window.__myagentNetworkRequestProbe?.capture_generation || 0
          ),
          send_snapshot: sendTargetSnapshot()
        };
        if (attempts < 50) {
          setTimeout(submit, 200);
        } else {
          window.__myagentSendDiagnostics.method = "provider-busy-timeout";
        }
        return;
      }

      const send = findSemanticSendButton();

      if (send) {
        if (readComposerText() !== text) {
          window.__myagentSendDiagnostics = {
            attempts,
            method: "composer-text-mismatch-before-click",
            composer_length: readComposerText().length,
            requested_length: text.length
          };
          if (attempts < 10) setTimeout(submit, 200);
          return;
        }
        send.click();
        window.__myagentSendDiagnostics = {
          attempts,
          method: "semantic-click",
          capture_generation: Number(
            window.__myagentNetworkRequestProbe?.capture_generation || 0
          ),
          target: describeButton(send)
        };
        return;
      }

      // If ChatGPT has rendered a Send control but still marks it disabled,
      // the composer text has not been accepted into its framework state (or
      // the provider is not ready). Do not bypass that state with requestSubmit
      // or synthetic Enter: those paths can report a submitted prompt without
      // creating a conversation request. Give the UI a bounded opportunity to
      // enable the real Send control, then fail closed.
      const sendSnapshot = sendTargetSnapshot();
      if (sendSnapshot.disabled_candidate_count > 0 &&
          sendSnapshot.usable_count === 0) {
        window.__myagentSendDiagnostics = {
          attempts,
          method: attempts < 50
            ? "waiting-for-send-enabled"
            : "send-remained-disabled",
          send_snapshot: sendSnapshot
        };
        if (attempts < 50) {
          setTimeout(submit, 200);
        }
        return;
      }

      if (attempts >= 10) {
        // Prefer the form's native submit pathway over synthetic keyboard
        // events. WebKit marks dispatched KeyboardEvents as untrusted, and
        // modern provider composers may ignore them even though the input
        // value was updated successfully.
        const form = input.form || input.closest("form");
        if (form && typeof form.requestSubmit === "function") {
          try {
            // Snapshot before submission: requestSubmit can synchronously start
            // the conversation fetch, so measuring the baseline afterward can
            // miss the very request this submit attempt created.
            const baselineConversationRequests = Number(
              window.__myagentNetworkRequestProbe?.records?.filter((entry) =>
                String(entry.url || "").includes("/backend-api/f/conversation") &&
                !String(entry.url || "").includes("/prepare")
              ).length || 0
            );
            form.requestSubmit();
            window.__myagentSendDiagnostics = {
              attempts,
              method: "form-request-submit-pending-confirmation",
              submitted_at: Date.now(),
              baseline_conversation_request_count: baselineConversationRequests,
              target: describeButton(findSemanticSendButton()),
              form_tag: form.tagName,
              input_tag: input.tagName,
              input_role: input.getAttribute("role") || "",
              send_snapshot: sendTargetSnapshot()
            };
            // requestSubmit() can return normally without causing ChatGPT to
            // create a conversation request. Confirm transport, then make one
            // bounded keyboard fallback instead of waiting for response timeout.
            setTimeout(() => {
              const probe = window.__myagentNetworkRequestProbe;
              const records = probe && Array.isArray(probe.records)
                ? probe.records : [];
              const conversationRequests = records.filter((entry) =>
                String(entry.url || "").includes("/backend-api/f/conversation") &&
                !String(entry.url || "").includes("/prepare")
              );
              if (conversationRequests.length > baselineConversationRequests) {
                window.__myagentSendDiagnostics = {
                  ...window.__myagentSendDiagnostics,
                  method: "form-request-submit-confirmed",
                  conversation_request_count: conversationRequests.length
                };
                return;
              }
              input.dispatchEvent(new KeyboardEvent("keydown", {
                key: "Enter", code: "Enter", keyCode: 13, which: 13,
                bubbles: true, cancelable: true, composed: true
              }));
              input.dispatchEvent(new KeyboardEvent("keyup", {
                key: "Enter", code: "Enter", keyCode: 13, which: 13,
                bubbles: true, cancelable: true, composed: true
              }));
              window.__myagentSendDiagnostics = {
                ...window.__myagentSendDiagnostics,
                method: "keyboard-enter-fallback",
                conversation_request_count: conversationRequests.length,
                send_snapshot: sendTargetSnapshot()
              };
            }, 1500);
            return;
          } catch (error) {
            window.__myagentSendDiagnostics = {
              attempts,
              method: "form-request-submit-error",
              error: String(error && error.name || "unknown"),
              form_tag: form.tagName,
              send_snapshot: sendTargetSnapshot()
            };
          }
        }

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
          target: null,
          input_tag: input.tagName,
          input_role: input.getAttribute("role") || "",
          form_available: Boolean(form),
          send_snapshot: sendTargetSnapshot()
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

      if (result.toString() == 'NO_INPUT' ||
          result.toString().startsWith('NO_INPUT:')) {
        final diagnostic = result.toString();
        debugPrint(
          'PROVIDER INPUT NOT FOUND provider=$provider request=$requestId '
          'diagnostics=${diagnostic.length > 2400 ? diagnostic.substring(0, 2400) : diagnostic}',
        );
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
    final observationStartedAt = DateTime.now();
    final deadline = observationStartedAt.add(responseTimeout);
    // For ChatGPT CHAT/QUESTION, no conversation request means the submit
    // path never reached the provider; don't wait the full 60-second timeout.
    final noConversationRequestDeadline =
        observationStartedAt.add(const Duration(seconds: 12));

    String? lastSignature;
    String? lastResponse;
    int stableCount = 0;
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
        if (provider == 'chatgpt' &&
            (interactionKind == 'chat' || interactionKind == 'question') &&
            DateTime.now().isAfter(noConversationRequestDeadline)) {
          try {
            final transportResult = await controller.runJavaScriptReturningResult('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  const records = probe && Array.isArray(probe.records) ? probe.records : [];
  const startedAt = ${observationStartedAt.millisecondsSinceEpoch};
  const requests = records.filter((entry) =>
    Number(entry.at || 0) >= startedAt &&
    String(entry.url || '').includes('/backend-api/f/conversation') &&
    !String(entry.url || '').includes('/prepare')
  );
  return JSON.stringify({
    request_count: requests.length,
    latest_sse_length: probe && typeof probe.latest_sse === 'string'
      ? probe.latest_sse.length : 0,
    send: window.__myagentSendDiagnostics || null
  });
})();
''').timeout(javascriptTimeout);
            final transport = _decodeJavaScriptResult(transportResult);
            if (transport is Map &&
                (transport['request_count'] as num? ?? 0) == 0) {
              debugPrint(
                'CHATGPT SEND NOT CONFIRMED provider=$provider request=$requestId '
                'diagnostics=$transport',
              );
              return const _ObservationResult(reason: 'send_not_confirmed');
            }
          } catch (error) {
            debugPrint(
              'CHATGPT SEND CONFIRMATION CHECK FAILED '
              'request=$requestId error=${error.runtimeType}',
            );
          }
        }
        if (usesChatGPTResponseExtractor(provider)) {
          final semanticObservation =
              await _readChatGPTNetworkSemanticResponse(
            controller,
            interactionKind: interactionKind,
          );
          if (semanticObservation.failureReason != null) {
            debugPrint(
              'E2E SEMANTIC_OBSERVER_ABORT provider=$provider '
              'request=$requestId reason=$semanticObservation.failureReason',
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
              'E2E SEMANTIC_CAPTURE request=$requestId '
              '${_compactSemanticSummary(networkSemanticResponse)}',
            );
          } else if (
              semanticCaptureAvailable &&
              semanticStreamComplete &&
              (interactionKind == 'semantic_admission' ||
                  interactionKind == 'planning')) {
            // A completed stream may render its assistant response into the
            // DOM after network capture finishes. Inspect a bounded, fresh
            // DOM/body delta before declaring extraction failure.
            debugPrint(
              'E2E SEMANTIC_DOM_FALLBACK_CHECK provider=$provider '
              'request=$requestId kind=$interactionKind',
            );
          } else if (
              semanticCaptureAvailable &&
              !semanticStreamComplete &&
              (interactionKind == 'semantic_admission' ||
                  interactionKind == 'planning')) {
            debugPrint(
              'E2E SEMANTIC_WAIT provider=$provider request=$requestId '
              'reason=awaiting_stream_completion '
              'response_extracted=${networkSemanticResponse != null}',
            );
          }
        }

        if (provider == 'chatgpt' &&
            shouldWaitForCompletedChatGPTResponse(
              interactionKind,
              captureAvailable: semanticCaptureAvailable,
              streamComplete: semanticStreamComplete,
            )) {
          // DOM/body text is a live rendering surface, not a completion signal.
          // Do not publish thinking/tool deltas or intermediate media prompts
          // as the final CHAT/QUESTION answer. ChatGPT's correlated SSE capture
          // must be terminal before either network or DOM fallback is eligible.
          debugPrint(
            'E2E RESPONSE_WAIT provider=$provider request=$requestId '
            'kind=$interactionKind reason=awaiting_terminal_stream '
            'capture_available=$semanticCaptureAvailable '
            'stream_complete=$semanticStreamComplete',
          );
          continue;
        }

        final snapshot = await _readProviderResponseSnapshot(controller, provider);
        final bodyDelta = snapshot.bodyText == null
            ? null
            : extractBodyDelta(snapshot.bodyText!, initialBodyText);
        final response = networkSemanticResponse ??
            (shouldUseChatGPTResponseFallback(interactionKind)
                ? (interactionKind == 'semantic_admission'
                    ? selectFreshChatGPTSemanticFallbackCandidate(
                        snapshot.response,
                        bodyDelta,
                        prompt,
                        initialSignature,
                        initialMessageCount,
                        snapshot.messageCount,
                      )
                    : snapshot.response ?? bodyDelta)
                : null);
        final finalCandidate = response?.trim() ?? '';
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

        // Once the semantic SSE stream is terminal, allow only a short bounded
        // window for a fresh DOM/body fallback. Do not turn a known missing or
        // rejected semantic payload into the generic 60-second timeout.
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
            'bytes=${networkSemanticResponse.length}',
          );
          continue;
        }

        if (interactionKind == 'planning' &&
            shouldForwardInvalidPlanningCandidateToBackend(
              networkSemanticResponse ?? '',
              streamComplete: semanticStreamComplete,
              networkResponseAcceptable: networkResponseAcceptable,
            )) {
          // The Desktop bridge is a transport boundary, not the planning
          // contract authority. Deliver a complete but invalid provider
          // candidate to the backend normalizer so its single bounded
          // correction attempt can run. This is not semantic acceptance and
          // never permits execution without backend validation.
          debugPrint(
            'E2E PLANNING_CANDIDATE_FOR_BACKEND_VALIDATION '
            'provider=$provider request=$requestId '
            'stream_complete=$semanticStreamComplete '
            'network_acceptable=$networkResponseAcceptable '
            'bytes=${networkSemanticResponse!.length}',
          );
          return _ObservationResult(response: networkSemanticResponse.trim());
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
            'bytes=${networkSemanticResponse.length}',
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
              debugPrint('EVENT SEND ERROR: $error');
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
        if (_isInvalidResponseCandidate(
          finalResponse,
          prompt,
          initialSignature,
          initialMessageCount,
          snapshot.messageCount,
        )) {
          continue;
        }

        // The DOM fallback is observational only. Never publish a terminal
        // execution event unless the stable response satisfies the same
        // canonical Action contract as a completed network capture.
        if (emitsExecutionCompletion(interactionKind) &&
            !isAcceptableChatGPTExecutionResponse(finalResponse, true)) {
          debugPrint(
            'E2E EXECUTION_RESPONSE_REJECTED provider=$provider '
            'request=$requestId reason=dom_execution_response_invalid',
          );
          return const _ObservationResult(
            reason: 'execution_response_invalid',
          );
        }

        if ((interactionKind == 'chat' || interactionKind == 'question') &&
            !isAcceptableResponseOnlyInteraction(finalResponse)) {
          debugPrint(
            'E2E RESPONSE_ONLY_REJECTED provider=$provider '
            'request=$requestId kind=$interactionKind',
          );
          return const _ObservationResult(
            reason: 'response_only_response_invalid',
          );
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

    if (provider == 'chatgpt') {
      try {
        final diagnosticResult =
            await controller.runJavaScriptReturningResult('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  const send = window.__myagentSendDiagnostics || null;
  const records = probe && Array.isArray(probe.records) ? probe.records : [];
  const conversations = records.filter((entry) =>
    String(entry.url || '').includes('/backend-api/f/conversation')
  );
  return JSON.stringify({
    send: send,
    capture_generation: probe ? Number(probe.capture_generation || 0) : null,
    latest_sse_length: probe && typeof probe.latest_sse === 'string'
        ? probe.latest_sse.length : 0,
    latest_sse_complete: probe ? probe.latest_sse_complete === true : false,
    conversation_records: conversations.slice(-8).map((entry) => ({
      kind: entry.kind,
      status: entry.status,
      at: entry.at,
      url: entry.url
    }))
  });
})();
''').timeout(javascriptTimeout);
        debugPrint(
          'CHATGPT RESPONSE TIMEOUT DIAGNOSTICS '
          'request=$requestId kind=$interactionKind '
          '${_decodeJavaScriptResult(diagnosticResult)}',
        );
      } catch (error) {
        debugPrint(
          'CHATGPT RESPONSE TIMEOUT DIAGNOSTICS UNAVAILABLE '
          'request=$requestId error=${error.runtimeType}',
        );
      }
    }
    debugPrint('OBSERVER TIMEOUT FOR $provider REQUEST $requestId');
    return const _ObservationResult(reason: 'response_timeout');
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
    if (!_containsUserVisibleAnswerText(response)) return true;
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

  static bool isSupportedInteractionKind(String interactionKind) {
    // Keep provider transport modes explicit. An unknown mode must never fall
    // through to generic response handling and accidentally acquire execution
    // semantics in a future caller.
    return const {
      'semantic_admission',
      'planning',
      'execution',
      'chat',
      'question',
    }.contains(interactionKind);
  }

  @visibleForTesting
  static bool emitsExecutionCompletion(String interactionKind) {
    return interactionKind == 'execution';
  }

  @visibleForTesting
  static bool shouldRejectInvalidSemanticNetworkCandidate(
    String response,
    bool networkResponseAcceptable,
  ) {
    return response.trim().isNotEmpty && !networkResponseAcceptable;
  }

  @visibleForTesting
  static bool shouldWaitForCompletedChatGPTResponse(
    String interactionKind, {
    required bool captureAvailable,
    required bool streamComplete,
  }) {
    final isResponseOnly =
        interactionKind == 'chat' || interactionKind == 'question';
    return isResponseOnly && (!captureAvailable || !streamComplete);
  }

  @visibleForTesting
  static bool shouldUseChatGPTResponseFallback(String interactionKind) {
    // Planning must be sourced from the correlated network stream. DOM/body
    // deltas are observational fragments and can be accepted before the
    // provider stream completes, bypassing the planning transport boundary.
    return interactionKind != 'planning';
  }

  @visibleForTesting
  static bool shouldForwardInvalidPlanningCandidateToBackend(
    String response, {
    required bool streamComplete,
    required bool networkResponseAcceptable,
  }) {
    return response.trim().isNotEmpty &&
        streamComplete &&
        !networkResponseAcceptable;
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
    if (initialMessageCount == null ||
        currentMessageCount == null ||
        currentMessageCount <= initialMessageCount) {
      return false;
    }
    final signature = _normalize(candidate);
    if (signature == _normalize(prompt)) return false;
    if (initialSignature != null &&
        initialSignature.isNotEmpty &&
        signature == _normalize(initialSignature)) {
      return false;
    }
    return true;
  }

  /// Reports candidate structure without exposing provider content or tokens.
  @visibleForTesting
  static String inspectChatGPTSemanticCandidateShape(String response) {
    final candidate = response.trim();
    final firstObject = candidate.indexOf('{');
    final endMarkerIndex = candidate.lastIndexOf('MYAGENT_SEMANTIC_END_');
    final terminalEnd = RegExp(
      r'MYAGENT_SEMANTIC_END_([a-f0-9]{20})\\s*  /// Never includes provider response content or the marker token in diagnostics.
  @visibleForTesting
  static String inspectChatGPTSemanticBeginRecovery(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty) return 'empty_candidate';
    if (candidate.contains('MYAGENT_SEMANTIC_BEGIN_')) {
      return 'begin_marker_already_present';
    }
    final end = RegExp(r'MYAGENT_SEMANTIC_END_([a-f0-9]{20})\s*$')
        .firstMatch(candidate);
    if (end == null) {
      return candidate.contains('MYAGENT_SEMANTIC_END_')
          ? 'end_marker_not_terminal_or_invalid_token'
          : 'end_marker_missing';
    }
    final jsonCandidate = candidate.substring(0, end.start).trim();
    if (!jsonCandidate.startsWith('{')) return 'json_body_not_object';
    try {
      final decoded = jsonDecode(jsonCandidate);
      if (decoded is! Map) return 'json_body_not_object';
      if (!decoded.containsKey('intent_class') ||
          !decoded.containsKey('operations')) {
        return 'required_semantic_fields_missing';
      }
      if (_isSemanticTemplateCandidate(decoded)) return 'template_rejected';
    } catch (_) {
      return 'invalid_json_body';
    }
    return 'eligible';
  }

  /// Recovers a missing BEGIN marker only for a complete, valid semantic
  /// envelope with a terminal 20-hex END token. Backend correlation remains
  /// authoritative; this helper does not change the END token.
  @visibleForTesting
  static String? restoreMissingChatGPTSemanticBeginMarker(String response) {
    if (inspectChatGPTSemanticBeginRecovery(response) != 'eligible') {
      return null;
    }
    final candidate = response.trim();
    final end = RegExp(r'MYAGENT_SEMANTIC_END_([a-f0-9]{20})\s*$')
        .firstMatch(candidate);
    if (end == null) return null;
    final jsonCandidate = candidate.substring(0, end.start).trim();
    if (!jsonCandidate.startsWith('{')) return null;
    try {
      final decoded = jsonDecode(jsonCandidate);
      if (decoded is! Map ||
          !decoded.containsKey('intent_class') ||
          !decoded.containsKey('operations') ||
          _isSemanticTemplateCandidate(decoded)) {
        return null;
      }
    } catch (_) {
      return null;
    }
    final token = end.group(1)!;
    return 'MYAGENT_SEMANTIC_BEGIN_$token\n$jsonCandidate\n'
        'MYAGENT_SEMANTIC_END_$token';
  }
  @visibleForTesting
  static bool isAcceptableChatGPTNetworkSemanticResponse(String response) {
    final candidate = response.trim();
    final hasBeginMarker = candidate.contains('MYAGENT_SEMANTIC_BEGIN_');
    final hasEndMarker = candidate.contains('MYAGENT_SEMANTIC_END_');
    String? rejectionReason;

    if (candidate.isEmpty) {
      rejectionReason = 'empty_candidate';
    } else if (_looksLikeInternalPromptEcho(candidate)) {
      rejectionReason = 'internal_prompt_echo';
    } else if (_looksLikeTransientProviderState(candidate)) {
      rejectionReason = 'transient_provider_state';
    }

    // Semantic admission is an internal JSON contract, not a user-visible
    // answer. Do not run it through the generic visible-text predicate,
    // which rejects JSON-only/internal envelopes. Preserve the original
    // frame for the backend's request-token correlation check.
    final lines = candidate
        .split('\n')
        .map(
          (line) => line.endsWith('\r')
              ? line.substring(0, line.length - 1)
              : line,
        )
        .toList();
    final begin = lines.isNotEmpty
        ? RegExp(r'^MYAGENT_SEMANTIC_BEGIN_([a-f0-9]{20})$')
            .firstMatch(lines.first)
        : null;
    final end = lines.length >= 3
        ? RegExp(r'^MYAGENT_SEMANTIC_END_([a-f0-9]{20})$')
            .firstMatch(lines.last)
        : null;
    String jsonCandidate = candidate;

    if (rejectionReason == null && (hasBeginMarker || hasEndMarker)) {
      if (begin == null || end == null || lines.length < 3) {
        rejectionReason = 'semantic_frame_malformed';
      } else if (begin.group(1) != end.group(1)) {
        rejectionReason = 'semantic_marker_token_mismatch';
      } else {
        jsonCandidate = lines.sublist(1, lines.length - 1).join('\n').trim();
        if (jsonCandidate.isEmpty) {
          rejectionReason = 'semantic_json_empty';
        }
      }
    } else if (rejectionReason == null) {
      rejectionReason = 'semantic_frame_missing';
    }

    dynamic decoded;
    if (rejectionReason == null) {
      try {
        decoded = jsonDecode(jsonCandidate);
      } catch (_) {
        rejectionReason = 'semantic_json_invalid';
      }
    }
    if (rejectionReason == null && decoded is! Map) {
      rejectionReason = 'semantic_json_not_object';
    }
    if (rejectionReason == null &&
        (!decoded.containsKey('intent_class') ||
            !decoded.containsKey('operations'))) {
      rejectionReason = 'semantic_required_fields_missing';
    }
    if (rejectionReason == null && _isSemanticTemplateCandidate(decoded)) {
      rejectionReason = 'semantic_template_candidate';
    }

    if (rejectionReason != null) {
      // Metadata-only diagnostics: never log provider content or user prompts.
      debugPrint(
        'CHATGPT SEMANTIC VALIDATION REJECT '
        'reason=' + rejectionReason +
        ' chars=' + candidate.length.toString() +
        ' begin_marker=' + hasBeginMarker.toString() +
        ' end_marker=' + hasEndMarker.toString() +
        ' frame_matched=' + (begin != null && end != null).toString() +
        ' json_chars=' + jsonCandidate.length.toString(),
      );
      return false;
    }
    return true;
  }

  @visibleForTesting
  static bool isAcceptableChatGPTNetworkResponse(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty || !_containsUserVisibleAnswerText(candidate)) {
      return false;
    }
    // A real macOS E2E captured only the tail of an image-generation prompt,
    // e.g. {", appetizing, ... no text, no letters, no watermark."}. This is
    // malformed prompt metadata rather than a user-facing answer. Fail closed
    // instead of marking such a fragment as a successful CHAT/QUESTION result.
    final looksLikeOrphanedImagePromptTail =
        RegExp(r'''^\{\s*["']\s*,''').hasMatch(candidate) &&
        RegExp(r'\b(no text|no letters|no watermark)\b',
                caseSensitive: false)
            .hasMatch(candidate);
    if (looksLikeOrphanedImagePromptTail) return false;
    if (_looksLikeInternalPromptEcho(candidate)) return false;
    if (_looksLikeTransientProviderState(candidate)) return false;

    // Internal routing sentinels are control-plane data, not provider answers.
    // Reject the exact known sentinel shape so a skipped mainline path cannot
    // be published as a successful CHAT/QUESTION result.
    try {
      final decoded = jsonDecode(candidate);
      if (decoded is Map &&
          decoded.length == 1 &&
          decoded['skipped_mainline'] == true) {
        return false;
      }
    } on FormatException {
      // Ordinary prose is not expected to be JSON.
    }
    return true;
  }

  // A transport capture can be non-empty while containing only a stray
  // punctuation token (for example "." from an incomplete SSE delta). Such a
  // token is not a user-visible answer and must never complete CHAT/QUESTION.
  static bool _containsUserVisibleAnswerText(String value) {
    // Exclude punctuation ranges before checking script ranges. The broad
    // Arabic block includes U+061F (Arabic question mark), which is not text.
    final withoutPunctuation = value.replaceAll(
      RegExp(
        r'[\u0600-\u060F\u061B-\u061F\u066A-\u066D\u06D4'
        r'\u2000-\u206F\u2E00-\u2E7F\u3000-\u303F'
        r'\uFE10-\uFE1F\uFE30-\uFE4F]',
      ),
      '',
    );
    return RegExp(
      r'[A-Za-z0-9\u00C0-\u024F\u0400-\u04FF'
      r'\u0620-\u0669\u066E-\u06D3\u06D5-\u06FF'
      r'\u0750-\u077F\u08A0-\u08FF\u4E00-\u9FFF]',
    ).hasMatch(withoutPunctuation);
  }
  @visibleForTesting
  static bool isAcceptableResponseOnlyInteraction(String response) {
    // Natural-language responses are not Action envelopes. Validate basic
    // capture quality here, without requiring an "actions" array or granting
    // the response any Workspace mutation capability.
    return isAcceptableChatGPTNetworkResponse(response);
  }

  @visibleForTesting
  static bool isAcceptableChatGPTExecutionResponse(
    String response,
    bool streamComplete,
  ) {
    // Execution responses must be complete canonical Action envelopes. A
    // completed provider stream or stable DOM string alone is not evidence
    // that the response can be executed.
    if (!streamComplete || !isAcceptableChatGPTNetworkResponse(response)) {
      return false;
    }

    try {
      final decoded = jsonDecode(response.trim());
      if (decoded is! Map || decoded['actions'] is! List) return false;
      final actions = decoded['actions'] as List;
      if (actions.isEmpty) return false;
      return actions.every((action) =>
          action is Map &&
          action['name'] is String &&
          (action['name'] as String).trim().isNotEmpty &&
          action['parameters'] is Map);
    } catch (_) {
      return false;
    }
  }

  @visibleForTesting
  static String? extractChatGPTProjectPlanningFrameBody(String response) {
    final candidate = response.trim();
    final match = RegExp(
      r'^MYAGENT_PROJECT_BEGIN_([a-f0-9]{20})\r?\n([\s\S]+?)\r?\nMYAGENT_PROJECT_END_([a-f0-9]{20})$',
    ).firstMatch(candidate);
    if (match == null || match.group(1) != match.group(3)) return null;
    final body = match.group(2)?.trim();
    return body == null || body.isEmpty ? null : body;
  }

  @visibleForTesting
  static String? extractChatGPTPlanningJsonFromText(String text) {
    final candidate = text.trim();
    final normalizedCandidate = candidate.toLowerCase();
    if (candidate.isEmpty ||
        _looksLikeInternalPromptEcho(candidate) ||
        _looksLikeTransientProviderState(candidate) ||
        normalizedCandidate.contains('myagent generic project planner') ||
        normalizedCandidate.contains('"required_shape"')) {
      return null;
    }

    const requiredFields = <String>[
      'schema_version',
      'plan_id',
      'mission_id',
      'project_id',
      'workspace_id',
      'project_intent',
    ];

    bool isPlanningEnvelope(dynamic value) {
      if (value is! Map) return false;
      if (value['schema_version'] != '1') return false;
      return requiredFields.every(value.containsKey);
    }

    try {
      final decoded = jsonDecode(candidate);
      if (isPlanningEnvelope(decoded)) return jsonEncode(decoded);
    } catch (_) {
      // A single JSON object may be surrounded by Markdown or explanatory
      // text. The balanced scan below only admits the required envelope.
    }

    final validObjects = <String>[];
    for (var start = candidate.indexOf('{');
        start >= 0;
        start = candidate.indexOf('{', start + 1)) {
      var depth = 0;
      var inString = false;
      var escaped = false;

      for (var index = start; index < candidate.length; index++) {
        final character = String.fromCharCode(candidate.codeUnitAt(index));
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
        } else if (character == '{') {
          depth++;
        } else if (character == '}') {
          depth--;
          if (depth == 0) {
            final jsonObject = candidate.substring(start, index + 1);
            try {
              final decoded = jsonDecode(jsonObject);
              if (isPlanningEnvelope(decoded)) {
                validObjects.add(jsonEncode(decoded));
              }
            } catch (_) {
              // Ignore malformed brace-delimited candidates.
            }
            break;
          }
        }
      }
    }

    // Ambiguity is about occurrences, not just distinct payload values:
    // two copies of the same valid envelope are still two candidate plans.
    if (validObjects.length == 1) return validObjects.single;
    // Some WebView/provider paths expose the assistant's JSON as an escaped
    // string rather than decoded content. Retry only when no valid envelope
    // was found in the original text; multiple valid envelopes remain
    // ambiguous and fail closed.
    if (validObjects.isNotEmpty) return null;
    final unescapedCandidate = candidate.replaceAll(r'\"', '"');
    if (unescapedCandidate != candidate) {
      return extractChatGPTPlanningJsonFromText(unescapedCandidate);
    }
    return null;
  }

  @visibleForTesting
  static bool isAcceptableChatGPTPlanningNetworkResponse(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty ||
        _looksLikeInternalPromptEcho(candidate) ||
        _looksLikeTransientProviderState(candidate)) {
      return false;
    }

    final framedBody = extractChatGPTProjectPlanningFrameBody(candidate);
    if (framedBody == null) return false;
    final normalized = extractChatGPTPlanningJsonFromText(framedBody);
    if (normalized == null) return false;

    try {
      final decoded = jsonDecode(normalized);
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
      // WebView composer placeholders are UI state, not provider answers.
      'please enter your message',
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
  // The preferred semantic buffer is populated only when the capture
  // contains both contract markers. If it is empty, transfer the completed
  // generic capture too: a completed non-semantic response must be diagnosed
  // promptly instead of being mistaken for a missing network stream.
  const semanticBuffer = semanticMode && probe &&
      typeof probe.semantic_sse === "string" ? probe.semantic_sse : "";
  const latestBuffer = probe && typeof probe.latest_sse === "string"
      ? probe.latest_sse : "";
  // A semantic candidate can be populated before the generic stream reaches
  // its terminal event. If the generic request is now complete but the
  // semantic-specific flag is not, prefer the completed request-scoped stream
  // rather than polling forever on the stale/incomplete semantic buffer.
  const semanticUsesLatest = semanticMode && (
      semanticBuffer.length === 0 ||
      (probe && probe.latest_sse_complete === true &&
       probe.semantic_sse_complete !== true)
  );
  const semanticText = semanticMode
      ? (semanticUsesLatest ? latestBuffer : semanticBuffer)
      : "";
  const latestText = latestBuffer;
  const semanticComplete = probe && (
      semanticUsesLatest
        ? probe.latest_sse_complete === true
        : probe.semantic_sse_complete === true
  );
  const latestComplete = probe && probe.latest_sse_complete === true;
  // Only transfer the full SSE buffer after the page-side reader confirms
  // completion. Reassembling an ever-growing stream on every poll caused
  // repeated large bridge transfers and could dominate response latency.
  return JSON.stringify({
    semantic_sse: semanticComplete ? semanticText.slice(0, $chatGPTNetworkPayloadChunkSize) : "",
    semantic_sse_length: semanticText.length,
    semantic_buffer_length: semanticBuffer.length,
    semantic_sse_at: semanticMode && probe && probe.semantic_sse_at
        ? Number(probe.semantic_sse_at)
        : 0,
    latest_sse: latestComplete ? latestText.slice(0, $chatGPTNetworkPayloadChunkSize) : "",
    latest_sse_length: latestText.length,
    latest_sse_at: !semanticMode && probe && probe.latest_sse_at
        ? Number(probe.latest_sse_at)
        : 0,
    latest_sse_complete: probe && probe.latest_sse_complete === true,
    latest_sse_complete_at: probe && probe.latest_sse_complete_at
        ? Number(probe.latest_sse_complete_at)
        : 0,
    semantic_sse_complete: probe && probe.semantic_sse_complete === true,
    semantic_uses_latest: semanticUsesLatest,
    semantic_sse_complete_at: probe && probe.semantic_sse_complete_at
        ? Number(probe.semantic_sse_complete_at)
        : 0,
    latest_sse_capture_limit_reached:
        probe && probe.latest_sse_capture_limit_reached === true,
    semantic_sse_capture_limit_reached:
        probe && probe.semantic_sse_capture_limit_reached === true
  });
})();
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        final transferIsSemantic = interactionKind == 'semantic_admission';
        final semanticBufferLength = decoded['semantic_buffer_length'] is num
            ? (decoded['semantic_buffer_length'] as num).toInt()
            : 0;
        final useLatestForSemantic = transferIsSemantic &&
            (decoded['semantic_uses_latest'] == true ||
                shouldUseLatestSseForSemanticAdmission(
                  semanticBufferAvailable: semanticBufferLength > 0,
                  semanticStreamComplete:
                      decoded['semantic_sse_complete'] == true,
                  latestStreamComplete:
                      decoded['latest_sse_complete'] == true,
                ));
        final transferLengthKey = transferIsSemantic && !useLatestForSemantic
            ? 'semantic_sse_length'
            : 'latest_sse_length';
        final transferCompleteKey = transferIsSemantic && !useLatestForSemantic
            ? 'semantic_sse_complete'
            : 'latest_sse_complete';
        final transferLimitKey = transferIsSemantic && !useLatestForSemantic
            ? 'semantic_sse_capture_limit_reached'
            : 'latest_sse_capture_limit_reached';
        final capturedLength = decoded[transferLengthKey] is num
            ? (decoded[transferLengthKey] as num).toInt()
            : 0;
        // Treat the exact bounded-buffer size as a capture-limit failure
        // even if the page-side boolean was lost or stale during bridge transfer.
        // An incomplete stream at the configured cap cannot be parsed safely.
        final captureLimitReached = isChatGPTSseCaptureLimitFailure(
          capturedLength: capturedLength,
          captureLimit: chatGPTSseCaptureByteLimit,
          streamComplete: decoded[transferCompleteKey] == true,
          captureLimitFlag: decoded[transferLimitKey] == true,
        );
        if (captureLimitReached) {
          debugPrint(
            'CHATGPT SSE CAPTURE LIMIT REACHED '
            'kind=$interactionKind chars=$capturedLength '
            'limit=$chatGPTSseCaptureByteLimit '
            'flag=${decoded[transferLimitKey] == true} '
            'stream_complete=${decoded[transferCompleteKey] == true}',
          );
          return const _ChatGPTSemanticObservation(
            captured: true,
            failureReason: 'response_capture_limit',
          );
        }
        // Partial streams need only a metadata poll. Avoid copying/parsing
        // the whole buffer until the page-side reader marks it complete.
        if (shouldDeferChatGPTNetworkPayloadTransfer(
          streamComplete: decoded[transferCompleteKey] == true,
          captureLimitReached: decoded[transferLimitKey] == true,
        )) {
          return _ChatGPTSemanticObservation(
            captured: capturedLength > 0,
            streamComplete: false,
          );
        }
        // Reassemble semantic-admission SSE with bounded bridge returns. Keep
        // the original event framing intact by concatenating consecutive
        // slices from the page's captured buffer before running the parser.
        var streamTransferComplete = true;
        final transferField = interactionKind == 'semantic_admission' &&
                !useLatestForSemantic
            ? 'semantic_sse'
            : 'latest_sse';
        final transferLengthField = interactionKind == 'semantic_admission' &&
                !useLatestForSemantic
            ? 'semantic_sse_length'
            : 'latest_sse_length';
        final firstChunk = decoded[transferField];
        final totalLength = decoded[transferLengthField];
        if (firstChunk is String && totalLength is num) {
          final assembled = StringBuffer(firstChunk);
          var offset = firstChunk.length;
          while (offset < totalLength) {
            final chunkEnd = (offset + chatGPTNetworkPayloadChunkSize)
                .clamp(0, totalLength.toInt());
            final chunkResult = await controller.runJavaScriptReturningResult('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  const preferred = probe && typeof probe.$transferField === "string"
      ? probe.$transferField : "";
  const value = preferred.length > 0 ? preferred :
      (probe && typeof probe.latest_sse === "string" ? probe.latest_sse : "");
  return JSON.stringify(value.slice($offset, $chunkEnd));
})();
''');
            final chunk = _decodeJavaScriptString(chunkResult);
            if (chunk == null || chunk.isEmpty) break;
            assembled.write(chunk);
            offset += chunk.length;
          }
          decoded[transferField] = assembled.toString();
          decoded[transferLengthField] = offset;
          streamTransferComplete =
              isChatGPTNetworkPayloadTransferComplete(
            offset,
            totalLength.toInt(),
          );
          if (!streamTransferComplete) {
            // A partially transferred stream must not be accepted merely
            // because its available suffix happens to contain a terminal
            // marker.
            decoded[interactionKind == 'semantic_admission'
                ? 'semantic_sse_complete'
                : 'latest_sse_complete'] = false;
          }
        }
        final sse = decoded['semantic_sse'];
        final sseAt = decoded['semantic_sse_at'];
        final latestSse = extractChatGPTLatestSseFromProbePayload(decoded);
        final latestSseAt = extractChatGPTLatestSseAtFromProbePayload(decoded);
        final semanticBufferAvailable =
            sse is String && sse.trim().isNotEmpty;
        final diagnosticSse = interactionKind == 'semantic_admission'
            ? (useLatestForSemantic || !semanticBufferAvailable ? latestSse : sse)
            : latestSse;
        final diagnosticCaptureComplete =
            interactionKind == 'semantic_admission'
                ? (useLatestForSemantic || !semanticBufferAvailable
                    ? decoded['latest_sse_complete'] == true
                    : decoded['semantic_sse_complete'] == true)
                : decoded['latest_sse_complete'] == true;
        // Capture metadata-only SSE diagnostics for every supported
        // interaction. CHAT/QUESTION previously had no event-level summary,
        // making it impossible to distinguish provider output from extraction
        // loss using logs alone. The diagnostic never logs raw SSE content.
        if (diagnosticSse is String &&
            diagnosticSse.trim().isNotEmpty) {
          debugPrint(
            inspectChatGPTSseCaptureDiagnostics(
              diagnosticSse,
              interactionKind: interactionKind,
              captureComplete: diagnosticCaptureComplete,
            ),
          );
        }
        if ((interactionKind == 'planning' ||
                interactionKind == 'semantic_admission' ||
                interactionKind == 'chat' ||
                interactionKind == 'question') &&
            diagnosticSse is String &&
            diagnosticSse.trim().isNotEmpty) {
          debugPrint(
            inspectChatGPTPlanningRawResponse(
              diagnosticSse,
              interactionKind: interactionKind,
            ),
          );
          if (interactionKind == 'chat' || interactionKind == 'question') {
            debugPrint(inspectChatGPTChatDeltaReconstruction(diagnosticSse));
          }
          if (interactionKind == 'planning') {
            debugPrint(
              'CHATGPT PLANNING RAW ROUTING request_capture=${inspectChatGPTPlanningRoutingThresholds(latestSse!)}',
            );
          }
        }
        final extractedProviderResponse =
            extractChatGPTNetworkResponseFromProbePayload(
          decoded,
          interactionKind: interactionKind,
        );
        // Preserve the complete Project response frame. The backend validates
        // request-specific BEGIN/END markers before parsing the JSON body; extracting
        // JSON here would silently destroy the correlation boundary.
        final extractedNetworkResponse = extractedProviderResponse;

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
                  'kind=$interactionKind '
                  'sseLength=${latestSse is String ? latestSse.length : 0} '
                  'capturedAt=$latestSseAt '
                  'extracted=true',
          );
          final semanticSseComplete =
              interactionKind == 'semantic_admission' &&
              streamTransferComplete &&
              (useLatestForSemantic || !semanticBufferAvailable
                  ? latestSse is String &&
                      latestSse.trim().isNotEmpty &&
                      (decoded['latest_sse_complete'] == true ||
                          isChatGPTSseTerminal(latestSse))
                  : decoded['semantic_sse_complete'] == true ||
                      isChatGPTSseTerminal(sse as String));
          final latestSseComplete =
              latestSse is String &&
              latestSse.trim().isNotEmpty &&
              streamTransferComplete &&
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

        // A completed semantic-admission or planning stream that yielded no
        // response is a terminal extraction failure, not a reason to poll the
        // WebView for the full observer timeout. Report capture/completion to
        // the observer so its bounded fresh-DOM fallback can fail promptly.
        if (extractedNetworkResponse == null &&
            streamTransferComplete &&
            diagnosticSse is String &&
            diagnosticSse.trim().isNotEmpty &&
            (diagnosticCaptureComplete ||
                isChatGPTSseTerminal(diagnosticSse))) {
          final failureKind = interactionKind == 'semantic_admission'
              ? 'SEMANTIC'
              : 'PLANNING';
          debugPrint(
            'CHATGPT ${failureKind} EXTRACTION FAILED '
            'reason=completed_stream_without_response '
            'sseLength=${diagnosticSse.length}',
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
            final summary = records.map((entry) {
              if (entry is! Map) return entry;
              final meta = entry['response_meta'];
              final metaMap = meta is Map ? meta : const {};
              return {
                'kind': entry['kind'],
                'method': entry['method'],
                'status': entry['status'],
                'url': entry['url'],
                'content_type': metaMap['content_type'],
                'body_length': metaMap['body_length'],
                'likely_sse': metaMap['likely_sse'],
                'has_intent_class': metaMap['has_intent_class'],
                'has_operations': metaMap['has_operations'],
                'data_line_count': metaMap['data_line_count'],
                'chunk_count': metaMap['chunk_count'],
                'total_chunk_bytes': metaMap['total_chunk_bytes'],
              };
            }).toList();
            debugPrint(
              'CHATGPT NETWORK PROBE DIAGNOSTICS '
              '${jsonEncode(summary)}',
            );
          } else {
            debugPrint('CHATGPT NETWORK PROBE DIAGNOSTICS records=0');
          }
        }
      }
      return const _ChatGPTSemanticObservation();
    } catch (error) {
      // A failed WebKit JavaScript bridge call can mean the content process
      // has terminated. Log bounded native metadata (not page or response
      // content) to distinguish this from a timeout or JavaScript error.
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
        capture_generation: 0,
        latest_sse: '',
        latest_sse_at: 0,
        latest_sse_complete: false,
        latest_sse_complete_at: 0,
        semantic_sse_complete: false,
        semantic_sse_complete_at: 0,
        latest_sse_capture_limit_reached: false,
        semantic_sse_capture_limit_reached: false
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
          var captureGeneration = Number(state.capture_generation || 0);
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
            // from a clone with a bounded 4 MiB byte budget. Transfer captured
            // text to Dart in small chunks so the WebKit bridge never needs to
            // serialize the full stream in one evaluateJavaScript result. Never
            // read unrelated Fetch bodies or await this reader before returning
            // the original response to ChatGPT's UI.
            try {
              var parsedUrl = new URL(String(url || ''), targetWindow.location.href);
              if (
                parsedUrl.pathname === '/backend-api/f/conversation' &&
                response && response.ok &&
                typeof response.clone === 'function' &&
                captureGeneration === Number(state.capture_generation || 0)
              ) {
                var clone = response.clone();
                var reader = clone.body && clone.body.getReader
                    ? clone.body.getReader()
                    : null;
                if (reader) {
                  (async function() {
                    var captured = '';
                    var capturedBytes = 0;
                    var decoder = new TextDecoder();
                    var completed = false;
                    try {
                      while (capturedBytes < $chatGPTSseCaptureByteLimit) {
                        if (captureGeneration !== Number(state.capture_generation || 0)) {
                          try { await reader.cancel(); } catch (_) {}
                          break;
                        }
                        var item = await reader.read();
                        if (item.done) {
                          completed = true;
                          break;
                        }
                        var incoming = item.value || new Uint8Array();
                        var remainingBytes = $chatGPTSseCaptureByteLimit - capturedBytes;
                        var accepted = incoming.byteLength > remainingBytes
                            ? incoming.slice(0, remainingBytes)
                            : incoming;
                        capturedBytes += accepted.byteLength;
                        captured += decoder.decode(accepted, {stream: true});
                        // Publish the bounded bytes before checking the limit.
                        // A single large network chunk may cross the threshold;
                        // dropping it before publishing would leave the probe
                        // empty even though a valid response was received.
                        if (captureGeneration === Number(state.capture_generation || 0)) {
                          // Context-only assistant events can share this endpoint.
                          // Never let them overwrite a semantic admission envelope.
                          var hasSemanticContractMarkers =
                              captured.indexOf('intent_class') >= 0 &&
                              captured.indexOf('operations') >= 0;
                          if (hasSemanticContractMarkers) {
                            state.semantic_sse = captured;
                            state.semantic_sse_at = Date.now();
                          }
                          state.latest_sse = captured;
                          state.latest_sse_at = Date.now();
                        }
                        // The capture generation is advanced immediately before
                        // the user-triggered provider interaction. Treat [DONE] or
                        // a terminal message patch in this response stream as terminal.
                        // Waiting only for ReadableStream EOF is unreliable in WebKit:
                        // completed ChatGPT streams can leave the cloned reader open.
                        // Parse SSE data lines (rather than searching arbitrary text)
                        // and bound recursion for provider-controlled JSON.
                        var hasTerminalMarker = false;
                        var dataLines = captured.split(/\\r?\\n/);
                        var isTerminalPatch = function(value, depth, parentKey) {
                          if (depth > 24 || value == null || typeof value !== 'object') {
                            return false;
                          }
                          if (Array.isArray(value)) {
                            for (var itemIndex = 0; itemIndex < value.length; itemIndex++) {
                              if (isTerminalPatch(value[itemIndex], depth + 1, parentKey)) return true;
                            }
                            return false;
                          }
                          // Generic terminal metadata is valid only on the SSE event
                          // or its direct message envelope, never historical messages
                          // embedded in conversation/context snapshots.
                          var isEventOrMessageEnvelope =
                            depth === 0 || (depth === 1 && parentKey === 'message');
                          var authorRole = value.author && value.author.role;
                          if (isEventOrMessageEnvelope &&
                              (authorRole === 'assistant' || authorRole == null) &&
                              (value.status === 'finished_successfully' || value.end_turn === true)) {
                            return true;
                          }
                          var path = value.p;
                          var operation = value.o;
                          var patchValue = value.v;
                          if ((operation === 'replace' || operation === 'add' || operation === 'patch') &&
                              ((path === '/message/status' && patchValue === 'finished_successfully') ||
                               (path === '/message/end_turn' && patchValue === true))) {
                            return true;
                          }
                          var keys = Object.keys(value);
                          for (var keyIndex = 0; keyIndex < keys.length; keyIndex++) {
                            if (isTerminalPatch(value[keys[keyIndex]], depth + 1, keys[keyIndex])) return true;
                          }
                          return false;
                        };
                        for (var lineIndex = 0; lineIndex < dataLines.length; lineIndex++) {
                          var dataLine = dataLines[lineIndex].trim();
                          if (dataLine.indexOf('data:') !== 0) continue;
                          var dataPayload = dataLine.slice(5).trim();
                          if (dataPayload === '[DONE]') {
                            hasTerminalMarker = true;
                            break;
                          }
                          if (!dataPayload) continue;
                          try {
                            if (isTerminalPatch(JSON.parse(dataPayload), 0)) {
                              hasTerminalMarker = true;
                              break;
                            }
                          } catch (_) {}
                        }
                        if (hasTerminalMarker &&
                            captureGeneration === Number(state.capture_generation || 0)) {
                          completed = true;
                          var hasSemanticContractMarkers =
                              captured.indexOf('intent_class') >= 0 &&
                              captured.indexOf('operations') >= 0;
                          if (hasSemanticContractMarkers) {
                            state.semantic_sse = captured;
                            state.semantic_sse_at = Date.now();
                            state.semantic_sse_complete = true;
                            state.semantic_sse_complete_at = Date.now();
                          }
                          state.latest_sse = captured;
                          state.latest_sse_at = Date.now();
                          state.latest_sse_complete = true;
                          state.latest_sse_complete_at = Date.now();
                          try {
                            var terminalCancel = reader.cancel();
                            if (terminalCancel && typeof terminalCancel.catch === 'function') {
                              terminalCancel.catch(function() {});
                            }
                          } catch (_) {}
                          break;
                        }
                        // Keep the capture bounded even if a provider response
                        // is unexpectedly large. A truncated stream is never
                        // marked complete and therefore cannot be accepted.
                        if (accepted.byteLength < incoming.byteLength ||
                            capturedBytes >= $chatGPTSseCaptureByteLimit) {
                          try { await reader.cancel(); } catch (_) {}
                          break;
                        }
                      }
                      if (completed) captured += decoder.decode();
                      if (captureGeneration === Number(state.capture_generation || 0)) {
                        state.semantic_sse_capture_limit_reached =
                            !completed && capturedBytes >= $chatGPTSseCaptureByteLimit;
                        state.latest_sse_capture_limit_reached =
                            !completed && capturedBytes >= $chatGPTSseCaptureByteLimit;
                        var hasSemanticContractMarkers =
                            captured.indexOf('intent_class') >= 0 &&
                            captured.indexOf('operations') >= 0;
                        if (hasSemanticContractMarkers) {
                          state.semantic_sse = captured;
                          state.semantic_sse_at = Date.now();
                          state.semantic_sse_complete = completed;
                          state.semantic_sse_complete_at =
                              completed ? Date.now() : 0;
                        }
                        state.latest_sse = captured;
                        state.latest_sse_at = Date.now();
                        state.latest_sse_complete_at = completed ? Date.now() : 0;
                        state.latest_sse_complete = completed;
                      }
                      record(
                        'fetch-response-meta',
                        method,
                        url,
                        response.status,
                        response.ok,
                        inspectResponseText(captured, response.headers && response.headers.get
                          ? response.headers.get('content-type')
                          : '')
                      );
                    } catch (_) {
                      try { await reader.cancel(); } catch (_) {}
                    }
                  })();
                }
              }
            } catch (_) {}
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
    if (!doc || !doc.querySelectorAll || candidates.length >= 3 || depth > 1) return;
    searchedRootCount += 1;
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
      for (var j = 0; j < Math.min(frames.length, 3) && candidates.length < 3; j++) {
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
          messageCount: decoded['count'] is num
              ? (decoded['count'] as num).toInt()
              : null,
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
  static String? extractChatGPTJsonFromText(String bodyText) {
    return _extractChatGPTJsonFromBodyText(bodyText);
  }

  @visibleForTesting
  static bool shouldStartFreshChatGPTConversationAfterClassification(
    String provider,
    String interactionKind,
    bool classificationConversationPendingReset,
  ) {
    return provider == 'chatgpt' &&
        interactionKind != 'semantic_admission' &&
        classificationConversationPendingReset;
  }

  @visibleForTesting
  static bool shouldStartFreshChatGPTConversationBeforeSemanticAdmission(
    String provider,
    String interactionKind,
  ) {
    return provider == 'chatgpt' && interactionKind == 'semantic_admission';
  }

  @visibleForTesting
  static bool shouldUseLatestSseForSemanticAdmission({
    required bool semanticBufferAvailable,
    required bool semanticStreamComplete,
    required bool latestStreamComplete,
  }) {
    return !semanticBufferAvailable ||
        (latestStreamComplete && !semanticStreamComplete);
  }

  @visibleForTesting
  static bool shouldDeferChatGPTNetworkPayloadTransfer({
    required bool streamComplete,
    required bool captureLimitReached,
  }) {
    return !streamComplete && !captureLimitReached;
  }

  @visibleForTesting
  static bool isChatGPTSseCaptureLimitFailure({
    required int capturedLength,
    required int captureLimit,
    required bool streamComplete,
    required bool captureLimitFlag,
  }) {
    return captureLimitFlag ||
        (!streamComplete && capturedLength >= captureLimit);
  }

  @visibleForTesting
  static bool isChatGPTNetworkPayloadTransferComplete(
    int transferredLength,
    int totalLength,
  ) {
    return totalLength >= 0 && transferredLength == totalLength;
  }

  @visibleForTesting
  static bool isChatGPTNetworkCaptureGenerationCurrent(
    int capturedGeneration,
    int activeGeneration,
  ) {
    return capturedGeneration == activeGeneration;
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
      // Preserve the provider's complete assistant text, including the
      // request-specific BEGIN/END framing markers. The backend validates
      // those markers against the outer request ID before parsing JSON.
      // Returning extractChatGPTJsonFromSse here would strip the framing and
      // make a valid correlated response fail closed at the backend boundary.
      final extracted = extractChatGPTResponseFromSse(semanticSse);
      if (extracted != null && extracted.trim().isNotEmpty) {
        final restored = restoreMissingChatGPTSemanticBeginMarker(extracted);
        if (restored == null) {
          debugPrint(
            'CHATGPT SEMANTIC BEGIN RECOVERY REJECT '
            'reason=${inspectChatGPTSemanticBeginRecovery(extracted)} '
            'shape=${inspectChatGPTSemanticCandidateShape(extracted)}',
          );
        }
        return restored ?? extracted;
      }
    }

    if (latestSse is String && latestSse.trim().isNotEmpty) {
      final extracted = extractChatGPTResponseFromSse(
        latestSse,
        allowNonJsonStringFragments:
            interactionKind == 'chat' || interactionKind == 'question',
      );
      if (extracted != null && extracted.trim().isNotEmpty) {
        if (interactionKind == 'semantic_admission') {
          final restored = restoreMissingChatGPTSemanticBeginMarker(extracted);
          if (restored == null) {
            debugPrint(
              'CHATGPT SEMANTIC BEGIN RECOVERY REJECT '
              'source=latest_sse '
              'reason=${inspectChatGPTSemanticBeginRecovery(extracted)} '
              'shape=${inspectChatGPTSemanticCandidateShape(extracted)}',
            );
          }
          return restored ?? extracted;
        }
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
  static bool isChatGPTSseTerminal(String sseText) {
    bool hasTerminalMetadata(dynamic value) {
      if (value is! Map) return false;
      final author = value['author'];
      final role = author is Map ? author['role'] : null;
      return (role == 'assistant' || role == null) &&
          (value['status'] == 'finished_successfully' ||
              value['end_turn'] == true);
    }

    bool hasExplicitTerminalPatch(dynamic value, [int depth = 0]) {
      if (depth > 32) return false;
      if (value is List) {
        return value.any((item) => hasExplicitTerminalPatch(item, depth + 1));
      }
      if (value is! Map) return false;
      final path = value['p'];
      final operation = value['o'];
      final patchValue = value['v'];
      final validOperation = operation is String &&
          (operation == 'replace' ||
              operation == 'add' ||
              operation == 'patch');
      if ((path == '/message/status' &&
              validOperation &&
              patchValue == 'finished_successfully') ||
          (path == '/message/end_turn' && validOperation && patchValue == true)) {
        return true;
      }
      return value.entries.any(
        (entry) => hasExplicitTerminalPatch(entry.value, depth + 1),
      );
    }

    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      final payload = line.substring(5).trim();
      if (payload == '[DONE]') return true;
      if (payload.isEmpty) continue;
      try {
        final decoded = jsonDecode(payload);
        if (decoded is Map) {
          // Current event root and direct message envelope are legitimate.
          if (hasTerminalMetadata(decoded) ||
              hasTerminalMetadata(decoded['message'])) {
            return true;
          }
          // A wrapped message is legitimate only for a top-level message event.
          final operation = decoded['o'];
          final path = decoded['p'];
          final eventValue = decoded['v'];
          if (path == '' &&
              operation is String &&
              (operation == 'add' ||
                  operation == 'replace' ||
                  operation == 'patch') &&
              eventValue is Map &&
              hasTerminalMetadata(eventValue['message'])) {
            return true;
          }
        }
        if (hasExplicitTerminalPatch(decoded)) return true;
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
    int? jsonErrorOffset;
    String? jsonErrorCategory;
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
    } on FormatException catch (error) {
      // Keep diagnostics structural: never include source text or exception text.
      jsonErrorOffset = error.offset;
      jsonErrorCategory = 'format_exception';
    } catch (_) {
      jsonErrorCategory = 'non_format_exception';
    }
    final normalizedPlanningJson =
        extractChatGPTPlanningJsonFromText(response);
    final trimmedResponse = response.trimLeft();
    return 'CHATGPT PLANNING CANDIDATE DIAGNOSTICS ${jsonEncode({
      'response_bytes': utf8.encode(response).length,
      'json_error_category': jsonErrorCategory,
      'json_error_offset': jsonErrorOffset,
      'first_non_whitespace_code_unit':
          trimmedResponse.isEmpty ? null : trimmedResponse.codeUnitAt(0),
      'opening_brace_count': '{'.allMatches(response).length,
      'closing_brace_count': '}'.allMatches(response).length,
      'stream_complete': streamComplete,
      'network_acceptable': networkAcceptable,
      'json_parseable': jsonParseable,
      'json_type': jsonType,
      'json_keys': ?keys,
      'planning_envelope_extracted': normalizedPlanningJson != null,
      'has_schema_version_token': response.contains('"schema_version"'),
      'has_plan_id_token': response.contains('"plan_id"'),
      'has_mission_id_token': response.contains('"mission_id"'),
      'starts_with_json_object': response.trimLeft().startsWith('{'),
      'starts_with_markdown_fence': response.trimLeft().startsWith('```'),
    })}';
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
    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      dataLineCount++;
      final payload = line.substring(5).trim();
      lastDataPayloadLength = payload.length;
      if (payload.isEmpty) continue;
      if (payload == '[DONE]') {
        doneMarkerCount++;
        continue;
      }
      try {
        jsonDecode(payload);
        validJsonDataLineCount++;
      } catch (_) {
        invalidJsonDataLineCount++;
      }
    }
    final responseExtracted = extractChatGPTResponseFromSse(
      sseText,
      allowNonJsonStringFragments:
          interactionKind == 'chat' || interactionKind == 'question',
    );
    final semanticExtracted = extractChatGPTJsonFromSse(sseText);
    final extracted = interactionKind == 'semantic_admission'
        ? semanticExtracted
        : responseExtracted;
    final terminal = isChatGPTSseTerminal(sseText);
    final summary = <String, Object>{
      'interaction_kind': interactionKind,
      'capture_chars': sseText.length,
      'capture_bytes': utf8.encode(sseText).length,
      'at_capture_limit':
          utf8.encode(sseText).length >= chatGPTSseCaptureByteLimit,
      'capture_complete': captureComplete,
      'terminal_marker_seen': terminal,
      'done_marker_count': doneMarkerCount,
      'data_line_count': dataLineCount,
      'valid_json_data_line_count': validJsonDataLineCount,
      'invalid_json_data_line_count': invalidJsonDataLineCount,
      'last_data_payload_chars': lastDataPayloadLength,
      'ends_with_line_boundary':
          sseText.endsWith('\n') || sseText.endsWith('\r'),
      'extractor_response_chars': extracted?.length ?? 0,
      'response_extractor_response_chars': responseExtracted?.length ?? 0,
      'semantic_extractor_response_chars': semanticExtracted?.length ?? 0,
      'semantic_contract_candidate_found': semanticExtracted != null,
    };
    return 'CHATGPT SSE CAPTURE DIAGNOSTICS ${jsonEncode(summary)}';
  }

  @visibleForTesting
  static String inspectChatGPTChatDeltaReconstruction(String sseText) {
    var dataLineCount = 0;
    var stringEventCount = 0;
    var stringFragmentsEligible = 0;
    var assistantTextPatchCount = 0;
    var nestedPatchBatchCount = 0;
    var terminalPatchCount = 0;
    final output = StringBuffer();
    final assistantContentPatchSeen = <bool>[false];

    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      dataLineCount++;
      final payload = line.substring(5).trim();
      if (payload.isEmpty || payload == '[DONE]') continue;
      dynamic decoded;
      try {
        decoded = jsonDecode(payload);
      } catch (_) {
        continue;
      }
      if (decoded is String) {
        stringEventCount++;
        if (assistantContentPatchSeen.first) stringFragmentsEligible++;
      } else if (decoded is Map) {
        final value = decoded['v'];
        final operation = decoded['o'];
        final path = decoded['p'];
        if (value is List && value.every((patch) =>
            patch is Map && patch.containsKey('p') && patch.containsKey('o'))) {
          nestedPatchBatchCount++;
          if (value.any((patch) => patch is Map &&
              (patch['p'] == '/message/status' || patch['p'] == '/message/end_turn') &&
              patch['o'] == 'replace')) {
            terminalPatchCount++;
          }
        }
        if ((operation == 'append' || operation == 'replace') &&
            path is String && path.startsWith('/message/content/')) {
          assistantTextPatchCount++;
        }
      }
      _appendChatGPTAssistantResponseStrings(
        decoded,
        output,
        allowNonJsonStringFragments: true,
        assistantContentPatchSeen: assistantContentPatchSeen,
      );
    }
    return 'CHATGPT CHAT DELTA RECONSTRUCTION ${jsonEncode({
      'capture_chars': sseText.length,
      'data_line_count': dataLineCount,
      'string_event_count': stringEventCount,
      'string_fragments_eligible_after_content_patch': stringFragmentsEligible,
      'assistant_content_patch_count': assistantTextPatchCount,
      'nested_patch_batch_count': nestedPatchBatchCount,
      'terminal_patch_batch_count': terminalPatchCount,
      'assistant_content_patch_seen': assistantContentPatchSeen.first,
      'reconstructed_chars': output.length,
    })}';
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
      try { decoded = jsonDecode(payload); } catch (_) {
        events.add({'kind': 'unparsed', 'bytes': payload.length}); continue;
      }
      events.add(_summarizeChatGPTPlanningEvent(decoded));
    }
    final label = switch (interactionKind) {
      'semantic_admission' => 'CHATGPT SEMANTIC SSE DIAGNOSTICS',
      'chat' => 'CHATGPT CHAT SSE DIAGNOSTICS',
      'question' => 'CHATGPT QUESTION SSE DIAGNOSTICS',
      _ => 'CHATGPT PLANNING SSE DIAGNOSTICS',
    };
    return '$label ${jsonEncode({
      'interaction_kind': interactionKind,
      'event_count': events.length,
      'events': events,
    })}';
  }

  static Map<String, dynamic> _summarizeChatGPTPlanningEvent(dynamic value) {
    if (value is! Map) return {'kind': 'non_object', 'value_type': value.runtimeType.toString()};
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
      summary['has_prompt_markers'] = _containsPlanningPromptMarkers(jsonEncode(patchValue));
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
    return 'min_context_capacity=${values.join(',')}';
  }
  @visibleForTesting
  static String? extractChatGPTResponseFromSse(
    String sseText, {
    bool allowNonJsonStringFragments = false,
  }) {
    final raw = sseText.trim();
    if (raw.isEmpty) return null;
    final collectedText = StringBuffer();
    final assistantContentPatchSeen = <bool>[false];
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
      _appendChatGPTAssistantResponseStrings(
        decoded,
        collectedText,
        allowNonJsonStringFragments: allowNonJsonStringFragments,
        assistantContentPatchSeen: assistantContentPatchSeen,
      );
    }
    final value = collectedText.toString().trim();
    return value.isEmpty ? null : value;
  }

  static void _appendChatGPTAssistantResponseStrings(
    dynamic value,
    StringBuffer output, {
    bool allowNonJsonStringFragments = false,
    required List<bool> assistantContentPatchSeen,
  }) {
    if (value is String) {
      // Some ChatGPT SSE snapshots serialize subsequent content deltas as
      // JSON strings instead of patch objects. By default, accept those only
      // while reconstructing an incomplete JSON envelope. CHAT/QUESTION can
      // opt into collecting all such deltas after an assistant content patch.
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
      if (allowNonJsonStringFragments) {
        // CHAT/QUESTION answers can stream as serialized string deltas after
        // the first assistant content patch. Continue collecting those deltas
        // even if the accumulated prefix happens to become valid JSON midway
        // through the stream; otherwise the final answer is silently truncated.
        if (assistantContentPatchSeen.first) output.write(value);
        return;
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
        _appendChatGPTAssistantResponseStrings(
          nested,
          output,
          allowNonJsonStringFragments: allowNonJsonStringFragments,
          assistantContentPatchSeen: assistantContentPatchSeen,
        );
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
      for (final patch in patchValue) {
        _appendChatGPTAssistantResponseStrings(
          patch,
          output,
          allowNonJsonStringFragments: allowNonJsonStringFragments,
          assistantContentPatchSeen: assistantContentPatchSeen,
        );
      }
      return;
    }
    if (operation == 'add') {
      _appendChatGPTAssistantResponseStrings(
        patchValue,
        output,
        allowNonJsonStringFragments: allowNonJsonStringFragments,
        assistantContentPatchSeen: assistantContentPatchSeen,
      );
      return;
    }
    // Some ChatGPT CHAT/QUESTION streams emit subsequent text chunks as
    // {"v":"..."} records without JSON-patch operation/path metadata.
    // Accept that shape only after an assistant content patch has established
    // the active response, and only on the response-only extraction path.
    if (allowNonJsonStringFragments &&
        assistantContentPatchSeen.first &&
        operation == null &&
        path == null &&
        patchValue is String) {
      output.write(patchValue);
      return;
    }
    if (operation == 'patch' && patchValue is List) {
      for (final patch in patchValue) {
        _appendChatGPTAssistantResponseStrings(
          patch,
          output,
          allowNonJsonStringFragments: allowNonJsonStringFragments,
          assistantContentPatchSeen: assistantContentPatchSeen,
        );
      }
      return;
    }
    if (operation == 'append' || operation == 'replace') {
      if (path is String && path.startsWith('/message/content/')) {
        assistantContentPatchSeen.first = true;
        // ChatGPT emits both incremental append deltas and replacement
        // snapshots. Treating a replacement as another delta corrupts the
        // payload (and can leave the planner with a truncated/non-JSON
        // candidate). A replacement supersedes the accumulated content.
        if (operation == 'replace') output.clear();
        if (patchValue is String) {
          output.write(patchValue);
        } else {
          _appendChatGPTAssistantResponseStrings(
            patchValue,
            output,
            allowNonJsonStringFragments: allowNonJsonStringFragments,
            assistantContentPatchSeen: assistantContentPatchSeen,
          );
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
          if (parts.any((part) => part is String)) {
            assistantContentPatchSeen.first = true;
          }
          for (final part in parts) {
            if (part is String) output.write(part);
          }
          return;
        }
        if (content['text'] is String) {
          assistantContentPatchSeen.first = true;
          output.write(content['text']);
        }
      }
    }
  }
  @visibleForTesting
  static String? extractChatGPTJsonFromSse(String sseText) {
    final raw = sseText.trim();
    if (raw.isEmpty) return null;

    // ChatGPT capture is transport-agnostic: semantic_sse may contain a
    // conventional SSE body, a raw XHR/fetch response, or JSON containing
    // streamed text. Parse all supported representations through the same
    // semantic contract instead of assuming every capture is line-framed SSE.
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
        collectedText.write(payload);
        continue;
      }

      final candidate = _findSemanticJson(decoded);
      if (candidate != null) return candidate;

      _appendSemanticStrings(decoded, collectedText);
      final streamedCandidate =
          _extractSemanticJsonObjectFromText(collectedText.toString());
      if (streamedCandidate != null) return streamedCandidate;
    }

    final framedCandidate =
        _extractSemanticJsonObjectFromText(collectedText.toString());
    if (framedCandidate != null) return framedCandidate;

    // The network probe also stores raw XHR/fetch bodies. Those bodies do not
    // necessarily contain "data:" records, so inspect the captured body
    // directly before declaring semantic extraction unsuccessful.
    try {
      final decodedRaw = jsonDecode(raw);
      final decodedCandidate = _findSemanticJson(decodedRaw);
      if (decodedCandidate != null) return decodedCandidate;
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
      raw.replaceAll(r'\\n', '\\n').replaceAll(r'\\r', '\\r'),
    ];

    for (final candidateText in rawCandidates) {
      final candidate = _extractSemanticJsonFromEncodedText(candidateText);
      if (candidate != null) return candidate;
    }

    return null;
  }

  static String? _findSemanticJson(dynamic value) {
    if (value is Map) {
      if (value.containsKey('intent_class') &&
          value.containsKey('operations')) {
        try {
          if (!_isSemanticTemplateCandidate(value)) {
            return jsonEncode(value);
          }
        } catch (_) {}
      }
      for (final nested in value.values) {
        final candidate = _findSemanticJson(nested);
        if (candidate != null) return candidate;
      }
    } else if (value is List) {
      for (final nested in value) {
        final candidate = _findSemanticJson(nested);
        if (candidate != null) return candidate;
      }
    } else if (value is String) {
      return _extractSemanticJsonFromEncodedText(value);
    }
    return null;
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
        for (final patch in patchValue) {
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
    var candidateText = text;

    for (var pass = 0; pass < 5; pass++) {
      final direct = _extractSemanticJsonObjectFromText(candidateText);
      if (direct != null) return direct;

      try {
        final decoded = jsonDecode(candidateText);
        if (decoded is Map || decoded is List) {
          final nested = _findSemanticJson(decoded);
          if (nested != null) return nested;
        }
        if (decoded is String && decoded != candidateText) {
          candidateText = decoded;
          continue;
        }
      } catch (_) {}

      final normalized = candidateText.replaceAll(r'\"', '"');
      if (normalized == candidateText) break;
      candidateText = normalized;
    }

    return _extractSemanticJsonObjectFromText(candidateText);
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
,
    ).hasMatch(candidate);
    final prefixClass = candidate.isEmpty
        ? 'empty'
        : candidate.startsWith('{')
            ? 'object'
            : candidate.startsWith('[')
                ? 'array'
                : candidate.startsWith('"')
                    ? 'quoted_string'
                    : candidate.startsWith('MYAGENT_')
                        ? 'marker'
                        : 'other';
    return jsonEncode({
      'candidate_chars': candidate.length,
      'prefix_class': prefixClass,
      'first_object_offset': firstObject >= 0 ? firstObject : null,
      'chars_before_first_object': firstObject >= 0 ? firstObject : null,
      'end_marker_present': endMarkerIndex >= 0,
      'end_marker_terminal_valid': terminalEnd,
      'chars_after_end_marker': endMarkerIndex >= 0
          ? candidate.length - endMarkerIndex -
              'MYAGENT_SEMANTIC_END_'.length
          : null,
    });
  }

  /// Reports only the failure category for guarded semantic frame recovery.
  /// Never includes provider response content or the marker token in diagnostics.
  @visibleForTesting
  static String inspectChatGPTSemanticBeginRecovery(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty) return 'empty_candidate';
    if (candidate.contains('MYAGENT_SEMANTIC_BEGIN_')) {
      return 'begin_marker_already_present';
    }
    final end = RegExp(r'MYAGENT_SEMANTIC_END_([a-f0-9]{20})\s*$')
        .firstMatch(candidate);
    if (end == null) {
      return candidate.contains('MYAGENT_SEMANTIC_END_')
          ? 'end_marker_not_terminal_or_invalid_token'
          : 'end_marker_missing';
    }
    final jsonCandidate = candidate.substring(0, end.start).trim();
    if (!jsonCandidate.startsWith('{')) return 'json_body_not_object';
    try {
      final decoded = jsonDecode(jsonCandidate);
      if (decoded is! Map) return 'json_body_not_object';
      if (!decoded.containsKey('intent_class') ||
          !decoded.containsKey('operations')) {
        return 'required_semantic_fields_missing';
      }
      if (_isSemanticTemplateCandidate(decoded)) return 'template_rejected';
    } catch (_) {
      return 'invalid_json_body';
    }
    return 'eligible';
  }

  /// Recovers a missing BEGIN marker only for a complete, valid semantic
  /// envelope with a terminal 20-hex END token. Backend correlation remains
  /// authoritative; this helper does not change the END token.
  @visibleForTesting
  static String? restoreMissingChatGPTSemanticBeginMarker(String response) {
    if (inspectChatGPTSemanticBeginRecovery(response) != 'eligible') {
      return null;
    }
    final candidate = response.trim();
    final end = RegExp(r'MYAGENT_SEMANTIC_END_([a-f0-9]{20})\s*$')
        .firstMatch(candidate);
    if (end == null) return null;
    final jsonCandidate = candidate.substring(0, end.start).trim();
    if (!jsonCandidate.startsWith('{')) return null;
    try {
      final decoded = jsonDecode(jsonCandidate);
      if (decoded is! Map ||
          !decoded.containsKey('intent_class') ||
          !decoded.containsKey('operations') ||
          _isSemanticTemplateCandidate(decoded)) {
        return null;
      }
    } catch (_) {
      return null;
    }
    final token = end.group(1)!;
    return 'MYAGENT_SEMANTIC_BEGIN_$token\n$jsonCandidate\n'
        'MYAGENT_SEMANTIC_END_$token';
  }
  @visibleForTesting
  static bool isAcceptableChatGPTNetworkSemanticResponse(String response) {
    final candidate = response.trim();
    final hasBeginMarker = candidate.contains('MYAGENT_SEMANTIC_BEGIN_');
    final hasEndMarker = candidate.contains('MYAGENT_SEMANTIC_END_');
    String? rejectionReason;

    if (candidate.isEmpty) {
      rejectionReason = 'empty_candidate';
    } else if (_looksLikeInternalPromptEcho(candidate)) {
      rejectionReason = 'internal_prompt_echo';
    } else if (_looksLikeTransientProviderState(candidate)) {
      rejectionReason = 'transient_provider_state';
    }

    // Semantic admission is an internal JSON contract, not a user-visible
    // answer. Do not run it through the generic visible-text predicate,
    // which rejects JSON-only/internal envelopes. Preserve the original
    // frame for the backend's request-token correlation check.
    final lines = candidate
        .split('\n')
        .map(
          (line) => line.endsWith('\r')
              ? line.substring(0, line.length - 1)
              : line,
        )
        .toList();
    final begin = lines.isNotEmpty
        ? RegExp(r'^MYAGENT_SEMANTIC_BEGIN_([a-f0-9]{20})$')
            .firstMatch(lines.first)
        : null;
    final end = lines.length >= 3
        ? RegExp(r'^MYAGENT_SEMANTIC_END_([a-f0-9]{20})$')
            .firstMatch(lines.last)
        : null;
    String jsonCandidate = candidate;

    if (rejectionReason == null && (hasBeginMarker || hasEndMarker)) {
      if (begin == null || end == null || lines.length < 3) {
        rejectionReason = 'semantic_frame_malformed';
      } else if (begin.group(1) != end.group(1)) {
        rejectionReason = 'semantic_marker_token_mismatch';
      } else {
        jsonCandidate = lines.sublist(1, lines.length - 1).join('\n').trim();
        if (jsonCandidate.isEmpty) {
          rejectionReason = 'semantic_json_empty';
        }
      }
    } else if (rejectionReason == null) {
      rejectionReason = 'semantic_frame_missing';
    }

    dynamic decoded;
    if (rejectionReason == null) {
      try {
        decoded = jsonDecode(jsonCandidate);
      } catch (_) {
        rejectionReason = 'semantic_json_invalid';
      }
    }
    if (rejectionReason == null && decoded is! Map) {
      rejectionReason = 'semantic_json_not_object';
    }
    if (rejectionReason == null &&
        (!decoded.containsKey('intent_class') ||
            !decoded.containsKey('operations'))) {
      rejectionReason = 'semantic_required_fields_missing';
    }
    if (rejectionReason == null && _isSemanticTemplateCandidate(decoded)) {
      rejectionReason = 'semantic_template_candidate';
    }

    if (rejectionReason != null) {
      // Metadata-only diagnostics: never log provider content or user prompts.
      debugPrint(
        'CHATGPT SEMANTIC VALIDATION REJECT '
        'reason=' + rejectionReason +
        ' chars=' + candidate.length.toString() +
        ' begin_marker=' + hasBeginMarker.toString() +
        ' end_marker=' + hasEndMarker.toString() +
        ' frame_matched=' + (begin != null && end != null).toString() +
        ' json_chars=' + jsonCandidate.length.toString(),
      );
      return false;
    }
    return true;
  }

  @visibleForTesting
  static bool isAcceptableChatGPTNetworkResponse(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty || !_containsUserVisibleAnswerText(candidate)) {
      return false;
    }
    // A real macOS E2E captured only the tail of an image-generation prompt,
    // e.g. {", appetizing, ... no text, no letters, no watermark."}. This is
    // malformed prompt metadata rather than a user-facing answer. Fail closed
    // instead of marking such a fragment as a successful CHAT/QUESTION result.
    final looksLikeOrphanedImagePromptTail =
        RegExp(r'''^\{\s*["']\s*,''').hasMatch(candidate) &&
        RegExp(r'\b(no text|no letters|no watermark)\b',
                caseSensitive: false)
            .hasMatch(candidate);
    if (looksLikeOrphanedImagePromptTail) return false;
    if (_looksLikeInternalPromptEcho(candidate)) return false;
    if (_looksLikeTransientProviderState(candidate)) return false;

    // Internal routing sentinels are control-plane data, not provider answers.
    // Reject the exact known sentinel shape so a skipped mainline path cannot
    // be published as a successful CHAT/QUESTION result.
    try {
      final decoded = jsonDecode(candidate);
      if (decoded is Map &&
          decoded.length == 1 &&
          decoded['skipped_mainline'] == true) {
        return false;
      }
    } on FormatException {
      // Ordinary prose is not expected to be JSON.
    }
    return true;
  }

  // A transport capture can be non-empty while containing only a stray
  // punctuation token (for example "." from an incomplete SSE delta). Such a
  // token is not a user-visible answer and must never complete CHAT/QUESTION.
  static bool _containsUserVisibleAnswerText(String value) {
    // Exclude punctuation ranges before checking script ranges. The broad
    // Arabic block includes U+061F (Arabic question mark), which is not text.
    final withoutPunctuation = value.replaceAll(
      RegExp(
        r'[\u0600-\u060F\u061B-\u061F\u066A-\u066D\u06D4'
        r'\u2000-\u206F\u2E00-\u2E7F\u3000-\u303F'
        r'\uFE10-\uFE1F\uFE30-\uFE4F]',
      ),
      '',
    );
    return RegExp(
      r'[A-Za-z0-9\u00C0-\u024F\u0400-\u04FF'
      r'\u0620-\u0669\u066E-\u06D3\u06D5-\u06FF'
      r'\u0750-\u077F\u08A0-\u08FF\u4E00-\u9FFF]',
    ).hasMatch(withoutPunctuation);
  }
  @visibleForTesting
  static bool isAcceptableResponseOnlyInteraction(String response) {
    // Natural-language responses are not Action envelopes. Validate basic
    // capture quality here, without requiring an "actions" array or granting
    // the response any Workspace mutation capability.
    return isAcceptableChatGPTNetworkResponse(response);
  }

  @visibleForTesting
  static bool isAcceptableChatGPTExecutionResponse(
    String response,
    bool streamComplete,
  ) {
    // Execution responses must be complete canonical Action envelopes. A
    // completed provider stream or stable DOM string alone is not evidence
    // that the response can be executed.
    if (!streamComplete || !isAcceptableChatGPTNetworkResponse(response)) {
      return false;
    }

    try {
      final decoded = jsonDecode(response.trim());
      if (decoded is! Map || decoded['actions'] is! List) return false;
      final actions = decoded['actions'] as List;
      if (actions.isEmpty) return false;
      return actions.every((action) =>
          action is Map &&
          action['name'] is String &&
          (action['name'] as String).trim().isNotEmpty &&
          action['parameters'] is Map);
    } catch (_) {
      return false;
    }
  }

  @visibleForTesting
  static String? extractChatGPTProjectPlanningFrameBody(String response) {
    final candidate = response.trim();
    final match = RegExp(
      r'^MYAGENT_PROJECT_BEGIN_([a-f0-9]{20})\r?\n([\s\S]+?)\r?\nMYAGENT_PROJECT_END_([a-f0-9]{20})$',
    ).firstMatch(candidate);
    if (match == null || match.group(1) != match.group(3)) return null;
    final body = match.group(2)?.trim();
    return body == null || body.isEmpty ? null : body;
  }

  @visibleForTesting
  static String? extractChatGPTPlanningJsonFromText(String text) {
    final candidate = text.trim();
    final normalizedCandidate = candidate.toLowerCase();
    if (candidate.isEmpty ||
        _looksLikeInternalPromptEcho(candidate) ||
        _looksLikeTransientProviderState(candidate) ||
        normalizedCandidate.contains('myagent generic project planner') ||
        normalizedCandidate.contains('"required_shape"')) {
      return null;
    }

    const requiredFields = <String>[
      'schema_version',
      'plan_id',
      'mission_id',
      'project_id',
      'workspace_id',
      'project_intent',
    ];

    bool isPlanningEnvelope(dynamic value) {
      if (value is! Map) return false;
      if (value['schema_version'] != '1') return false;
      return requiredFields.every(value.containsKey);
    }

    try {
      final decoded = jsonDecode(candidate);
      if (isPlanningEnvelope(decoded)) return jsonEncode(decoded);
    } catch (_) {
      // A single JSON object may be surrounded by Markdown or explanatory
      // text. The balanced scan below only admits the required envelope.
    }

    final validObjects = <String>[];
    for (var start = candidate.indexOf('{');
        start >= 0;
        start = candidate.indexOf('{', start + 1)) {
      var depth = 0;
      var inString = false;
      var escaped = false;

      for (var index = start; index < candidate.length; index++) {
        final character = String.fromCharCode(candidate.codeUnitAt(index));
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
        } else if (character == '{') {
          depth++;
        } else if (character == '}') {
          depth--;
          if (depth == 0) {
            final jsonObject = candidate.substring(start, index + 1);
            try {
              final decoded = jsonDecode(jsonObject);
              if (isPlanningEnvelope(decoded)) {
                validObjects.add(jsonEncode(decoded));
              }
            } catch (_) {
              // Ignore malformed brace-delimited candidates.
            }
            break;
          }
        }
      }
    }

    // Ambiguity is about occurrences, not just distinct payload values:
    // two copies of the same valid envelope are still two candidate plans.
    if (validObjects.length == 1) return validObjects.single;
    // Some WebView/provider paths expose the assistant's JSON as an escaped
    // string rather than decoded content. Retry only when no valid envelope
    // was found in the original text; multiple valid envelopes remain
    // ambiguous and fail closed.
    if (validObjects.isNotEmpty) return null;
    final unescapedCandidate = candidate.replaceAll(r'\"', '"');
    if (unescapedCandidate != candidate) {
      return extractChatGPTPlanningJsonFromText(unescapedCandidate);
    }
    return null;
  }

  @visibleForTesting
  static bool isAcceptableChatGPTPlanningNetworkResponse(String response) {
    final candidate = response.trim();
    if (candidate.isEmpty ||
        _looksLikeInternalPromptEcho(candidate) ||
        _looksLikeTransientProviderState(candidate)) {
      return false;
    }

    final framedBody = extractChatGPTProjectPlanningFrameBody(candidate);
    if (framedBody == null) return false;
    final normalized = extractChatGPTPlanningJsonFromText(framedBody);
    if (normalized == null) return false;

    try {
      final decoded = jsonDecode(normalized);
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
      // WebView composer placeholders are UI state, not provider answers.
      'please enter your message',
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
  // The preferred semantic buffer is populated only when the capture
  // contains both contract markers. If it is empty, transfer the completed
  // generic capture too: a completed non-semantic response must be diagnosed
  // promptly instead of being mistaken for a missing network stream.
  const semanticBuffer = semanticMode && probe &&
      typeof probe.semantic_sse === "string" ? probe.semantic_sse : "";
  const latestBuffer = probe && typeof probe.latest_sse === "string"
      ? probe.latest_sse : "";
  // A semantic candidate can be populated before the generic stream reaches
  // its terminal event. If the generic request is now complete but the
  // semantic-specific flag is not, prefer the completed request-scoped stream
  // rather than polling forever on the stale/incomplete semantic buffer.
  const semanticUsesLatest = semanticMode && (
      semanticBuffer.length === 0 ||
      (probe && probe.latest_sse_complete === true &&
       probe.semantic_sse_complete !== true)
  );
  const semanticText = semanticMode
      ? (semanticUsesLatest ? latestBuffer : semanticBuffer)
      : "";
  const latestText = latestBuffer;
  const semanticComplete = probe && (
      semanticUsesLatest
        ? probe.latest_sse_complete === true
        : probe.semantic_sse_complete === true
  );
  const latestComplete = probe && probe.latest_sse_complete === true;
  // Only transfer the full SSE buffer after the page-side reader confirms
  // completion. Reassembling an ever-growing stream on every poll caused
  // repeated large bridge transfers and could dominate response latency.
  return JSON.stringify({
    semantic_sse: semanticComplete ? semanticText.slice(0, $chatGPTNetworkPayloadChunkSize) : "",
    semantic_sse_length: semanticText.length,
    semantic_buffer_length: semanticBuffer.length,
    semantic_sse_at: semanticMode && probe && probe.semantic_sse_at
        ? Number(probe.semantic_sse_at)
        : 0,
    latest_sse: latestComplete ? latestText.slice(0, $chatGPTNetworkPayloadChunkSize) : "",
    latest_sse_length: latestText.length,
    latest_sse_at: !semanticMode && probe && probe.latest_sse_at
        ? Number(probe.latest_sse_at)
        : 0,
    latest_sse_complete: probe && probe.latest_sse_complete === true,
    latest_sse_complete_at: probe && probe.latest_sse_complete_at
        ? Number(probe.latest_sse_complete_at)
        : 0,
    semantic_sse_complete: probe && probe.semantic_sse_complete === true,
    semantic_uses_latest: semanticUsesLatest,
    semantic_sse_complete_at: probe && probe.semantic_sse_complete_at
        ? Number(probe.semantic_sse_complete_at)
        : 0,
    latest_sse_capture_limit_reached:
        probe && probe.latest_sse_capture_limit_reached === true,
    semantic_sse_capture_limit_reached:
        probe && probe.semantic_sse_capture_limit_reached === true
  });
})();
''');
      final decoded = _decodeJavaScriptResult(result);
      if (decoded is Map<String, dynamic>) {
        final transferIsSemantic = interactionKind == 'semantic_admission';
        final semanticBufferLength = decoded['semantic_buffer_length'] is num
            ? (decoded['semantic_buffer_length'] as num).toInt()
            : 0;
        final useLatestForSemantic = transferIsSemantic &&
            (decoded['semantic_uses_latest'] == true ||
                shouldUseLatestSseForSemanticAdmission(
                  semanticBufferAvailable: semanticBufferLength > 0,
                  semanticStreamComplete:
                      decoded['semantic_sse_complete'] == true,
                  latestStreamComplete:
                      decoded['latest_sse_complete'] == true,
                ));
        final transferLengthKey = transferIsSemantic && !useLatestForSemantic
            ? 'semantic_sse_length'
            : 'latest_sse_length';
        final transferCompleteKey = transferIsSemantic && !useLatestForSemantic
            ? 'semantic_sse_complete'
            : 'latest_sse_complete';
        final transferLimitKey = transferIsSemantic && !useLatestForSemantic
            ? 'semantic_sse_capture_limit_reached'
            : 'latest_sse_capture_limit_reached';
        final capturedLength = decoded[transferLengthKey] is num
            ? (decoded[transferLengthKey] as num).toInt()
            : 0;
        // Treat the exact bounded-buffer size as a capture-limit failure
        // even if the page-side boolean was lost or stale during bridge transfer.
        // An incomplete stream at the configured cap cannot be parsed safely.
        final captureLimitReached = isChatGPTSseCaptureLimitFailure(
          capturedLength: capturedLength,
          captureLimit: chatGPTSseCaptureByteLimit,
          streamComplete: decoded[transferCompleteKey] == true,
          captureLimitFlag: decoded[transferLimitKey] == true,
        );
        if (captureLimitReached) {
          debugPrint(
            'CHATGPT SSE CAPTURE LIMIT REACHED '
            'kind=$interactionKind chars=$capturedLength '
            'limit=$chatGPTSseCaptureByteLimit '
            'flag=${decoded[transferLimitKey] == true} '
            'stream_complete=${decoded[transferCompleteKey] == true}',
          );
          return const _ChatGPTSemanticObservation(
            captured: true,
            failureReason: 'response_capture_limit',
          );
        }
        // Partial streams need only a metadata poll. Avoid copying/parsing
        // the whole buffer until the page-side reader marks it complete.
        if (shouldDeferChatGPTNetworkPayloadTransfer(
          streamComplete: decoded[transferCompleteKey] == true,
          captureLimitReached: decoded[transferLimitKey] == true,
        )) {
          return _ChatGPTSemanticObservation(
            captured: capturedLength > 0,
            streamComplete: false,
          );
        }
        // Reassemble semantic-admission SSE with bounded bridge returns. Keep
        // the original event framing intact by concatenating consecutive
        // slices from the page's captured buffer before running the parser.
        var streamTransferComplete = true;
        final transferField = interactionKind == 'semantic_admission' &&
                !useLatestForSemantic
            ? 'semantic_sse'
            : 'latest_sse';
        final transferLengthField = interactionKind == 'semantic_admission' &&
                !useLatestForSemantic
            ? 'semantic_sse_length'
            : 'latest_sse_length';
        final firstChunk = decoded[transferField];
        final totalLength = decoded[transferLengthField];
        if (firstChunk is String && totalLength is num) {
          final assembled = StringBuffer(firstChunk);
          var offset = firstChunk.length;
          while (offset < totalLength) {
            final chunkEnd = (offset + chatGPTNetworkPayloadChunkSize)
                .clamp(0, totalLength.toInt());
            final chunkResult = await controller.runJavaScriptReturningResult('''
(() => {
  const probe = window.__myagentNetworkRequestProbe;
  const preferred = probe && typeof probe.$transferField === "string"
      ? probe.$transferField : "";
  const value = preferred.length > 0 ? preferred :
      (probe && typeof probe.latest_sse === "string" ? probe.latest_sse : "");
  return JSON.stringify(value.slice($offset, $chunkEnd));
})();
''');
            final chunk = _decodeJavaScriptString(chunkResult);
            if (chunk == null || chunk.isEmpty) break;
            assembled.write(chunk);
            offset += chunk.length;
          }
          decoded[transferField] = assembled.toString();
          decoded[transferLengthField] = offset;
          streamTransferComplete =
              isChatGPTNetworkPayloadTransferComplete(
            offset,
            totalLength.toInt(),
          );
          if (!streamTransferComplete) {
            // A partially transferred stream must not be accepted merely
            // because its available suffix happens to contain a terminal
            // marker.
            decoded[interactionKind == 'semantic_admission'
                ? 'semantic_sse_complete'
                : 'latest_sse_complete'] = false;
          }
        }
        final sse = decoded['semantic_sse'];
        final sseAt = decoded['semantic_sse_at'];
        final latestSse = extractChatGPTLatestSseFromProbePayload(decoded);
        final latestSseAt = extractChatGPTLatestSseAtFromProbePayload(decoded);
        final semanticBufferAvailable =
            sse is String && sse.trim().isNotEmpty;
        final diagnosticSse = interactionKind == 'semantic_admission'
            ? (useLatestForSemantic || !semanticBufferAvailable ? latestSse : sse)
            : latestSse;
        final diagnosticCaptureComplete =
            interactionKind == 'semantic_admission'
                ? (useLatestForSemantic || !semanticBufferAvailable
                    ? decoded['latest_sse_complete'] == true
                    : decoded['semantic_sse_complete'] == true)
                : decoded['latest_sse_complete'] == true;
        // Capture metadata-only SSE diagnostics for every supported
        // interaction. CHAT/QUESTION previously had no event-level summary,
        // making it impossible to distinguish provider output from extraction
        // loss using logs alone. The diagnostic never logs raw SSE content.
        if (diagnosticSse is String &&
            diagnosticSse.trim().isNotEmpty) {
          debugPrint(
            inspectChatGPTSseCaptureDiagnostics(
              diagnosticSse,
              interactionKind: interactionKind,
              captureComplete: diagnosticCaptureComplete,
            ),
          );
        }
        if ((interactionKind == 'planning' ||
                interactionKind == 'semantic_admission' ||
                interactionKind == 'chat' ||
                interactionKind == 'question') &&
            diagnosticSse is String &&
            diagnosticSse.trim().isNotEmpty) {
          debugPrint(
            inspectChatGPTPlanningRawResponse(
              diagnosticSse,
              interactionKind: interactionKind,
            ),
          );
          if (interactionKind == 'chat' || interactionKind == 'question') {
            debugPrint(inspectChatGPTChatDeltaReconstruction(diagnosticSse));
          }
          if (interactionKind == 'planning') {
            debugPrint(
              'CHATGPT PLANNING RAW ROUTING request_capture=${inspectChatGPTPlanningRoutingThresholds(latestSse!)}',
            );
          }
        }
        final extractedProviderResponse =
            extractChatGPTNetworkResponseFromProbePayload(
          decoded,
          interactionKind: interactionKind,
        );
        // Preserve the complete Project response frame. The backend validates
        // request-specific BEGIN/END markers before parsing the JSON body; extracting
        // JSON here would silently destroy the correlation boundary.
        final extractedNetworkResponse = extractedProviderResponse;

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
                  'kind=$interactionKind '
                  'sseLength=${latestSse is String ? latestSse.length : 0} '
                  'capturedAt=$latestSseAt '
                  'extracted=true',
          );
          final semanticSseComplete =
              interactionKind == 'semantic_admission' &&
              streamTransferComplete &&
              (useLatestForSemantic || !semanticBufferAvailable
                  ? latestSse is String &&
                      latestSse.trim().isNotEmpty &&
                      (decoded['latest_sse_complete'] == true ||
                          isChatGPTSseTerminal(latestSse))
                  : decoded['semantic_sse_complete'] == true ||
                      isChatGPTSseTerminal(sse as String));
          final latestSseComplete =
              latestSse is String &&
              latestSse.trim().isNotEmpty &&
              streamTransferComplete &&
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

        // A completed semantic-admission or planning stream that yielded no
        // response is a terminal extraction failure, not a reason to poll the
        // WebView for the full observer timeout. Report capture/completion to
        // the observer so its bounded fresh-DOM fallback can fail promptly.
        if (extractedNetworkResponse == null &&
            streamTransferComplete &&
            diagnosticSse is String &&
            diagnosticSse.trim().isNotEmpty &&
            (diagnosticCaptureComplete ||
                isChatGPTSseTerminal(diagnosticSse))) {
          final failureKind = interactionKind == 'semantic_admission'
              ? 'SEMANTIC'
              : 'PLANNING';
          debugPrint(
            'CHATGPT ${failureKind} EXTRACTION FAILED '
            'reason=completed_stream_without_response '
            'sseLength=${diagnosticSse.length}',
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
            final summary = records.map((entry) {
              if (entry is! Map) return entry;
              final meta = entry['response_meta'];
              final metaMap = meta is Map ? meta : const {};
              return {
                'kind': entry['kind'],
                'method': entry['method'],
                'status': entry['status'],
                'url': entry['url'],
                'content_type': metaMap['content_type'],
                'body_length': metaMap['body_length'],
                'likely_sse': metaMap['likely_sse'],
                'has_intent_class': metaMap['has_intent_class'],
                'has_operations': metaMap['has_operations'],
                'data_line_count': metaMap['data_line_count'],
                'chunk_count': metaMap['chunk_count'],
                'total_chunk_bytes': metaMap['total_chunk_bytes'],
              };
            }).toList();
            debugPrint(
              'CHATGPT NETWORK PROBE DIAGNOSTICS '
              '${jsonEncode(summary)}',
            );
          } else {
            debugPrint('CHATGPT NETWORK PROBE DIAGNOSTICS records=0');
          }
        }
      }
      return const _ChatGPTSemanticObservation();
    } catch (error) {
      // A failed WebKit JavaScript bridge call can mean the content process
      // has terminated. Log bounded native metadata (not page or response
      // content) to distinguish this from a timeout or JavaScript error.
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
        capture_generation: 0,
        latest_sse: '',
        latest_sse_at: 0,
        latest_sse_complete: false,
        latest_sse_complete_at: 0,
        semantic_sse_complete: false,
        semantic_sse_complete_at: 0,
        latest_sse_capture_limit_reached: false,
        semantic_sse_capture_limit_reached: false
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
          var captureGeneration = Number(state.capture_generation || 0);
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
            // from a clone with a bounded 4 MiB byte budget. Transfer captured
            // text to Dart in small chunks so the WebKit bridge never needs to
            // serialize the full stream in one evaluateJavaScript result. Never
            // read unrelated Fetch bodies or await this reader before returning
            // the original response to ChatGPT's UI.
            try {
              var parsedUrl = new URL(String(url || ''), targetWindow.location.href);
              if (
                parsedUrl.pathname === '/backend-api/f/conversation' &&
                response && response.ok &&
                typeof response.clone === 'function' &&
                captureGeneration === Number(state.capture_generation || 0)
              ) {
                var clone = response.clone();
                var reader = clone.body && clone.body.getReader
                    ? clone.body.getReader()
                    : null;
                if (reader) {
                  (async function() {
                    var captured = '';
                    var capturedBytes = 0;
                    var decoder = new TextDecoder();
                    var completed = false;
                    try {
                      while (capturedBytes < $chatGPTSseCaptureByteLimit) {
                        if (captureGeneration !== Number(state.capture_generation || 0)) {
                          try { await reader.cancel(); } catch (_) {}
                          break;
                        }
                        var item = await reader.read();
                        if (item.done) {
                          completed = true;
                          break;
                        }
                        var incoming = item.value || new Uint8Array();
                        var remainingBytes = $chatGPTSseCaptureByteLimit - capturedBytes;
                        var accepted = incoming.byteLength > remainingBytes
                            ? incoming.slice(0, remainingBytes)
                            : incoming;
                        capturedBytes += accepted.byteLength;
                        captured += decoder.decode(accepted, {stream: true});
                        // Publish the bounded bytes before checking the limit.
                        // A single large network chunk may cross the threshold;
                        // dropping it before publishing would leave the probe
                        // empty even though a valid response was received.
                        if (captureGeneration === Number(state.capture_generation || 0)) {
                          // Context-only assistant events can share this endpoint.
                          // Never let them overwrite a semantic admission envelope.
                          var hasSemanticContractMarkers =
                              captured.indexOf('intent_class') >= 0 &&
                              captured.indexOf('operations') >= 0;
                          if (hasSemanticContractMarkers) {
                            state.semantic_sse = captured;
                            state.semantic_sse_at = Date.now();
                          }
                          state.latest_sse = captured;
                          state.latest_sse_at = Date.now();
                        }
                        // The capture generation is advanced immediately before
                        // the user-triggered provider interaction. Treat [DONE] or
                        // a terminal message patch in this response stream as terminal.
                        // Waiting only for ReadableStream EOF is unreliable in WebKit:
                        // completed ChatGPT streams can leave the cloned reader open.
                        // Parse SSE data lines (rather than searching arbitrary text)
                        // and bound recursion for provider-controlled JSON.
                        var hasTerminalMarker = false;
                        var dataLines = captured.split(/\\r?\\n/);
                        var isTerminalPatch = function(value, depth, parentKey) {
                          if (depth > 24 || value == null || typeof value !== 'object') {
                            return false;
                          }
                          if (Array.isArray(value)) {
                            for (var itemIndex = 0; itemIndex < value.length; itemIndex++) {
                              if (isTerminalPatch(value[itemIndex], depth + 1, parentKey)) return true;
                            }
                            return false;
                          }
                          // Generic terminal metadata is valid only on the SSE event
                          // or its direct message envelope, never historical messages
                          // embedded in conversation/context snapshots.
                          var isEventOrMessageEnvelope =
                            depth === 0 || (depth === 1 && parentKey === 'message');
                          var authorRole = value.author && value.author.role;
                          if (isEventOrMessageEnvelope &&
                              (authorRole === 'assistant' || authorRole == null) &&
                              (value.status === 'finished_successfully' || value.end_turn === true)) {
                            return true;
                          }
                          var path = value.p;
                          var operation = value.o;
                          var patchValue = value.v;
                          if ((operation === 'replace' || operation === 'add' || operation === 'patch') &&
                              ((path === '/message/status' && patchValue === 'finished_successfully') ||
                               (path === '/message/end_turn' && patchValue === true))) {
                            return true;
                          }
                          var keys = Object.keys(value);
                          for (var keyIndex = 0; keyIndex < keys.length; keyIndex++) {
                            if (isTerminalPatch(value[keys[keyIndex]], depth + 1, keys[keyIndex])) return true;
                          }
                          return false;
                        };
                        for (var lineIndex = 0; lineIndex < dataLines.length; lineIndex++) {
                          var dataLine = dataLines[lineIndex].trim();
                          if (dataLine.indexOf('data:') !== 0) continue;
                          var dataPayload = dataLine.slice(5).trim();
                          if (dataPayload === '[DONE]') {
                            hasTerminalMarker = true;
                            break;
                          }
                          if (!dataPayload) continue;
                          try {
                            if (isTerminalPatch(JSON.parse(dataPayload), 0)) {
                              hasTerminalMarker = true;
                              break;
                            }
                          } catch (_) {}
                        }
                        if (hasTerminalMarker &&
                            captureGeneration === Number(state.capture_generation || 0)) {
                          completed = true;
                          var hasSemanticContractMarkers =
                              captured.indexOf('intent_class') >= 0 &&
                              captured.indexOf('operations') >= 0;
                          if (hasSemanticContractMarkers) {
                            state.semantic_sse = captured;
                            state.semantic_sse_at = Date.now();
                            state.semantic_sse_complete = true;
                            state.semantic_sse_complete_at = Date.now();
                          }
                          state.latest_sse = captured;
                          state.latest_sse_at = Date.now();
                          state.latest_sse_complete = true;
                          state.latest_sse_complete_at = Date.now();
                          try {
                            var terminalCancel = reader.cancel();
                            if (terminalCancel && typeof terminalCancel.catch === 'function') {
                              terminalCancel.catch(function() {});
                            }
                          } catch (_) {}
                          break;
                        }
                        // Keep the capture bounded even if a provider response
                        // is unexpectedly large. A truncated stream is never
                        // marked complete and therefore cannot be accepted.
                        if (accepted.byteLength < incoming.byteLength ||
                            capturedBytes >= $chatGPTSseCaptureByteLimit) {
                          try { await reader.cancel(); } catch (_) {}
                          break;
                        }
                      }
                      if (completed) captured += decoder.decode();
                      if (captureGeneration === Number(state.capture_generation || 0)) {
                        state.semantic_sse_capture_limit_reached =
                            !completed && capturedBytes >= $chatGPTSseCaptureByteLimit;
                        state.latest_sse_capture_limit_reached =
                            !completed && capturedBytes >= $chatGPTSseCaptureByteLimit;
                        var hasSemanticContractMarkers =
                            captured.indexOf('intent_class') >= 0 &&
                            captured.indexOf('operations') >= 0;
                        if (hasSemanticContractMarkers) {
                          state.semantic_sse = captured;
                          state.semantic_sse_at = Date.now();
                          state.semantic_sse_complete = completed;
                          state.semantic_sse_complete_at =
                              completed ? Date.now() : 0;
                        }
                        state.latest_sse = captured;
                        state.latest_sse_at = Date.now();
                        state.latest_sse_complete_at = completed ? Date.now() : 0;
                        state.latest_sse_complete = completed;
                      }
                      record(
                        'fetch-response-meta',
                        method,
                        url,
                        response.status,
                        response.ok,
                        inspectResponseText(captured, response.headers && response.headers.get
                          ? response.headers.get('content-type')
                          : '')
                      );
                    } catch (_) {
                      try { await reader.cancel(); } catch (_) {}
                    }
                  })();
                }
              }
            } catch (_) {}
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
    if (!doc || !doc.querySelectorAll || candidates.length >= 3 || depth > 1) return;
    searchedRootCount += 1;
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
      for (var j = 0; j < Math.min(frames.length, 3) && candidates.length < 3; j++) {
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
          messageCount: decoded['count'] is num
              ? (decoded['count'] as num).toInt()
              : null,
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
  static String? extractChatGPTJsonFromText(String bodyText) {
    return _extractChatGPTJsonFromBodyText(bodyText);
  }

  @visibleForTesting
  static bool shouldStartFreshChatGPTConversationAfterClassification(
    String provider,
    String interactionKind,
    bool classificationConversationPendingReset,
  ) {
    return provider == 'chatgpt' &&
        interactionKind != 'semantic_admission' &&
        classificationConversationPendingReset;
  }

  @visibleForTesting
  static bool shouldStartFreshChatGPTConversationBeforeSemanticAdmission(
    String provider,
    String interactionKind,
  ) {
    return provider == 'chatgpt' && interactionKind == 'semantic_admission';
  }

  @visibleForTesting
  static bool shouldUseLatestSseForSemanticAdmission({
    required bool semanticBufferAvailable,
    required bool semanticStreamComplete,
    required bool latestStreamComplete,
  }) {
    return !semanticBufferAvailable ||
        (latestStreamComplete && !semanticStreamComplete);
  }

  @visibleForTesting
  static bool shouldDeferChatGPTNetworkPayloadTransfer({
    required bool streamComplete,
    required bool captureLimitReached,
  }) {
    return !streamComplete && !captureLimitReached;
  }

  @visibleForTesting
  static bool isChatGPTSseCaptureLimitFailure({
    required int capturedLength,
    required int captureLimit,
    required bool streamComplete,
    required bool captureLimitFlag,
  }) {
    return captureLimitFlag ||
        (!streamComplete && capturedLength >= captureLimit);
  }

  @visibleForTesting
  static bool isChatGPTNetworkPayloadTransferComplete(
    int transferredLength,
    int totalLength,
  ) {
    return totalLength >= 0 && transferredLength == totalLength;
  }

  @visibleForTesting
  static bool isChatGPTNetworkCaptureGenerationCurrent(
    int capturedGeneration,
    int activeGeneration,
  ) {
    return capturedGeneration == activeGeneration;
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
      // Preserve the provider's complete assistant text, including the
      // request-specific BEGIN/END framing markers. The backend validates
      // those markers against the outer request ID before parsing JSON.
      // Returning extractChatGPTJsonFromSse here would strip the framing and
      // make a valid correlated response fail closed at the backend boundary.
      final extracted = extractChatGPTResponseFromSse(semanticSse);
      if (extracted != null && extracted.trim().isNotEmpty) {
        final restored = restoreMissingChatGPTSemanticBeginMarker(extracted);
        if (restored == null) {
          debugPrint(
            'CHATGPT SEMANTIC BEGIN RECOVERY REJECT '
            'reason=${inspectChatGPTSemanticBeginRecovery(extracted)} '
            'candidate_chars=${extracted.length}',
          );
        }
        return restored ?? extracted;
      }
    }

    if (latestSse is String && latestSse.trim().isNotEmpty) {
      final extracted = extractChatGPTResponseFromSse(
        latestSse,
        allowNonJsonStringFragments:
            interactionKind == 'chat' || interactionKind == 'question',
      );
      if (extracted != null && extracted.trim().isNotEmpty) {
        if (interactionKind == 'semantic_admission') {
          final restored = restoreMissingChatGPTSemanticBeginMarker(extracted);
          if (restored == null) {
            debugPrint(
              'CHATGPT SEMANTIC BEGIN RECOVERY REJECT '
              'source=latest_sse '
              'reason=${inspectChatGPTSemanticBeginRecovery(extracted)} '
              'candidate_chars=${extracted.length}',
            );
          }
          return restored ?? extracted;
        }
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
  static bool isChatGPTSseTerminal(String sseText) {
    bool hasTerminalMetadata(dynamic value) {
      if (value is! Map) return false;
      final author = value['author'];
      final role = author is Map ? author['role'] : null;
      return (role == 'assistant' || role == null) &&
          (value['status'] == 'finished_successfully' ||
              value['end_turn'] == true);
    }

    bool hasExplicitTerminalPatch(dynamic value, [int depth = 0]) {
      if (depth > 32) return false;
      if (value is List) {
        return value.any((item) => hasExplicitTerminalPatch(item, depth + 1));
      }
      if (value is! Map) return false;
      final path = value['p'];
      final operation = value['o'];
      final patchValue = value['v'];
      final validOperation = operation is String &&
          (operation == 'replace' ||
              operation == 'add' ||
              operation == 'patch');
      if ((path == '/message/status' &&
              validOperation &&
              patchValue == 'finished_successfully') ||
          (path == '/message/end_turn' && validOperation && patchValue == true)) {
        return true;
      }
      return value.entries.any(
        (entry) => hasExplicitTerminalPatch(entry.value, depth + 1),
      );
    }

    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      final payload = line.substring(5).trim();
      if (payload == '[DONE]') return true;
      if (payload.isEmpty) continue;
      try {
        final decoded = jsonDecode(payload);
        if (decoded is Map) {
          // Current event root and direct message envelope are legitimate.
          if (hasTerminalMetadata(decoded) ||
              hasTerminalMetadata(decoded['message'])) {
            return true;
          }
          // A wrapped message is legitimate only for a top-level message event.
          final operation = decoded['o'];
          final path = decoded['p'];
          final eventValue = decoded['v'];
          if (path == '' &&
              operation is String &&
              (operation == 'add' ||
                  operation == 'replace' ||
                  operation == 'patch') &&
              eventValue is Map &&
              hasTerminalMetadata(eventValue['message'])) {
            return true;
          }
        }
        if (hasExplicitTerminalPatch(decoded)) return true;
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
    int? jsonErrorOffset;
    String? jsonErrorCategory;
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
    } on FormatException catch (error) {
      // Keep diagnostics structural: never include source text or exception text.
      jsonErrorOffset = error.offset;
      jsonErrorCategory = 'format_exception';
    } catch (_) {
      jsonErrorCategory = 'non_format_exception';
    }
    final normalizedPlanningJson =
        extractChatGPTPlanningJsonFromText(response);
    final trimmedResponse = response.trimLeft();
    return 'CHATGPT PLANNING CANDIDATE DIAGNOSTICS ${jsonEncode({
      'response_bytes': utf8.encode(response).length,
      'json_error_category': jsonErrorCategory,
      'json_error_offset': jsonErrorOffset,
      'first_non_whitespace_code_unit':
          trimmedResponse.isEmpty ? null : trimmedResponse.codeUnitAt(0),
      'opening_brace_count': '{'.allMatches(response).length,
      'closing_brace_count': '}'.allMatches(response).length,
      'stream_complete': streamComplete,
      'network_acceptable': networkAcceptable,
      'json_parseable': jsonParseable,
      'json_type': jsonType,
      'json_keys': ?keys,
      'planning_envelope_extracted': normalizedPlanningJson != null,
      'has_schema_version_token': response.contains('"schema_version"'),
      'has_plan_id_token': response.contains('"plan_id"'),
      'has_mission_id_token': response.contains('"mission_id"'),
      'starts_with_json_object': response.trimLeft().startsWith('{'),
      'starts_with_markdown_fence': response.trimLeft().startsWith('```'),
    })}';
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
    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      dataLineCount++;
      final payload = line.substring(5).trim();
      lastDataPayloadLength = payload.length;
      if (payload.isEmpty) continue;
      if (payload == '[DONE]') {
        doneMarkerCount++;
        continue;
      }
      try {
        jsonDecode(payload);
        validJsonDataLineCount++;
      } catch (_) {
        invalidJsonDataLineCount++;
      }
    }
    final responseExtracted = extractChatGPTResponseFromSse(
      sseText,
      allowNonJsonStringFragments:
          interactionKind == 'chat' || interactionKind == 'question',
    );
    final semanticExtracted = extractChatGPTJsonFromSse(sseText);
    final extracted = interactionKind == 'semantic_admission'
        ? semanticExtracted
        : responseExtracted;
    final terminal = isChatGPTSseTerminal(sseText);
    final summary = <String, Object>{
      'interaction_kind': interactionKind,
      'capture_chars': sseText.length,
      'capture_bytes': utf8.encode(sseText).length,
      'at_capture_limit':
          utf8.encode(sseText).length >= chatGPTSseCaptureByteLimit,
      'capture_complete': captureComplete,
      'terminal_marker_seen': terminal,
      'done_marker_count': doneMarkerCount,
      'data_line_count': dataLineCount,
      'valid_json_data_line_count': validJsonDataLineCount,
      'invalid_json_data_line_count': invalidJsonDataLineCount,
      'last_data_payload_chars': lastDataPayloadLength,
      'ends_with_line_boundary':
          sseText.endsWith('\n') || sseText.endsWith('\r'),
      'extractor_response_chars': extracted?.length ?? 0,
      'response_extractor_response_chars': responseExtracted?.length ?? 0,
      'semantic_extractor_response_chars': semanticExtracted?.length ?? 0,
      'semantic_contract_candidate_found': semanticExtracted != null,
    };
    return 'CHATGPT SSE CAPTURE DIAGNOSTICS ${jsonEncode(summary)}';
  }

  @visibleForTesting
  static String inspectChatGPTChatDeltaReconstruction(String sseText) {
    var dataLineCount = 0;
    var stringEventCount = 0;
    var stringFragmentsEligible = 0;
    var assistantTextPatchCount = 0;
    var nestedPatchBatchCount = 0;
    var terminalPatchCount = 0;
    final output = StringBuffer();
    final assistantContentPatchSeen = <bool>[false];

    for (final rawLine in sseText.split(RegExp(r'\r?\n'))) {
      final line = rawLine.trim();
      if (!line.startsWith('data:')) continue;
      dataLineCount++;
      final payload = line.substring(5).trim();
      if (payload.isEmpty || payload == '[DONE]') continue;
      dynamic decoded;
      try {
        decoded = jsonDecode(payload);
      } catch (_) {
        continue;
      }
      if (decoded is String) {
        stringEventCount++;
        if (assistantContentPatchSeen.first) stringFragmentsEligible++;
      } else if (decoded is Map) {
        final value = decoded['v'];
        final operation = decoded['o'];
        final path = decoded['p'];
        if (value is List && value.every((patch) =>
            patch is Map && patch.containsKey('p') && patch.containsKey('o'))) {
          nestedPatchBatchCount++;
          if (value.any((patch) => patch is Map &&
              (patch['p'] == '/message/status' || patch['p'] == '/message/end_turn') &&
              patch['o'] == 'replace')) {
            terminalPatchCount++;
          }
        }
        if ((operation == 'append' || operation == 'replace') &&
            path is String && path.startsWith('/message/content/')) {
          assistantTextPatchCount++;
        }
      }
      _appendChatGPTAssistantResponseStrings(
        decoded,
        output,
        allowNonJsonStringFragments: true,
        assistantContentPatchSeen: assistantContentPatchSeen,
      );
    }
    return 'CHATGPT CHAT DELTA RECONSTRUCTION ${jsonEncode({
      'capture_chars': sseText.length,
      'data_line_count': dataLineCount,
      'string_event_count': stringEventCount,
      'string_fragments_eligible_after_content_patch': stringFragmentsEligible,
      'assistant_content_patch_count': assistantTextPatchCount,
      'nested_patch_batch_count': nestedPatchBatchCount,
      'terminal_patch_batch_count': terminalPatchCount,
      'assistant_content_patch_seen': assistantContentPatchSeen.first,
      'reconstructed_chars': output.length,
    })}';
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
      try { decoded = jsonDecode(payload); } catch (_) {
        events.add({'kind': 'unparsed', 'bytes': payload.length}); continue;
      }
      events.add(_summarizeChatGPTPlanningEvent(decoded));
    }
    final label = switch (interactionKind) {
      'semantic_admission' => 'CHATGPT SEMANTIC SSE DIAGNOSTICS',
      'chat' => 'CHATGPT CHAT SSE DIAGNOSTICS',
      'question' => 'CHATGPT QUESTION SSE DIAGNOSTICS',
      _ => 'CHATGPT PLANNING SSE DIAGNOSTICS',
    };
    return '$label ${jsonEncode({
      'interaction_kind': interactionKind,
      'event_count': events.length,
      'events': events,
    })}';
  }

  static Map<String, dynamic> _summarizeChatGPTPlanningEvent(dynamic value) {
    if (value is! Map) return {'kind': 'non_object', 'value_type': value.runtimeType.toString()};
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
      summary['has_prompt_markers'] = _containsPlanningPromptMarkers(jsonEncode(patchValue));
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
    return 'min_context_capacity=${values.join(',')}';
  }
  @visibleForTesting
  static String? extractChatGPTResponseFromSse(
    String sseText, {
    bool allowNonJsonStringFragments = false,
  }) {
    final raw = sseText.trim();
    if (raw.isEmpty) return null;
    final collectedText = StringBuffer();
    final assistantContentPatchSeen = <bool>[false];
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
      _appendChatGPTAssistantResponseStrings(
        decoded,
        collectedText,
        allowNonJsonStringFragments: allowNonJsonStringFragments,
        assistantContentPatchSeen: assistantContentPatchSeen,
      );
    }
    final value = collectedText.toString().trim();
    return value.isEmpty ? null : value;
  }

  static void _appendChatGPTAssistantResponseStrings(
    dynamic value,
    StringBuffer output, {
    bool allowNonJsonStringFragments = false,
    required List<bool> assistantContentPatchSeen,
  }) {
    if (value is String) {
      // Some ChatGPT SSE snapshots serialize subsequent content deltas as
      // JSON strings instead of patch objects. By default, accept those only
      // while reconstructing an incomplete JSON envelope. CHAT/QUESTION can
      // opt into collecting all such deltas after an assistant content patch.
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
      if (allowNonJsonStringFragments) {
        // CHAT/QUESTION answers can stream as serialized string deltas after
        // the first assistant content patch. Continue collecting those deltas
        // even if the accumulated prefix happens to become valid JSON midway
        // through the stream; otherwise the final answer is silently truncated.
        if (assistantContentPatchSeen.first) output.write(value);
        return;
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
        _appendChatGPTAssistantResponseStrings(
          nested,
          output,
          allowNonJsonStringFragments: allowNonJsonStringFragments,
          assistantContentPatchSeen: assistantContentPatchSeen,
        );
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
      for (final patch in patchValue) {
        _appendChatGPTAssistantResponseStrings(
          patch,
          output,
          allowNonJsonStringFragments: allowNonJsonStringFragments,
          assistantContentPatchSeen: assistantContentPatchSeen,
        );
      }
      return;
    }
    if (operation == 'add') {
      _appendChatGPTAssistantResponseStrings(
        patchValue,
        output,
        allowNonJsonStringFragments: allowNonJsonStringFragments,
        assistantContentPatchSeen: assistantContentPatchSeen,
      );
      return;
    }
    // Some ChatGPT CHAT/QUESTION streams emit subsequent text chunks as
    // {"v":"..."} records without JSON-patch operation/path metadata.
    // Accept that shape only after an assistant content patch has established
    // the active response, and only on the response-only extraction path.
    if (allowNonJsonStringFragments &&
        assistantContentPatchSeen.first &&
        operation == null &&
        path == null &&
        patchValue is String) {
      output.write(patchValue);
      return;
    }
    if (operation == 'patch' && patchValue is List) {
      for (final patch in patchValue) {
        _appendChatGPTAssistantResponseStrings(
          patch,
          output,
          allowNonJsonStringFragments: allowNonJsonStringFragments,
          assistantContentPatchSeen: assistantContentPatchSeen,
        );
      }
      return;
    }
    if (operation == 'append' || operation == 'replace') {
      if (path is String && path.startsWith('/message/content/')) {
        assistantContentPatchSeen.first = true;
        // ChatGPT emits both incremental append deltas and replacement
        // snapshots. Treating a replacement as another delta corrupts the
        // payload (and can leave the planner with a truncated/non-JSON
        // candidate). A replacement supersedes the accumulated content.
        if (operation == 'replace') output.clear();
        if (patchValue is String) {
          output.write(patchValue);
        } else {
          _appendChatGPTAssistantResponseStrings(
            patchValue,
            output,
            allowNonJsonStringFragments: allowNonJsonStringFragments,
            assistantContentPatchSeen: assistantContentPatchSeen,
          );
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
          if (parts.any((part) => part is String)) {
            assistantContentPatchSeen.first = true;
          }
          for (final part in parts) {
            if (part is String) output.write(part);
          }
          return;
        }
        if (content['text'] is String) {
          assistantContentPatchSeen.first = true;
          output.write(content['text']);
        }
      }
    }
  }
  @visibleForTesting
  static String? extractChatGPTJsonFromSse(String sseText) {
    final raw = sseText.trim();
    if (raw.isEmpty) return null;

    // ChatGPT capture is transport-agnostic: semantic_sse may contain a
    // conventional SSE body, a raw XHR/fetch response, or JSON containing
    // streamed text. Parse all supported representations through the same
    // semantic contract instead of assuming every capture is line-framed SSE.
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
        collectedText.write(payload);
        continue;
      }

      final candidate = _findSemanticJson(decoded);
      if (candidate != null) return candidate;

      _appendSemanticStrings(decoded, collectedText);
      final streamedCandidate =
          _extractSemanticJsonObjectFromText(collectedText.toString());
      if (streamedCandidate != null) return streamedCandidate;
    }

    final framedCandidate =
        _extractSemanticJsonObjectFromText(collectedText.toString());
    if (framedCandidate != null) return framedCandidate;

    // The network probe also stores raw XHR/fetch bodies. Those bodies do not
    // necessarily contain "data:" records, so inspect the captured body
    // directly before declaring semantic extraction unsuccessful.
    try {
      final decodedRaw = jsonDecode(raw);
      final decodedCandidate = _findSemanticJson(decodedRaw);
      if (decodedCandidate != null) return decodedCandidate;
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
      raw.replaceAll(r'\\n', '\\n').replaceAll(r'\\r', '\\r'),
    ];

    for (final candidateText in rawCandidates) {
      final candidate = _extractSemanticJsonFromEncodedText(candidateText);
      if (candidate != null) return candidate;
    }

    return null;
  }

  static String? _findSemanticJson(dynamic value) {
    if (value is Map) {
      if (value.containsKey('intent_class') &&
          value.containsKey('operations')) {
        try {
          if (!_isSemanticTemplateCandidate(value)) {
            return jsonEncode(value);
          }
        } catch (_) {}
      }
      for (final nested in value.values) {
        final candidate = _findSemanticJson(nested);
        if (candidate != null) return candidate;
      }
    } else if (value is List) {
      for (final nested in value) {
        final candidate = _findSemanticJson(nested);
        if (candidate != null) return candidate;
      }
    } else if (value is String) {
      return _extractSemanticJsonFromEncodedText(value);
    }
    return null;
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
        for (final patch in patchValue) {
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
    var candidateText = text;

    for (var pass = 0; pass < 5; pass++) {
      final direct = _extractSemanticJsonObjectFromText(candidateText);
      if (direct != null) return direct;

      try {
        final decoded = jsonDecode(candidateText);
        if (decoded is Map || decoded is List) {
          final nested = _findSemanticJson(decoded);
          if (nested != null) return nested;
        }
        if (decoded is String && decoded != candidateText) {
          candidateText = decoded;
          continue;
        }
      } catch (_) {}

      final normalized = candidateText.replaceAll(r'\"', '"');
      if (normalized == candidateText) break;
      candidateText = normalized;
    }

    return _extractSemanticJsonObjectFromText(candidateText);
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

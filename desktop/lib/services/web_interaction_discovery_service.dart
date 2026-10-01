import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

class WebInteractionDiscoveryService {
  static Future<void> start(
    WebViewController controller,
    String sessionId,
  ) async {
    await controller.runJavaScript(_startScript(sessionId));
  }

  static Future<Map<String, dynamic>?> read(
    WebViewController controller,
    String sessionId,
  ) async {
    try {
      final raw = await controller.runJavaScriptReturningResult(
        _readScript(sessionId),
      );
      final decoded = _decode(raw);
      if (decoded is Map<String, dynamic> &&
          decoded['complete'] == true &&
          decoded['profile'] is Map) {
        return Map<String, dynamic>.from(decoded['profile'] as Map);
      }
    } catch (error) {
      debugPrint('WEB INTERACTION DISCOVERY READ ERROR: $error');
    }
    return null;
  }

  static Future<Map<String, dynamic>?> readState(
    WebViewController controller,
    String sessionId,
  ) async {
    try {
      final raw = await controller.runJavaScriptReturningResult(
        _readScript(sessionId),
      );
      final decoded = _decode(raw);
      if (decoded is Map<String, dynamic>) {
        return decoded;
      }
    } catch (error) {
      debugPrint('WEB INTERACTION DISCOVERY STATE ERROR: $error');
    }
    return null;
  }

  static Future<void> stop(
    WebViewController controller,
    String sessionId,
  ) async {
    try {
      await controller.runJavaScript(_stopScript(sessionId));
    } catch (error) {
      debugPrint('WEB INTERACTION DISCOVERY STOP ERROR: $error');
    }
  }

  @visibleForTesting
  static String startScriptForTesting(String sessionId) =>
      _startScript(sessionId);

  @visibleForTesting
  static String readScriptForTesting(String sessionId) =>
      _readScript(sessionId);

  static String _startScript(String sessionId) {
    final key = jsonEncode(_stateKey(sessionId));
    return '''
(() => {
  const key = $key;
  const existing = window[key];
  if (existing && existing.active) {
    return;
  }

  const state = {
    active: true,
    complete: false,
    phase: "waiting_for_user",
    startedAt: Date.now(),
    input: null,
    submit: null,
    response: null,
    submitAction: null,
    profile: null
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

  const isInteractive = (element) => {
    if (!element) return true;
    return [
      "BUTTON",
      "INPUT",
      "TEXTAREA",
      "SELECT",
      "OPTION",
      "NAV",
      "HEADER",
      "FOOTER"
    ].includes(element.tagName) ||
        element.getAttribute("role") === "button";
  };

  const escapeAttribute = (value) =>
      String(value).replace(/\\/g, "\\\\").replace(/"/g, '\\"');

  const directSelector = (element) => {
    if (!element || !element.tagName) return null;

    const id = element.getAttribute("id");
    if (id && document.querySelectorAll("#" + CSS.escape(id)).length === 1) {
      return "#" + CSS.escape(id);
    }

    const stableAttributes = [
      ["data-testid", element.getAttribute("data-testid")],
      ["data-test", element.getAttribute("data-test")],
      ["name", element.getAttribute("name")],
      ["aria-label", element.getAttribute("aria-label")]
    ];

    for (const [name, value] of stableAttributes) {
      if (!value) continue;
      const selector =
          element.tagName.toLowerCase() +
          "[" + name + "=\"" + escapeAttribute(value) + "\"]";
      try {
        if (document.querySelectorAll(selector).length === 1) {
          return selector;
        }
      } catch (_) {}
    }

    return null;
  };

  const pathSelector = (element) => {
    const segments = [];
    let current = element;

    for (let depth = 0; current && depth < 6; depth++) {
      if (!current.tagName || current === document.body) break;

      const direct = directSelector(current);
      if (direct) {
        segments.unshift(direct);
        break;
      }

      const tag = current.tagName.toLowerCase();
      let index = 1;
      let sibling = current;
      while ((sibling = sibling.previousElementSibling) != null) {
        if (sibling.tagName === current.tagName) index++;
      }
      segments.unshift(tag + ":nth-of-type(" + index + ")");
      current = current.parentElement;
    }

    const selector = segments.join(" > ");
    if (!selector || selector.length > 512) return null;

    try {
      if (document.querySelectorAll(selector).length === 1) {
        return selector;
      }
    } catch (_) {}

    return null;
  };

  const selectorFor = (element) =>
      directSelector(element) || pathSelector(element);

  const fingerprintFor = (element) => {
    if (!element) return null;
    const rect = element.getBoundingClientRect();
    const text = (element.innerText || element.textContent || "")
        .replace(/\s+/g, " ")
        .trim()
        .slice(0, 160);

    return {
      tag: element.tagName.toLowerCase(),
      role: element.getAttribute("role"),
      type: element.getAttribute("type"),
      aria_label: element.getAttribute("aria-label"),
      name: element.getAttribute("name"),
      text_hint: text,
      width_bucket: Math.round(rect.width / 16) * 16,
      height_bucket: Math.round(rect.height / 16) * 16
    };
  };

  const describe = (element) => {
    if (!element || !isVisible(element)) return null;
    const selector = selectorFor(element);
    if (!selector) return null;

    return {
      selector,
      fingerprint: fingerprintFor(element)
    };
  };

  const actionableTarget = (target) => {
    if (!(target instanceof Element)) return null;
    return target.closest(
      "button,[role='button'],input[type='submit'],input[type='button']"
    ) || target;
  };

  const looksLikeResponse = (element) => {
    if (!element || !isVisible(element) || isInteractive(element)) {
      return false;
    }

    const text = (element.innerText || element.textContent || "")
        .replace(/\s+/g, " ")
        .trim();

    if (text.length < 2 || text.length > 6000) return false;

    const metadata = [
      element.getAttribute("aria-label"),
      element.getAttribute("aria-live"),
      element.getAttribute("role"),
      element.getAttribute("data-role"),
      element.getAttribute("data-message-role"),
      element.className
    ].filter(Boolean).join(" ").toLowerCase();

    return (
      metadata.includes("assistant") ||
      metadata.includes("response") ||
      metadata.includes("message") ||
      metadata.includes("article") ||
      metadata.includes("log") ||
      Boolean(element.getAttribute("aria-live"))
    );
  };

  const chooseResponse = (startElement) => {
    let current = startElement instanceof Element
        ? startElement
        : null;

    for (let depth = 0; current && depth < 6; depth++) {
      if (looksLikeResponse(current)) {
        return current;
      }
      current = current.parentElement;
    }

    return null;
  };

  const buildProfile = () => {
    if (!state.input || !state.submit || !state.response) return null;

    return {
      version: 2,
      discovery: "behavioral",
      input_selectors: [state.input.selector],
      submit_selectors:
          state.submitAction === "click" ? [state.submit.selector] : [],
      submit_action: state.submitAction,
      response_selectors: [state.response.selector],
      response_mode: "last_visible_text",
      confidence: 1.0,
      evidence: {
        user_action_observed: true,
        response_transition_observed: true,
        input_fingerprint: state.input.fingerprint,
        submit_fingerprint: state.submit.fingerprint,
        response_fingerprint: state.response.fingerprint
      }
    };
  };

  const finishIfPossible = () => {
    if (!state.input || !state.submit || !state.response) return;
    state.profile = buildProfile();
    state.complete = state.profile != null;
    state.active = !state.complete;
    state.phase = state.complete ? "completed" : state.phase;
  };

  const onInput = (event) => {
    if (state.complete) return;
    const element = event.target instanceof Element ? event.target : null;
    const description = describe(element);
    if (!description) return;

    state.input = description;
    state.phase = "input_observed";
  };

  const onKeyDown = (event) => {
    if (state.complete || event.key !== "Enter") return;

    const element = event.target instanceof Element ? event.target : null;
    const description = describe(element);
    if (!description) return;

    state.input = state.input || description;
    state.submit = description;
    state.submitAction = "enter";
    state.phase = "submit_observed";
  };

  const onClick = (event) => {
    if (state.complete) return;

    const element = actionableTarget(event.target);
    if (!element || !isVisible(element)) return;

    const description = describe(element);
    if (!description) return;

    const looksActionable =
        element.tagName === "BUTTON" ||
        element.getAttribute("role") === "button" ||
        element.getAttribute("type") === "submit" ||
        element.getAttribute("type") === "button";

    if (!looksActionable) return;

    state.submit = description;
    state.submitAction = "click";
    state.phase = "submit_observed";
  };

  const candidateElements = (mutation) => {
    const values = [];

    if (mutation.target instanceof Element) {
      values.push(mutation.target);
    } else if (mutation.target && mutation.target.parentElement) {
      values.push(mutation.target.parentElement);
    }

    for (const node of mutation.addedNodes || []) {
      if (node instanceof Element) {
        values.push(node);
        values.push(...Array.from(node.querySelectorAll("*")).slice(0, 40));
      }
    }

    return values;
  };

  const onMutation = (records) => {
    if (state.complete || !state.submit) return;

    for (const record of records) {
      for (const element of candidateElements(record)) {
        const candidate = chooseResponse(element);
        if (!candidate) continue;

        const description = describe(candidate);
        if (!description) continue;

        state.response = description;
        state.phase = "response_observed";
        finishIfPossible();
        if (state.complete) return;
      }
    }
  };

  state.listeners = {
    onInput,
    onKeyDown,
    onClick
  };

  document.addEventListener("input", onInput, true);
  document.addEventListener("keydown", onKeyDown, true);
  document.addEventListener("click", onClick, true);

  state.observer = new MutationObserver(onMutation);
  state.observer.observe(document.body, {
    subtree: true,
    childList: true,
    characterData: true,
    attributes: true,
    attributeFilter: [
      "aria-label",
      "aria-live",
      "role",
      "data-role",
      "data-message-role",
      "class",
      "disabled",
      "aria-disabled"
    ]
  });

  state.cleanup = () => {
    document.removeEventListener("input", onInput, true);
    document.removeEventListener("keydown", onKeyDown, true);
    document.removeEventListener("click", onClick, true);
    if (state.observer) state.observer.disconnect();
    state.active = false;
  };

  window[key] = state;
})();
''';
  }

  static String _readScript(String sessionId) {
    final key = jsonEncode(_stateKey(sessionId));
    return '''
(() => {
  const state = window[$key];
  if (!state) {
    return JSON.stringify({
      active: false,
      complete: false,
      phase: "not_started"
    });
  }

  return JSON.stringify({
    active: !!state.active,
    complete: !!state.complete,
    phase: state.phase || "unknown",
    input: state.input || null,
    submit: state.submit || null,
    response: state.response || null,
    submit_action: state.submitAction || null,
    profile: state.profile || null
  });
})();
''';
  }

  static String _stopScript(String sessionId) {
    final key = jsonEncode(_stateKey(sessionId));
    return '''
(() => {
  const state = window[$key];
  if (!state) return;
  if (state.cleanup) state.cleanup();
  delete window[$key];
})();
''';
  }

  static String _stateKey(String sessionId) =>
      '__myagentWebInteractionCalibration_${sessionId.replaceAll(RegExp(r'[^A-Za-z0-9_]'), '_')}';

  static dynamic _decode(Object? value) {
    if (value == null) return null;
    final raw = value.toString().trim();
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
}

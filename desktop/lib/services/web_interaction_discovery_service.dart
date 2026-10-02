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
  let state = window[key];

  if (state && state.active) {
    return;
  }

  state = {
    active: true,
    complete: false,
    phase: "waiting_for_user",
    startedAt: Date.now(),
    input: null,
    submit: null,
    response: null,
    submitAction: null,
    responseBaseline: null,
    profile: null,
    error: null,
    cleanup: null,
    observer: null
  };

  window[key] = state;

  const isElement = (value) =>
      value != null && value.nodeType === 1 && typeof value.tagName === "string";

  const isVisible = (element) => {
    if (!isElement(element)) return false;
    const rect = element.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return false;
    const style = window.getComputedStyle(element);
    return style.display !== "none" &&
        style.visibility !== "hidden" &&
        style.pointerEvents !== "none";
  };

  const isInteractive = (element) => {
    if (!isElement(element)) return true;
    const tag = element.tagName;
    return (
      tag === "BUTTON" ||
      tag === "INPUT" ||
      tag === "TEXTAREA" ||
      tag === "SELECT" ||
      tag === "OPTION" ||
      tag === "NAV" ||
      tag === "HEADER" ||
      tag === "FOOTER" ||
      element.getAttribute("role") === "button"
    );
  };

  const uniqueAttributeSelector = (element, name, value) => {
    if (!value) return null;
    const selector =
        element.tagName.toLowerCase() +
        "[" + name + "=" + JSON.stringify(value) + "]";
    try {
      return document.querySelectorAll(selector).length === 1
          ? selector
          : null;
    } catch (_) {
      return null;
    }
  };

  const directSelector = (element) => {
    if (!isElement(element)) return null;

    // Prefer semantic attributes because SPA-generated IDs can change after render.
    const attributes = [
      ["data-testid", element.getAttribute("data-testid")],
      ["data-test", element.getAttribute("data-test")],
      ["name", element.getAttribute("name")],
      ["aria-label", element.getAttribute("aria-label")]
    ];

    for (let index = 0; index < attributes.length; index++) {
      const item = attributes[index];
      const selector = uniqueAttributeSelector(element, item[0], item[1]);
      if (selector) return selector;
    }

    const id = element.getAttribute("id");
    const generatedId = id && (/^_r_[a-z0-9]+_\$/i.test(id) ||
        /^[a-f0-9]{8}-[a-f0-9-]{20,}\$/i.test(id));
    if (id && !generatedId) {
      const selector = "[id=" + JSON.stringify(id) + "]";
      try {
        if (document.querySelectorAll(selector).length === 1) return selector;
      } catch (_) {}
    }
    return null;
  };
  const pathSelector = (element) => {
    const segments = [];
    let current = element;

    for (let depth = 0; current && depth < 6; depth++) {
      if (!isElement(current) || current === document.body) break;

      const direct = directSelector(current);
      if (direct) {
        segments.unshift(direct);
        break;
      }

      const tag = current.tagName.toLowerCase();
      let index = 1;
      let sibling = current;
      while (sibling && sibling.previousElementSibling) {
        sibling = sibling.previousElementSibling;
        if (sibling.tagName === current.tagName) index++;
      }

      segments.unshift(tag + ":nth-of-type(" + index + ")");
      current = current.parentElement;
    }

    const selector = segments.join(" > ");
    if (!selector || selector.length > 512) return null;

    try {
      return document.querySelectorAll(selector).length === 1
          ? selector
          : null;
    } catch (_) {
      return null;
    }
  };

  const selectorFor = (element) =>
      directSelector(element) || pathSelector(element);

  const fingerprintFor = (element) => {
    if (!isElement(element)) return null;
    const rect = element.getBoundingClientRect();
    const text = (element.innerText || element.textContent || "")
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
    if (!isVisible(element)) return null;
    const selector = selectorFor(element);
    if (!selector) return null;
    return {
      selector,
      fingerprint: fingerprintFor(element)
    };
  };

  const actionableTarget = (target) => {
    let current = isElement(target) ? target : null;
    for (let depth = 0; current && depth < 6; depth++) {
      const tag = current.tagName;
      const role = current.getAttribute("role");
      const type = current.getAttribute("type");
      if (
        tag === "BUTTON" ||
        role === "button" ||
        type === "submit" ||
        type === "button"
      ) {
        return current;
      }
      current = current.parentElement;
    }
    return isElement(target) ? target : null;
  };

  const looksLikeResponse = (element) => {
    if (!isVisible(element) || isInteractive(element)) return false;

    const text = (element.innerText || element.textContent || "")
        .replace(new RegExp(String.fromCharCode(92) + "s+", "g"), " ")
        .trim();

    if (text.length < 2 || text.length > 6000) return false;

    const metadata = [
      element.getAttribute("aria-label"),
      element.getAttribute("aria-live"),
      element.getAttribute("role"),
      element.getAttribute("data-role"),
      element.getAttribute("data-message-role"),
      typeof element.className === "string" ? element.className : ""
    ].filter(Boolean).join(" ").toLowerCase();

    return (
      metadata.indexOf("assistant") >= 0 ||
      metadata.indexOf("response") >= 0 ||
      metadata.indexOf("message") >= 0 ||
      metadata.indexOf("article") >= 0 ||
      metadata.indexOf("log") >= 0 ||
      Boolean(element.getAttribute("aria-live"))
    );
  };

  const chooseResponse = (startElement) => {
    let current = isElement(startElement) ? startElement : null;
    for (let depth = 0; current && depth < 6; depth++) {
      if (looksLikeResponse(current)) return current;
      current = current.parentElement;
    }
    return null;
  };

  const responseText = (element) =>
      (element.innerText || element.textContent || "").trim();

  const captureResponseBaseline = () => {
    const baseline = {};
    const candidates = document.querySelectorAll(
      "article,[role='log'],[aria-live],[data-message-role],[data-role]"
    );
    for (let index = 0; index < candidates.length; index++) {
      const element = candidates[index];
      if (!looksLikeResponse(element)) continue;
      const selector = selectorFor(element);
      if (selector) baseline[selector] = responseText(element);
    }
    return baseline;
  };

  const isNewResponseTransition = (element, selector) => {
    const baseline = state.responseBaseline;
    if (!baseline || !Object.prototype.hasOwnProperty.call(baseline, selector)) {
      return true;
    }
    return responseText(element) !== baseline[selector];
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
    state.complete = state.profile !== null;
    state.active = !state.complete;
    state.phase = state.complete ? "completed" : state.phase;
  };

  const onInput = (event) => {
    if (state.complete) return;
    const element = isElement(event.target) ? event.target : null;
    const description = describe(element);
    if (!description) return;
    state.input = description;
    state.phase = "input_observed";
  };

  const onKeyDown = (event) => {
    if (state.complete || event.key !== "Enter") return;

    const element = isElement(event.target) ? event.target : null;
    const description = describe(element);
    if (!description) return;

    state.input = state.input || description;
    state.submit = description;
    state.submitAction = "enter";
    state.responseBaseline = captureResponseBaseline();
    state.phase = "submit_observed";
  };

  const onClick = (event) => {
    if (state.complete) return;

    const element = actionableTarget(event.target);
    if (!element || !isVisible(element)) return;

    const description = describe(element);
    if (!description) return;

    const tag = element.tagName;
    const role = element.getAttribute("role");
    const type = element.getAttribute("type");
    if (
      tag !== "BUTTON" &&
      role !== "button" &&
      type !== "submit" &&
      type !== "button"
    ) {
      return;
    }

    state.submit = description;
    state.submitAction = "click";
    state.responseBaseline = captureResponseBaseline();
    state.phase = "submit_observed";
  };

  const candidateElements = (mutation) => {
    const values = [];
    if (isElement(mutation.target)) {
      values.push(mutation.target);
    } else if (mutation.target && isElement(mutation.target.parentElement)) {
      values.push(mutation.target.parentElement);
    }

    const addedNodes = mutation.addedNodes || [];
    for (let index = 0; index < addedNodes.length; index++) {
      const node = addedNodes[index];
      if (!isElement(node)) continue;
      values.push(node);

      const descendants = node.querySelectorAll
          ? node.querySelectorAll("*")
          : [];
      for (let childIndex = 0;
          childIndex < descendants.length && childIndex < 40;
          childIndex++) {
        values.push(descendants[childIndex]);
      }
    }
    return values;
  };

  const onMutation = (records) => {
    if (state.complete || !state.submit) return;

    for (let recordIndex = 0;
        recordIndex < records.length;
        recordIndex++) {
      const values = candidateElements(records[recordIndex]);
      for (let valueIndex = 0;
          valueIndex < values.length;
          valueIndex++) {
        const candidate = chooseResponse(values[valueIndex]);
        if (!candidate) continue;

        const description = describe(candidate);
        if (!description) continue;
        if (!isNewResponseTransition(candidate, description.selector)) continue;

        state.response = description;
        state.phase = "response_observed";
        finishIfPossible();
        if (state.complete) return;
      }
    }
  };

  const root = document.body || document.documentElement;
  if (!root) {
    state.active = false;
    state.phase = "waiting_for_dom";
    state.error = "document_root_unavailable";
    return;
  }

  try {
    document.addEventListener("input", onInput, true);
    document.addEventListener("keydown", onKeyDown, true);
    document.addEventListener("click", onClick, true);

    state.observer = new MutationObserver(onMutation);
    state.observer.observe(root, {
      subtree: true,
      childList: true,
      characterData: true
    });

    state.cleanup = () => {
      document.removeEventListener("input", onInput, true);
      document.removeEventListener("keydown", onKeyDown, true);
      document.removeEventListener("click", onClick, true);
      if (state.observer) state.observer.disconnect();
      state.active = false;
    };
  } catch (error) {
    state.active = false;
    state.phase = "error";
    state.error = String(error);
  }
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
    error: state.error || null,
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
      '__myagentWebInteractionCalibration_$sessionId';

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

import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

class ProviderFreshThreadException implements Exception {
  final String reason;

  const ProviderFreshThreadException(this.reason);

  @override
  String toString() => reason;
}

/// Establishes a new Provider-owned conversation without changing login state.
///
/// The Provider page remains an untrusted transport surface. A request can
/// proceed only after the canonical new-conversation route, empty turn list,
/// empty composer and request-scoped proof have all been observed.
class ProviderFreshThreadAdapter {
  static const Duration navigationTimeout = Duration(seconds: 15);
  static const Duration javascriptTimeout = Duration(seconds: 5);
  static const Duration pollInterval = Duration(milliseconds: 250);
  static const int maxProofPolls = 40;
  static const int maxOutboundPolls = 48;

  static final Map<String, int> _generations = <String, int>{};

  static const Map<String, _ProviderFreshThreadProfile> _profiles = {
    'chatgpt': _ProviderFreshThreadProfile(
      host: 'chatgpt.com',
      newThreadUrl: 'https://chatgpt.com/',
      newThreadPath: '/',
      assistantSelectors: [
        '[data-message-author-role="assistant"]',
        '[data-role="assistant"]',
        '[data-message-author="assistant"]',
        '.agent-turn',
      ],
      userSelectors: [
        '[data-message-author-role="user"]',
        '[data-role="user"]',
        '[data-message-author="user"]',
      ],
      composerSelectors: [
        '#prompt-textarea',
        '[data-testid="prompt-textarea"]',
        'div[contenteditable="true"][role="textbox"]',
        '[role="textbox"][contenteditable="true"]',
        'textarea',
      ],
    ),
    'claude': _ProviderFreshThreadProfile(
      host: 'claude.ai',
      newThreadUrl: 'https://claude.ai/new',
      newThreadPath: '/new',
      assistantSelectors: [
        '.font-claude-response',
        '[data-testid="ai-message"]',
        '[data-testid="message-assistant"]',
        '[data-testid="assistant-message"]',
      ],
      userSelectors: [
        '.font-user-message',
        '[data-testid="user-message"]',
        '[data-testid="human-message"]',
      ],
      composerSelectors: [
        '[contenteditable="true"][data-testid="chat-input"]',
        'div[contenteditable="true"]',
        'textarea',
      ],
    ),
    'gemini': _ProviderFreshThreadProfile(
      host: 'gemini.google.com',
      newThreadUrl: 'https://gemini.google.com/app',
      newThreadPath: '/app',
      assistantSelectors: [
        'model-response',
        'structured-content-container.model-response-text',
        '.model-response-text',
        '.response-content',
        '[data-test-id="model-response"]',
      ],
      userSelectors: [
        'user-query',
        '[data-test-id="user-query"]',
        '.user-query',
      ],
      composerSelectors: [
        'rich-textarea',
        'div[contenteditable="true"]',
        'textarea',
      ],
    ),
    'copilot': _ProviderFreshThreadProfile(
      host: 'copilot.microsoft.com',
      newThreadUrl: 'https://copilot.microsoft.com/',
      newThreadPath: '/',
      assistantSelectors: [
        '[data-content="assistant"]',
        '.bot-turn',
        '[data-testid="response-message"]',
      ],
      userSelectors: [
        '[data-content="user"]',
        '.user-turn',
        '[data-testid="user-message"]',
      ],
      composerSelectors: [
        'textarea',
        '[contenteditable="true"]',
        '[role="textbox"]',
      ],
    ),
    'perplexity': _ProviderFreshThreadProfile(
      host: 'perplexity.ai',
      newThreadUrl: 'https://www.perplexity.ai/',
      newThreadPath: '/',
      assistantSelectors: [
        '[data-testid="answer"]',
        '[data-testid="assistant"]',
        '.prose.text-pretty.dark\\:prose-invert',
        '[class*="prose"][class*="prose-invert"]',
      ],
      userSelectors: [
        '[data-testid="user-query"]',
        '[data-testid="question"]',
        '[data-testid="query-text"]',
      ],
      composerSelectors: [
        'textarea',
        '[contenteditable="true"]',
        '[role="textbox"]',
      ],
    ),
  };

  static String _normalizeProvider(String provider) =>
      provider.trim().toLowerCase().replaceFirst(RegExp(r'_web$'), '');

  static bool supports(String provider) =>
      _profiles.containsKey(_normalizeProvider(provider));

  @visibleForTesting
  static String? newThreadUrlForProvider(String provider) =>
      _profiles[_normalizeProvider(provider)]?.newThreadUrl;

  @visibleForTesting
  static String? newThreadPathForProvider(String provider) =>
      _profiles[_normalizeProvider(provider)]?.newThreadPath;

  @visibleForTesting
  static int generationForTesting(String provider) =>
      _generations[_normalizeProvider(provider)] ?? 0;

  @visibleForTesting
  static void resetForTesting() => _generations.clear();

  @visibleForTesting
  static String freshThreadRejectionDiagnostic({
    required String provider,
    required String requestId,
    required Map<String, dynamic> proof,
  }) {
    String safeValue(Object? value, RegExp allowed, String fallback) {
      if (value is! String || !allowed.hasMatch(value)) return fallback;
      return value.length > 80 ? value.substring(0, 80) : value;
    }

    String safeCount(Object? value) =>
        value is num && value >= 0 && value.isFinite
            ? value.toString()
            : 'unknown';
    String safeBool(Object? value) =>
        value is bool ? value.toString() : 'unknown';

    final safeProvider = safeValue(
      _normalizeProvider(provider),
      RegExp(r'^[a-z0-9_-]{1,40}
  @visibleForTesting
  static bool isFreshThreadProofValid(
    Map<String, dynamic>? proof, {
    required String provider,
    required String requestId,
    required int generation,
  }) {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || proof == null) return false;
    final path = proof['path'];
    final host = proof['host'];
    final routeIdentity = proof['route_identity'];
    final routeUri = routeIdentity is String ? Uri.tryParse(routeIdentity) : null;
    final assistantCount = proof['assistant_count'];
    final userCount = proof['user_count'];
    return proof['status'] == 'fresh' &&
        proof['request_id'] == requestId &&
        proof['generation'] == generation &&
        host is String &&
        _hostMatches(profile.host, host) &&
        path == profile.newThreadPath &&
        routeUri != null &&
        routeUri.scheme == 'https' &&
        routeUri.host == host &&
        routeUri.path == profile.newThreadPath &&
        routeUri.query.isEmpty &&
        routeUri.fragment.isEmpty &&
        proof['navigation_document_changed'] == true &&
        assistantCount is num &&
        assistantCount == 0 &&
        userCount is num &&
        userCount == 0 &&
        proof['composer_available'] == true &&
        proof['composer_empty'] == true;
  }

  @visibleForTesting
  static bool isOutboundPromptProofValid(
    Map<String, dynamic>? proof, {
    required String requestId,
    required int generation,
  }) {
    return proof != null &&
        proof['status'] == 'verified' &&
        proof['request_id'] == requestId &&
        proof['fresh_thread_generation'] == generation &&
        proof['prompt_verified'] == true &&
        proof['same_origin_post_count'] is num &&
        (proof['same_origin_post_count'] as num) >= 1;
  }

  static Future<int> establishFreshThread({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required bool Function() isCancelled,
  }) async {
    final normalizedProvider = _normalizeProvider(provider);
    final profile = _profiles[normalizedProvider];
    if (profile == null) {
      throw const ProviderFreshThreadException(
        'provider_isolation_unsupported',
      );
    }
    if (requestId.trim().isEmpty) {
      throw const ProviderFreshThreadException('invalid_request_identity');
    }
    if (isCancelled()) {
      throw const ProviderFreshThreadException('cancelled');
    }

    final generation = (_generations[normalizedProvider] ?? 0) + 1;
    try {
      final markerResult = await controller
          .runJavaScriptReturningResult(
            'window.__myagentFreshThreadNavigationMarker = ${jsonEncode(requestId)}; '
            'window.__myagentFreshThreadNavigationMarker === ${jsonEncode(requestId)};',
          )
          .timeout(javascriptTimeout);
      if (markerResult != true && markerResult.toString() != 'true') {
        throw const ProviderFreshThreadException(
          'provider_fresh_thread_marker_unavailable',
        );
      }
      await controller
          .loadRequest(Uri.parse(profile.newThreadUrl))
          .timeout(navigationTimeout);
    } on ProviderFreshThreadException {
      rethrow;
    } on TimeoutException {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_timeout',
      );
    } catch (_) {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_failed',
      );
    }

    final script = _freshThreadProofScript(
      profile: profile,
      requestId: requestId,
      generation: generation,
    );
    for (var attempt = 0; attempt < maxProofPolls; attempt++) {
      if (isCancelled()) {
        throw const ProviderFreshThreadException('cancelled');
      }
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isFreshThreadProofValid(
          proof,
          provider: provider,
          requestId: requestId,
          generation: generation,
        )) {
          _generations[normalizedProvider] = generation;
          return generation;
        }
        if (proof?['status'] == 'contaminated') {
          debugPrint(
            freshThreadRejectionDiagnostic(
              provider: normalizedProvider,
              requestId: requestId,
              proof: proof!,
            ),
          );
          throw const ProviderFreshThreadException(
            'provider_fresh_thread_contaminated',
          );
        }
      } on ProviderFreshThreadException {
        rethrow;
      } catch (_) {
        // Navigation may still be committing. The next bounded poll rechecks
        // the host, canonical route and empty conversation surface.
      }
      await Future<void>.delayed(pollInterval);
    }

    throw const ProviderFreshThreadException(
      'provider_fresh_thread_unavailable',
    );
  }

  static String _freshThreadProofScript({
    required _ProviderFreshThreadProfile profile,
    required String requestId,
    required int generation,
  }) {
    final profileJson = jsonEncode(profile.toJson());
    return r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  const hostAllowed = location.protocol === 'https:' &&
    (host === profile.host || host.endsWith('.' + profile.host));
  if (!hostAllowed || path !== profile.new_thread_path) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (window.__myagentFreshThreadNavigationMarker === requestId) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (document.readyState === 'loading') {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  const visible = (node) => {
    if (!node || !node.isConnected) return false;
    const rect = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    return rect.width > 0 && rect.height > 0 &&
      style.display !== 'none' && style.visibility !== 'hidden' &&
      style.opacity !== '0';
  };
  const countVisible = (selectors) => {
    const found = new Set();
    for (const selector of selectors) {
      try {
        for (const node of document.querySelectorAll(selector)) {
          if (visible(node)) found.add(node);
        }
      } catch (_) {}
    }
    return found.size;
  };
  const assistantCount = countVisible(profile.assistant_selectors);
  const userCount = countVisible(profile.user_selectors);
  let composer = null;
  for (const selector of profile.composer_selectors) {
    try {
      composer = Array.from(document.querySelectorAll(selector)).find((node) =>
        visible(node) && !node.disabled &&
        node.getAttribute('aria-disabled') !== 'true'
      ) || null;
    } catch (_) {}
    if (composer) break;
  }
  let composerText = '';
  if (composer) {
    if (composer.value !== undefined) {
      composerText = String(composer.value || '');
    } else {
      composerText = String(composer.innerText || composer.textContent || '');
    }
  }
  const composerEmpty = composer ? composerText.trim().length === 0 : null;
  if (assistantCount > 0 || userCount > 0) {
    return JSON.stringify({
      status:'contaminated',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount,
      composer_available:Boolean(composer),
      composer_empty:composerEmpty
    });
  }
  if (!composer) {
    return JSON.stringify({
      status:'pending',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount,
      composer_available:Boolean(composer)
    });
  }
  const proof = {
    status:composerEmpty ? 'fresh' : 'contaminated',
    request_id:requestId,
    generation:generation,
    host:host,
    path:path,
    route_identity:location.origin + path,
    assistant_count:assistantCount,
    user_count:userCount,
    composer_available:true,
    composer_empty:composerEmpty,
    navigation_document_changed:true,
    established_at:Date.now()
  };
  if (proof.status === 'fresh') {
    window.__myagentFreshThreadProof = proof;
  }
  return JSON.stringify(proof);
})();
'''
        .replaceAll('__PROFILE__', profileJson)
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
  }

  static Future<bool> armOutboundPromptProbe({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required String prompt,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1 || prompt.isEmpty) return false;
    final script = r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const expectedPrompt = __PROMPT__;
  const proof = window.__myagentFreshThreadProof;
  const host = String(location.hostname || '').toLowerCase();
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== requestId || proof.generation !== generation ||
      location.protocol !== 'https:' || proof.host !== host ||
      (host !== profile.host && !host.endsWith('.' + profile.host)) ||
      proof.path !== profile.new_thread_path ||
      proof.assistant_count !== 0 || proof.user_count !== 0 ||
      proof.composer_available !== true || proof.composer_empty !== true) {
    return JSON.stringify({success:false, reason:'fresh_thread_proof_mismatch'});
  }

  const state = {
    request_id:requestId,
    fresh_thread_generation:generation,
    expected_prompt:expectedPrompt,
    status:'pending',
    prompt_verified:false,
    same_origin_post_count:0,
    verified_at:0
  };
  window.__myagentOutboundPromptProbe = state;

  const containsExactPrompt = (value, depth) => {
    if (depth > 16 || value == null) return false;
    if (typeof value === 'string') return value === expectedPrompt;
    if (Array.isArray(value)) {
      return value.some((item) => containsExactPrompt(item, depth + 1));
    }
    if (typeof value === 'object') {
      return Object.keys(value).some((key) =>
        containsExactPrompt(value[key], depth + 1)
      );
    }
    return false;
  };
  const bodyText = async (body) => {
    try {
      if (typeof body === 'string') return body;
      if (body instanceof URLSearchParams) {
        return JSON.stringify(Array.from(body.values()));
      }
      if (typeof FormData !== 'undefined' && body instanceof FormData) {
        const values = [];
        for (const entry of body.entries()) {
          if (typeof entry[1] === 'string') values.push(entry[1]);
        }
        return JSON.stringify(values);
      }
      if (body && typeof body.clone === 'function') {
        const cloned = body.clone();
        if (cloned && typeof cloned.text === 'function') {
          return await cloned.text();
        }
      }
      if (body && typeof body.text === 'function') return await body.text();
    } catch (_) {}
    return null;
  };
  const inspect = async (body, url, method, capturedState) => {
    if (capturedState !== window.__myagentOutboundPromptProbe ||
        String(method || '').toUpperCase() !== 'POST') return;
    let parsedUrl;
    try { parsedUrl = new URL(String(url || ''), location.href); } catch (_) { return; }
    if (parsedUrl.origin !== location.origin ||
        (parsedUrl.hostname !== profile.host &&
         !parsedUrl.hostname.endsWith('.' + profile.host))) return;
    capturedState.same_origin_post_count += 1;
    const text = await bodyText(body);
    if (typeof text !== 'string' || text.length === 0) return;
    let matches = text === expectedPrompt;
    if (!matches) {
      try { matches = containsExactPrompt(JSON.parse(text), 0); } catch (_) {}
    }
    if (!matches) {
      try {
        matches = Array.from(new URLSearchParams(text).values())
          .some((value) => value === expectedPrompt);
      } catch (_) {}
    }
    if (matches &&
        capturedState === window.__myagentOutboundPromptProbe &&
        capturedState.request_id === requestId &&
        capturedState.fresh_thread_generation === generation) {
      capturedState.prompt_verified = true;
      capturedState.status = 'verified';
      capturedState.verified_at = Date.now();
    }
  };

  if (!window.__myagentOutboundPromptHooksInstalled) {
    const originalFetch = window.fetch;
    if (typeof originalFetch !== 'function') {
      return JSON.stringify({success:false, reason:'outbound_fetch_unavailable'});
    }
    window.fetch = function(input, init) {
      const method = (init && init.method) ||
        (input && input.method) || 'GET';
      const url = typeof input === 'string' ? input :
        (input && input.url) || '';
      const body = init && Object.prototype.hasOwnProperty.call(init, 'body')
        ? init.body
        : (input && typeof input.clone === 'function' ? input.clone() : null);
      const capturedState = window.__myagentOutboundPromptProbe;
      void inspect(body, url, method, capturedState);
      return originalFetch.apply(this, arguments);
    };

    const xhr = window.XMLHttpRequest && window.XMLHttpRequest.prototype;
    if (xhr && typeof xhr.open === 'function' && typeof xhr.send === 'function') {
      const originalOpen = xhr.open;
      const originalSend = xhr.send;
      xhr.open = function(method, url) {
        this.__myagentOutboundMethod = method;
        this.__myagentOutboundUrl = url;
        return originalOpen.apply(this, arguments);
      };
      xhr.send = function(body) {
        const capturedState = window.__myagentOutboundPromptProbe;
        void inspect(
          body,
          this.__myagentOutboundUrl,
          this.__myagentOutboundMethod,
          capturedState
        );
        return originalSend.apply(this, arguments);
      };
    }
    window.__myagentOutboundPromptHooksInstalled = true;
  }
  return JSON.stringify({success:true, request_id:requestId, generation:generation});
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString())
        .replaceAll('__PROMPT__', jsonEncode(prompt));
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      final result = _decodeMap(raw);
      return result?['success'] == true &&
          result?['request_id'] == requestId &&
          result?['generation'] == generation;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> waitForOutboundPromptVerification({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required bool Function() isCancelled,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const probe = window.__myagentOutboundPromptProbe;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== __REQUEST_ID__ ||
      proof.generation !== __GENERATION__ ||
      location.protocol !== 'https:' || proof.host !== host ||
      path !== profile.new_thread_path ||
      !probe || probe.request_id !== __REQUEST_ID__ ||
      probe.fresh_thread_generation !== __GENERATION__) {
    return null;
  }
  return JSON.stringify({
    status:probe.status,
    request_id:probe.request_id,
    fresh_thread_generation:probe.fresh_thread_generation,
    prompt_verified:probe.prompt_verified === true,
    same_origin_post_count:Number(probe.same_origin_post_count || 0)
  });
})();
'''.replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());

    for (var attempt = 0; attempt < maxOutboundPolls; attempt++) {
      if (isCancelled()) return false;
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isOutboundPromptProofValid(
          proof,
          requestId: requestId,
          generation: generation,
        )) {
          return true;
        }
        if (proof == null) return false;
      } catch (_) {
        return false;
      }
      await Future<void>.delayed(pollInterval);
    }
    return false;
  }

  static Future<bool> hasCurrentFreshThreadProof({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  return Boolean(
    proof && proof.status === 'fresh' &&
    location.protocol === 'https:' &&
    proof.request_id === __REQUEST_ID__ &&
    proof.generation === __GENERATION__ &&
    proof.host === host && proof.path === path &&
    path === profile.new_thread_path &&
    (host === profile.host || host.endsWith('.' + profile.host)) &&
    proof.assistant_count === 0 && proof.user_count === 0 &&
    proof.composer_available === true && proof.composer_empty === true
  );
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      return raw == true || raw.toString() == 'true';
    } catch (_) {
      return false;
    }
  }

  static Future<void> clearRequestProbe({
    required WebViewController controller,
    required String requestId,
    required int generation,
  }) async {
    final script = r'''
(() => {
  const probe = window.__myagentOutboundPromptProbe;
  if (probe && probe.request_id === __REQUEST_ID__ &&
      probe.fresh_thread_generation === __GENERATION__) {
    probe.expected_prompt = '';
    probe.status = 'consumed';
    probe.prompt_verified = false;
  }
  return true;
})();
'''
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      await controller.runJavaScriptReturningResult(script);
    } catch (_) {}
  }

  static bool _hostMatches(String expected, String actual) =>
      actual == expected || actual.endsWith('.' + expected);

  static Map<String, dynamic>? _decodeMap(Object? value) {
    Object? decoded = value;
    try {
      if (decoded is String) {
        decoded = jsonDecode(decoded);
        if (decoded is String) decoded = jsonDecode(decoded);
      }
    } catch (_) {
      return null;
    }
    if (decoded is Map<String, dynamic>) return decoded;
    if (decoded is Map) return Map<String, dynamic>.from(decoded);
    return null;
  }
}

class _ProviderFreshThreadProfile {
  final String host;
  final String newThreadUrl;
  final String newThreadPath;
  final List<String> assistantSelectors;
  final List<String> userSelectors;
  final List<String> composerSelectors;

  const _ProviderFreshThreadProfile({
    required this.host,
    required this.newThreadUrl,
    required this.newThreadPath,
    required this.assistantSelectors,
    required this.userSelectors,
    required this.composerSelectors,
  });

  Map<String, Object> toJson() => {
        'host': host,
        'new_thread_path': newThreadPath,
        'assistant_selectors': assistantSelectors,
        'user_selectors': userSelectors,
        'composer_selectors': composerSelectors,
      };
}
),
      'unknown',
    );
    final safeRequestId = safeValue(
      requestId,
      RegExp(r'^[A-Za-z0-9_-]{1,64}
  @visibleForTesting
  static bool isFreshThreadProofValid(
    Map<String, dynamic>? proof, {
    required String provider,
    required String requestId,
    required int generation,
  }) {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || proof == null) return false;
    final path = proof['path'];
    final host = proof['host'];
    final routeIdentity = proof['route_identity'];
    final routeUri = routeIdentity is String ? Uri.tryParse(routeIdentity) : null;
    final assistantCount = proof['assistant_count'];
    final userCount = proof['user_count'];
    return proof['status'] == 'fresh' &&
        proof['request_id'] == requestId &&
        proof['generation'] == generation &&
        host is String &&
        _hostMatches(profile.host, host) &&
        path == profile.newThreadPath &&
        routeUri != null &&
        routeUri.scheme == 'https' &&
        routeUri.host == host &&
        routeUri.path == profile.newThreadPath &&
        routeUri.query.isEmpty &&
        routeUri.fragment.isEmpty &&
        proof['navigation_document_changed'] == true &&
        assistantCount is num &&
        assistantCount == 0 &&
        userCount is num &&
        userCount == 0 &&
        proof['composer_available'] == true &&
        proof['composer_empty'] == true;
  }

  @visibleForTesting
  static bool isOutboundPromptProofValid(
    Map<String, dynamic>? proof, {
    required String requestId,
    required int generation,
  }) {
    return proof != null &&
        proof['status'] == 'verified' &&
        proof['request_id'] == requestId &&
        proof['fresh_thread_generation'] == generation &&
        proof['prompt_verified'] == true &&
        proof['same_origin_post_count'] is num &&
        (proof['same_origin_post_count'] as num) >= 1;
  }

  static Future<int> establishFreshThread({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required bool Function() isCancelled,
  }) async {
    final normalizedProvider = _normalizeProvider(provider);
    final profile = _profiles[normalizedProvider];
    if (profile == null) {
      throw const ProviderFreshThreadException(
        'provider_isolation_unsupported',
      );
    }
    if (requestId.trim().isEmpty) {
      throw const ProviderFreshThreadException('invalid_request_identity');
    }
    if (isCancelled()) {
      throw const ProviderFreshThreadException('cancelled');
    }

    final generation = (_generations[normalizedProvider] ?? 0) + 1;
    try {
      final markerResult = await controller
          .runJavaScriptReturningResult(
            'window.__myagentFreshThreadNavigationMarker = ${jsonEncode(requestId)}; '
            'window.__myagentFreshThreadNavigationMarker === ${jsonEncode(requestId)};',
          )
          .timeout(javascriptTimeout);
      if (markerResult != true && markerResult.toString() != 'true') {
        throw const ProviderFreshThreadException(
          'provider_fresh_thread_marker_unavailable',
        );
      }
      await controller
          .loadRequest(Uri.parse(profile.newThreadUrl))
          .timeout(navigationTimeout);
    } on ProviderFreshThreadException {
      rethrow;
    } on TimeoutException {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_timeout',
      );
    } catch (_) {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_failed',
      );
    }

    final script = _freshThreadProofScript(
      profile: profile,
      requestId: requestId,
      generation: generation,
    );
    for (var attempt = 0; attempt < maxProofPolls; attempt++) {
      if (isCancelled()) {
        throw const ProviderFreshThreadException('cancelled');
      }
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isFreshThreadProofValid(
          proof,
          provider: provider,
          requestId: requestId,
          generation: generation,
        )) {
          _generations[normalizedProvider] = generation;
          return generation;
        }
        if (proof?['status'] == 'contaminated') {
          throw const ProviderFreshThreadException(
            'provider_fresh_thread_contaminated',
          );
        }
      } on ProviderFreshThreadException {
        rethrow;
      } catch (_) {
        // Navigation may still be committing. The next bounded poll rechecks
        // the host, canonical route and empty conversation surface.
      }
      await Future<void>.delayed(pollInterval);
    }

    throw const ProviderFreshThreadException(
      'provider_fresh_thread_unavailable',
    );
  }

  static String _freshThreadProofScript({
    required _ProviderFreshThreadProfile profile,
    required String requestId,
    required int generation,
  }) {
    final profileJson = jsonEncode(profile.toJson());
    return r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  const hostAllowed = location.protocol === 'https:' &&
    (host === profile.host || host.endsWith('.' + profile.host));
  if (!hostAllowed || path !== profile.new_thread_path) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (window.__myagentFreshThreadNavigationMarker === requestId) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (document.readyState === 'loading') {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  const visible = (node) => {
    if (!node || !node.isConnected) return false;
    const rect = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    return rect.width > 0 && rect.height > 0 &&
      style.display !== 'none' && style.visibility !== 'hidden' &&
      style.opacity !== '0';
  };
  const countVisible = (selectors) => {
    const found = new Set();
    for (const selector of selectors) {
      try {
        for (const node of document.querySelectorAll(selector)) {
          if (visible(node)) found.add(node);
        }
      } catch (_) {}
    }
    return found.size;
  };
  const assistantCount = countVisible(profile.assistant_selectors);
  const userCount = countVisible(profile.user_selectors);
  let composer = null;
  for (const selector of profile.composer_selectors) {
    try {
      composer = Array.from(document.querySelectorAll(selector)).find((node) =>
        visible(node) && !node.disabled &&
        node.getAttribute('aria-disabled') !== 'true'
      ) || null;
    } catch (_) {}
    if (composer) break;
  }
  if (assistantCount > 0 || userCount > 0) {
    return JSON.stringify({
      status:'contaminated',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount
    });
  }
  if (!composer) {
    return JSON.stringify({
      status:'pending',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount,
      composer_available:Boolean(composer)
    });
  }
  let composerText = '';
  if (composer.value !== undefined) {
    composerText = String(composer.value || '');
  } else {
    composerText = String(composer.innerText || composer.textContent || '');
  }
  const proof = {
    status:composerText.trim().length === 0 ? 'fresh' : 'contaminated',
    request_id:requestId,
    generation:generation,
    host:host,
    path:path,
    route_identity:location.origin + path,
    assistant_count:assistantCount,
    user_count:userCount,
    composer_available:true,
    composer_empty:composerText.trim().length === 0,
    navigation_document_changed:true,
    established_at:Date.now()
  };
  if (proof.status === 'fresh') {
    window.__myagentFreshThreadProof = proof;
  }
  return JSON.stringify(proof);
})();
'''
        .replaceAll('__PROFILE__', profileJson)
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
  }

  static Future<bool> armOutboundPromptProbe({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required String prompt,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1 || prompt.isEmpty) return false;
    final script = r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const expectedPrompt = __PROMPT__;
  const proof = window.__myagentFreshThreadProof;
  const host = String(location.hostname || '').toLowerCase();
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== requestId || proof.generation !== generation ||
      location.protocol !== 'https:' || proof.host !== host ||
      (host !== profile.host && !host.endsWith('.' + profile.host)) ||
      proof.path !== profile.new_thread_path ||
      proof.assistant_count !== 0 || proof.user_count !== 0 ||
      proof.composer_available !== true || proof.composer_empty !== true) {
    return JSON.stringify({success:false, reason:'fresh_thread_proof_mismatch'});
  }

  const state = {
    request_id:requestId,
    fresh_thread_generation:generation,
    expected_prompt:expectedPrompt,
    status:'pending',
    prompt_verified:false,
    same_origin_post_count:0,
    verified_at:0
  };
  window.__myagentOutboundPromptProbe = state;

  const containsExactPrompt = (value, depth) => {
    if (depth > 16 || value == null) return false;
    if (typeof value === 'string') return value === expectedPrompt;
    if (Array.isArray(value)) {
      return value.some((item) => containsExactPrompt(item, depth + 1));
    }
    if (typeof value === 'object') {
      return Object.keys(value).some((key) =>
        containsExactPrompt(value[key], depth + 1)
      );
    }
    return false;
  };
  const bodyText = async (body) => {
    try {
      if (typeof body === 'string') return body;
      if (body instanceof URLSearchParams) {
        return JSON.stringify(Array.from(body.values()));
      }
      if (typeof FormData !== 'undefined' && body instanceof FormData) {
        const values = [];
        for (const entry of body.entries()) {
          if (typeof entry[1] === 'string') values.push(entry[1]);
        }
        return JSON.stringify(values);
      }
      if (body && typeof body.clone === 'function') {
        const cloned = body.clone();
        if (cloned && typeof cloned.text === 'function') {
          return await cloned.text();
        }
      }
      if (body && typeof body.text === 'function') return await body.text();
    } catch (_) {}
    return null;
  };
  const inspect = async (body, url, method, capturedState) => {
    if (capturedState !== window.__myagentOutboundPromptProbe ||
        String(method || '').toUpperCase() !== 'POST') return;
    let parsedUrl;
    try { parsedUrl = new URL(String(url || ''), location.href); } catch (_) { return; }
    if (parsedUrl.origin !== location.origin ||
        (parsedUrl.hostname !== profile.host &&
         !parsedUrl.hostname.endsWith('.' + profile.host))) return;
    capturedState.same_origin_post_count += 1;
    const text = await bodyText(body);
    if (typeof text !== 'string' || text.length === 0) return;
    let matches = text === expectedPrompt;
    if (!matches) {
      try { matches = containsExactPrompt(JSON.parse(text), 0); } catch (_) {}
    }
    if (!matches) {
      try {
        matches = Array.from(new URLSearchParams(text).values())
          .some((value) => value === expectedPrompt);
      } catch (_) {}
    }
    if (matches &&
        capturedState === window.__myagentOutboundPromptProbe &&
        capturedState.request_id === requestId &&
        capturedState.fresh_thread_generation === generation) {
      capturedState.prompt_verified = true;
      capturedState.status = 'verified';
      capturedState.verified_at = Date.now();
    }
  };

  if (!window.__myagentOutboundPromptHooksInstalled) {
    const originalFetch = window.fetch;
    if (typeof originalFetch !== 'function') {
      return JSON.stringify({success:false, reason:'outbound_fetch_unavailable'});
    }
    window.fetch = function(input, init) {
      const method = (init && init.method) ||
        (input && input.method) || 'GET';
      const url = typeof input === 'string' ? input :
        (input && input.url) || '';
      const body = init && Object.prototype.hasOwnProperty.call(init, 'body')
        ? init.body
        : (input && typeof input.clone === 'function' ? input.clone() : null);
      const capturedState = window.__myagentOutboundPromptProbe;
      void inspect(body, url, method, capturedState);
      return originalFetch.apply(this, arguments);
    };

    const xhr = window.XMLHttpRequest && window.XMLHttpRequest.prototype;
    if (xhr && typeof xhr.open === 'function' && typeof xhr.send === 'function') {
      const originalOpen = xhr.open;
      const originalSend = xhr.send;
      xhr.open = function(method, url) {
        this.__myagentOutboundMethod = method;
        this.__myagentOutboundUrl = url;
        return originalOpen.apply(this, arguments);
      };
      xhr.send = function(body) {
        const capturedState = window.__myagentOutboundPromptProbe;
        void inspect(
          body,
          this.__myagentOutboundUrl,
          this.__myagentOutboundMethod,
          capturedState
        );
        return originalSend.apply(this, arguments);
      };
    }
    window.__myagentOutboundPromptHooksInstalled = true;
  }
  return JSON.stringify({success:true, request_id:requestId, generation:generation});
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString())
        .replaceAll('__PROMPT__', jsonEncode(prompt));
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      final result = _decodeMap(raw);
      return result?['success'] == true &&
          result?['request_id'] == requestId &&
          result?['generation'] == generation;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> waitForOutboundPromptVerification({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required bool Function() isCancelled,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const probe = window.__myagentOutboundPromptProbe;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== __REQUEST_ID__ ||
      proof.generation !== __GENERATION__ ||
      location.protocol !== 'https:' || proof.host !== host ||
      path !== profile.new_thread_path ||
      !probe || probe.request_id !== __REQUEST_ID__ ||
      probe.fresh_thread_generation !== __GENERATION__) {
    return null;
  }
  return JSON.stringify({
    status:probe.status,
    request_id:probe.request_id,
    fresh_thread_generation:probe.fresh_thread_generation,
    prompt_verified:probe.prompt_verified === true,
    same_origin_post_count:Number(probe.same_origin_post_count || 0)
  });
})();
'''.replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());

    for (var attempt = 0; attempt < maxOutboundPolls; attempt++) {
      if (isCancelled()) return false;
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isOutboundPromptProofValid(
          proof,
          requestId: requestId,
          generation: generation,
        )) {
          return true;
        }
        if (proof == null) return false;
      } catch (_) {
        return false;
      }
      await Future<void>.delayed(pollInterval);
    }
    return false;
  }

  static Future<bool> hasCurrentFreshThreadProof({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  return Boolean(
    proof && proof.status === 'fresh' &&
    location.protocol === 'https:' &&
    proof.request_id === __REQUEST_ID__ &&
    proof.generation === __GENERATION__ &&
    proof.host === host && proof.path === path &&
    path === profile.new_thread_path &&
    (host === profile.host || host.endsWith('.' + profile.host)) &&
    proof.assistant_count === 0 && proof.user_count === 0 &&
    proof.composer_available === true && proof.composer_empty === true
  );
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      return raw == true || raw.toString() == 'true';
    } catch (_) {
      return false;
    }
  }

  static Future<void> clearRequestProbe({
    required WebViewController controller,
    required String requestId,
    required int generation,
  }) async {
    final script = r'''
(() => {
  const probe = window.__myagentOutboundPromptProbe;
  if (probe && probe.request_id === __REQUEST_ID__ &&
      probe.fresh_thread_generation === __GENERATION__) {
    probe.expected_prompt = '';
    probe.status = 'consumed';
    probe.prompt_verified = false;
  }
  return true;
})();
'''
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      await controller.runJavaScriptReturningResult(script);
    } catch (_) {}
  }

  static bool _hostMatches(String expected, String actual) =>
      actual == expected || actual.endsWith('.' + expected);

  static Map<String, dynamic>? _decodeMap(Object? value) {
    Object? decoded = value;
    try {
      if (decoded is String) {
        decoded = jsonDecode(decoded);
        if (decoded is String) decoded = jsonDecode(decoded);
      }
    } catch (_) {
      return null;
    }
    if (decoded is Map<String, dynamic>) return decoded;
    if (decoded is Map) return Map<String, dynamic>.from(decoded);
    return null;
  }
}

class _ProviderFreshThreadProfile {
  final String host;
  final String newThreadUrl;
  final String newThreadPath;
  final List<String> assistantSelectors;
  final List<String> userSelectors;
  final List<String> composerSelectors;

  const _ProviderFreshThreadProfile({
    required this.host,
    required this.newThreadUrl,
    required this.newThreadPath,
    required this.assistantSelectors,
    required this.userSelectors,
    required this.composerSelectors,
  });

  Map<String, Object> toJson() => {
        'host': host,
        'new_thread_path': newThreadPath,
        'assistant_selectors': assistantSelectors,
        'user_selectors': userSelectors,
        'composer_selectors': composerSelectors,
      };
}
),
      'redacted',
    );
    final host = safeValue(
      proof['host'],
      RegExp(r'^[a-z0-9.-]{1,253}
  @visibleForTesting
  static bool isFreshThreadProofValid(
    Map<String, dynamic>? proof, {
    required String provider,
    required String requestId,
    required int generation,
  }) {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || proof == null) return false;
    final path = proof['path'];
    final host = proof['host'];
    final routeIdentity = proof['route_identity'];
    final routeUri = routeIdentity is String ? Uri.tryParse(routeIdentity) : null;
    final assistantCount = proof['assistant_count'];
    final userCount = proof['user_count'];
    return proof['status'] == 'fresh' &&
        proof['request_id'] == requestId &&
        proof['generation'] == generation &&
        host is String &&
        _hostMatches(profile.host, host) &&
        path == profile.newThreadPath &&
        routeUri != null &&
        routeUri.scheme == 'https' &&
        routeUri.host == host &&
        routeUri.path == profile.newThreadPath &&
        routeUri.query.isEmpty &&
        routeUri.fragment.isEmpty &&
        proof['navigation_document_changed'] == true &&
        assistantCount is num &&
        assistantCount == 0 &&
        userCount is num &&
        userCount == 0 &&
        proof['composer_available'] == true &&
        proof['composer_empty'] == true;
  }

  @visibleForTesting
  static bool isOutboundPromptProofValid(
    Map<String, dynamic>? proof, {
    required String requestId,
    required int generation,
  }) {
    return proof != null &&
        proof['status'] == 'verified' &&
        proof['request_id'] == requestId &&
        proof['fresh_thread_generation'] == generation &&
        proof['prompt_verified'] == true &&
        proof['same_origin_post_count'] is num &&
        (proof['same_origin_post_count'] as num) >= 1;
  }

  static Future<int> establishFreshThread({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required bool Function() isCancelled,
  }) async {
    final normalizedProvider = _normalizeProvider(provider);
    final profile = _profiles[normalizedProvider];
    if (profile == null) {
      throw const ProviderFreshThreadException(
        'provider_isolation_unsupported',
      );
    }
    if (requestId.trim().isEmpty) {
      throw const ProviderFreshThreadException('invalid_request_identity');
    }
    if (isCancelled()) {
      throw const ProviderFreshThreadException('cancelled');
    }

    final generation = (_generations[normalizedProvider] ?? 0) + 1;
    try {
      final markerResult = await controller
          .runJavaScriptReturningResult(
            'window.__myagentFreshThreadNavigationMarker = ${jsonEncode(requestId)}; '
            'window.__myagentFreshThreadNavigationMarker === ${jsonEncode(requestId)};',
          )
          .timeout(javascriptTimeout);
      if (markerResult != true && markerResult.toString() != 'true') {
        throw const ProviderFreshThreadException(
          'provider_fresh_thread_marker_unavailable',
        );
      }
      await controller
          .loadRequest(Uri.parse(profile.newThreadUrl))
          .timeout(navigationTimeout);
    } on ProviderFreshThreadException {
      rethrow;
    } on TimeoutException {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_timeout',
      );
    } catch (_) {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_failed',
      );
    }

    final script = _freshThreadProofScript(
      profile: profile,
      requestId: requestId,
      generation: generation,
    );
    for (var attempt = 0; attempt < maxProofPolls; attempt++) {
      if (isCancelled()) {
        throw const ProviderFreshThreadException('cancelled');
      }
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isFreshThreadProofValid(
          proof,
          provider: provider,
          requestId: requestId,
          generation: generation,
        )) {
          _generations[normalizedProvider] = generation;
          return generation;
        }
        if (proof?['status'] == 'contaminated') {
          throw const ProviderFreshThreadException(
            'provider_fresh_thread_contaminated',
          );
        }
      } on ProviderFreshThreadException {
        rethrow;
      } catch (_) {
        // Navigation may still be committing. The next bounded poll rechecks
        // the host, canonical route and empty conversation surface.
      }
      await Future<void>.delayed(pollInterval);
    }

    throw const ProviderFreshThreadException(
      'provider_fresh_thread_unavailable',
    );
  }

  static String _freshThreadProofScript({
    required _ProviderFreshThreadProfile profile,
    required String requestId,
    required int generation,
  }) {
    final profileJson = jsonEncode(profile.toJson());
    return r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  const hostAllowed = location.protocol === 'https:' &&
    (host === profile.host || host.endsWith('.' + profile.host));
  if (!hostAllowed || path !== profile.new_thread_path) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (window.__myagentFreshThreadNavigationMarker === requestId) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (document.readyState === 'loading') {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  const visible = (node) => {
    if (!node || !node.isConnected) return false;
    const rect = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    return rect.width > 0 && rect.height > 0 &&
      style.display !== 'none' && style.visibility !== 'hidden' &&
      style.opacity !== '0';
  };
  const countVisible = (selectors) => {
    const found = new Set();
    for (const selector of selectors) {
      try {
        for (const node of document.querySelectorAll(selector)) {
          if (visible(node)) found.add(node);
        }
      } catch (_) {}
    }
    return found.size;
  };
  const assistantCount = countVisible(profile.assistant_selectors);
  const userCount = countVisible(profile.user_selectors);
  let composer = null;
  for (const selector of profile.composer_selectors) {
    try {
      composer = Array.from(document.querySelectorAll(selector)).find((node) =>
        visible(node) && !node.disabled &&
        node.getAttribute('aria-disabled') !== 'true'
      ) || null;
    } catch (_) {}
    if (composer) break;
  }
  if (assistantCount > 0 || userCount > 0) {
    return JSON.stringify({
      status:'contaminated',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount
    });
  }
  if (!composer) {
    return JSON.stringify({
      status:'pending',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount,
      composer_available:Boolean(composer)
    });
  }
  let composerText = '';
  if (composer.value !== undefined) {
    composerText = String(composer.value || '');
  } else {
    composerText = String(composer.innerText || composer.textContent || '');
  }
  const proof = {
    status:composerText.trim().length === 0 ? 'fresh' : 'contaminated',
    request_id:requestId,
    generation:generation,
    host:host,
    path:path,
    route_identity:location.origin + path,
    assistant_count:assistantCount,
    user_count:userCount,
    composer_available:true,
    composer_empty:composerText.trim().length === 0,
    navigation_document_changed:true,
    established_at:Date.now()
  };
  if (proof.status === 'fresh') {
    window.__myagentFreshThreadProof = proof;
  }
  return JSON.stringify(proof);
})();
'''
        .replaceAll('__PROFILE__', profileJson)
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
  }

  static Future<bool> armOutboundPromptProbe({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required String prompt,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1 || prompt.isEmpty) return false;
    final script = r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const expectedPrompt = __PROMPT__;
  const proof = window.__myagentFreshThreadProof;
  const host = String(location.hostname || '').toLowerCase();
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== requestId || proof.generation !== generation ||
      location.protocol !== 'https:' || proof.host !== host ||
      (host !== profile.host && !host.endsWith('.' + profile.host)) ||
      proof.path !== profile.new_thread_path ||
      proof.assistant_count !== 0 || proof.user_count !== 0 ||
      proof.composer_available !== true || proof.composer_empty !== true) {
    return JSON.stringify({success:false, reason:'fresh_thread_proof_mismatch'});
  }

  const state = {
    request_id:requestId,
    fresh_thread_generation:generation,
    expected_prompt:expectedPrompt,
    status:'pending',
    prompt_verified:false,
    same_origin_post_count:0,
    verified_at:0
  };
  window.__myagentOutboundPromptProbe = state;

  const containsExactPrompt = (value, depth) => {
    if (depth > 16 || value == null) return false;
    if (typeof value === 'string') return value === expectedPrompt;
    if (Array.isArray(value)) {
      return value.some((item) => containsExactPrompt(item, depth + 1));
    }
    if (typeof value === 'object') {
      return Object.keys(value).some((key) =>
        containsExactPrompt(value[key], depth + 1)
      );
    }
    return false;
  };
  const bodyText = async (body) => {
    try {
      if (typeof body === 'string') return body;
      if (body instanceof URLSearchParams) {
        return JSON.stringify(Array.from(body.values()));
      }
      if (typeof FormData !== 'undefined' && body instanceof FormData) {
        const values = [];
        for (const entry of body.entries()) {
          if (typeof entry[1] === 'string') values.push(entry[1]);
        }
        return JSON.stringify(values);
      }
      if (body && typeof body.clone === 'function') {
        const cloned = body.clone();
        if (cloned && typeof cloned.text === 'function') {
          return await cloned.text();
        }
      }
      if (body && typeof body.text === 'function') return await body.text();
    } catch (_) {}
    return null;
  };
  const inspect = async (body, url, method, capturedState) => {
    if (capturedState !== window.__myagentOutboundPromptProbe ||
        String(method || '').toUpperCase() !== 'POST') return;
    let parsedUrl;
    try { parsedUrl = new URL(String(url || ''), location.href); } catch (_) { return; }
    if (parsedUrl.origin !== location.origin ||
        (parsedUrl.hostname !== profile.host &&
         !parsedUrl.hostname.endsWith('.' + profile.host))) return;
    capturedState.same_origin_post_count += 1;
    const text = await bodyText(body);
    if (typeof text !== 'string' || text.length === 0) return;
    let matches = text === expectedPrompt;
    if (!matches) {
      try { matches = containsExactPrompt(JSON.parse(text), 0); } catch (_) {}
    }
    if (!matches) {
      try {
        matches = Array.from(new URLSearchParams(text).values())
          .some((value) => value === expectedPrompt);
      } catch (_) {}
    }
    if (matches &&
        capturedState === window.__myagentOutboundPromptProbe &&
        capturedState.request_id === requestId &&
        capturedState.fresh_thread_generation === generation) {
      capturedState.prompt_verified = true;
      capturedState.status = 'verified';
      capturedState.verified_at = Date.now();
    }
  };

  if (!window.__myagentOutboundPromptHooksInstalled) {
    const originalFetch = window.fetch;
    if (typeof originalFetch !== 'function') {
      return JSON.stringify({success:false, reason:'outbound_fetch_unavailable'});
    }
    window.fetch = function(input, init) {
      const method = (init && init.method) ||
        (input && input.method) || 'GET';
      const url = typeof input === 'string' ? input :
        (input && input.url) || '';
      const body = init && Object.prototype.hasOwnProperty.call(init, 'body')
        ? init.body
        : (input && typeof input.clone === 'function' ? input.clone() : null);
      const capturedState = window.__myagentOutboundPromptProbe;
      void inspect(body, url, method, capturedState);
      return originalFetch.apply(this, arguments);
    };

    const xhr = window.XMLHttpRequest && window.XMLHttpRequest.prototype;
    if (xhr && typeof xhr.open === 'function' && typeof xhr.send === 'function') {
      const originalOpen = xhr.open;
      const originalSend = xhr.send;
      xhr.open = function(method, url) {
        this.__myagentOutboundMethod = method;
        this.__myagentOutboundUrl = url;
        return originalOpen.apply(this, arguments);
      };
      xhr.send = function(body) {
        const capturedState = window.__myagentOutboundPromptProbe;
        void inspect(
          body,
          this.__myagentOutboundUrl,
          this.__myagentOutboundMethod,
          capturedState
        );
        return originalSend.apply(this, arguments);
      };
    }
    window.__myagentOutboundPromptHooksInstalled = true;
  }
  return JSON.stringify({success:true, request_id:requestId, generation:generation});
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString())
        .replaceAll('__PROMPT__', jsonEncode(prompt));
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      final result = _decodeMap(raw);
      return result?['success'] == true &&
          result?['request_id'] == requestId &&
          result?['generation'] == generation;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> waitForOutboundPromptVerification({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required bool Function() isCancelled,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const probe = window.__myagentOutboundPromptProbe;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== __REQUEST_ID__ ||
      proof.generation !== __GENERATION__ ||
      location.protocol !== 'https:' || proof.host !== host ||
      path !== profile.new_thread_path ||
      !probe || probe.request_id !== __REQUEST_ID__ ||
      probe.fresh_thread_generation !== __GENERATION__) {
    return null;
  }
  return JSON.stringify({
    status:probe.status,
    request_id:probe.request_id,
    fresh_thread_generation:probe.fresh_thread_generation,
    prompt_verified:probe.prompt_verified === true,
    same_origin_post_count:Number(probe.same_origin_post_count || 0)
  });
})();
'''.replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());

    for (var attempt = 0; attempt < maxOutboundPolls; attempt++) {
      if (isCancelled()) return false;
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isOutboundPromptProofValid(
          proof,
          requestId: requestId,
          generation: generation,
        )) {
          return true;
        }
        if (proof == null) return false;
      } catch (_) {
        return false;
      }
      await Future<void>.delayed(pollInterval);
    }
    return false;
  }

  static Future<bool> hasCurrentFreshThreadProof({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  return Boolean(
    proof && proof.status === 'fresh' &&
    location.protocol === 'https:' &&
    proof.request_id === __REQUEST_ID__ &&
    proof.generation === __GENERATION__ &&
    proof.host === host && proof.path === path &&
    path === profile.new_thread_path &&
    (host === profile.host || host.endsWith('.' + profile.host)) &&
    proof.assistant_count === 0 && proof.user_count === 0 &&
    proof.composer_available === true && proof.composer_empty === true
  );
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      return raw == true || raw.toString() == 'true';
    } catch (_) {
      return false;
    }
  }

  static Future<void> clearRequestProbe({
    required WebViewController controller,
    required String requestId,
    required int generation,
  }) async {
    final script = r'''
(() => {
  const probe = window.__myagentOutboundPromptProbe;
  if (probe && probe.request_id === __REQUEST_ID__ &&
      probe.fresh_thread_generation === __GENERATION__) {
    probe.expected_prompt = '';
    probe.status = 'consumed';
    probe.prompt_verified = false;
  }
  return true;
})();
'''
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      await controller.runJavaScriptReturningResult(script);
    } catch (_) {}
  }

  static bool _hostMatches(String expected, String actual) =>
      actual == expected || actual.endsWith('.' + expected);

  static Map<String, dynamic>? _decodeMap(Object? value) {
    Object? decoded = value;
    try {
      if (decoded is String) {
        decoded = jsonDecode(decoded);
        if (decoded is String) decoded = jsonDecode(decoded);
      }
    } catch (_) {
      return null;
    }
    if (decoded is Map<String, dynamic>) return decoded;
    if (decoded is Map) return Map<String, dynamic>.from(decoded);
    return null;
  }
}

class _ProviderFreshThreadProfile {
  final String host;
  final String newThreadUrl;
  final String newThreadPath;
  final List<String> assistantSelectors;
  final List<String> userSelectors;
  final List<String> composerSelectors;

  const _ProviderFreshThreadProfile({
    required this.host,
    required this.newThreadUrl,
    required this.newThreadPath,
    required this.assistantSelectors,
    required this.userSelectors,
    required this.composerSelectors,
  });

  Map<String, Object> toJson() => {
        'host': host,
        'new_thread_path': newThreadPath,
        'assistant_selectors': assistantSelectors,
        'user_selectors': userSelectors,
        'composer_selectors': composerSelectors,
      };
}
),
      'unknown',
    );
    final path = safeValue(
      proof['path'],
      RegExp(r'^/[A-Za-z0-9._~/-]{0,120}
  @visibleForTesting
  static bool isFreshThreadProofValid(
    Map<String, dynamic>? proof, {
    required String provider,
    required String requestId,
    required int generation,
  }) {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || proof == null) return false;
    final path = proof['path'];
    final host = proof['host'];
    final routeIdentity = proof['route_identity'];
    final routeUri = routeIdentity is String ? Uri.tryParse(routeIdentity) : null;
    final assistantCount = proof['assistant_count'];
    final userCount = proof['user_count'];
    return proof['status'] == 'fresh' &&
        proof['request_id'] == requestId &&
        proof['generation'] == generation &&
        host is String &&
        _hostMatches(profile.host, host) &&
        path == profile.newThreadPath &&
        routeUri != null &&
        routeUri.scheme == 'https' &&
        routeUri.host == host &&
        routeUri.path == profile.newThreadPath &&
        routeUri.query.isEmpty &&
        routeUri.fragment.isEmpty &&
        proof['navigation_document_changed'] == true &&
        assistantCount is num &&
        assistantCount == 0 &&
        userCount is num &&
        userCount == 0 &&
        proof['composer_available'] == true &&
        proof['composer_empty'] == true;
  }

  @visibleForTesting
  static bool isOutboundPromptProofValid(
    Map<String, dynamic>? proof, {
    required String requestId,
    required int generation,
  }) {
    return proof != null &&
        proof['status'] == 'verified' &&
        proof['request_id'] == requestId &&
        proof['fresh_thread_generation'] == generation &&
        proof['prompt_verified'] == true &&
        proof['same_origin_post_count'] is num &&
        (proof['same_origin_post_count'] as num) >= 1;
  }

  static Future<int> establishFreshThread({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required bool Function() isCancelled,
  }) async {
    final normalizedProvider = _normalizeProvider(provider);
    final profile = _profiles[normalizedProvider];
    if (profile == null) {
      throw const ProviderFreshThreadException(
        'provider_isolation_unsupported',
      );
    }
    if (requestId.trim().isEmpty) {
      throw const ProviderFreshThreadException('invalid_request_identity');
    }
    if (isCancelled()) {
      throw const ProviderFreshThreadException('cancelled');
    }

    final generation = (_generations[normalizedProvider] ?? 0) + 1;
    try {
      final markerResult = await controller
          .runJavaScriptReturningResult(
            'window.__myagentFreshThreadNavigationMarker = ${jsonEncode(requestId)}; '
            'window.__myagentFreshThreadNavigationMarker === ${jsonEncode(requestId)};',
          )
          .timeout(javascriptTimeout);
      if (markerResult != true && markerResult.toString() != 'true') {
        throw const ProviderFreshThreadException(
          'provider_fresh_thread_marker_unavailable',
        );
      }
      await controller
          .loadRequest(Uri.parse(profile.newThreadUrl))
          .timeout(navigationTimeout);
    } on ProviderFreshThreadException {
      rethrow;
    } on TimeoutException {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_timeout',
      );
    } catch (_) {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_failed',
      );
    }

    final script = _freshThreadProofScript(
      profile: profile,
      requestId: requestId,
      generation: generation,
    );
    for (var attempt = 0; attempt < maxProofPolls; attempt++) {
      if (isCancelled()) {
        throw const ProviderFreshThreadException('cancelled');
      }
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isFreshThreadProofValid(
          proof,
          provider: provider,
          requestId: requestId,
          generation: generation,
        )) {
          _generations[normalizedProvider] = generation;
          return generation;
        }
        if (proof?['status'] == 'contaminated') {
          throw const ProviderFreshThreadException(
            'provider_fresh_thread_contaminated',
          );
        }
      } on ProviderFreshThreadException {
        rethrow;
      } catch (_) {
        // Navigation may still be committing. The next bounded poll rechecks
        // the host, canonical route and empty conversation surface.
      }
      await Future<void>.delayed(pollInterval);
    }

    throw const ProviderFreshThreadException(
      'provider_fresh_thread_unavailable',
    );
  }

  static String _freshThreadProofScript({
    required _ProviderFreshThreadProfile profile,
    required String requestId,
    required int generation,
  }) {
    final profileJson = jsonEncode(profile.toJson());
    return r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  const hostAllowed = location.protocol === 'https:' &&
    (host === profile.host || host.endsWith('.' + profile.host));
  if (!hostAllowed || path !== profile.new_thread_path) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (window.__myagentFreshThreadNavigationMarker === requestId) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (document.readyState === 'loading') {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  const visible = (node) => {
    if (!node || !node.isConnected) return false;
    const rect = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    return rect.width > 0 && rect.height > 0 &&
      style.display !== 'none' && style.visibility !== 'hidden' &&
      style.opacity !== '0';
  };
  const countVisible = (selectors) => {
    const found = new Set();
    for (const selector of selectors) {
      try {
        for (const node of document.querySelectorAll(selector)) {
          if (visible(node)) found.add(node);
        }
      } catch (_) {}
    }
    return found.size;
  };
  const assistantCount = countVisible(profile.assistant_selectors);
  const userCount = countVisible(profile.user_selectors);
  let composer = null;
  for (const selector of profile.composer_selectors) {
    try {
      composer = Array.from(document.querySelectorAll(selector)).find((node) =>
        visible(node) && !node.disabled &&
        node.getAttribute('aria-disabled') !== 'true'
      ) || null;
    } catch (_) {}
    if (composer) break;
  }
  if (assistantCount > 0 || userCount > 0) {
    return JSON.stringify({
      status:'contaminated',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount
    });
  }
  if (!composer) {
    return JSON.stringify({
      status:'pending',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount,
      composer_available:Boolean(composer)
    });
  }
  let composerText = '';
  if (composer.value !== undefined) {
    composerText = String(composer.value || '');
  } else {
    composerText = String(composer.innerText || composer.textContent || '');
  }
  const proof = {
    status:composerText.trim().length === 0 ? 'fresh' : 'contaminated',
    request_id:requestId,
    generation:generation,
    host:host,
    path:path,
    route_identity:location.origin + path,
    assistant_count:assistantCount,
    user_count:userCount,
    composer_available:true,
    composer_empty:composerText.trim().length === 0,
    navigation_document_changed:true,
    established_at:Date.now()
  };
  if (proof.status === 'fresh') {
    window.__myagentFreshThreadProof = proof;
  }
  return JSON.stringify(proof);
})();
'''
        .replaceAll('__PROFILE__', profileJson)
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
  }

  static Future<bool> armOutboundPromptProbe({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required String prompt,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1 || prompt.isEmpty) return false;
    final script = r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const expectedPrompt = __PROMPT__;
  const proof = window.__myagentFreshThreadProof;
  const host = String(location.hostname || '').toLowerCase();
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== requestId || proof.generation !== generation ||
      location.protocol !== 'https:' || proof.host !== host ||
      (host !== profile.host && !host.endsWith('.' + profile.host)) ||
      proof.path !== profile.new_thread_path ||
      proof.assistant_count !== 0 || proof.user_count !== 0 ||
      proof.composer_available !== true || proof.composer_empty !== true) {
    return JSON.stringify({success:false, reason:'fresh_thread_proof_mismatch'});
  }

  const state = {
    request_id:requestId,
    fresh_thread_generation:generation,
    expected_prompt:expectedPrompt,
    status:'pending',
    prompt_verified:false,
    same_origin_post_count:0,
    verified_at:0
  };
  window.__myagentOutboundPromptProbe = state;

  const containsExactPrompt = (value, depth) => {
    if (depth > 16 || value == null) return false;
    if (typeof value === 'string') return value === expectedPrompt;
    if (Array.isArray(value)) {
      return value.some((item) => containsExactPrompt(item, depth + 1));
    }
    if (typeof value === 'object') {
      return Object.keys(value).some((key) =>
        containsExactPrompt(value[key], depth + 1)
      );
    }
    return false;
  };
  const bodyText = async (body) => {
    try {
      if (typeof body === 'string') return body;
      if (body instanceof URLSearchParams) {
        return JSON.stringify(Array.from(body.values()));
      }
      if (typeof FormData !== 'undefined' && body instanceof FormData) {
        const values = [];
        for (const entry of body.entries()) {
          if (typeof entry[1] === 'string') values.push(entry[1]);
        }
        return JSON.stringify(values);
      }
      if (body && typeof body.clone === 'function') {
        const cloned = body.clone();
        if (cloned && typeof cloned.text === 'function') {
          return await cloned.text();
        }
      }
      if (body && typeof body.text === 'function') return await body.text();
    } catch (_) {}
    return null;
  };
  const inspect = async (body, url, method, capturedState) => {
    if (capturedState !== window.__myagentOutboundPromptProbe ||
        String(method || '').toUpperCase() !== 'POST') return;
    let parsedUrl;
    try { parsedUrl = new URL(String(url || ''), location.href); } catch (_) { return; }
    if (parsedUrl.origin !== location.origin ||
        (parsedUrl.hostname !== profile.host &&
         !parsedUrl.hostname.endsWith('.' + profile.host))) return;
    capturedState.same_origin_post_count += 1;
    const text = await bodyText(body);
    if (typeof text !== 'string' || text.length === 0) return;
    let matches = text === expectedPrompt;
    if (!matches) {
      try { matches = containsExactPrompt(JSON.parse(text), 0); } catch (_) {}
    }
    if (!matches) {
      try {
        matches = Array.from(new URLSearchParams(text).values())
          .some((value) => value === expectedPrompt);
      } catch (_) {}
    }
    if (matches &&
        capturedState === window.__myagentOutboundPromptProbe &&
        capturedState.request_id === requestId &&
        capturedState.fresh_thread_generation === generation) {
      capturedState.prompt_verified = true;
      capturedState.status = 'verified';
      capturedState.verified_at = Date.now();
    }
  };

  if (!window.__myagentOutboundPromptHooksInstalled) {
    const originalFetch = window.fetch;
    if (typeof originalFetch !== 'function') {
      return JSON.stringify({success:false, reason:'outbound_fetch_unavailable'});
    }
    window.fetch = function(input, init) {
      const method = (init && init.method) ||
        (input && input.method) || 'GET';
      const url = typeof input === 'string' ? input :
        (input && input.url) || '';
      const body = init && Object.prototype.hasOwnProperty.call(init, 'body')
        ? init.body
        : (input && typeof input.clone === 'function' ? input.clone() : null);
      const capturedState = window.__myagentOutboundPromptProbe;
      void inspect(body, url, method, capturedState);
      return originalFetch.apply(this, arguments);
    };

    const xhr = window.XMLHttpRequest && window.XMLHttpRequest.prototype;
    if (xhr && typeof xhr.open === 'function' && typeof xhr.send === 'function') {
      const originalOpen = xhr.open;
      const originalSend = xhr.send;
      xhr.open = function(method, url) {
        this.__myagentOutboundMethod = method;
        this.__myagentOutboundUrl = url;
        return originalOpen.apply(this, arguments);
      };
      xhr.send = function(body) {
        const capturedState = window.__myagentOutboundPromptProbe;
        void inspect(
          body,
          this.__myagentOutboundUrl,
          this.__myagentOutboundMethod,
          capturedState
        );
        return originalSend.apply(this, arguments);
      };
    }
    window.__myagentOutboundPromptHooksInstalled = true;
  }
  return JSON.stringify({success:true, request_id:requestId, generation:generation});
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString())
        .replaceAll('__PROMPT__', jsonEncode(prompt));
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      final result = _decodeMap(raw);
      return result?['success'] == true &&
          result?['request_id'] == requestId &&
          result?['generation'] == generation;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> waitForOutboundPromptVerification({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required bool Function() isCancelled,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const probe = window.__myagentOutboundPromptProbe;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== __REQUEST_ID__ ||
      proof.generation !== __GENERATION__ ||
      location.protocol !== 'https:' || proof.host !== host ||
      path !== profile.new_thread_path ||
      !probe || probe.request_id !== __REQUEST_ID__ ||
      probe.fresh_thread_generation !== __GENERATION__) {
    return null;
  }
  return JSON.stringify({
    status:probe.status,
    request_id:probe.request_id,
    fresh_thread_generation:probe.fresh_thread_generation,
    prompt_verified:probe.prompt_verified === true,
    same_origin_post_count:Number(probe.same_origin_post_count || 0)
  });
})();
'''.replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());

    for (var attempt = 0; attempt < maxOutboundPolls; attempt++) {
      if (isCancelled()) return false;
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isOutboundPromptProofValid(
          proof,
          requestId: requestId,
          generation: generation,
        )) {
          return true;
        }
        if (proof == null) return false;
      } catch (_) {
        return false;
      }
      await Future<void>.delayed(pollInterval);
    }
    return false;
  }

  static Future<bool> hasCurrentFreshThreadProof({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  return Boolean(
    proof && proof.status === 'fresh' &&
    location.protocol === 'https:' &&
    proof.request_id === __REQUEST_ID__ &&
    proof.generation === __GENERATION__ &&
    proof.host === host && proof.path === path &&
    path === profile.new_thread_path &&
    (host === profile.host || host.endsWith('.' + profile.host)) &&
    proof.assistant_count === 0 && proof.user_count === 0 &&
    proof.composer_available === true && proof.composer_empty === true
  );
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      return raw == true || raw.toString() == 'true';
    } catch (_) {
      return false;
    }
  }

  static Future<void> clearRequestProbe({
    required WebViewController controller,
    required String requestId,
    required int generation,
  }) async {
    final script = r'''
(() => {
  const probe = window.__myagentOutboundPromptProbe;
  if (probe && probe.request_id === __REQUEST_ID__ &&
      probe.fresh_thread_generation === __GENERATION__) {
    probe.expected_prompt = '';
    probe.status = 'consumed';
    probe.prompt_verified = false;
  }
  return true;
})();
'''
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      await controller.runJavaScriptReturningResult(script);
    } catch (_) {}
  }

  static bool _hostMatches(String expected, String actual) =>
      actual == expected || actual.endsWith('.' + expected);

  static Map<String, dynamic>? _decodeMap(Object? value) {
    Object? decoded = value;
    try {
      if (decoded is String) {
        decoded = jsonDecode(decoded);
        if (decoded is String) decoded = jsonDecode(decoded);
      }
    } catch (_) {
      return null;
    }
    if (decoded is Map<String, dynamic>) return decoded;
    if (decoded is Map) return Map<String, dynamic>.from(decoded);
    return null;
  }
}

class _ProviderFreshThreadProfile {
  final String host;
  final String newThreadUrl;
  final String newThreadPath;
  final List<String> assistantSelectors;
  final List<String> userSelectors;
  final List<String> composerSelectors;

  const _ProviderFreshThreadProfile({
    required this.host,
    required this.newThreadUrl,
    required this.newThreadPath,
    required this.assistantSelectors,
    required this.userSelectors,
    required this.composerSelectors,
  });

  Map<String, Object> toJson() => {
        'host': host,
        'new_thread_path': newThreadPath,
        'assistant_selectors': assistantSelectors,
        'user_selectors': userSelectors,
        'composer_selectors': composerSelectors,
      };
}
),
      'unknown',
    );

    return 'FRESH_THREAD_REJECT '
        'reason=provider_fresh_thread_contaminated '
        'provider=$safeProvider request=$safeRequestId '
        'host=$host path=$path '
        'assistant_count=${safeCount(proof['assistant_count'])} '
        'user_count=${safeCount(proof['user_count'])} '
        'composer_available=${safeBool(proof['composer_available'])} '
        'composer_empty=${safeBool(proof['composer_empty'])}';
  }

  @visibleForTesting
  static bool isFreshThreadProofValid(
    Map<String, dynamic>? proof, {
    required String provider,
    required String requestId,
    required int generation,
  }) {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || proof == null) return false;
    final path = proof['path'];
    final host = proof['host'];
    final routeIdentity = proof['route_identity'];
    final routeUri = routeIdentity is String ? Uri.tryParse(routeIdentity) : null;
    final assistantCount = proof['assistant_count'];
    final userCount = proof['user_count'];
    return proof['status'] == 'fresh' &&
        proof['request_id'] == requestId &&
        proof['generation'] == generation &&
        host is String &&
        _hostMatches(profile.host, host) &&
        path == profile.newThreadPath &&
        routeUri != null &&
        routeUri.scheme == 'https' &&
        routeUri.host == host &&
        routeUri.path == profile.newThreadPath &&
        routeUri.query.isEmpty &&
        routeUri.fragment.isEmpty &&
        proof['navigation_document_changed'] == true &&
        assistantCount is num &&
        assistantCount == 0 &&
        userCount is num &&
        userCount == 0 &&
        proof['composer_available'] == true &&
        proof['composer_empty'] == true;
  }

  @visibleForTesting
  static bool isOutboundPromptProofValid(
    Map<String, dynamic>? proof, {
    required String requestId,
    required int generation,
  }) {
    return proof != null &&
        proof['status'] == 'verified' &&
        proof['request_id'] == requestId &&
        proof['fresh_thread_generation'] == generation &&
        proof['prompt_verified'] == true &&
        proof['same_origin_post_count'] is num &&
        (proof['same_origin_post_count'] as num) >= 1;
  }

  static Future<int> establishFreshThread({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required bool Function() isCancelled,
  }) async {
    final normalizedProvider = _normalizeProvider(provider);
    final profile = _profiles[normalizedProvider];
    if (profile == null) {
      throw const ProviderFreshThreadException(
        'provider_isolation_unsupported',
      );
    }
    if (requestId.trim().isEmpty) {
      throw const ProviderFreshThreadException('invalid_request_identity');
    }
    if (isCancelled()) {
      throw const ProviderFreshThreadException('cancelled');
    }

    final generation = (_generations[normalizedProvider] ?? 0) + 1;
    try {
      final markerResult = await controller
          .runJavaScriptReturningResult(
            'window.__myagentFreshThreadNavigationMarker = ${jsonEncode(requestId)}; '
            'window.__myagentFreshThreadNavigationMarker === ${jsonEncode(requestId)};',
          )
          .timeout(javascriptTimeout);
      if (markerResult != true && markerResult.toString() != 'true') {
        throw const ProviderFreshThreadException(
          'provider_fresh_thread_marker_unavailable',
        );
      }
      await controller
          .loadRequest(Uri.parse(profile.newThreadUrl))
          .timeout(navigationTimeout);
    } on ProviderFreshThreadException {
      rethrow;
    } on TimeoutException {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_timeout',
      );
    } catch (_) {
      throw const ProviderFreshThreadException(
        'provider_fresh_thread_navigation_failed',
      );
    }

    final script = _freshThreadProofScript(
      profile: profile,
      requestId: requestId,
      generation: generation,
    );
    for (var attempt = 0; attempt < maxProofPolls; attempt++) {
      if (isCancelled()) {
        throw const ProviderFreshThreadException('cancelled');
      }
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isFreshThreadProofValid(
          proof,
          provider: provider,
          requestId: requestId,
          generation: generation,
        )) {
          _generations[normalizedProvider] = generation;
          return generation;
        }
        if (proof?['status'] == 'contaminated') {
          throw const ProviderFreshThreadException(
            'provider_fresh_thread_contaminated',
          );
        }
      } on ProviderFreshThreadException {
        rethrow;
      } catch (_) {
        // Navigation may still be committing. The next bounded poll rechecks
        // the host, canonical route and empty conversation surface.
      }
      await Future<void>.delayed(pollInterval);
    }

    throw const ProviderFreshThreadException(
      'provider_fresh_thread_unavailable',
    );
  }

  static String _freshThreadProofScript({
    required _ProviderFreshThreadProfile profile,
    required String requestId,
    required int generation,
  }) {
    final profileJson = jsonEncode(profile.toJson());
    return r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  const hostAllowed = location.protocol === 'https:' &&
    (host === profile.host || host.endsWith('.' + profile.host));
  if (!hostAllowed || path !== profile.new_thread_path) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (window.__myagentFreshThreadNavigationMarker === requestId) {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  if (document.readyState === 'loading') {
    return JSON.stringify({status:'pending', host:host, path:path});
  }
  const visible = (node) => {
    if (!node || !node.isConnected) return false;
    const rect = node.getBoundingClientRect();
    const style = getComputedStyle(node);
    return rect.width > 0 && rect.height > 0 &&
      style.display !== 'none' && style.visibility !== 'hidden' &&
      style.opacity !== '0';
  };
  const countVisible = (selectors) => {
    const found = new Set();
    for (const selector of selectors) {
      try {
        for (const node of document.querySelectorAll(selector)) {
          if (visible(node)) found.add(node);
        }
      } catch (_) {}
    }
    return found.size;
  };
  const assistantCount = countVisible(profile.assistant_selectors);
  const userCount = countVisible(profile.user_selectors);
  let composer = null;
  for (const selector of profile.composer_selectors) {
    try {
      composer = Array.from(document.querySelectorAll(selector)).find((node) =>
        visible(node) && !node.disabled &&
        node.getAttribute('aria-disabled') !== 'true'
      ) || null;
    } catch (_) {}
    if (composer) break;
  }
  if (assistantCount > 0 || userCount > 0) {
    return JSON.stringify({
      status:'contaminated',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount
    });
  }
  if (!composer) {
    return JSON.stringify({
      status:'pending',
      host:host,
      path:path,
      assistant_count:assistantCount,
      user_count:userCount,
      composer_available:Boolean(composer)
    });
  }
  let composerText = '';
  if (composer.value !== undefined) {
    composerText = String(composer.value || '');
  } else {
    composerText = String(composer.innerText || composer.textContent || '');
  }
  const proof = {
    status:composerText.trim().length === 0 ? 'fresh' : 'contaminated',
    request_id:requestId,
    generation:generation,
    host:host,
    path:path,
    route_identity:location.origin + path,
    assistant_count:assistantCount,
    user_count:userCount,
    composer_available:true,
    composer_empty:composerText.trim().length === 0,
    navigation_document_changed:true,
    established_at:Date.now()
  };
  if (proof.status === 'fresh') {
    window.__myagentFreshThreadProof = proof;
  }
  return JSON.stringify(proof);
})();
'''
        .replaceAll('__PROFILE__', profileJson)
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
  }

  static Future<bool> armOutboundPromptProbe({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required String prompt,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1 || prompt.isEmpty) return false;
    final script = r'''
(() => {
  const profile = __PROFILE__;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const expectedPrompt = __PROMPT__;
  const proof = window.__myagentFreshThreadProof;
  const host = String(location.hostname || '').toLowerCase();
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== requestId || proof.generation !== generation ||
      location.protocol !== 'https:' || proof.host !== host ||
      (host !== profile.host && !host.endsWith('.' + profile.host)) ||
      proof.path !== profile.new_thread_path ||
      proof.assistant_count !== 0 || proof.user_count !== 0 ||
      proof.composer_available !== true || proof.composer_empty !== true) {
    return JSON.stringify({success:false, reason:'fresh_thread_proof_mismatch'});
  }

  const state = {
    request_id:requestId,
    fresh_thread_generation:generation,
    expected_prompt:expectedPrompt,
    status:'pending',
    prompt_verified:false,
    same_origin_post_count:0,
    verified_at:0
  };
  window.__myagentOutboundPromptProbe = state;

  const containsExactPrompt = (value, depth) => {
    if (depth > 16 || value == null) return false;
    if (typeof value === 'string') return value === expectedPrompt;
    if (Array.isArray(value)) {
      return value.some((item) => containsExactPrompt(item, depth + 1));
    }
    if (typeof value === 'object') {
      return Object.keys(value).some((key) =>
        containsExactPrompt(value[key], depth + 1)
      );
    }
    return false;
  };
  const bodyText = async (body) => {
    try {
      if (typeof body === 'string') return body;
      if (body instanceof URLSearchParams) {
        return JSON.stringify(Array.from(body.values()));
      }
      if (typeof FormData !== 'undefined' && body instanceof FormData) {
        const values = [];
        for (const entry of body.entries()) {
          if (typeof entry[1] === 'string') values.push(entry[1]);
        }
        return JSON.stringify(values);
      }
      if (body && typeof body.clone === 'function') {
        const cloned = body.clone();
        if (cloned && typeof cloned.text === 'function') {
          return await cloned.text();
        }
      }
      if (body && typeof body.text === 'function') return await body.text();
    } catch (_) {}
    return null;
  };
  const inspect = async (body, url, method, capturedState) => {
    if (capturedState !== window.__myagentOutboundPromptProbe ||
        String(method || '').toUpperCase() !== 'POST') return;
    let parsedUrl;
    try { parsedUrl = new URL(String(url || ''), location.href); } catch (_) { return; }
    if (parsedUrl.origin !== location.origin ||
        (parsedUrl.hostname !== profile.host &&
         !parsedUrl.hostname.endsWith('.' + profile.host))) return;
    capturedState.same_origin_post_count += 1;
    const text = await bodyText(body);
    if (typeof text !== 'string' || text.length === 0) return;
    let matches = text === expectedPrompt;
    if (!matches) {
      try { matches = containsExactPrompt(JSON.parse(text), 0); } catch (_) {}
    }
    if (!matches) {
      try {
        matches = Array.from(new URLSearchParams(text).values())
          .some((value) => value === expectedPrompt);
      } catch (_) {}
    }
    if (matches &&
        capturedState === window.__myagentOutboundPromptProbe &&
        capturedState.request_id === requestId &&
        capturedState.fresh_thread_generation === generation) {
      capturedState.prompt_verified = true;
      capturedState.status = 'verified';
      capturedState.verified_at = Date.now();
    }
  };

  if (!window.__myagentOutboundPromptHooksInstalled) {
    const originalFetch = window.fetch;
    if (typeof originalFetch !== 'function') {
      return JSON.stringify({success:false, reason:'outbound_fetch_unavailable'});
    }
    window.fetch = function(input, init) {
      const method = (init && init.method) ||
        (input && input.method) || 'GET';
      const url = typeof input === 'string' ? input :
        (input && input.url) || '';
      const body = init && Object.prototype.hasOwnProperty.call(init, 'body')
        ? init.body
        : (input && typeof input.clone === 'function' ? input.clone() : null);
      const capturedState = window.__myagentOutboundPromptProbe;
      void inspect(body, url, method, capturedState);
      return originalFetch.apply(this, arguments);
    };

    const xhr = window.XMLHttpRequest && window.XMLHttpRequest.prototype;
    if (xhr && typeof xhr.open === 'function' && typeof xhr.send === 'function') {
      const originalOpen = xhr.open;
      const originalSend = xhr.send;
      xhr.open = function(method, url) {
        this.__myagentOutboundMethod = method;
        this.__myagentOutboundUrl = url;
        return originalOpen.apply(this, arguments);
      };
      xhr.send = function(body) {
        const capturedState = window.__myagentOutboundPromptProbe;
        void inspect(
          body,
          this.__myagentOutboundUrl,
          this.__myagentOutboundMethod,
          capturedState
        );
        return originalSend.apply(this, arguments);
      };
    }
    window.__myagentOutboundPromptHooksInstalled = true;
  }
  return JSON.stringify({success:true, request_id:requestId, generation:generation});
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString())
        .replaceAll('__PROMPT__', jsonEncode(prompt));
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      final result = _decodeMap(raw);
      return result?['success'] == true &&
          result?['request_id'] == requestId &&
          result?['generation'] == generation;
    } catch (_) {
      return false;
    }
  }

  static Future<bool> waitForOutboundPromptVerification({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
    required bool Function() isCancelled,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const probe = window.__myagentOutboundPromptProbe;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== __REQUEST_ID__ ||
      proof.generation !== __GENERATION__ ||
      location.protocol !== 'https:' || proof.host !== host ||
      path !== profile.new_thread_path ||
      !probe || probe.request_id !== __REQUEST_ID__ ||
      probe.fresh_thread_generation !== __GENERATION__) {
    return null;
  }
  return JSON.stringify({
    status:probe.status,
    request_id:probe.request_id,
    fresh_thread_generation:probe.fresh_thread_generation,
    prompt_verified:probe.prompt_verified === true,
    same_origin_post_count:Number(probe.same_origin_post_count || 0)
  });
})();
'''.replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());

    for (var attempt = 0; attempt < maxOutboundPolls; attempt++) {
      if (isCancelled()) return false;
      try {
        final raw = await controller
            .runJavaScriptReturningResult(script)
            .timeout(javascriptTimeout);
        final proof = _decodeMap(raw);
        if (isOutboundPromptProofValid(
          proof,
          requestId: requestId,
          generation: generation,
        )) {
          return true;
        }
        if (proof == null) return false;
      } catch (_) {
        return false;
      }
      await Future<void>.delayed(pollInterval);
    }
    return false;
  }

  static Future<bool> hasCurrentFreshThreadProof({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || generation < 1) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  return Boolean(
    proof && proof.status === 'fresh' &&
    location.protocol === 'https:' &&
    proof.request_id === __REQUEST_ID__ &&
    proof.generation === __GENERATION__ &&
    proof.host === host && proof.path === path &&
    path === profile.new_thread_path &&
    (host === profile.host || host.endsWith('.' + profile.host)) &&
    proof.assistant_count === 0 && proof.user_count === 0 &&
    proof.composer_available === true && proof.composer_empty === true
  );
})();
'''
        .replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      return raw == true || raw.toString() == 'true';
    } catch (_) {
      return false;
    }
  }

  static Future<void> clearRequestProbe({
    required WebViewController controller,
    required String requestId,
    required int generation,
  }) async {
    final script = r'''
(() => {
  const probe = window.__myagentOutboundPromptProbe;
  if (probe && probe.request_id === __REQUEST_ID__ &&
      probe.fresh_thread_generation === __GENERATION__) {
    probe.expected_prompt = '';
    probe.status = 'consumed';
    probe.prompt_verified = false;
  }
  return true;
})();
'''
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    try {
      await controller.runJavaScriptReturningResult(script);
    } catch (_) {}
  }

  static bool _hostMatches(String expected, String actual) =>
      actual == expected || actual.endsWith('.' + expected);

  static Map<String, dynamic>? _decodeMap(Object? value) {
    Object? decoded = value;
    try {
      if (decoded is String) {
        decoded = jsonDecode(decoded);
        if (decoded is String) decoded = jsonDecode(decoded);
      }
    } catch (_) {
      return null;
    }
    if (decoded is Map<String, dynamic>) return decoded;
    if (decoded is Map) return Map<String, dynamic>.from(decoded);
    return null;
  }
}

class _ProviderFreshThreadProfile {
  final String host;
  final String newThreadUrl;
  final String newThreadPath;
  final List<String> assistantSelectors;
  final List<String> userSelectors;
  final List<String> composerSelectors;

  const _ProviderFreshThreadProfile({
    required this.host,
    required this.newThreadUrl,
    required this.newThreadPath,
    required this.assistantSelectors,
    required this.userSelectors,
    required this.composerSelectors,
  });

  Map<String, Object> toJson() => {
        'host': host,
        'new_thread_path': newThreadPath,
        'assistant_selectors': assistantSelectors,
        'user_selectors': userSelectors,
        'composer_selectors': composerSelectors,
      };
}

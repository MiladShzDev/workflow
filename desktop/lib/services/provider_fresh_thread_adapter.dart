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
  // ChatGPT can take well over 10s before its conversation POST (anti-abuse
  // checks, slow network), so the outbound proof window is time-based.
  static const Duration outboundVerificationTimeout = Duration(seconds: 45);
  static const int maxTransientOutboundErrors = 8;
  static const int maxDeletePolls = 80;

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
  static bool isAllowedActiveThreadPath(String provider, String path) {
    final normalizedProvider = _normalizeProvider(provider);
    final profile = _profiles[normalizedProvider];
    if (profile == null) return false;
    if (path == profile.newThreadPath) return true;
    return normalizedProvider == 'chatgpt' &&
        RegExp(r'^/c/[A-Za-z0-9_-]{1,128}$').hasMatch(path);
  }

  @visibleForTesting
  static void resetForTesting() => _generations.clear();
  @visibleForTesting
  static String freshThreadRejectionDiagnostic({
    required String provider,
    required String requestId,
    required Map<String, dynamic> proof,
  }) {
    String safeValue(Object? value, String allowedCharacters, String fallback) {
      if (value is! String || value.isEmpty || value.length > 253) return fallback;
      final sanitized = value.replaceAll(RegExp(allowedCharacters), '');
      return sanitized == value ? value : fallback;
    }
    String safeCount(Object? value) => value is num && value >= 0 && value.isFinite ? value.toString() : 'unknown';
    String safeBool(Object? value) => value is bool ? value.toString() : 'unknown';
    final safeProvider = safeValue(_normalizeProvider(provider), r'[^a-z0-9_-]', 'unknown');
    final safeRequestId = safeValue(requestId, r'[^A-Za-z0-9_-]', 'redacted');
    final host = safeValue(proof['host'], r'[^a-z0-9.-]', 'unknown');
    final path = safeValue(proof['path'], r'[^/A-Za-z0-9._~/-]', 'unknown');
    return 'FRESH_THREAD_REJECT reason=provider_fresh_thread_contaminated '
        'provider=' + safeProvider + ' request=' + safeRequestId +
        ' host=' + host + ' path=' + path +
        ' assistant_count=' + safeCount(proof['assistant_count']) +
        ' user_count=' + safeCount(proof['user_count']) +
        ' composer_available=' + safeBool(proof['composer_available']) +
        ' composer_empty=' + safeBool(proof['composer_empty']);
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
        const {'network_body_exact', 'provider_user_turn_exact'}
            .contains(proof['verification_source']) &&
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
    provider_host:profile.host,
    expected_prompt:expectedPrompt,
    status:'pending',
    prompt_verified:false,
    verification_source:null,
    same_origin_post_count:0,
    verified_at:0
  };
  window.__myagentOutboundPromptProbe = state;

  // This helper is intentionally request-agnostic. The installed Fetch/XHR
  // wrappers can outlive a Provider turn, so request identity and prompt data
  // must be read from the active probe state rather than a stale closure.
  const containsExactPrompt = (value, expectedPrompt, depth) => {
    if (depth > 16 || value == null) return false;
    if (typeof value === 'string') return value === expectedPrompt;
    if (Array.isArray(value)) {
      return value.some((item) =>
        containsExactPrompt(item, expectedPrompt, depth + 1)
      );
    }
    if (typeof value === 'object') {
      return Object.keys(value).some((key) =>
        containsExactPrompt(value[key], expectedPrompt, depth + 1)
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
    const activeState = window.__myagentOutboundPromptProbe;
    if (!capturedState || capturedState !== activeState ||
        String(method || '').toUpperCase() !== 'POST') return;
    // Read all correlation values from the active state. Never capture the
    // first request's prompt/identity in the long-lived transport wrapper.
    const expectedPrompt = capturedState.expected_prompt;
    const expectedRequestId = capturedState.request_id;
    const expectedGeneration = capturedState.fresh_thread_generation;
    const expectedHost = capturedState.provider_host;
    if (typeof expectedPrompt !== 'string' || expectedPrompt.length === 0 ||
        typeof expectedRequestId !== 'string' || expectedRequestId.length === 0 ||
        typeof expectedGeneration !== 'number' || expectedGeneration < 1 ||
        typeof expectedHost !== 'string' || expectedHost.length === 0) return;
    let parsedUrl;
    try { parsedUrl = new URL(String(url || ''), location.href); } catch (_) { return; }
    if (parsedUrl.origin !== location.origin ||
        (parsedUrl.hostname !== expectedHost &&
         !parsedUrl.hostname.endsWith('.' + expectedHost))) return;
    capturedState.same_origin_post_count += 1;
    const text = await bodyText(body);
    if (typeof text !== 'string' || text.length === 0) return;
    let matches = text === expectedPrompt;
    if (!matches) {
      try {
        matches = containsExactPrompt(JSON.parse(text), expectedPrompt, 0);
      } catch (_) {}
    }
    if (!matches) {
      try {
        matches = Array.from(new URLSearchParams(text).values())
          .some((value) => value === expectedPrompt);
      } catch (_) {}
    }
    if (matches &&
        capturedState === window.__myagentOutboundPromptProbe &&
        capturedState.request_id === expectedRequestId &&
        capturedState.fresh_thread_generation === expectedGeneration &&
        capturedState.expected_prompt === expectedPrompt &&
        capturedState.provider_host === expectedHost) {
      capturedState.prompt_verified = true;
      capturedState.verification_source = 'network_body_exact';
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
      const body = init && Object.prototype.hasOwnProperty.call(init, 'body') &&
          init.body != null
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
    required String prompt,
    required bool Function() isCancelled,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || prompt.isEmpty) return false;
    final script = r'''
(() => {
  const proof = window.__myagentFreshThreadProof;
  const probe = window.__myagentOutboundPromptProbe;
  const profile = __PROFILE__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  if (location.search !== '' || location.hash !== '') return null;
  const chatGptConversationPath = profile.host === 'chatgpt.com' &&
    /^\/c\/[A-Za-z0-9_-]{1,128}$/.test(path);
  if (!proof || proof.status !== 'fresh' ||
      proof.request_id !== __REQUEST_ID__ ||
      proof.generation !== __GENERATION__ ||
      location.protocol !== 'https:' || proof.host !== host ||
      (path !== profile.new_thread_path && !chatGptConversationPath) ||
      !probe || probe.request_id !== __REQUEST_ID__ ||
      probe.fresh_thread_generation !== __GENERATION__) {
    return null;
  }
  // ChatGPT installs a document-start network probe (also inside frames) that
  // wraps fetch before the Provider can capture the original reference. This
  // request-scoped probe can miss that transport, so accept the earlier
  // probe's exact body verification only when it is bound to the same Request
  // ID, fresh-thread generation and exact expected prompt.
  const networkProbe = window.__myagentNetworkRequestProbe;
  if (!probe.prompt_verified && networkProbe &&
      networkProbe.capture_request_id === __REQUEST_ID__ &&
      Number(networkProbe.fresh_thread_generation || 0) === __GENERATION__ &&
      networkProbe.expected_prompt === __PROMPT__ &&
      networkProbe.outbound_prompt_status === 'verified') {
    probe.prompt_verified = true;
    probe.verification_source = 'network_body_exact';
    probe.status = 'verified';
    probe.same_origin_post_count = Math.max(
      Number(probe.same_origin_post_count || 0), 1
    );
  }
  // Require a same-origin POST plus the exact prompt in a visible user turn
  // when the Provider transport does not expose a readable Fetch/XHR body.
  if (!probe.prompt_verified && Number(probe.same_origin_post_count || 0) >= 1) {
    const normalize = (value) => String(value || '')
      .replace(/\u00a0/g, ' ').replace(/\s+/g, ' ').trim();
    const expectedPrompt = normalize(__PROMPT__);
    const visible = (node) => {
      if (!node || !node.isConnected) return false;
      const rect = node.getBoundingClientRect();
      const style = getComputedStyle(node);
      return rect.width > 0 && rect.height > 0 &&
        style.display !== 'none' && style.visibility !== 'hidden' &&
        style.opacity !== '0';
    };
    for (const selector of profile.user_selectors) {
      try {
        const exactTurn = Array.from(document.querySelectorAll(selector)).some(
          (node) => visible(node) &&
            normalize(node.innerText || node.textContent) === expectedPrompt
        );
        if (exactTurn) {
          probe.prompt_verified = true;
          probe.verification_source = 'provider_user_turn_exact';
          probe.status = 'verified';
          break;
        }
      } catch (_) {}
    }
  }
  const outboundVerified = probe.status === 'verified' &&
    probe.prompt_verified === true &&
    Number(probe.same_origin_post_count || 0) >= 1;
  if (outboundVerified) {
    const boundPath = proof.active_thread_path || profile.new_thread_path;
    if (boundPath !== profile.new_thread_path && boundPath !== path) return null;
    // Bind only after exact prompt proof plus an observed same-origin POST.
    proof.active_thread_path = path;
  }
  return JSON.stringify({
    status:probe.status,
    request_id:probe.request_id,
    fresh_thread_generation:probe.fresh_thread_generation,
    prompt_verified:probe.prompt_verified === true,
    verification_source:probe.verification_source || null,
    same_origin_post_count:Number(probe.same_origin_post_count || 0)
  });
})();
'''.replaceAll('__PROFILE__', jsonEncode(profile.toJson()))
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString())
        .replaceAll('__PROMPT__', jsonEncode(prompt));

    Map<String, dynamic>? lastProof;
    var transientErrors = 0;
    final deadline = DateTime.now().add(outboundVerificationTimeout);
    while (DateTime.now().isBefore(deadline)) {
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
        // A null result is a transient route/probe state (for example the SPA
        // is still moving from / to /c/{id}); keep polling until the bounded
        // deadline instead of failing before the Provider has answered.
        if (proof != null) lastProof = proof;
      } catch (error) {
        // A JavaScript call can fail or time out while the SPA navigates from
        // / to /c/{id}; retry within the deadline instead of failing at once.
        if (++transientErrors > maxTransientOutboundErrors) {
          debugPrint(
            'PROVIDER OUTBOUND PROMPT CHECK FAILED provider=$provider '
            'request=$requestId type=${error.runtimeType}',
          );
          return false;
        }
      }
      await Future<void>.delayed(pollInterval);
    }
    debugPrint(
      'PROVIDER OUTBOUND PROMPT UNVERIFIED provider=$provider '
      'request=$requestId generation=$generation '
      'status=${lastProof?['status']} '
      'source=${lastProof?['verification_source']} '
      'posts=${lastProof?['same_origin_post_count']}',
    );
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
  const probe = window.__myagentOutboundPromptProbe;
  const chatGptConversationPath = profile.host === 'chatgpt.com' &&
    /^\/c\/[A-Za-z0-9_-]{1,128}$/.test(path);
  const baseProofValid = proof && proof.status === 'fresh' &&
    location.protocol === 'https:' &&
    location.search === '' && location.hash === '' &&
    proof.request_id === __REQUEST_ID__ &&
    proof.generation === __GENERATION__ &&
    proof.host === host && proof.path === profile.new_thread_path &&
    (host === profile.host || host.endsWith('.' + profile.host)) &&
    proof.assistant_count === 0 && proof.user_count === 0 &&
    proof.composer_available === true && proof.composer_empty === true;
  if (!baseProofValid) return false;
  const boundPath = proof.active_thread_path || profile.new_thread_path;
  if (path === profile.new_thread_path) {
    return boundPath === profile.new_thread_path;
  }
  if (!chatGptConversationPath || !probe ||
      probe.status !== 'verified' || probe.prompt_verified !== true ||
      probe.request_id !== __REQUEST_ID__ ||
      probe.fresh_thread_generation !== __GENERATION__ ||
      Number(probe.same_origin_post_count || 0) < 1) {
    return false;
  }
  if (boundPath === profile.new_thread_path) {
    // Permit exactly one root-to-conversation transition for this request.
    proof.active_thread_path = path;
    return true;
  }
  return boundPath === path;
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

  /// Best-effort removal of the Provider-side conversation created by this
  /// Request, after its response has been captured. Only the conversation whose
  /// route is bound to this Request ID/generation (exact prompt proof) is
  /// targeted. Supported for ChatGPT only; other Providers return false.
  /// Failure is non-fatal and never affects the already-captured response.
  static Future<bool> deleteProviderConversation({
    required WebViewController controller,
    required String provider,
    required String requestId,
    required int generation,
  }) async {
    final profile = _profiles[_normalizeProvider(provider)];
    if (profile == null || profile.host != 'chatgpt.com' || generation < 1) {
      return false;
    }
    final startScript = r"""
(() => {
  const proof = window.__myagentFreshThreadProof;
  const probe = window.__myagentOutboundPromptProbe;
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const host = String(location.hostname || '').toLowerCase();
  const path = String(location.pathname || '/').replace(/\/+$/, '') || '/';
  const match = /^\/c\/([A-Za-z0-9_-]{1,128})$/.exec(path);
  if (!match || !proof || proof.request_id !== requestId ||
      proof.generation !== generation || proof.active_thread_path !== path ||
      location.protocol !== 'https:' || host !== 'chatgpt.com' ||
      !probe || probe.request_id !== requestId ||
      probe.fresh_thread_generation !== generation ||
      probe.prompt_verified !== true) {
    return JSON.stringify({started:false});
  }
  const conversationId = match[1];
  const state = {request_id:requestId, generation:generation, status:'pending'};
  window.__myagentConversationDelete = state;
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const stopVisible = () => [
    'button[data-testid*="stop" i]', 'button[aria-label*="Stop" i]'
  ].some((selector) => {
    try {
      return Array.from(document.querySelectorAll(selector)).some((node) => {
        const rect = node.getBoundingClientRect();
        const style = getComputedStyle(node);
        return rect.width > 0 && rect.height > 0 &&
          style.display !== 'none' && style.visibility !== 'hidden';
      });
    } catch (_) { return false; }
  });
  (async () => {
    try {
      // Wait (bounded) until ChatGPT has finished streaming and saving the
      // turn; hiding a conversation mid-stream can be ignored or undone.
      for (let wait = 0; wait < 24 && stopVisible(); wait++) await sleep(250);
      await sleep(500);
      const session = await fetch('/api/auth/session', {credentials:'same-origin'});
      const sessionJson = session.ok ? await session.json() : null;
      const token = sessionJson && typeof sessionJson.accessToken === 'string'
        ? sessionJson.accessToken : '';
      if (!token) { state.status = 'no_session'; return; }
      const url = '/backend-api/conversation/' + encodeURIComponent(conversationId);
      const headers = {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token
      };
      for (let attempt = 1; attempt <= 3; attempt++) {
        state.attempts = attempt;
        const response = await fetch(url, {
          method: 'PATCH', credentials: 'same-origin', headers: headers,
          body: JSON.stringify({is_visible: false})
        });
        state.http_status = response.status;
        if (response.ok) {
          // Verify the Provider now reports the thread hidden/absent.
          let verified = false;
          try {
            const check = await fetch(url, {
              method: 'GET', credentials: 'same-origin', headers: headers
            });
            if (check.status === 404) verified = true;
            else if (check.ok) {
              const detail = await check.json();
              verified = detail && detail.is_visible === false;
            }
          } catch (_) {}
          if (verified) { state.status = 'deleted'; return; }
          state.status = 'unverified';
        } else {
          state.status = 'http_' + response.status;
        }
        await sleep(1000);
      }
    } catch (_) {
      state.status = 'error';
    }
  })();
  return JSON.stringify({started:true});
})();
"""
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', generation.toString());
    final readScript = r"""
(() => {
  const state = window.__myagentConversationDelete;
  return JSON.stringify({
    request_id: state ? state.request_id : null,
    status: state ? state.status : 'missing',
    attempts: state ? Number(state.attempts || 0) : 0,
    http_status: state ? Number(state.http_status || 0) : 0
  });
})();
""";
    try {
      final started = _decodeMap(
        await controller
            .runJavaScriptReturningResult(startScript)
            .timeout(javascriptTimeout),
      );
      if (started?['started'] != true) return false;
      for (var attempt = 0; attempt < maxDeletePolls; attempt++) {
        await Future<void>.delayed(pollInterval);
        final state = _decodeMap(
          await controller
              .runJavaScriptReturningResult(readScript)
              .timeout(javascriptTimeout),
        );
        if (state == null || state['request_id'] != requestId) return false;
        final status = state['status'];
        if (status == 'deleted') return true;
        final terminal = status != 'pending' &&
            status != 'unverified' &&
            !(status is String && status.startsWith('http_')) &&
            status != 'missing';
        if (terminal || (state['attempts'] as num? ?? 0) >= 3 &&
            status != 'pending') {
          debugPrint(
            'PROVIDER CONVERSATION DELETE FAILED provider=$provider '
            'request=$requestId status=$status '
            'attempts=${state['attempts']} http=${state['http_status']}',
          );
          return false;
        }
      }
    } catch (_) {
      return false;
    }
    debugPrint(
      'PROVIDER CONVERSATION DELETE TIMEOUT provider=$provider '
      'request=$requestId',
    );
    return false;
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

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/provider_fresh_thread_adapter.dart';

void main() {
  setUp(ProviderFreshThreadAdapter.resetForTesting);

  test('fresh-thread routes cover the five supported cloud Providers', () {
    const routes = {
      'chatgpt': 'https://chatgpt.com/',
      'claude': 'https://claude.ai/new',
      'gemini': 'https://gemini.google.com/app',
      'copilot': 'https://copilot.microsoft.com/',
      'perplexity': 'https://www.perplexity.ai/',
    };

    for (final entry in routes.entries) {
      expect(
        ProviderFreshThreadAdapter.supports(entry.key),
        isTrue,
        reason: entry.key + ' must have an explicit isolation adapter',
      );
      expect(
        ProviderFreshThreadAdapter.newThreadUrlForProvider(entry.key),
        entry.value,
      );
      expect(
        ProviderFreshThreadAdapter.newThreadUrlForProvider(
          entry.key + '_web',
        ),
        entry.value,
      );
    }
  });

  test('unknown and unsupported Web providers fail closed', () {
    for (final provider in [
      'grok',
      'mistral-le-chat',
      'google-ai-studio',
      'custom-web-provider',
      '',
    ]) {
      expect(ProviderFreshThreadAdapter.supports(provider), isFalse);
      expect(
        ProviderFreshThreadAdapter.newThreadUrlForProvider(provider),
        isNull,
      );
    }
  });

  test('active conversation paths are bounded and accepted only for ChatGPT', () {
    final maximumId = 'a' * 128;
    final oversizedId = 'a' * 129;
    expect(ProviderFreshThreadAdapter.isAllowedActiveThreadPath('chatgpt', '/'), isTrue);
    expect(
      ProviderFreshThreadAdapter.isAllowedActiveThreadPath('chatgpt', '/c/$maximumId'),
      isTrue,
    );
    expect(ProviderFreshThreadAdapter.isAllowedActiveThreadPath('chatgpt', '/c/abc_123-X'), isTrue);
    for (final path in [
      '/c/',
      '/c/a/b',
      '/c/abc?x=1',
      '/c/abc#fragment',
      '/c/$oversizedId',
      '/settings',
    ]) {
      expect(ProviderFreshThreadAdapter.isAllowedActiveThreadPath('chatgpt', path), isFalse);
    }
    expect(ProviderFreshThreadAdapter.isAllowedActiveThreadPath('claude', '/c/abc'), isFalse);
    expect(ProviderFreshThreadAdapter.isAllowedActiveThreadPath('gemini', '/c/abc'), isFalse);
  });

  test('fresh-thread proof requires exact request, route and empty surface', () {
    final Map<String, dynamic> valid = {
      'status': 'fresh',
      'request_id': 'request-1',
      'generation': 3,
      'host': 'chatgpt.com',
      'path': '/',
      'route_identity': 'https://chatgpt.com/',
      'assistant_count': 0,
      'user_count': 0,
      'composer_available': true,
      'composer_empty': true,
      'navigation_document_changed': true,
    };

    expect(
      ProviderFreshThreadAdapter.isFreshThreadProofValid(
        valid,
        provider: 'chatgpt',
        requestId: 'request-1',
        generation: 3,
      ),
      isTrue,
    );

    for (final invalid in [
      {...valid, 'request_id': 'request-2'},
      {...valid, 'generation': 4},
      {...valid, 'path': '/c/old-thread'},
      {...valid, 'host': 'chatgpt.com.attacker.invalid'},
      {...valid, 'assistant_count': 1},
      {...valid, 'user_count': 1},
      {...valid, 'composer_empty': false},
      {...valid, 'composer_available': false},
      {...valid, 'navigation_document_changed': false},
      {...valid, 'status': 'pending'},
    ]) {
      expect(
        ProviderFreshThreadAdapter.isFreshThreadProofValid(
          invalid,
          provider: 'chatgpt',
          requestId: 'request-1',
          generation: 3,
        ),
        isFalse,
        reason: 'Invalid proof must not authorize dispatch: ' + invalid.toString(),
      );
    }
  });

  test('fresh-thread rejection diagnostics are sanitized and retain failure reason', () {
    const prompt = 'PRIVATE-PROMPT-DO-NOT-LOG';
    const composerText = 'PRIVATE-COMPOSER-DO-NOT-LOG';
    final diagnostic =
        ProviderFreshThreadAdapter.freshThreadRejectionDiagnostic(
      provider: 'chatgpt',
      requestId: 'request_123',
      proof: {
        'status': 'contaminated',
        'host': 'chatgpt.com',
        'path': '/',
        'assistant_count': 2,
        'user_count': 1,
        'composer_available': true,
        'composer_empty': false,
        'prompt': prompt,
        'composer_text': composerText,
      },
    );

    expect(diagnostic, contains('reason=provider_fresh_thread_contaminated'));
    expect(diagnostic, contains('assistant_count=2'));
    expect(diagnostic, contains('user_count=1'));
    expect(diagnostic, contains('composer_available=true'));
    expect(diagnostic, contains('composer_empty=false'));
    expect(diagnostic, isNot(contains(prompt)));
    expect(diagnostic, isNot(contains(composerText)));
  });

  test('fresh-thread diagnostics redact unsafe route and unknown proof fields', () {
    final diagnostic =
        ProviderFreshThreadAdapter.freshThreadRejectionDiagnostic(
      provider: 'chatgpt',
      requestId: 'request-1',
      proof: {
        'host': 'chatgpt.com',
        'path': '/?token=secret#fragment',
        'assistant_count': null,
      },
    );

    expect(diagnostic, contains('path=unknown'));
    expect(diagnostic, contains('assistant_count=unknown'));
    expect(diagnostic, contains('user_count=unknown'));
    expect(diagnostic, contains('composer_available=unknown'));
    expect(diagnostic, contains('composer_empty=unknown'));
    expect(diagnostic, isNot(contains('secret')));
    expect(diagnostic, isNot(contains('fragment')));
  });

  test('outbound verification cannot reuse a prior turn proof on the same WebView', () {
    const firstTurn = {
      'status': 'verified',
      'request_id': 'request-first',
      'fresh_thread_generation': 11,
      'prompt_verified': true,
      'verification_source': 'network_body_exact',
      'same_origin_post_count': 1,
    };
    const secondTurn = {
      'status': 'verified',
      'request_id': 'request-second',
      'fresh_thread_generation': 12,
      'prompt_verified': true,
      'verification_source': 'provider_user_turn_exact',
      'same_origin_post_count': 1,
    };

    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        firstTurn,
        requestId: 'request-first',
        generation: 11,
      ),
      isTrue,
    );
    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        secondTurn,
        requestId: 'request-second',
        generation: 12,
      ),
      isTrue,
    );
    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        secondTurn,
        requestId: 'request-first',
        generation: 11,
      ),
      isFalse,
      reason: 'a later turn must not inherit another turn\'s proof',
    );
    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        firstTurn,
        requestId: 'request-second',
        generation: 12,
      ),
      isFalse,
      reason: 'a prior turn must not authorize the current request',
    );
  });

  test('outbound proof requires exact request generation, source and observed POST', () {
    const Map<String, dynamic> valid = {
      'status': 'verified',
      'request_id': 'request-1',
      'fresh_thread_generation': 7,
      'prompt_verified': true,
      'verification_source': 'network_body_exact',
      'same_origin_post_count': 1,
    };

    for (final source in const [
      'network_body_exact',
      'provider_user_turn_exact',
    ]) {
      expect(
        ProviderFreshThreadAdapter.isOutboundPromptProofValid(
          {...valid, 'verification_source': source},
          requestId: 'request-1',
          generation: 7,
        ),
        isTrue,
      );
    }
    for (final invalid in [
      {...valid, 'request_id': 'request-2'},
      {...valid, 'fresh_thread_generation': 6},
      {...valid, 'prompt_verified': false},
      {...valid, 'verification_source': 'unknown'},
      {...valid, 'verification_source': null},
      {...valid, 'same_origin_post_count': 0},
    ]) {
      expect(
        ProviderFreshThreadAdapter.isOutboundPromptProofValid(
          invalid,
          requestId: 'request-1',
          generation: 7,
        ),
        isFalse,
      );
    }
  });
}

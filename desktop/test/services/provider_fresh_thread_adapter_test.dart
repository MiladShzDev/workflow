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

  test('outbound proof requires exact request generation and observed POST', () {
    const Map<String, dynamic> valid = {
      'status': 'verified',
      'request_id': 'request-1',
      'fresh_thread_generation': 7,
      'prompt_verified': true,
      'same_origin_post_count': 1,
    };

    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        valid,
        requestId: 'request-1',
        generation: 7,
      ),
      isTrue,
    );
    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        {...valid, 'request_id': 'request-2'},
        requestId: 'request-1',
        generation: 7,
      ),
      isFalse,
    );
    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        {...valid, 'fresh_thread_generation': 6},
        requestId: 'request-1',
        generation: 7,
      ),
      isFalse,
    );
    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        {...valid, 'prompt_verified': false},
        requestId: 'request-1',
        generation: 7,
      ),
      isFalse,
    );
    expect(
      ProviderFreshThreadAdapter.isOutboundPromptProofValid(
        {...valid, 'same_origin_post_count': 0},
        requestId: 'request-1',
        generation: 7,
      ),
      isFalse,
    );
  });
}

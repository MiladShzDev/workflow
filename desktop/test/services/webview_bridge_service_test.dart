import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';
import 'package:desktop/services/provider_response_lifecycle.dart';

void main() {
  test(
    'send rejects retired modes for cloud providers before controller lookup',
    () async {
      for (final kind in ['semantic_admission', 'chat', 'question']) {
        final requestId = 'cloud-retired-$kind';
        final result = await WebViewBridgeService.send(
          'chatgpt_web',
          'prompt',
          requestId,
          interactionKind: kind,
        );
        expect(result['success'], isFalse);
        expect(result['reason'], 'unsupported_interaction_kind');
        expect(WebViewBridgeService.isActive(requestId), isFalse);
      }
    },
  );

  test(
    'all five cloud WebView providers preserve ordinary request correlation',
    () {
      const providers = [
        'chatgpt',
        'claude',
        'gemini',
        'copilot',
        'perplexity',
        'chatgpt_web',
        'claude_web',
        'gemini_web',
        'copilot_web',
        'perplexity_web',
      ];
      for (final provider in providers) {
        expect(
          WebViewBridgeService.isSupportedInteractionKindForProvider(
            provider,
            'execution',
          ),
          isTrue,
          reason: '$provider must admit an ordinary execution request',
        );
        expect(
          WebViewBridgeService.isSupportedInteractionKindForProvider(
            provider,
            'planning',
          ),
          isTrue,
          reason: '$provider must admit explicit Project planning',
        );
        for (final retiredKind in const [
          'semantic_admission',
          'chat',
          'question',
          'unknown',
        ]) {
          expect(
            WebViewBridgeService.isSupportedInteractionKindForProvider(
              provider,
              retiredKind,
            ),
            isFalse,
            reason: '$provider must reject $retiredKind',
          );
        }
        final requestId = 'cpc-correlation-$provider';
        expect(
          WebViewBridgeService.shouldAcceptNetworkCaptureForRequest(
            requestId,
            requestId,
          ),
          isTrue,
          reason: '$provider must accept only its exact request identity',
        );
        expect(
          WebViewBridgeService.shouldAcceptNetworkCaptureForRequest(
            requestId,
            '$requestId-stale',
          ),
          isFalse,
          reason: '$provider must reject stale capture identity',
        );
      }
    },
  );

  test(
    'non-target WebView providers retain legacy interaction compatibility',
    () async {
      for (final kind in ['semantic_admission', 'chat', 'question']) {
        final result = await WebViewBridgeService.send(
          'mistral-le-chat',
          'prompt',
          'non-target-$kind',
          interactionKind: kind,
        );
        expect(result['reason'], 'controller_not_found');
      }
    },
  );

  test('detects only a single matching response presentation marker pair', () {
    const token = '0123456789abcdefabcd';
    expect(
      WebViewBridgeService.responsePresentationMarkerToken(
        'BEGIN MYAGENT_RESPONSE_BEGIN_$token END '
        'MYAGENT_RESPONSE_END_$token',
      ),
      token,
    );
    expect(
      WebViewBridgeService.responsePresentationMarkerToken(
        'MYAGENT_RESPONSE_BEGIN_$token '
        'MYAGENT_RESPONSE_END_0123456789abcdefabce',
      ),
      isNull,
    );
    expect(
      WebViewBridgeService.responsePresentationMarkerToken(
        'MYAGENT_RESPONSE_BEGIN_$token '
        'MYAGENT_RESPONSE_BEGIN_$token '
        'MYAGENT_RESPONSE_END_$token',
      ),
      isNull,
    );
  });

  test('uses stable rendered ChatGPT DOM HTML only when it contains images', () {
    const imageHtml =
        '<p>متن قبل</p><a href="https://images.openai.com/image">'
        '<img src="https://images.openai.com/image" alt="کیک"></a>'
        '<p>متن بعد</p>';
    expect(
      WebViewBridgeService.selectImageBearingChatGPTDomHtml(imageHtml),
      imageHtml,
    );
    expect(
      WebViewBridgeService.selectImageBearingChatGPTDomHtml(
        '<p>پاسخ متنی بدون تصویر</p>',
      ),
      isNull,
    );
    expect(
      WebViewBridgeService.selectImageBearingChatGPTDomHtml(null),
      isNull,
    );
    expect(
      WebViewBridgeService.selectImageBearingChatGPTDomHtml(
        List.filled(7000, '<img src="https://example.com/image.jpg">').join(),
      ),
      isNull,
    );
  });

  test('generated media extraction is limited to the five approved WebView providers', () {
    for (final provider in const [
      'chatgpt',
      'gemini',
      'copilot',
      'perplexity',
      'chatgpt_web',
      'gemini_web',
      'copilot_web',
      'perplexity_web',
    ]) {
      expect(
        WebViewBridgeService.isSupportedGeneratedMediaProvider(provider),
        isTrue,
      );
    }
    for (final provider in const [
      'claude',
      'google-ai-studio',
      'grok',
      'deepseek',
      'meta-ai',
      'unknown',
    ]) {
      expect(
        WebViewBridgeService.isSupportedGeneratedMediaProvider(provider),
        isFalse,
      );
    }
  });

  test('cloud Provider response extraction uses Provider-scoped assistant selectors', () {
    const expected = {
      'chatgpt': '[data-message-author-role="assistant"]',
      'claude': '.font-claude-response',
      'gemini': 'model-response',
      'copilot': '[data-content="assistant"]',
      'perplexity': '[data-testid="answer"]',
    };
    for (final entry in expected.entries) {
      final selectors =
          WebViewBridgeService.cloudProviderAssistantSelectorsForProvider(
        entry.key,
      );
      expect(selectors, isNotEmpty, reason: entry.key);
      expect(selectors.first, entry.value, reason: entry.key);
      final contentSelectors =
          WebViewBridgeService.cloudProviderAssistantContentSelectorsForProvider(
        entry.key,
      );
      if (entry.key == 'copilot') {
        expect(
          contentSelectors,
          isEmpty,
          reason: 'Copilot content must retain the complete assistant turn',
        );
      } else {
        expect(
          contentSelectors,
          isNotEmpty,
          reason: '${entry.key} must define a content boundary',
        );
      }
      final canonical = '${entry.key}_web';
      expect(
        WebViewBridgeService.cloudProviderAssistantSelectorsForProvider(
          canonical,
        ),
        selectors,
        reason: 'short and canonical IDs must share the same selector profile',
      );
    }
    expect(
      WebViewBridgeService.cloudProviderAssistantSelectorsForProvider(
        'mistral-le-chat',
      ),
      isEmpty,
    );
  });

  test('cloud WebView send host mapping rejects cross-provider and lookalike origins', () {
    const hosts = {
      'chatgpt': 'chatgpt.com',
      'claude': 'claude.ai',
      'gemini': 'gemini.google.com',
      'copilot': 'copilot.microsoft.com',
      'perplexity': 'perplexity.ai',
      'chatgpt_web': 'chatgpt.com',
      'claude_web': 'claude.ai',
      'gemini_web': 'gemini.google.com',
      'copilot_web': 'copilot.microsoft.com',
      'perplexity_web': 'perplexity.ai',
    };
    for (final entry in hosts.entries) {
      expect(
        WebViewBridgeService.cloudWebViewHostForProvider(entry.key),
        entry.value,
      );
      expect(
        WebViewBridgeService.isCloudWebViewHostAllowed(
          entry.key,
          entry.value,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.isCloudWebViewHostAllowed(
          entry.key,
          'app.${entry.value}',
        ),
        isTrue,
      );
      for (final wrongHost in hosts.values.toSet().where(
        (host) => host != entry.value,
      )) {
        expect(
          WebViewBridgeService.isCloudWebViewHostAllowed(
            entry.key,
            wrongHost,
          ),
          isFalse,
          reason: '${entry.key} must reject another Provider origin: $wrongHost',
        );
      }
      expect(
        WebViewBridgeService.isCloudWebViewHostAllowed(
          entry.key,
          '${entry.value}.attacker.invalid',
        ),
        isFalse,
      );
    }
    expect(WebViewBridgeService.cloudWebViewHostForProvider('mistral-le-chat'), isNull);
    expect(
      WebViewBridgeService.isCloudWebViewHostAllowed(
        'mistral-le-chat',
        'chatgpt.com',
      ),
      isFalse,
    );
  });

  test('generated media host mapping is exact and excludes unsupported Providers', () {
    const hosts = {
      'chatgpt': 'chatgpt.com',
      'gemini': 'gemini.google.com',
      'copilot': 'copilot.microsoft.com',
      'perplexity': 'perplexity.ai',
      'chatgpt_web': 'chatgpt.com',
      'gemini_web': 'gemini.google.com',
      'copilot_web': 'copilot.microsoft.com',
      'perplexity_web': 'perplexity.ai',
    };
    for (final entry in hosts.entries) {
      expect(
        WebViewBridgeService.generatedMediaHostForProvider(entry.key),
        entry.value,
      );
      expect(
        WebViewBridgeService.isGeneratedMediaHostAllowed(
          entry.key,
          entry.value,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.isGeneratedMediaHostAllowed(
          entry.key,
          'cdn.${entry.value}',
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.isGeneratedMediaHostAllowed(
          entry.key,
          '${entry.value}.attacker.invalid',
        ),
        isFalse,
      );
    }
    expect(WebViewBridgeService.generatedMediaHostForProvider('claude'), isNull);
    expect(
      WebViewBridgeService.isGeneratedMediaHostAllowed(
        'claude',
        'claude.ai',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaHostAllowed(
        'chatgpt',
        'notchatgpt.com',
      ),
      isFalse,
    );
  });

  test('generated media metadata must prove a stable correlated DOM response', () {
    const valid = {
      'status': 'complete',
      'request_id': 'request-42',
      'capture_generation': 3,
      'probe_request_id': 'request-42',
      'probe_capture_generation': 3,
      'probe_stable': true,
      'probe_stop_visible': false,
      'probe_send_enabled': true,
      'probe_node_connected': true,
      'capture_probe_identity_matches': true,
      'capture_source_node_matches_probe': true,
      'capture_source_node_connected': true,
      'probe_completed_at': 1730000000000,
      'images': [
        {'media_type': 'image/png', 'length': 12},
      ],
    };
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        valid,
      ),
      isTrue,
    );
    final threadBound = {
      ...valid,
      'fresh_thread_generation': 9,
      'probe_fresh_thread_generation': 9,
      'fresh_thread_proof_valid': true,
    };
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        threadBound,
        freshThreadGeneration: 9,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        threadBound,
        freshThreadGeneration: 8,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        {...threadBound, 'fresh_thread_proof_valid': false},
        freshThreadGeneration: 9,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-43',
        valid,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        {...valid, 'capture_generation': 0},
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        {...valid, 'images': []},
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        {
          ...valid,
          'images': List.filled(5, {'media_type': 'image/png', 'length': 12}),
        },
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
        'request-42',
        {...valid, 'status': 'pending'},
      ),
      isFalse,
    );
    for (final missingProof in const [
      'capture_probe_identity_matches',
      'capture_source_node_matches_probe',
      'capture_source_node_connected',
    ]) {
      final incomplete = Map<String, dynamic>.from(valid)
        ..remove(missingProof);
      expect(
        WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
          'request-42',
          incomplete,
        ),
        isFalse,
        reason: 'capture must require $missingProof',
      );
    }
    for (final invalidProbe in const [
      {'probe_request_id': 'stale-request'},
      {'probe_capture_generation': 2},
      {'capture_generation': 3.5, 'probe_capture_generation': 3.5},
      {'probe_stable': false},
      {'probe_stop_visible': true},
      {'probe_stop_visible': null},
      {'probe_send_enabled': false},
      {'probe_node_connected': false},
      {'capture_probe_identity_matches': false},
      {'capture_source_node_matches_probe': false},
      {'capture_source_node_connected': false},
      {'probe_completed_at': 0},
    ]) {
      expect(
        WebViewBridgeService.isGeneratedMediaCaptureMetadataValid(
          'request-42',
          {...valid, ...invalidProbe},
        ),
        isFalse,
        reason: 'capture must reject invalid DOM completion provenance: $invalidProbe',
      );
    }
  });

  test('image generation capture requires an explicit creation request', () {
    expect(
      WebViewBridgeService.isExplicitImageGenerationRequest(
        'Create an image of a red fox.',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isExplicitImageGenerationRequest(
        'Draw a picture of a mountain.',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isExplicitImageGenerationRequest(
        'برای من یک تصویر از کوه بساز',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isExplicitImageGenerationRequest(
        'Explain how image compression works.',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isExplicitImageGenerationRequest(
        'Find a photo of a red fox on the web.',
      ),
      isFalse,
    );
  });

  test('cancel before activation is consumed by send without submitting work', () async {
    const requestId = 'cancel-before-activation-regression';
    expect(WebViewBridgeService.cancel(requestId), isTrue);

    final cancelled = await WebViewBridgeService.send(
      'unregistered-provider',
      'prompt',
      requestId,
    );
    expect(cancelled['success'], isFalse);
    expect(cancelled['reason'], 'cancelled');
    expect(WebViewBridgeService.isActive(requestId), isFalse);

    // The tombstone is consumed exactly once; a later request with the same
    // ID does not inherit the earlier cancellation.
    final next = await WebViewBridgeService.send(
      'unregistered-provider',
      'prompt',
      requestId,
    );
    expect(next['reason'], 'controller_not_found');
  });

  test('DOM completion requires stable text, hidden Stop, and enabled Send', () {
    expect(WebViewBridgeService.shouldAcceptDomCompletionProbe(
      stable: true, stopVisible: false, sendEnabled: true, text: 'answer',
    ), isTrue);
    expect(WebViewBridgeService.shouldAcceptDomCompletionProbe(
      stable: true, stopVisible: true, sendEnabled: true, text: 'answer',
    ), isFalse);
    expect(WebViewBridgeService.shouldAcceptDomCompletionProbe(
      stable: true, stopVisible: false, sendEnabled: false, text: 'answer',
    ), isFalse);
    expect(WebViewBridgeService.shouldAcceptDomCompletionProbe(
      stable: false, stopVisible: false, sendEnabled: true, text: 'answer',
    ), isFalse);
    expect(WebViewBridgeService.shouldAcceptDomCompletionProbe(
      stable: true, stopVisible: false, sendEnabled: true, text: ' ',
    ), isFalse);
  });

  test('duplicate active request IDs are rejected without affecting other IDs', () {
    expect(
      WebViewBridgeService.shouldRejectDuplicateActiveRequest(
        'request-1',
        const {'request-1', 'request-2'},
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldRejectDuplicateActiveRequest(
        'request-3',
        const {'request-1', 'request-2'},
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldRejectDuplicateActiveRequest(' ', const {' '}),
      isFalse,
    );
  });

  test('provider session is serialized and network capture identity must match', () {
    expect(
      WebViewBridgeService.shouldRejectBusyProviderSession(
        'chatgpt',
        const {'chatgpt': 'request-1'},
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldRejectBusyProviderSession(
        'claude',
        const {'chatgpt': 'request-1'},
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldRejectBusyProviderSession('', const {}),
      isFalse,
    );

    expect(
      WebViewBridgeService.shouldAcceptNetworkCaptureForRequest(
        'request-1',
        'request-1',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldAcceptNetworkCaptureForRequest(
        'request-1',
        'request-2',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldAcceptNetworkCaptureForRequest('', ''),
      isFalse,
    );
  });

  test('inactive cancellation rejects blank IDs and exposes a bounded capacity', () {
    expect(WebViewBridgeService.cancel('   '), isFalse);
    expect(WebViewBridgeService.maxPendingCancellationRequests, 256);
  });

  test('pending cancellation tombstones reject overflow and are consumed', () async {
    final requestIds = List<String>.generate(
      WebViewBridgeService.maxPendingCancellationRequests,
      (index) => 'pending-cancel-capacity-$index',
    );
    for (final requestId in requestIds) {
      expect(WebViewBridgeService.cancel(requestId), isTrue);
    }
    expect(WebViewBridgeService.cancel('pending-cancel-overflow'), isFalse);

    for (final requestId in requestIds) {
      final result = await WebViewBridgeService.send(
        'unregistered-provider',
        'prompt',
        requestId,
      );
      expect(result['reason'], 'cancelled');
    }
    expect(
      WebViewBridgeService.cancel('pending-cancel-after-consumption'),
      isTrue,
    );
    final consumed = await WebViewBridgeService.send(
      'unregistered-provider',
      'prompt',
      'pending-cancel-after-consumption',
    );
    expect(consumed['reason'], 'cancelled');
  });

  test(
    'ChatGPT SSE capture limit exceeds the previous 256 KiB truncation',
    () {
      expect(
        WebViewBridgeService.chatGPTSseCaptureByteLimit,
        greaterThan(256 * 1024),
      );
    },
  );

  test('ChatGPT SSE capture defers expensive transfer until terminal', () {
    expect(
      WebViewBridgeService.responsePollInterval,
      const Duration(milliseconds: 250),
    );
    expect(
      WebViewBridgeService.chatGPTSseCaptureByteLimit,
      greaterThanOrEqualTo(4 * 1024 * 1024),
    );
    expect(
      WebViewBridgeService.shouldDeferChatGPTNetworkPayloadTransfer(
        streamComplete: false,
        captureLimitReached: false,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldDeferChatGPTNetworkPayloadTransfer(
        streamComplete: true,
        captureLimitReached: false,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldDeferChatGPTNetworkPayloadTransfer(
        streamComplete: false,
        captureLimitReached: true,
      ),
      isFalse,
    );
  });

  test(
    'network SSE transfer rejects a 64 KiB prefix of a longer response',
    () {
      expect(
        WebViewBridgeService.isChatGPTNetworkPayloadTransferComplete(
          64 * 1024,
          181316,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isChatGPTNetworkPayloadTransferComplete(
          181316,
          181316,
        ),
        isTrue,
      );
    },
  );

  test(
    'ChatGPT outbound request body must contain the exact original prompt',
    () {
      const prompt = 'سلام، "دنیا"\\nline two 🚀';
      final body = jsonEncode({
        'messages': [
          {'content': {'parts': [prompt]}},
        ],
      });
      expect(
        WebViewBridgeService.isChatGPTRequestBodyForPrompt(body, prompt),
        isTrue,
      );
      expect(
        WebViewBridgeService.isChatGPTRequestBodyForPrompt(body, 'different'),
        isFalse,
      );
      final sameLengthMutation = prompt.replaceFirst('سلام', 'درود');
      expect(sameLengthMutation.length, prompt.length);
      expect(
        WebViewBridgeService.isChatGPTRequestBodyForPrompt(
          jsonEncode({'messages': [
            {'content': {'parts': [sameLengthMutation]}},
          ]}),
          prompt,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isChatGPTRequestBodyForPrompt('{broken', prompt),
        isFalse,
      );
      expect(
        WebViewBridgeService.isChatGPTRequestBodyForPrompt(body, ''),
        isFalse,
      );
      expect(
        WebViewBridgeService.isChatGPTRequestBodyForPrompt(
          jsonEncode({'content': 'prefix $prompt suffix'}),
          prompt,
        ),
        isFalse,
      );
    },
  );

  test(
    'ChatGPT prompt mismatch diagnostics expose bounded numeric code units only',
    () {
      expect(
        WebViewBridgeService.formatChatGPTPromptCodeUnitWindow(
          [32, 10, 0xd83d, 0xde80],
        ),
        '[32,10,55357,56960]',
      );
      expect(
        WebViewBridgeService.formatChatGPTPromptCodeUnitWindow(
          [65, 'private text', -1, 70000, 66, 67, 68, 69, 70, 71, 72, 73, 74],
        ),
        '[65,0,65535,66,67,68,69,70,71,72,73,74]',
      );
      expect(
        WebViewBridgeService.formatChatGPTPromptCodeUnitWindow('not-a-list'),
        '[]',
      );
      expect(
        WebViewBridgeService.formatChatGPTPromptCodeUnitWindow(null),
        '[]',
      );
    },
  );

  test(
    'network capture ignores results from an earlier interaction generation',
    () {
      expect(
        WebViewBridgeService.isChatGPTNetworkCaptureGenerationCurrent(4, 5),
        isFalse,
      );
      expect(
        WebViewBridgeService.isChatGPTNetworkCaptureGenerationCurrent(5, 5),
        isTrue,
      );
    },
  );

  test(
    'semantic admission rejects an invalid captured network candidate',
    () {
      expect(
        WebViewBridgeService.shouldRejectInvalidSemanticNetworkCandidate(
          'not-json',
          false,
        ),
        isTrue,
      );
    },
  );

  test(
    'semantic admission does not reject an acceptable captured network candidate',
    () {
      expect(
        WebViewBridgeService.shouldRejectInvalidSemanticNetworkCandidate(
          '{"intent_class":"create_project","operations":[]}',
          true,
        ),
        isFalse,
      );
    },
  );

  test(
    'semantic admission does not reject an empty candidate',
    () {
      expect(
        WebViewBridgeService.shouldRejectInvalidSemanticNetworkCandidate(
          '   ',
          false,
        ),
        isFalse,
      );
    },
  );
  test(
    'semantic admission waits for an incomplete invalid network candidate',
    () {
      expect(
        WebViewBridgeService.shouldWaitForIncompleteSemanticNetworkCandidate(
          '"en", "confidence":',
          false,
          false,
        ),
        isTrue,
      );
    },
  );

  test(
    'semantic admission rejects an invalid candidate after stream completion',
    () {
      expect(
        WebViewBridgeService.shouldWaitForIncompleteSemanticNetworkCandidate(
          'not-json',
          false,
          true,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.shouldRejectInvalidSemanticNetworkCandidate(
          'not-json',
          false,
        ),
        isTrue,
      );
    },
  );


  test('semantic BEGIN recovery diagnostics classify rejection without content', () {
    const token = '8b15fb6266197a4da6bc';
    const body =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["direct user request"],'
        '"goal":"classification only","entities":{},"requirements":[],'
        '"constraints":{},"operations":[]}';
    expect(
      WebViewBridgeService.inspectChatGPTSemanticBeginRecovery(
        '$body\nMYAGENT_SEMANTIC_END_$token',
      ),
      'eligible',
    );
    expect(
      WebViewBridgeService.inspectChatGPTSemanticBeginRecovery(
        '$body\nMYAGENT_SEMANTIC_END_invalid',
      ),
      'end_marker_not_terminal_or_invalid_token',
    );
    expect(
      WebViewBridgeService.inspectChatGPTSemanticBeginRecovery(body),
      'end_marker_missing',
    );
    expect(
      WebViewBridgeService.inspectChatGPTSemanticBeginRecovery(
        '{"intent_class":\nMYAGENT_SEMANTIC_END_$token',
      ),
      'invalid_json_body',
    );
    expect(
      WebViewBridgeService.inspectChatGPTSemanticBeginRecovery(
        'MYAGENT_SEMANTIC_BEGIN_$token\n$body\n'
        'MYAGENT_SEMANTIC_END_$token',
      ),
      'begin_marker_already_present',
    );
  });

  test('semantic candidate shape diagnostics expose structure only', () {
    const token = '8b15fb6266197a4da6bc';
    const body = '{"intent_class":"CHAT","operations":[]}';
    final candidate = 'provider-wrapper:$body MYAGENT_SEMANTIC_END_$token';
    final diagnostics = jsonDecode(
      WebViewBridgeService.inspectChatGPTSemanticCandidateShape(candidate),
    ) as Map<String, dynamic>;

    expect(diagnostics['prefix_class'], 'other');
    expect(diagnostics['first_object_offset'], greaterThan(0));
    expect(diagnostics['chars_before_first_object'], greaterThan(0));
    expect(diagnostics['end_marker_present'], isTrue);
    expect(diagnostics['end_marker_terminal_valid'], isTrue);
    expect(diagnostics['candidate_chars'], candidate.length);
    expect(
      WebViewBridgeService.inspectChatGPTSemanticCandidateShape(candidate),
      isNot(contains(token)),
    );
    expect(
      WebViewBridgeService.inspectChatGPTSemanticCandidateShape(candidate),
      isNot(contains(body)),
    );
  });

  test('semantic admission recovers a valid JSON body after a harmless prefix', () {
    const token = '8b15fb6266197a4da6bc';
    const body =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["direct user request"],'
        '"goal":"classification only","entities":{},"requirements":[],'
        '"constraints":{},"operations":[]}';
    const prefix = 'provider extraction preamble: 123456789012345678';
    final candidate = '$prefix$body MYAGENT_SEMANTIC_END_$token';

    expect(
      WebViewBridgeService.inspectChatGPTSemanticBeginRecovery(candidate),
      'eligible',
    );
    expect(
      WebViewBridgeService.restoreMissingChatGPTSemanticBeginMarker(candidate),
      'MYAGENT_SEMANTIC_BEGIN_$token\n$body\nMYAGENT_SEMANTIC_END_$token',
    );
  });

  test('semantic admission recovers valid JSON from SSE when generic reconstruction has trailing text', () {
    const token = '8b15fb6266197a4da6bc';
    const body =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["direct user request"],'
        '"goal":"classification only","entities":{},"requirements":[],'
        '"constraints":{},"operations":[]}';
    const preamble = 'provider extraction preamble: 123456789012345678';
    const staleTail = ' stale trailing fragment';
    final sse = [
      'data: ${jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': '$preamble$body$staleTail\nMYAGENT_SEMANTIC_END_$token',
      })}',
    ].join('\n');

    final generic = WebViewBridgeService.extractChatGPTResponseFromSse(sse);
    expect(generic, isNotNull);
    expect(
      WebViewBridgeService.inspectChatGPTSemanticBeginRecovery(generic!),
      'invalid_json_body',
    );

    final recovered =
        WebViewBridgeService.restoreMissingChatGPTSemanticBeginMarkerFromSse(
      response: generic,
      sseText: sse,
    );
    expect(
      recovered,
      'MYAGENT_SEMANTIC_BEGIN_$token\n$body\n'
      'MYAGENT_SEMANTIC_END_$token',
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(recovered!),
      isTrue,
    );
  });

  test('semantic admission restores only a missing leading frame marker', () {
    const token = '8b15fb6266197a4da6bc';
    const body =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["direct user request"],'
        '"goal":"classification only","entities":{},"requirements":[],'
        '"constraints":{},"operations":[]}';
    final endOnly = '$body\nMYAGENT_SEMANTIC_END_$token';

    expect(
      WebViewBridgeService.restoreMissingChatGPTSemanticBeginMarker(endOnly),
      'MYAGENT_SEMANTIC_BEGIN_$token\n$body\nMYAGENT_SEMANTIC_END_$token',
    );
    expect(
      WebViewBridgeService.restoreMissingChatGPTSemanticBeginMarker(
        '$body\nMYAGENT_SEMANTIC_END_invalid',
      ),
      isNull,
    );
    expect(
      WebViewBridgeService.restoreMissingChatGPTSemanticBeginMarker(
        '{"intent_class":\nMYAGENT_SEMANTIC_END_$token',
      ),
      isNull,
    );
    expect(
      WebViewBridgeService.restoreMissingChatGPTSemanticBeginMarker(
        'MYAGENT_SEMANTIC_BEGIN_$token\n$body\nMYAGENT_SEMANTIC_END_$token',
      ),
      isNull,
    );
  });

  test('user-provided semantic frame is accepted and joined END marker is recovered', () {
    const token = 'c796eb0f09252cc34448';
    const body = '''
{
  "schema_version": "1",
  "language": "fa",
  "confidence": 0.99,
  "intent_class": "CHAT",
  "evidence": ["درخواست ارائه مستقیم دستور تهیه کیک شکلاتی به فارسی همراه با عنوان، مواد لازم، مراحل شماره‌گذاری‌شده و تصویر است."],
  "goal": "classification only",
  "entities": {},
  "requirements": [],
  "constraints": {},
  "operations": []
}''';
    final normalizedBody = body.trim();
    final framed = 'MYAGENT_SEMANTIC_BEGIN_$token\n$normalizedBody\n'
        'MYAGENT_SEMANTIC_END_$token';
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(framed),
      isTrue,
    );

    // Reproduce the extraction defect: END is concatenated to the JSON body.
    final endJoined = '${normalizedBody}MYAGENT_SEMANTIC_END_$token';
    final recovered =
        WebViewBridgeService.restoreMissingChatGPTSemanticBeginMarker(endJoined);
    expect(
      recovered,
      'MYAGENT_SEMANTIC_BEGIN_$token\n$normalizedBody\n'
      'MYAGENT_SEMANTIC_END_$token',
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(recovered!),
      isTrue,
    );
  });

  test('semantic probe extraction repairs lost BEGIN while preserving END token', () {
    const token = '8b15fb6266197a4da6bc';
    const body =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["direct user request"],'
        '"goal":"classification only","entities":{},"requirements":[],'
        '"constraints":{},"operations":[]}';
    final endOnly = '$body\nMYAGENT_SEMANTIC_END_$token';
    final sse = 'data: ${jsonEncode({
      'p': '/message/content/parts/0',
      'o': 'replace',
      'v': endOnly,
    })}';
    final extracted =
        WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
      {'semantic_sse': sse},
      interactionKind: 'semantic_admission',
    );

    expect(
      extracted,
      'MYAGENT_SEMANTIC_BEGIN_$token\n$body\nMYAGENT_SEMANTIC_END_$token',
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(
        extracted!,
      ),
      isTrue,
    );
  });

  test('semantic latest_sse fallback repairs lost BEGIN while preserving END token', () {
    const token = '8b15fb6266197a4da6bc';
    const body =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["direct user request"],'
        '"goal":"classification only","entities":{},"requirements":[],'
        '"constraints":{},"operations":[]}';
    final endOnly = '$body\nMYAGENT_SEMANTIC_END_$token';
    final sse = 'data: ${jsonEncode({
      'p': '/message/content/parts/0',
      'o': 'replace',
      'v': endOnly,
    })}';
    final extracted =
        WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
      {'latest_sse': sse},
      interactionKind: 'semantic_admission',
    );

    expect(
      extracted,
      'MYAGENT_SEMANTIC_BEGIN_$token\n$body\nMYAGENT_SEMANTIC_END_$token',
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(
        extracted!,
      ),
      isTrue,
    );
  });

  test('semantic admission accepts a correlated CHAT classification envelope', () {
    const token = '8b15fb6266197a4da6bc';
    const body =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["درخواست ارائه مستقیم دستور تهیه کیک شکلاتی به فارسی"],'
        '"goal":"classification only","entities":{},"requirements":[],"constraints":{},'
        '"operations":[]}';
    final framed =
        'MYAGENT_SEMANTIC_BEGIN_$token\n$body\n'
        'MYAGENT_SEMANTIC_END_$token';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(framed),
      isTrue,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(
        framed.replaceFirst(
          'MYAGENT_SEMANTIC_END_$token',
          'MYAGENT_SEMANTIC_END_0123456789abcdefabcd',
        ),
      ),
      isFalse,
    );
  });

  test('semantic SSE containing only metadata patches is not a classification payload', () {
    final events = <Object?>[
      'provider metadata fragment',
      null,
      {
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'metadata': {'content_type': 'model_editable_context'},
          },
        },
      },
      null,
      {
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'metadata': {'content_type': 'code'},
          },
        },
      },
      {'p': '/message/status', 'o': 'replace', 'v': 'finished_successfully'},
    ];
    final sse = [
      for (final event in events) 'data: ${jsonEncode(event)}',
      'data: [DONE]',
    ].join('\n');

    expect(WebViewBridgeService.extractChatGPTJsonFromSse(sse), isNull);
    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );
    expect(diagnostics, contains('"semantic_contract_candidate_found":false'));
    expect(diagnostics, contains('"terminal_marker_seen":true'));
  });

  test(
    'latest SSE completion is read from the probe payload',
    () {
      expect(
        WebViewBridgeService.extractChatGPTLatestSseCompleteFromProbePayload(
          {'latest_sse_complete': true},
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.extractChatGPTLatestSseCompleteFromProbePayload(
          {'latest_sse_complete': false},
        ),
        isFalse,
      );
    },
  );


  test(
    'planning SSE reconstructs content patches and ignores protocol metadata',
    () {
      const expected =
          '{"schema_version":"1","plan_id":"p1","mission_id":"m1",'
          '"project_id":"p1","workspace_id":"w1","project_intent":"create"}';
      final events = <Map<String, dynamic>>[
        {
          'p': '',
          'o': 'patch',
          'v': [
            {
              'p': '/message/content/parts/0',
              'o': 'append',
              'v': '{"schema_version":"1","plan_id":"p1",'
                  '"mission_id":"m1",',
            },
            {
              'p': '/message/metadata',
              'o': 'append',
              'v': 'SHOULD_NOT_APPEAR',
            },
            {
              'p': '/message/content/parts/0',
              'o': 'append',
              'v': '"project_id":"p1","workspace_id":"w1",'
                  '"project_intent":"create"}',
            },
          ],
        },
        {
          'p': '/message/status',
          'o': 'replace',
          'v': 'finished_successfully',
        },
        {
          'p': '/message/end_turn',
          'o': 'replace',
          'v': true,
        },
      ];
      final sse = events.map((event) => 'data: ${jsonEncode(event)}').join(
            '\n\n',
          );

      expect(
        WebViewBridgeService.extractChatGPTResponseFromSse(sse),
        expected,
      );
      expect(
        WebViewBridgeService.isChatGPTSseTerminal(sse),
        isTrue,
      );
    },
  );


  test('response-only validation rejects internal skipped-mainline sentinel', () {
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkResponse(
        '{"skipped_mainline":true}',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableResponseOnlyInteraction(
        '{"skipped_mainline":true}',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableResponseOnlyInteraction(
        'طرز تهیه کیک شکلاتی',
      ),
      isTrue,
    );
    // Do not over-reject a legitimate JSON answer that carries other fields.
    expect(
      WebViewBridgeService.isAcceptableResponseOnlyInteraction(
        '{"title":"Recipe","skipped_mainline":true}',
      ),
      isTrue,
    );
  });

  test('execution responses require a complete canonical Action envelope', () {
    const valid =
        '{"actions":[{"name":"create_file","parameters":{"path":"README.md","content":"ok"}}]}';

    expect(
      WebViewBridgeService.isAcceptableChatGPTExecutionResponse(valid, true),
      isTrue,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTExecutionResponse(valid, false),
      isFalse,
    );

    for (final invalid in [
      'The file was created successfully.',
      '{"actions":[]}',
      '{"actions":[{"name":"create_file"}]}',
      '{"operations":[{"kind":"create_file","parameters":{}}]}',
      '{not json}',
    ]) {
      expect(
        WebViewBridgeService.isAcceptableChatGPTExecutionResponse(invalid, true),
        isFalse,
        reason: 'must reject invalid execution response: $invalid',
      );
    }
  });

  test('planning response extracts a versioned JSON envelope from Markdown and requires request framing for network acceptance', () {
    const planningJson =
        '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
        '"project_id":"project-1","workspace_id":"workspace-1",'
        '"project_intent":"Create a generic project","tasks":[]}';
    const markdown = 'Here is the plan:\n\n```json\n$planningJson\n```';
    const requestToken = '0123456789abcdefabcd';
    final framedResponse =
        'MYAGENT_PROJECT_BEGIN_$requestToken\n$markdown\n'
        'MYAGENT_PROJECT_END_$requestToken';

    final extracted =
        WebViewBridgeService.extractChatGPTPlanningJsonFromText(markdown);

    expect(extracted, isNotNull);
    expect(jsonDecode(extracted!), jsonDecode(planningJson));

    // Network planning responses must preserve request correlation framing.
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(
        framedResponse,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(markdown),
      isFalse,
    );
  });

  test('planning response rejects malformed or ambiguous JSON envelopes', () {
    const valid =
        '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
        '"project_id":"project-1","workspace_id":"workspace-1",'
        '"project_intent":"Create a generic project"}';
    expect(
      WebViewBridgeService.extractChatGPTPlanningJsonFromText(
        '```json\n{"schema_version":"1","plan_id":"broken"}\n```',
      ),
      isNull,
    );
    expect(
      WebViewBridgeService.extractChatGPTPlanningJsonFromText(
        '$valid\n$valid',
      ),
      isNull,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(
        'This is a plan but contains no versioned envelope.',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.extractChatGPTPlanningJsonFromText(
        'MYAGENT generic Project planner $valid',
      ),
      isNull,
    );
  });


  test('CHAT SSE diagnostics report metadata without logging response content', () {
    const sse = 'data: {"message":{"author":{"role":"assistant"},'
        '"content":{"content_type":"text","parts":["private answer"]}}}\n'
        'data: [DONE]\n';
    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'chat',
      captureComplete: true,
    );

    expect(diagnostics, contains('"interaction_kind":"chat"'));
    expect(diagnostics, contains('"capture_complete":true'));
    expect(diagnostics, contains('"response_extractor_response_chars":14'));
    expect(diagnostics, isNot(contains('private answer')));
  });


  test('provider response lifecycle emits ordered correlated events once', () {
    final lifecycle = ProviderResponseLifecycle(requestId: 'req-1', provider: 'chatgpt');
    final sending = lifecycle.startSending()!;
    final streaming = lifecycle.startStreaming(source: 'network')!;
    final delta = lifecycle.addDelta('hello', source: 'network')!;
    final done = lifecycle.complete(source: 'network')!;
    expect(sending.toJson()['type'], 'state');
    expect(sending.toJson()['state'], 'sending');
    expect(streaming.toJson()['state'], 'streaming');
    expect(streaming.sequence, lessThan(delta.sequence));
    expect(delta.toJson(), containsPair('request_id', 'req-1'));
    expect(delta.toJson(), containsPair('content', 'hello'));
    expect(done.toJson()['type'], 'completed');
    expect(lifecycle.state, ProviderResponseState.done);
    expect(lifecycle.addDelta('late'), isNull);
    expect(lifecycle.complete(), isNull);
    expect(lifecycle.fail('late_error'), isNull);
  });

  test('provider response lifecycle rejects invalid transitions and duplicate terminal', () {
    final lifecycle = ProviderResponseLifecycle(requestId: 'req-2', provider: 'chatgpt');
    expect(lifecycle.startStreaming(), isNull);
    lifecycle.startSending();
    final terminal = lifecycle.fail('response_timeout', timedOut: true)!;
    expect(terminal.toJson()['type'], 'error');
    expect(terminal.toJson()['terminal_reason'], 'response_timeout');
    expect(lifecycle.state, ProviderResponseState.timeout);
    expect(lifecycle.complete(), isNull);
    expect(lifecycle.fail('duplicate'), isNull);
  });

  test('provider response lifecycle preserves cancellation as terminal outcome', () {
    final lifecycle = ProviderResponseLifecycle(
      requestId: 'req-cancelled',
      provider: 'chatgpt',
    );
    lifecycle.startSending();

    final terminal = lifecycle.fail('cancelled', cancelled: true)!;

    expect(terminal.toJson()['terminal_reason'], 'cancelled');
    expect(lifecycle.state, ProviderResponseState.cancelled);
    expect(lifecycle.isTerminal, isTrue);
    expect(lifecycle.fail('late_failure'), isNull);
  });

  test('provider response lifecycle rejects blank correlation identity', () {
    expect(() => ProviderResponseLifecycle(requestId: ' ', provider: 'chatgpt'), throwsArgumentError);
    expect(() => ProviderResponseLifecycle(requestId: 'req', provider: ''), throwsArgumentError);
  });

}

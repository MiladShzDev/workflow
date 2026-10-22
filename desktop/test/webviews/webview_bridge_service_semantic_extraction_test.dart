import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('fresh ChatGPT reset requires observable conversation state change', () {
    expect(
      WebViewBridgeService.shouldAcceptChatGPTFreshConversationReset(
        previousConversationId: 'old-conversation',
        currentConversationId: 'old-conversation',
        previousMessageCount: 4,
        currentMessageCount: 4,
        composerVisible: true,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldAcceptChatGPTFreshConversationReset(
        previousConversationId: 'old-conversation',
        currentConversationId: null,
        previousMessageCount: 4,
        currentMessageCount: 0,
        composerVisible: true,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldAcceptChatGPTFreshConversationReset(
        previousConversationId: null,
        currentConversationId: null,
        previousMessageCount: 0,
        currentMessageCount: 0,
        composerVisible: false,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldAcceptChatGPTFreshConversationReset(
        previousConversationId: null,
        currentConversationId: null,
        previousMessageCount: 0,
        currentMessageCount: 2,
        composerVisible: true,
      ),
      isFalse,
    );
  });

  test('isolates ChatGPT semantic admission from prior conversation context', () {
    expect(
      WebViewBridgeService.shouldStartFreshChatGPTConversationBeforeSemanticAdmission(
        'chatgpt',
        'semantic_admission',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldStartFreshChatGPTConversationBeforeSemanticAdmission(
        'chatgpt',
        'chat',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldStartFreshChatGPTConversationBeforeSemanticAdmission(
        'gemini',
        'semantic_admission',
      ),
      isFalse,
    );
  });

  test('starts a fresh ChatGPT conversation before every post-classification stage', () {
    for (final kind in ['chat', 'question', 'planning', 'execution']) {
      expect(
        WebViewBridgeService.shouldStartFreshChatGPTConversationAfterClassification(
          'chatgpt',
          kind,
          true,
        ),
        isTrue,
        reason: 'expected a reset before $kind',
      );
    }
    expect(
      WebViewBridgeService.shouldStartFreshChatGPTConversationAfterClassification(
        'chatgpt',
        'semantic_admission',
        true,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldStartFreshChatGPTConversationAfterClassification(
        'chatgpt',
        'planning',
        false,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldStartFreshChatGPTConversationAfterClassification(
        'gemini',
        'planning',
        true,
      ),
      isFalse,
    );
  });

  test('only declared provider interaction kinds are accepted', () {
    expect(
      WebViewBridgeService.isSupportedInteractionKind('semantic_admission'),
      isTrue,
    );
    expect(
      WebViewBridgeService.isSupportedInteractionKind('planning'),
      isTrue,
    );
    expect(
      WebViewBridgeService.isSupportedInteractionKind('execution'),
      isTrue,
    );
    expect(
      WebViewBridgeService.isSupportedInteractionKind('chat'),
      isTrue,
    );
    expect(
      WebViewBridgeService.isSupportedInteractionKind('question'),
      isTrue,
    );
    expect(
      WebViewBridgeService.emitsExecutionCompletion('chat'),
      isFalse,
    );
    expect(
      WebViewBridgeService.emitsExecutionCompletion('question'),
      isFalse,
    );
    expect(
      WebViewBridgeService.isSupportedInteractionKind('unknown'),
      isFalse,
    );
    expect(
      WebViewBridgeService.emitsExecutionCompletion('semantic_admission'),
      isFalse,
    );
    expect(
      WebViewBridgeService.emitsExecutionCompletion('planning'),
      isFalse,
    );
    expect(
      WebViewBridgeService.emitsExecutionCompletion('execution'),
      isTrue,
    );
  });

  test('rejects punctuation-only captures as CHAT/QUESTION answers', () {
    expect(WebViewBridgeService.isAcceptableChatGPTNetworkResponse('.'), isFalse);
    expect(WebViewBridgeService.isAcceptableChatGPTNetworkResponse('...'), isFalse);
    expect(WebViewBridgeService.isAcceptableChatGPTNetworkResponse('؟'), isFalse);
    expect(WebViewBridgeService.isAcceptableChatGPTNetworkResponse('دریافت شد.'), isTrue);
    expect(WebViewBridgeService.isAcceptableChatGPTNetworkResponse('42'), isTrue);
    expect(
      WebViewBridgeService.shouldRejectInvalidSemanticNetworkCandidate('.', false),
      isTrue,
    );
  });

  test('rejects an orphaned image-prompt tail as a CHAT answer', () {
    const capturedTail =
        '{", appetizing, elegant, uncluttered composition, no text, '
        'no letters, no watermark."}';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkResponse(capturedTail),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableResponseOnlyInteraction(capturedTail),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkResponse(
        'Here is an appetizing cake recipe with clear instructions.',
      ),
      isTrue,
    );
  });

  test('planning responses cannot be accepted from DOM or body-delta fallback', () {
    expect(
      WebViewBridgeService.shouldUseChatGPTResponseFallback('planning'),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldUseChatGPTResponseFallback('semantic_admission'),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldUseChatGPTResponseFallback('execution'),
      isTrue,
    );
  });

  test('completed semantic fallback fails closed after three consecutive misses', () {
    expect(
      WebViewBridgeService.shouldFailCompletedSemanticFallback(
        streamComplete: true,
        candidatePresent: false,
        candidateRejected: false,
        consecutiveMisses: 1,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldFailCompletedSemanticFallback(
        streamComplete: true,
        candidatePresent: false,
        candidateRejected: false,
        consecutiveMisses: 2,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldFailCompletedSemanticFallback(
        streamComplete: true,
        candidatePresent: false,
        candidateRejected: false,
        consecutiveMisses: 3,
      ),
      isTrue,
    );
  });

  test('semantic fallback terminal gate preserves incomplete streams and valid candidates', () {
    expect(
      WebViewBridgeService.shouldFailCompletedSemanticFallback(
        streamComplete: false,
        candidatePresent: false,
        candidateRejected: false,
        consecutiveMisses: 3,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldFailCompletedSemanticFallback(
        streamComplete: true,
        candidatePresent: true,
        candidateRejected: false,
        consecutiveMisses: 3,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldFailCompletedSemanticFallback(
        streamComplete: true,
        candidatePresent: true,
        candidateRejected: true,
        consecutiveMisses: 3,
      ),
      isTrue,
    );
  });

  test('SSE capture diagnostics report bounded metadata without provider content', () {
    const secretPayload =
        '{"p":"/message/content/parts/0","o":"append","v":"SECRET_PLAN_TEXT"}';
    final sse = [
      'data: ' + secretPayload,
      'data: not-json',
      'data: [DONE]',
    ].join('\n');

    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'planning',
      captureComplete: false,
    );

    expect(diagnostics, contains('CHATGPT SSE CAPTURE DIAGNOSTICS'));
    expect(diagnostics, contains('"interaction_kind":"planning"'));
    expect(diagnostics, contains('"capture_complete":false'));
    expect(diagnostics, contains('"data_line_count":3'));
    expect(diagnostics, contains('"valid_json_data_line_count":1'));
    expect(diagnostics, contains('"invalid_json_data_line_count":1'));
    expect(diagnostics, contains('"done_marker_count":1'));
    expect(diagnostics, contains('"at_capture_limit":false'));
    expect(diagnostics, contains('"capture_bytes":'));
    expect(diagnostics, isNot(contains('at_network_payload_limit')));
    expect(diagnostics, isNot(contains('SECRET_PLAN_TEXT')));
  });

  test('semantic capture diagnostics measure the semantic extractor itself', () {
    const semantic = {
      'intent_class': 'PROJECT',
      'language': 'en',
      'confidence': 1.0,
      'evidence': ['user requested a project'],
      'goal': 'Create Batch25Acceptance',
      'operations': [],
    };
    final sse = 'data: ${jsonEncode(semantic)}';

    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"response_extractor_response_chars":0'));
    expect(diagnostics, contains('"semantic_extractor_response_chars":'));
    expect(diagnostics, contains('"semantic_contract_candidate_found":true'));
  });

  test('semantic SSE diagnostics expose patch metadata without content', () {
    const privateFragment = 'PRIVATE_SEMANTIC_RESPONSE';
    final sse = 'data: ' + jsonEncode({
      'p': '',
      'o': 'replace',
      'v': [
        {
          'p': '/message/content/parts/0',
          'o': 'append',
          'v': privateFragment,
        },
        {
          'p': '/message/status',
          'o': 'replace',
          'v': 'finished_successfully',
        },
      ],
    });

    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningRawResponse(
      sse,
      interactionKind: 'semantic_admission',
    );

    expect(diagnostics, contains('CHATGPT SEMANTIC SSE DIAGNOSTICS'));
    expect(diagnostics, contains('"interaction_kind":"semantic_admission"'));
    expect(diagnostics, contains('"patch_count":2'));
    expect(diagnostics, contains('"value_length":'));
    expect(diagnostics, isNot(contains(privateFragment)));
    expect(diagnostics, isNot(contains('finished_successfully')));
  });

  test('CHAT SSE diagnostics expose patch structure without response content', () {
    const privateFragment = 'PRIVATE_CHAT_RESPONSE_FRAGMENT';
    final sse = 'data: ' + jsonEncode({
      'v': [
        {
          'p': '/message/content/parts/0',
          'o': 'append',
          'v': privateFragment,
        },
        {
          'p': '/message/metadata/model_dil_v2/fallbackMarkdown',
          'o': 'append',
          'v': 'PRIVATE_FALLBACK_MARKDOWN',
        },
      ],
    }) + '\n' + 'data: ' + jsonEncode({
      'p': '/message/status',
      'o': 'replace',
      'v': 'finished_successfully',
    }) + '\n';

    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningRawResponse(
      sse,
      interactionKind: 'chat',
    );

    expect(diagnostics, contains('CHATGPT CHAT SSE DIAGNOSTICS'));
    expect(diagnostics, contains('"interaction_kind":"chat"'));
    expect(diagnostics, contains('"patch_count":2'));
    expect(diagnostics, contains('"value_length":'));
    expect(diagnostics, isNot(contains(privateFragment)));
    expect(diagnostics, isNot(contains('PRIVATE_FALLBACK_MARKDOWN')));
  });

  test('bounds ChatGPT payloads crossing the WebKit bridge', () {
    expect(WebViewBridgeService.chatGPTNetworkPayloadLimit, 64 * 1024);
    expect(WebViewBridgeService.chatGPTNetworkPayloadChunkSize, 12 * 1024);
    expect(WebViewBridgeService.chatGPTSseCaptureByteLimit, 4 * 1024 * 1024);
    expect(WebViewBridgeService.chatGPTBodyTextPayloadLimit, 24 * 1024);
  });

  test('incomplete ChatGPT SSE at the capture cap fails closed', () {
    expect(
      WebViewBridgeService.isChatGPTSseCaptureLimitFailure(
        capturedLength: 4 * 1024 * 1024,
        captureLimit: 4 * 1024 * 1024,
        streamComplete: false,
        captureLimitFlag: false,
      ),
      isTrue,
    );
  });

  test('incomplete ChatGPT SSE below the capture cap is not a limit failure', () {
    expect(
      WebViewBridgeService.isChatGPTSseCaptureLimitFailure(
        capturedLength: 4 * 1024 * 1024 - 1,
        captureLimit: 4 * 1024 * 1024,
        streamComplete: false,
        captureLimitFlag: false,
      ),
      isFalse,
    );
  });

  test('completed ChatGPT SSE at the cap is not a limit failure', () {
    expect(
      WebViewBridgeService.isChatGPTSseCaptureLimitFailure(
        capturedLength: 4 * 1024 * 1024,
        captureLimit: 4 * 1024 * 1024,
        streamComplete: true,
        captureLimitFlag: false,
      ),
      isFalse,
    );
  });

  test('explicit ChatGPT SSE capture-limit flag fails closed', () {
    expect(
      WebViewBridgeService.isChatGPTSseCaptureLimitFailure(
        capturedLength: 12,
        captureLimit: 4 * 1024 * 1024,
        streamComplete: false,
        captureLimitFlag: true,
      ),
      isTrue,
    );
  });

  test('detects a terminal status patch even when the reader is not done', () {
    final sse = 'data: ' + jsonEncode({
      'v': [
        {
          'o': 'append',
          'p': '/message/content/parts/0',
          'v': '{"plan_id":"plan-1"}',
        },
        {
          'o': 'replace',
          'p': '/message/status',
          'v': 'finished_successfully',
        },
      ],
    });

    expect(WebViewBridgeService.isChatGPTSseTerminal(sse), isTrue);
  });

  test('does not treat terminal status on a system message as stream completion', () {
    final sse = 'data: ' +
        jsonEncode({
          'p': '',
          'o': 'add',
          'v': {
            'message': {
              'author': {'role': 'system'},
              'status': 'finished_successfully',
              'content': {
                'content_type': 'text',
                'parts': ['system prompt'],
              },
            },
          },
        });

    expect(WebViewBridgeService.isChatGPTSseTerminal(sse), isFalse);
  });

  test('accepts terminal status on an assistant message', () {
    final sse = 'data: ' +
        jsonEncode({
          'p': '',
          'o': 'add',
          'v': {
            'message': {
              'author': {'role': 'assistant'},
              'status': 'finished_successfully',
            },
          },
        });

    expect(WebViewBridgeService.isChatGPTSseTerminal(sse), isTrue);
  });

  test('detects terminal markers across CRLF SSE framing and end_turn patches', () {
    final sse = 'data: ' +
        jsonEncode({
          'o': 'replace',
          'p': '/message/end_turn',
          'v': true,
        }) +
        '\r\n\r\n';

    expect(WebViewBridgeService.isChatGPTSseTerminal(sse), isTrue);
    expect(
      WebViewBridgeService.isChatGPTSseTerminal('data: {"p":"/message/content/parts/0","o":"append","v":"finished_successfully"}\n'),
      isFalse,
    );
  });

  test('recognizes the standard SSE DONE marker without reader completion', () {
    expect(WebViewBridgeService.isChatGPTSseTerminal('data: [DONE]\n'), isTrue);
    expect(WebViewBridgeService.isChatGPTSseTerminal('data: {"p":"/message/status","o":"replace","v":"in_progress"}\n'), isFalse);
  });

  test('recognizes root and nested terminal metadata fields', () {
    expect(
      WebViewBridgeService.isChatGPTSseTerminal(
        'data: ${jsonEncode({"status": "finished_successfully"})}\n',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isChatGPTSseTerminal(
        'data: ${jsonEncode({"message": {"end_turn": true}})}\n',
      ),
      isTrue,
    );
  });

  test('ignores terminal metadata in historical messages nested in context', () {
    final sse = 'data: ' + jsonEncode({
      'conversation': {
        'messages': [
          {
            'author': {'role': 'assistant'},
            'status': 'finished_successfully',
            'content': {'content_type': 'model_editable_context'},
          },
        ],
      },
    }) + '\n';

    expect(WebViewBridgeService.isChatGPTSseTerminal(sse), isFalse);
  });

  test('bounds terminal metadata traversal for deeply nested provider payloads', () {
    dynamic nested = {'status': 'finished_successfully'};
    for (var depth = 0; depth < 40; depth++) {
      nested = {'message': nested};
    }
    expect(
      WebViewBridgeService.isChatGPTSseTerminal('data: \${jsonEncode(nested)}\n'),
      isFalse,
    );
  });


  test('extracts response from an open SSE snapshot with a terminal event', () {
    final response = '{"schema_version":"1","plan_id":"plan-1"}';
    final sse = [
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': response,
      }),
      'data: ' + jsonEncode({
        'v': [
          {'p': '/message/status', 'o': 'replace', 'v': 'finished_successfully'},
        ],
      }),
    ].join('\n');

    final payload = {
      'semantic_sse': '',
      'latest_sse': sse,
      'latest_sse_complete': false,
    };
    expect(
      WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
        payload,
        interactionKind: 'planning',
      ),
      response,
    );
    expect(WebViewBridgeService.isChatGPTSseTerminal(sse), isTrue);
  });

  test('extracts semantic JSON from a raw ChatGPT response body', () {
    const semantic = {
      'intent_class': 'PROJECT',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'Create a small project',
      'operations': <dynamic>[],
    };

    final result = WebViewBridgeService.extractChatGPTJsonFromSse(
      jsonEncode(semantic),
    );

    expect(result, jsonEncode(semantic));
  });

  test('preserves semantic admission request markers across the bridge boundary', () {
    const begin = 'MYAGENT_SEMANTIC_BEGIN_6549313844cc267cfecd';
    const end = 'MYAGENT_SEMANTIC_END_6549313844cc267cfecd';
    const semanticJson =
        '{"schema_version":"1","language":"fa","confidence":0.99,'
        '"intent_class":"CHAT","evidence":["recipe requested"],'
        '"goal":"Present a chocolate cake recipe","entities":{},'
        '"requirements":[],"constraints":{},"operations":[]}';
    final framedResponse = '$begin\n$semanticJson\n$end';
    final semanticSse = [
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': framedResponse,
      }),
      'data: ' + jsonEncode({
        'p': '/message/status',
        'o': 'replace',
        'v': 'finished_successfully',
      }),
    ].join('\n') + '\n';

    final result =
        WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
      {'semantic_sse': semanticSse},
      interactionKind: 'semantic_admission',
    );

    expect(result, framedResponse);
    expect(result, startsWith('$begin\n'));
    expect(result, endsWith('\n$end'));
    expect(result, isNot(semanticJson));
  });

  test('does not treat context-only ChatGPT events as semantic admission output', () {
    final contextOnlySse = [
      'data: ' + jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'model_editable_context',
              'parts': ['context metadata only'],
            },
          },
        },
      }),
      'data: ' + jsonEncode({
        'p': '/message/status',
        'o': 'replace',
        'v': 'finished_successfully',
      }),
      'data: ' + jsonEncode({
        'p': '/message/metadata/image_gen_inline_upsell',
        'o': 'add',
        'v': {'visible': true},
      }),
      'data: [DONE]',
    ].join('\n') + '\n';

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(contextOnlySse),
      isNull,
    );
  });

  test('extracts semantic JSON from a JSON-encoded response string', () {
    const semantic = {
      'intent_class': 'PROJECT',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'Create a small project',
      'operations': <dynamic>[],
    };

    final result = WebViewBridgeService.extractChatGPTJsonFromSse(
      jsonEncode(jsonEncode(semantic)),
    );

    expect(result, jsonEncode(semantic));
  });

  test('continues to extract semantic JSON from conventional SSE data lines', () {
    const semantic = {
      'intent_class': 'PROJECT',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'Create a small project',
      'operations': <dynamic>[],
    };

    final result = WebViewBridgeService.extractChatGPTJsonFromSse(
      'data: ${jsonEncode(semantic)}\n\ndata: [DONE]\n',
    );

    expect(result, jsonEncode(semantic));
  });

  test('extracts semantic JSON from doubly encoded nested response text', () {
    const semantic = {
      'intent_class': 'PROJECT',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'Create a small project',
      'operations': <dynamic>[
        {'kind': 'create_file'},
      ],
    };

    final nested = jsonEncode({
      'message': {
        'content': jsonEncode(jsonEncode(semantic)),
      },
    });

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(jsonEncode(nested)),
      jsonEncode(semantic),
    );
  });

  test('extracts semantic JSON after repeated escaped-quote normalization', () {
    const semantic =
        r'{"intent_class":"PROJECT","language":"en","confidence":0.99,"goal":"Create a small project","operations":[{"kind":"create_file"}]}';

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(semantic),
      contains('"intent_class":"PROJECT"'),
    );
    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(semantic),
      contains('"operations"'),
    );
  });

  test('CHAT waits for a terminal stream before accepting a candidate', () {
    expect(
      WebViewBridgeService.shouldWaitForCompletedChatGPTResponse(
        'chat',
        captureAvailable: false,
        streamComplete: false,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldWaitForCompletedChatGPTResponse(
        'question',
        captureAvailable: true,
        streamComplete: false,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldWaitForCompletedChatGPTResponse(
        'chat',
        captureAvailable: true,
        streamComplete: true,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldWaitForCompletedChatGPTResponse(
        'execution',
        captureAvailable: false,
        streamComplete: false,
      ),
      isFalse,
    );
  });

  test('CHAT reconstructs mixed string deltas and nested terminal patch batches', () {
    const first = 'Here is the ';
    const second = 'complete answer with ';
    const third = 'several streamed fragments';
    const fourth = ' and a final sentence.';
    final sse = [
      'data: ' + jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'code', 'parts': []},
          },
        },
      }),
      'data: ' + jsonEncode({
        'p': '/message/content/text',
        'o': 'append',
        'v': first,
      }),
      'data: ' + jsonEncode(second),
      'data: ' + jsonEncode(third),
      'data: ' + jsonEncode({
        'p': '',
        'o': 'replace',
        'v': [
          {'p': '/message/content/text', 'o': 'append', 'v': fourth},
          {'p': '/message/status', 'o': 'replace', 'v': 'finished_successfully'},
          {'p': '/message/end_turn', 'o': 'replace', 'v': true},
        ],
      }),
    ].join('\n');

    expect(
      WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
        {'latest_sse': sse},
        interactionKind: 'chat',
      ),
      '$first$second$third$fourth',
    );
    expect(WebViewBridgeService.isChatGPTSseTerminal(sse), isTrue);
  });

  test('CHAT delta diagnostics report eligible fragments without logging content', () {
    final sse = [
      'data: ' + jsonEncode({
        'p': '/message/content/text',
        'o': 'append',
        'v': 'first',
      }),
      'data: ' + jsonEncode('second fragment'),
      'data: ' + jsonEncode('third fragment'),
      'data: ' + jsonEncode({
        'p': '',
        'o': 'replace',
        'v': [
          {'p': '/message/content/text', 'o': 'append', 'v': 'final'},
          {'p': '/message/end_turn', 'o': 'replace', 'v': true},
        ],
      }),
    ].join('\n');

    final diagnostic =
        WebViewBridgeService.inspectChatGPTChatDeltaReconstruction(sse);
    expect(diagnostic, contains('"data_line_count":4'));
    expect(diagnostic, contains('"string_event_count":2'));
    expect(
      diagnostic,
      contains('"string_fragments_eligible_after_content_patch":2'),
    );
    expect(diagnostic, contains('"reconstructed_chars":'));
    expect(diagnostic, isNot(contains('second fragment')));
  });

  test('CHAT extraction accepts unpathed v string deltas after content starts', () {
    final sse = [
      'data: ' + jsonEncode({
        'p': '/message/content/text',
        'o': 'append',
        'v': 'first ',
      }),
      'data: ' + jsonEncode({'v': 'second '}),
      'data: ' + jsonEncode({'v': 'third'}),
      'data: ' + jsonEncode({
        'p': '',
        'o': 'replace',
        'v': [
          {'p': '/message/status', 'o': 'replace', 'v': 'finished_successfully'},
          {'p': '/message/end_turn', 'o': 'replace', 'v': true},
        ],
      }),
      'data: [DONE]',
    ].join('\n');

    expect(
      WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
        {'latest_sse': sse},
        interactionKind: 'chat',
      ),
      'first second third',
    );
    // The generic extractor must not accept unpathed string values.
    expect(
      WebViewBridgeService.extractChatGPTResponseFromSse(sse),
      'first',
    );
  });

  test('CHAT extraction keeps serialized deltas after a valid JSON prefix', () {
    final sse = [
      'data: ' + jsonEncode({
        'p': '/message/content/text',
        'o': 'append',
        'v': '{"',
      }),
      'data: ' + jsonEncode('answer":"Chocolate cake recipe"}'),
      'data: ' + jsonEncode('More complete recipe text'),
      'data: ' + jsonEncode({
        'p': '/message/content/text',
        'o': 'append',
        'v': ' and preparation steps',
      }),
      'data: [DONE]',
    ].join('\n');

    const expected =
        '{"answer":"Chocolate cake recipe"}'
        'More complete recipe text and preparation steps';

    expect(
      WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
        {'latest_sse': sse},
        interactionKind: 'chat',
      ),
      expected,
    );
    // Planning/execution keep the stricter JSON-fragment policy by default.
    expect(
      WebViewBridgeService.extractChatGPTResponseFromSse(sse),
      isNot(contains('More complete recipe text')),
    );
  });

  test('reconstructs semantic JSON split across streamed string fragments', () {
    const fragments = [
      '{"intent_class":"PROJECT",',
      '"language":"en","confidence":0.99,',
      '"evidence":["user requested a project"],',
      '"goal":"Create Batch25Acceptance",',
      '"operations":[{"kind":"create_file"}]}',
    ];

    final sse = fragments
            .map(
              (fragment) => 'data: ${jsonEncode({
                'message': {
                  'content': {
                    'parts': [fragment],
                  },
                },
              })}',
            )
            .join('\n') +
        '\ndata: [DONE]\n';

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(sse),
      '{"intent_class":"PROJECT","language":"en","confidence":0.99,"evidence":["user requested a project"],"goal":"Create Batch25Acceptance","operations":[{"kind":"create_file"}]}',
    );
  });

  test('reconstructs ChatGPT delta patch stream without protocol-string pollution', () {
    final events = [
      {
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': ['{"intent_class":"PROJECT",'],
            },
          },
        },
      },
      {
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': '"language":"en","confidence":0.99,',
      },
      {
        'p': '',
        'o': 'patch',
        'v': [
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"goal":"Create Batch25Acceptance",',
          },
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"operations":[{"kind":"create_file"}]}',
          },
          {
            'p': '/message/status',
            'o': 'replace',
            'v': 'finished_successfully',
          },
        ],
      },
    ];

    final sse = events
            .map((event) => 'data: ${jsonEncode(event)}')
            .join('\n') +
        '\ndata: [DONE]\n';

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(sse),
      '{"intent_class":"PROJECT","language":"en","confidence":0.99,"goal":"Create Batch25Acceptance","operations":[{"kind":"create_file"}]}',
    );
  });

  test('reconstructs ChatGPT planning from a patch array without outer operation', () {
    final events = [
      {
        'v': [
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '{"schema_version":"1","plan_id":"plan-1",',
          },
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"mission_id":"mission-1","project_id":"project-1",',
          },
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"workspace_id":"workspace-1","project_intent":"Create Batch25Acceptance"}',
          },
          {
            'p': '/message/status',
            'o': 'replace',
            'v': 'finished_successfully',
          },
        ],
      },
    ];

    final sse = events.map((event) => 'data: ${jsonEncode(event)}').join('\n') +
        '\ndata: [DONE]\n';

    expect(
      WebViewBridgeService.extractChatGPTResponseFromSse(sse),
      '{"schema_version":"1","plan_id":"plan-1",'
      '"mission_id":"mission-1","project_id":"project-1",'
      '"workspace_id":"workspace-1","project_intent":"Create Batch25Acceptance"}',
    );
    // Bare planning JSON is not accepted: request correlation markers must survive extraction.
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(
        WebViewBridgeService.extractChatGPTResponseFromSse(sse)!,
      ),
      isFalse,
    );
  });

  test('extracts a generic execution response from ChatGPT delta SSE', () {
    final sse = [
      'data: ${jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': '{"actions":[{"name":"create_file","parameters":{"path":"README.md","content":"ok"}}]}',
      })}',
      'data: [DONE]',
    ].join('\n');

    final result = WebViewBridgeService.extractChatGPTResponseFromSse(sse);

    expect(result, contains('"actions"'));
    expect(result, contains('create_file'));
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkResponse(result!),
      isTrue,
    );
  });

  test('replacement events supersede earlier ChatGPT content deltas', () {
    final events = [
      {
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': '{"schema_version":"1","plan_id":"partial",',
      },
      {
        'p': '/message/content/parts/0',
        'o': 'replace',
        'v': '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
            '"project_id":"project-1","workspace_id":"workspace-1",'
            '"project_intent":"Create Batch25Acceptance"}',
      },
      {
        'p': '/message/status',
        'o': 'replace',
        'v': 'finished_successfully',
      },
    ];
    final sse = events
            .map((event) => 'data: ${jsonEncode(event)}')
            .join('\n') +
        '\ndata: [DONE]\n';

    expect(
      WebViewBridgeService.extractChatGPTResponseFromSse(sse),
      '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
      '"project_id":"project-1","workspace_id":"workspace-1",'
      '"project_intent":"Create Batch25Acceptance"}',
    );
  });

  test('accepts serialized planning deltas when the first JSON key is split', () {
    const firstFragment = '{"';
    const secondFragment =
        'schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",';
    const thirdFragment =
        '"project_id":"project-1","workspace_id":"workspace-1",'
        '"project_intent":"Create Batch25Acceptance"}';

    final sse = [
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': firstFragment,
      }),
      'data: ' + jsonEncode(secondFragment),
      'data: ' + jsonEncode(thirdFragment),
      'data: [DONE]',
    ].join('\n');

    expect(
      WebViewBridgeService.extractChatGPTResponseFromSse(sse),
      firstFragment + secondFragment + thirdFragment,
    );
  });

  test('replays nested ChatGPT patch batches regardless of outer operation', () {
    final events = [
      {
        'p': '/message',
        'o': 'replace',
        'v': [
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '{"schema_version":"1","plan_id":"plan-1",',
          },
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"mission_id":"mission-1","project_id":"project-1",',
          },
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"workspace_id":"workspace-1","project_intent":"Create Batch25Acceptance"}',
          },
          {
            'p': '/message/status',
            'o': 'replace',
            'v': 'finished_successfully',
          },
        ],
      },
    ];
    final sse = events
            .map((event) => 'data: ${jsonEncode(event)}')
            .join('\n') +
        '\ndata: [DONE]\n';
    const expected = '{"schema_version":"1","plan_id":"plan-1",'
        '"mission_id":"mission-1","project_id":"project-1",'
        '"workspace_id":"workspace-1","project_intent":"Create Batch25Acceptance"}';

    expect(WebViewBridgeService.extractChatGPTResponseFromSse(sse), expected);

    final semanticEvents = [
      {
        'p': '/message',
        'o': 'replace',
        'v': [
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '{"intent_class":"PROJECT","language":"en","confidence":1.0,',
          },
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"evidence":["user requested a project"],"goal":"Create Batch25Acceptance",',
          },
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': '"operations":[]}',
          },
        ],
      },
    ];
    final semanticSse = semanticEvents
            .map((event) => 'data: ${jsonEncode(event)}')
            .join('\n') +
        '\ndata: [DONE]\n';

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(semanticSse),
      '{"intent_class":"PROJECT","language":"en","confidence":1.0,'
      '"evidence":["user requested a project"],"goal":"Create Batch25Acceptance",'
      '"operations":[]}',
    );
  });

  test('reconstructs planning JSON when later SSE deltas are JSON strings', () {
    const firstFragment =
        '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",';
    const secondFragment = '"project_id":"project-1","workspace_id":"workspace-1",';
    const thirdFragment = '"project_intent":"Create Batch25Acceptance"}';

    final sse = [
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': firstFragment,
      }),
      'data: ' + jsonEncode(secondFragment),
      'data: ' + jsonEncode(thirdFragment),
      'data: [DONE]',
    ].join('\n');

    expect(
      WebViewBridgeService.extractChatGPTResponseFromSse(sse),
      firstFragment + secondFragment + thirdFragment,
    );
  });

  test('rejects unframed semantic network JSON without request markers', () {
    const semantic =
        '{"intent_class":"PROJECT","language":"en","confidence":1.0,'
        '"goal":"Create Batch25Acceptance","operations":[]}';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(semantic),
      isFalse,
    );
  });

  test('accepts framed semantic JSON while preserving request markers', () {
    const framed =
        'MYAGENT_SEMANTIC_BEGIN_6549313844cc267cfecd\n'
        '{"intent_class":"CHAT","language":"fa","confidence":0.99,'
        '"goal":"Present a recipe","operations":[]}\n'
        'MYAGENT_SEMANTIC_END_6549313844cc267cfecd';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(framed),
      isTrue,
    );
  });

  test('rejects semantic framing when begin and end request tokens differ', () {
    const framed =
        'MYAGENT_SEMANTIC_BEGIN_6549313844cc267cfecd\n'
        '{"intent_class":"CHAT","language":"fa","confidence":0.99,'
        '"goal":"Present a recipe","operations":[]}\n'
        'MYAGENT_SEMANTIC_END_00000000000000000000';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(framed),
      isFalse,
    );
  });

  test('rejects incomplete ChatGPT planning network candidates', () {
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse('{'),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse('x'),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(
        '{"actions":[]}',
      ),
      isFalse,
    );
  });

  test('accepts a complete ChatGPT planning payload with matching request markers', () {
    const planning =
        '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
        '"project_id":"project-1","workspace_id":"workspace-1",'
        '"project_intent":"Create Batch25Acceptance"}';
    const framed =
        'MYAGENT_PROJECT_BEGIN_6549313844cc267cfecd\n'
        '${planning}\n'
        'MYAGENT_PROJECT_END_6549313844cc267cfecd';

    expect(
      WebViewBridgeService.extractChatGPTProjectPlanningFrameBody(framed),
      planning,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(framed),
      isTrue,
    );
  });

  test('rejects project planning frames with mismatched request markers', () {
    const planning =
        '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
        '"project_id":"project-1","workspace_id":"workspace-1",'
        '"project_intent":"Create Batch25Acceptance"}';
    const framed =
        'MYAGENT_PROJECT_BEGIN_6549313844cc267cfecd\n'
        '${planning}\n'
        'MYAGENT_PROJECT_END_00000000000000000000';

    expect(
      WebViewBridgeService.extractChatGPTProjectPlanningFrameBody(framed),
      isNull,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(framed),
      isFalse,
    );
  });

  test('response-only validation accepts text without granting Action semantics', () {
    expect(
      WebViewBridgeService.isAcceptableResponseOnlyInteraction(
        'Here is the explanation you requested.',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isAcceptableResponseOnlyInteraction(''),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableResponseOnlyInteraction(
        'Please enter your message',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTExecutionResponse(
        'Here is the explanation you requested.',
        true,
      ),
      isFalse,
    );
  });

  test('does not require semantic intent markers for execution responses', () {
    const response = '{"actions":[{"name":"create_file","parameters":{}}]}';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkResponse(response),
      isTrue,
    );
    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(response),
      isFalse,
    );
  });

  test('ignores ChatGPT input and system envelopes when extracting provider response', () {
    final events = [
      {'p':'','o':'add','v':{'message':{'author':{'role':'system'},'content':{'content_type':'text','parts':['MYAGENT generic Project planner.']}}}},
      {'p':'','o':'add','v':{'type':'input_message','message':{'author':{'role':'user'},'content':{'content_type':'text','parts':['Create Batch25Acceptance with README.md.']}}}},
      {'p':'','o':'add','v':{'message':{'author':{'role':'assistant'},'content':{'content_type':'text','parts':['{"schema_version":"1","plan_id":"plan-1",']}}}},
      {'p':'/message/content/parts/0','o':'append','v':'"project_intent":"Create Batch25Acceptance"}'},
    ];
    final sse = events.map((event) => 'data: ${jsonEncode(event)}').join('\n') + '\ndata: [DONE]\n';
    final result = WebViewBridgeService.extractChatGPTResponseFromSse(sse);
    expect(result, '{"schema_version":"1","plan_id":"plan-1","project_intent":"Create Batch25Acceptance"}');
    expect(result, isNot(contains('MYAGENT generic Project planner')));
    expect(result, isNot(contains('Create Batch25Acceptance with README.md')));
  });

  test('planning candidate diagnostics report incomplete JSON without raw content', () {
    const response = '{"plan_id":"secret-plan",';
    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningCandidate(
      response,
      streamComplete: false,
      networkAcceptable: false,
    );

    expect(diagnostics, contains('CHATGPT PLANNING CANDIDATE DIAGNOSTICS'));
    expect(diagnostics, contains('"stream_complete":false'));
    expect(diagnostics, contains('"network_acceptable":false'));
    expect(diagnostics, contains('"json_parseable":false'));
    expect(diagnostics, contains('"json_error_category":"format_exception"'));
    expect(diagnostics, contains('"json_error_offset":'));
    expect(diagnostics, contains('"opening_brace_count":1'));
    expect(diagnostics, contains('"closing_brace_count":0'));
    expect(diagnostics, isNot(contains('secret-plan')));
  });

  test('planning candidate diagnostics report valid JSON object keys only', () {
    const response = '{"workspace_id":"secret-workspace","plan_id":"secret-plan"}';
    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningCandidate(
      response,
      streamComplete: true,
      networkAcceptable: false,
    );

    expect(diagnostics, contains('"stream_complete":true'));
    expect(diagnostics, contains('"network_acceptable":false'));
    expect(diagnostics, contains('"json_parseable":true'));
    expect(diagnostics, contains('"json_type":"object"'));
    expect(diagnostics, contains('"json_keys":["plan_id","workspace_id"]'));
    expect(diagnostics, isNot(contains('secret-workspace')));
    expect(diagnostics, isNot(contains('secret-plan')));
  });

  test('planning diagnostics summarize protocol events without exposing raw stream', () {
    const sse = 'data: {"p":"","o":"add","v":{"message":{"author":{"role":"system"},"content":{"content_type":"text","parts":["MYAGENT generic Project planner."]}}}}\n';
    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningRawResponse(sse);
    expect(diagnostics, contains('CHATGPT PLANNING SSE DIAGNOSTICS'));
    expect(diagnostics, contains('"author_role":"system"'));
    expect(diagnostics, contains('"has_prompt_markers":true'));
    expect(diagnostics, isNot(contains('MYAGENT generic Project planner.')));
  });
  test('planning diagnostics summarize nested patch metadata without contents', () {
    final sse = 'data: ' + jsonEncode({
      'v': [
        {
          'o': 'append',
          'p': '/message/content/parts/0',
          'v': 'private assistant fragment',
        },
        {
          'o': 'replace',
          'p': '/message/status',
          'v': 'finished_successfully',
        },
      ],
    });

    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningRawResponse(sse);

    expect(diagnostics, contains('"patch_count":2'));
    expect(diagnostics, contains('"operation":"append"'));
    expect(diagnostics, contains('"path":"/message/content/parts/0"'));
    expect(diagnostics, contains('"operation":"replace"'));
    expect(diagnostics, contains('"path":"/message/status"'));
    expect(diagnostics, contains('"value_length":26'));
    expect(diagnostics, contains('"value_length":21'));
    expect(diagnostics, isNot(contains('private assistant fragment')));
    expect(diagnostics, isNot(contains('finished_successfully')));
  });

  test('formats planning provider diagnostics without exposing raw SSE', () {
    const sse = 'data: {"p":"/message/content/parts/0","o":"append","v":"{\\"plan_id\\":\\"plan-1\\"}"}';
    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningRawResponse(sse);
    expect(diagnostics, contains('CHATGPT PLANNING SSE DIAGNOSTICS'));
    expect(diagnostics, contains('"operation":"append"'));
    expect(diagnostics, contains('"/message/content/parts/0"'));
    expect(diagnostics, isNot(contains('"plan_id":"plan-1"')));
  });
  test('reports JSON null versus string null from raw planning SSE', () {
    const jsonNullSse =
        'data: {"p":"/message/content/parts/0","o":"append","v":"'
        '"routing_requirements":[{"min_context_capacity":null}]}"}';

    expect(
      WebViewBridgeService.inspectChatGPTPlanningRoutingThresholds(jsonNullSse),
      'min_context_capacity=json-null',
    );

    const stringNullSse =
        'data: {"p":"/message/content/parts/0","o":"append","v":"'
        '"routing_requirements":[{"min_context_capacity":"null"}]}"}';

    expect(
      WebViewBridgeService.inspectChatGPTPlanningRoutingThresholds(stringNullSse),
      'min_context_capacity=string-null',
    );
  });

  test('prefers a completed generic SSE when semantic buffer is incomplete', () {
    expect(
      WebViewBridgeService.shouldUseLatestSseForSemanticAdmission(
        semanticBufferAvailable: true,
        semanticStreamComplete: false,
        latestStreamComplete: true,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldUseLatestSseForSemanticAdmission(
        semanticBufferAvailable: true,
        semanticStreamComplete: true,
        latestStreamComplete: true,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldUseLatestSseForSemanticAdmission(
        semanticBufferAvailable: false,
        semanticStreamComplete: false,
        latestStreamComplete: false,
      ),
      isTrue,
    );
  });

  test('reads latest generic ChatGPT SSE from the network probe payload', () {
    final payload = {
      'semantic_sse': '',
      'semantic_sse_at': 0,
      'latest_sse': 'data: {"p":"/message/content/parts/0","o":"append","v":"hello"}',
      'latest_sse_at': 12345,
    };

    expect(
      WebViewBridgeService.extractChatGPTLatestSseFromProbePayload(payload),
      payload['latest_sse'],
    );
    expect(
      WebViewBridgeService.extractChatGPTLatestSseAtFromProbePayload(payload),
      12345,
    );
  });

  test('extracts semantic JSON from completed generic SSE when semantic buffer is empty', () {
    final semantic = {
      'schema_version': '1',
      'language': 'fa',
      'confidence': 0.99,
      'intent_class': 'CHAT',
      'evidence': ['User asks for a recipe response'],
      'goal': 'Provide a chocolate cake recipe',
      'entities': <String, dynamic>{},
      'requirements': <dynamic>[],
      'constraints': <String, dynamic>{},
      'operations': <dynamic>[],
    };
    final latestSse = [
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': jsonEncode(semantic),
      }),
      'data: [DONE]',
    ].join('\n') + '\n';

    final result = WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
      {
        'semantic_sse': '',
        'semantic_sse_at': 0,
        'latest_sse': latestSse,
        'latest_sse_at': 123,
      },
      interactionKind: 'semantic_admission',
    );

    expect(result, isNotNull);
    expect(jsonDecode(result!), containsPair('intent_class', 'CHAT'));
    expect(jsonDecode(result), containsPair('operations', isEmpty));
  });

  test('reconstructs planning JSON across incremental ChatGPT delta snapshots', () {
    const fragments = [
      '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",',
      '"project_id":"project-1","workspace_id":"workspace-1",',
      '"project_intent":"Create Batch25Acceptance","mission_objective":"Create and verify files"}',
    ];

    final latestSse = fragments
        .map(
          (fragment) => 'data: ' +
              jsonEncode({
                'p': '/message/content/parts/0',
                'o': 'append',
                'v': fragment,
              }),
        )
        .join('\n') +
        '\ndata: [DONE]\n';

    final result = WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
      {
        'semantic_sse': '',
        'semantic_sse_at': 1,
        'latest_sse': latestSse,
        'latest_sse_at': 2,
      },
      interactionKind: 'planning',
    );

    expect(result, contains('"schema_version":"1"'));
    expect(result, contains('"project_id":"project-1"'));
    expect(result, contains('"project_intent":"Create Batch25Acceptance"'));
  });

  test('uses generic latest SSE for planning instead of semantic admission SSE', () {
    final semanticSse = [
      'data: ' + jsonEncode({
        'intent_class': 'PROJECT',
        'language': 'en',
        'confidence': 1.0,
        'goal': 'Create Batch25Acceptance',
        'operations': [],
      }),
      'data: [DONE]',
    ].join('\n');

    final planning = {
      'schema_version': '1',
      'plan_id': 'plan-1',
      'mission_id': 'mission-1',
      'project_id': 'project-1',
      'workspace_id': 'workspace-1',
      'project_intent': 'Create Batch25Acceptance',
      'mission_objective': 'Create and verify files',
      'architecture_intent': ['small project'],
      'phases': [],
      'batches': [],
      'tasks': [],
      'routing_requirements': [],
      'execution_constraints': [],
      'verification_intent': ['verify files'],
    };
    final latestSse = [
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': jsonEncode(planning),
      }),
      'data: [DONE]',
    ].join('\n');

    final payload = {
      'semantic_sse': semanticSse,
      'semantic_sse_at': 1,
      'latest_sse': latestSse,
      'latest_sse_at': 2,
    };

    expect(
      WebViewBridgeService.extractChatGPTNetworkResponseFromProbePayload(
        payload,
        interactionKind: 'planning',
      ),
      jsonEncode(planning),
    );
  });
  test('accepts planning string deltas before plan_id appears', () {
    const initial = '{"workspace_id":"workspace-1",';
    const routing = '"routing_requirements":[{"min_context_capacity":1000}],';
    const finalFields = '"schema_version":"1","plan_id":"plan-1"}';
    final sse = [
      'data: ' + jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': [initial],
            },
          },
        },
      }),
      'data: ' + jsonEncode(routing),
      'data: ' + jsonEncode(finalFields),
      'data: [DONE]',
    ].join('\n');

    expect(
      WebViewBridgeService.extractChatGPTResponseFromSse(sse),
      initial + routing + finalFields,
    );
  });

  test('rejects the canonical semantic schema template', () {
    const template = {
      'intent_class': 'PROJECT | TASK | CHAT | QUESTION | AMBIGUOUS',
      'language': 'language tag or unknown',
      'confidence': 0.0,
      'evidence': ['short factual evidence for the classification'],
      'goal': 'canonical goal or empty',
      'operations': [
        {'kind': 'canonical operation kind'},
      ],
    };

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(jsonEncode(template)),
      isNull,
    );
  });


  test('forwards complete invalid planning output for backend correction retry', () {
    expect(
      WebViewBridgeService.shouldForwardInvalidPlanningCandidateToBackend(
        'ChatGPT returned prose instead of the planning envelope',
        streamComplete: true,
        networkResponseAcceptable: false,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.shouldForwardInvalidPlanningCandidateToBackend(
        'partial response',
        streamComplete: false,
        networkResponseAcceptable: false,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldForwardInvalidPlanningCandidateToBackend(
        '{"schema_version":"1"}',
        streamComplete: true,
        networkResponseAcceptable: true,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.shouldForwardInvalidPlanningCandidateToBackend(
        '  ',
        streamComplete: true,
        networkResponseAcceptable: false,
      ),
      isFalse,
    );
  });

  test('accepts fresh semantic DOM fallback only after a new assistant message', () {
    const candidate =
        'MYAGENT_SEMANTIC_BEGIN_6549313844cc267cfecd\n'
        '{"intent_class":"TASK","language":"en","confidence":0.9,'
        '"goal":"create a file","operations":[{"kind":"create_file"}]}\n'
        'MYAGENT_SEMANTIC_END_6549313844cc267cfecd';

    expect(
      WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
        candidate,
        'create a file',
        'old assistant response',
        2,
        3,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
        candidate,
        'create a file',
        null,
        3,
        3,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
        candidate,
        'create a file',
        null,
        null,
        3,
      ),
      isFalse,
    );
  });

  test('rejects semantic DOM fallback that replays prompt or baseline response', () {
    const candidate =
        'MYAGENT_SEMANTIC_BEGIN_6549313844cc267cfecd\n'
        '{"intent_class":"TASK","language":"en","confidence":0.9,'
        '"goal":"create a file","operations":[{"kind":"create_file"}]}\n'
        'MYAGENT_SEMANTIC_END_6549313844cc267cfecd';

    expect(
      WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
        candidate,
        candidate,
        'old assistant response',
        2,
        3,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
        candidate,
        'create a file',
        candidate,
        2,
        3,
      ),
      isFalse,
    );
  });

  test('prefers a valid fresh DOM semantic candidate over invalid body delta', () {
    const candidate =
        'MYAGENT_SEMANTIC_BEGIN_6549313844cc267cfecd\n'
        '{"intent_class":"TASK","language":"en","confidence":0.9,'
        '"goal":"create a file","operations":[{"kind":"create_file"}]}\n'
        'MYAGENT_SEMANTIC_END_6549313844cc267cfecd';

    expect(
      WebViewBridgeService.selectFreshChatGPTSemanticFallbackCandidate(
        candidate,
        'not JSON',
        'create a file',
        null,
        2,
        3,
      ),
      candidate,
    );
    expect(
      WebViewBridgeService.selectFreshChatGPTSemanticFallbackCandidate(
        null,
        'not JSON',
        'create a file',
        null,
        2,
        3,
      ),
      isNull,
    );
  });

  test('extracts a planning envelope from escaped assistant JSON text', () {
    const escaped =
        r'{\"schema_version\":\"1\",\"plan_id\":\"plan-1\",'
        r'\"mission_id\":\"mission-1\",\"project_id\":\"project-1\",'
        r'\"workspace_id\":\"workspace-1\",'
        r'\"project_intent\":\"Create a small notes app\"}';

    expect(
      WebViewBridgeService.extractChatGPTPlanningJsonFromText(escaped),
      '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
      '"project_id":"project-1","workspace_id":"workspace-1",'
      '"project_intent":"Create a small notes app"}',
    );
  });

}

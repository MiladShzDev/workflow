import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('completed semantic stream with no admissible fallback fails before timeout', () {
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

  test('current-turn correlation ignores historical user messages', () {
    const expectedPrompt = 'Create the acceptance artifacts';
    final historicalUserEvent = {
      'message': {
        'author': {'role': 'user'},
        'content': {
          'content_type': 'text',
          'parts': ['A previous unrelated request'],
        },
      },
    };
    final currentUserEvent = {
      'message': {
        'author': {'role': 'user'},
        'content': {
          'content_type': 'text',
          'parts': ['  Create the ', 'acceptance artifacts  '],
        },
      },
    };
    final assistantEvent = {
      'message': {
        'author': {'role': 'assistant'},
        'content': {
          'content_type': 'text',
          'parts': [expectedPrompt],
        },
      },
    };

    expect(
      WebViewBridgeService.matchesExpectedChatGPTUserMessage(
        historicalUserEvent,
        expectedPrompt,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.matchesExpectedChatGPTUserMessage(
        currentUserEvent,
        expectedPrompt,
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.matchesExpectedChatGPTUserMessage(
        assistantEvent,
        expectedPrompt,
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.matchesExpectedChatGPTUserMessage(
        currentUserEvent,
        '   ',
      ),
      isFalse,
    );
  });

  test('incomplete stream or valid fresh fallback does not fail as missing payload', () {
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
        consecutiveMisses: 2,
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

  test('uses assistant message count rather than semantic candidate count for freshness', () {
    final snapshot = {
      'count': 0,
      'assistant_message_count': 3,
      'candidate_text': '',
    };

    expect(
      WebViewBridgeService.extractProviderSnapshotMessageCount(snapshot),
      3,
    );
    // An explicit zero assistant count must not fall back to the semantic
    // candidate count; that would make stale/empty DOM state look fresh.
    expect(
      WebViewBridgeService.extractProviderSnapshotMessageCount({
        'count': 3,
        'assistant_message_count': 0,
      }),
      0,
    );
  });

  test('supports legacy snapshots when assistant message count is absent', () {
    expect(
      WebViewBridgeService.extractProviderSnapshotMessageCount({'count': 2}),
      2,
    );
    expect(WebViewBridgeService.extractProviderSnapshotMessageCount(null), isNull);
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
    expect(diagnostics, isNot(contains('SECRET_PLAN_TEXT')));
  });

  test('semantic-admission capture diagnostics use the semantic extractor safely', () {
    final semantic = {
      'intent_class': 'TASK',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'SECRET_GOAL_TEXT',
      'operations': <dynamic>[],
    };
    final sse = 'data: ' + jsonEncode(semantic) + '\n\ndata: [DONE]\n';

    final diagnostics = WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"has_intent_class_key":true'));
    expect(diagnostics, contains('"has_operations_key":true'));
    expect(diagnostics, contains('"extractor_response_chars":${WebViewBridgeService.extractChatGPTJsonFromSse(sse)!.length}'));
    expect(diagnostics, isNot(contains('SECRET_GOAL_TEXT')));
  });

  test('semantic diagnostics report SSE structure without provider text', () {
    final sse = [
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': '{"intent_class":"TASK",',
      }),
      'data: ' + jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': '"operations":[]}',
      }),
      'data: [DONE]',
    ].join('\n');

    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"json_root_types":["object"]'));
    expect(diagnostics, contains('"patch_shapes"'));
    expect(diagnostics, contains('/message/content/parts/0'));
    expect(diagnostics, contains('"semantic_encoded_string_count":'));
    expect(diagnostics, isNot(contains('"intent_class":"TASK')));
  });

  test('semantic diagnostics expose nested decode depth without payload content', () {
    final semantic = {
      'intent_class': 'TASK',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'SECRET_NESTED_GOAL',
      'operations': <dynamic>[],
    };
    final multiplyEncoded = jsonEncode(jsonEncode(jsonEncode(semantic)));
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'patch',
        'v': [
          {
            'p': '',
            'o': 'add',
            'v': {
              'message': {
                'author': {'role': 'assistant'},
                'content': {
                  'content_type': 'text',
                  'parts': ['Proceeding.'],
                },
              },
            },
          },
          {
            'p': '/message/metadata/model_dil_v2/constants',
            'o': 'append',
            'v': {'payload': multiplyEncoded},
          },
        ],
      })}',
      'data: [DONE]',
    ].join('\n');

    final diagnostics = WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"semantic_string_probe_count":1'));
    expect(diagnostics, contains('"semantic_string_decode_max_layers":3'));
    expect(diagnostics, contains('"semantic_string_extractor_success_count":1'));
    expect(diagnostics, contains('"semantic_string_decoded_semantic_map_count":1'));
    expect(diagnostics, isNot(contains('SECRET_NESTED_GOAL')));
  });

  test('semantic constants diagnostics report value shape without payload content', () {
    const secret = 'PRIVATE_GOAL';
    final sse = 'data: ${jsonEncode({
      'p': '/message/metadata/model_dil_v2/constants',
      'o': 'append',
      'v': {'payload': '{"intent_class":"TASK","goal":"${secret}"}'},
    })}\ndata: [DONE]\n';

    final diagnostics = WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"semantic_constants_patch_count":1'));
    expect(diagnostics, contains('"semantic_constants_root_types":["object"]'));
    expect(diagnostics, contains('"semantic_constants_map_entry_count":1'));
    expect(diagnostics, contains('"semantic_constants_string_count":1'));
    expect(diagnostics, contains('"semantic_constants_intent_marker_string_count":1'));
    expect(diagnostics, contains('"semantic_constants_operations_marker_string_count":0'));
    expect(diagnostics, isNot(contains(secret)));
    expect(diagnostics, isNot(contains('PRIVATE_GOAL')));
  });

  test('semantic diagnostics classify undecodable semantic-looking strings safely', () {
    const undecodable = 'PREFIX_SECRET intent_class TASK operations SECRET_PAYLOAD';
    final sse = 'data: ${jsonEncode({
      'p': '/message/metadata/model_dil_v2/constants',
      'o': 'append',
      'v': {'payload': undecodable},
    })}\ndata: [DONE]\n';

    final diagnostics = WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"semantic_string_probe_count":1'));
    expect(diagnostics, contains('"semantic_string_failure_reasons":["json_decode_failed_at_outer_layer"]'));
    expect(diagnostics, isNot(contains('SECRET_PAYLOAD')));
    expect(diagnostics, isNot(contains(undecodable)));
  });

  test('semantic diagnostics scope markers to assistant-owned output', () {
    const contextText =
        'Context schema mentions intent_class and operations but is not output.';
    const assistantText = 'I will proceed with the request.';
    final sse = [
      'data: ' +
          jsonEncode({
            'p': '',
            'o': 'add',
            'v': {
              'message': {
                'author': {'role': 'system'},
                'content': {
                  'content_type': 'text',
                  'parts': [contextText],
                },
              },
            },
          }),
      'data: ' +
          jsonEncode({
            'p': '',
            'o': 'add',
            'v': {
              'message': {
                'author': {'role': 'assistant'},
                'content': {
                  'content_type': 'text',
                  'parts': [assistantText],
                },
              },
            },
          }),
      'data: [DONE]',
    ].join('\n');

    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"has_intent_class_key":true'));
    expect(diagnostics, contains('"has_operations_key":true'));
    expect(
      diagnostics,
      contains('"assistant_text_chars":${assistantText.length}'),
    );
    expect(
      diagnostics,
      contains('"assistant_text_has_intent_class_marker":false'),
    );
    expect(
      diagnostics,
      contains('"assistant_text_has_operations_marker":false'),
    );
    expect(diagnostics, contains('"assistant_metadata_chars":0'));
    expect(diagnostics, isNot(contains(contextText)));
    expect(diagnostics, isNot(contains(assistantText)));
  });

  test('bounds ChatGPT payloads crossing the WebKit bridge', () {
    expect(WebViewBridgeService.chatGPTNetworkPayloadLimit, 64 * 1024);
    expect(WebViewBridgeService.chatGPTNetworkPayloadChunkSize, 12 * 1024);
    expect(WebViewBridgeService.chatGPTSseCaptureByteLimit, 4 * 1024 * 1024);
    expect(WebViewBridgeService.chatGPTSseCaptureMinimumByteLimit, 1 * 1024 * 1024);
    expect(WebViewBridgeService.chatGPTSseCaptureMaximumByteLimit, 8 * 1024 * 1024);
    expect(
      WebViewBridgeService.chatGPTSseCaptureMinimumByteLimit,
      lessThanOrEqualTo(WebViewBridgeService.chatGPTSseCaptureByteLimit),
    );
    expect(
      WebViewBridgeService.chatGPTSseCaptureByteLimit,
      lessThanOrEqualTo(WebViewBridgeService.chatGPTSseCaptureMaximumByteLimit),
    );
    expect(WebViewBridgeService.chatGPTBodyTextPayloadLimit, 24 * 1024);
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

  test('detects terminal patches nested in patch values and message envelopes', () {
    final nestedPatch = 'data: ' + jsonEncode({
      'v': {
        'v': [
          {
            'p': '/message/status',
            'o': 'replace',
            'v': 'finished_successfully',
          },
        ],
      },
    });
    final nestedMessage = 'data: ' + jsonEncode({
      'message': {
        'status': 'finished_successfully',
      },
    });
    final nestedEndTurn = 'data: ' + jsonEncode({
      'message': {
        'v': [
          {
            'p': '/message/end_turn',
            'o': 'patch',
            'v': true,
          },
        ],
      },
    });

    expect(WebViewBridgeService.isChatGPTSseTerminal(nestedPatch), isTrue);
    expect(WebViewBridgeService.isChatGPTSseTerminal(nestedMessage), isTrue);
    expect(WebViewBridgeService.isChatGPTSseTerminal(nestedEndTurn), isTrue);
    expect(
      WebViewBridgeService.isChatGPTSseTerminal(
        'data: ' + jsonEncode({'message': {'status': 'in_progress'}}),
      ),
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

  test('reconstructs semantic JSON split across streamed string fragments', () {
    const fragments = [
      '{"intent_class":"PROJECT",',
      '"language":"en","confidence":0.99,',
      '"evidence":["user requested a project"],',
      '"goal":"Create Batch25Acceptance",',
      '"operations":[{"kind":"create_file"}]}',
    ];

    final events = <String>[
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': [fragments.first],
            },
          },
        },
      })}',
      ...fragments.skip(1).map(
        (fragment) => 'data: ${jsonEncode({
          'p': '/message/content/parts/0',
          'o': 'append',
          'v': fragment,
        })}',
      ),
      'data: [DONE]',
    ];
    final sse = events.join('\n');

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
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(
        WebViewBridgeService.extractChatGPTResponseFromSse(sse)!,
      ),
      isTrue,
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
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'text', 'parts': ['']},
          },
        },
      },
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

  test('accepts a request-scoped semantic network response as a complete admission payload', () {
    const semantic =
        '{"intent_class":"PROJECT","language":"en","confidence":1.0,'
        '"goal":"Create Batch25Acceptance","operations":[]}';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(semantic),
      isTrue,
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

  test('accepts a complete ChatGPT planning network payload', () {
    const planning =
        '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
        '"project_id":"project-1","workspace_id":"workspace-1",'
        '"project_intent":"Create Batch25Acceptance"}';

    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(planning),
      isTrue,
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

  test('semantic-admission diagnostics identify the actual NLU prompt without exposing it', () {
    const prompt =
        "You are MYAGENT's Natural Language Understanding layer.\\n"
        "Return ONLY valid JSON with intent_class and operations.\\n"
        "USER REQUEST:\\nSENSITIVE_TASK_SENTINEL";
    final sse = 'data: ' + jsonEncode({
      'p': '',
      'o': 'add',
      'v': {
        'message': {
          'author': {'role': 'user'},
          'content': {
            'content_type': 'text',
            'parts': [prompt],
          },
        },
      },
    });

    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningRawResponse(
      sse,
      interactionKind: 'semantic_admission',
    );

    expect(diagnostics, contains('CHATGPT SEMANTIC ADMISSION SSE DIAGNOSTICS'));
    expect(diagnostics, contains('"author_role":"user"'));
    expect(diagnostics, contains('"has_prompt_markers":true'));
    expect(diagnostics, isNot(contains('SENSITIVE_TASK_SENTINEL')));
    expect(diagnostics, isNot(contains('Natural Language Understanding layer')));
  });

  test('semantic-admission diagnostics do not mistake planning prompt markers for NLU prompt', () {
    const planningPrompt = 'MYAGENT generic Project planner required_shape mission_id project_intent';
    final sse = 'data: ' + jsonEncode({
      'p': '',
      'o': 'add',
      'v': {
        'message': {
          'author': {'role': 'user'},
          'content': {
            'content_type': 'text',
            'parts': [planningPrompt],
          },
        },
      },
    });

    final diagnostics = WebViewBridgeService.inspectChatGPTPlanningRawResponse(
      sse,
      interactionKind: 'semantic_admission',
    );

    expect(diagnostics, contains('"has_prompt_markers":false'));
    expect(diagnostics, isNot(contains(planningPrompt)));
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

  test('extracts semantic JSON nested in unicode-escaped provider strings', () {
    final semantic = {
      'intent_class': 'TASK',
      'language': 'en',
      'confidence': 0.99,
      'evidence': ['user requested file creation'],
      'goal': 'Create and verify files',
      'operations': <dynamic>[],
    };
    final unicodeEscaped = jsonEncode(semantic).replaceAll('"', r'\u0022');
    final sse = 'data: ' + jsonEncode(unicodeEscaped) + '\ndata: [DONE]\n';

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);

    expect(extracted, isNotNull);
    expect(jsonDecode(extracted!), equals(semantic));
  });

  test('scopes semantic SSE reconstruction to assistant text, not context envelopes', () {
    const semantic =
        '{"intent_class":"TASK","language":"en","confidence":1.0,'
        '"goal":"must come from assistant","operations":[]}';
    final events = [
      {
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'user'},
            'content': {'content_type': 'text', 'parts': [semantic]},
          },
        },
      },
      {
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'system'},
            'content': {'content_type': 'text', 'parts': [semantic]},
          },
        },
      },
      {
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'model_editable_context',
              'parts': [semantic],
            },
          },
        },
      },
    ];
    final contextOnlySse =
        events.map((event) => 'data: ${jsonEncode(event)}').join('\n');

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(contextOnlySse),
      isNull,
    );

    final assistantSse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'text', 'parts': ['{"intent_class":"TASK",']},
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/content/parts/0',
        'o': 'append',
        'v': '"language":"en","confidence":1.0,"goal":"assistant response","operations":[]}',
      })}',
      'data: [DONE]',
    ].join('\n');

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(assistantSse),
      '{"intent_class":"TASK","language":"en","confidence":1.0,'
      '"goal":"assistant response","operations":[]}',
    );
  });

  test('extracts assistant-owned model_dil_v2 semantic constants', () {
    const semantic =
        '{"intent_class":"TASK","language":"en","confidence":1.0,'
        '"goal":"create acceptance files","operations":[]}';
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'text', 'parts': ['Proceeding.']},
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': semantic,
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/fallbackMarkdown',
        'o': 'append',
        'v': 'Proceeding.',
      })}',
      'data: [DONE]',
    ].join('\n');

    expect(WebViewBridgeService.extractChatGPTJsonFromSse(sse), semantic);
  });

  test('extracts unicode-escaped semantic JSON from assistant-owned constants', () {
    final semantic = {
      'intent_class': 'TASK',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'create acceptance files',
      'operations': <dynamic>[],
    };
    final encoded = jsonEncode(semantic).replaceAll('"', r'\u0022');
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'text', 'parts': ['Proceeding.']},
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': {'payload': encoded},
      })}',
      'data: [DONE]',
    ].join('\n');

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);

    expect(extracted, isNotNull);
    expect(jsonDecode(extracted!), equals(semantic));
  });

  test('extracts nested semantic object from constants map', () {
    const semantic = {
      'intent_class': 'TASK',
      'language': 'en',
      'confidence': 1.0,
      'goal': 'create acceptance files',
      'operations': [],
    };
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'text', 'parts': ['Proceeding.']},
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': {'semantic_payload': semantic},
      })}',
      'data: [DONE]',
    ].join('\n');

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse(sse),
      jsonEncode(semantic),
    );
  });

  test('extracts multiply encoded constants from a batched assistant patch', () {
    final semantic = {
      'intent_class': 'TASK',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'create acceptance files',
      'operations': <dynamic>[],
    };
    // Mirror the production shape: one patch batch containing the assistant
    // message, a constants Map, and fallbackMarkdown. The semantic JSON is
    // wrapped in multiple JSON string-serialization layers.
    final encoded = jsonEncode(jsonEncode(jsonEncode(semantic)));
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'patch',
        'v': [
          {
            'p': '',
            'o': 'add',
            'v': {
              'message': {
                'author': {'role': 'assistant'},
                'content': {
                  'content_type': 'text',
                  'parts': ['Proceeding.'],
                },
              },
            },
          },
          {
            'p': '/message/metadata/model_dil_v2/constants',
            'o': 'append',
            'v': {'payload': encoded},
          },
          {
            'p': '/message/metadata/model_dil_v2/fallbackMarkdown',
            'o': 'append',
            'v': 'Proceeding.',
          },
        ],
      })}',
      'data: [DONE]',
    ].join('\n');

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);

    expect(extracted, isNotNull);
    expect(jsonDecode(extracted!), equals(semantic));
  });

  test('extracts deeply escaped semantic JSON from assistant-owned constants', () {
    final semantic = {
      'intent_class': 'TASK',
      'language': 'en',
      'confidence': 0.99,
      'goal': 'deep escape regression',
      'operations': <dynamic>[],
    };
    var encoded = jsonEncode(semantic);
    for (var i = 0; i < 6; i++) {
      encoded = jsonEncode(encoded);
    }
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'text', 'parts': ['Proceeding.']},
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': {'payload': encoded},
      })}',
      'data: [DONE]',
    ].join('\n');

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);

    expect(extracted, isNotNull);
    expect(jsonDecode(extracted!), equals(semantic));
  });

  test('locates semantic-looking SSE strings without exposing their content', () {
    const privateValue = 'PRIVATE_GOAL_TEXT';
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': ['Working.'],
            },
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': {'payload': '{"intent_class":"${privateValue}"}'},
      })}',
      'data: [DONE]',
    ].join('\n');

    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(diagnostics, contains('"semantic_string_locations":['));
    expect(diagnostics, contains('"event_index":2'));
    expect(diagnostics, contains('"scope":"constants"'));
    expect(diagnostics, contains('"has_intent_class_marker":true'));
    expect(diagnostics, contains('"has_operations_marker":false'));
    expect(diagnostics, isNot(contains(privateValue)));
  });

  test('rejects context semantic markers when completed assistant payload is incomplete', () {
    const privateContext = 'PRIVATE_CONTEXT_VALUE';
    const assistantText = '{"intent_class":"TASK","goal":"unfinished';
    const assistantConstants = '{"intent_class":"TASK"}';
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'user'},
            'content': {'content_type': 'text', 'parts': ['USER REQUEST: create a file']},
          },
        },
      })}',
      'data: ${jsonEncode({
        'context': {
          'nested': 'prefix {"intent_class":"TASK","operations":[broken ${privateContext}',
        },
      })}',
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {'content_type': 'text', 'parts': ['Working on it.']},
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '',
        'o': 'patch',
        'v': [
          {'p': '/message/content/parts/0', 'o': 'append', 'v': assistantText},
          {'p': '/message/metadata/model_dil_v2/constants', 'o': 'append', 'v': {'payload': assistantConstants}},
          {'p': '/message/metadata/model_dil_v2/fallbackMarkdown', 'o': 'append', 'v': 'Working on it.'},
        ],
      })}',
    ].join('\n');

    expect(WebViewBridgeService.extractChatGPTJsonFromSse(sse), isNull);

    final diagnostics = WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );
    expect(diagnostics, contains('"scope":"root"'));
    expect(diagnostics, contains('"assistant_text_active_before_event":false'));
    expect(diagnostics, contains('"scope":"assistant_text"'));
    expect(diagnostics, contains('"scope":"constants"'));
    expect(diagnostics, contains('"completed_stream_missing_assistant_semantic_payload":true'));
    expect(diagnostics, isNot(contains(privateContext)));
    expect(diagnostics, isNot(contains('Working on it.')));
  });

  test('reports completed assistant stream with no semantic markers', () {
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': ['Proceeding with the request.'],
            },
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '',
        'o': 'patch',
        'v': [
          {
            'p': '/message/content/parts/0',
            'o': 'append',
            'v': 'Proceeding with the request.',
          },
          {
            'p': '/message/metadata/model_dil_v2/constants',
            'o': 'append',
            'v': {'payload': 'fallback text only'},
          },
          {
            'p': '/message/metadata/model_dil_v2/fallbackMarkdown',
            'o': 'append',
            'v': 'Proceeding with the request.',
          },
        ],
      })}',
      'data: [DONE]',
    ].join('\n');

    expect(WebViewBridgeService.extractChatGPTJsonFromSse(sse), isNull);
    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );
    expect(
      diagnostics,
      contains('"assistant_owned_semantic_markers_present":false'),
    );
    expect(
      diagnostics,
      contains('"completed_stream_missing_assistant_semantic_payload":true'),
    );
    expect(diagnostics, isNot(contains('Proceeding with the request.')));
  });

  test('reconstructs semantic JSON split across assistant text and constants', () {
    const semantic =
        '{"intent_class":"TASK","language":"en","confidence":0.99,'
        '"goal":"Create acceptance artifacts","operations":[]}';
    const splitAt = 64;
    final textFragment = semantic.substring(0, splitAt);
    final metadataFragment = semantic.substring(splitAt);

    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': [textFragment],
            },
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': {'payload': metadataFragment},
      })}',
      'data: [DONE]',
    ].join('\n');

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);
    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );

    expect(extracted, isNotNull);
    expect(jsonDecode(extracted!), equals(jsonDecode(semantic)));
    expect(
      diagnostics,
      contains('"assistant_cross_channel_join_semantic_object_found":true'),
    );
    expect(
      diagnostics,
      isNot(contains('Create acceptance artifacts')),
    );
  });

  test('does not combine unrelated assistant channels into invalid JSON', () {
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': ['{"intent_class":"TASK","goal":"unfinished'],
            },
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': {'payload': '"operations":[]}'},
      })}',
      'data: [DONE]',
    ].join('\n');

    expect(WebViewBridgeService.extractChatGPTJsonFromSse(sse), isNull);
    final diagnostics =
        WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
      sse,
      interactionKind: 'semantic_admission',
      captureComplete: true,
    );
    expect(
      diagnostics,
      contains('"assistant_cross_channel_join_semantic_object_found":false'),
    );
  });

  test('does not admit model_dil_v2 constants from context-only messages', () {
    const semantic =
        '{"intent_class":"TASK","language":"en","confidence":1.0,'
        '"goal":"context decoy","operations":[]}';
    final sse = [
      'data: ${jsonEncode({
        'p': '',
        'o': 'add',
        'v': {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'model_editable_context',
              'parts': ['context'],
            },
          },
        },
      })}',
      'data: ${jsonEncode({
        'p': '/message/metadata/model_dil_v2/constants',
        'o': 'append',
        'v': semantic,
      })}',
      'data: [DONE]',
    ].join('\n');

    expect(WebViewBridgeService.extractChatGPTJsonFromSse(sse), isNull);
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

  test(
    'probe diagnostics expose SSE reader counters and completion metadata',
    () {
      final diagnostics =
          WebViewBridgeService.inspectChatGPTNetworkProbeDiagnostics([
        {
          'kind': 'fetch-response-meta',
          'method': 'POST',
          'status': 200,
          'url': 'https://chatgpt.com/backend-api/f/conversation?token=SECRET',
          'at': 12346,
          'response_meta': {
            'body_length': 7882,
            'capture_bytes': 7882,
            'capture_byte_limit': 4194304,
            'chunk_count': 3,
            'total_chunk_bytes': 7882,
            'last_chunk_bytes': 1024,
            'read_count': 4,
            'capture_stage': 'state-published',
            'capture_stop_reason': 'terminal-marker',
            'terminal_seen': true,
            'capture_complete': true,
            'semantic_state_length': 7882,
            'latest_state_length': 7882,
            'response_body': 'SECRET_RESPONSE_BODY',
          },
        },
      ]);

      expect(diagnostics, contains('fetch-response-meta'));
      expect(diagnostics, contains('"body_length":7882'));
      expect(diagnostics, contains('"capture_bytes":7882'));
      expect(diagnostics, contains('"chunk_count":3'));
      expect(diagnostics, contains('"total_chunk_bytes":7882'));
      expect(diagnostics, contains('"capture_stage":"state-published"'));
      expect(diagnostics, contains('"capture_stop_reason":"terminal-marker"'));
      expect(diagnostics, contains('"capture_complete":true'));
      expect(diagnostics, isNot(contains('SECRET')));
      expect(diagnostics, isNot(contains('SECRET_RESPONSE_BODY')));
    },
  );

  test(
    'probe diagnostics expose bounded capture failures without query or body data',
    () {
      final diagnostics =
          WebViewBridgeService.inspectChatGPTNetworkProbeDiagnostics([
        {
          'kind': 'fetch-capture-error',
          'method': 'GET',
          'status': null,
          'url':
              'https://chatgpt.com/backend-api/f/conversation?token=SECRET_QUERY#fragment',
          'at': 12345,
          'response_meta': {
            'capture_bytes': 7880,
            'capture_byte_limit': 4194304,
            'terminal_seen': true,
            'capture_complete': false,
            'error_name': 'TypeError',
            'response_body': 'SECRET_RESPONSE_BODY',
          },
        },
      ]);

      expect(diagnostics, contains('fetch-capture-error'));
      expect(diagnostics, contains('"capture_bytes":7880'));
      expect(diagnostics, contains('"terminal_seen":true'));
      expect(diagnostics, contains('"capture_complete":false'));
      expect(diagnostics, contains('"error_name":"TypeError"'));
      expect(
        diagnostics,
        contains('https://chatgpt.com/backend-api/f/conversation'),
      );
      expect(diagnostics, isNot(contains('SECRET_QUERY')));
      expect(diagnostics, isNot(contains('SECRET_RESPONSE_BODY')));
      expect(diagnostics, isNot(contains('#fragment')));
    },
  );
}

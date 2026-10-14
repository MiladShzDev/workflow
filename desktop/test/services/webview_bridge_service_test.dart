import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('page cancellation signal uses a JSON-safe request ID and bounded registry', () {
    const requestId = 'request-\\"-\\\\-id';
    final script = WebViewBridgeService.pageCancellationScriptForTest(requestId);
    expect(script, contains('const requestId = ${jsonEncode(requestId)};'));
    expect(script, contains('window.__myagentCancelledRequestIds'));
    expect(script, contains('while (ids.length > 256) ids.shift();'));
  });
  test('cancel before activation is consumed by send', () async {
    const requestId = 'pre-activation-cancel-test';
    expect(WebViewBridgeService.cancel(requestId), isTrue);
    final result = await WebViewBridgeService.send(
      'unregistered-provider',
      'prompt',
      requestId,
    );
    expect(result['reason'], 'cancelled');
    expect(WebViewBridgeService.isActive(requestId), isFalse);
    final next = await WebViewBridgeService.send(
      'unregistered-provider',
      'prompt',
      requestId,
    );
    expect(next['reason'], 'controller_not_found');
  });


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

  test(
    'semantic DOM fallback accepts only a fresh valid semantic graph',
    () {
      const candidate =
          '{"intent_class":"create_project","operations":[{"type":"create_file"}]}';

      expect(
        WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
          candidate,
          'Create the acceptance files',
          'previous response signature',
          4,
          6,
        ),
        isTrue,
      );
    },
  );

  test(
    'semantic fallback selects a fresh body delta when the DOM response is stale',
    () {
      const stale =
          '{"intent_class":"create_project","operations":[{"type":"create_file"}]}';
      const fresh =
          '{"intent_class":"create_project","operations":[{"type":"read_file"}]}';

      expect(
        WebViewBridgeService.selectFreshChatGPTSemanticFallbackCandidate(
          stale,
          fresh,
          'Create the acceptance files',
          stale,
          4,
          6,
        ),
        fresh,
      );
    },
  );

  test(
    'semantic fallback returns null when neither DOM nor body delta is fresh and valid',
    () {
      expect(
        WebViewBridgeService.selectFreshChatGPTSemanticFallbackCandidate(
          'old response',
          '{"goal":"create files"}',
          'Create the acceptance files',
          'old response',
          4,
          6,
        ),
        isNull,
      );
    },
  );

  test(
    'semantic DOM fallback rejects stale, unchanged, prompt, and invalid candidates',
    () {
      const candidate =
          '{"intent_class":"create_project","operations":[{"type":"create_file"}]}';

      expect(
        WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
          candidate,
          'Create the acceptance files',
          candidate,
          4,
          6,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
          candidate,
          'Create the acceptance files',
          null,
          4,
          6,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
          candidate,
          'Create the acceptance files',
          null,
          4,
          4,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
          'Create the acceptance files',
          'Create the acceptance files',
          'previous response signature',
          4,
          6,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
          '{"goal":"create files"}',
          'Create the acceptance files',
          'previous response signature',
          4,
          6,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isAcceptableFreshChatGPTSemanticFallback(
          candidate,
          'Create the acceptance files',
          null,
          null,
          6,
        ),
        isFalse,
      );
    },
  );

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


  test(
    'completed semantic SSE fails closed when schema markers exist only outside assistant output',
    () {
      // Mirrors the latest E2E's structural evidence without copying the
      // user's request or raw provider response into a committed fixture:
      // unrelated context contains both schema markers, while the completed
      // assistant text/constants do not contain a complete semantic graph.
      const privateSentinel = 'PRIVATE_SEMANTIC_FIXTURE_SENTINEL';
      final events = <Map<String, dynamic>>[
        {
          'context': {
            'serialized': '{"intent_class":"TASK","operations":[]}',
          },
        },
        {
          'message': {
            'author': {'role': 'assistant'},
            'content': {
              'content_type': 'text',
              'parts': ['{"intent_class":"TASK","goal":"$privateSentinel"'],
            },
          },
        },
        {
          'p': '',
          'o': 'patch',
          'v': [
            {
              'p': '/message/metadata/model_dil_v2/constants',
              'o': 'append',
              'v': {'fallback': '{"intent_class":"TASK"}'},
            },
          ],
        },
        {
          'p': '/message/status',
          'o': 'replace',
          'v': 'finished_successfully',
        },
      ];
      final sse = events
          .map((event) => 'data: ${jsonEncode(event)}')
          .join('\n\n');

      expect(WebViewBridgeService.extractChatGPTJsonFromSse(sse), isNull);
      final diagnostics =
          WebViewBridgeService.inspectChatGPTSseCaptureDiagnostics(
        sse,
        interactionKind: 'semantic_admission',
        captureComplete: true,
      );
      expect(
        diagnostics,
        contains('"completed_stream_missing_assistant_semantic_payload":true'),
      );
      expect(
        diagnostics,
        contains('"assistant_owned_semantic_markers_present":false'),
      );
      expect(diagnostics, isNot(contains(privateSentinel)));
    },
  );

}

import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test(
    'ChatGPT SSE capture limit exceeds the previous 256 KiB truncation',
    () {
      expect(
        WebViewBridgeService.chatGPTSseCaptureByteLimit,
        greaterThan(256 * 1024),
      );
    },
  );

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
    'semantic admission waits for a plausible candidate until stream completion',
    () {
      const candidate = '{"intent_class":"create_project","operations":[]}';
      expect(
        WebViewBridgeService.shouldAcceptSemanticNetworkCandidate(
          candidate,
          true,
          false,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.shouldAcceptSemanticNetworkCandidate(
          candidate,
          true,
          true,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.shouldAcceptSemanticNetworkCandidate(
          candidate,
          false,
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
    'semantic admission waits even when an incomplete candidate looks acceptable',
    () {
      expect(
        WebViewBridgeService.shouldWaitForIncompleteSemanticNetworkCandidate(
          '{"intent_class":"create_project","operations":[]}',
          false,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.shouldWaitForIncompleteSemanticNetworkCandidate(
          '{"intent_class":"create_project","operations":[]}',
          true,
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
    'execution SSE diagnostics report response shape without response text',
    () {
      const sse = 'data: {"o":"append","p":"/message/content/parts/0","v":"PRIVATE_BODY"}\n'
          'data: {"o":"replace","p":"/message/status","v":"finished_successfully"}\n';
      final diagnostics =
          WebViewBridgeService.inspectChatGPTResponseEventDiagnostics(sse);

      expect(diagnostics, contains('"extracted_chars":12'));
      expect(diagnostics, contains('"extracted_json_parseable":false'));
      expect(diagnostics, contains('"/message/content/parts/0"'));
      expect(diagnostics, contains('"value_length":12'));
      expect(diagnostics, isNot(contains('PRIVATE_BODY')));
    },
  );

  test(
    'ChatGPT completion marker is rejected as execution response content',
    () {
      expect(
        WebViewBridgeService.isTransientProviderState('Response complete'),
        isTrue,
      );
      expect(
        WebViewBridgeService.isAcceptableChatGPTNetworkResponse(
          'Response complete',
        ),
        isFalse,
      );
    },
  );

  test(
    'final SSE DONE frame completes a fully transferred capture',
    () {
      const terminalSse = 'data: {"message":{"author":{"role":"assistant"}}}\n\n'
          'data: [DONE]\n\n';
      const partialAfterDone =
          'data: [DONE]\n\ndata: {"unfinished":"later frame"}';
      expect(
        WebViewBridgeService.isChatGPTCapturedStreamComplete(
          terminalSse,
          captureComplete: false,
          transferComplete: true,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.isChatGPTCapturedStreamComplete(
          partialAfterDone,
          captureComplete: false,
          transferComplete: true,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isChatGPTCapturedStreamComplete(
          terminalSse,
          captureComplete: false,
          transferComplete: false,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isChatGPTCapturedStreamComplete(
          terminalSse,
          captureComplete: true,
          transferComplete: true,
        ),
        isTrue,
      );
    },
  );

  test(
    'execution response is not acceptable before the SSE stream completes',
    () {
      const partialArtifact = '# Workspace E2E Test\\n\\n- Verify task admission.';
      expect(
        WebViewBridgeService.isAcceptableChatGPTExecutionResponse(
          partialArtifact,
          false,
        ),
        isFalse,
      );
      expect(
        WebViewBridgeService.isAcceptableChatGPTExecutionResponse(
          partialArtifact,
          true,
        ),
        isTrue,
      );
    },
  );

  test(
    'invalid execution network candidate waits until stream completion',
    () {
      expect(
        WebViewBridgeService.shouldWaitForIncompleteExecutionNetworkResponse(
          'Response complete',
          false,
          false,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.shouldRejectInvalidExecutionNetworkResponse(
          'Response complete',
          false,
          true,
        ),
        isTrue,
      );
      expect(
        WebViewBridgeService.shouldRejectInvalidExecutionNetworkResponse(
          'A valid Markdown document',
          true,
          true,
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


  test('planning response extracts a single versioned JSON envelope from Markdown', () {
    const planningJson =
        '{"schema_version":"1","plan_id":"plan-1","mission_id":"mission-1",'
        '"project_id":"project-1","workspace_id":"workspace-1",'
        '"project_intent":"Create a generic project","tasks":[]}';
    final extracted = WebViewBridgeService.extractChatGPTPlanningJsonFromText(
      'Here is the plan:\n\n```json\n$planningJson\n```',
    );

    expect(extracted, isNotNull);
    expect(jsonDecode(extracted!), jsonDecode(planningJson));
    expect(
      WebViewBridgeService.isAcceptableChatGPTPlanningNetworkResponse(
        'Here is the plan:\n\n```json\n$planningJson\n```',
      ),
      isTrue,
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

}

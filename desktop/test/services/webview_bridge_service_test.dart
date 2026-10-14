import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test(
    'ChatGPT SSE capture limit accommodates the observed 133212-byte response',
    () {
      expect(
        WebViewBridgeService.chatGPTSseCaptureByteLimit,
        greaterThan(133212),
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

}

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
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

}

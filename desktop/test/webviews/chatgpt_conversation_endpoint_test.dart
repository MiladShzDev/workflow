import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('matches only the exact ChatGPT conversation response endpoint', () {
    expect(
      WebViewBridgeService.isChatGPTConversationResponseUrl(
        'https://chatgpt.com/backend-api/f/conversation',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isChatGPTConversationResponseUrl(
        'https://chatgpt.com/backend-api/f/conversation?model=test',
      ),
      isTrue,
    );
    expect(
      WebViewBridgeService.isChatGPTConversationResponseUrl(
        'https://chatgpt.com/backend-api/f/conversation/prepare',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isChatGPTConversationResponseUrl(
        'https://chatgpt.com/backend-api/f/conversation/other',
      ),
      isFalse,
    );
    expect(
      WebViewBridgeService.isChatGPTConversationResponseUrl('/backend-api/other'),
      isFalse,
    );
  });
}

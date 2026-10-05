import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('semantic admission does not emit execution completion', () {
    expect(
      WebViewBridgeService.emitsExecutionCompletion('semantic_admission'),
      isFalse,
    );
  });

  test('user-facing execution emits execution completion', () {
    expect(
      WebViewBridgeService.emitsExecutionCompletion('execution'),
      isTrue,
    );
  });

  test('stale provider response is rejected for a consecutive interaction', () {
    expect(
      WebViewBridgeService.isStaleResponse(
        'previous assistant response',
        'previous assistant response',
      ),
      isTrue,
    );
  });

  test('new provider response is not classified as stale', () {
    expect(
      WebViewBridgeService.isStaleResponse(
        'new assistant response',
        'previous assistant response',
      ),
      isFalse,
    );
  });

  test('Mistral Vibe uses an assistant-only response extractor', () {
    expect(
      WebViewBridgeService.usesMistralResponseExtractor('mistral-le-chat'),
      isTrue,
    );
    expect(
      WebViewBridgeService.usesMistralResponseExtractor('chatgpt'),
      isFalse,
    );
  });
}

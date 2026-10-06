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
  test('body delta extracts only newly appended provider content', () {
    expect(
      WebViewBridgeService.extractBodyDelta(
        'existing conversation\n\nhello',
        'existing conversation',
      ),
      'hello',
    );
  });

  test('body delta rejects unchanged page text', () {
    expect(
      WebViewBridgeService.extractBodyDelta(
        'existing conversation',
        'existing conversation',
      ),
      isNull,
    );
  });

  test('body delta extracts response after a relocated baseline', () {
    expect(
      WebViewBridgeService.extractBodyDelta(
        'dynamic prefix\\n\\nexisting conversation\\n\\nNEW RESPONSE',
        'existing conversation',
      ),
      'NEW RESPONSE',
    );
  });

  test('body delta rejects a non-appended page rewrite', () {
    expect(
      WebViewBridgeService.extractBodyDelta(
        'new page state',
        'existing conversation',
      ),
      isNull,
    );
  });

}

import 'package:flutter_test/flutter_test.dart';

import 'package:workflow/services/webview_bridge_service.dart';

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
}

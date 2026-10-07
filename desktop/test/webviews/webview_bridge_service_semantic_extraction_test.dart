import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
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
}

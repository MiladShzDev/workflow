import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('only execution interactions emit execution completion', () {
    expect(WebViewBridgeService.emitsExecutionCompletion('execution'), isTrue);
    expect(WebViewBridgeService.emitsExecutionCompletion('planning'), isFalse);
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

  test('ChatGPT semantic JSON extractor accepts rendered response text', () {
    const rendered = '''
Latest response
{
  "language": "en",
  "confidence": 1.0,
  "intent_class": "PROJECT",
  "operations": [
    {
      "kind": "create_file",
      "parameters": {
        "path": "Batch25Acceptance/README.md",
        "content": "Batch 25.7 acceptance artifact."
      }
    }
  ]
}
Response complete
''';

    final extracted =
        WebViewBridgeService.extractChatGPTJsonFromText(rendered);

    expect(extracted, isNotNull);
    expect(extracted, contains('"intent_class": "PROJECT"'));
    expect(extracted, contains('"operations"'));
  });


  test('ChatGPT semantic JSON extractor rejects the provider schema template', () {
    const template = '''
{
  "language": "language tag or unknown",
  "confidence": 0.0,
  "intent_class": "PROJECT | TASK | CHAT | QUESTION | AMBIGUOUS",
  "evidence": ["short factual evidence for the classification"],
  "goal": "canonical goal or empty",
  "entities": {},
  "requirements": [],
  "constraints": {},
  "operations": [
    {
      "kind": "canonical operation kind",
      "parameters": {},
      "constraints": {},
      "depends_on": []
    }
  ]
}
''';

    expect(
      WebViewBridgeService.extractChatGPTJsonFromSse('data: $template\\n'),
      isNull,
    );
  });

  test('ChatGPT SSE extractor skips the schema template and accepts a later semantic object', () {
    const sse = '''
data: {"language":"language tag or unknown","confidence":0.0,"intent_class":"PROJECT | TASK | CHAT | QUESTION | AMBIGUOUS","evidence":["short factual evidence for the classification"],"goal":"canonical goal or empty","entities":{},"requirements":[],"constraints":{},"depends_on":[],"operations":[{"kind":"canonical operation kind","parameters":{},"constraints":{}}]}

data: {"language":"en","confidence":0.99,"intent_class":"PROJECT","evidence":["create Batch25Acceptance"],"goal":"create project","entities":{"project_name":"Batch25Acceptance"},"requirements":[],"constraints":{},"operations":[{"kind":"create_project","parameters":{"name":"Batch25Acceptance"},"constraints":{},"depends_on":[]}]}
''';

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);

    expect(extracted, isNotNull);
    expect(extracted, contains('"intent_class":"PROJECT"'));
    expect(extracted, contains('Batch25Acceptance'));
  });

  test('ChatGPT network semantic response is terminal when concrete', () {
    const response = '''
MYAGENT_SEMANTIC_BEGIN_aabbccddeeff00112233
{
  "language": "en",
  "confidence": 1.0,
  "intent_class": "PROJECT",
  "evidence": ["create Batch25Acceptance"],
  "goal": "create project",
  "entities": {"project_name": "Batch25Acceptance"},
  "requirements": [],
  "constraints": {},
  "operations": [{"kind": "create_project"}]
}
MYAGENT_SEMANTIC_END_aabbccddeeff00112233
''';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(response),
      isTrue,
    );
  });

  test('ChatGPT network semantic response is not terminal for the schema template', () {
    const response = '''
{
  "language": "language tag or unknown",
  "confidence": 0.0,
  "intent_class": "PROJECT | TASK | CHAT | QUESTION | AMBIGUOUS",
  "evidence": ["short factual evidence for the classification"],
  "goal": "canonical goal or empty",
  "entities": {},
  "requirements": [],
  "constraints": {},
  "operations": [{"kind": "canonical operation kind"}]
}
''';

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(response),
      isFalse,
    );
  });

  test('ChatGPT network semantic response is not terminal for prompt echo', () {
    const response =
        "You are MYAGENT's Natural Language Understanding layer. Return only valid JSON with this exact top-level shape.";

    expect(
      WebViewBridgeService.isAcceptableChatGPTNetworkSemanticResponse(response),
      isFalse,
    );
  });

  test('ChatGPT SSE extractor accepts semantic JSON inside event payload', () {
    const sse = r'''
event: message
data: {"message":{"content":"{\"language\":\"en\",\"confidence\":1.0,"}}
data: {"message":{"content":"\"intent_class\":\"PROJECT\",\"operations\":[{\"kind\":\"create_file\"}]}"}}
data: [DONE]
''';

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);

    expect(extracted, isNotNull);
    expect(extracted, contains('"intent_class":"PROJECT"'));
    expect(extracted, contains('"operations"'));
  });

  test('ChatGPT SSE extractor handles a semantic object delivered as a JSON value', () {
    const sse = '''
data: {"language":"en","confidence":1.0,"intent_class":"PROJECT","operations":[]}
''';

    final extracted = WebViewBridgeService.extractChatGPTJsonFromSse(sse);

    expect(extracted, '{"language":"en","confidence":1.0,"intent_class":"PROJECT","operations":[]}');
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
        'dynamic prefix\n\nexisting conversation\n\nNEW RESPONSE',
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

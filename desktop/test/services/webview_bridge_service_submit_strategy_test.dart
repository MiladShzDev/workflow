import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('submit resolver is provider-neutral and ordered by generic strategy', () {
    final script = WebViewBridgeService.submitStrategyScriptForTesting(
      'probe',
      'request-123',
    );

    final nativeSubmit = script.indexOf('button[type=submit]');
    final attributeDiscovery = script.indexOf('const attributeText =');
    final semanticControl = script.indexOf('semantic-send-control');
    final enabledAfterInput = script.indexOf('enabled-after-input');
    final formSubmit = script.indexOf('form-submit');
    final enterKey = script.indexOf(
      'new KeyboardEvent("keydown"',
    );

    expect(nativeSubmit, greaterThanOrEqualTo(0));
    expect(attributeDiscovery, greaterThanOrEqualTo(0));
    expect(nativeSubmit, greaterThan(attributeDiscovery));
    expect(semanticControl, greaterThan(nativeSubmit));
    expect(enabledAfterInput, greaterThan(semanticControl));
    expect(formSubmit, greaterThan(enabledAfterInput));
    expect(enterKey, greaterThan(formSubmit));
    expect(script, contains('sessionStorage.setItem'));
    expect(script, contains('__myagentSubmitResults'));
    expect(script, contains('__myagentResponseBaseline_'));
    expect(script, contains('requestId'));
    expect(script, contains('dispatchStrategy'));
    expect(script, contains('record(strategy, null, confidence)'));
    expect(script, contains('const isVisible = (element) =>'));
    expect(script, contains('no_safe_submit_action'));
    expect(script, isNot(contains('near-input-control')));
    expect(script, isNot(contains('claude')));
    expect(script, isNot(contains('openai')));
    expect(script, isNot(contains('chatgpt')));
  });

  test('submit resolver returns NO_INPUT before attempting a strategy', () {
    final script = WebViewBridgeService.submitStrategyScriptForTesting(
      'probe',
      'request-456',
    );

    final noInput = script.indexOf('if (!input) return "NO_INPUT";');
    final strategy = script.indexOf(
      'dispatchStrategy(\n        "button[type=submit]"',
    );

    expect(noInput, greaterThanOrEqualTo(0));
    expect(strategy, greaterThan(noInput));
    expect(
      script.indexOf('record(strategy, null)'),
      lessThan(script.indexOf('action();')),
    );
  });

  test('Claude response observation targets assistant message content', () {
    final script = WebViewBridgeService.claudeResponseScriptForTesting();

    expect(script, contains('.font-claude-response'));
    expect(script, contains('[data-testid="ai-message"]'));
    expect(script, contains('[data-testid="assistant-message"]'));
    expect(script, contains('[data-testid="message-assistant"]'));
    expect(script, contains('.assistant-message'));
    expect(
      script,
      contains(
        '.standard-markdown,.progressive-markdown,.markdown,.prose',
      ),
    );
    expect(script, contains('getBoundingClientRect'));
    expect(script, contains('CLAUDE RESPONSE FOUND'));
  });
}

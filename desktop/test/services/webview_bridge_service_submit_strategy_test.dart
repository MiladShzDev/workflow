import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('submit resolver is provider-neutral and ordered by generic strategy', () {
    final script = WebViewBridgeService.submitStrategyScriptForTesting(
      'probe',
      'request-123',
    );

    final nativeSubmit = script.indexOf('button[type="submit"]');
    final accessibleControl = script.indexOf('aria-label');
    final nearInput = script.indexOf('near-input-control');
    final enterKey = script.indexOf(
      'new KeyboardEvent("keydown"',
    );

    expect(nativeSubmit, greaterThanOrEqualTo(0));
    expect(accessibleControl, greaterThan(nativeSubmit));
    expect(nearInput, greaterThan(accessibleControl));
    expect(enterKey, greaterThan(nearInput));
    expect(script, contains('sessionStorage.setItem'));
    expect(script, contains('__myagentSubmitResults'));
    expect(script, contains('__myagentResponseBaseline_'));
    expect(script, contains('requestId'));
    expect(script, contains('dispatchStrategy'));
    expect(script, contains('record(strategy, null, confidence)'));
    expect(script, contains('const isVisible = (element) =>'));
    expect(script, contains('no_safe_submit_action'));
    expect(script, contains('enabled-after-input'));
    expect(script, contains('semantic-send-control'));
    expect(script, contains('form-submit'));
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
    final strategy = script.indexOf('dispatchStrategy(\n          "button[type=submit]"');

    expect(noInput, greaterThanOrEqualTo(0));
    expect(strategy, greaterThan(noInput));
    expect(
      script.indexOf('record(strategy, null)'),
      lessThan(script.indexOf('action();')),
    );
  });
}

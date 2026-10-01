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
    final enterKey = script.indexOf(
      'new KeyboardEvent("keydown"',
    );

    expect(nativeSubmit, greaterThanOrEqualTo(0));
    expect(accessibleControl, greaterThan(nativeSubmit));
    expect(enterKey, greaterThan(accessibleControl));
    expect(script, contains('__myagentSubmitResults'));
    expect(script, contains('requestId'));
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
    final strategy = script.indexOf('record("button[type=submit]"');

    expect(noInput, greaterThanOrEqualTo(0));
    expect(strategy, greaterThan(noInput));
  });
}

import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('submit resolver is provider-neutral and ordered by generic strategy', () {
    final script = WebViewBridgeService.submitStrategyScriptForTesting(
      'probe',
      'request-123',
    );

    final genericFallback = script.indexOf('const formSubmitControls =');
    expect(genericFallback, greaterThanOrEqualTo(0));

    final nativeSubmit = script.indexOf(
      'button[type=submit]',
      genericFallback,
    );
    final attributeDiscovery = script.indexOf(
      'const attributeText =',
    );
    final discoveredControl = script.indexOf(
      'discovered-submit-control',
      nativeSubmit,
    );
    final enabledAfterInput = script.indexOf(
      'enabled-after-input',
      discoveredControl,
    );
    final formSubmit = script.indexOf(
      'form-submit',
      enabledAfterInput,
    );
    final enterKey = script.indexOf(
      'new KeyboardEvent("keydown"',
      formSubmit,
    );

    expect(nativeSubmit, greaterThanOrEqualTo(0));
    expect(attributeDiscovery, greaterThanOrEqualTo(0));
    expect(nativeSubmit, greaterThan(attributeDiscovery));
    expect(discoveredControl, greaterThan(nativeSubmit));
    expect(enabledAfterInput, greaterThan(discoveredControl));
    expect(formSubmit, greaterThan(enabledAfterInput));
    expect(enterKey, greaterThan(formSubmit));
    expect(script, contains('sessionStorage.setItem'));
    expect(script, contains('__myagentSubmitResults'));
    expect(script, contains('__myagentResponseBaseline_'));
    expect(script, contains('requestId'));
    expect(script, contains('dispatchStrategy'));
    expect(script, contains('record(strategy, null, confidence)'));
    expect(script, contains('const submitDiagnostics = []'));
    expect(script, contains('addDiagnostic("candidate-rejected"'));
    expect(script, contains('score >= 60 ? "candidate-eligible" : "candidate-rejected"'));
    expect(script, contains('return 35;'));
    expect(script, contains("[contenteditable]:not([contenteditable=\"false\"])"));
    expect(
      script,
      contains("'textarea,input,[contenteditable]:not([contenteditable=\"false\"]),button,[role=\"button\"],nav,header,footer'"),
    );
    expect(script, contains('discovered-submit-summary'));
    expect(script, contains('enabled-after-input-summary'));
    expect(script, contains('diagnostics: submitDiagnostics'));
    expect(script, contains('const isVisible = (element) =>'));
    expect(script, contains('const semanticScore = (element) =>'));
    expect(script, contains('const transitionedToEnabled = before'));
    expect(script, contains('hasActionableShape'));
    expect(script, contains('score >= 60'));
    expect(script, isNot(contains('semantic-send-control')));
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

  test('configured response observation contract is provider-neutral', () {
    const configuration = <String, dynamic>{
      'version': 1,
      'input_selectors': ['textarea[data-composer]'],
      'submit_selectors': ['button[data-send]'],
      'submit_action': 'click',
      'response_selectors': ['article[data-response]'],
      'response_mode': 'last_visible_text',
    };

    final script = WebViewBridgeService.responseObservationScriptForTesting(
      configuration,
    );

    expect(script, contains('article[data-response]'));
    expect(script, contains('last_visible_text'));
    expect(script, isNot(contains('claude.ai')));
    expect(script, isNot(contains('chatgpt.com')));
    expect(script, isNot(contains('openai')));
  });

  test('response observation extracts a new response appended to the baseline', () {
    const baseline = 'welcome composer page';
    const candidate = 'welcome composer page {"capabilities":["text"]}';

    expect(
      WebViewBridgeService.baselineDeltaForTesting(candidate, baseline),
      '{"capabilities":["text"]}',
    );
    expect(
      WebViewBridgeService.baselineEchoForTesting(candidate, baseline),
      isFalse,
    );
  });

  test('response observation rejects a stable baseline page without a delta', () {
    const baseline = 'welcome composer page';
    const candidate = 'welcome composer page';

    expect(
      WebViewBridgeService.baselineDeltaForTesting(candidate, baseline),
      isNull,
    );
    expect(
      WebViewBridgeService.baselineEchoForTesting(candidate, baseline),
      isTrue,
    );
  });

  test('response observation detects a large near-baseline page echo', () {
    final baseline = 'x' * 4096;
    final candidate =
        '${baseline.substring(0, 4000)}y${baseline.substring(4001)}';

    expect(
      WebViewBridgeService.baselineEchoForTesting(candidate, baseline),
      isTrue,
    );
  });
}

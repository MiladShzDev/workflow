import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/web_interaction_discovery_service.dart';

void main() {
  test('calibration script observes user input, submit action and response mutations', () {
    final script =
        WebInteractionDiscoveryService.startScriptForTesting('north-star');

    expect(script, contains('waiting_for_user'));
    expect(script, contains("document.addEventListener(\"input\""));
    expect(script, contains("document.addEventListener(\"click\""));
    expect(script, contains("document.addEventListener(\"keydown\""));
    expect(script, contains('new MutationObserver(onMutation)'));
    expect(script, contains('user_action_observed'));
    expect(script, contains('response_transition_observed'));
    expect(script, contains('submitAction'));
    expect(script, contains('input_selectors'));
    expect(script, contains('submit_selectors'));
    expect(script, contains('response_selectors'));
    expect(script, contains('version: 2'));
    expect(script, isNot(contains('claude')));
    expect(script, isNot(contains('chatgpt')));
    expect(script, isNot(contains('openai')));
  });

  test('calibration state key is deterministic per provider session', () {
    final first =
        WebInteractionDiscoveryService.startScriptForTesting('north-star');
    final second =
        WebInteractionDiscoveryService.startScriptForTesting('north-star');

    expect(first, contains('__myagentWebInteractionCalibration_'));
    expect(second, contains('__myagentWebInteractionCalibration_'));
    expect(
      first.substring(
        first.indexOf('__myagentWebInteractionCalibration_'),
        first.indexOf('__myagentWebInteractionCalibration_') + 40,
      ),
      second.substring(
        second.indexOf('__myagentWebInteractionCalibration_'),
        second.indexOf('__myagentWebInteractionCalibration_') + 40,
      ),
    );
  });

  test('read script is passive and returns calibration profile state', () {
    final script =
        WebInteractionDiscoveryService.readScriptForTesting('north-star');

    expect(script, contains('complete'));
    expect(script, contains('profile'));
    expect(script, contains('submit_action'));
    expect(script, contains('response'));
    expect(script, isNot(contains('dispatchStrategy')));
  });
}

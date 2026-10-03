import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('machine-readable JSON response drops a trailing boundary underscore', () {
    const response =
        '{"capabilities":["text-generation"],"modality":"text","context_capacity":1000}_';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      '{"capabilities":["text-generation"],"modality":"text","context_capacity":1000}',
    );
  });

  test('valid JSON response is preserved unchanged', () {
    const response =
        '{"capabilities":["text-generation"],"modality":"text"}';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      response,
    );
  });

  test('ordinary human response ending in underscore is preserved', () {
    const response = 'hello_';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      response,
    );
  });

  test('non-JSON response ending in underscore is preserved', () {
    const response = 'status: ready_';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      response,
    );
  });

  test('stale response contained in the pre-submit page baseline is rejected', () {
    expect(
      WebViewBridgeService.invalidResponseCandidateForTesting(
        'You said: Say hello',
        prompt: 'Capability discovery probe',
        baselineText: 'Previous conversation: You said: Say hello',
      ),
      isTrue,
    );
  });

  test('provider interaction metadata is stored by arbitrary provider id', () {
    const configuration = <String, dynamic>{
      'web_interaction': <String, dynamic>{
        'version': 2,
        'discovery': 'behavioral',
        'input_selectors': ['textarea[data-composer]'],
        'submit_selectors': ['button[data-send]'],
        'submit_action': 'click',
        'response_selectors': ['article[data-response]'],
        'response_mode': 'last_visible_text',
        'confidence': 1.0,
        'evidence': <String, dynamic>{
          'user_action_observed': true,
          'response_transition_observed': true,
        },
      },
    };

    WebViewBridgeService.registerProviderMetadata(
      'north-star',
      configuration,
    );

    expect(
      WebViewBridgeService.providerConfigurationForTesting('north-star'),
      configuration,
    );

    WebViewBridgeService.unregister('north-star');
    expect(
      WebViewBridgeService.providerConfigurationForTesting('north-star'),
      isNull,
    );
  });

  test('legacy behavioral interaction profile remains calibrated', () {
    const configuration = <String, dynamic>{
      'web_interaction': <String, dynamic>{
        'version': 2,
        'discovery': 'behavioral',
        'input_selectors': ['[data-composer-id="editor"]'],
        'submit_selectors': ['button[data-action="send"]'],
        'submit_action': 'click',
        'response_selectors': ['[data-message-role="assistant"]'],
        'response_mode': 'last_visible_text',
        'confidence': 1.0,
        'evidence': <String, dynamic>{
          'user_action_observed': true,
          'response_transition_observed': true,
        },
      },
    };

    WebViewBridgeService.registerProviderMetadata(
      'calibrated-provider',
      configuration,
    );

    expect(
      WebViewBridgeService.isInteractionCalibrated('calibrated-provider'),
      isTrue,
    );

    WebViewBridgeService.unregister('calibrated-provider');
  });

  test('extractor-native behavioral interaction profile is calibrated', () {
    const configuration = <String, dynamic>{
      'web_interaction': <String, dynamic>{
        'version': 2,
        'discovery': 'extractor_behavioral',
        'input_selectors': ['textarea[data-composer]'],
        'submit_selectors': ['button[data-send]'],
        'submit_action': 'click',
        'response_selectors': ['article[role="log"]'],
        'response_mode': 'last_visible_text',
        'confidence': 0.9,
        'evidence': <String, dynamic>{
          'user_action_observed': true,
          'response_transition_observed': true,
          'extractor_snapshot': true,
        },
      },
    };

    WebViewBridgeService.registerProviderMetadata(
      'extractor-provider',
      configuration,
    );

    expect(
      WebViewBridgeService.isInteractionCalibrated('extractor-provider'),
      isTrue,
    );

    WebViewBridgeService.unregister('extractor-provider');
  });

  test('submit script contains only declarative interaction selectors for configured provider', () {
    const configuration = <String, dynamic>{
      'version': 2,
      'discovery': 'behavioral',
      'input_selectors': ['[data-composer-id="editor"]'],
      'submit_selectors': ['button[data-action="send"]'],
      'submit_action': 'click',
      'response_selectors': ['[data-message-role="assistant"]'],
      'response_mode': 'last_visible_text',
      'confidence': 1.0,
      'evidence': <String, dynamic>{
        'user_action_observed': true,
        'response_transition_observed': true,
      },
    };

    final script = WebViewBridgeService.submitStrategyScriptForTesting(
      'hello',
      'request-1',
      webInteractionConfiguration: configuration,
    );

    final encodedConfiguration = jsonEncode(configuration);
    expect(
      script,
      contains('const interaction = $encodedConfiguration;'),
    );
    expect(script, isNot(contains('claude.ai')));
    expect(script, isNot(contains('chatgpt.com')));
  });
}

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/webviews/ai_webview.dart';

void main() {
  group('AIWebViewDiagnostics Copilot auth tracing', () {
    test('enables diagnostics only for Copilot', () {
      expect(AIWebViewDiagnostics.enabledFor('copilot'), isTrue);
      expect(AIWebViewDiagnostics.enabledFor('Copilot'), isTrue);
      expect(AIWebViewDiagnostics.enabledFor('chatgpt'), isFalse);
      expect(AIWebViewDiagnostics.enabledFor('gemini'), isFalse);
    });

    test('sanitizes Copilot auth redirect query and fragment', () {
      const url =
          'https://login.microsoftonline.com/common/oauth2/v2.0/authorize'
          '?client_id=secret-client'
          '&redirect_uri=https%3A%2F%2Fcopilot.microsoft.com'
          '&code=secret-code'
          '&state=secret-state'
          '#id_token=secret-token';

      expect(
        AIWebViewDiagnostics.sanitizeUrl(url),
        'https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
      );
    });

    test('keeps Copilot login host and path visible for redirect diagnosis', () {
      expect(
        AIWebViewDiagnostics.sanitizeUrl(
          'https://login.live.com/oauth20_authorize.srf?code=abc',
        ),
        'https://login.live.com/oauth20_authorize.srf',
      );
      expect(
        AIWebViewDiagnostics.sanitizeUrl(
          'https://copilot.microsoft.com/',
        ),
        'https://copilot.microsoft.com/',
      );
    });

    test('never emits a raw query or fragment in sanitized output', () {
      const sensitiveUrl =
          'https://login.microsoftonline.com/common?'
          'code=authorization-code&state=csrf-state#access_token=token';

      final sanitized = AIWebViewDiagnostics.sanitizeUrl(sensitiveUrl);

      expect(sanitized, isNot(contains('authorization-code')));
      expect(sanitized, isNot(contains('csrf-state')));
      expect(sanitized, isNot(contains('access_token')));
      expect(sanitized, isNot(contains('?')));
      expect(sanitized, isNot(contains('#')));
    });
  });
}

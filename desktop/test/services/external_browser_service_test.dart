import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/external_browser_service.dart';

void main() {
  group('ExternalBrowserService', () {
    test('accepts http and https provider URLs', () {
      expect(
        ExternalBrowserService.isSupportedUrl('https://copilot.microsoft.com/'),
        isTrue,
      );
      expect(
        ExternalBrowserService.isSupportedUrl('http://127.0.0.1:8765/'),
        isTrue,
      );
    });

    test('rejects non-web or malformed URLs', () {
      expect(ExternalBrowserService.isSupportedUrl('javascript:alert(1)'), isFalse);
      expect(ExternalBrowserService.isSupportedUrl('file:///tmp/test'), isFalse);
      expect(ExternalBrowserService.isSupportedUrl('not-a-url'), isFalse);
      expect(ExternalBrowserService.isSupportedUrl('https:///missing-host'), isFalse);
    });
  });
}

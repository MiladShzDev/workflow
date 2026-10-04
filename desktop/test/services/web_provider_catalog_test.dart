import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/web_provider_catalog.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('loads the bundled web provider catalog', () async {
    final entries = await WebProviderCatalog.load();

    expect(entries, hasLength(16));
    expect(entries.map((entry) => entry.id), contains('chatgpt'));
    expect(entries.first.uri.scheme, 'https');
    expect(entries.first.capabilities, ['text-generation']);
  });

  test('rejects non-HTTPS catalog entries', () {
    expect(
      () => WebProviderCatalogEntry.fromJson({
        'id': 'invalid',
        'display_name': 'Invalid',
        'url': 'http://example.com/',
        'provider_type': 'web',
        'capability_profile': {
          'source': 'bundled',
          'version': 1,
          'capabilities': ['text-generation'],
        },
      }),
      throwsA(isA<FormatException>()),
    );
  });
}

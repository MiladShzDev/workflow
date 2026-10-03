import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/web_provider_catalog.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  Map<String, dynamic> validEntry({
    List<dynamic> capabilities = const ['text-generation'],
    List<dynamic>? profileCapabilities,
  }) {
    return {
      'id': 'test-provider',
      'display_name': 'Test Provider',
      'url': 'https://example.com/',
      'provider_type': 'web',
      'capabilities': capabilities,
      'capability_profile': {
        'source': 'bundled',
        'version': 2,
        'capabilities': profileCapabilities ?? capabilities,
      },
    };
  }

  test('loads the bundled web provider catalog', () async {
    final entries = await WebProviderCatalog.load();

    expect(entries, hasLength(16));
    expect(entries.map((entry) => entry.id), contains('chatgpt'));
    expect(entries.first.uri.scheme, 'https');
    expect(entries.first.capabilities, containsAll([
      'text-generation',
      'reasoning',
      'web-browsing',
      'image-generation',
      'file-analysis',
    ]));
  });

  test('rejects non-HTTPS catalog entries', () {
    final entry = validEntry()..['url'] = 'http://example.com/';

    expect(
      () => WebProviderCatalogEntry.fromJson(entry),
      throwsA(isA<FormatException>()),
    );
  });

  test('rejects catalog capabilities that differ from the profile', () {
    expect(
      () => WebProviderCatalogEntry.fromJson(
        validEntry(profileCapabilities: const ['research']),
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('rejects malformed capability values instead of silently dropping them', () {
    expect(
      () => WebProviderCatalogEntry.fromJson(
        validEntry(capabilities: const ['text-generation', 42]),
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('rejects duplicate capability values', () {
    expect(
      () => WebProviderCatalogEntry.fromJson(
        validEntry(capabilities: const ['text-generation', 'text-generation']),
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('rejects blank provider identifiers and names', () {
    expect(
      () => WebProviderCatalogEntry.fromJson(
        validEntry()..['id'] = '  ',
      ),
      throwsA(isA<FormatException>()),
    );
    expect(
      () => WebProviderCatalogEntry.fromJson(
        validEntry()..['display_name'] = '  ',
      ),
      throwsA(isA<FormatException>()),
    );
  });
}

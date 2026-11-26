import 'package:desktop/services/runtime_engine_catalog.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('loads the packaged 30-engine Runtime catalog', () async {
    final engines = await RuntimeEngineCatalog.load();

    expect(engines, hasLength(30));
    expect(
      engines.map((engine) => engine['repository']).toSet(),
      hasLength(30),
    );
    expect(
      engines
          .singleWhere((engine) => engine['repository'] == 'ggml-org/llama.cpp')
          ['managed_runtime_ids'],
      ['llama.cpp-cli'],
    );
    expect(
      engines.where((engine) => engine['install_supported'] != false),
      isEmpty,
    );
  });

  test('rejects malformed catalog documents', () {
    expect(
      () => RuntimeEngineCatalog.parse('{"schema_version": 1}'),
      throwsA(isA<FormatException>()),
    );
  });
}

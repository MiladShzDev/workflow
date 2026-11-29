import 'package:desktop/services/runtime_engine_catalog.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('loads the packaged 31-engine Runtime catalog', () async {
    final engines = await RuntimeEngineCatalog.load();

    expect(engines, hasLength(31));
    expect(
      engines.map((engine) => engine['repository']).toSet(),
      hasLength(31),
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

  test('resolves a unique model format to its exact managed engine', () async {
    final engines = await RuntimeEngineCatalog.load();

    // GGUF alone is ambiguous: LLM and diffusion models use different engines.
    expect(
      RuntimeEngineCatalog.uniqueRuntimeIdForFormat(engines, 'GGUF'),
      isNull,
    );
    expect(
      RuntimeEngineCatalog.uniqueRuntimeIdForFormat(
        engines,
        'GGUF',
        task: 'text_generation',
      ),
      'llama.cpp-cli',
    );
    expect(
      RuntimeEngineCatalog.uniqueRuntimeIdForFormat(
        engines,
        'GGUF',
        task: 'Text To Video',
      ),
      'stable-diffusion.cpp',
    );
    expect(
      RuntimeEngineCatalog.uniqueRuntimeIdForFormat(
        engines,
        'GGUF',
        task: 'video_generation',
      ),
      'stable-diffusion.cpp',
    );
    expect(
      RuntimeEngineCatalog.uniqueRuntimeIdForFormat(
        engines,
        'safetensors',
        task: 'video_generation',
      ),
      isNull,
    );
    expect(
      RuntimeEngineCatalog.uniqueRuntimeIdForFormat(engines, 'unknown-format'),
      isNull,
    );
  });

  test('rejects malformed catalog documents', () {
    expect(
      () => RuntimeEngineCatalog.parse('{"schema_version": 1}'),
      throwsA(isA<FormatException>()),
    );
  });
}

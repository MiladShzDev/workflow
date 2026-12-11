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

  test('resolves downloaded inventory from nested inspection metadata', () async {
    final engines = await RuntimeEngineCatalog.load();

    expect(
      RuntimeEngineCatalog.runtimeIdForDownloadedModel(engines, {
        'format': 'gguf',
        'required_engine_id': null,
        'inspection': {'format': 'gguf', 'task': 'text_generation'},
      }),
      'llama.cpp-cli',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForDownloadedModel(engines, {
        'format': 'gguf',
        'required_engine_id': null,
        'inspection': {
          'format': 'gguf',
          'architecture': 'WanTransformer3DModel',
        },
        'model_id': 'Wan2.2-TI2V-5B-Q4_K_S.gguf',
      }),
      'stable-diffusion.cpp',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForDownloadedModel(engines, {
        'format': 'gguf',
        'required_engine_id': null,
        'inspection': {'format': 'gguf'},
      }),
      isNull,
      reason: 'A bare GGUF format must not be guessed as an LLM engine.',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForDownloadedModel(engines, {
        'format': 'gguf',
        'required_engine_id': null,
        'model_id': 'bartowski/Meta-Llama-3.1-8B-Instruct-GGUF',
      }),
      'llama.cpp-cli',
      reason: 'A recognized model family in the source identity is sufficient evidence.',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForDownloadedModel(engines, {
        'format': 'gguf',
        'required_engine_id': null,
        'model_id': 'example/FLUX.1-dev-GGUF',
      }),
      isNull,
      reason: 'Unsupported diffusion GGUF must not be misrouted to llama.cpp.',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForDownloadedModel(engines, {
        'format': 'whisper',
        'required_engine_id': null,
      }),
      'whisper.cpp',
      reason: 'A format with one exact catalog engine is deterministic.',
    );
  });

  test('preserves legacy GGUF recognition without misrouting video models', () async {
    final engines = await RuntimeEngineCatalog.load();

    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
      ),
      'llama.cpp-cli',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        architecture: 'WanModel',
      ),
      'stable-diffusion.cpp',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        architecture: ['WanTransformer3DModel'],
      ),
      'stable-diffusion.cpp',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        task: 'text_generation',
        architecture: 'WanModel',
      ),
      'stable-diffusion.cpp',
      reason: 'Wan architecture must override a generic/stale text task label.',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        task: 'text_generation',
        architecture: ['WanTransformer3DModel'],
      ),
      'stable-diffusion.cpp',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        task: 'text_generation',
        architecture: 'CogVideoXTransformer3DModel',
      ),
      isNull,
      reason: 'Unadmitted video architectures must not fall back to llama.cpp.',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        architecture: 'CogVideoXTransformer3DModel',
      ),
      isNull,
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        task: 'Text To Video',
      ),
      'stable-diffusion.cpp',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'GGUF',
        task: 'text_generation',
      ),
      'llama.cpp-cli',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'safetensors',
      ),
      isNull,
    );
  });

  test('routes video GGUF models without architecture metadata', () async {
    final engines = await RuntimeEngineCatalog.load();
    const wanId =
        'off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf';

    for (final task in <String?>[null, 'text_generation', 'image-to-video']) {
      expect(
        RuntimeEngineCatalog.runtimeIdForModel(
          engines,
          format: 'gguf',
          task: task,
          modelNames: const [wanId],
        ),
        'stable-diffusion.cpp',
      );
    }
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'gguf',
        tags: const ['gguf', 'video-generation'],
      ),
      isNull,
      reason: 'An unidentified video model must not fall back to llama.cpp.',
    );
    expect(
      RuntimeEngineCatalog.runtimeIdForModel(
        engines,
        format: 'gguf',
        modelNames: const ['org/Taiwan-LLM-2.0-GGUF:taiwan-llm.Q4_K_M.gguf'],
      ),
      'llama.cpp-cli',
    );
  });

  test('rejects malformed catalog documents', () {
    expect(
      () => RuntimeEngineCatalog.parse('{"schema_version": 1}'),
      throwsA(isA<FormatException>()),
    );
  });
}

import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/native_inference_tuning_settings.dart';

void main() {
  late Directory temporaryDirectory;
  late NativeInferenceTuningSettingsStore store;

  setUp(() async {
    temporaryDirectory =
        await Directory.systemTemp.createTemp('myagent-inference-tuning-');
    store = NativeInferenceTuningSettingsStore(
      file: File('${temporaryDirectory.path}/settings.json'),
    );
  });

  tearDown(() async {
    if (await temporaryDirectory.exists()) {
      await temporaryDirectory.delete(recursive: true);
    }
  });

  test('uses conservative CPU defaults when no settings have been saved', () async {
    final settings = await store.load();

    expect(settings.hardwareTarget, 'cpu');
    expect(settings.cpuBudgetPercent, 70);
    expect(settings.effectiveGpuLayers, 0);
    expect(settings.effectiveContextSize, 4096);
    expect(settings.maxTokens, 512);
  });

  test('persists settings and restores them in a new store instance', () async {
    const settings = NativeInferenceTuningSettings(
      hardwareTarget: 'gpu',
      cpuBudgetPercent: 80,
      gpuLayers: 24,
      contextSize: 8192,
      responseProfile: 'reasoning',
      metalSupported: true,
    );

    await store.save(settings);
    final restored = await NativeInferenceTuningSettingsStore(
      file: File('${temporaryDirectory.path}/settings.json'),
    ).load();

    expect(restored.hasSameValues(settings), isTrue);
    expect(restored.threads, greaterThanOrEqualTo(1));
    expect(restored.effectiveGpuLayers, 24);
    expect(restored.effectiveContextSize, 8192);
    expect(restored.maxTokens, 1024);
  });

  test('replaces an existing settings file on subsequent saves', () async {
    await store.save(const NativeInferenceTuningSettings(
      hardwareTarget: 'cpu',
      cpuBudgetPercent: 50,
    ));
    await store.save(const NativeInferenceTuningSettings(
      hardwareTarget: 'gpu',
      cpuBudgetPercent: 90,
      gpuLayers: 48,
      metalSupported: true,
    ));

    final restored = await store.load();
    expect(restored.hardwareTarget, 'gpu');
    expect(restored.cpuBudgetPercent, 90);
    expect(restored.gpuLayers, 48);
  });

  test('resolves automatic GPU offload only when Metal was detected', () {
    const supported = NativeInferenceTuningSettings(
      hardwareTarget: 'auto',
      metalSupported: true,
    );
    const unsupported = NativeInferenceTuningSettings(
      hardwareTarget: 'auto',
      metalSupported: false,
    );

    expect(supported.effectiveGpuLayers, 999);
    expect(unsupported.effectiveGpuLayers, 0);
  });

  test('fast profile overrides context and reduces the token budget', () {
    const settings = NativeInferenceTuningSettings(
      hardwareTarget: 'cpu',
      contextSize: 8192,
      responseProfile: 'fast',
    );

    expect(settings.effectiveContextSize, 2048);
    expect(settings.maxTokens, 256);
  });

  test('rejects invalid persisted settings instead of silently accepting them', () {
    expect(
      () => NativeInferenceTuningSettings.fromJson({
        'schema_version': 1,
        'hardware_target': 'gpu',
        'cpu_budget_percent': 101,
        'gpu_layers': 24,
        'context_size': 8192,
        'response_profile': 'balanced',
        'metal_supported': true,
      }),
      throwsFormatException,
    );
  });
}

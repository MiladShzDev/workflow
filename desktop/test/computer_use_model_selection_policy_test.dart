import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/models/computer_use_model_selection_policy.dart';

void main() {
  group('ComputerUseModelSelectionPolicy', () {
    final providers = <Map<String, dynamic>>[
      {
        'id': 'ollama-1',
        'provider_type': 'local',
        'configuration': {'model_kind': 'ollama', 'model_id': 'qwen2.5'},
      },
      {
        'id': 'gguf-1',
        'provider_type': 'local',
        'configuration': {
          'model_kind': 'gguf',
          'model_path': '/models/dolphin3.gguf',
        },
      },
      {
        'id': 'unsupported-local',
        'provider_type': 'local',
        'configuration': {'model_kind': 'managed_runtime'},
      },
      {
        'id': 'api-supported',
        'provider_type': 'api',
        'configuration': {
          'vision_protocol': 'openai_chat_completions',
          'model_id': 'gpt-4o-mini',
        },
      },
      {
        'id': 'api-unsupported',
        'provider_type': 'api',
        'configuration': {
          'vision_protocol': 'openai_chat_completions',
          'model_id': 'custom-text-model',
        },
      },
    ];

    test('admits exact selected Ollama and GGUF local text adapters', () {
      final result =
          ComputerUseModelSelectionPolicy.selectedEligibleProviders(
        providers: providers,
        selectedProviderIds: {'ollama-1', 'gguf-1'},
        apiVisionProviderModels: const {},
      );

      expect(result.map((provider) => provider['id']).toList(), [
        'ollama-1',
        'gguf-1',
      ]);
    });

    test('keeps API eligibility bound to the typed adapter allowlist', () {
      final result =
          ComputerUseModelSelectionPolicy.selectedEligibleProviders(
        providers: providers,
        selectedProviderIds: {'api-supported', 'api-unsupported'},
        apiVisionProviderModels: {'api-supported::gpt-4o-mini'},
      );

      expect(result.map((provider) => provider['id']).toList(), [
        'api-supported',
      ]);
    });

    test('does not select an unassigned eligible model as a fallback', () {
      final result =
          ComputerUseModelSelectionPolicy.selectedEligibleProviders(
        providers: providers,
        selectedProviderIds: {'unsupported-local'},
        apiVisionProviderModels: {'api-supported::gpt-4o-mini'},
      );

      expect(result, isEmpty);
    });

    test('does not infer support for unknown local adapters', () {
      final result =
          ComputerUseModelSelectionPolicy.selectedEligibleProviders(
        providers: providers,
        selectedProviderIds: {'unsupported-local', 'api-unsupported'},
        apiVisionProviderModels: const {},
      );

      expect(result, isEmpty);
    });
  });
}

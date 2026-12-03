import 'package:flutter_test/flutter_test.dart';
import 'package:myagent/models/computer_use_model_selection_policy.dart';

void main() {
  Map<String, dynamic> provider({
    required String id,
    required String type,
    required String adapter,
    required String modelId,
    required List<String> tools,
  }) {
    return {
      'id': id,
      'provider_type': type,
      'configuration': {
        'computer_use_tool_adapter': adapter,
        'model_id': modelId,
        'computer_use_tool_capabilities': {
          modelId: {
            'schema_version': '1.0',
            'tools': [
              for (final name in tools)
                {'name': name, 'schema_version': '1.0'},
            ],
          },
        },
      },
    };
  }

  const requiredTools = ['observe_application', 'propose_operation'];

  test('selects only exact Local Ollama and API Tool declarations', () {
    final providers = [
      provider(
        id: 'api-openai',
        type: 'api',
        adapter: 'openai_chat_completions_v1',
        modelId: 'gpt-4o',
        tools: requiredTools,
      ),
      provider(
        id: 'local-ollama',
        type: 'local',
        adapter: 'ollama_chat_v1',
        modelId: 'qwen2.5',
        tools: requiredTools,
      ),
      provider(
        id: 'local-gguf',
        type: 'local',
        adapter: 'gguf_native_v1',
        modelId: 'model.gguf',
        tools: requiredTools,
      ),
      provider(
        id: 'api-no-tools',
        type: 'api',
        adapter: 'openai_chat_completions_v1',
        modelId: 'gpt-4o-mini',
        tools: ['propose_operation'],
      ),
      provider(
        id: 'api-unsupported',
        type: 'api',
        adapter: 'anthropic_messages_v1',
        modelId: 'claude-sonnet',
        tools: requiredTools,
      ),
    ];

    final eligible = ComputerUseModelSelectionPolicy.selectedEligibleProviders(
      providers: providers,
      selectedProviderIds: providers.map((item) => item['id']! as String).toSet(),
    );

    expect(
      eligible.map((item) => item['id']).toList(),
      ['api-openai', 'local-ollama'],
    );
  });

  test('fails closed for missing or mismatched capability declarations', () {
    final missing = {
      'id': 'api-missing',
      'provider_type': 'api',
      'configuration': {
        'computer_use_tool_adapter': 'openai_chat_completions_v1',
        'model_id': 'gpt-4o',
      },
    };
    final wrongModel = provider(
      id: 'api-wrong-model',
      type: 'api',
      adapter: 'openai_chat_completions_v1',
      modelId: 'gpt-4o-mini',
      tools: requiredTools,
    )..['configuration'] = {
        'computer_use_tool_adapter': 'openai_chat_completions_v1',
        'model_id': 'gpt-4o',
        'computer_use_tool_capabilities': {
          'gpt-4o-mini': {
            'schema_version': '1.0',
            'tools': [
              for (final name in requiredTools)
                {'name': name, 'schema_version': '1.0'},
            ],
          },
        },
      };

    final eligible = ComputerUseModelSelectionPolicy.selectedEligibleProviders(
      providers: [missing, wrongModel],
      selectedProviderIds: {'api-missing', 'api-wrong-model'},
    );

    expect(eligible, isEmpty);
  });

  test('unselected providers are never returned', () {
    final selected = provider(
      id: 'api-openai',
      type: 'api',
      adapter: 'openai_chat_completions_v1',
      modelId: 'gpt-4o',
      tools: requiredTools,
    );

    final eligible = ComputerUseModelSelectionPolicy.selectedEligibleProviders(
      providers: [selected],
      selectedProviderIds: const {},
    );

    expect(eligible, isEmpty);
  });
}

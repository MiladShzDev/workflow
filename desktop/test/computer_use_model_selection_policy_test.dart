import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/models/computer_use_model_selection_policy.dart';

void main() {
  Map<String, dynamic> provider({
    required String id,
    required String type,
    required String protocol,
    required String modelId,
    List<String> capabilities = const ['chat', 'text-generation'],
    String? adapter,
    String? modelKind,
    String? modelPath,
    String? endpoint,
  }) {
    return {
      'id': id,
      'provider_type': type,
      if (endpoint != null) 'endpoint': endpoint,
      'capabilities': capabilities,
      'configuration': {
        'protocol': protocol,
        'model_id': modelId,
        if (modelKind != null) 'model_kind': modelKind,
        if (modelPath != null) 'model_path': modelPath,
        if (modelPath != null) 'computer_use_tool_body': {'model_path': modelPath},
        if (modelPath != null) 'body': {'model_path': modelPath},
        if (adapter != null) 'computer_use_tool_adapter': adapter,
      },
    };
  }

  test('accepts arbitrary exact model IDs on reviewed text Tool transports', () {
    final providers = [
      provider(
        id: 'api-openai-model-a',
        type: 'api',
        protocol: 'openai_chat_completions',
        modelId: 'provider-model-alpha',
      ),
      provider(
        id: 'local-ollama-model-b',
        type: 'local',
        protocol: 'ollama_chat_v1',
        modelId: 'gemma3:4b',
        capabilities: ['chat', 'text-generation', 'vision', 'image-input'],
      ),
      provider(
        id: 'local-gguf',
        type: 'local',
        protocol: 'llama_cpp_chat_completions',
        modelId: 'model.gguf',
        modelKind: 'gguf',
        modelPath: '/models/model.gguf',
        endpoint: 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
      ),
      provider(
        id: 'api-anthropic-vision',
        type: 'api',
        protocol: 'anthropic_messages',
        modelId: 'claude-sonnet-latest',
        capabilities: ['chat', 'text-generation', 'vision', 'image-input'],
      ),
      provider(
        id: 'api-gemini-vision',
        type: 'api',
        protocol: 'gemini_generate_content',
        modelId: 'gemini-custom-deployment',
        capabilities: ['chat', 'text-generation', 'vision', 'image-input'],
      ),
      provider(
        id: 'api-non-text',
        type: 'api',
        protocol: 'openai_chat_completions',
        modelId: 'embedding-model',
        capabilities: ['embeddings'],
      ),
    ];

    final eligible = ComputerUseModelSelectionPolicy.selectedEligibleProviders(
      providers: providers,
      selectedProviderIds: providers
          .map((item) => item['id']! as String)
          .toSet(),
    );

    expect(
      eligible.map((item) => item['id']).toList(),
      [
        'api-openai-model-a',
        'local-ollama-model-b',
        'local-gguf',
        'api-anthropic-vision',
        'api-gemini-vision',
      ],
    );
  });

  test('allows a vision-specialty model when it also generates text', () {
    final visionModel = provider(
      id: 'local-vision',
      type: 'local',
      protocol: 'ollama_chat_v1',
      modelId: 'llava:latest',
      capabilities: ['chat', 'text-generation', 'vision', 'image-input'],
    );

    final eligible = ComputerUseModelSelectionPolicy.selectedEligibleProviders(
      providers: [visionModel],
      selectedProviderIds: {'local-vision'},
    );

    expect(eligible, [visionModel]);
  });

  test('rejects missing model, non-text model and conflicting adapter', () {
    final missingModel = {
      'id': 'missing-model',
      'provider_type': 'api',
      'capabilities': ['text-generation'],
      'configuration': {'protocol': 'openai_chat_completions'},
    };
    final ggufWithOllamaProtocol = {
      'id': 'local-gguf',
      'provider_type': 'local',
      'capabilities': ['chat', 'text-generation', 'vision', 'image-input'],
      'configuration': {
        'protocol': 'ollama_chat_v1',
        'model_kind': 'gguf',
        'model_id': 'gemma-3-4b-it-q4_0.gguf',
      },
    };
    final nonText = provider(
      id: 'non-text',
      type: 'api',
      protocol: 'openai_chat_completions',
      modelId: 'embed-1',
      capabilities: ['embeddings'],
    );
    final conflicting = provider(
      id: 'conflicting',
      type: 'api',
      protocol: 'openai_chat_completions',
      modelId: 'model-1',
      adapter: 'ollama_chat_v1',
    );

    final eligible = ComputerUseModelSelectionPolicy.selectedEligibleProviders(
      providers: [missingModel, nonText, conflicting, ggufWithOllamaProtocol],
      selectedProviderIds: {
        'missing-model',
        'non-text',
        'conflicting',
        'local-gguf',
      },
    );

    expect(eligible, isEmpty);
  });

  test('new Task gate accepts reviewed GGUF and rejects Ollama protocol spoofing', () {
    final ggufProtocol = provider(
      id: 'local-gguf-protocol',
      type: 'local',
      protocol: 'llama_cpp_chat_completions',
      modelId: 'gemma-3-4b-it-q4_0.gguf',
      modelKind: 'gguf',
      modelPath: '/models/gemma-3-4b-it-q4_0.gguf',
      endpoint: 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
    );
    final ggufSpoofedProtocol = {
      ...provider(
        id: 'local-gguf-spoofed',
        type: 'local',
        protocol: 'ollama_chat_v1',
        modelId: 'gemma-3-4b-it-q4_0.gguf',
      ),
      'configuration': {
        'protocol': 'ollama_chat_v1',
        'model_kind': 'gguf',
        'model_id': 'gemma-3-4b-it-q4_0.gguf',
      },
    };
    final ollama = provider(
      id: 'local-ollama',
      type: 'local',
      protocol: 'ollama_chat_v1',
      modelId: 'gemma3:4b',
    );

    expect(
      ComputerUseModelSelectionPolicy.isEligibleForNewTask(ggufProtocol),
      isTrue,
    );
    expect(
      ComputerUseModelSelectionPolicy.isEligibleForNewTask(
        ggufSpoofedProtocol,
      ),
      isFalse,
    );
    expect(
      ComputerUseModelSelectionPolicy.isEligibleForNewTask(ollama),
      isTrue,
    );
  });

  test('unselected providers are never returned', () {
    final selected = provider(
      id: 'api-openai',
      type: 'api',
      protocol: 'openai_chat_completions',
      modelId: 'model-v1',
    );

    final eligible = ComputerUseModelSelectionPolicy.selectedEligibleProviders(
      providers: [selected],
      selectedProviderIds: const {},
    );

    expect(eligible, isEmpty);
  });
}

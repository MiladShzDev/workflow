import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/models/computer_use_tool_route_policy.dart';

Map<String, dynamic> _provider({
  String id = 'provider-a',
  String type = 'api',
  String protocol = 'openai_chat_completions',
  String model = 'model-a',
  String? endpoint,
  List<String> capabilities = const ['chat'],
  Map<String, dynamic>? extraConfiguration,
}) {
  return {
    'id': id,
    'display_name': id,
    'provider_type': type,
    if (endpoint != null) 'endpoint': endpoint,
    'enabled': true,
    'capabilities': capabilities,
    'configuration': {
      'protocol': protocol,
      'model_id': model,
      ...?extraConfiguration,
    },
  };
}

void main() {
  group('ComputerUseToolRoutePolicy', () {
    test('accepts reviewed API and Local Ollama primary destinations', () {
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(_provider()),
        isTrue,
      );
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(
            id: 'local-ollama',
            type: 'local',
            protocol: 'ollama_chat_v1',
            extraConfiguration: {'model_kind': 'ollama'},
          ),
        ),
        isTrue,
      );
    });

    test('accepts GGUF through the reviewed constrained-JSON route', () {
      final gguf = _provider(
        id: 'local-gguf',
        type: 'local',
        protocol: 'llama_cpp_chat_completions',
        model: 'gemma-main.gguf',
        endpoint: 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
        extraConfiguration: {
          'model_kind': 'gguf',
          'model_path': '/models/gemma-main.gguf',
          'computer_use_tool_body': {
            'model_path': '/models/gemma-main.gguf',
          },
          'body': {'model_path': '/models/gemma-main.gguf'},
          'computer_use_tool_adapter': 'openai_chat_completions_v1',
          'computer_use_tool_mode': 'structured_output',
        },
      );
      expect(ComputerUseToolRoutePolicy.isEligiblePrimary(gguf), isTrue);
      expect(ComputerUseToolRoutePolicy.isEligibleMediator(gguf), isFalse);
    });

    test('accepts structured output only with OpenAI Chat Completions', () {
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(
            extraConfiguration: {
              'computer_use_tool_mode': 'structured_output',
            },
          ),
        ),
        isTrue,
      );
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(
            protocol: 'anthropic_messages',
            extraConfiguration: {
              'computer_use_tool_mode': 'structured_output',
            },
          ),
        ),
        isFalse,
      );
    });

    test('rejects unsupported protocol, missing text capability and model ambiguity', () {
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(protocol: 'unsupported_protocol'),
        ),
        isFalse,
      );
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(capabilities: const ['vision']),
        ),
        isFalse,
      );
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(
            extraConfiguration: {
              'body': {'model': 'different-model'},
            },
          ),
        ),
        isFalse,
      );
    });

    test('rejects non-Ollama local runtimes and null configured modes', () {
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(
            type: 'local',
            protocol: 'ollama_chat_v1',
            extraConfiguration: {'model_kind': 'gguf'},
          ),
        ),
        isFalse,
      );
      expect(
        ComputerUseToolRoutePolicy.isEligibleMediator(
          _provider(
            type: 'local',
            protocol: 'ollama_chat_v1',
            extraConfiguration: {'model_kind': 'gguf'},
          ),
        ),
        isFalse,
      );
      expect(
        ComputerUseToolRoutePolicy.isEligiblePrimary(
          _provider(
            extraConfiguration: {'computer_use_tool_mode': null},
          ),
        ),
        isFalse,
      );
    });

    test('mediator eligibility is restricted to reviewed API and Ollama routes', () {
      for (final protocol in const [
        'openai_chat_completions',
        'anthropic_messages',
        'gemini_generate_content',
      ]) {
        expect(
          ComputerUseToolRoutePolicy.isEligibleMediator(
            _provider(protocol: protocol),
          ),
          isTrue,
        );
      }
      expect(
        ComputerUseToolRoutePolicy.isEligibleMediator(
          _provider(
            type: 'local',
            protocol: 'ollama_chat_v1',
            extraConfiguration: {'model_kind': 'ollama'},
          ),
        ),
        isTrue,
      );
      expect(
        ComputerUseToolRoutePolicy.isEligibleMediator(
          _provider(protocol: 'unsupported_protocol'),
        ),
        isFalse,
      );
    });

    test('resolves one exact model ID and rejects missing or ambiguous models', () {
      expect(
        ComputerUseToolRoutePolicy.exactModelId(_provider()),
        'model-a',
      );
      expect(
        ComputerUseToolRoutePolicy.exactModelId({
          'configuration': {'protocol': 'openai_chat_completions'},
        }),
        isNull,
      );
      expect(
        ComputerUseToolRoutePolicy.exactModelId(
          _provider(
            extraConfiguration: {
              'body': {'model': 'different-model'},
            },
          ),
        ),
        isNull,
      );
    });
  });
}

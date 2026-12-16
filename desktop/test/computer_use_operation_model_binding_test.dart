import 'package:desktop/models/computer_use_operation_model_binding.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  Map<String, dynamic> operation({
    String providerId = 'local-provider',
    String modelId = 'gemma-3-4b-it-q4_0.gguf',
  }) => {'provider_id': providerId, 'model_id': modelId};

  Map<String, dynamic> ggufProvider({
    String id = 'local-provider',
    String modelPath = '/models/gemma-3-4b-it-q4_0.gguf',
  }) => {
    'id': id,
    'provider_type': 'local',
    'configuration': {'model_kind': 'gguf', 'model_path': modelPath},
  };

  test('continues a persisted GGUF Operation only with its exact binding', () {
    final binding = ComputerUseOperationModelBinding.resolve(
      operation: operation(),
      provider: ggufProvider(),
    );
    expect(binding, isNotNull);
    expect(binding!.isLocalProvider, isTrue);
    expect(binding.isApiProvider, isFalse);
    expect(binding.modelKind, 'gguf');
    expect(binding.modelPath, '/models/gemma-3-4b-it-q4_0.gguf');
  });

  test('rejects a changed Provider, model path, or model identity', () {
    expect(
      ComputerUseOperationModelBinding.resolve(
        operation: operation(),
        provider: ggufProvider(id: 'different-provider'),
      ),
      isNull,
    );
    expect(
      ComputerUseOperationModelBinding.resolve(
        operation: operation(),
        provider: ggufProvider(modelPath: '/models/other.gguf'),
      ),
      isNull,
    );
    expect(
      ComputerUseOperationModelBinding.resolve(
        operation: operation(modelId: 'other.gguf'),
        provider: ggufProvider(),
      ),
      isNull,
    );
  });

  test('rejects unsupported runtimes and missing model identity', () {
    expect(
      ComputerUseOperationModelBinding.resolve(
        operation: operation(),
        provider: {
          'id': 'local-provider',
          'provider_type': 'local',
          'configuration': {'model_kind': 'unknown'},
        },
      ),
      isNull,
    );
    expect(
      ComputerUseOperationModelBinding.resolve(
        operation: {'provider_id': 'local-provider'},
        provider: ggufProvider(),
      ),
      isNull,
    );
  });
}

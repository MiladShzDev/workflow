/// Exact persisted Provider/Model binding used only to continue an
/// already-created Computer Use Operation.
///
/// This does not make a Provider eligible for a new Task and grants no Action
/// or execution authority. Backend approval, admission and execution remain
/// authoritative.
class ComputerUseOperationModelBinding {
  const ComputerUseOperationModelBinding._({
    required this.isLocalProvider,
    required this.isApiProvider,
    required this.modelKind,
    required this.modelPath,
  });

  final bool isLocalProvider;
  final bool isApiProvider;
  final String modelKind;
  final String modelPath;

  static ComputerUseOperationModelBinding? resolve({
    required Map<String, dynamic> operation,
    required Map<String, dynamic> provider,
  }) {
    final providerId = operation['provider_id']?.toString();
    final modelId = operation['model_id']?.toString();
    final configuredProviderId = provider['id']?.toString();
    final rawConfiguration = provider['configuration'];
    if (providerId == null ||
        providerId.trim().isEmpty ||
        modelId == null ||
        modelId.trim().isEmpty ||
        configuredProviderId != providerId ||
        rawConfiguration is! Map) {
      return null;
    }

    final configuration = Map<String, dynamic>.from(rawConfiguration);
    final type = provider['provider_type'];
    final isLocalProvider = type == 'local';
    final isApiProvider = type == 'api';
    if (!isLocalProvider && !isApiProvider) return null;

    final String modelKind;
    final String modelPath;
    final String configuredModelId;
    if (isLocalProvider) {
      modelKind = configuration['model_kind']?.toString() ?? '';
      if (modelKind != 'ollama' && modelKind != 'gguf') return null;
      modelPath = configuration['model_path']?.toString() ?? '';
      configuredModelId = modelKind == 'gguf'
          ? modelPath.split('/').last
          : configuration['model_id']?.toString() ?? '';
      if (modelKind == 'gguf' && modelPath.trim().isEmpty) return null;
    } else {
      modelKind = '';
      modelPath = '';
      final body = configuration['body'];
      configuredModelId = configuration['model_id']?.toString() ??
          (body is Map ? body['model']?.toString() ?? '' : '');
    }

    if (configuredModelId != modelId) return null;
    return ComputerUseOperationModelBinding._(
      isLocalProvider: isLocalProvider,
      isApiProvider: isApiProvider,
      modelKind: modelKind,
      modelPath: modelPath,
    );
  }
}

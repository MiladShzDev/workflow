/// Resolves one exact selected text-capable Provider using a reviewed
/// Backend Tool transport. Model IDs are not allowlisted: the selected model
/// is bound by the Backend Session and protocol adapter.
class ComputerUseModelSelectionPolicy {
  ComputerUseModelSelectionPolicy._();

  /// Fail-closed gate for the canonical Task-level Computer Use entry point.
  ///
  /// This deliberately does not govern persisted Operation continuation.
  static bool isEligibleForNewTask(Map<String, dynamic> provider) {
    final id = provider['id']?.toString();
    if (id == null || id.trim().isEmpty) return false;
    return selectedEligibleProviders(
      providers: [provider],
      selectedProviderIds: {id},
    ).length == 1;
  }

  static List<Map<String, dynamic>> selectedEligibleProviders({
    required List<Map<String, dynamic>> providers,
    required Set<String> selectedProviderIds,
  }) {
    return providers.where((provider) {
      final id = provider['id']?.toString();
      if (id == null || id.isEmpty || !selectedProviderIds.contains(id)) {
        return false;
      }
      final type = provider['provider_type']?.toString();
      final configuration = provider['configuration'];
      if (configuration is! Map) return false;

      var protocol = (configuration['protocol'] ??
              configuration['vision_protocol'])
          ?.toString();
      final modelKind = configuration['model_kind']?.toString();
      if (type == 'local' &&
          modelKind != null &&
          modelKind != 'ollama' &&
          modelKind != 'gguf') {
        return false;
      }
      if (type == 'local' && modelKind == 'gguf') {
        if (provider['endpoint'] !=
            'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate') {
          return false;
        }
        final modelPath = configuration['model_path'];
        final toolBody = configuration['computer_use_tool_body'];
        final normalBody = configuration['body'];
        if (modelPath is! String ||
            normalBody is! Map ||
            normalBody['model_path'] != modelPath ||
            toolBody is! Map ||
            toolBody['model_path'] != modelPath ||
            toolBody['mmproj_path'] != configuration['mmproj_path']) {
          return false;
        }
      }
      if (type == 'local' && protocol == null && modelKind == 'ollama') {
        protocol = 'ollama_chat_v1';
      }
      final expectedAdapter = switch ((type, protocol, modelKind)) {
        ('api', 'openai_chat_completions', _) =>
          'openai_chat_completions_v1',
        ('api', 'anthropic_messages', _) => 'anthropic_messages_v1',
        ('api', 'gemini_generate_content', _) =>
          'gemini_generate_content_v1',
        ('local', 'ollama_chat_v1', _) => 'ollama_chat_v1',
        ('local', 'llama_cpp_chat_completions', 'gguf') =>
          'openai_chat_completions_v1',
        ('local', null, 'ollama') => 'ollama_chat_v1',
        _ => null,
      };
      if (expectedAdapter == null) return false;
      final configuredAdapter = configuration['computer_use_tool_adapter'];
      if (configuredAdapter != null && configuredAdapter != expectedAdapter) {
        return false;
      }

      final body = configuration['body'];
      final modelId =
          configuration['model_id']?.toString() ??
          (body is Map ? body['model']?.toString() : null);
      if (modelId == null || modelId.trim().isEmpty) return false;

      final directCapabilities = provider['capabilities'];
      final profile = configuration['capability_profile'];
      final profileCapabilities =
          profile is Map ? profile['capabilities'] : null;
      final capabilities = <String>{
        if (directCapabilities is List)
          ...directCapabilities.whereType<String>(),
        if (profileCapabilities is List)
          ...profileCapabilities.whereType<String>(),
      };
      return capabilities.contains('chat') ||
          capabilities.contains('text-generation');
    }).toList(growable: false);
  }
}

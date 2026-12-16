/// Closed Desktop-side eligibility projection for ADR-080 CU-I.7 controls.
///
/// Backend remains authoritative and revalidates the exact Provider/Model,
/// runtime, credentials and Session fingerprint before every mediator use.
class ComputerUseToolRoutePolicy {
  ComputerUseToolRoutePolicy._();

  static const Set<String> _apiProtocols = {
    'openai_chat_completions',
    'anthropic_messages',
    'gemini_generate_content',
  };

  static String? exactModelId(Map<String, dynamic> provider) {
    final rawConfiguration = provider['configuration'];
    if (rawConfiguration is! Map) return null;
    final configuration = Map<String, dynamic>.from(rawConfiguration);
    final body = configuration['body'];
    final values = <String>{
      if (configuration['model_id'] is String &&
          (configuration['model_id'] as String).trim().isNotEmpty)
        (configuration['model_id'] as String).trim(),
      if (body is Map &&
          body['model'] is String &&
          (body['model'] as String).trim().isNotEmpty)
        (body['model'] as String).trim(),
    };
    return values.length == 1 ? values.single : null;
  }

  static bool isEligiblePrimary(Map<String, dynamic> provider) {
    if (provider['enabled'] != true || !_hasTextCapability(provider)) {
      return false;
    }
    final configuration = _configuration(provider);
    if (configuration == null || exactModelId(provider) == null) return false;

    final type = provider['provider_type'];
    if (type == 'local' &&
        !{'ollama', 'gguf'}.contains(configuration['model_kind'])) {
      return false;
    }
    if (type == 'local' && configuration['model_kind'] == 'gguf') {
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
    final protocol = _protocol(provider, configuration);
    final expectedAdapter = switch ((type, protocol, configuration['model_kind'])) {
      ('api', 'openai_chat_completions', _) => 'openai_chat_completions_v1',
      ('api', 'anthropic_messages', _) => 'anthropic_messages_v1',
      ('api', 'gemini_generate_content', _) => 'gemini_generate_content_v1',
      ('local', 'ollama_chat_v1', 'ollama') => 'ollama_chat_v1',
      ('local', 'llama_cpp_chat_completions', 'gguf') =>
        'openai_chat_completions_v1',
      _ => null,
    };
    if (expectedAdapter == null) return false;
    final configuredAdapter = configuration['computer_use_tool_adapter'];
    if (configuredAdapter != null && configuredAdapter != expectedAdapter) {
      return false;
    }
    final mode = configuration.containsKey('computer_use_tool_mode')
        ? configuration['computer_use_tool_mode']
        : 'native';
    if (mode != 'native' &&
        !(mode == 'structured_output' &&
            expectedAdapter == 'openai_chat_completions_v1')) {
      return false;
    }
    return true;
  }

  static bool isEligibleMediator(Map<String, dynamic> provider) {
    if (provider['enabled'] != true || !_hasTextCapability(provider)) {
      return false;
    }
    final configuration = _configuration(provider);
    if (configuration == null || exactModelId(provider) == null) return false;
    final type = provider['provider_type'];
    if (type == 'local' &&
        !{'ollama', 'gguf'}.contains(configuration['model_kind'])) {
      return false;
    }
    final protocol = _protocol(provider, configuration);
    if (type == 'api') return _apiProtocols.contains(protocol);
    final modelKind = configuration['model_kind'];
    return type == 'local' &&
        protocol == 'ollama_chat_v1' &&
        (modelKind == null || modelKind == 'ollama');
  }

  static String displayName(Map<String, dynamic> provider) {
    final name = provider['display_name']?.toString().trim();
    final id = provider['id']?.toString().trim();
    return name == null || name.isEmpty ? (id ?? 'Provider') : name;
  }

  static Map<String, dynamic>? _configuration(
    Map<String, dynamic> provider,
  ) {
    final raw = provider['configuration'];
    return raw is Map ? Map<String, dynamic>.from(raw) : null;
  }

  static String? _protocol(
    Map<String, dynamic> provider,
    Map<String, dynamic> configuration,
  ) {
    var protocol = (configuration['protocol'] ??
            configuration['vision_protocol'])
        ?.toString();
    if (provider['provider_type'] == 'local' &&
        protocol == null &&
        configuration['model_kind'] == 'ollama') {
      protocol = 'ollama_chat_v1';
    }
    return protocol;
  }

  static bool _hasTextCapability(Map<String, dynamic> provider) {
    final rawCapabilities = provider['capabilities'];
    final capabilities = <String>{
      if (rawCapabilities is List) ...rawCapabilities.whereType<String>(),
    };
    return capabilities.contains('chat') ||
        capabilities.contains('text-generation');
  }
}
